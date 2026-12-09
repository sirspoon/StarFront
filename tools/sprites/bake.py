#!/usr/bin/env python3
"""Bakes StarFront's vehicle sprites: models built from simple solids in code, ray traced
straight down by tracer.c, written to sprites/ as a colour image and a normal map.

    python3 tools/sprites/bake.py            # every model
    python3 tools/sprites/bake.py vigil      # one model
    python3 tools/sprites/bake.py vigil --quick   # fewer samples, for a fast look

Needs numpy, scipy and pillow, and a C compiler (cc). One picture per part serves every
heading: the game turns it, and the game's lights shade it through the normal map. Only
light from straight overhead (sky and soft sun) is baked in, since it looks the same at any
heading.

Units are the game's map units (1 cell = 16). Axes: x forward, y to the vehicle's right
(down the screen when it faces right), z up from the ground. The game draws each image over
the rectangle printed at the end (also in Vehicle.SPRITES).
"""
import ctypes
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "sprites")
LIB = os.path.join(HERE, "tracer.so")

MAXPL = 24
CONVEX, ELLIPSOID, CAPSULE, CYLINDER = 0, 1, 2, 3
PATTERNS = {"plain": 0, "plates": 1, "camo": 2, "track": 3, "grille": 4, "metal": 5, "sunburst": 6,
            "lens": 7, "glow": 8, "cloth": 9, "tread": 10}


class CPrim(ctypes.Structure):
    _fields_ = [("type", ctypes.c_int), ("mat", ctypes.c_int), ("np", ctypes.c_int), ("pad", ctypes.c_int),
                ("pl", ctypes.c_float * (MAXPL * 4)), ("c", ctypes.c_float * 3), ("m", ctypes.c_float * 9),
                ("a", ctypes.c_float * 3), ("b", ctypes.c_float * 3), ("r", ctypes.c_float),
                ("lo", ctypes.c_float * 3), ("hi", ctypes.c_float * 3)]


class CMat(ctypes.Structure):
    _fields_ = [("col", ctypes.c_float * 15), ("ncol", ctypes.c_int), ("pattern", ctypes.c_int),
                ("scale", ctypes.c_float), ("wear", ctypes.c_float), ("dirt", ctypes.c_float),
                ("burn", ctypes.c_float), ("emit", ctypes.c_float), ("shine", ctypes.c_float),
                ("p0", ctypes.c_float * 3), ("p1", ctypes.c_float * 3)]


def build_lib():
    src = os.path.join(HERE, "tracer.c")
    if not os.path.exists(LIB) or os.path.getmtime(LIB) < os.path.getmtime(src):
        subprocess.check_call(["cc", "-O3", "-ffast-math", "-shared", "-fPIC", "-o", LIB, src, "-lm"])


# ---------------------------------------------------------------- geometry helpers

def rot(rx=0.0, ry=0.0, rz=0.0):
    """Rotation matrix (degrees): about x, then y, then z."""
    a, b, c = (math.radians(v) for v in (rx, ry, rz))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


