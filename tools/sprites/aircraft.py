"""The Legion's Kestrel gunship for StarFront's sprites (see bake.py, which bakes it):

    python3 tools/sprites/bake.py kestrel [--quick]

An old, heavily armoured ground-attack craft: a slab-sided fuselage with a stepped two-man cockpit,
two turbines bolted to its shoulders, cranked wings each with a lift fan in a ring, guns in the wing
roots, rocket pods outboard, and a single tail boom with a broad tailplane.

Written to sprites/: kestrel (the craft, with open holes where its fans are), kestrel_rotor (one
fan's blades, blurred by their spin: the game turns it under the hole), and kestrel_shadow (its
soft shadow on the ground, far below). x forward, y to its right, as in bake.py.
"""
import math
import os

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

RECT = (-60.0, -56.0, 60.0, 56.0)   # Support.Kestrel.SIZE is its size
FAN = (-1.0, 24.0)                  # the fans' middles (and mirrored): Support.Kestrel.FANS
FAN_R = 9.6
ROTOR_RECT = (-10.0, -10.0, 10.0, 10.0)
WING_Z = 20.0
PX = 0.25
SHADOW_PAD = 8.0                    # Support.Kestrel.SHADOW_PAD


def craft_materials(mats):
    """The Legion's vehicle paint, aged for the air: smaller plates, no mud, more bare metal."""
    olive = (0.285, 0.295, 0.215)
    mats.update({
        "skin": {"pattern": "plates", "col": olive, "scale": 6.5, "wear": 0.5, "dirt": 0.12},
        "skin_dark": {"pattern": "plates", "col": tuple(c * 0.74 for c in olive), "scale": 5.0, "wear": 0.55, "dirt": 0.15},
        "patch": {"pattern": "plain", "col": (0.27, 0.255, 0.215), "wear": 0.65},
        "bare": {"pattern": "metal", "col": (0.27, 0.265, 0.25), "wear": 0.4, "shine": 0.06},
        "cowl": {"pattern": "plates", "col": (0.21, 0.215, 0.18), "scale": 4.0, "wear": 0.6},
        "duct": {"pattern": "metal", "col": (0.19, 0.19, 0.175), "wear": 0.5, "shine": 0.08},
        "glass": {"pattern": "lens", "col": (0.05, 0.066, 0.07), "shine": 0.07},
        "vent": {"pattern": "grille", "cols": [(0.2, 0.2, 0.17), (0.035, 0.035, 0.03)], "scale": 1.0, "wear": 0.3},
        "band": {"pattern": "plain", "col": (0.50, 0.46, 0.36), "wear": 0.8},
        "blade": {"pattern": "metal", "col": (0.15, 0.15, 0.145), "shine": 0.06},
        "sunburst": {"pattern": "sunburst", "cols": [olive, (0.40, 0.33, 0.18)], "wear": 0.85},
        "nozzle": {"pattern": "metal", "col": (0.16, 0.13, 0.11), "wear": 0.3},
    })
    return mats


def loft(m, sections, mat):
    """An eight-sided body through sections (x, half width, bottom, top), one solid between each pair."""
    def ring(s):
        x, w, z0, z1 = s
        h = z1 - z0
        return [(x, k * y * w, z0 + f * h) for k in (-1, 1) for y, f in ((0.6, 0.0), (1.0, 0.3), (1.0, 0.62), (0.52, 1.0))]
    for a, b in zip(sections, sections[1:]):
        m.convex(ring(a) + ring(b), mat)


