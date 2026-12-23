"""The battlefield's scenery, as models for the sprite baker (`bake.py scenery`, about a minute; needs
the vehicles' pictures in sprites/, for the old wrecks).

Everything goes on one sheet: sprites/scenery.png (colour) and sprites/scenery_h.png (height, encoded as
MapPainter.ground_height does), with scripts/scenery.gd listing where each thing is. MapPainter lays them on
the map and HeightPainter lays the same things' heights in the same places; scripts/map_compose.gdshader
then works out the shadows and shading, so nothing here has a direction to its light and it can all be
turned any way. The roofs use some too.

Units and axes are bake.py's: x right, y down the screen, z up, 16 units to a cell. Things are modelled lower than
life: shadows look best if nothing stands much over 15.
"""
import math
import os
import random

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

import bake as B

PX = 1.0 / 3.0     # map units a pixel (the map itself is painted at 2 pixels a unit)
GROUND, PER_UNIT = 0.30, 0.045   # as in MapPainter: height value of the ground, and of a unit above it
SHEET = 1024

MATS = {
    "stone": {"pattern": "paint", "col": (0.40, 0.385, 0.36), "scale": 7.0, "dirt": 0.3},
    "stone_hi": {"pattern": "paint", "col": (0.47, 0.455, 0.42), "scale": 7.0, "dirt": 0.15},
    "stone_lo": {"pattern": "paint", "col": (0.31, 0.295, 0.27), "scale": 6.0, "dirt": 0.4},
    "bronze": {"pattern": "paint", "col": (0.27, 0.31, 0.25), "scale": 5.0, "wear": 0.2, "shine": 0.04},
    "brick": {"pattern": "paint", "col": (0.33, 0.19, 0.145), "scale": 4.0, "dirt": 0.35},
    "brick_lo": {"pattern": "paint", "col": (0.23, 0.14, 0.11), "scale": 4.0, "dirt": 0.35},
    "wood": {"pattern": "metal", "col": (0.29, 0.225, 0.155), "wear": 0.12, "dirt": 0.25},
    "wood_hi": {"pattern": "metal", "col": (0.36, 0.29, 0.205), "wear": 0.1, "dirt": 0.2},
    "wood_lo": {"pattern": "metal", "col": (0.185, 0.14, 0.1), "dirt": 0.25},
    "iron": {"pattern": "paint", "col": (0.25, 0.25, 0.245), "scale": 5.0, "wear": 0.45, "dirt": 0.2},
    "iron_hi": {"pattern": "paint", "col": (0.36, 0.355, 0.34), "scale": 5.0, "wear": 0.4, "dirt": 0.1, "shine": 0.03},
    "iron_lo": {"pattern": "paint", "col": (0.14, 0.138, 0.135), "scale": 5.0, "wear": 0.3, "dirt": 0.2},
    "rust": {"pattern": "paint", "col": (0.27, 0.165, 0.105), "scale": 3.0, "wear": 0.6, "dirt": 0.2},
    "tank": {"pattern": "paint", "col": (0.35, 0.335, 0.3), "scale": 9.0, "wear": 0.65, "dirt": 0.2},
    "green": {"pattern": "paint", "col": (0.225, 0.25, 0.2), "scale": 5.0, "wear": 0.5, "dirt": 0.2},
    "tan": {"pattern": "paint", "col": (0.31, 0.275, 0.21), "scale": 5.0, "wear": 0.5, "dirt": 0.2},
    "steel": {"pattern": "metal", "col": (0.42, 0.41, 0.39), "wear": 0.3, "shine": 0.08},
    "brass": {"pattern": "metal", "col": (0.33, 0.265, 0.155), "wear": 0.3, "dirt": 0.2, "shine": 0.03},
    "sack": {"pattern": "cloth", "cols": [(0.385, 0.345, 0.26)], "scale": 50.0, "dirt": 0.25},
    "sack2": {"pattern": "cloth", "cols": [(0.34, 0.315, 0.25)], "scale": 50.0, "dirt": 0.35},
    "tie": {"pattern": "plain", "col": (0.2, 0.17, 0.12)},
    "blanket": {"pattern": "cloth", "cols": [(0.27, 0.245, 0.215)], "scale": 60.0, "dirt": 0.2},
    "linen": {"pattern": "cloth", "cols": [(0.5, 0.48, 0.42)], "scale": 60.0, "dirt": 0.2},
    "tarp": {"pattern": "cloth", "cols": [(0.24, 0.25, 0.19), (0.12, 0.1, 0.08)], "scale": 9.0, "dirt": 0.2},
    "paper": {"pattern": "plain", "col": (0.56, 0.535, 0.46), "dirt": 0.1},
    "dark": {"pattern": "plain", "col": (0.035, 0.032, 0.03)},
    "sooty": {"pattern": "plain", "col": (0.075, 0.07, 0.065)},
    "glass": {"pattern": "paint", "col": (0.13, 0.155, 0.17), "scale": 3.0, "shine": 0.05, "dirt": 0.2},
    "bottle": {"pattern": "plain", "col": (0.16, 0.2, 0.13), "shine": 0.1},
    "ember": {"pattern": "glow", "col": (0.75, 0.3, 0.09), "emit": 0.5},
    "lead": {"pattern": "paint", "col": (0.34, 0.345, 0.35), "scale": 6.0},
    "lead_lo": {"pattern": "paint", "col": (0.25, 0.255, 0.26), "scale": 6.0},
    "mud": {"pattern": "paint", "col": (0.24, 0.205, 0.165), "scale": 3.0},
    "leaf1": {"pattern": "plain", "col": (0.25, 0.275, 0.165)},
    "leaf2": {"pattern": "plain", "col": (0.315, 0.32, 0.19)},
    "leaf3": {"pattern": "plain", "col": (0.37, 0.33, 0.2)},
    "leaf4": {"pattern": "plain", "col": (0.17, 0.195, 0.125)},
    "twig": {"pattern": "plain", "col": (0.2, 0.155, 0.11)},
}

THINGS = []  # (name, w, h, builder(m, rng))


def thing(name, w, h, copies=1):
    def deco(f):
        for k in range(copies):
            THINGS.append((name + (str(k) if copies > 1 else ""), w, h, f, k))
        return f
    return deco


# ---------------------------------------------------------------- pieces

def chunk(m, r, at, size, mat, flat=0.6):
    """A broken lump of concrete: the hull of a few points round it."""
    pts = []
    for _ in range(11):
        v = np.array([r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)])
        v = v / np.abs(v).max() * r.uniform(0.7, 1)
        pts.append(v * (size, size * r.uniform(0.6, 0.95), size * flat))
    with m.group(at, rx=r.uniform(-25, 25), ry=r.uniform(-25, 25), rz=r.uniform(0, 360)):
        m.convex(pts, mat)


def rod(m, r, a, b, rad, mat, bend=1.0):
    mid = [(p + q) / 2 + r.uniform(-bend, bend) for p, q in zip(a, b)]
    m.capsule(a, mid, rad, mat)
    m.capsule(mid, b, rad, mat)


def plank(m, x0, x1, y, w, z, t, mat, skew=0.0):
    m.box((x0, y - w / 2, z), (x1, y + w / 2, z + t), mat, chamfer=0.2)


def leaves(m, r, clumps, n):
    """Foliage: small leaves all over a few rounded clumps, darker low down and inside."""
    for cx, cy, cz, cr in clumps:
        m.ellipsoid((cx, cy, cz), (cr * 0.8, cr * 0.8, cr * 0.7), "leaf4")
    for _ in range(n):
        cx, cy, cz, cr = r.choice(clumps)
        a, u = r.uniform(0, 2 * math.pi), r.uniform(-0.1, 1)
        s = math.sqrt(max(0, 1 - u * u))
        k = cr * r.uniform(0.75, 1.12)
        p = (cx + math.cos(a) * s * k, cy + math.sin(a) * s * k, max(0.3, cz + u * k * 0.85))
        mat = r.choice(["leaf4", "leaf1", "leaf1"] if u < 0.45 else ["leaf1", "leaf1", "leaf2", "leaf2", "leaf3"])
        L = r.uniform(0.6, 1.25)
        m.ellipsoid(p, (L, L * 0.55, 0.16), mat, rx=r.uniform(-45, 45), ry=r.uniform(-45, 45), rz=r.uniform(0, 360))


# ---------------------------------------------------------------- growing things

