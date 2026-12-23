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

MAXPL = 40
CONVEX, ELLIPSOID, CAPSULE, CYLINDER, SHELL = 0, 1, 2, 3, 4
PATTERNS = {"plain": 0, "plates": 1, "camo": 2, "track": 3, "grille": 4, "metal": 5, "sunburst": 6,
            "lens": 7, "glow": 8, "cloth": 9, "tread": 10, "chain": 11, "scroll": 12}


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

    def shell(self, a, b, ra, rb, mat, up=(0, 0, 1), p=3, ends=6, clip=(-1.0, 1.0)):
        """A rounded, tapering plate or limb from a to b: ra and rb are its half width and half
        height at each end, `up` the way its height points. p: 2 = round in section, higher =
        boxier; ends: how square its ends are; clip: cut it off flat part way along (-1..1)."""
        a, b, up = self._w(a), self._w(b), self.R @ np.asarray(up, float)
        ax = b - a
        half = np.linalg.norm(ax) / 2
        ax = ax / (2 * half)
        w = np.cross(up, ax)
        w /= np.linalg.norm(w)
        Rw = np.column_stack([ax, w, np.cross(ax, w)])
        size = np.array([half, (ra[0] + rb[0]) / 2, (ra[1] + rb[1]) / 2])
        taper = [(rb[k] - ra[k]) / (rb[k] + ra[k]) for k in (0, 1)]
        c = (a + b) / 2
        ext = np.abs(Rw) @ (size * np.array([1, 1 + abs(taper[0]), 1 + abs(taper[1])]))
        self.prims.append({"type": SHELL, "mat": self._mat(mat), "c": c, "m": np.diag(1 / size) @ Rw.T,
                           "shape": taper + [p, ends, clip[0], clip[1]], "lo": c - ext, "hi": c + ext})

    def emblem(self, r, mat, thick=0.36, turn=0.0):
        """A painted disc (radius r) lying flat in the group's frame at its origin, with a
        pattern centred on it (the sunburst, the broken chain)."""
        c = self._w((0, 0, 0))
        name = "%s#%d" % (mat, len(self.prims))
        self.materials[name] = dict(self.materials[mat], p0=(float(c[0]), float(c[1]), float(c[2])), p1=(turn, 0, 0), scale=r)
        self.cyl((0, 0, -thick), (0, 0, 0.06), r, name)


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
        elif p["type"] in (ELLIPSOID, SHELL):
            for j, v in enumerate(p.get("shape", ())):
                q.pl[j] = float(v)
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
    # and a faint highlight along the top edges, where the surface drops away
    crest = np.zeros_like(h)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0), (0, -2), (0, 2)):
        nb = np.roll(np.roll(h, dy, 0), dx, 1)
        crest = np.maximum(crest, np.clip((h - nb - 0.25) / 1.5, 0, 1) * (1.0 if abs(dx) + abs(dy) == 1 else 0.5))
    shade = (1.0 - 0.5 * step) * (1.0 + 0.22 * crest * (alpha > 0.5))
    return rgb * shade[..., None]


def to_images(rgba, nrm, gain=1.0):
    alpha = rgba[..., 3]
    # faces tilted away from the overhead light darker, so slopes read as slopes
    tilt = np.clip(nrm[..., 2], 0, 1)
    rgb = rgba[..., :3] * (gain * 1.1 * (0.55 + 0.45 * tilt ** 2))[..., None]
    rgb = edges(rgb, alpha, nrm[..., 3])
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


SHADOW_UPP = 0.4   # map units a pixel in the height images (shadows are soft, so they can be coarse)
SHADOW_PAD = 30.0  # map units of clear space round them, for the shadow to fall into (any heading)
HEIGHT_MAX = 64.0  # map units: full red in a height image


def save_height(rgba, nrm, rect, px, name):
    """The height image the game casts sun shadows from (scripts/sun_shadow.gdshader): red = height,
    alpha = solid, at SHADOW_UPP units a pixel with SHADOW_PAD of clear space all round."""
    alpha = rgba[..., 3]
    h = np.where(alpha > 0.5, np.clip(nrm[..., 3], 0, HEIGHT_MAX), 0.0)
    x0, y0, x1, y1 = rect
    pad = int(round(SHADOW_PAD / px))
    hp = np.pad(h, pad)
    ap = np.pad(alpha, pad)
    W = int(round((x1 - x0 + 2 * SHADOW_PAD) / SHADOW_UPP))
    H = int(round((y1 - y0 + 2 * SHADOW_PAD) / SHADOW_UPP))
    hi = Image.fromarray((hp / HEIGHT_MAX * 255).astype(np.uint8), "L").resize((W, H), Image.BOX)
    ai = Image.fromarray((np.clip(ap, 0, 1) * 255).astype(np.uint8), "L").resize((W, H), Image.BOX)
    # where only part of a pixel is solid, its height is the solid part's (not dragged down by the empty part)
    hv = np.asarray(hi, np.float32); av = np.asarray(ai, np.float32)
    hv = np.where(av > 0, np.minimum(hv * 255.0 / np.maximum(av, 1), 255), 0)
    img = np.dstack([hv, np.zeros_like(hv), np.zeros_like(hv), av]).astype(np.uint8)
    Image.fromarray(img, "RGBA").save(os.path.join(OUT, name + "_h.png"), optimize=True)
    write_heights({name: float(hv.max()) / 255.0 * HEIGHT_MAX})


HEIGHTS_GD = os.path.join(os.path.dirname(OUT), "scripts", "sprite_heights.gd")