def kestrel(m):
    # the fuselage, from the nose to the end of the tail boom
    loft(m, [(47.0, 2.0, 13.5, 17.0), (42.0, 4.3, 12.0, 19.0), (31.0, 6.0, 11.0, 21.5), (20.0, 7.4, 10.0, 24.5), (6.0, 8.4, 9.0, 27.0),
             (-14.0, 8.2, 9.0, 27.0), (-27.0, 5.4, 11.0, 25.0), (-41.0, 3.0, 14.0, 23.0), (-54.0, 1.9, 16.0, 21.5)], "skin")
    # the nose: a bare armoured cap, the sight, and the rotor cannon slung under it to one side
    loft(m, [(47.8, 1.6, 13.4, 16.6), (43.6, 4.1, 12.0, 19.0)], "bare")
    m.box((37.5, 3.6, 14.0), (45.5, 6.8, 18.2), "skin_dark", chamfer=0.8)
    for k in range(3):
        m.cyl((45.0, 5.2 + (k - 1) * 0.95, 16.2 + (0.6 if k == 1 else 0.0)), (55.0, 5.2 + (k - 1) * 0.95, 16.2 + (0.6 if k == 1 else 0.0)), 0.5, "gun")
    m.box((52.2, 3.6, 15.0), (53.4, 6.8, 17.3), "gun_dark", chamfer=0.3)
    m.ellipsoid((41.0, -5.0, 16.0), (2.4, 1.7, 1.8), "gun_dark")
    m.ellipsoid((42.4, -5.2, 16.2), (1.2, 1.0, 1.4), "lens")
    # the cockpit: two armoured canopies, one behind and above the other, flat dark panes in steel frames
    for x0, x1, w, z0, rise in ((30.0, 39.5, 3.3, 19.4, 2.8), (17.0, 27.5, 3.9, 22.6, 3.4)):
        xm0, xm1 = x0 + (x1 - x0) * 0.2, x0 + (x1 - x0) * 0.58
        low = [(x0, w * 0.75), (xm0, w), (xm1, w), (x1, w * 0.45)]
        top = [(xm0, w * 0.55), (xm1, w * 0.5)]
        m.convex([(x, s * y, z0 - 2.0) for x, y in low for s in (-1, 1)] + [(x, s * y, z0 - (0.9 if x == x1 else 0.0)) for x, y in low for s in (-1, 1)]
                 + [(x, s * y, z0 + rise) for x, y in top for s in (-1, 1)], "glass")
        zt = z0 + rise
        for s in (-1, 1):
            for a, b in (((xm0, s * w, z0), (xm0, s * w * 0.55, zt)), ((xm1, s * w, z0), (xm1, s * w * 0.5, zt)),
                         ((xm0, s * w * 0.55, zt), (xm1, s * w * 0.5, zt)), ((xm1, s * w * 0.5, zt), (x1, s * w * 0.45, z0 - 0.9)),
                         ((x0, s * w * 0.75, z0), (xm0, s * w * 0.55, zt)), ((x0, s * w * 0.75, z0), (xm0, s * w, z0)),
                         ((xm0, s * w, z0), (xm1, s * w, z0)), ((xm1, s * w, z0), (x1, s * w * 0.45, z0 - 0.9))):
                m.capsule(a, b, 0.34, "bare")
        for x, y in top:
            m.capsule((x, -y, zt), (x, y, zt), 0.34, "bare")
    # the back: a raised spine with a cable run, a hatch, cooling grilles, bolted-on plates
    m.box((-24.0, -2.0, 24.0), (14.0, 2.0, 28.2), "skin_dark", chamfer=0.8)
    m.capsule((-22.0, 0.9, 28.2), (6.0, 0.9, 28.2), 0.42, "gun_dark")
    m.capsule((-18.0, -0.4, 28.2), (11.0, -0.4, 28.2), 0.3, "bare")
    m.box((7.2, -1.6, 28.0), (12.0, 1.6, 28.8), "bare", chamfer=0.3)
    for x in (-19.0, -10.0, -1.0):
        m.box((x - 0.5, -2.2, 25.0), (x + 0.5, 2.2, 28.7), "bare", chamfer=0.2)
    m.capsule((-13.0, -1.4, 28.4), (-20.5, -2.6, 34.0), 0.18, "gun_dark")           # aerials
    m.capsule((28.4, 0.0, 22.4), (26.0, 0.0, 26.0), 0.2, "gun_dark")
    # the tail: worn recognition bands, the fin, a broad tailplane with end plates
    for x in (-32.0, -35.0):
        w = 5.4 + (x + 27.0) * 2.4 / 14.0 + 0.12
        zt = 25.0 + (x + 27.0) * 2.0 / 14.0
        loft(m, [(x + 0.7, w, 12.0, zt + 0.15), (x - 0.7, w - 0.2, 12.0, zt + 0.02)], "band")
    for s in (-1, 1):
        plan = [(-41.0, 1.5), (-46.5, 19.0), (-53.5, 19.0), (-54.0, 1.5)]
        m.convex([(x, s * y, z) for x, y in plan for z in (18.0, 19.4)], "skin")
        m.box((-54.6, min(s * 3.5, s * 17.5), 18.0), (-51.0, max(s * 3.5, s * 17.5), 19.75), "skin_dark", chamfer=0.3)  # the elevator
        m.convex([(x, s * y, z) for y in (18.4, 19.8) for x, z in ((-43.5, 18.0), (-47.0, 24.0), (-55.5, 24.0), (-56.0, 16.0), (-46.0, 15.0))], "skin_dark")
        m.capsule((-46.5, s * 9.0, 19.5), (-40.5, s * 2.4, 19.8), 0.35, "bare")        # a brace
    m.convex([(x, y, z) for y in (-0.75, 0.75) for x, z in ((-37.0, 21.0), (-46.5, 33.0), (-54.5, 33.0), (-55.0, 19.0))], "skin_dark")
    m.box((-55.5, -1.1, 23.0), (-53.6, 1.1, 32.0), "bare", chamfer=0.3)

    for s in (-1, 1):
        # the wings: thick at the root, cranked back past the fan, thin at the tip
        def panel(plan, mat, z0=WING_Z - 2.6, z1=WING_Z, inset=0.0):
            m.prism_xy([(x, s * y) for x, y in plan], z0, z1, mat, inset=inset)
        panel([(20.0, 6.0), (13.0, 27.0), (-14.5, 27.0), (-16.5, 6.0)], "skin", inset=0.5)
        panel([(13.6, 25.0), (12.0, 33.0), (-5.0, 51.0), (-13.5, 52.0), (-15.0, 25.0)], "skin", inset=0.6)
        # a bare steel leading edge, chipped by years of flak
        for a, b in (((19.4, 7.5), (13.2, 26.0)), ((13.2, 26.0), (11.6, 33.0)), ((11.6, 33.0), (-5.0, 50.4))):
            m.capsule((a[0], s * a[1], WING_Z - 0.9), (b[0], s * b[1], WING_Z - 0.9), 0.95, "bare")
        # flaps and ailerons behind their hinge lines, with their actuators
        panel([(-14.2, 9.0), (-14.2, 23.0), (-19.0, 22.5), (-19.8, 9.0)], "skin_dark", WING_Z - 1.6, WING_Z - 0.3, 0.3)
        panel([(-13.0, 31.0), (-11.6, 49.5), (-16.4, 49.5), (-18.2, 31.0)], "skin_dark", WING_Z - 1.6, WING_Z - 0.3, 0.3)
        for y in (12.0, 20.0, 34.5, 45.5):
            m.box((-16.5, s * y - 0.45, WING_Z - 0.8), (-10.8, s * y + 0.45, WING_Z + 0.75), "bare", chamfer=0.3)
        # the lift fan's ring, its guard bars and hub (the hole itself is cut after the bake)
        fx, fy = FAN[0], s * FAN[1]
        m.cyl((fx, fy, WING_Z - 0.5), (fx, fy, WING_Z + 0.15), FAN_R, "soot")
        n = 36
        for k in range(n):
            a0, a1 = k * math.tau / n, (k + 1) * math.tau / n
            r = FAN_R + 1.1
            m.capsule((fx + math.cos(a0) * r, fy + math.sin(a0) * r, WING_Z + 0.6), (fx + math.cos(a1) * r, fy + math.sin(a1) * r, WING_Z + 0.6), 1.25, "duct")
        for k in range(12):
            a = (k + 0.5) * math.tau / 12
            m.ellipsoid((fx + math.cos(a) * (FAN_R + 1.2), fy + math.sin(a) * (FAN_R + 1.2), WING_Z + 1.8), (0.36, 0.36, 0.3), "bare")
        for k in range(3):
            a = k * math.pi / 3 + math.pi / 6
            c, d = math.cos(a) * (FAN_R + 0.6), math.sin(a) * (FAN_R + 0.6)
            m.capsule((fx - c, fy - d, WING_Z + 1.8), (fx + c, fy + d, WING_Z + 1.8), 0.42, "bare")
        m.cyl((fx, fy, WING_Z + 1.4), (fx, fy, WING_Z + 2.8), 2.1, "duct")
        m.ellipsoid((fx, fy, WING_Z + 2.8), (1.4, 1.4, 0.7), "bare")
        # the turbine on its shoulder: intake, banded cowl, scorched nozzle
        y = s * 8.6
        m.shell((13.0, y, 25.0), (-19.0, y, 24.0), (3.9, 3.9), (3.4, 3.2), "cowl", p=2.6, ends=8)
        m.frustum((12.0, y, 25.0), (15.2, y, 25.0), 3.8, 4.2, "bare", sides=16)
        m.cyl((15.0, y, 25.0), (15.4, y, 25.0), 3.5, "soot")
        m.ellipsoid((15.2, y, 25.0), (1.7, 1.4, 1.4), "bare")
        for x in (7.5, -3.0, -12.5):
            m.cyl((x - 0.45, y, 24.8), (x + 0.45, y, 24.8), 4.05, "bare")
        m.box((-10.5, y - 1.7, 26.0), (-5.0, y + 1.7, 28.75), "vent", chamfer=0.2)
        m.box((-0.5, y - 1.5, 26.0), (4.8, y + 1.5, 29.1), "patch", chamfer=0.3)
        m.frustum((-18.0, y, 24.0), (-26.5, y, 23.6), 3.3, 2.5, "nozzle", sides=16)
        for x in (-20.0, -22.4, -24.8):
            m.cyl((x - 0.3, y, 23.9), (x + 0.3, y, 23.9), 3.35 - (-20.0 - x) * 0.09, "soot")
        # the cannon in the wing root: its fairing, a long barrel, the muzzle brake
        y = s * 12.8
        m.box((3.0, y - 1.7, WING_Z - 2.0), (19.5, y + 1.7, WING_Z + 1.9), "skin_dark", chamfer=0.9)
        m.cyl((19.0, y, WING_Z - 0.2), (31.5, y, WING_Z - 0.2), 0.72, "gun")
        m.cyl((19.0, y, WING_Z - 0.2), (22.5, y, WING_Z - 0.2), 1.15, "gun_dark")
        m.cyl((29.6, y, WING_Z - 0.2), (32.2, y, WING_Z - 0.2), 1.05, "gun_dark")
        # rocket pods under the outer wing, showing ahead of it, with their noses capped in soot
        for yy, xf in ((36.5, 17.5), (42.2, 12.5)):
            y = s * yy
            m.cyl((xf - 15.0, y, WING_Z - 4.4), (xf, y, WING_Z - 4.4), 2.6, "cowl")
            m.cyl((xf - 1.4, y, WING_Z - 4.4), (xf + 0.1, y, WING_Z - 4.4), 2.75, "gun_dark")
            m.cyl((xf - 4.6, y, WING_Z - 4.4), (xf - 3.9, y, WING_Z - 4.4), 2.75, "band")
        # odd replacement plates, a fuel cap, the tip's rail, the Dominion's sunburst
        m.box((-11.5, min(s * 38.5, s * 44.5), WING_Z - 0.4), (-6.2, max(s * 38.5, s * 44.5), WING_Z + 0.35), "patch" if s > 0 else "skin_dark", chamfer=0.15)
        m.cyl((10.2, s * 15.8 + s * 1.2, WING_Z), (10.2, s * 17.0, WING_Z + 0.5), 1.0, "bare")
        m.capsule((-1.5, s * 51.6, WING_Z - 0.8), (-17.0, s * 52.0, WING_Z - 0.8), 1.05, "skin_dark")
        with m.group((0.5, s * 39.6, WING_Z + 0.05)):
            m.emblem(4.1, "sunburst", turn=0.0)