@thing("bush", 26, 26, 5)
def bush(m, r, k):
    n = 4 + k % 3
    cl = [(r.uniform(-5, 5), r.uniform(-5, 5), r.uniform(2, 3.6), r.uniform(3.2, 5.0)) for _ in range(n)]
    for _ in range(9):
        a = r.uniform(0, 6.28)
        rod(m, r, (0, 0, 1), (math.cos(a) * r.uniform(6, 11), math.sin(a) * r.uniform(6, 11), r.uniform(1, 5)), 0.2, "twig")
    leaves(m, r, cl, 620)


@thing("hedge", 22, 22, 3)
def hedge(m, r, k):
    cl = [(x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5), r.uniform(3.5, 5), r.uniform(3.2, 4.3)) for x in (-4.5, 0, 4.5) for y in (-3.5, 3.5)]
    leaves(m, r, cl, 700)


@thing("tuft", 9, 9, 3)
def tuft(m, r, k):
    for _ in range(34):
        a, L = r.uniform(0, 6.28), r.uniform(1.5, 4.2)
        b = (math.cos(a) * 0.6, math.sin(a) * 0.6, 0.2)
        rod(m, r, b, (math.cos(a) * L, math.sin(a) * L, r.uniform(0.6, 2.4)), 0.17, r.choice(["leaf3", "leaf3", "leaf2", "leaf1"]), 0.3)


# ---------------------------------------------------------------- ruin

@thing("rubble", 28, 28, 6)
def rubble(m, r, k):
    lobes = [(r.uniform(-4, 4), r.uniform(-4, 4)) for _ in range(3)]
    for x, y in lobes:
        m.ellipsoid((x, y, -2.2), (7.5, 6.5, 3.0), "mud", rz=r.uniform(0, 180))
    for _ in range(150):
        x, y = r.choice(lobes)
        x, y = x + r.gauss(0, 3.7), y + r.gauss(0, 3.7)
        a, d = math.atan2(y, x), min(math.hypot(x, y), 12.6)
        s = r.uniform(0.5, 1.4) if r.random() < 0.72 else r.uniform(1.6, 3.3)
        z = max(0.1, 2.4 * (1 - d / 11)) + s * 0.25
        chunk(m, r, (math.cos(a) * d, math.sin(a) * d, z), s, r.choice(["stone", "stone", "stone_lo", "stone_hi", "stone_lo"]))
    for _ in range(4):
        a, d = r.uniform(0, 6.28), r.uniform(2, 9)
        with m.group((math.cos(a) * d, math.sin(a) * d, 1.6), rx=r.uniform(-20, 20), rz=r.uniform(0, 360)):
            m.box((-1.7, -0.8, 0), (1.7, 0.8, 1.0), "brick", chamfer=0.15)
    for _ in range(k % 3):
        a, b = r.uniform(0, 6.28), r.uniform(0, 6.28)
        p = (math.cos(a) * 5, math.sin(a) * 5, 2)
        rod(m, r, p, (p[0] + math.cos(b) * 6, p[1] + math.sin(b) * 6, r.uniform(1.5, 4)), 0.22, "rust", 0.8)


@thing("chunk", 11, 11, 8)
def chunks(m, r, k):
    chunk(m, r, (0, 0, 1.4), r.uniform(2.6, 3.8), ["stone", "stone_hi", "stone_lo"][k % 3], 0.55)
    for _ in range(7):
        a, d = r.uniform(0, 6.28), r.uniform(3, 4.6)
        chunk(m, r, (math.cos(a) * d, math.sin(a) * d, 0.3), r.uniform(0.35, 0.9), "stone_lo")


@thing("pebbles", 20, 20, 4)
def pebbles(m, r, k):
    for _ in range(46):
        a, d = r.uniform(0, 6.28), abs(r.gauss(0, 4.2))
        if d < 9.3:
            chunk(m, r, (math.cos(a) * d, math.sin(a) * d, 0.15), r.uniform(0.3, 0.75) if r.random() < 0.85 else r.uniform(0.9, 1.5), r.choice(["stone_lo", "stone_lo", "stone", "mud", "brick_lo"]))


# ---------------------------------------------------------------- low cover

@thing("bag", 9, 7, 4)
def bag(m, r, k):
    with m.group((0, 0, 1.9), rz=r.uniform(-5, 5)):
        mat = "sack" if k % 2 == 0 else "sack2"
        m.shell((-3.7, 0, 0), (3.5, 0, 0), (2.5, 1.7), (2.35 + r.uniform(-0.3, 0.2), 1.5), mat, p=3, ends=4)
        m.ellipsoid((r.uniform(-1, 1), r.uniform(-0.5, 0.5), 0.5), (2.4, 1.7, 1.45), mat)
        m.capsule((-3.3, -1.0, 0.8), (-3.3, 1.0, 0.8), 0.2, "tie")
        m.shell((3.2, 0, 0.1), (4.1, 0.2, 0.1), (0.9, 0.7), (1.3, 0.4), mat, p=2, ends=2)


@thing("hedgehog", 17, 17, 2)
def hedgehog(m, r, k):
    c = (0, 0, 4.2)
    for i in range(3):
        a = i * math.pi / 3 + r.uniform(-0.15, 0.15)
        t = (0.55, -0.4, 0.15)[i]
        with m.group(c, ry=-math.degrees(math.asin(t)) if i != 2 else 0, rz=math.degrees(a)):
            m.box((-7.6, -0.8, -0.25), (7.6, 0.8, 0.25), "rust", chamfer=0.1)
            m.box((-7.6, -0.2, 0.2), (7.6, 0.2, 1.1), "iron")
    m.box((-1.5, -1.5, 4), (1.5, 1.5, 6), "rust", chamfer=0.4)
    for _ in range(5):
        a = r.uniform(0, 6.28)
        m.capsule((math.cos(a) * 1.6, math.sin(a) * 1.6, 5), (math.cos(a + 1.6) * 1.8, math.sin(a + 1.6) * 1.8, 5.6), 0.22, "steel")


@thing("plank", 20, 4, 4)
def plankth(m, r, k):
    a, b = -9.2 + r.uniform(0, 1.5), 9.2 - r.uniform(0, 1.5)
    mat = ["wood", "wood_hi", "wood_lo", "iron"][k]
    pts = [(a, -1.3, 1.6), (a + r.uniform(0, 1), 1.3, 1.6), (b, -1.2, 1.6), (b - r.uniform(0, 2), 1.3, 1.6)]
    m.convex(pts + [(x, y * 0.85, 2.7) for x, y, _ in pts], mat)
    for x in (-6.5, 6.3):
        m.cyl((x, 0.3, 2.4), (x, 0.3, 2.85), 0.3, "iron_lo")


@thing("wire", 18, 12, 2)
def wire(m, r, k):
    prev = None
    n, turns = 150, 5.0
    for i in range(n + 1):
        t = i / n
        a = t * turns * 2 * math.pi
        rad = 3.4 + 0.5 * math.sin(a * 0.37 + k)
        p = (-8 + 16 * t + math.cos(a) * 1.7, math.sin(a) * rad, 3.6 + math.cos(a) * 2.9)
        if prev:
            m.capsule(prev, p, 0.17, "iron" if i % 9 else "rust")
        prev = p
        if i % 6 == 0:
            for s in (-1, 1):
                m.capsule(p, (p[0] + s * 0.6, p[1] + 0.55, p[2] + 0.4), 0.13, "iron_hi")
    m.capsule((-8.5, 0, 4), (8.5, 0.4, 4), 0.15, "iron")
    for x in (-4, 4):
        m.capsule((x - 0.6, 0.3, 0), (x, 0, 6.5), 0.4, "rust")


def crate_at(m, r, at, s, h, rz, mat="wood", opened=False):
    with m.group(at, rz=rz):
        m.box((-s / 2, -s / 2, 0), (s / 2, s / 2, h - 0.5), "wood_lo")
        if opened:
            m.box((-s / 2 + 0.7, -s / 2 + 0.7, h - 0.6), (s / 2 - 0.7, s / 2 - 0.7, h - 0.4), "dark")
        else:
            n = max(3, int(s / 1.7))
            for i in range(n):
                y0 = -s / 2 + s * i / n
                m.box((-s / 2, y0 + 0.08, h - 0.6), (s / 2, y0 + s / n - 0.08, h + r.uniform(-0.08, 0.08)), r.choice([mat, mat, "wood_hi"]), chamfer=0.1)
        for y in (-s / 2 + 0.55, s / 2 - 0.55):
            m.box((-s / 2 - 0.1, y - 0.55, h - 0.4), (s / 2 + 0.1, y + 0.55, h + 0.55), "wood", chamfer=0.12)
        for x in (-s / 2 + 0.55, s / 2 - 0.55):
            m.box((x - 0.55, -s / 2 - 0.1, h - 0.4), (x + 0.55, s / 2 + 0.1, h + 0.6), "wood", chamfer=0.12)
            for y in (-s / 2 + 0.55, s / 2 - 0.55):
                m.cyl((x, y, h), (x, y, h + 0.75), 0.24, "iron_lo")