class Model:
    """A list of solids, each with a material name. `group()` sets a transform for the solids
    added inside it (a rotation about a point and a shift), so a part can be built round its
    own centre and then placed."""

    def __init__(self, materials):
        self.materials = materials
        self.prims = []
        self.R = np.eye(3)
        self.t = np.zeros(3)
        self._stack = []

    class _Group:
        def __init__(self, m, R, t):
            self.m, self.R, self.t = m, R, t

        def __enter__(self):
            self.m._stack.append((self.m.R, self.m.t))
            self.m.t = self.m.R @ self.t + self.m.t
            self.m.R = self.m.R @ self.R
            return self.m

        def __exit__(self, *a):
            self.m.R, self.m.t = self.m._stack.pop()

    def group(self, at=(0, 0, 0), rx=0, ry=0, rz=0):
        return Model._Group(self, rot(rx, ry, rz), np.array(at, float))

    def _w(self, p):
        return self.R @ np.asarray(p, float) + self.t

    def _mat(self, name):
        return list(self.materials).index(name)

    # --- solids
    def convex(self, points, mat):
        pts = np.array([self._w(p) for p in points])
        hull = ConvexHull(pts)
        eq = hull.equations  # n.x + d <= 0 inside
        # merge (nearly) coplanar facets
        planes = []
        for e in eq:
            n, d = e[:3], -e[3]
            if not any(np.dot(n, q[:3]) > 0.9999 and abs(d - q[3]) < 1e-4 for q in planes):
                planes.append(np.array([n[0], n[1], n[2], d]))
        if len(planes) > MAXPL:
            raise ValueError("solid with %d faces (max %d)" % (len(planes), MAXPL))
        self.prims.append({"type": CONVEX, "mat": self._mat(mat), "planes": planes,
                           "lo": pts.min(0), "hi": pts.max(0)})

    def box(self, lo, hi, mat, chamfer=0.0):
        """An axis-aligned box (in the group's frame) from corner lo to corner hi, its top
        edges cut at 45 degrees by `chamfer`."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        c = min(chamfer, (x1 - x0) / 2.1, (y1 - y0) / 2.1, (z1 - z0) / 2.1)
        pts = [(x, y, z0) for x in (x0, x1) for y in (y0, y1)]
        if c > 0:
            pts += [(x, y, z1 - c) for x in (x0, x1) for y in (y0, y1)]
            pts += [(x, y, z1) for x in (x0 + c, x1 - c) for y in (y0 + c, y1 - c)]
        else:
            pts += [(x, y, z1) for x in (x0, x1) for y in (y0, y1)]
        self.convex(pts, mat)

    def prism_xz(self, profile, y0, y1, mat):
        """A side profile [(x, z), ...] (convex) pushed out across y0..y1."""
        self.convex([(x, y, z) for x, z in profile for y in (y0, y1)], mat)

    def prism_xy(self, outline, z0, z1, mat, inset=0.0):
        """An outline seen from above [(x, y), ...] (convex) raised from z0 to z1; the top
        drawn in by `inset` (sloped sides)."""
        cx = sum(p[0] for p in outline) / len(outline)
        cy = sum(p[1] for p in outline) / len(outline)
        pts = [(x, y, z0) for x, y in outline]
        for x, y in outline:
            dx, dy = x - cx, y - cy
            dl = math.hypot(dx, dy) or 1
            pts.append((x - dx / dl * inset, y - dy / dl * inset, z1))
        self.convex(pts, mat)

    def frustum(self, a, b, ra, rb, mat, sides=16):
        """A cone cut off square (as a many-sided convex solid) from a (radius ra) to b (radius rb)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        ax = b - a
        ax /= np.linalg.norm(ax)
        t = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(ax, t)
        u /= np.linalg.norm(u)
        v = np.cross(ax, u)
        pts = []
        for k in range(sides):
            ang = 2 * math.pi * k / sides
            d = u * math.cos(ang) + v * math.sin(ang)
            pts.append(a + d * ra)
            pts.append(b + d * rb)
        self.convex(pts, mat)

    def cyl(self, a, b, r, mat):
        a, b = self._w(a), self._w(b)
        self.prims.append({"type": CYLINDER, "mat": self._mat(mat), "a": a, "b": b, "r": r,
                           "lo": np.minimum(a, b) - r, "hi": np.maximum(a, b) + r})

    def capsule(self, a, b, r, mat):
        a, b = self._w(a), self._w(b)
        self.prims.append({"type": CAPSULE, "mat": self._mat(mat), "a": a, "b": b, "r": r,
                           "lo": np.minimum(a, b) - r, "hi": np.maximum(a, b) + r})

    def ellipsoid(self, c, radii, mat, rx=0, ry=0, rz=0):
        Rw = self.R @ rot(rx, ry, rz)
        A = Rw @ np.diag(radii)        # unit sphere -> world (before the shift)
        Minv = np.diag(1.0 / np.asarray(radii, float)) @ Rw.T
        cw = self._w(c)
        ext = np.sqrt((A ** 2).sum(1))
        self.prims.append({"type": ELLIPSOID, "mat": self._mat(mat), "c": cw, "m": Minv,
                           "lo": cw - ext, "hi": cw + ext})


# ---------------------------------------------------------------- the bake

