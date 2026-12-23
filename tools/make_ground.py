#!/usr/bin/env python3
"""Makes the battlefield's surfaces: tiling pictures of earth, tarmac, grass, gravel, stone grain and
roofing (needs numpy, scipy and pillow). `python3 tools/make_ground.py [preview.png]`

  sprites/ground_<name>.png  512 x 512, 2 pixels a map unit. Colour, with the height of the surface in
                             alpha (never below 0.1). scripts/ground.gdshader blends them, the higher
                             surface showing through first, so edges come out ragged like real ones.
  sprites/ground_grain.png   pits, stains and grain laid over anything made of stone or concrete:
                             black where it darkens, white where it lightens, alpha how much.
  sprites/roof_<name>.png    256 x 256, 2 pixels a map unit, near grey: the roof's own colour is multiplied in.
                             Down the picture is down the slope. No alpha.

Everything tiles. Nothing here is lit from one side: the map's lighting does that from the heights
(scripts/map_compose.gdshader).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sprites")
N = 512


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(rng, scale, octaves=5, n=N, fall=0.6, stretch=(1, 1)):
    """Smooth tiling noise, 0 to 1 about a middle of 0.5, features about `scale` pixels across."""
    fy, fx = np.meshgrid(np.fft.fftfreq(n), np.fft.fftfreq(n), indexing="ij")
    out = np.zeros((n, n))
    for k in range(octaves):
        s = scale / 2 ** k / 4
        f = np.exp(-2 * np.pi ** 2 * s * s * ((fy * stretch[0]) ** 2 + (fx * stretch[1]) ** 2))
        g = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * f))
        out += g / g.std() * fall ** k
    return np.clip(0.5 + out / out.std() / 5, 0, 1)


def stones(rng, count, lo, hi, n=N, power=2.5):
    """Scattered stones: their height (0 where there are none) and a random tone for each."""
    h, tone = np.zeros((n, n)), np.zeros((n, n))
    size = lo + (hi - lo) * rng.random(count) ** power
    for r in np.sort(size):
        cy, cx = rng.random(2) * n
        a, sq, t = rng.random() * np.pi, rng.uniform(0.6, 1.0), rng.random()
        R = int(np.ceil(r)) + 1
        yy, xx = np.mgrid[-R:R + 1, -R:R + 1].astype(float)
        yy, xx = yy - (cy % 1), xx - (cx % 1)
        u, v = xx * np.cos(a) + yy * np.sin(a), (-xx * np.sin(a) + yy * np.cos(a)) / sq
        ang = np.arctan2(v, u)
        edge = r * (1 + 0.12 * np.sin(3 * ang + t * 9) + 0.08 * np.sin(5 * ang + t * 31))
        d = np.hypot(u, v) / edge
        dome = np.clip((1 - d) * r, 0, 1) * (0.55 + 0.45 * np.sqrt(np.clip(1 - d * d, 0, 1))) * min(1.0, r / 4 + 0.35)
        iy, ix = (int(cy) + np.arange(-R, R + 1)) % n, (int(cx) + np.arange(-R, R + 1)) % n
        sel = np.ix_(iy, ix)
        on = dome > h[sel]
        h[sel] = np.where(on, dome, h[sel])
        tone[sel] = np.where(on, t, tone[sel])
    return h, tone


def cavity(h, s=2.0):
    """How far each point lies below what's round it (for darkening hollows): about -1 to 1."""
    d = gaussian_filter(h, s, mode="wrap") - h
    return np.clip(d / (np.abs(d).std() * 3 + 1e-6), -1, 1)


def mix(a, b, k):
    return a + (b - a) * k[..., None]


def flat(c, n=N):
    return np.ones((n, n, 1)) * np.array(c, float)


def save(name, col, h, lo=0.12):
    h = (h - h.min()) / (h.max() - h.min())
    a = np.dstack([np.clip(col, 0, 1), lo + (1 - lo) * h])
    out = a[..., :3] if name.startswith("roof") else a  # roofs are drawn as they are, so must be solid
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
    return a


# ---------------------------------------------------------------- the ground