@thing("crate", 13, 13, 4)
def crate(m, r, k):
    crate_at(m, r, (0, 0, 0), 8.4 - k * 0.3, 6.0 + k * 0.5, 0, ["wood", "wood_hi", "wood", "green"][k], k == 2)


def barrel_at(m, x, y, rad, h, mat, wood=False):
    if wood:
        m.frustum((x, y, 0), (x, y, h * 0.5), rad * 0.9, rad, mat)
        m.frustum((x, y, h * 0.5), (x, y, h), rad, rad * 0.86, mat)
        for i in range(5):
            w = rad * 0.3
            yy = y + (i - 2) * w
            hw = math.sqrt(max(0.05, (rad * 0.76) ** 2 - (yy - y) ** 2))
            m.box((x - hw, yy - w * 0.44, h - 0.7), (x + hw, yy + w * 0.44, h - 0.35), "wood_hi" if i % 2 else "wood")
        for a in range(16):
            t = a * math.pi / 8
            m.capsule((x + math.cos(t) * rad * 0.86, y + math.sin(t) * rad * 0.86, h), (x + math.cos(t + 0.4) * rad * 0.86, y + math.sin(t + 0.4) * rad * 0.86, h), 0.24, "iron")
    else:
        m.cyl((x, y, 0), (x, y, h - 0.35), rad, mat)
        for a in range(20):
            t = a * math.pi / 10
            m.capsule((x + math.cos(t) * rad * 0.93, y + math.sin(t) * rad * 0.93, h), (x + math.cos(t + 0.32) * rad * 0.93, y + math.sin(t + 0.32) * rad * 0.93, h), 0.28, mat)
        m.cyl((x + rad * 0.5, y + 0.2, h - 0.4), (x + rad * 0.5, y + 0.2, h + 0.1), 0.55, "iron_lo")
        m.cyl((x - rad * 0.4, y - rad * 0.3, h - 0.4), (x - rad * 0.4, y - rad * 0.3, h), 0.35, "iron_lo")


@thing("barrel", 10, 10, 4)
def barrel(m, r, k):
    barrel_at(m, 0, 0, 3.6, 7.0, ["rust", "green", "iron", "wood"][k], k == 3)


# ---------------------------------------------------------------- insides of buildings

@thing("table", 13, 13, 2)
def table(m, r, k):
    if k == 0:
        n = 7
        for i in range(n):
            w = 9.2 / n
            y = -4.6 + (i + 0.5) * w
            hw = math.sqrt(max(0.2, 4.7 ** 2 - y * y))
            m.box((-hw, y - w * 0.47, 4), (hw, y + w * 0.47, 4.9), r.choice(["wood", "wood_hi", "wood"]), chamfer=0.1)
        m.cyl((0, 0, 0), (0, 0, 4), 1.0, "wood_lo")
    else:
        for i in range(5):
            plank(m, -5.2, 5.2 - r.uniform(0, 0.4), -2.8 + i * 1.4, 1.3, 4, 0.9, r.choice(["wood", "wood_hi"]))
        for x in (-4.4, 4.4):
            for y in (-2.6, 2.6):
                m.cyl((x, y, 0), (x, y, 4), 0.5, "wood_lo")
    m.cyl((1.5, -1, 4.8), (1.5, -1, 5.9), 0.65, "steel")
    m.cyl((-1.6, 1.2, 4.8), (-1.6, 1.2, 5.15), 1.0, "linen")


@thing("chair", 7, 7)
def chair(m, r, k):
    for i in range(3):
        plank(m, -1.6, 1.6, -1.1 + i * 1.1, 1.0, 2.6, 0.5, "wood")
    m.box((-2.1, -1.7, 0), (-1.5, 1.7, 5.4), "wood_lo", chamfer=0.2)
    for y in (-1.4, 1.4):
        m.cyl((1.4, y, 0), (1.4, y, 2.6), 0.35, "wood_lo")


@thing("bed", 18, 11)
def bed(m, r, k):
    m.box((-7.5, -4, 0), (7.5, 4, 1.8), "wood_lo")
    m.box((-7.7, -4.2, 0), (-6.9, 4.2, 4.6), "wood", chamfer=0.25)
    m.box((7.0, -4.2, 0), (7.7, 4.2, 3.2), "wood", chamfer=0.25)
    m.shell((-6.8, 0, 2.2), (6.8, 0, 2.2), (3.7, 1.0), (3.7, 1.0), "linen", p=5, ends=8)
    m.shell((-3, 0.2, 2.5), (6.9, -0.1, 2.5), (4.0, 1.0), (4.2, 0.9), "blanket", p=5, ends=8)
    for i in range(6):
        x = r.uniform(-2, 6)
        m.capsule((x, -3.4, 3.2), (x + r.uniform(-2, 2), 3.2, 3.2), 0.45, "blanket")
    m.ellipsoid((-5.2, 0.2, 3.2), (1.4, 2.7, 0.8), "linen", rz=6)


@thing("dresser", 15, 8)
def dresser(m, r, k):
    m.box((-6.2, -2.4, 0), (6.2, 2.4, 6), "wood_lo")
    m.box((-6.6, -2.8, 6), (6.6, 2.7, 6.8), "wood", chamfer=0.3)
    m.cyl((3, 0, 6.8), (3, 0, 8.6), 0.8, "steel")
    m.box((-3.5, -1.2, 6.8), (-0.5, 1.0, 7.2), "paper")


@thing("stove", 11, 11)
def stove(m, r, k):
    m.box((-3.6, -3.4, 0), (3.6, 3.4, 5), "iron_lo", chamfer=0.5)
    m.box((-4, -3.8, 5), (4, 3.8, 5.7), "iron", chamfer=0.3)
    for x, y, q in ((-1.8, 1, 1.3), (1.8, 1.2, 1.1)):
        m.cyl((x, y, 5.5), (x, y, 6.0), q, "iron_lo")
    m.cyl((0.5, -2, 5), (0.5, -2, 12), 1.1, "iron")
    m.cyl((0.5, -2, 11.8), (0.5, -2, 12.1), 0.8, "dark")


@thing("shelf", 18, 8, 2)
def shelf(m, r, k):
    m.box((-7.6, -2.6, 0), (7.6, 2.4, 7), "wood_lo")
    m.box((-7.8, -2.9, 0), (7.8, -2.2, 9), "wood", chamfer=0.1)
    for x in (-7.6, 0, 7.6):
        m.box((x - 0.35, -2.7, 0), (x + 0.35, 2.6, 8.4), "wood")
    x = -7
    while x < 7:
        s = r.uniform(0.6, 1.2)
        if r.random() < 0.75 and abs(x) > 0.8:
            y = r.uniform(-1, 1.2)
            if k == 1 or r.random() < 0.4:
                m.cyl((x, y, 7), (x, y, 7 + r.uniform(0.8, 2.2)), s * 0.55, r.choice(["bottle", "steel", "brass", "linen"]))
            else:
                m.box((x - s * 0.7, y - s * 0.7, 7), (x + s * 0.7, y + s * 0.7, 7 + r.uniform(0.6, 1.8)), r.choice(["sack", "rust", "green", "paper", "wood_hi"]), chamfer=0.1)
        x += s * 1.7


@thing("counter", 18, 8)
def counter(m, r, k):
    m.box((-7.4, -2.2, 0), (7.4, 2.2, 5.2), "wood_lo")
    for i in range(3):
        plank(m, -8, 8, -1.8 + i * 1.8, 1.7, 5.2, 0.7, "wood" if i % 2 else "wood_hi")
    m.box((3, -1.4, 5.9), (6, 0.8, 7.6), "iron", chamfer=0.4)