def _to_c(prims, materials):
    cp = (CPrim * len(prims))()
    for i, p in enumerate(prims):
        q = cp[i]
        q.type, q.mat = p["type"], p["mat"]
        if p["type"] == CONVEX:
            q.np = len(p["planes"])
            for k, pl in enumerate(p["planes"]):
                for j in range(4):
                    q.pl[k * 4 + j] = float(pl[j])
        elif p["type"] == ELLIPSOID:
            for j in range(3):
                q.c[j] = float(p["c"][j])
            for j in range(9):
                q.m[j] = float(p["m"].flat[j])
        else:
            for j in range(3):
                q.a[j], q.b[j] = float(p["a"][j]), float(p["b"][j])
            q.r = float(p["r"])
        for j in range(3):
            q.lo[j], q.hi[j] = float(p["lo"][j]) - 1e-3, float(p["hi"][j]) + 1e-3
    cm = (CMat * len(materials))()
    for i, (name, m) in enumerate(materials.items()):
        q = cm[i]
        cols = m.get("cols", [m.get("col", (0.5, 0.5, 0.5))])
        q.ncol = len(cols)
        for k in range(5):
            c = cols[min(k, len(cols) - 1)]
            for j in range(3):
                q.col[k * 3 + j] = c[j]
        q.pattern = PATTERNS[m.get("pattern", "plain")]
        q.scale = m.get("scale", 1.0)
        q.wear, q.dirt, q.burn = m.get("wear", 0.0), m.get("dirt", 0.0), m.get("burn", 0.0)
        q.emit, q.shine = m.get("emit", 0.0), m.get("shine", 0.0)
        for j, v in enumerate(m.get("p0", (0, 0, 0))):
            q.p0[j] = v
        for j, v in enumerate(m.get("p1", (0, 0, 0))):
            q.p1[j] = v
    return cp, cm


def _band(args):
    prims, materials, W, H, x0, y0, px, ss, ao, aod, seed = args
    lib = ctypes.CDLL(LIB)
    cp, cm = _to_c(prims, materials)
    rgba = np.zeros(W * H * 4, np.float32)
    nrm = np.zeros(W * H * 4, np.float32)
    emit = np.zeros(W * H, np.float32)
    fp = ctypes.POINTER(ctypes.c_float)
    lib.render(cp, len(prims), cm, W, H, ctypes.c_float(x0), ctypes.c_float(y0), ctypes.c_float(px),
               ss, ao, ctypes.c_float(aod), ctypes.c_float(0.35),
               rgba.ctypes.data_as(fp), nrm.ctypes.data_as(fp), emit.ctypes.data_as(fp), seed)
    return rgba.reshape(H, W, 4), nrm.reshape(H, W, 4), emit.reshape(H, W)