def earth():
    """Churned, dried mud and ash: clods, a little grit, a few half buried stones."""
    rng = np.random.default_rng(3)
    broad, mid, fine, grit = noise(rng, 150), noise(rng, 40), noise(rng, 12, 3), noise(rng, 4, 2)
    sh, tone = stones(rng, 420, 0.8, 5.0, power=4)
    keep = step(0.45, 0.62, noise(rng, 90, 3))  # stones lie in drifts, not all over
    sh = sh * keep
    h = broad * 0.35 + mid * 0.5 + fine * 0.3 + grit * 0.06
    h = h / h.max() * 0.75
    ash = step(0.52, 0.72, noise(rng, 70, 4))
    col = mix(flat((0.25, 0.22, 0.182)), flat((0.315, 0.282, 0.236)), step(0.25, 0.75, broad * 0.5 + mid * 0.5))
    col = mix(col, flat((0.315, 0.302, 0.28)), ash * 0.4)
    col = mix(col, flat((0.16, 0.135, 0.11)), step(0.55, 0.8, noise(rng, 55, 4)) * 0.6)
    col *= (1 - 0.2 * cavity(h, 3.0) + (grit - 0.5) * 0.11 + (fine - 0.5) * 0.16)[..., None]
    stone = flat((0.36, 0.345, 0.32)) * (0.62 + 0.5 * tone + (grit - 0.5) * 0.3)[..., None]
    rim = np.clip(gaussian_filter(sh, 1.2, mode="wrap") * 1.6 - sh, 0, 1) * (sh < 0.1)
    col = mix(col * (1 - 0.4 * rim)[..., None], stone, step(0.05, 0.3, sh) * 0.85)
    return save("ground_earth", col, h + sh * 0.3)


def asphalt():
    """Old tarmac: worn aggregate, polished paler where wheels ran, patched, crazed and stained."""
    rng = np.random.default_rng(8)
    broad, mid, grit, speck = noise(rng, 170), noise(rng, 36), noise(rng, 3.2, 2), rng.random((N, N))
    speck = gaussian_filter(speck, 0.55, mode="wrap")
    speck = (speck - speck.mean()) / speck.std()
    lum = 0.165 + (broad - 0.5) * 0.09 + (mid - 0.5) * 0.05 + (grit - 0.5) * 0.045 + speck * 0.011
    # crazing: the borders between plates, only where the surface has failed
    pts = rng.random((260, 2)) * N
    from scipy.spatial import cKDTree
    ring = np.vstack([pts + [a, b] for a in (-N, 0, N) for b in (-N, 0, N)])
    y, x = np.mgrid[0:N, 0:N].astype(float)
    wx, wy = x + (noise(rng, 18, 4) - 0.5) * 34, y + (noise(rng, 18, 4) - 0.5) * 34
    d, _ = cKDTree(ring).query(np.stack([wy.ravel(), wx.ravel()], 1), k=2)
    gap = (d[:, 1] - d[:, 0]).reshape(N, N)
    failed = step(0.56, 0.68, noise(rng, 120, 4))
    crack = (1 - step(0.3, 1.5, gap)) * failed
    lost = step(0.72, 0.76, noise(rng, 70, 5)) * (0.4 + 0.6 * failed)  # the top layer gone
    col = flat((1.0, 0.985, 0.96)) * lum[..., None]
    col = mix(col, flat((0.13, 0.118, 0.1)) * (0.75 + 0.6 * grit + speck * 0.07)[..., None], lost * 0.8)
    col = mix(col, flat((0.05, 0.046, 0.042)), crack * 0.8)
    col = mix(col, flat((0.07, 0.066, 0.064)), step(0.66, 0.82, noise(rng, 60, 3)) * 0.55)  # oil and soot
    col = mix(col, flat((0.25, 0.225, 0.19)), step(0.56, 0.78, noise(rng, 100, 5)) * 0.4 * (0.5 + grit)) # dust
    return save("ground_asphalt", col, 0.6 + (mid - 0.5) * 0.15 + grit * 0.12 + speck * 0.02 - crack * 0.35 - lost * 0.22)