@thing("desk", 15, 11)
def desk(m, r, k):
    for x in (-5, 3.2):
        m.box((x - 1.5, -2.8, 0), (x + 1.8, 2.8, 4.6), "wood_lo")
    for i in range(4):
        plank(m, -6.2, 6.2, -2.5 + i * 1.65, 1.6, 4.6, 0.7, r.choice(["wood", "wood_lo"]))
    for _ in range(5):
        with m.group((r.uniform(-4.5, 3), r.uniform(-1.6, 1.6), 5.4), rz=r.uniform(-40, 40)):
            m.box((-1.1, -0.8, 0), (1.1, 0.8, r.uniform(0.05, 0.4)), "paper")
    m.cyl((4.6, -1.6, 5.3), (4.6, -1.6, 7.6), 0.8, "brass")


@thing("cabinet", 15, 7)
def cabinet(m, r, k):
    for i in range(3):
        x = -4.2 + i * 4.2
        m.box((x - 2, -2.2, 0), (x + 2, 2.2, 7.5 + r.uniform(-0.3, 0.3)), "green" if i != 1 else "iron", chamfer=0.25)
        m.box((x - 0.7, 2.2, 5.5), (x + 0.7, 2.7, 6.1), "steel")


@thing("pallet", 16, 16)
def pallet(m, r, k):
    for y in (-5, 0, 5):
        m.box((-6.4, y - 0.7, 0), (6.4, y + 0.7, 1.1), "wood_lo")
    for i in range(6):
        x = -5.6 + i * 2.25
        if r.random() < 0.9:
            m.box((x - 0.85, -6.3, 1.1), (x + 0.85, 6.3 - r.uniform(0, 1), 1.8), r.choice(["wood", "wood_hi", "wood_lo"]), chamfer=0.1)


@thing("bench", 16, 7)
def bench(m, r, k):
    plank(m, -6.8, 6.8, -0.95, 1.7, 2.6, 0.6, "wood")
    plank(m, -6.8, 6.6, 0.95, 1.7, 2.6, 0.6, "wood_hi")
    for x in (-5, 5):
        m.box((x - 0.5, -1.7, 0), (x + 0.5, 1.7, 2.6), "wood_lo")


@thing("ammo", 12, 10)
def ammo(m, r, k):
    for x, y, a in ((-2, -1.5, 4), (1.4, 1.8, -12)):
        with m.group((x, y, 0), rz=a):
            m.box((-3, -1.4, 0), (3, 1.4, 2.8), "green", chamfer=0.3)
            m.box((-0.4, -1.5, 0), (0.4, 1.5, 3.1), "iron_lo")
            m.capsule((-1.6, 0, 3.1), (1.6, 0, 3.1), 0.25, "iron_hi")


@thing("machine", 18, 13)
def machine(m, r, k):
    m.box((-7, -4.6, 0), (7, 4.4, 4.2), "iron_lo", chamfer=0.4)
    m.box((-6.2, -4.2, 4), (0.5, 3.6, 7.4), "green", chamfer=0.9)
    m.cyl((3.8, -3.2, 5.6), (3.8, 2.2, 5.6), 2.0, "iron")
    m.cyl((3.8, 2.2, 5.6), (3.8, 3.2, 5.6), 3.0, "iron_hi")
    for y in (-2.6, 0, 1.4):
        m.cyl((3.8, y, 5.6), (3.8, y + 0.5, 5.6), 2.3, "steel")
    m.capsule((0.5, -2.8, 6), (3.8, -3.4, 6), 0.6, "brass")
    for i in range(3):
        m.cyl((-5 + i * 1.9, -2.6, 7.2), (-5 + i * 1.9, -2.6, 7.8), 0.65, "brass" if i % 2 else "steel")
    m.box((-5.4, 0.2, 7.3), (-1, 2.6, 7.7), "iron_lo")


@thing("pipes", 17, 8)
def pipes(m, r, k):
    m.cyl((-8.5, -1.6, 4), (8.5, -1.6, 4), 1.3, "rust")
    m.cyl((-8.5, 1.4, 3), (8.5, 1.4, 3), 0.9, "iron")
    for x in (-5, 5):
        m.cyl((x - 0.5, -1.6, 4), (x + 0.5, -1.6, 4), 1.75, "iron")
        m.box((x - 0.4, -3, 0), (x + 0.4, 2.6, 2.2), "iron_lo")


@thing("duckboard", 17, 11, 2)
def duckboard(m, r, k):
    for y in (-3, 3):
        m.box((-8.5, y - 0.45, 0), (8.5, y + 0.45, 0.7), "wood_lo")
    for i in range(7):
        x = -7.3 + i * 2.43
        if r.random() < 0.9:
            with m.group((x, 0, 0.7), rz=r.uniform(-6, 6)):
                m.box((-0.95, -4.3 + r.uniform(0, 0.6), 0), (0.95, 4.3 - r.uniform(0, 0.6), 0.6), r.choice(["wood", "wood_lo", "wood"]), chamfer=0.12)


# ---------------------------------------------------------------- big things

def ring(m, at, rad, n, f):
    for i in range(n):
        a = 2 * math.pi * i / n
        with m.group((at[0] + math.cos(a) * rad, at[1] + math.sin(a) * rad, at[2]), rz=math.degrees(a)):
            f(i)


@thing("tank", 52, 52, 2)
def tank(m, r, k):
    R = 22.6
    m.cyl((0, 0, 0), (0, 0, 8.5), R, "tank")
    for z, q, mat in ((9.0, 22.2, "iron"), (10.0, 20.4, "tank"), (11.2, 16.6, "tank"), (12.4, 11.6, "tank"), (13.2, 6.0, "tank")):
        m.frustum((0, 0, 7), (0, 0, z), q + 0.6, q - 1.2, mat, sides=20 if q > 10 else 14)
    ring(m, (0, 0, 9), 21.2, 36, lambda i: m.cyl((0, 0, -1), (0, 0, 0.35), 0.45, "iron_hi"))
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        for d0, d1, z0, z1 in ((20, 15.5, 9.8, 11.2), (15.5, 10.5, 11.2, 12.4), (10.5, 4, 12.4, 13.5)):
            m.capsule((math.cos(a) * d0, math.sin(a) * d0, z0), (math.cos(a) * d1, math.sin(a) * d1, z1), 0.32, "iron")
    m.cyl((0, 0, 12), (0, 0, 14.4), 3.0, "iron")
    ring(m, (0, 0, 14.3), 2.4, 8, lambda i: m.cyl((0, 0, 0), (0, 0, 0.4), 0.3, "steel"))
    m.cyl((9, 5, 10), (9, 5, 14), 1.2, "rust")
    m.capsule((9, 5, 13.6), (19, 13, 11.5), 1.0, "rust")
    m.capsule((19, 13, 11.5), (21, 14.5, 2), 1.0, "rust")
    for y in (-3, 3):
        m.capsule((14, y, 12.2), (22.6, y, 10.2), 0.28, "steel")
        m.capsule((22.6, y, 10.2), (24.4, y, 0), 0.3, "steel")
    for i in range(7):
        x = 14.5 + i * 1.6
        m.capsule((x, -3, 12.1 - i * 0.28), (x, 3, 12.1 - i * 0.28), 0.25, "steel")


@thing("furnace", 68, 52)
def furnace(m, r, k):
    m.box((-31, -23, 0), (31, 23, 8), "brick_lo")
    for i in range(20):  # brick courses showing round the top, uneven
        for y in (-22.4, 21.2):
            x = -31 + i * 3.1
            m.box((x + 0.1, y, 8), (x + 3.0, y + 1.4, 9 + r.uniform(-0.3, 0.3)), r.choice(["brick", "brick_lo"]), chamfer=0.15)
    for i in range(15):
        for x in (-31, 29.6):
            y = -23 + i * 3.07
            m.box((x, y + 0.1, 8), (x + 1.4, y + 2.95, 9 + r.uniform(-0.3, 0.3)), r.choice(["brick", "brick_lo"]), chamfer=0.15)
    m.convex([(-29, -21, 8), (10, -21, 8), (-29, 21, 8), (10, 21, 8), (-27, 0, 12.5), (8, 0, 12.5)], "iron")
    for i in range(10):
        x = -27 + i * 3.9
        for s in (-1, 1):
            m.capsule((x, s * 20.5, 8.4), (x, 0, 12.7), 0.42, "iron_lo")
    m.capsule((-28, 0, 12.7), (9, 0, 12.7), 0.8, "iron")
    m.frustum((20, -11, 0), (20, -11, 15), 8.6, 7.4, "brick")
    ring(m, (20, -11, 15), 6.4, 20, lambda i: m.box((-1.0, -0.95, -0.6), (1.0, 0.95, 0.5), "brick" if i % 3 else "brick_lo", chamfer=0.15))
    m.cyl((20, -11, 14.9), (20, -11, 15.15), 5.0, "dark")
    m.box((13, 6, 8), (28, 18, 10), "iron", chamfer=0.5)
    m.box((15, 8, 9.9), (26, 16, 10.2), "iron_lo")
    for i in range(3):
        m.box((16, 9.2 + i * 2.4, 10.1), (25, 10.0 + i * 2.4, 10.4), "ember")
    m.capsule((8, 8, 11), (14, 12, 9), 1.5, "rust")