def rotor(m):
    """One fan's blades, seven to a fan, on their hub."""
    for k in range(7):
        a = k * math.tau / 7
        with m.group((0, 0, 10.0), rz=math.degrees(a)):
            m.convex([(1.4, -0.9, 0.0), (1.4, 0.9, 0.9), (9.3, -1.5, 0.1), (9.3, 1.3, 0.8), (1.4, -0.9, 0.3), (1.4, 0.9, 1.2), (9.3, -1.5, 0.4), (9.3, 1.3, 1.1)], "blade")
    m.cyl((0, 0, 9.0), (0, 0, 11.6), 2.2, "gun_dark")


def _noise(shape, sigma, seed):
    n = gaussian_filter(np.random.default_rng(seed).standard_normal(shape), sigma)
    return n / n.std()


def weather(rgba):
    """What years of flying leave on it: a faded two-tone scheme, soot swept back from the nozzles
    and the guns, oil streaked back along the airflow."""
    H, W = rgba.shape[:2]
    x = RECT[0] + (np.arange(W) + 0.5) * PX
    y = (RECT[1] + (np.arange(H) + 0.5) * PX)[:, None]
    lum = rgba[..., :3].mean(-1, keepdims=True)
    tone = np.clip(_noise((H, W), 26, 4) * 2.2 - 0.3, 0, 1)[..., None]   # patches of a browner, darker paint
    rgb = rgba[..., :3] * (1 - 0.26 * tone * np.array([0.8, 1.0, 1.0]))
    streak = np.clip(_noise((H, W), (1.3, 22), 7) - 0.5, 0, 1.6) / 1.6
    rgb = rgb * (1 - 0.34 * streak[..., None])
    pale = np.clip(_noise((H, W), (1.0, 14), 9) - 1.0, 0, 1)
    rgb = rgb + lum * 0.22 * pale[..., None]
    soot = np.zeros((H, W))
    for s in (-1, 1):
        for sx, sy, w, ln in ((-19.0, 8.6, 3.4, 26.0), (20.0, 12.8, 1.8, 14.0)):
            back = np.clip((sx - x) / ln, 0, 1)
            soot += np.exp(-((y - s * sy) / (w * (1 + back))) ** 2) * np.where(x < sx, 1 - back, np.exp(-((x - sx) / 2.0) ** 2))
    soot = np.clip(soot * (0.75 + 0.2 * _noise((H, W), (1.5, 8), 3)), 0, 1)[..., None]
    rgb = rgb * (1 - 0.6 * soot)
    return np.dstack([np.clip(rgb, 0, None), rgba[..., 3]])