def write_heights(new):
    """Keeps scripts/sprite_heights.gd up to date: the tallest point of each height image (map
    units), so the game's sun shadows only look as far as anything can cast."""
    import re
    old = {}
    if os.path.exists(HEIGHTS_GD):
        old = {k: float(v) for k, v in re.findall(r'"([^"]+)": ([0-9.]+)', open(HEIGHTS_GD).read())}
    old.update(new)
    body = ",\n".join('\t"%s": %.1f' % (k, old[k]) for k in sorted(old))
    with open(HEIGHTS_GD, "w") as f:
        f.write("class_name SpriteHeights\nextends RefCounted\n## Written by tools/sprites/bake.py: the tallest point of each sprite's height image\n"
                "## (sprites/<name>_h.png), in map units before scaling. SunShadow looks no further than this.\n\n"
                "const TALLEST := {\n" + body + "\n}\n")


# ---------------------------------------------------------------- the models

FACTION_COLOURS = {
    "legion": {"coat": (0.37, 0.39, 0.28), "armour": (0.25, 0.26, 0.21), "trim": (0.75, 0.62, 0.32)},
    "sworn": {"coat": (0.45, 0.11, 0.10), "armour": (0.30, 0.07, 0.07), "trim": (0.86, 0.72, 0.42)},
}


def materials(faction="legion", phase=0.0, burn=0.0, track_y=14.44, track_hw=4.56):
    fc = FACTION_COLOURS[faction]
    coat, trim = fc["coat"], fc["trim"]
    dark = tuple(c * 0.72 for c in coat) if faction == "legion" else fc["armour"]
    sworn = faction == "sworn"
    mats = {
        "hull": {"pattern": "plates", "col": coat, "scale": 7.0 if sworn else 9.0, "wear": 0.4 if sworn else 0.55,
                 "dirt": 0.4 if sworn else 0.45, "shine": 0.12 if sworn else 0.0},
        "hull_dark": {"pattern": "plates", "col": dark, "scale": 7.0, "wear": 0.5, "dirt": 0.55},
        "turret": {"pattern": "plates", "col": tuple(min(1.0, c * 1.1) for c in coat), "scale": 7.5, "wear": 0.45, "dirt": 0.15,
                   "shine": 0.12 if sworn else 0.0},
        "grille": {"pattern": "grille", "cols": [tuple(c * 0.75 for c in coat), (0.05, 0.05, 0.04)], "scale": 1.1, "wear": 0.3},
        "track": {"pattern": "track", "cols": [(0.17, 0.16, 0.15), (0.31, 0.30, 0.28), (0.05, 0.05, 0.045)],
                  "scale": 4.0, "p0": (phase, track_y, track_hw), "dirt": 0.75},
        "tyre": {"pattern": "tread", "col": (0.15, 0.14, 0.13), "scale": 2.0, "p0": (phase, 0, 0), "dirt": 0.7},
        "wheel": {"pattern": "metal", "col": (0.2, 0.2, 0.19), "wear": 0.3, "dirt": 0.6},
        "steel": {"pattern": "metal", "col": (0.23, 0.23, 0.22), "wear": 0.3, "dirt": 0.2},
        "gun": {"pattern": "metal", "col": (0.36, 0.37, 0.33), "wear": 0.2, "shine": 0.35},
        "gun_dark": {"pattern": "metal", "col": (0.11, 0.11, 0.105), "shine": 0.15},
        "fin": {"pattern": "metal", "col": (0.16, 0.15, 0.15), "shine": 0.2},
        "lens": {"pattern": "lens", "col": (0.2, 0.3, 0.32), "shine": 0.3},
        "lamp": {"pattern": "lens", "col": (0.95, 0.92, 0.72), "emit": 0.2, "shine": 1.0},
        "glow": {"pattern": "glow", "col": (1.0, 0.5, 0.2), "emit": 0.45},
        "exhaust_glow": {"pattern": "glow", "col": (0.75, 0.3, 0.1), "emit": 0.35},
        "vent_glow": {"pattern": "glow", "col": (0.85, 0.32, 0.08), "emit": 0.4},
        "red_glow": {"pattern": "glow", "col": (1.0, 0.22, 0.1), "emit": 0.6},
        "blue_glow": {"pattern": "glow", "col": (0.55, 0.85, 1.0), "emit": 0.5},
        "soot": {"pattern": "plain", "col": (0.07, 0.065, 0.06)},
        "jerry": {"pattern": "plain", "col": (0.30, 0.32, 0.22), "wear": 0.5},
        "wood": {"pattern": "metal", "col": (0.30, 0.22, 0.14), "wear": 0.2},
        "tarp": {"pattern": "cloth", "cols": [(0.34, 0.32, 0.23), (0.17, 0.13, 0.09)], "scale": 4.0},
        "brass": {"pattern": "metal", "col": trim, "shine": 0.15},
        "gold": {"pattern": "metal", "col": tuple(c * 0.85 for c in trim), "shine": 0.12, "wear": 0.15},
        "bone": {"pattern": "plain", "col": (0.82, 0.78, 0.66), "shine": 0.2, "wear": 0.25, "dirt": 0.3},
        "scroll": {"pattern": "scroll", "cols": [(0.88, 0.82, 0.66), (0.25, 0.15, 0.1)]},
        "seal": {"pattern": "plain", "col": (0.5, 0.05, 0.04), "shine": 0.4},
        "armour": {"pattern": "plain", "col": fc["armour"], "shine": 0.25},
        "sunburst": {"pattern": "sunburst", "cols": [coat, trim], "scale": 3.4},
        "chain": {"pattern": "chain", "cols": [coat, trim], "scale": 3.0},
    }
    if burn > 0:
        for m in mats.values():
            m["burn"] = burn
            m["emit"] = 0.0
            m["shine"] = 0.0
            m["wear"] = max(m.get("wear", 0), 0.8)
    return mats