@thing("wagon", 100, 36)
def wagon(m, r, k):
    for x in (-34, -26, 26, 34):
        for y in (-13.5, 13.5):
            m.cyl((x, y - 0.8, 3), (x, y + 0.8, 3), 3, "iron_lo")
    m.box((-46, -13, 3), (46, 13, 5), "iron")
    for x in (-48.5, 46):
        for y in (-8, 8):
            m.cyl((x, y, 4.5), (x + 2.5, y, 4.5), 1.4, "iron_hi")
    m.box((-44, -13.6, 5), (44, 13.6, 9), "wood_lo")
    for i in range(36):  # a planked, slightly arched roof, some boards sprung or missing
        x = -43.5 + i * 2.42
        if r.random() < 0.05:
            continue
        mat = r.choice(["wood", "wood", "wood_lo", "wood_hi"])
        lift = r.uniform(-0.12, 0.15)
        for y0, y1, z0, z1 in ((-14.4, -5, 9.4, 11.4), (-5, 5, 11.4, 11.6), (5, 14.4, 11.4, 9.4)):
            m.convex([(x + dx, y, z + lift + dz) for dx in (0.06, 2.34) for y, z in ((y0, z0), (y1, z1)) for dz in (-0.8, 0)], mat)
    for x in (-43.5, -15, 15, 43.2):
        for y0, y1, z0, z1 in ((-14.7, -5, 9.7, 11.8), (-5, 5, 11.8, 12), (5, 14.7, 11.8, 9.7)):
            m.capsule((x, y0, z0), (x, y1, z1), 0.55, "iron")
    m.shell((-13, 0.4, 11.2), (12, -0.2, 11.2), (14.6, 1.8), (14.2, 1.7), "tarp", p=7, ends=12)
    for i in range(9):
        x = r.uniform(-11, 10)
        m.capsule((x, -12, 11.2), (x + r.uniform(-3, 3), 12, 11.2), 1.35, "tarp")
    for x in (-8, 6):
        m.capsule((x, -14, 11), (x, 14, 11), 0.0 + 0.3, "tie")


def plinth(m, r):
    m.box((-15.6, -15.6, 0), (15.6, 15.6, 2.4), "stone_lo", chamfer=0.6)
    m.box((-12.6, -12.6, 2.4), (12.6, 12.6, 4.6), "stone", chamfer=0.6)
    m.box((-9.8, -9.8, 4.6), (9.8, 9.8, 6.6), "stone_hi", chamfer=0.9)
    for _ in range(9):  # broken corners and edges, and bits lying about
        a = r.uniform(0, 6.28)
        chunk(m, r, (math.cos(a) * 14, math.sin(a) * 14, 2.6), r.uniform(0.5, 1.3), "stone")


@thing("statue", 36, 36, 2)
def statue(m, r, k):
    """A robed saint, head bowed over the sword he leans on. Seen from above: shoulders, cowl, the spread hem."""
    plinth(m, r)
    s = "stone_hi" if k == 0 else "bronze"
    m.shell((0, 1.0, 6.6), (0, -0.6, 13), (8.2, 6.6), (5.2, 3.2), s, up=(0, 1, 0), p=2, ends=6)
    for i in range(13):  # folds of the robe running out to the hem
        a = i / 13 * 2 * math.pi
        m.capsule((math.cos(a) * 4.0, math.sin(a) * 2.6 - 0.3, 10.8), (math.cos(a + 0.12) * 7.6, math.sin(a + 0.12) * 6.2 + 1, 6.9), 1.15, s)
    for q in (-1, 1):
        m.shell((q * 0.6, -1.4, 12.2), (q * 7.0, -0.9, 11.4), (2.9, 2.0), (2.2, 1.6), s, p=2, ends=4)
        m.capsule((q * 6.0, 0, 11.6), (q * 3.8, 4.6, 11), 1.6, s)
        m.capsule((q * 3.8, 4.6, 11), (q * 0.6, 7.0, 11.4), 1.25, s)
    m.ellipsoid((0, 0.5, 14.0), (2.3, 2.7, 2.3), s)
    m.ellipsoid((0, -0.7, 13.6), (2.8, 2.2, 1.9), s)
    m.capsule((0, 6.6, 12.8), (0, 7.4, 6.6), 0.7, "iron_hi")
    m.box((-3, 6.0, 11.2), (3, 7.2, 12.2), "iron_hi", chamfer=0.3)


def gear(m, at, rad, teeth, mat, thick, spokes=6, face="iron_hi"):
    with m.group(at):
        n = 40
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            m.convex([(math.cos(t) * q, math.sin(t) * q, z) for t in (a, b) for q in (rad * 0.72, rad) for z in (0, thick)], mat)
        for i in range(teeth):
            with m.group(rz=360.0 * i / teeth):
                w = math.pi * rad / teeth * 0.55
                m.convex([(rad - 0.4, -w, 0), (rad - 0.4, w, 0), (rad + rad * 0.17, -w * 0.65, 0), (rad + rad * 0.17, w * 0.65, 0),
                          (rad - 0.4, -w, thick), (rad - 0.4, w, thick), (rad + rad * 0.17, -w * 0.65, thick * 0.9), (rad + rad * 0.17, w * 0.65, thick * 0.9)], mat)
        for i in range(spokes):
            with m.group(rz=360.0 * i / spokes + 8):
                m.box((0, -rad * 0.07, thick * 0.2), (rad * 0.76, rad * 0.07, thick * 0.8), mat, chamfer=0.2)
        m.cyl((0, 0, 0), (0, 0, thick * 1.25), rad * 0.24, mat)
        m.cyl((0, 0, thick), (0, 0, thick * 1.5), rad * 0.11, face)


@thing("cogwheel", 36, 36, 2)
def cogwheel(m, r, k):
    plinth(m, r)
    gear(m, (0, 0, 7.2), 10.6, 12, "iron" if k == 0 else "brass", 3.4)
    m.cyl((0, 0, 6), (0, 0, 9), 3, "stone_lo")


@thing("emblem", 34, 34)
def emblem(m, r, k):
    gear(m, (0, 0, 1.5), 12.5, 12, "brass", 2.6, 6)


