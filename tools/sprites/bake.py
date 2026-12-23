#!/usr/bin/env python3
"""Bakes StarFront's vehicle sprites: models built from simple solids in code, ray traced
straight down by tracer.c, written to sprites/ as a colour image and a normal map.

    python3 tools/sprites/bake.py            # every model
    python3 tools/sprites/bake.py vigil      # one model
    python3 tools/sprites/bake.py vigil --quick   # fewer samples, for a fast look
    python3 tools/sprites/bake.py infantry --variant=rise   # one picture of every soldier
    python3 tools/sprites/bake.py scenery    # the battlefield's scenery (scenery.py)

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
from scipy.ndimage import distance_transform_edt, gaussian_filter
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "sprites")
LIB = os.path.join(HERE, "tracer.so")

MAXPL = 40
CONVEX, ELLIPSOID, CAPSULE, CYLINDER, SHELL = 0, 1, 2, 3, 4
PATTERNS = {"plain": 0, "plates": 1, "camo": 2, "track": 3, "grille": 4, "metal": 5, "sunburst": 6,
            "lens": 7, "glow": 8, "cloth": 9, "tread": 10, "chain": 11, "scroll": 12, "paint": 13}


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


def scuffs(rgb, height, amount):
    """Paint worn to bare metal along raised edges, in patches (vehicles)."""
    crest = np.zeros_like(height)
    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        crest = np.maximum(crest, np.clip((height - np.roll(height, (dy, dx), (0, 1)) - 0.3) / 0.8, 0, 1))
    noise = gaussian_filter(np.random.default_rng(7).random(height.shape), 1.6)
    noise = np.clip((noise - noise.mean()) / noise.std() * 0.8 + 0.35, 0, 1)
    k = (crest * noise * amount)[..., None]
    lum = np.maximum(rgb.mean(-1, keepdims=True) * 1.5, 0.2)
    return rgb * (1 - k) + lum * np.array([1.0, 0.95, 0.87]) * k


def to_images(rgba, nrm, gain=1.0, depth=0.45, worn=0.0):
    """The colour and normal images. depth: how much darker slopes come out than flat tops; worn:
    how much paint has gone from the edges."""
    alpha = rgba[..., 3]
    # faces tilted away from the overhead light darker, so slopes read as slopes
    tilt = np.clip(nrm[..., 2], 0, 1)
    rgb = rgba[..., :3] * (gain * 1.1 * (1.0 - depth + depth * tilt ** 2))[..., None]
    if worn > 0:
        rgb = scuffs(rgb, nrm[..., 3], worn)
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
        "shield_glow": {"pattern": "glow", "col": (0.12, 0.42, 0.95), "emit": 0.4},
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


def bake_vehicle(name, pool, q):
    """A vehicle's pictures: the hull (four frames of its tracks or wheels turning), the turret, both
    burnt out, and the hull the game cuts battle damage from (<name>_hurt)."""
    import vehicles
    v = vehicles.VEHICLES[name]
    pitch = v.get("pitch", vehicles.PITCH)
    print(name + ":")

    def model(build, roll=0.0, wreck=False, hurt=False, steered="wheel" in v):
        m = Model(vehicles.vehicle_materials(v["faction"], materials(v["faction"], burn=0.9 if wreck else 0.0)))
        m.roll, m.wreck, m.hurt, m.kept = roll, wreck, hurt, set()
        m.steered = steered and not wreck
        build(m)
        return m

    def one(rect, out, models, whole=None, heights=True):
        frames = []
        for k, m in enumerate(models):
            r = bake(m, rect, px=vehicles.PX, pool=pool, ao_dist=14.0, **q)
            frames.append(to_images(*r[:2], gain=1.32 if v["faction"] == "legion" else 1.5, depth=0.6, worn=0.5))
            if k == 0:
                if whole is not None:  # (the shadow and outline take in the front wheels)
                    r = bake(whole, rect, px=vehicles.PX, pool=pool, ao_dist=14.0, ss=2, ao=1)
                if heights:
                    save_height(r[0], r[1], rect, vehicles.PX, out)
        save_strip(frames, out)

    hr = v["hull_rect"]
    one(hr, name + "_hull", [model(v["hull"], roll=k * pitch / 4.0) for k in range(4)],
        model(v["hull"], steered=False) if "wheel" in v else None)
    if "wheel" in v:
        one(v["wheel_rect"], name + "_wheel", [model(v["wheel"], roll=k * pitch / 4.0) for k in range(4)], heights=False)
    one(hr, name + "_wreck", [model(v["hull"], wreck=True)])
    one((hr[0] - vehicles.HURT_TAIL, hr[1] - vehicles.HURT_SIDE, hr[2], hr[3] + vehicles.HURT_SIDE), name + "_hurt", [model(v["hull"], hurt=True)],
        model(v["hull"], hurt=True, steered=False) if "wheel" in v else None)
    if "turret" in v:
        one(v["turret_rect"], name + "_turret", [model(v["turret"])])
        one(v["turret_rect"], name + "_wreck_turret", [model(v["turret"], wreck=True)])


def bake_gun(name, pool, q):
    """One of the guns mounted on a hull (it turns on its own): sprites/vgun_<name>.png."""
    import vehicles
    faction, build = vehicles.GUNS[name]
    m = Model(vehicles.vehicle_materials(faction, materials(faction)))
    m.roll, m.wreck, m.hurt, m.kept = 0.0, False, False, set()
    build(m)
    r = bake(m, vehicles.GUN_RECTS.get(name, vehicles.GUN_RECT), px=vehicles.PX, pool=pool, ao_dist=8.0, **q)
    save_strip([to_images(*r[:2], gain=1.32 if faction == "legion" else 1.5, depth=0.6, worn=0.5)], "vgun_" + name)


def bake_soldier(kind, pool, q):
    import infantry
    faction, r = infantry.SOLDIERS[kind]
    gain = 1.25 if faction == "legion" else 1.15  # rounded bodies lose a lot to the slope shading
    # heavy gunners also come apart for when the gun is set up: the man alone, and the gun alone
    variants = [(None, "soldier_" + kind), ("crouch", "soldier_%s_crouch" % kind), ("rise", "soldier_%s_rise" % kind), ("prone", "soldier_%s_prone" % kind)]
    if kind in infantry.HEAVY:
        variants += [("set", "soldier_%s_set" % kind), ("gun", "hwgun_" + kind), ("prone_set", "soldier_%s_prone_set" % kind)]
    if kind == "mortar_gunner":  # and the mortar set up on its own, with him back from it
        variants += [("set", "soldier_%s_set" % kind), ("mortar", "mortar_tube"), ("prone_set", "soldier_%s_prone_set" % kind)]
    only = [a[10:] for a in sys.argv if a.startswith("--variant=")]  # just this one of each kind's pictures
    for variant, name in [v for v in variants if not only or v[0] in only]:
        m = Model(infantry.soldier_materials(faction, materials(faction)))
        infantry.build(m, kind, variant)
        rc = infantry.rect(r, prone=(variant or "").startswith("prone"))
        res = bake(m, rc, px=infantry.PX, pool=pool, ao_dist=5.0, **q)
        save_strip([to_images(*res[:2], gain=gain if variant not in ("gun", "mortar") else 1.1)], name)
        save_height(res[0], res[1], rc, infantry.PX, name)


def bake_arms(pool, q):
    """The sword arms' pieces: sprites/arm_<faction>_upper.png and _fore.png."""
    import infantry
    for faction in infantry.ARM_LENGTH:
        for k, part in enumerate(("upper", "fore")):
            m = Model(infantry.soldier_materials(faction, materials(faction)))
            infantry.sword_arm(m, faction, part == "fore")
            r = bake(m, infantry.arm_rect(infantry.ARM_LENGTH[faction][k]), px=infantry.PX, pool=pool, ao_dist=5.0, **q)
            save_strip([to_images(*r[:2], gain=1.25 if faction == "legion" else 1.15)], "arm_%s_%s" % (faction, part))