def tracks(m, L, W, h=9.2, wreck=False, skirts=False):
    """Both tracks (links running round an oval) with the drive sprocket at the front and the
    idler at the back. Without skirts: fenders over the inner part (one torn off on a wreck)."""
    tw = W * 0.24
    yc = W / 2 - tw / 2
    x = L / 2
    k = h / 9.2
    for s in (-1, 1):
        y = s * yc
        m.prism_xz([(-x, 3.8 * k), (-x + 1.4, 1.2 * k), (-x + 4, 0), (x - 4, 0), (x - 1.4, 1.2 * k), (x, 4.2 * k),
                    (x - 1.2, h - 1.6 * k), (x - 3.8, h), (-x + 3.8, h), (-x + 1.2, h - 1.8 * k)], y - tw / 2, y + tw / 2, "track")
        for wx in (x - 4.0, -x + 4.0):
            m.cyl((wx, y - tw / 2 - 0.4, 4.6 * k), (wx, y + tw / 2 + 0.4, 4.6 * k), 4.3 * k, "wheel")
            m.cyl((wx, y + s * (tw / 2 + 0.4), 4.6 * k), (wx, y + s * (tw / 2 + 1.1), 4.6 * k), 1.8 * k, "steel")
        if skirts:
            continue
        fz = h + 0.5
        if not (wreck and s > 0):
            fy0, fy1 = (y - tw / 2 - 0.6, y + tw * 0.12) if s > 0 else (y - tw * 0.12, y + tw / 2 + 0.6)
            m.box((-x + 4.5, fy0, fz), (x - 6.5, fy1, fz + 0.7), "hull_dark")
            m.convex([(xx, yy, z) for yy in (fy0, fy1) for xx, z in ((x - 6.5, fz), (x - 6.5, fz + 0.7), (x - 1.5, fz - 2.1), (x - 1.5, fz - 2.8))], "hull_dark")
            m.convex([(xx, yy, z) for yy in (fy0, fy1) for xx, z in ((-x + 4.5, fz), (-x + 4.5, fz + 0.7), (-x + 1.0, fz - 1.1), (-x + 1.0, fz - 1.8))], "hull_dark")
        else:
            m.convex([(xx, yy, z) for yy in (y - tw / 2 - 0.6, y - tw * 0.1) for xx, z in ((-8, fz), (-8, fz + 0.7), (2, fz + 0.7), (6, fz))], "hull_dark")
    return tw, yc


def sworn_skirts(m, L, W, h=11.3, studs=True, emblem_x=None, wreck=False):
    """Armoured skirts over the Sworn's tracks: crimson plates on a gold edging, gold studs along
    them, the broken chain on each."""
    tw = W * 0.24
    yc = W / 2 - tw / 2
    for s in (-1, 1):
        y = s * yc
        if wreck and s > 0:
            m.box((-L * 0.42, y - tw / 2 - 0.3, 3.0), (-L * 0.05, y + tw / 2 + 0.3, h - 0.5), "hull", chamfer=0.8)
            continue
        m.box((-L * 0.42, y - tw / 2 - 0.3, 3.0), (L * 0.42, y + tw / 2 + 0.3, h - 0.5), "gold", chamfer=0.6)
        m.box((-L * 0.42 + 0.7, y - tw / 2 + 0.4, 3.0), (L * 0.42 - 0.7, y + tw / 2 - 0.4, h), "hull", chamfer=0.9)
        if studs:
            n = int(L * 0.84 / 6.0)
            for k in range(n + 1):
                xx = -L * 0.42 + 2.5 + k * (L * 0.84 - 5.0) / max(n, 1)
                if emblem_x is not None and abs(xx - emblem_x) < 4.5:
                    continue
                m.ellipsoid((xx, y + s * (tw / 2 - 1.1), h), (0.55, 0.55, 0.4), "gold")
        if emblem_x is not None:
            with m.group((emblem_x, y, h)):
                m.emblem(tw * 0.36, "chain")
    return tw, yc


def vigil_hull(m, wreck=False):
    """The Vigil Tank's hull: slab sides, a sloped glacis, riveted plates, an engine deck with
    its grille and twin exhaust stacks, fenders over the tracks with stowage strapped on,
    caged headlamps, spare track links and the sunburst on the glacis."""
    L, W = 62.0, 38.0
    tw = W * 0.24
    yc = W / 2 - tw / 2
    hw = W / 2 - tw * 0.55
    tracks(m, L, W, wreck=wreck)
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
        m.emblem(3.4, "sunburst")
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


