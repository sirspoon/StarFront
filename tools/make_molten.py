#!/usr/bin/env python3
"""Makes the molten scar left by a row of the Sworn's orbital rods (needs numpy, scipy and pillow).

One long strip that repeats along its length, 480 x 120 map units; scripts/support.gd lays as much of it
as a strike needs, and the shaders round off its ends:
  sprites/molten.png       the cold crust: slag plates, heaped rims, soot thrown out to the sides
  sprites/molten_n.png     its normal map (green up the screen, as Godot reads it)
  sprites/molten_heat.png  what scripts/molten_glow.gdshader needs to light the heat in it:
                           red   distance to the nearest crack (0 on the crack)
                           green how hot it was struck (highest down the middle, none past the rims)
                           blue  uneven heat, and the grain of the plates
Usage: python3 tools/make_molten.py [preview.png]
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

W, H = 1536, 384
LONG = 16.0  # the strip's length, in half-widths of the scar (which is 30 map units)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sprites")


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(rng, scale, octaves=4, tall=1.0):
    """Smooth noise, 0 to 1, that joins up end to end, with features about `scale` pixels across."""
    out = np.zeros((H, W))
    for k in range(octaves):
        s = scale / 2 ** k / 2.5
        g = gaussian_filter(rng.standard_normal((H, W)), (s * tall, s), mode="wrap")
        out += g / g.std() * 0.55 ** k
    return np.clip(0.5 + out / out.std() / 5.0, 0, 1)


def scar(seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W]
    px, py = (x + 0.5) / W * LONG, (y + 0.5) / H * 4 - 2
    broad, mid, grit = fbm(rng, 110), fbm(rng, 24), fbm(rng, 5, 3)
    # it wanders a little from side to side, and swells and narrows
    bend = gaussian_filter(rng.standard_normal(W), 60, mode="wrap")
    swell = gaussian_filter(rng.standard_normal(W), 45, mode="wrap")
    across = np.abs(py - bend / np.abs(bend).max() * 0.2)
    r = across * (1 + swell / np.abs(swell).max() * 0.16 + (broad - 0.5) * 0.4 + (mid - 0.5) * 0.4)  # 1 = the ragged edge

    # the crust breaks into plates: small in the middle, bigger outwards, edges wandering
    pts = np.empty((0, 2))
    for _ in range(9000):
        p = np.array([rng.uniform(0, LONG), rng.uniform(-1.5, 1.5)])
        dx = np.abs(pts[:, 0] - p[0])
        if np.all(np.hypot(np.minimum(dx, LONG - dx), pts[:, 1] - p[1]) > 0.19 + 0.15 * abs(p[1])):
            pts = np.vstack([pts, p])
    n = len(pts)
    ring = np.vstack([pts, pts + [LONG, 0], pts - [LONG, 0]])
    wx, wy = px + (mid - 0.5) * 0.28 + (grit - 0.5) * 0.05, py + (fbm(rng, 24) - 0.5) * 0.28 + (fbm(rng, 5, 3) - 0.5) * 0.05
    d, idx = cKDTree(ring).query(np.stack([wx.ravel(), wy.ravel()], 1), k=2)
    crack = ((d[:, 1] - d[:, 0]) / 0.3).reshape(H, W).clip(0, 1)
    tone = rng.random(n)[idx[:, 0] % n].reshape(H, W)  # each plate its own shade and tilt

    bowl = 1 - step(0.62, 0.84, r)
    rim = step(0.62, 0.8, r) * (1 - step(0.84, 1.15, r))
    clods = step(0.5, 0.75, fbm(rng, 9, 3))
    rays = step(0.5, 0.8, fbm(rng, 16, 2, 7.0)) * (1 - step(0.9, 1.3 + 0.6 * mid, across))  # earth thrown out sideways
    height = (step(0.0, 0.8, r) * 0.55 - step(0.85, 1.25, r) * 0.5
              + bowl * step(0.0, 0.35, crack) * (0.14 + 0.07 * tone)
              + rim * clods * 0.22 + grit * 0.07 + rays * clods * 0.05 * (1 - bowl))

    height = gaussian_filter(height, 0.7, mode="wrap")
    gy, gx = np.gradient(np.pad(height, 1, mode="wrap") * H / 4)
    gx, gy = gx[1:-1, 1:-1], gy[1:-1, 1:-1]
    nx, ny, nz = -gx, gy, np.ones_like(gx)
    ln = np.sqrt(nx ** 2 + ny ** 2 + 1)
    normal = np.stack([nx / ln, ny / ln, nz / ln], -1)

    glass = 0.12 + 0.1 * tone + 0.09 * (grit - 0.5)
    glass = glass * (0.35 + 0.65 * step(0.02, 0.3, crack))
    glass = glass[..., None] * np.array([1.0, 0.94, 0.92])
    earth = (0.13 + 0.2 * grit * (0.5 + 0.5 * clods))[..., None] * np.array([1.0, 0.88, 0.74])
    soot = np.ones((H, W, 1)) * np.array([0.07, 0.06, 0.05])
    col = soot * (1 - rim[..., None]) + earth * rim[..., None]
    col = col * (1 - bowl[..., None]) + glass * bowl[..., None]
    shade = np.clip(1 + (nx * -0.5 + ny * 0.6) / ln * 0.9, 0.35, 1.8)  # light from the top left
    col = np.clip(col * shade[..., None], 0, 1)
    halo = (1 - step(0.85, 1.65, r)) * 0.6 * (0.6 + 0.4 * mid)
    alpha = np.maximum.reduce([bowl * 0.93, rim * (0.55 + 0.4 * clods), halo, rays * 0.6 * (0.5 + 0.5 * grit)])
    alpha *= 1 - step(1.6, 1.97, np.abs(py))

    heat = (1 - step(0.0, 0.95, r)) * (0.6 + 0.45 * broad + 0.35 * (mid - 0.5)) + 0.16 * (1 - step(0.7, 1.05, r)) * mid
    uneven = np.clip(0.6 * mid + 0.4 * grit, 0, 1)
    rgb = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    return (rgb(np.dstack([col, alpha])), rgb(normal * 0.5 + 0.5),
            rgb(np.dstack([crack, np.clip(heat, 0, 1), uneven])))


if __name__ == "__main__":
    made = scar(11)
    for img, name in zip(made, ["molten", "molten_n", "molten_heat"]):
        Image.fromarray(img).save(os.path.join(OUT, name + ".png"))
    if len(sys.argv) > 1:
        big = made[0] / 255.0
        flat = np.array([0.3, 0.27, 0.23]) * (1 - big[..., 3:]) + big[..., :3] * big[..., 3:]
        Image.fromarray(np.vstack([(flat * 255).astype(np.uint8), made[2]])).save(sys.argv[1])