def main():
    build_lib()
    sys.path.insert(0, HERE)
    import aircraft
    import giants
    import infantry
    import scenery
    import vehicles
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    q = {"ss": 2, "ao": 6} if quick else {"ss": 3, "ao": 16}
    if not args:
        args = ["vehicles", "giants", "infantry", "kestrel", "scenery"]
    with Pool(os.cpu_count()) as pool:
        for name in args:
            if name == "vehicles":
                for kind in vehicles.VEHICLES:
                    bake_vehicle(kind, pool, q)
                for gun in vehicles.GUNS:
                    bake_gun(gun, pool, q)
            elif name == "giants" or name in giants.GIANTS:
                for kind in giants.GIANTS if name == "giants" else [name]:
                    giants.bake_giant(kind, pool, q)
            elif name in vehicles.GUNS:
                bake_gun(name, pool, q)
            elif name == "infantry":
                for kind in infantry.SOLDIERS:
                    bake_soldier(kind, pool, q)
                bake_arms(pool, q)
            elif name == "arms":
                bake_arms(pool, q)
            elif name in infantry.SOLDIERS:
                bake_soldier(name, pool, q)
            elif name == "scenery":
                scenery.build(pool, q)
            elif name == "kestrel":
                aircraft.bake_aircraft(pool, q)
            else:
                bake_vehicle(name, pool, q)


if __name__ == "__main__":
    main()