def drudge_hull(m, wreck=False):
    """The Drudge Carrier: a tall olive box on tracks, two big roof hatches over the troop
    compartment, a ramp at the back, the engine grille and the stubber's ring mount up front,
    grenade launchers on the front corners and the sunburst on the nose."""
    L, W = 50.0, 30.0
    tw, yc = tracks(m, L, W, h=8.5, wreck=wreck)
    hw = W / 2 - tw * 0.55
    m.prism_xz([(-23.5, 2.5), (-25.0, 15.4), (14.0, 16.0), (25.0, 9.0), (25.0, 4.0), (22.0, 2.3), (-22.0, 2.3)], -hw, hw, "hull")
    for s in (-1, 1):  # thick side plates with lit top edges
        y0, y1 = (hw - 0.9, hw + 0.2) if s > 0 else (-hw - 0.2, -hw + 0.9)
        m.box((-23.8, y0, 9.5), (13.5, y1, 16.0), "hull", chamfer=0.4)
    # the troop compartment's roof hatches, each with a handle
    for s in (-1, 1):
        m.box((-20.0, s * 5.2 - 3.6, 15.4), (-4.0, s * 5.2 + 3.6, 16.6), "hull" if not wreck else "soot", chamfer=0.6)
        if not wreck:
            m.capsule((-14.5, s * 5.2, 16.8), (-9.5, s * 5.2, 16.8), 0.35, "steel")
            for hx in (-18.5, -5.5):
                m.box((hx - 0.6, s * 5.2 - s * 3.9 - 0.6, 15.8), (hx + 0.6, s * 5.2 - s * 3.9 + 0.6, 16.4), "steel")
    # the ramp at the back, hinged at the bottom
    m.box((-25.9, -hw + 1.0, 3.0), (-24.7, hw - 1.0, 14.6), "hull_dark", chamfer=0.3)
    m.capsule((-25.6, -hw + 1.5, 3.2), (-25.6, hw - 1.5, 3.2), 0.9, "steel")
    # engine grille (front right), driver's hatch and vision blocks, the stubber's ring mount
    m.box((3.5, 2.5, 15.2), (12.5, 10.0, 16.5), "grille")
    m.cyl((3.0, -6.0, 15.4), (3.0, -6.0, 16.6), 3.0, "hull")
    m.box((14.0, -9.0, 15.0), (15.2, -3.0, 16.4), "lens")
    m.cyl((10.0, -7.0, 15.4), (10.0, -7.0, 17.0), 3.3, "steel")
    m.cyl((10.0, -7.0, 17.0), (10.0, -7.0, 17.3), 2.4, "gun_dark")
    # grenade launchers: three tubes on each front corner, angled forward and up
    for s in (-1, 1):
        for k in range(3):
            y = s * (hw - 1.4 - k * 1.5)
            m.cyl((12.0, y, 15.6), (14.6, y, 17.4), 0.7, "steel")
            m.cyl((14.6, y, 17.4), (14.75, y, 17.5), 0.45, "soot")
    # headlamps in cages, tow hooks, the sunburst on the nose
    slope = math.degrees(math.atan2(7.0, 11.0))
    for s in (-1, 1):
        y = s * 9.0
        m.cyl((24.4, y, 8.2), (26.0, y, 8.2), 1.5, "steel")
        if not wreck:
            m.cyl((26.0, y, 8.2), (26.3, y, 8.2), 1.25, "lamp")
        m.capsule((24.6, y - 1.8, 10.2), (26.6, y, 10.2), 0.25, "steel")
        m.capsule((24.6, y + 1.8, 10.2), (26.6, y, 10.2), 0.25, "steel")
        m.box((25.0, s * 4.5 - 1.0, 3.5), (27.0, s * 4.5 + 1.0, 5.5), "steel", chamfer=0.4)
    with m.group((19.5, 0.0, 16.0 - (19.5 - 14.0) * 7.0 / 11.0), ry=slope):
        m.emblem(3.6, "sunburst")
    if wreck:
        return
    # stowage: jerrycans and a tarp roll on the fenders, a silencer, the aerial
    for k in range(2):
        x = -18.0 + k * 4.6
        m.box((x - 1.9, yc - 2.2, 9.0), (x + 1.9, yc + 0.9, 13.0), "jerry", chamfer=0.5)
    m.capsule((-19.0, -yc + 0.5, 10.6), (-6.0, -yc + 0.5, 10.6), 1.6, "tarp")
    m.capsule((-2.0, yc - 0.6, 10.4), (10.0, yc - 0.6, 10.4), 1.3, "steel")
    m.capsule((-12.5, -hw + 2.0, 16.0), (-21.5, -hw - 6.0, 27.0), 0.22, "gun_dark")


def glacis_nose(m, L, hw, deck, wreck=False):
    """The Sworn's nose: a sloped glacis plate from the deck down to the front, edged in gold,
    with two small red lamps."""
    gx0, gx1 = L * 0.25, L * 0.42 + 1.2
    m.convex([(gx0, -hw + 0.6, deck + 0.3), (gx0, hw - 0.6, deck + 0.3), (L * 0.36, -hw * 0.62, 7.0), (L * 0.36, hw * 0.62, 7.0),
              (gx1, -hw * 0.45, 5.6), (gx1, hw * 0.45, 5.6), (gx1, -hw * 0.45, 3.0), (gx1, hw * 0.45, 3.0),
              (gx0, -hw + 0.6, 3.0), (gx0, hw - 0.6, 3.0)], "hull")
    m.capsule((gx1 + 0.1, -hw * 0.45, 5.6), (gx1 + 0.1, hw * 0.45, 5.6), 0.35, "gold")
    for sy in (-1, 1):
        m.capsule((L * 0.36, sy * hw * 0.62, 7.0), (gx1 + 0.1, sy * hw * 0.45, 5.6), 0.3, "gold")
        m.cyl((gx1 - 0.6, sy * hw * 0.25, 5.2), (gx1 + 0.4, sy * hw * 0.25, 5.2), 0.8, "red_glow" if not wreck else "soot")