def grass(name="ground_grass", seed=21, count=15000, green=(0.18, 0.195, 0.115), dead=(0.31, 0.285, 0.17), bald=0.6, floor=0.42):
    """Dying grass: matted blades lying every way, thin and yellow, bare earth between."""
    rng = np.random.default_rng(seed)
    h, tone = np.zeros((N, N)), np.zeros((N, N))
    lean = noise(rng, 90, 3) * 7.0
    py, px = rng.random(count) * N, rng.random(count) * N
    for k in range(count):
        a = lean[int(py[k]), int(px[k])] + rng.normal(0, 0.7)
        ln, t = rng.uniform(4, 11), rng.random()
        s = np.arange(0, ln, 0.6)
        b = a + s * rng.normal(0, 0.05)
        iy = (py[k] + np.sin(b) * s).astype(int) % N
        ix = (px[k] + np.cos(b) * s).astype(int) % N
        up = (k / count) * 0.6 + 0.4 * (1 - s / ln)
        h[iy, ix], tone[iy, ix] = up, t
    h, tone = gaussian_filter(h, 0.55, mode="wrap"), gaussian_filter(tone, 0.4, mode="wrap")
    bare, dry = noise(rng, 60, 5), noise(rng, 130, 4)
    blade = mix(flat(green), flat(dead), step(0.3, 0.7, dry * 0.7 + tone * 0.3))
    col = blade * (floor + 0.95 * h * (0.7 + 0.5 * tone))[..., None]
    mud = flat((0.2, 0.172, 0.135)) * (0.7 + 0.6 * noise(rng, 7, 3))[..., None]
    k = step(bald, bald + 0.12, bare + (0.5 - h) * 0.12)
    col = mix(col, mud, k * 0.85)
    return save(name, col, h * 0.6 * (1 - k * 0.7) + noise(rng, 40, 3) * 0.4)


def meadow():
    """Rough hill grass: thicker, longer and greener, going to straw in patches; hardly any bare earth."""
    return grass("ground_meadow", 27, 26000, (0.2, 0.235, 0.12), (0.34, 0.32, 0.18), 0.78, 0.5)


def gravel():
    """Packed grit and small stones, trodden into the dirt."""
    rng = np.random.default_rng(34)
    sh, tone = stones(rng, 15000, 0.9, 3.2, power=3)
    broad, mid = noise(rng, 110, 4), noise(rng, 24, 3)
    dirt = flat((0.235, 0.21, 0.175)) * (0.75 + 0.5 * mid)[..., None]
    stone = mix(flat((0.33, 0.305, 0.27)), flat((0.36, 0.35, 0.335)), tone) * (0.62 + 0.42 * tone + 0.12 * sh)[..., None]
    k = step(0.08, 0.4, sh) * (1 - step(0.5, 0.7, broad) * 0.7)
    col = mix(dirt * (1 - 0.2 * cavity(sh, 1.5))[..., None], stone, k * 0.8)
    return save("ground_gravel", col, sh * 0.6 * k + mid * 0.4)


def grain():
    """Stone and concrete: blotches of damp and wear, grain, pits. An overlay (see the top)."""
    rng = np.random.default_rng(55)
    v = (noise(rng, 130, 5) - 0.5) * 0.7 + (noise(rng, 34, 4) - 0.5) * 0.45 + (noise(rng, 4, 2) - 0.5) * 0.3
    pits, _ = stones(rng, 900, 0.5, 2.0, power=5)
    v -= pits * 0.35 * step(0.4, 0.6, noise(rng, 60, 3))
    v -= step(0.62, 0.85, noise(rng, 90, 5, stretch=(1, 1))) * 0.25
    col = np.where(v[..., None] < 0, flat((0.02, 0.018, 0.015)), flat((1.0, 0.96, 0.88)))
    a = np.clip(np.where(v < 0, -v * 0.95, v * 0.36), 0, 0.6)
    img = np.dstack([col, a])
    Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, "ground_grain.png"))
    return np.dstack([flat((0.4, 0.39, 0.37)) * (1 - a[..., None]) + col * a[..., None], np.ones((N, N))])


# ---------------------------------------------------------------- roofing

R = 256


