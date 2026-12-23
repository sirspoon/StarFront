#!/usr/bin/env python3
"""Paints sprites/smoke.png: four billowing puffs side by side, 128 px each, that scripts/smoke.gd
draws all the game's smoke and dust with. Greys (the smoke's colour is multiplied in), lumpy and
torn at the edges, so that overlapping ones look like one rolling cloud. Needs numpy, scipy, pillow.

  python3 tools/make_smoke.py [preview.png]
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

N = 128
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def noise(rng, scales):
    out = np.zeros((N, N))
    for sigma, weight in scales:
        a = gaussian_filter(rng.standard_normal((N, N)), sigma)
        out += weight * a / a.std()
    return out


def puff(seed):
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N * 2 - 1
    # a heap of round lobes rather than one disc
    body = np.zeros((N, N))
    for i in range(9):
        a = i * 2.4 + rng.uniform(-0.4, 0.4)
        d = rng.uniform(0.0, 0.36)
        r = rng.uniform(0.34, 0.52)
        lobe = np.clip(1 - ((x - np.cos(a) * d) ** 2 + (y - np.sin(a) * d) ** 2) / r ** 2, 0, 1)
        body = np.maximum(body, np.sqrt(lobe))
    body = gaussian_filter(body, 5)
    n = noise(rng, [(14, 0.5), (7, 0.3), (3.5, 0.16)])
    alpha = np.clip(body * 1.05 + n * 0.16 * body - 0.08, 0, 1) ** 1.35
    alpha *= np.clip((0.97 - np.hypot(x, y)) / 0.35, 0, 1)  # nothing reaches the edge of the picture
    shade = np.clip(0.8 + n * 0.15 + (body - 0.6) * 0.2 - (x + y) * 0.06, 0.45, 1.0)
    return np.dstack([shade, shade, shade, alpha])


def main():
    sheet = np.hstack([puff(s) for s in (3, 14, 27, 41)])
    img = Image.fromarray((sheet * 255).round().astype(np.uint8), "RGBA")
    img.save(os.path.join(ROOT, "sprites", "smoke.png"))
    if len(sys.argv) > 1:
        back = Image.new("RGBA", img.size, (60, 52, 44, 255))
        back.alpha_composite(img)
        back.save(sys.argv[1])


if __name__ == "__main__":
    main()