def sworn_hull(m, L, W, wreck=False, h=14.0, carrier=False, emblem_x=0.0):
    """The Sworn's hull: a narrow crimson hull between gold-edged skirts, sloped sides with
    gold filigree ribs, a pointed bone prow, glowing vents at the back and an oath scroll on the
    deck."""
    tw, yc = tracks(m, L, W, h=8.5, skirts=True)
    sworn_skirts(m, L, W, h=h - 2.7, emblem_x=emblem_x, wreck=wreck)
    hw = W / 2 - tw * 0.8
    outline = [(-L / 2 + 3, -hw), (L * 0.25, -hw), (L * 0.42, -hw * 0.55), (L * 0.42, hw * 0.55), (L * 0.25, hw),
               (-L / 2 + 3, hw), (-L / 2, hw - 3), (-L / 2, -hw + 3)]
    m.prism_xy(outline, 2.5, h, "hull", inset=1.8)
    # gold filigree ribs down the sloped sides, a gold rail along the top edges
    for s in (-1, 1):
        for k in range(4):
            x = -L * 0.3 + k * L * 0.15
            m.capsule((x, s * (hw - 0.2), h - 3.5), (x + 2.2, s * (hw - 1.6), h - 0.2), 0.32, "gold")
        m.capsule((-L / 2 + 3.5, s * (hw - 1.8), h), (L * 0.24, s * (hw - 1.8), h), 0.3, "gold")
    glacis_nose(m, L, hw, h, wreck)
    # glowing vents at the back
    for k in range(3):
        y = -hw * 0.6 + k * hw * 0.6
        m.box((-L / 2 + 2.6, y - 1.7, h - 0.8), (-L / 2 + 10.0, y + 1.7, h + 0.25), "soot" if wreck else "hull_dark", chamfer=0.25)
        if not wreck:
            m.box((-L / 2 + 3.4, y - 1.0, h - 0.6), (-L / 2 + 9.2, y + 1.0, h + 0.32), "vent_glow")
    if wreck:
        return tw, yc, hw
    # the oath scroll on the deck: parchment between two rollers, a wax seal
    sx0, sx1 = -L * 0.2, L * 0.02
    sy = hw * 0.1 + 2.6
    m.box((sx0, sy - 2.3, h - 0.2), (sx1, sy + 2.3, h + 0.35), "scroll")
    for x in (sx0, sx1):
        m.capsule((x, sy - 2.8, h + 0.6), (x, sy + 2.8, h + 0.6), 1.0, "bone")
    m.ellipsoid((sx1 - 2.0, sy + 1.6, h + 0.45), (0.9, 0.9, 0.35), "seal")
    if carrier:
        # the troop doors on the roof, the vision slits glowing red along the sides
        m.box((-L * 0.24 - 0.5, -hw * 0.75 - 0.5, h - 0.3), (L * 0.06 + 0.5, -0.1, h + 0.5), "gold", chamfer=0.3)
        m.box((-L * 0.24, -hw * 0.75, h - 0.3), (L * 0.06, -0.6, h + 0.75), "turret", chamfer=0.5)
        m.box((-L * 0.09 - 0.2, -hw * 0.75 + 0.3, h + 0.5), (-L * 0.09 + 0.2, -0.9, h + 0.85), "gun_dark")
        for s in (-1, 1):
            m.box((-L * 0.1, s * (hw - 1.2) - 0.35, h - 1.6), (L * 0.05, s * (hw - 1.2) + 0.35, h - 0.9), "red_glow")
    return tw, yc, hw


def sloped_skirts(m, L, W, h, emblem_x=None, wreck=False):
    """The Pilgrim's armour skirts: sloping in towards the top, their outer corners cut away at
    the front and back, crimson on a gold edging, gold studs along the top, the broken chain."""
    tw = W * 0.24
    yc = W / 2 - tw / 2
    x0, x1 = -L * 0.42, L * 0.42
    for s in (-1, 1):
        y = s * yc
        yi, yo = y - s * (tw / 2 + 0.3), y + s * (tw / 2 + 0.3)
        if wreck and s > 0:
            x1w = -L * 0.05
            m.prism_xy([(x0, yi), (x1w, yi), (x1w, yo), (x0 + 3.0, yo), (x0, yo - s * 2.6)], 3.0, h - 0.5, "hull", inset=1.2)
            continue
        def outline(e):
            return [(x0 - e, yi), (x1 + e, yi), (x1 + e, yo - s * 2.8), (x1 - 4.5, yo + s * e), (x0 + 3.5, yo + s * e), (x0 - e, yo - s * 2.6)]
        m.prism_xy(outline(0.35), 3.0, h - 0.6, "gold", inset=2.0)
        m.prism_xy(outline(-0.35), 3.0, h, "hull", inset=2.3)
        n = int(L * 0.84 / 6.0)
        for k in range(n + 1):
            xx = x0 + 3.5 + k * (L * 0.84 - 8.5) / max(n, 1)
            if emblem_x is not None and abs(xx - emblem_x) < 4.5:
                continue
            m.ellipsoid((xx, y + s * (tw / 2 - 2.9), h - 0.05), (0.55, 0.55, 0.4), "gold")
        if emblem_x is not None:
            with m.group((emblem_x, y - s * 0.4, h)):
                m.emblem(tw * 0.3, "chain")
    return tw, yc