def tiles(rng, name, course, width, curve, chip, spread, tint):
    """Courses of overlapping slates or clay tiles, no two the same shade; some slipped, chipped or gone."""
    y, x = np.mgrid[0:R, 0:R].astype(float)
    wob = (noise(rng, 60, 3, R) - 0.5) * 2.2
    row = np.floor((y + wob) / course).astype(int) % (R // course)
    fy = ((y + wob) / course) % 1.0
    sx = x + (row % 2) * width / 2
    cl = np.floor(sx / width).astype(int) % (R // width)
    fx = (sx / width) % 1.0
    rnd = lambda: rng.random((R // course, R // width))[row, cl]
    tone, tilt, slip, hue = rnd(), rnd() - 0.5, rnd(), rnd()
    lower = 1 - (slip > 0.94) * 0.3 - chip * rnd() * np.abs(fx - 0.5) ** 2 * 1.6
    on = fy < lower
    edge = np.minimum(fx, 1 - fx) * width
    h = 0.35 + 0.5 * fy + tilt * (fx - 0.5) * 0.35 + curve * (np.sin(np.pi * fx) - 0.6)
    h = np.where(on, h, 0.2)
    h *= 0.55 + 0.45 * step(0.0, 1.3, edge)
    gone = rnd() > 0.985
    h = np.where(gone, 0.12, h)
    old = noise(rng, 90, 4, R)
    grit = noise(rng, 3, 2, R)
    lum = (0.8 + spread * (tone - 0.5) + (old - 0.5) * 0.45 + (grit - 0.5) * 0.25)
    lum *= 0.62 + 0.38 * step(0.0, 1.2, edge)
    lum *= np.where(on, 0.72 + 0.34 * step(0.0, 0.3, fy), 0.42)  # the shade under the course above
    lum = np.where(gone, 0.3, lum)
    col = flat((1, 1, 1), R) * lum[..., None]
    col = mix(col, col * np.array(tint), step(0.6, 0.9, hue))
    lichen = step(0.64, 0.8, noise(rng, 26, 4, R)) * step(0.45, 0.65, old)
    col = mix(col, flat((0.78, 0.82, 0.6), R) * lum[..., None], lichen * 0.5)
    return save(name, col, h)


def corrugated():
    """Corrugated iron sheets, lapped and nailed, dull zinc going to rust from the edges and nail holes."""
    rng = np.random.default_rng(71)
    y, x = np.mgrid[0:R, 0:R].astype(float)
    wave = 0.5 + 0.5 * np.cos(x / 5.333 * 2 * np.pi)
    sheet_h, sheet_w = 64, 64
    row = np.floor(y / sheet_h).astype(int)
    sx = x + (row % 2) * 21.33
    cl = np.floor(sx / sheet_w).astype(int) % (R // sheet_w)
    tone = rng.random((R // sheet_h, R // sheet_w))[row, cl]
    fy, fx = y % sheet_h, sx % sheet_w
    lap = 1 - step(0, 2.0, np.minimum(fy, sheet_h - fy))
    side = 1 - step(0, 1.6, np.minimum(fx, sheet_w - fx))
    rust = noise(rng, 70, 5, R) * 0.6 + noise(rng, 26, 4, R, stretch=(3.5, 0.6)) * 0.45 + tone * 0.18 + lap * 0.08
    k = step(0.6, 0.86, rust)
    streak = noise(rng, 30, 4, R, stretch=(5, 0.5))
    lum = 0.74 + (tone - 0.5) * 0.24 + (streak - 0.5) * 0.4 + (noise(rng, 3, 2, R) - 0.5) * 0.12
    col = flat((0.97, 0.99, 1.0), R) * lum[..., None]
    col = mix(col, flat((0.78, 0.5, 0.34), R) * (0.55 + 0.8 * streak)[..., None], k * 0.6)
    col = mix(col, flat((0.42, 0.28, 0.21), R), step(0.86, 1.0, rust) * 0.6)
    col *= (0.7 + 0.36 * wave)[..., None] * (1 - 0.5 * lap)[..., None] * (1 - 0.28 * side)[..., None]
    return save("roof_iron", col, wave * 0.6 + tone * 0.12 + (1 - fy / sheet_h) * 0.0 + (fy / sheet_h) * 0.25)


def felt():
    """A flat roof: tarred felt in strips, patched, blistered and ponded, with gravel trodden in."""
    rng = np.random.default_rng(83)
    y, x = np.mgrid[0:R, 0:R].astype(float)
    wob = (noise(rng, 50, 3, R) - 0.5) * 3
    strip = np.floor((y + wob) / 32).astype(int) % 8
    tone = rng.random(8)[strip]
    seam = 1 - step(0, 1.7, np.minimum((y + wob) % 32, 32 - (y + wob) % 32))
    pond = step(0.55, 0.7, noise(rng, 80, 4, R))
    sh, st = stones(rng, 1500, 0.5, 1.6, R, 3)
    sh = sh * step(0.42, 0.62, noise(rng, 60, 3, R))
    lum = 0.66 + (tone - 0.5) * 0.22 + (noise(rng, 24, 4, R) - 0.5) * 0.4 + (noise(rng, 3, 2, R) - 0.5) * 0.22 - pond * 0.16
    ring = np.exp(-((noise(rng, 80, 4, R) - 0.55) / 0.02) ** 2) * 0.1
    col = flat((1, 0.99, 0.97), R) * (lum * (1 - 0.4 * seam) + ring)[..., None]
    col = mix(col, flat((1.0, 0.97, 0.92), R) * (0.7 + 0.5 * st)[..., None], step(0.1, 0.4, sh) * 0.6)
    return save("roof_felt", col, 0.4 + seam * 0.3 + sh * 0.4 - pond * 0.12 + noise(rng, 30, 3, R) * 0.2)


def lead():
    """Lead sheet over rolls: long panels with raised seams, streaked pale and dark by the weather."""
    rng = np.random.default_rng(97)
    y, x = np.mgrid[0:R, 0:R].astype(float)
    cl = np.floor(x / 21.333).astype(int) % 12
    fx = np.abs((x % 21.333) - 10.667)
    roll = step(8.6, 10.4, fx)
    off = rng.integers(0, 64, 12)[cl]
    fy = (y + off) % 64
    lap = 1 - step(0, 1.8, np.minimum(fy, 64 - fy))
    tone = rng.random((4, 12))[np.floor((y + off) / 64).astype(int) % 4, cl]
    streak = noise(rng, 26, 4, R, stretch=(5, 0.6))
    lum = 0.76 + (tone - 0.5) * 0.18 + (streak - 0.5) * 0.4 + (noise(rng, 40, 4, R) - 0.5) * 0.3 + (noise(rng, 3, 2, R) - 0.5) * 0.08
    lum = lum * (1 - 0.35 * lap) * (1 - 0.3 * step(6.6, 8.6, fx) * (1 - roll)) + roll * 0.08
    col = flat((0.98, 1.0, 1.02), R) * lum[..., None]
    col = mix(col, flat((0.72, 0.84, 0.74), R) * lum[..., None], step(0.6, 0.85, noise(rng, 50, 4, R)) * 0.5)
    return save("roof_lead", col, roll * 0.7 + lap * 0.15 + (streak - 0.5) * 0.1 + 0.2 + noise(rng, 30, 3, R) * 0.12)


if __name__ == "__main__":
    made = [earth(), asphalt(), grass(), meadow(), gravel(), grain()]
    roofs = [tiles(np.random.default_rng(61), "roof_slate", 8, 8, 0.0, 0.5, 0.5, (0.9, 0.97, 1.08)),
             tiles(np.random.default_rng(62), "roof_clay", 8, 8, 0.55, 0.3, 0.55, (0.8, 0.74, 0.72)), corrugated(), felt(), lead()]
    if len(sys.argv) > 1:
        a = np.hstack([m[..., :3] * 1.3 for m in made])
        b = np.hstack([np.vstack([r[..., :3], r[..., :3]]) * 0.45 for r in roofs])
        b = np.hstack([b, np.zeros((512, a.shape[1] - b.shape[1], 3))])
        Image.fromarray((np.clip(np.vstack([a, b]), 0, 1) * 255).astype(np.uint8)).save(sys.argv[1])