@thing("engine", 84, 100)
def engine(m, r, k):
    m.box((-38, -46, 0), (38, 46, 2.4), "iron_lo", chamfer=0.6)
    ring(m, (0, 0, 0), 0, 1, lambda i: None)
    for x in (-35.5, 35.5):
        for i in range(12):
            m.cyl((x, -43 + i * 7.8, 2), (x, -43 + i * 7.8, 3.1), 0.9, "iron_hi")
    with m.group((0, -17, 0)):  # the flywheel lying half sunk in its pit
        m.cyl((0, 0, 2.3), (0, 0, 2.6), 27, "dark")
        n = 56
        for i in range(n):
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
            m.convex([(math.cos(t) * q, math.sin(t) * q, z) for t in (a, b) for q, z in ((21, 3), (26, 3), (21.6, 9), (25.4, 9))], "iron")
        for i in range(8):
            with m.group(rz=45 * i + 10):
                m.shell((3, 0, 6), (22, 0, 6), (2.0, 1.8), (1.3, 1.4), "iron", p=2, ends=8)
        m.cyl((0, 0, 3), (0, 0, 10.5), 5.4, "iron_hi")
        m.cyl((0, 0, 10), (0, 0, 12), 2.8, "brass")
    m.cyl((-34, -17, 11.2), (34, -17, 11.2), 1.9, "steel")
    for x in (-32, 32):
        m.box((x - 4, -23, 2), (x + 4, -11, 12.5), "iron", chamfer=1.6)
        for y in (-21, -13):
            m.cyl((x, y, 12), (x, y, 13.4), 1.0, "steel")
    for q in (-1, 1):  # the cylinders, lagged and banded, with rods to the crank
        x = q * 15
        m.cyl((x, 14, 6.5), (x, 40, 6.5), 7.6, "green")
        for y in (14, 20, 27, 34, 40):
            m.cyl((x, y - 0.6, 6.5), (x, y + 0.6, 6.5), 8.2, "brass" if y in (20, 27, 34) else "iron")
        m.cyl((x, 4, 8), (x, 15, 8), 1.5, "steel")
        m.capsule((x, 4, 8.5), (q * 7, -15, 11.5), 1.5, "steel")
        m.box((x - 2.6, 2, 6), (x + 2.6, 6.5, 10.5), "iron_hi", chamfer=0.7)
        m.cyl((x + q * 9.5, 16, 7), (x + q * 9.5, 38, 7), 1.6, "rust")
        for y in (18, 36):
            m.capsule((x + q * 9.5, y, 7), (x + q * 4, y, 11), 1.3, "rust")
    m.cyl((-15, 43, 9), (15, 43, 9), 1.7, "rust")
    m.box((-5, 20, 2), (5, 38, 9), "iron", chamfer=1.0)
    for y in (24, 29, 34):
        m.cyl((0, y, 9), (0, y, 9.8), 1.7, "brass")
        m.cyl((0, y, 9.7), (0, y, 10), 1.2, "paper")
    m.box((27, 38, 2), (36, 44, 6), "iron_lo", chamfer=0.6)
    m.box((28.5, 39.2, 5.9), (34.5, 42.8, 6.2), "ember")
    for i in range(4):
        m.box((29.4 + i * 1.5, 39, 6), (29.9 + i * 1.5, 43, 6.7), "iron_lo")


@thing("press", 36, 36, 2)
def press(m, r, k):
    c = "green" if k == 0 else "tan"
    m.box((-14, -14, 0), (14, 14, 3), "iron_lo", chamfer=0.6)
    m.box((-9, -8, 3), (9, 10, 5), "iron", chamfer=0.5)
    m.box((-6, -4, 5), (6, 7, 5.8), "steel", chamfer=0.3)
    for x in (-10.5, 10.5):
        for y in (-10, 10):
            m.cyl((x, y, 3), (x, y, 12.5), 1.8, "steel")
            m.cyl((x, y, 12.4), (x, y, 13.6), 2.5, "iron_hi")
    m.box((-13, -13, 9), (13, -7, 12.4), c, chamfer=1.0)
    m.box((-13, 7.4, 9), (13, 13, 12.4), c, chamfer=1.0)
    m.box((-4.5, -9, 9.5), (4.5, 9, 13), c, chamfer=1.2)
    m.cyl((0, 0, 12), (0, 0, 14.6), 3.3, "iron_hi")
    m.cyl((0, 0, 14), (0, 0, 15.2), 1.7, "steel")
    m.capsule((3, 0, 13), (9, -10, 12.5), 0.7, "brass")
    for x in (-9, -7, 7, 9):
        m.cyl((x, 10.2, 12.3), (x, 10.2, 12.9), 0.6, "steel")


@thing("lathe", 52, 36)
def lathe(m, r, k):
    m.box((-21.5, -6.5, 0), (21.5, 6.5, 3.6), "iron_lo", chamfer=0.6)
    for y in (-3.6, 3.6):
        m.box((-10, y - 1.1, 3.6), (21, y + 1.1, 4.8), "steel", chamfer=0.4)
    m.box((-22, -8.5, 0), (-9.5, 8.5, 9.5), "green", chamfer=1.8)
    m.cyl((-9.6, 0, 7), (-7, 0, 7), 5.0, "iron_hi")
    m.cyl((-7, 0, 7), (-5.6, 0, 7), 3.6, "steel")
    m.cyl((-6, 0, 7), (3, 0, 7), 1.9, "steel")
    m.cyl((3, 0, 7), (13, 0, 7), 1.35, "steel")
    m.box((13, -4.2, 4), (20, 4.2, 9), "green", chamfer=1.3)
    m.cyl((20, 0, 7), (22.5, 0, 7), 2.2, "iron_hi")
    m.box((0, -7.6, 4.6), (5.5, 7.6, 6), "iron", chamfer=0.4)
    m.box((1.2, 2.4, 6), (4.2, 6.6, 7.6), "iron_hi", chamfer=0.4)
    for x, y in ((-18, -4), (-18, 0), (-14, 4)):
        m.cyl((x, y, 9.4), (x, y, 10.3), 1.0, "brass" if y else "iron_lo")
    for _ in range(26):  # swarf
        a = r.uniform(0, 6.28)
        x, y = r.uniform(-6, 14), r.choice([-1, 1]) * r.uniform(7.5, 12)
        m.capsule((x, y, 0.2), (x + math.cos(a), y + math.sin(a), 0.4), 0.16, "steel")


# ---------------------------------------------------------------- on the roofs

@thing("chimney", 13, 13, 2)
def chimney(m, r, k):
    s = 3.2 if k == 0 else 4.6
    m.box((-s, -s, 0), (s, s, 9), "brick_lo")
    n = 4 if k == 0 else 5
    for i in range(n):
        for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
            w = 2 * s / n
            q = -s + i * w
            lo, hi = (-s - 0.3, -s + 1.1) if b == 0 else (s - 1.1, s + 0.3)
            z = 10 + r.uniform(-0.2, 0.2)
            if a == 0:
                m.box((q + 0.06, lo, 8), (q + w - 0.06, hi, z), r.choice(["brick", "brick_lo"]), chamfer=0.12)
            else:
                m.box((lo, q + 0.06, 8), (hi, q + w - 0.06, z), r.choice(["brick", "brick_lo"]), chamfer=0.12)
    m.box((-s + 1, -s + 1, 8.9), (s - 1, s - 1, 9.1), "dark")
    if k == 0:
        m.cyl((0, 0, 8), (0, 0, 12), 1.5, "brick")
        m.cyl((0, 0, 11.9), (0, 0, 12.1), 1.0, "dark")


@thing("stack", 58, 58)
def stack(m, r, k):
    R = 25.0
    m.cyl((0, 0, 0), (0, 0, 5.6), R + 1.0, "brick_lo")
    ring(m, (0, 0, 9.5), 24.6, 58, lambda i: m.box((-1.0, -1.25, -4), (1.0, 1.25, 4), "brick_lo", chamfer=0.2))
    for q, z, n in ((23.4, 14.2, 58), (20.6, 14.8, 50), (17.8, 14.6, 44)):
        ring(m, (0, 0, z), q, n, lambda i, w=math.pi * q / n: m.box((-1.3, -w + 0.12, -2.5), (1.3, w - 0.12, r.uniform(-0.2, 0.2)), r.choice(["brick", "brick", "brick_lo"]), chamfer=0.2))
    m.cyl((0, 0, 5), (0, 0, 6.0), 15.0, "dark")
    for q, z, n in ((16.2, 12.6, 40), (15.0, 10.4, 36), (13.8, 8.2, 32)):  # sooty courses going down inside
        ring(m, (0, 0, z), q, n, lambda i, q=q, w=math.pi * q / n: m.box((-1.0, -w + 0.12, -2.5), (1.0, w - 0.12, r.uniform(-0.2, 0.2)), "iron_lo" if q > 15.5 else "sooty", chamfer=0.2))
    ring(m, (0, 0, 13), 24.9, 30, lambda i: m.cyl((0, 0, 0), (0, 0, 0.6), 0.5, "iron"))
    for y in (-2.4, 2.4):
        m.capsule((20, y, 15.2), (28, y, 10), 0.35, "iron")
    for i in range(5):
        m.capsule((21 + i * 1.6, -2.4, 15 - i * 1.0), (21 + i * 1.6, 2.4, 15 - i * 1.0), 0.3, "iron")