def pilgrim_hull(m, wreck=False):
    """The Pilgrim Carrier: deep red with bone trim. Sloped, cut-cornered skirts; a lower hull
    with sloping sides; on top of it a narrower raised casemate, sloped all round and tapered at
    both ends; the pointed bone prow, glowing vents, the oath scroll, troop doors and the rotor
    cannon's mount on the roof."""
    L, W = 52.0, 32.0
    h = 14.5          # the casemate's roof
    hl = h - 3.4      # the lower hull's deck
    tw, yc = tracks(m, L, W, h=8.5, skirts=True)
    sloped_skirts(m, L, W, h=hl - 0.4, emblem_x=L * 0.27, wreck=wreck)
    hw = W / 2 - tw * 0.8
    lower = [(-L / 2 + 3, -hw), (L * 0.25, -hw), (L * 0.42, -hw * 0.55), (L * 0.42, hw * 0.55), (L * 0.25, hw),
             (-L / 2 + 3, hw), (-L / 2, hw - 3), (-L / 2, -hw + 3)]
    m.prism_xy(lower, 2.5, hl, "hull", inset=1.6)
    # the casemate: narrower, its sides sloping in to the roof
    uw = hw - 1.4
    upper = [(-L / 2 + 5.5, -uw), (L * 0.18, -uw), (L * 0.33, -uw * 0.45), (L * 0.33, uw * 0.45), (L * 0.18, uw),
             (-L / 2 + 5.5, uw), (-L / 2 + 3.5, uw - 2.2), (-L / 2 + 3.5, -uw + 2.2)]
    m.prism_xy(upper, hl - 0.2, h, "turret", inset=2.4)
    top = uw - 2.4    # the roof's half width
    # a gold rail round the foot of the casemate, gold filigree ribs up its sloped sides, a rail along the roof's edges
    for s in (-1, 1):
        m.capsule((-L / 2 + 5.5, s * (uw + 0.1), hl), (L * 0.18, s * (uw + 0.1), hl), 0.32, "gold")
        for k in range(4):
            x = -L * 0.3 + k * L * 0.13
            m.capsule((x, s * (uw - 0.1), hl + 0.2), (x + 1.4, s * (top + 0.1), h - 0.1), 0.3, "gold")
        m.capsule((-L / 2 + 7.0, s * (top - 0.2), h), (L * 0.16, s * (top - 0.2), h), 0.26, "gold")
        # vision slits glowing red in the casemate's sloped sides
        if not wreck:
            m.box((-L * 0.12, s * (uw - 1.1) - 0.3, hl + 1.0), (L * 0.04, s * (uw - 1.1) + 0.3, hl + 1.6), "red_glow")
    glacis_nose(m, L, hw, hl, wreck)
    # glowing vents on the lower deck behind the casemate, and on the roof
    for k in range(3):
        y = -hw * 0.55 + k * hw * 0.55
        m.box((-L / 2 + 0.8, y - 1.3, hl - 0.6), (-L / 2 + 3.2, y + 1.3, hl + 0.3), "soot" if wreck else "hull_dark", chamfer=0.25)
        if not wreck:
            m.box((-L / 2 + 1.2, y - 0.8, hl - 0.4), (-L / 2 + 2.8, y + 0.8, hl + 0.37), "vent_glow")
    for k in range(2):
        y = -1.8 + k * 3.6
        m.box((-L / 2 + 7.5, y - 1.2, h - 0.6), (-L / 2 + 12.5, y + 1.2, h + 0.25), "soot" if wreck else "hull_dark", chamfer=0.25)
        if not wreck:
            m.box((-L / 2 + 8.1, y - 0.7, h - 0.4), (-L / 2 + 11.9, y + 0.7, h + 0.32), "vent_glow")
    # the rotor cannon's turret base (the barrels are drawn by the game: they traverse)
    m.cyl((8.0, 0.0, h - 0.4), (8.0, 0.0, h + 1.2), 4.6, "gold")
    m.ellipsoid((8.0, 0.0, h + 1.2), (4.0, 4.0, 2.5), "hull" if not wreck else "soot")
    if wreck:
        return
    # the troop doors on the roof's left half, the oath scroll on its right
    m.box((-L * 0.22 - 0.4, -top + 0.3, h - 0.3), (L * 0.05 + 0.4, -0.2, h + 0.5), "gold", chamfer=0.3)
    m.box((-L * 0.22, -top + 0.7, h - 0.3), (L * 0.05, -0.6, h + 0.75), "hull", chamfer=0.5)
    m.box((-L * 0.085 - 0.2, -top + 1.0, h + 0.5), (-L * 0.085 + 0.2, -0.9, h + 0.85), "gun_dark")
    sx0, sx1 = -L * 0.2, L * 0.0
    sy = top * 0.5 + 0.2
    m.box((sx0, sy - 1.9, h - 0.2), (sx1, sy + 1.9, h + 0.35), "scroll")
    for x in (sx0, sx1):
        m.capsule((x, sy - 2.3, h + 0.6), (x, sy + 2.3, h + 0.6), 0.9, "bone")
    m.ellipsoid((sx1 - 2.0, sy + 1.2, h + 0.45), (0.8, 0.8, 0.35), "seal")


def verdict_hull(m, wreck=False):
    """The Verdict Tank's hull: low and broad, gold-edged skirts, the bone prow, vents, the
    oath scroll, and a rotor cannon in a sponson on the left skirt."""
    L, W = 64.0, 40.0
    sworn_hull(m, L, W, wreck=wreck, h=13.5, emblem_x=-L * 0.1)
    m.cyl((18.0, -13.0, 10.4), (18.0, -13.0, 12.0), 4.4, "gold")
    m.ellipsoid((18.0, -13.0, 12.0), (3.9, 3.9, 2.4), "hull" if not wreck else "soot")


