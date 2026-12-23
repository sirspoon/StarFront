#!/usr/bin/env python3
"""Makes the molten craters left by the Sworn's orbital rods (needs numpy, scipy and pillow).

Four craters in a 2 x 2 sheet, each cell reaching two crater radii from its middle:
  sprites/crater.png       the cold crust: slag plates, a heaped rim, soot thrown out in rays
  sprites/crater_n.png     its normal map (green up the screen, as Godot reads it)
  sprites/crater_heat.png  what scripts/molten_glow.gdshader needs to light the heat in it:
                           red   distance to the nearest crack (0 on the crack)
                           green how hot it was struck (highest in the bowl, none past the rim)
                           blue  uneven heat, and the grain of the plates
Usage: python3 tools/make_craters.py [preview.png]   (the preview shows them cooling)
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

N = 384
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sprites")


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fbm(rng, scale, octaves=4):
    """Smooth noise, 0 to 1, with features about `scale` pixels across."""
    out = np.zeros((N, N))
    for k in range(octaves):
        g = gaussian_filter(rng.standard_normal((N, N)), scale / 2 ** k / 2.5, mode="wrap")
        out += g / g.std() * 0.55 ** k
    return np.clip(0.5 + out / out.std() / 5.0, 0, 1)


def crater(seed):
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:N, 0:N]
    px, py = (x + 0.5) / N * 4 - 2, (y + 0.5) / N * 4 - 2
    dist, ang = np.hypot(px, py), np.arctan2(py, px)
    broad, mid, grit = fbm(rng, 70), fbm(rng, 24), fbm(rng, 5, 3)
    r = dist * (1 + (broad - 0.5) * 0.7 + (mid - 0.5) * 0.35)  # 1 = the ragged edge

    # the crust breaks into plates: small in the middle, bigger outwards, edges wandering
    pts = []
    while len(pts) < 58:
        p = rng.uniform(-1.5, 1.5, 2)
        gap = 0.17 + 0.16 * np.hypot(*p)
        if all(np.hypot(*(p - q)) > gap for q in pts):
            pts.append(p)
    wx, wy = px + (mid - 0.5) * 0.28 + (grit - 0.5) * 0.05, py + (fbm(rng, 24) - 0.5) * 0.28 + (fbm(rng, 5, 3) - 0.5) * 0.05
    d, idx = cKDTree(np.array(pts)).query(np.stack([wx.ravel(), wy.ravel()], 1), k=2)
    crack = ((d[:, 1] - d[:, 0]) / 0.3).reshape(N, N).clip(0, 1)
    tone = rng.random(len(pts))[idx[:, 0]].reshape(N, N)  # each plate its own shade and tilt

    bowl = 1 - step(0.62, 0.84, r)
    rim = step(0.62, 0.8, r) * (1 - step(0.84, 1.15, r))
    clods = step(0.5, 0.75, fbm(rng, 9, 3))
    # soot and earth thrown out in rays
    turns = rng.uniform(0, 2 * np.pi, 26)
    rays = np.zeros((N, N))
    for a in turns:
        off = np.abs((ang - a + (mid - 0.5) * 0.25 + np.pi) % (2 * np.pi) - np.pi)
        rays = np.maximum(rays, (1 - step(0.02, rng.uniform(0.08, 0.2), off)) * (1 - step(0.9, rng.uniform(1.25, 1.95), dist)))
    height = (step(0.0, 0.8, r) * 0.55 - step(0.85, 1.25, r) * 0.5
              + bowl * step(0.0, 0.35, crack) * (0.14 + 0.07 * tone)
              + rim * clods * 0.22 + grit * 0.07 + rays * clods * 0.05 * (1 - bowl))

    height = gaussian_filter(height, 0.7)
    gy, gx = np.gradient(height * N / 4)
    nx, ny, nz = -gx, gy, np.ones_like(gx)
    ln = np.sqrt(nx ** 2 + ny ** 2 + 1)
    normal = np.stack([nx / ln, ny / ln, nz / ln], -1)

    glass = 0.12 + 0.1 * tone + 0.09 * (grit - 0.5)
    glass = glass * (0.35 + 0.65 * step(0.02, 0.3, crack))
    glass = glass[..., None] * np.array([1.0, 0.94, 0.92])
    earth = (0.13 + 0.2 * grit * (0.5 + 0.5 * clods))[..., None] * np.array([1.0, 0.88, 0.74])
    soot = np.ones((N, N, 1)) * np.array([0.07, 0.06, 0.05])
    col = soot * (1 - rim[..., None]) + earth * rim[..., None]
    col = col * (1 - bowl[..., None]) + glass * bowl[..., None]
    shade = np.clip(1 + (nx * -0.5 + ny * 0.6) / ln * 0.9, 0.35, 1.8)  # light from the top left
    col = np.clip(col * shade[..., None], 0, 1)
    halo = (1 - step(0.85, 1.65, r)) * 0.6 * (0.6 + 0.4 * mid)
    alpha = np.maximum.reduce([bowl * 0.93, rim * (0.55 + 0.4 * clods), halo, rays * 0.6 * (0.5 + 0.5 * grit)])
    alpha *= 1 - step(1.6, 1.97, dist)

    heat = (1 - step(0.0, 0.95, r)) * (0.75 + 0.5 * (mid - 0.2)) + 0.16 * (1 - step(0.7, 1.05, r)) * mid
    uneven = np.clip(0.6 * mid + 0.4 * grit, 0, 1)
    rgb = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)
    return (rgb(np.dstack([col, alpha])), rgb(normal * 0.5 + 0.5),
            rgb(np.dstack([crack, np.clip(heat, 0, 1), uneven])))


def sheet(parts):
    return np.vstack([np.hstack(parts[:2]), np.hstack(parts[2:])])


if __name__ == "__main__":
    made = [crater(s) for s in (11, 23, 37, 58)]
    for k, name in enumerate(["crater", "crater_n", "crater_heat"]):
        Image.fromarray(sheet([m[k] for m in made])).save(os.path.join(OUT, name + ".png"))
    if len(sys.argv) > 1:
        big = sheet([m[0] for m in made]) / 255.0
        ground = np.array([0.3, 0.27, 0.23])
        flat = ground * (1 - big[..., 3:]) + big[..., :3] * big[..., 3:]
        Image.fromarray((flat * 255).astype(np.uint8)).save(sys.argv[1])