def bake(model, rect, px=0.25, ss=3, ao=14, ao_dist=7.0, pool=None):
    """Renders the model over rect = (x0, y0, x1, y1) in map units, px map units a pixel."""
    x0, y0, x1, y1 = rect
    W, H = int(round((x1 - x0) / px)), int(round((y1 - y0) / px))
    bands = 8
    rows = [(H * k) // bands for k in range(bands + 1)]
    jobs = [(model.prims, model.materials, W, rows[k + 1] - rows[k], x0, y0 + rows[k] * px, px, ss, ao, ao_dist, k + 1)
            for k in range(bands)]
    res = (pool.map if pool else map)(_band, jobs)
    res = list(res)
    rgba = np.concatenate([r[0] for r in res])
    nrm = np.concatenate([r[1] for r in res])
    emit = np.concatenate([r[2] for r in res])
    return rgba, nrm, emit


def grade(rgb):
    """The shared colour grade: a touch of contrast, pulled slightly towards the setting's
    ash and bronze."""
    lum = rgb @ np.array([0.3, 0.59, 0.11])
    rgb = rgb * 0.88 + lum[..., None] * 0.12           # a little less saturated
    rgb = (rgb - 0.18) * 1.08 + 0.18                   # a little more contrast
    rgb = rgb * np.array([1.02, 1.0, 0.95])            # warm, sooty
    return np.clip(rgb, 0, 1)


def bleed(rgb, alpha):
    """Spreads colour into the transparent pixels (so mipmaps don't get dark edges)."""
    solid = alpha > 0.01
    if not solid.any():
        return rgb
    _, (iy, ix) = distance_transform_edt(~solid, return_indices=True)
    return rgb[iy, ix]


def edges(rgb, alpha, height):
    """Crisp dark lines where the surface steps down (the foot of a turret, the edge of a
    fender) and round the outline, so parts read clearly at the size the game shows them."""
    h = np.where(alpha > 0.05, height, -5.0)
    step = np.zeros_like(h)
    for dy in (-2, -1, 0, 1, 2):
        for dx in (-2, -1, 0, 1, 2):
            if dx == 0 and dy == 0:
                continue
            nb = np.roll(np.roll(h, dy, 0), dx, 1)
            w = 1.0 if max(abs(dx), abs(dy)) == 1 else 0.6
            step = np.maximum(step, np.clip((nb - h - 0.7) / 2.5, 0, 1) * w)
    shade = 1.0 - 0.5 * step
    return rgb * shade[..., None]


def to_images(rgba, nrm):
    alpha = rgba[..., 3]
    rgb = edges(rgba[..., :3] * 1.1, alpha, nrm[..., 3])
    rgb = bleed(grade(rgb), alpha)
    col = np.dstack([rgb, alpha])
    n = nrm[..., :3].copy()
    n = bleed(n, alpha)
    # Godot reads red as +x and green as "up the screen" (-y)
    nimg = np.dstack([n[..., 0] * 0.5 + 0.5, -n[..., 1] * 0.5 + 0.5, n[..., 2] * 0.5 + 0.5, np.ones_like(alpha)])
    to8 = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    return to8(col), to8(nimg)


def save_strip(frames, name):
    cols = [f[0] for f in frames]
    nrms = [f[1] for f in frames]
    w, h = cols[0].size
    a = Image.new("RGBA", (w * len(frames), h))
    b = Image.new("RGBA", (w * len(frames), h))
    for i in range(len(frames)):
        a.paste(cols[i], (i * w, 0))
        b.paste(nrms[i], (i * w, 0))
    os.makedirs(OUT, exist_ok=True)
    a.save(os.path.join(OUT, name + ".png"), optimize=True)
    b.save(os.path.join(OUT, name + "_n.png"), optimize=True)
    print("  sprites/%s.png  %dx%d (%d frame%s)" % (name, w * len(frames), h, len(frames), "s" if len(frames) > 1 else ""))


# ---------------------------------------------------------------- the models

def legion_materials(phase=0.0, burn=0.0, track_y=14.44, track_hw=4.56):
    coat = (0.37, 0.39, 0.28)
    dark = tuple(c * 0.72 for c in coat)
    trim = (0.75, 0.62, 0.32)
    b = burn
    mats = {
        "hull": {"pattern": "plates", "col": coat, "scale": 9.0, "wear": 0.55, "dirt": 0.45},
        "hull_dark": {"pattern": "plates", "col": dark, "scale": 7.0, "wear": 0.5, "dirt": 0.55},
        "turret": {"pattern": "plates", "col": tuple(c * 1.1 for c in coat), "scale": 7.5, "wear": 0.5, "dirt": 0.15},
        "grille": {"pattern": "grille", "cols": [tuple(c * 0.75 for c in coat), (0.05, 0.05, 0.04)], "scale": 1.1, "wear": 0.3},
        "track": {"pattern": "track", "cols": [(0.17, 0.16, 0.15), (0.31, 0.30, 0.28), (0.05, 0.05, 0.045)],
                  "scale": 4.0, "p0": (phase, track_y, track_hw), "dirt": 0.75},
        "wheel": {"pattern": "metal", "col": (0.2, 0.2, 0.19), "wear": 0.3, "dirt": 0.6},
        "steel": {"pattern": "metal", "col": (0.23, 0.23, 0.22), "wear": 0.3, "dirt": 0.2},
        "gun": {"pattern": "metal", "col": (0.36, 0.37, 0.33), "wear": 0.2, "shine": 0.35},
        "gun_dark": {"pattern": "metal", "col": (0.11, 0.11, 0.105), "shine": 0.15},
        "lens": {"pattern": "lens", "col": (0.2, 0.3, 0.32), "shine": 0.3},
        "lamp": {"pattern": "lens", "col": (0.95, 0.92, 0.72), "emit": 0.2, "shine": 1.0},
        "glow": {"pattern": "glow", "col": (1.0, 0.5, 0.2), "emit": 0.45},
        "exhaust_glow": {"pattern": "glow", "col": (0.75, 0.3, 0.1), "emit": 0.35},
        "soot": {"pattern": "plain", "col": (0.07, 0.065, 0.06)},
        "jerry": {"pattern": "plain", "col": (0.30, 0.32, 0.22), "wear": 0.5},
        "wood": {"pattern": "metal", "col": (0.30, 0.22, 0.14), "wear": 0.2},
        "tarp": {"pattern": "cloth", "cols": [(0.34, 0.32, 0.23), (0.17, 0.13, 0.09)], "scale": 4.0},
        "brass": {"pattern": "metal", "col": trim, "shine": 0.5},
        "sunburst": {"pattern": "sunburst", "cols": [coat, trim], "scale": 3.4},
    }
    if b > 0:
        for m in mats.values():
            m["burn"] = b
            m["emit"] = 0.0
            m["wear"] = max(m.get("wear", 0), 0.8)
    return mats


def vigil_hull(m, phase=0.0, wreck=False):
    """The Vigil Tank's hull: slab sides, a sloped glacis, riveted plates, an engine deck with
    its grille and twin exhaust stacks, fenders over the tracks with stowage strapped on,
    caged headlamps, spare track links and the sunburst on the glacis."""
    L, W = 62.0, 38.0
    tw = W * 0.24
    yc = W / 2 - tw / 2
    hw = W / 2 - tw * 0.55
    for s in (-1, 1):
        y = s * yc
        # the track: links running round an oval
        m.prism_xz([(-31, 3.8), (-29.6, 1.2), (-27, 0), (27, 0), (29.6, 1.2), (31, 4.2), (29.8, 7.6), (27.2, 9.2),
                    (-27.2, 9.2), (-29.8, 7.4)], y - tw / 2, y + tw / 2, "track")
        # drive sprocket (front) and idler (back), showing beyond the fenders
        for x in (27.0, -27.0):
            m.cyl((x, y - tw / 2 - 0.4, 4.6), (x, y + tw / 2 + 0.4, 4.6), 4.3, "wheel")
            m.cyl((x, y + s * (tw / 2 + 0.4), 4.6), (x, y + s * (tw / 2 + 1.1), 4.6), 1.8, "steel")
        # the fender over the inner part of the track, bent down at the front and back
        if not (wreck and s > 0):
            fy0, fy1 = (y - tw / 2 - 0.6, y + tw * 0.12) if s > 0 else (y - tw * 0.12, y + tw / 2 + 0.6)
            m.box((-26.5, fy0, 9.7), (24.5, fy1, 10.4), "hull_dark")
            m.convex([(x, yy, z) for yy in (fy0, fy1) for x, z in ((24.5, 9.7), (24.5, 10.4), (29.5, 7.6), (29.5, 6.9))], "hull_dark")
            m.convex([(x, yy, z) for yy in (fy0, fy1) for x, z in ((-26.5, 9.7), (-26.5, 10.4), (-30.0, 8.6), (-30.0, 7.9))], "hull_dark")
        else:
            # a torn stub where the fender was
            m.convex([(x, yy, z) for yy in (y - tw / 2 - 0.6, y - tw * 0.1) for x, z in ((-8, 9.7), (-8, 10.4), (2, 10.4), (6, 9.7))], "hull_dark")
    # the hull: one slab with the glacis sloping down to the nose
    m.prism_xz([(-29.0, 3.0), (-30.5, 12.5), (17.0, 14.0), (30.5, 7.5), (30.5, 4.0), (27.0, 2.5), (-27.0, 2.5)], -hw, hw, "hull")
    # the side armour: a thick plate along each side above the fenders, a lit top edge
    for s in (-1, 1):
        m.box((-28.5, s * hw - 0.9 if s > 0 else -hw - 0.2, 10.0), (16.0, s * hw + 0.2 if s > 0 else -hw + 0.9, 13.6), "hull", chamfer=0.4)
    # the engine deck: grille, armoured louvres, two exhaust stacks at the corners
    m.box((-28.5, -9.0, 12.0), (-15.5, 9.0, 13.45), "grille")
    m.box((-28.5, -9.8, 12.0), (-15.0, -9.0, 13.8), "hull", chamfer=0.3)
    m.box((-28.5, 9.0, 12.0), (-15.0, 9.8, 13.8), "hull", chamfer=0.3)
    m.box((-14.6, -8.0, 12.6), (-12.2, 8.0, 13.6), "hull_dark", chamfer=0.4)  # the hinge of the engine covers
    for s in (-1, 1):
        y = s * 11.8
        if wreck:
            m.cyl((-28.0, y, 8.0), (-28.0, y, 14.0), 1.9, "soot")
        else:
            m.cyl((-28.0, y, 8.0), (-28.0, y, 15.6), 1.9, "steel")
            m.cyl((-28.0, y, 15.6), (-28.0, y, 15.8), 0.9, "exhaust_glow")
            m.cyl((-28.0, y, 15.0), (-28.0, y, 15.5), 2.15, "soot")
    # the driver's hatch and vision blocks
    m.cyl((12.0, -6.5, 13.4), (12.0, -6.5, 14.5), 3.5, "hull")
    m.cyl((12.0, -6.5, 14.5), (12.0, -6.5, 14.8), 1.2, "steel")
    m.box((14.0, -9.2, 13.6), (15.4, -3.8, 14.7), "steel", chamfer=0.3)
    m.box((14.3, -8.6, 14.2), (15.6, -4.4, 14.6), "lens")
    # the hull stubber's ball mount on the glacis (the gun itself is drawn by the game: it traverses)
    m.ellipsoid((22.0, 9.0, 12.2), (3.0, 3.0, 2.3), "steel", ry=25)
    # headlamps in cages, tow hooks
    for s in (-1, 1):
        y = s * 11.2
        m.cyl((29.6, y, 8.6), (31.4, y, 8.6), 1.7, "steel")
        if not wreck:
            m.cyl((31.4, y, 8.6), (31.7, y, 8.6), 1.4, "lamp")
        m.capsule((30.0, y - 2.0, 10.8), (32.0, y, 10.8), 0.25, "steel")
        m.capsule((30.0, y + 2.0, 10.8), (32.0, y, 10.8), 0.25, "steel")
        m.box((30.2, s * 5.5 - 1.0, 3.5), (32.2, s * 5.5 + 1.0, 5.5), "steel", chamfer=0.4)
    # spare track links hung on the glacis
    slope = math.degrees(math.atan2(6.5, 13.5))
    for k in range(3):
        x = 19.2 + k * 3.1
        z = 14.0 - (x - 17.0) * 6.5 / 13.5
        with m.group((x, -7.5, z), ry=slope):
            m.box((-1.25, -3.0, 0.0), (1.25, 3.0, 0.9), "track")
    # the sunburst of the Dominion, painted on the glacis
    with m.group((24.5, 6.0, 14.0 - (24.5 - 17.0) * 6.5 / 13.5), ry=slope):
        m.cyl((0, 0, -0.3), (0, 0, 0.06), 3.4, "sunburst")
    if wreck:
        return
    # stowage on the fenders: jerrycans, a toolbox, a rolled tarpaulin, a tow cable
    for k in range(2):
        x = -12.0 + k * 4.8
        m.box((x - 2.0, 11.0, 10.4), (x + 2.0, 13.8, 14.6), "jerry", chamfer=0.5)
    m.box((2.0, -14.4, 10.4), (11.5, -11.0, 13.0), "wood", chamfer=0.4)
    m.capsule((-24.0, -12.6, 12.2), (-11.0, -12.6, 12.2), 1.75, "tarp")
    m.capsule((-7.0, 12.4, 11.0), (8.0, 12.4, 11.0), 0.7, "steel")
    m.capsule((-7.0, 13.6, 11.0), (8.0, 13.6, 11.0), 0.7, "steel")


def vigil_turret(m, wreck=False):
    """The Vigil's turret, centred on its pivot: a slab-sided octagon with a heavy mantlet, the
    lumen lance (a long projector with focusing rings and a flared emitter), the commander's
    cupola, smoke dischargers and a stowage bin on the back."""
    r = 38.0 * 0.36
    oct_ = [(1.05, -0.62), (1.05, 0.62), (0.55, 0.95), (-0.9, 0.9), (-1.05, 0.55), (-1.05, -0.55), (-0.9, -0.9), (0.55, -0.95)]
    m.cyl((0, 0, 12.8), (0, 0, 14.6), r * 0.82, "steel")  # the turret ring
    m.prism_xy([(x * r, y * r) for x, y in oct_], 14.2, 21.6, "turret", inset=2.4)
    # the mantlet round the lance
    m.box((11.5, -6.6, 14.6), (16.8, 6.6, 20.8), "turret", chamfer=1.4)
    m.cyl((15.0, 0, 17.8), (20.5, 0, 17.8), 3.4, "gun_dark")
    # the lance: barrel, focusing rings (each with a glowing band), the emitter
    m.cyl((16.0, 0, 17.8), (42.5, 0, 17.8), 2.7, "gun")
    m.box((22.0, -0.8, 19.9), (40.0, 0.8, 20.9), "gun_dark", chamfer=0.3)  # the cable run along the top
    for f in (0.35, 0.55, 0.75):
        x = 5.5 + (45.7 - 5.5) * f
        m.cyl((x - 0.9, 0, 17.8), (x + 0.9, 0, 17.8), 3.9, "gun_dark")
        if not wreck:
            m.cyl((x - 0.3, 0, 17.8), (x + 0.3, 0, 17.8), 4.0, "glow")
    m.frustum((41.6, 0, 17.8), (47.6, 0, 17.8), 2.8, 4.9, "gun", sides=16)
    m.cyl((47.0, 0, 17.8), (47.9, 0, 17.8), 4.2, "gun_dark")
    # the commander's cupola with periscopes, the loader's hatch, a sight
    m.cyl((-3.4, 4.8, 20.8), (-3.4, 4.8, 23.2), 4.4, "turret")
    m.cyl((-3.4, 4.8, 23.2), (-3.4, 4.8, 23.9), 3.5, "hull" if not wreck else "soot")
    for k in range(6):
        a = k * math.tau / 6 + 0.3
        cx, cy = -3.4 + math.cos(a) * 4.1, 4.8 + math.sin(a) * 4.1
        with m.group((cx, cy, 22.4), rz=math.degrees(a)):
            m.box((-0.5, -0.8, 0), (0.6, 0.8, 1.1), "lens")
    m.cyl((-4.5, -5.2, 21.0), (-4.5, -5.2, 21.8), 3.1, "turret")
    m.box((4.5, -9.0, 21.0), (8.0, -6.0, 23.0), "turret", chamfer=0.4)
    m.box((7.6, -8.6, 21.6), (8.2, -6.4, 22.6), "lens")
    # smoke dischargers on the cheeks, angled out and up
    for s in (-1, 1):
        for k in range(3):
            x = r * (0.35 - k * 0.22)
            m.cyl((x, s * r * 0.86, 18.0), (x, s * r * 1.06, 19.6), 0.95, "steel")
            m.cyl((x, s * r * 1.06, 19.6), (x, s * r * 1.08, 19.75), 0.6, "soot")
    # the stowage bin on the back with a tarp over it, an aerial mount
    m.box((-18.2, -9.2, 15.2), (-13.6, 9.2, 19.8), "hull_dark" if not wreck else "soot", chamfer=0.5)
    if not wreck:
        m.capsule((-17.0, -8.0, 20.4), (-17.0, 8.0, 20.4), 1.5, "tarp")
    m.cyl((-11.0, -5.5, 21.0), (-11.0, -5.5, 22.8), 0.8, "steel")


# name -> (materials, part builders, rects). Rects are what the game draws each image over.
VIGIL_HULL_RECT = (-34.0, -21.0, 34.0, 21.0)
VIGIL_TURRET_RECT = (-20.0, -17.0, 50.0, 17.0)


def bake_vigil(pool, q):
    print("vigil:")
    frames = []
    for k in range(4):  # the tracks' links move a quarter of a pitch each frame
        m = Model(legion_materials(phase=-float(k)))
        vigil_hull(m)
        frames.append(to_images(*bake(m, VIGIL_HULL_RECT, pool=pool, **q)[:2]))
    save_strip(frames, "vigil_hull")
    m = Model(legion_materials())
    vigil_turret(m)
    save_strip([to_images(*bake(m, VIGIL_TURRET_RECT, pool=pool, **q)[:2])], "vigil_turret")
    m = Model(legion_materials(burn=0.9))
    vigil_hull(m, wreck=True)
    save_strip([to_images(*bake(m, VIGIL_HULL_RECT, pool=pool, **q)[:2])], "vigil_wreck")
    m = Model(legion_materials(burn=0.9))
    vigil_turret(m, wreck=True)
    save_strip([to_images(*bake(m, VIGIL_TURRET_RECT, pool=pool, **q)[:2])], "vigil_wreck_turret")
    print("  hull rect", VIGIL_HULL_RECT, " turret rect", VIGIL_TURRET_RECT)


MODELS = {"vigil": bake_vigil}


def main():
    build_lib()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    q = {"ss": 2, "ao": 6} if quick else {"ss": 3, "ao": 16}
    with Pool(os.cpu_count()) as pool:
        for name in (args or MODELS):
            MODELS[name](pool, q)


if __name__ == "__main__":
    main()