def verdict_turret(m, wreck=False):
    """The Verdict's turret: a faceted gothic dome on a gold rim, red sensor lenses, and the
    fusion cannon with heat-sink fins and glowing coils."""
    r = 40.0 * 0.36
    rim = [((r + 0.7) * math.cos(math.pi / 8 + i * math.tau / 8), (r + 0.7) * math.sin(math.pi / 8 + i * math.tau / 8)) for i in range(8)]
    m.prism_xy(rim, 12.8, 14.4, "gold")
    pts = []
    for i in range(8):
        a = math.pi / 8 + i * math.tau / 8
        pts.append((r * math.cos(a), r * math.sin(a), 14.0))
        b = i * math.tau / 8
        pts.append((r * 0.8 * math.cos(b), r * 0.8 * math.sin(b), 18.6))
        pts.append((r * 0.36 * math.cos(a), r * 0.36 * math.sin(a), 21.4))
    m.convex(pts, "turret")
    m.cyl((0, 0, 21.0), (0, 0, 21.9), r * 0.25, "gold")
    for s in (-1, 1):
        m.ellipsoid((r * 0.6, s * r * 0.3, 19.1), (1.3, 1.3, 0.9), "soot" if wreck else "red_glow")
    # the fusion cannon
    m.box((10.5, -5.6, 14.4), (16.5, 5.6, 19.6), "turret", chamfer=1.2)
    b0, b1 = 5.76, 46.4
    m.cyl((12.0, 0, 17.0), (45.0, 0, 17.0), 3.0, "gun_dark")
    for k in range(5):
        x = b0 + (b1 - b0) * (0.25 + k * 0.12)
        m.box((x - 0.45, -5.0, 13.8), (x + 0.45, 5.0, 20.2), "fin")
    for f in (0.3, 0.54, 0.78):
        x = b0 + (b1 - b0) * f
        m.cyl((x - 0.5, 0, 17.0), (x + 0.5, 0, 17.0), 3.7, "fin" if wreck else "blue_glow")
    m.cyl((44.5, 0, 17.0), (47.2, 0, 17.0), 4.1, "fin")
    m.cyl((47.2, 0, 17.0), (47.5, 0, 17.0), 2.5, "fin" if wreck else "blue_glow")
    # a reliquary box on the back of the dome
    m.box((-r - 2.6, -5.0, 14.4), (-r + 2.0, 5.0, 18.0), "hull_dark", chamfer=0.6)
    if not wreck:
        m.capsule((-r - 0.5, -4.2, 18.4), (-r - 0.5, 4.2, 18.4), 0.9, "bone")


def outrider_hull(m, wreck=False):
    """The Outrider: a low crimson wedge on four big treaded wheels, an open cab with the
    driver's helm, a nose cowl, bull bar and lamps, and a roll cage over the back."""
    L, W = 34.0, 22.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            if wreck and sx < 0 and sy > 0:
                m.cyl((sx * L * 0.3, sy * 7.2, 5.0), (sx * L * 0.3, sy * 8.6, 5.0), 1.5, "steel")  # the bare hub
                continue
            y = sy * (W / 2 - 1.0)
            m.cyl((sx * L * 0.3, y - 3.2, 5.5), (sx * L * 0.3, y + 3.2, 5.5), 5.5, "tyre")
            m.cyl((sx * L * 0.3, y + sy * 3.2, 5.5), (sx * L * 0.3, y + sy * 3.45, 5.5), 2.2, "steel")
    body = [(L * 0.5, -W * 0.22), (L * 0.5, W * 0.22), (L * 0.18, W * 0.36), (-L * 0.45, W * 0.36), (-L * 0.5, W * 0.25),
            (-L * 0.5, -W * 0.25), (-L * 0.45, -W * 0.36), (L * 0.18, -W * 0.36)]
    m.prism_xy(body, 3.2, 8.4, "hull", inset=1.0)
    # the nose cowl, sloping down to the bull bar, the cab and the driver
    m.convex([(x, y, z) for x, z in ((7.5, 8.2), (7.5, 9.8), (16.6, 7.6), (16.6, 8.2)) for y in (-4.8, 4.8)], "hull")
    m.box((0.6, -4.4, 8.2), (7.4, 4.4, 8.55), "soot")
    m.ellipsoid((3.1, 0.0, 9.6), (2.4, 2.8, 2.0), "armour" if not wreck else "soot")
    if not wreck:
        m.box((4.9, -1.3, 9.9), (5.5, 1.3, 10.35), "red_glow")
    m.capsule((17.8, -5.6, 6.0), (17.8, 5.6, 6.0), 0.55, "steel")
    for s in (-1, 1):
        m.capsule((16.4, s * 4.6, 6.0), (17.8, s * 4.6, 6.0), 0.45, "steel")
        m.cyl((15.8, s * 3.6, 7.6), (17.0, s * 3.6, 7.6), 1.15, "steel")
        if not wreck:
            m.cyl((17.0, s * 3.6, 7.6), (17.25, s * 3.6, 7.6), 0.95, "lamp")
        m.capsule((-L * 0.45, s * (W * 0.36 - 0.5), 8.4), (L * 0.18, s * (W * 0.36 - 0.5), 8.4), 0.32, "gold")
    # engine grille at the back, the roll cage over it
    m.box((-16.2, -4.0, 8.0), (-10.5, 4.0, 8.9), "grille")
    if wreck:
        m.capsule((-14.3, -6.6, 8.4), (-6.0, 6.6, 11.0), 0.45, "steel")
        return
    x0, x1, y0 = -14.3, -1.4, 6.6
    for x in (x0, x1):
        for y in (-y0, y0):
            m.capsule((x, y, 8.4), (x, y, 13.4), 0.45, "steel")
    for a, b in (((x0, -y0), (x1, -y0)), ((x0, y0), (x1, y0)), ((x0, -y0), (x0, y0)), ((x1, -y0), (x1, y0)), ((x0, -y0), (x1, y0)), ((x0, y0), (x1, -y0))):
        m.capsule((a[0], a[1], 13.4), (b[0], b[1], 13.4), 0.45, "steel")