def cut_fans(rgba, nrm):
    """Opens the holes for the fans: everything inside the rings below the guard bars."""
    H, W = rgba.shape[:2]
    x = RECT[0] + (np.arange(W) + 0.5) * PX
    y = (RECT[1] + (np.arange(H) + 0.5) * PX)[:, None]
    for s in (-1, 1):
        d = np.hypot(x - FAN[0], y - s * FAN[1])
        inside = np.clip((FAN_R + 0.2 - d) / PX, 0, 1)
        low = np.clip((WING_Z + 1.2 - nrm[..., 3]) / 0.9, 0, 1)
        rgba[..., 3] *= 1 - inside * low
    return rgba


def spin(img, degrees=9.0, steps=13):
    """The blades blurred by their own turning."""
    a = np.asarray(img, np.float32) / 255.0
    a[..., :3] *= a[..., 3:]
    n = a.shape[0]
    c = (n - 1) / 2.0
    yy, xx = np.mgrid[0:n, 0:n] - c
    out = np.zeros_like(a)
    for t in np.radians(np.linspace(-degrees, degrees, steps)):
        at = [math.sin(t) * xx + math.cos(t) * yy + c, math.cos(t) * xx - math.sin(t) * yy + c]
        for k in range(4):
            out[..., k] += map_coordinates(a[..., k], at, order=1) / steps
    out[..., :3] /= np.maximum(out[..., 3:], 1e-4)
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def bake_aircraft(pool, q):
    import bake as b
    print("kestrel:")
    m = b.Model(craft_materials(b.materials("legion")))
    kestrel(m)
    rgba, nrm, _ = b.bake(m, RECT, px=PX, pool=pool, ao_dist=9.0, **q)
    rgba = cut_fans(weather(rgba), nrm)
    b.save_strip([b.to_images(rgba, nrm, gain=1.75)], "kestrel")
    # half the size, with SHADOW_PAD of clear space for its soft edge
    a = np.pad(rgba[..., 3], int(SHADOW_PAD / PX))
    a = gaussian_filter(a, 1.6 / PX)
    a = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "L")
    a = a.resize((a.width // 2, a.height // 2), Image.BOX)
    sh = Image.new("RGBA", a.size, (0, 0, 0, 0))
    sh.putalpha(a)
    sh.save(os.path.join(b.OUT, "kestrel_shadow.png"), optimize=True)
    m = b.Model(craft_materials(b.materials("legion")))
    rotor(m)
    rgba, nrm, _ = b.bake(m, ROTOR_RECT, px=PX, pool=pool, **q)
    spin(b.to_images(rgba, nrm)[0]).save(os.path.join(b.OUT, "kestrel_rotor.png"), optimize=True)