@thing("spire", 96, 96)
def spire(m, r, k):
    """The chapel's tower: a stone octagon with belfry arches, and a leaded spire to a gilded finial."""
    def octo(rad, a0=22.5):
        return [(math.cos(math.radians(a0 + 45 * i)) * rad, math.sin(math.radians(a0 + 45 * i)) * rad) for i in range(8)]
    m.prism_xy(octo(43.5), 0, 5, "stone_lo", inset=1.0)
    m.prism_xy(octo(41.5), 5, 6.4, "stone", inset=0.6)
    ring(m, (0, 0, 6), 36.2, 8, lambda i: (m.box((-3, -5.2, -1), (2.6, 5.2, 0.8), "stone_hi", chamfer=0.6), m.box((-1.6, -3.2, 0.7), (2.8, 3.2, 1.0), "dark")))
    for i, (x, y) in enumerate(octo(38.6)):
        m.frustum((x, y, 5), (x, y, 11), 3.4, 0.5, "stone_hi", sides=8)
    n = 7
    for i in range(8):  # eight leaded faces, in overlapping courses
        a, b = math.radians(22.5 + 45 * i), math.radians(67.5 + 45 * i)
        for j in range(n):
            q0, q1 = 33.5 * (1 - j / n), 33.5 * (1 - (j + 1.0) / n)
            z0, z1 = 6.6 + 8.4 * j / n, 6.6 + 8.4 * (j + 1) / n
            for s in range(max(1, 5 - j)):
                c = max(1, 5 - j)
                def pt(q, t):
                    p0, p1 = np.array([math.cos(a), math.sin(a)]) * q, np.array([math.cos(b), math.sin(b)]) * q
                    return p0 + (p1 - p0) * t
                e = 0.012
                p = [pt(q0, s / c + e), pt(q0, (s + 1) / c - e), pt(max(q1, 0.3), (s + 1) / c - e), pt(max(q1, 0.3), s / c + e)]
                zz = [z0 + 0.5, z0 + 0.5, z1, z1]
                m.convex([(v[0], v[1], z) for v, z in zip(p, zz)] + [(v[0], v[1], z - 1.5) for v, z in zip(p, zz)], r.choice(["lead", "lead", "lead_lo"]))
        m.capsule((math.cos(a) * 33.8, math.sin(a) * 33.8, 7.2), (0, 0, 15.0), 0.62, "lead")
    m.ellipsoid((0, 0, 15), (2.6, 2.6, 1.6), "brass")
    for i in range(7):
        a = 2 * math.pi * i / 7
        m.capsule((0, 0, 15.6), (math.cos(a) * 5, math.sin(a) * 5, 15.2), 0.45, "brass")


@thing("pinnacle", 15, 15)
def pinnacle(m, r, k):
    m.box((-5, -5, 0), (5, 5, 5), "stone_lo", chamfer=0.6)
    m.frustum((0, 0, 5), (0, 0, 14), 4.6, 0.4, "stone", sides=8)
    for x in (-4, 4):
        for y in (-4, 4):
            m.frustum((x, y, 4), (x, y, 8), 1.2, 0.2, "stone_hi", sides=6)


@thing("skylight", 16, 16, 2)
def skylight(m, r, k):
    m.box((-6, -5, 0), (6, 5, 1.6), "iron")
    m.convex([(-5.4, -4.4, 1.6), (5.4, -4.4, 1.6), (-5.4, 4.4, 1.6), (5.4, 4.4, 1.6), (-4.6, 0, 4), (4.6, 0, 4)], "glass")
    for i in range(4):
        x = -4.6 + i * 3.07
        for s in (-1, 1):
            m.capsule((x, s * 4.6, 1.8), (x, 0, 4.1), 0.3, "iron")
    m.capsule((-5, 0, 4.1), (5, 0, 4.1), 0.42, "iron")
    if k == 1:
        for x, y in ((-3, 2.2), (0.1, 2.3), (3.1, -2.2)):
            m.convex([(x - 1.3, y - 1.6, 2), (x + 1.2, y - 1.4, 2), (x + 1.0, y + 1.5, 2), (x - 0.9, y + 1.2, 2), (x, y, 3.6)], "dark")


@thing("vent", 11, 11)
def vent(m, r, k):
    m.box((-3.8, -3.8, 0), (3.8, 3.8, 3), "iron", chamfer=0.5)
    m.cyl((0, 0, 3), (0, 0, 5), 2.9, "iron_hi")
    m.cyl((0, 0, 4.9), (0, 0, 5.1), 2.3, "dark")
    for i in range(5):
        with m.group((0, 0, 5), rz=72 * i):
            m.shell((0.3, 0, 0), (2.3, 0, 0), (0.4, 0.3), (0.9, 0.2), "iron", p=2, ends=4)


@thing("cupola", 15, 15)
def cupola(m, r, k):
    m.cyl((0, 0, 0), (0, 0, 2.5), 5.8, "iron_lo")
    m.ellipsoid((0, 0, 2.3), (5.2, 5.2, 4.6), "green")
    ring(m, (0, 0, 2.6), 5.3, 12, lambda i: m.cyl((0, 0, -1), (0, 0, 0.4), 0.42, "iron_hi"))
    m.box((-1.4, -4.8, 3.5), (1.4, -1.2, 7.4), "iron", chamfer=0.4)
    m.box((-1.0, -4.9, 5), (1.0, -4, 6.6), "dark")


# ---------------------------------------------------------------- marks and hollows (worked out, not modelled)

def _noise(rng, n, scale, octaves=4):
    out = np.zeros((n, n))
    for k in range(octaves):
        g = gaussian_filter(rng.standard_normal((n, n)), scale / 2 ** k / 2.5)
        out += g / g.std() * 0.58 ** k
    return out / out.std()


def _step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def crater(seed):
    """A shell hole 96 units across its picture, 32 from middle to rim (MapPainter scales it)."""
    n = 288
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 96 - 48
    ang = np.arctan2(y, x)
    big, mid, fine, grit = (_noise(rng, n, s, o) for s, o in ((60, 4), (22, 4), (8, 3), (2.6, 2)))
    d = np.hypot(x, y) * (1 + big * 0.05 + mid * 0.03) / 32
    rays = _noise(rng, 256, 5, 3)[60][((ang / (2 * np.pi) + 0.5) * 255).astype(int)]
    bowl = 0.35 * (1 - _step(0.0, 0.75, d)) + 0.65 * (1 - _step(0.6, 0.98, d))
    lip = np.exp(-((d - 1.04) / 0.13) ** 2)
    spill = 1 - _step(0.95, 1.42 + 0.06 * rays, d)
    clod = _step(0.2, 1.2, fine + mid * 0.5)
    z = -6.2 * bowl + 3.4 * lip * (0.75 + 0.2 * mid) + spill * clod * 0.8 * (d > 0.8) + fine * 0.22 + grit * 0.1
    lum = 0.27 - 0.1 * bowl + 0.07 * lip + 0.022 * fine + 0.018 * grit + 0.02 * mid
    lum -= 0.05 * np.exp(-((d - 0.78) / 0.12) ** 2)
    col = lum[..., None] * np.array([1.0, 0.885, 0.745])
    burn = np.exp(-(d / 0.75) ** 2) * 0.5
    col = col * (1 - burn[..., None]) + np.array([0.075, 0.066, 0.06]) * burn[..., None]
    a = np.where(d < 1, 1, spill * (0.75 + 0.25 * clod))
    edge = 1 - _step(44, 47.5, np.maximum(np.abs(x), np.abs(y)))
    return col, a * edge, z * np.clip(spill * 1.5, 0, 1)


def puddle(seed):
    """Standing water with a wet margin: dark, with a dull grey sheen."""
    n = 144
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    d = np.hypot(x, y) + np.clip(_noise(rng, n, 50, 4), -1.6, 1.6) * 0.09
    water = 1 - _step(0.6, 0.64, d)
    wet = 1 - _step(0.62, 0.84, d)
    sheen = _step(-0.4, 1.4, _noise(rng, n, 60, 2) - x * 0.8 - y * 0.8)
    col = np.array([0.085, 0.078, 0.066]) * np.ones((n, n, 1)) * (1 - water[..., None])
    col = col + water[..., None] * (np.array([0.105, 0.11, 0.112]) + sheen[..., None] * np.array([0.085, 0.09, 0.095]))
    return col, np.maximum(water * 0.94, wet * 0.62) * (1 - _step(0.9, 0.99, np.maximum(abs(x), abs(y)))), -0.9 * water