def outrider_turret(m, wreck=False):
    """The Outrider's gunner at his pintle-mounted stubber, centred on the pintle."""
    m.cyl((0, 0, 8.6), (0, 0, 9.5), 4.6, "gun_dark")
    m.box((-4.9, -2.4, 9.6), (-3.1, 2.4, 13.0), "hull", chamfer=0.4)            # his power pack
    m.ellipsoid((-2.0, 0.0, 11.2), (2.4, 3.6, 2.0), "hull")                       # shoulders
    for s in (-1, 1):
        m.capsule((-1.2, s * 2.7, 11.6), (2.4, s * 1.2, 12.3), 0.8, "hull")       # arms to the grips
    m.ellipsoid((-1.4, 0.0, 13.6), (2.1, 1.9, 1.9), "armour")                    # his helm
    m.box((0.45, -1.0, 13.5), (0.75, 1.0, 13.9), "red_glow")                     # the eye-lenses
    m.box((1.5, -1.1, 11.4), (6.0, 1.1, 13.0), "steel", chamfer=0.3)               # the receiver
    m.cyl((5.5, 0.0, 12.3), (14.0, 0.0, 12.3), 0.85, "gun")
    m.cyl((13.0, 0.0, 12.3), (14.6, 0.0, 12.3), 1.15, "gun_dark")                  # the muzzle brake
    m.box((3.0, 1.2, 10.8), (5.6, 3.6, 12.8), "wood", chamfer=0.3)                 # the ammo box
    m.box((3.4, -3.3, 11.0), (4.1, 3.3, 15.0), "steel", chamfer=0.2)               # the gun shield


# name: faction, track/tread pitch (for the frames), hull and turret builders, and the
# rectangles (x0, y0, x1, y1) each is drawn over. These match Vehicle.SPRITES in the game.
VEHICLES = {
    "vigil": {"faction": "legion", "W": 38.0, "hull": vigil_hull, "turret": vigil_turret,
              "hull_rect": (-34.0, -21.0, 34.0, 21.0), "turret_rect": (-20.0, -17.0, 50.0, 17.0)},
    "drudge": {"faction": "legion", "W": 30.0, "hull": drudge_hull, "hull_rect": (-28.0, -19.0, 30.0, 19.0)},
    "pilgrim": {"faction": "sworn", "W": 32.0, "hull": pilgrim_hull, "hull_rect": (-29.0, -18.0, 31.0, 18.0)},
    "verdict": {"faction": "sworn", "W": 40.0, "hull": verdict_hull, "turret": verdict_turret,
                "hull_rect": (-35.0, -22.0, 37.0, 22.0), "turret_rect": (-18.0, -17.0, 50.0, 17.0)},
    "outrider": {"faction": "sworn", "W": 22.0, "hull": outrider_hull, "turret": outrider_turret, "pitch": 2.0,
                 "hull_rect": (-19.0, -14.0, 20.0, 14.0), "turret_rect": (-7.0, -6.0, 16.0, 6.0)},
}


def bake_vehicle(name, pool, q):
    v = VEHICLES[name]
    tw = v["W"] * 0.24
    mats = lambda **kw: materials(v["faction"], track_y=v["W"] / 2 - tw / 2, track_hw=tw / 2, **kw)
    pitch = v.get("pitch", 4.0)
    print(name + ":")
    frames = []
    for k in range(4):  # the tracks (or treads) move a quarter of a pitch each frame
        m = Model(mats(phase=-k * pitch / 4.0))
        v["hull"](m)
        r = bake(m, v["hull_rect"], pool=pool, **q)
        frames.append(to_images(*r[:2]))
        if k == 0:
            save_height(r[0], r[1], v["hull_rect"], 0.25, name + "_hull")
    save_strip(frames, name + "_hull")

    def one(build, rect, out, **kw):
        m = Model(mats(**kw))
        build(m, **({"wreck": True} if kw else {}))
        r = bake(m, rect, pool=pool, **q)
        save_strip([to_images(*r[:2])], out)
        save_height(r[0], r[1], rect, 0.25, out)
    one(v["hull"], v["hull_rect"], name + "_wreck", burn=0.9)
    if "turret" in v:
        one(v["turret"], v["turret_rect"], name + "_turret")
        one(v["turret"], v["turret_rect"], name + "_wreck_turret", burn=0.9)


def bake_soldier(kind, pool, q):
    import infantry
    faction, r = infantry.SOLDIERS[kind]
    gain = 1.25 if faction == "legion" else 1.15  # rounded bodies lose a lot to the slope shading
    # heavy gunners also come apart for when the gun is set up: the man alone, and the gun alone
    variants = [(None, "soldier_" + kind), ("crouch", "soldier_%s_crouch" % kind), ("prone", "soldier_%s_prone" % kind)]
    if kind in infantry.HEAVY:
        variants += [("set", "soldier_%s_set" % kind), ("gun", "hwgun_" + kind), ("prone_set", "soldier_%s_prone_set" % kind)]
    if kind == "mortar_gunner":  # and the mortar set up on its own, with him back from it
        variants += [("set", "soldier_%s_set" % kind), ("mortar", "mortar_tube"), ("prone_set", "soldier_%s_prone_set" % kind)]
    for variant, name in variants:
        m = Model(infantry.soldier_materials(faction, materials(faction)))
        infantry.build(m, kind, variant)
        rc = infantry.rect(r, prone=(variant or "").startswith("prone"))
        res = bake(m, rc, px=infantry.PX, pool=pool, ao_dist=5.0, **q)
        save_strip([to_images(*res[:2], gain=gain if variant not in ("gun", "mortar") else 1.1)], name)
        save_height(res[0], res[1], rc, infantry.PX, name)


def main():
    build_lib()
    sys.path.insert(0, HERE)
    import aircraft
    import infantry
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    q = {"ss": 2, "ao": 6} if quick else {"ss": 3, "ao": 16}
    if not args:
        args = list(VEHICLES) + ["infantry", "kestrel"]
    with Pool(os.cpu_count()) as pool:
        for name in args:
            if name == "infantry":
                for kind in infantry.SOLDIERS:
                    bake_soldier(kind, pool, q)
            elif name in infantry.SOLDIERS:
                bake_soldier(name, pool, q)
            elif name == "kestrel":
                aircraft.bake_aircraft(pool, q)
            else:
                bake_vehicle(name, pool, q)


if __name__ == "__main__":
    main()