def smudge(seed, n=96, rough=0.32):
    """A soft, ragged stain: white, so whoever lays it picks the colour. No height."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    d = np.hypot(x, y)
    a = np.clip((1 - _step(0.1, 0.95, d)) * (1 + rough * (_noise(rng, n, 30, 5) * 1.2 + _noise(rng, n, 7, 3) * 0.6)), 0, 1)
    return np.ones((n, n, 3)), a * (1 - _step(0.85, 1.0, d)), None


def scorch(seed, n=192):
    """Blast soot: black at the heart, thrown out in ragged streaks. White, as the smudges are."""
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    d = np.hypot(x, y)
    t = ((np.arctan2(y, x) / (2 * np.pi) + 0.5) * 255).astype(int)
    prof = gaussian_filter(rng.standard_normal(256), 2.0, mode="wrap")
    streak = (prof / prof.std())[t]
    reach = 0.62 + 0.13 * streak + 0.06 * _noise(rng, n, 40, 4)
    a = (1 - _step(0.0, 1.0, d / np.clip(reach, 0.3, 0.95))) ** 1.1
    a *= 0.86 + 0.16 * _noise(rng, n, 9, 4)
    return np.ones((n, n, 3)), np.clip(a, 0, 1) * (1 - _step(0.88, 1.0, d)), None


def mound(seed):
    """Thrown-up earth, for the lips of trenches."""
    n = 72
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    d = np.hypot(x, y) + _noise(rng, n, 22, 4) * 0.09
    f, g = _noise(rng, n, 7, 3), _noise(rng, n, 2.4, 2)
    up = 1 - _step(0.05, 0.85, d)
    col = (0.265 + 0.035 * f + 0.022 * g + 0.03 * up)[..., None] * np.array([1, 0.885, 0.74])
    return col, (1 - _step(0.55, 0.86, d + f * 0.05)), up * 2.6 + f * 0.35 * up


def rug(k):
    n, h = 42, 28
    rng = np.random.default_rng(k)
    y, x = np.mgrid[0:h, 0:n]
    e = np.minimum(np.minimum(x, n - 1 - x), np.minimum(y, h - 1 - y))
    base, trim = [((0.25, 0.12, 0.1), (0.36, 0.29, 0.19)), ((0.17, 0.175, 0.19), (0.32, 0.29, 0.22))][k]
    ink = (e == 3) | ((e > 6) & ((x + y) % 8 < 2) & ((x - y) % 8 < 3))
    col = np.where(ink[..., None], trim, base) * (1 + 0.14 * _noise(rng, 64, 9, 4)[:h, :n, None])
    a = ((e > 0) | (y % 2 == 0)) * (_noise(rng, 64, 16, 4)[:h, :n] < 1.7)
    return col, a.astype(float), np.full((h, n), 0.4)


def wreck(kind):
    """A burnt-out vehicle from its own baked pictures, turret slewed."""
    import re
    src = open(os.path.join(B.ROOT, "scripts", "vehicle.gd")).read()
    rects = {q: tuple(map(float, re.search(r'"%s": \{[^\n]*"%s": Rect2\(([^)]*)\)' % (kind, q), src).group(1).split(","))) for q in ("hull", "turret")}
    W, H = 100, 60
    out = np.zeros((H * 3, W * 3, 4), np.float32)
    ht = np.zeros((H * 3, W * 3), np.float32)
    for part, name, ang in (("hull", kind + "_wreck", 0), ("turret", kind + "_wreck_turret", {"vigil": 17, "verdict": -24}[kind])):
        x, y, w, h = rects[part]
        lay = Image.new("RGBA", (W * 3, H * 3))
        im = Image.open(os.path.join(B.OUT, name + ".png")).convert("RGBA").resize((int(w * 3), int(h * 3)), Image.LANCZOS)
        lay.paste(im, (int((x + W / 2) * 3), int((y + H / 2) * 3)))
        hi = Image.open(os.path.join(B.OUT, name + "_h.png")).convert("RGBA").split()[0]
        pad = B.SHADOW_PAD
        hi = hi.resize((int((w + 2 * pad) * 3), int((h + 2 * pad) * 3)), Image.BILINEAR)
        hl = Image.new("L", (W * 3, H * 3))
        hl.paste(hi, (int((x - pad + W / 2) * 3), int((y - pad + H / 2) * 3)))
        lay, hl = lay.rotate(-ang, Image.BICUBIC), hl.rotate(-ang, Image.BILINEAR)
        a = np.asarray(lay, np.float32) / 255
        out[..., :3] = out[..., :3] * (1 - a[..., 3:]) + a[..., :3] * a[..., 3:]
        out[..., 3] = np.maximum(out[..., 3], a[..., 3])
        ht = np.maximum(ht, np.asarray(hl, np.float32) / 255 * B.HEIGHT_MAX * a[..., 3])
    rgb = B.bleed(out[..., :3] / np.maximum(out[..., 3:], 1e-3), (out[..., 3] > 0.5) * 1.0)
    return rgb, out[..., 3], ht * 0.62


def build(pool, q):
    items = []  # name, colour, alpha, height above ground (None: leaves the height alone)
    for name, w, h, f, k in THINGS:
        r = random.Random(name)
        m = B.Model({key: dict(v) for key, v in MATS.items()})
        f(m, r, k)
        rgba, nrm, _ = B.bake(m, (-w / 2, -h / 2, w / 2, h / 2), px=PX, pool=pool, ao_dist=9.0, **q)
        a = rgba[..., 3]
        tilt = np.clip(nrm[..., 2], 0, 1)
        rgb = rgba[..., :3] * (1.22 * (0.62 + 0.38 * tilt ** 2))[..., None]
        z = B.bleed(nrm[..., 3:], (a > 0.4) * 1.0)[..., 0]
        items.append((name, B.bleed(B.grade(B.edges(rgb, a, np.where(a > 0.05, nrm[..., 3], 0))), (a > 0.4) * 1.0), a, z))
        print("  ", name, len(m.prims), "solids", flush=True)
    for k in range(3):
        items.append(("crater%d" % k,) + crater(40 + k))
        items.append(("puddle%d" % k,) + puddle(60 + k))
        items.append(("smudge%d" % k,) + smudge(80 + k))
        items.append(("mound%d" % k,) + mound(90 + k))
    for k in range(2):
        items.append(("scorch%d" % k,) + scorch(100 + k))
        items.append(("rug%d" % k,) + rug(k))
    for kind in ("vigil", "verdict"):
        items.append(("wreck_" + kind,) + wreck(kind))

    # pack them in rows, tallest first, two pixels apart (colour bled into the gaps for the mipmaps)
    gap = 4
    items.sort(key=lambda t: (-t[2].shape[0], t[0]))
    where, x, y, row = {}, gap, gap, 0
    for name, _, a, _ in items:
        h, w = a.shape
        if x + w + gap > SHEET:
            x, y, row = gap, y + row + gap, 0
        where[name] = (x, y, w, h)
        x += w + gap
        row = max(row, h)
    H = (y + row + gap + 3) // 4 * 4
    col, hgt = np.zeros((H, SHEET, 4), np.float32), np.zeros((H, SHEET, 2), np.float32)
    for name, rgb, a, z in items:
        x, y, w, h = where[name]
        g = 2
        pad = lambda v: np.pad(v, [(g, g), (g, g)] + [(0, 0)] * (v.ndim - 2), mode="edge")
        s = np.s_[y - g:y + h + g, x - g:x + w + g]
        col[s][..., :3] = pad(np.asarray(rgb, np.float32))
        col[y:y + h, x:x + w, 3] = a
        if z is not None:
            hgt[s][..., 0] = pad(np.clip(GROUND + z * PER_UNIT, 0, 1))
            hgt[y:y + h, x:x + w, 1] = a
    to8 = lambda v: (np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(to8(col), "RGBA").save(os.path.join(B.OUT, "scenery.png"))
    Image.fromarray(to8(hgt), "LA").save(os.path.join(B.OUT, "scenery_h.png"))
    print("  sprites/scenery.png  %dx%d, %d things" % (SHEET, H, len(items)))
    with open(os.path.join(B.ROOT, "scripts", "scenery.gd"), "w") as f:
        f.write("class_name Scenery\nextends RefCounted\n## Written by tools/sprites/scenery.py: where each thing is on sprites/scenery.png (colour) and\n"
                "## sprites/scenery_h.png (height), in pixels, PX of them to a map unit.\n\nconst PX := 3.0\nconst AT := {\n")
        for name in sorted(where):
            f.write('\t"%s": Rect2(%d, %d, %d, %d),\n' % ((name,) + where[name]))
        f.write("}\n")
