"""StarFront's vehicles, as models for the sprite baker (`bake.py vigil`, or `bake.py vehicles`
for them all).

Seen from straight above, a vehicle only looks solid if its shape shows from up there. So nothing
here is a box with straight sides: armour slopes in as it rises, in tiers of different heights;
plates are bolted on and overlap; tracks are real links running over their wheels; and things
stand up off the deck to throw shade on what's below them.

Units, axes and heights are bake.py's (x forward, y to its right, z up). What a builder should
show is set on the model: m.roll (how far the tracks or wheels have turned, map units), m.wreck,
m.steered (leave out the front wheels: they have a picture of their own, <kind>_wheel, that the game turns),
and m.hurt (the picture battle damage is cut from: a skirt plate gone amidships and the track or
wheel gone at the back, on both sides).
"""
import math

import infantry

PX = 1.0 / 6.0    # map units a pixel
PITCH = 4.0       # a track link's length: the hull's four frames move it on a quarter each
HURT_SPLIT = -0.2  # x length: behind it the hurt picture shows the broken track, ahead of it the lost plate
HURT_TAIL = 24.0  # map units the hurt picture reaches further back, for the trailing links
HURT_SIDE = 4.0   # and further out each side (both a whole number of pixels in the height images too)


def vehicle_materials(faction, base):
    """Extra materials for vehicles, on top of the vehicle and soldier sets."""
    m = infantry.soldier_materials(faction, base)
    coat = base["hull"]["col"]
    sworn = faction == "sworn"
    if sworn:
        coat = tuple(c * k for c, k in zip(coat, (0.92, 0.9, 0.9)))
    paint = lambda k, **kw: dict({"pattern": "paint", "col": tuple(min(1.0, c * k) for c in coat), "scale": 9.0,
                                  "wear": 0.4, "dirt": 0.35, "shine": 0.05 if sworn else 0.0}, **kw)
    m.update({
        "paint": paint(1.0), "paint_hi": paint(1.14, dirt=0.2), "paint_lo": paint(0.8, dirt=0.45), "paint_dark": paint(0.55, wear=0.5),
        "paint_soot": paint(0.45, wear=0.2, dirt=0.15),
        "primer": {"pattern": "paint", "col": (0.33, 0.2, 0.13), "scale": 6.0, "wear": 0.6, "dirt": 0.3},
        "edge": {"pattern": "metal", "col": (0.3, 0.29, 0.28), "wear": 0.4, "dirt": 0.2, "shine": 0.05},
        "bronze": {"pattern": "metal", "col": (0.55, 0.42, 0.22), "wear": 0.3, "dirt": 0.2, "shine": 0.05},
        "under": {"pattern": "metal", "col": (0.13, 0.125, 0.12), "wear": 0.2, "dirt": 0.5},
        "void": {"pattern": "plain", "col": (0.035, 0.033, 0.03)},
        "link": {"pattern": "metal", "col": (0.2, 0.19, 0.18), "wear": 0.2, "dirt": 0.55},
        "pad": {"pattern": "metal", "col": (0.36, 0.34, 0.31), "wear": 0.3, "dirt": 0.45},
        "bolt": {"pattern": "metal", "col": tuple(min(1.0, c * 1.2) for c in coat), "dirt": 0.1},
        "marking": {"pattern": "paint", "col": (0.62, 0.56, 0.42), "scale": 3.0, "wear": 0.8, "dirt": 0.25},
        "lug": {"pattern": "plain", "col": (0.2, 0.19, 0.175), "dirt": 0.6},
        "carcass": {"pattern": "plain", "col": (0.09, 0.085, 0.08), "dirt": 0.5},
        "bone": {"pattern": "paint", "col": (0.6, 0.54, 0.42), "scale": 5.0, "wear": 0.5, "dirt": 0.3},
        "scroll": {"pattern": "scroll", "cols": [(0.6, 0.54, 0.41), (0.22, 0.14, 0.09)], "dirt": 0.2},
        "blue_glow": {"pattern": "glow", "col": (0.3, 0.58, 0.8), "emit": 0.35},
        "sunburst": dict(base["sunburst"], cols=[coat, (0.62, 0.49, 0.25)]),
        "chain": dict(base["chain"], cols=[coat, (0.62, 0.49, 0.25)]),
    })
    if base["hull"].get("burn", 0) > 0:  # a wreck: scorched and rusting, not plain black
        for k, v in m.items():
            v = m[k] = dict(v, burn=0.72, emit=0.0, shine=0.0, wear=max(v.get("wear", 0), 0.9))
            if v["pattern"] in ("glow", "lens"):
                v.update(pattern="plain", col=(0.04, 0.04, 0.04))
    return m


# ---------------------------------------------------------------- shared parts

def tier(m, x0, x1, hw, z0, x0t, x1t, hwt, z1, mat, cut=0.0, cut_t=None):
    """A block of armour whose four sides slope: x0..x1 by +-hw at z0, drawn in to x0t..x1t by
    +-hwt at z1. cut: its front corners cut away by this much (cut_t: at the top)."""
    cut_t = cut if cut_t is None else cut_t
    pts = []
    for a, b, w, c, z in ((x0, x1, hw, cut, z0), (x0t, x1t, hwt, cut_t, z1)):
        for s in (-1, 1):
            pts += [(a, s * w, z), (b - c, s * w, z), (b, s * (w - c), z)]
    m.convex(pts, mat)


def side(m, x, s, lo, hi, t):
    """A frame lying on a sloping side (s: which), a share t of the way up from lo to hi, both
    (half width, height): its x runs forward, its z out of the armour."""
    ang = math.degrees(math.atan2(hi[1] - lo[1], lo[0] - hi[0]))
    return m.group((x, s * (lo[0] + (hi[0] - lo[0]) * t), lo[1] + (hi[1] - lo[1]) * t), rx=-s * ang)


def slope(m, y, lo, hi, t):
    """The same on a sloping front or back: lo and hi are (x, height)."""
    ang = math.degrees(math.atan2(hi[1] - lo[1], lo[0] - hi[0]))
    return m.group((lo[0] + (hi[0] - lo[0]) * t, y, lo[1] + (hi[1] - lo[1]) * t), ry=ang if lo[0] > hi[0] else ang - 180.0)


def bolts(m, a, b, n, r=0.42, mat="bolt"):
    """A row of n domed bolt heads from a to b."""
    for k in range(n):
        t = k / max(n - 1, 1)
        m.ellipsoid(infantry._at(a, b, t), (r, r, r * 0.8), mat)


def plate(m, x0, x1, y0, y1, th, mat, bevel=0.5, bolt=True, z=0.0):
    """A plate bolted on, lying in the group's frame, edges bevelled, a bolt at each corner and
    along its long sides."""
    m.box((x0, y0, z - 0.4), (x1, y1, z + th), mat, chamfer=min(bevel, th * 0.9))
    if bolt:
        e = bevel + 0.55
        n = max(2, int((x1 - x0) / 3.4) + 1)
        for y in (y0 + e, y1 - e) if y1 - y0 > 3.2 else ((y0 + y1) / 2,):
            bolts(m, (x0 + e, y, z + th), (x1 - e, y, z + th), n)


def numeral(m, text, size, mat="marking"):
    """Roman numerals painted in the group's frame, read from behind the vehicle (top forward)."""
    w = size * 0.17
    adv = {"I": 0.42, "V": 0.85, "X": 0.85}
    total = sum(adv[c] for c in text) * size
    y = -total / 2
    for c in text:
        cw = adv[c] * size
        mid = y + cw / 2
        for a, b in {"I": ((0, 0),), "V": ((-0.32, 0), (0.32, 0)), "X": ((-0.3, 0.3), (0.3, -0.3))}[c]:
            p, q = (size / 2, mid + a * size), (-size / 2, mid + b * size)
            ln = math.hypot(q[0] - p[0], q[1] - p[1])
            with m.group(((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0), rz=math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))):
                m.box((-ln / 2, -w / 2, -0.3), (ln / 2, w / 2, 0.07), mat)
        y += cw


def fan(m, x, y, z, r, rim="paint_lo"):
    """An engine fan under its guard: a raised ring, blades in the dark well, crossbars over it."""
    n = 14
    for k in range(n):  # the ring, as a circle of blocks (so the well inside it stays open)
        with m.group((x, y, z), rz=360.0 * k / n):
            m.box((r - 0.2, -r * 0.24, -0.6), (r + 1.0, r * 0.24, 1.3), rim, chamfer=0.45)
    m.cyl((x, y, z - 0.9), (x, y, z - 0.5), r + 0.2, "void")
    for k in range(7):
        with m.group((x, y, z - 0.1), rz=360.0 * k / 7):
            with m.group((r * 0.55, 0, 0), rx=32):
                m.box((-r * 0.42, -r * 0.19, -0.1), (r * 0.42, r * 0.19, 0.1), "edge")
    m.ellipsoid((x, y, z), (r * 0.26, r * 0.26, 0.8), "under")
    for a in (45, 135):
        with m.group((x, y, z + 0.8), rz=a):
            m.box((-r, -0.2, 0), (r, 0.2, 0.35), "under")


def handle(m, a, b, h=0.8, r=0.24):
    up = lambda p: (p[0], p[1], p[2] + h)
    m.capsule(a, up(a), r, "edge")
    m.capsule(up(a), up(b), r, "edge")
    m.capsule(up(b), b, r, "edge")


def lamp(m, x, y, z, r=1.5):
    m.shell((x - 2.0, y, z), (x + 0.8, y, z), (r * 0.8, r * 0.8), (r, r), "edge", p=2, ends=6)
    with m.group((x + 0.7, y, z), ry=-35):
        m.ellipsoid((0, 0, 0), (r * 0.5, r * 0.82, r * 0.82), "void" if m.wreck else "lamp")
    for s in (-1, 1):  # its guard
        m.capsule((x - 0.8, y + s * (r + 0.4), z + r * 0.5), (x + 1.7, y + s * 0.5, z + r * 0.7), 0.2, "under")


def cable(m, pts, r=0.42, mat="edge"):
    for a, b in zip(pts, pts[1:]):
        m.capsule(a, b, r, mat)


def tarp(m, a, b, r):
    """A rolled tarpaulin, lashed with straps."""
    m.shell(a, b, (r, r), (r * 0.94, r * 0.94), "blanket_wool", p=2, ends=12)
    for t in (0.2, 0.5, 0.8):
        m.cyl(infantry._at(a, b, t - 0.02), infantry._at(a, b, t + 0.02), r + 0.12, "leather_dark")


def jerrycan(m, x, y, z):
    m.shell((x - 1.7, y, z + 1.6), (x + 1.7, y, z + 1.6), (1.3, 1.9), (1.3, 1.9), "olive", p=5, ends=8)
    m.box((x - 1.0, y - 0.22, z + 3.3), (x + 1.0, y + 0.22, z + 3.8), "under")
    for s in (-1, 1):
        with m.group((x, y, z + 3.42), rz=s * 32):
            m.box((-1.4, -0.12, -0.1), (1.4, 0.12, 0.12), "trousers")


def crate(m, x0, x1, y0, y1, z0, z1, mat="crate"):
    m.box((x0, y0, z0), (x1, y1, z1), mat, chamfer=0.35)
    for x in (x0 + (x1 - x0) * 0.22, x0 + (x1 - x0) * 0.72):
        m.box((x, y0 - 0.12, z0), (x + 0.7, y1 + 0.12, z1 + 0.14), "leather_dark", chamfer=0.1)


def scroll(m, x0, x1, y, hw, z):
    """An oath scroll fixed to the deck: parchment curling between two rollers, a wax seal."""
    m.box((x0, y - hw, z - 0.3), (x1, y + hw, z + 0.4), "scroll")
    for x in (x0, x1):
        m.shell((x, y - hw - 0.7, z + 0.8), (x, y + hw + 0.7, z + 0.8), (0.95, 0.95), (0.95, 0.95), "bone", p=2, ends=8)
        for s in (-1, 1):
            m.ellipsoid((x, y + s * (hw + 1.0), z + 0.8), (0.5, 0.6, 0.5), "bronze")
    m.ellipsoid((x1 - 2.0, y + hw * 0.5, z + 0.55), (0.9, 0.9, 0.4), "seal")


def tracks(m, L, W, h):
    """Both tracks, link by link over the drive sprocket, idler and rollers. A hurt one has thrown
    the back of its run, which trails behind it."""
    tw = W * 0.24
    yc = W / 2 - tw / 2
    r = h / 2 - 0.4
    half = L / 2 - r - 1.0         # half the straight run along the top
    n = int((half + math.pi * r) / PITCH) + 1
    for s in (-1, 1):
        y = s * yc
        lost = m.hurt or (m.wreck and s < 0)
        x_lost = L * (HURT_SPLIT - 0.06) if lost else -L
        # the running gear the links ride on: wheels at the ends, rollers between, a dark well
        m.box((-half, y - tw * 0.3, 1.0), (half, y + tw * 0.3, h - 1.6), "void")
        for x in (-half, half):
            m.cyl((x, y - tw * 0.36, r + 0.4), (x, y + tw * 0.36, r + 0.4), r - 0.5, "under")
            m.cyl((x, y - tw * 0.52, r + 0.4), (x, y + tw * 0.52, r + 0.4), r * 0.5, "edge")
        if lost:  # what it shows: return rollers and the bare idler
            for k in range(3):
                x = -half + 4.5 + k * 4.4
                m.cyl((x, y - tw * 0.4, h - 2.8), (x, y + tw * 0.4, h - 2.8), 1.5, "edge")
                m.cyl((x, y - tw * 0.12, h - 2.8), (x, y + tw * 0.12, h - 2.8), 1.9, "under")
        for k in range(-n, n + 1):
            d = k * PITCH + m.roll
            a = max(0.0, (abs(d) - half) / r)
            if a > 2.6:
                continue
            e = 1 if d > 0 else -1
            x = e * (half + math.sin(a) * r) if a > 0 else d
            z = r + 0.4 + math.cos(a) * r if a > 0 else h - 0.4 - 0.25 * math.sin(math.pi * d / 9.0) ** 2
            if x < x_lost:
                continue
            with m.group((x, y, z), ry=e * math.degrees(a)):
                _link(m, tw)
        if lost:
            for k in range(7 if m.hurt else 5):
                x = -L / 2 + 5.0 - k * 3.7
                with m.group((x, y + s * (0.05 * k * k + 0.5 * math.sin(k * 1.9)), max(0.9, h * 0.75 - k * 2.4)),
                             rz=-s * (2.5 * k) + 6 * math.sin(k * 2.3), ry=-32 if k < 3 else 0):
                    _link(m, tw)
    return tw, yc


def _link(m, tw):
    """One track link: a shoe with two raised, bevelled pads, a bar across them, and end connectors."""
    w = tw / 2
    m.box((-1.7, -w + 0.7, -0.6), (1.6, w - 0.7, 0.25), "link", chamfer=0.25)
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.55, s * (w - 0.9)))
        m.box((-1.25, y0, 0.0), (0.95, y1, 0.85), "pad", chamfer=0.45)
        m.box((-1.0, s * (w - 0.45) - 0.42, -0.6), (1.9, s * (w - 0.45) + 0.42, 0.55), "link", chamfer=0.25)


def hatch(m, x, y, z, r, mat="paint_hi", open_=False):
    """A round hatch: a raised collar, a domed lid with a handle and hinge."""
    m.frustum((x, y, z - 0.6), (x, y, z + 0.7), r + 0.7, r + 0.2, "paint_lo")
    if open_:
        m.cyl((x, y, z + 0.6), (x, y, z + 0.75), r - 0.5, "void")
        with m.group((x - r - 0.2, y, z + 1.2), ry=-24):
            m.cyl((-r * 0.75, 0, 0), (-r * 0.75, 0, 0.7), r * 0.92, mat)
        return
    m.ellipsoid((x, y, z + 0.5), (r - 0.15, r - 0.15, 1.1), mat)
    m.box((x - r - 0.7, y - 1.0, z + 0.2), (x - r + 0.9, y + 1.0, z + 1.2), "edge", chamfer=0.3)
    handle(m, (x + r * 0.35, y - 0.9, z + 1.3), (x + r * 0.35, y + 0.9, z + 1.3), 0.6)


# ---------------------------------------------------------------- the Legion

def legion_fenders(m, L, W, h, x0, x1, inner, cuts, outer=0.9):
    """The Legion's track guards: sloping bolted plates from the hull out over the tracks, in
    sections with gaps between, leaving the outer edge of the links showing. A mudguard bends down
    at the front."""
    tw = W * 0.24
    yo = W / 2 - tw * (1 - outer)
    lo, hi = (yo, h + 0.5), (inner, h + 2.3)
    ln = math.hypot(lo[0] - hi[0], lo[1] - hi[1])
    xs = [x0] + list(cuts) + [x1]
    for s in (-1, 1):
        for k, (a, b) in enumerate(zip(xs, xs[1:])):
            mid = (a + b) / 2
            if (m.hurt and L * HURT_SPLIT <= mid <= L * 0.25) or (m.wreck and s > 0 and k == 1):
                for t in (0.25, 0.75):  # bare brackets where a plate was
                    m.capsule((a + (b - a) * t, s * inner, h + 1.4), (a + (b - a) * t, s * (yo - 1.0), h + 0.7), 0.35, "edge")
                continue
            with side(m, 0, s, lo, hi, 0.5):
                y0, y1 = (-ln / 2, ln / 2)
                plate(m, a + 0.25, b - 0.25, y0, y1, 0.7, ("paint", "paint_lo", "paint_hi", "paint")[(k + (s > 0)) % 4], bevel=0.45)
                m.box((mid - 0.35, y0 + 0.4, 0.5), (mid + 0.35, y1 - 0.4, 1.1), "paint_lo", chamfer=0.3)  # a stiffening rib
        if not (m.wreck and s > 0):
            y0, y1 = sorted((s * (inner + 0.5), s * yo))
            m.convex([(x, y, z) for y in (y0, y1) for x, z in ((x1, h + 1.7), (x1, h + 1.0), (x1 + 5.5, h - 0.8), (x1 + 5.5, h - 1.5))], "paint_lo")
    return yo


def vigil_hull(m):
    """The Vigil Tank: a broad casemate sloping in from over the tracks, a long glacis with the
    sunburst and spare links, a raised engine deck with two fans, and fat exhaust drums."""
    L, W, h = 62.0, 38.0, 10.0
    tracks(m, L, W, h)
    m.box((-28.5, -10.4, 2.5), (28.0, 10.4, 10.0), "under", chamfer=1.0)
    tier(m, -30.0, 31.0, 12.6, 8.6, -27.6, 12.5, 9.4, 15.2, "paint", cut=2.4, cut_t=1.0)
    m.convex([(x, y, z) for y in (-10.2, 10.2) for x, z in ((31.0, 8.7), (28.6, 3.2), (24.0, 2.6), (24.0, 8.7))], "paint_lo")
    legion_fenders(m, L, W, h, -26.5, 19.5, 11.6, (-12.4, 3.0, 11.5), outer=0.74)
    lo, hi = (12.6, 8.6), (9.4, 15.2)
    for s in (-1, 1):  # plates bolted on along the sloping sides
        for x0, x1, mat in ((-12.0, -1.0, "paint_hi"), (-0.4, 9.6, "primer" if s > 0 else "paint")):
            with side(m, 0, s, lo, hi, 0.58):
                plate(m, x0, x1, -2.5, 2.5, 0.8, mat)
    # the turret's collar
    m.frustum((0, 0, 14.6), (0, 0, 16.0), 12.4, 11.4, "paint_lo", sides=18)
    # the engine deck: a tier up, a fan each side, louvres between them, exhaust drums behind the fenders
    tier(m, -28.0, -13.2, 8.8, 14.6, -27.0, -14.4, 7.6, 16.6, "paint_lo")
    for s in (-1, 1):
        fan(m, -20.2, s * 4.5, 17.0, 2.9)
        for x in (-25.6, -15.6):
            bolts(m, (x, s * 1.4, 16.6), (x, s * 6.8, 16.6), 4)
        y = s * 12.6
        m.shell((-30.6, y, 14.0), (-19.8, y, 14.0), (2.3, 2.3), (2.3, 2.3), "under", p=2, ends=8)
        m.shell((-29.2, y, 14.8), (-21.0, y, 14.8), (1.8, 1.9), (1.8, 1.9), "jacket", p=3, ends=8)
        for x in (-30.0, -20.8):
            m.cyl((x, y, 14.0), (x + 0.7, y, 14.0), 2.5, "edge")
        m.cyl((-31.6, y, 13.8), (-31.6, y, 17.4), 1.5, "under")
        m.cyl((-31.6, y, 17.4), (-31.6, y, 17.5), 1.05, "void" if m.wreck else "exhaust_glow")
    for k in range(5):
        with m.group((-22.6 + k * 1.3, 0, 16.7), ry=-28):
            m.box((-0.5, -1.0, -0.2), (0.5, 1.0, 0.25), "edge")
    # the back plate: tow hitch, unditching beam lashed across
    if not m.wreck:
        m.shell((-30.6, -9.0, 11.6), (-30.6, 9.0, 11.6), (1.3, 1.3), (1.2, 1.2), "rifle_wood", p=3, ends=16)
        for y in (-6.0, 6.0):
            m.cyl((-30.6, y - 0.4, 11.6), (-30.6, y + 0.4, 11.6), 1.5, "edge")
    # the driver's hood, standing up out of the glacis, its visor slits lit
    a, b = (31.0, 8.6), (12.5, 15.2)
    m.convex([(x, y, z) for x, w, z in ((9.4, 4.0, 15.0), (18.5, 3.7, 12.6), (10.4, 2.9, 17.6), (15.6, 2.7, 17.0)) for y in (-6.0 - w, -6.0 + w)], "paint_hi")
    m.box((11.0, -8.0, 17.2), (13.6, -4.0, 17.9), "paint_lo", chamfer=0.4)
    for y in (-7.4, -6.0, -4.6):
        with m.group((16.8, y, 15.3), ry=52):
            m.box((-0.55, -0.55, -0.1), (0.55, 0.55, 0.35), "void" if m.wreck else "lens")
    # the hull stubber's armoured blister (the gun is a picture of its own: it traverses)
    m.shell((14.0, 9.0 - 0.6, 12.6), (25.2, 9.0, 11.2), (3.6, 3.4), (3.4, 2.8), "paint_hi", p=3, ends=4)
    m.frustum((22.0, 9.0, 12.8), (22.0, 9.0, 14.6), 2.9, 2.4, "edge")
    for s in (-1, 1):
        vigil_sponson(m, s)
    # the sunburst, spare links, a tow cable looped across the nose
    with slope(m, 0.8, a, b, 0.42):
        m.cyl((0, 0, -0.3), (0, 0, 0.45), 4.0, "bronze")
        with m.group((0, 0, 0.6)):
            m.emblem(3.7, "sunburst")
    for k in range(3):
        with slope(m, -7.4, a, b, 0.52 - 0.18 * k):
            with m.group((0, 0, 0.6)):
                _link(m, 6.4)
    if not m.wreck:
        cable(m, [(29.0, -7.6, 10.0), (28.0, -3.0, 10.4), (27.4, 3.0, 10.7), (28.4, 8.4, 10.1)], 0.45)
    for s in (-1, 1):
        lamp(m, 29.2, s * 11.0, 10.4, 1.5)
        m.shell((29.6, s * 6.0, 5.2), (33.0, s * 6.0, 5.2), (1.1, 1.1), (0.8, 0.9), "edge", p=3)
    if m.wreck or m.hurt:
        return
    # stowage on the fenders
    for k in range(2):
        jerrycan(m, -10.4 + k * 3.8, 13.9, 11.2)
    crate(m, 12.6, 18.0, -15.2, -12.4, 11.0, 13.6)
    tarp(m, (-12.6, -14.0, 13.2), (-4.6, -14.0, 13.2), 1.7)


def vigil_sponson(m, s):
    """A cast barbette bolted on over the track, for a twin stubber (a picture of its own: it traverses)."""
    x, y = 4.0, s * 17.4
    tier(m, x - 7.4, x + 7.4, 3.2, 9.6, x - 6.4, x + 6.4, 2.6, 12.2, "paint_lo")  # the bracket it stands on
    with m.group((x, y, 0)):
        m.shell((-6.8, 0, 12.0), (6.4, 0, 11.8), (4.9, 3.6), (4.4, 3.2), "edge", p=3, ends=4)
        m.shell((-6.4, 0, 12.7), (6.0, 0, 12.5), (4.5, 3.6), (4.0, 3.2), "paint_hi", p=3, ends=4)
        m.frustum((0, 0, 14.8), (0, 0, 16.4), 4.1, 3.5, "edge")
        for k in range(8):
            q = (k + 0.5) * math.tau / 8
            m.ellipsoid((3.75 * math.cos(q), 3.75 * math.sin(q), 15.8), (0.4, 0.4, 0.4), "bolt")
        if m.wreck:
            m.cyl((0, 0, 16.3), (0, 0, 16.5), 2.6, "void")


def vigil_turret(m):
    """The Vigil's turret: a tall faceted casting, cheek plates bolted to its slopes, a cast mantlet,
    the lumen lance, a raised cupola, and a basket of kit hung on the back."""
    lower = [(14.4, 6.5), (7.6, 12.6), (-9.5, 12.2), (-14.6, 7.4)]
    upper = [(9.0, 4.0), (4.6, 7.8), (-7.6, 7.6), (-10.8, 4.6)]
    ring = lambda pts, z, k=1.0: [(x * k, s * y * k, z) for x, y in pts for s in (-1, 1)]
    m.convex(ring(lower, 16.4, 0.92) + ring(lower, 19.0), "paint_lo")
    m.convex(ring(lower, 18.9) + ring(upper, 26.0), "paint")
    m.convex(ring(upper, 25.6, 0.9) + ring(upper, 26.8, 0.84), "paint_hi")
    bolts(m, (7.0, -3.2, 26.8), (7.0, 3.2, 26.8), 4)
    # cheek and side plates on the slopes
    for s in (-1, 1):
        a, b, c, d = lower[0], lower[1], upper[1], upper[0]
        def on(t, u):  # a point on the front cheek
            p = [a[i] + (b[i] - a[i]) * t for i in (0, 1)]
            q = [d[i] + (c[i] - d[i]) * t for i in (0, 1)]
            return (p[0] + (q[0] - p[0]) * u, s * (p[1] + (q[1] - p[1]) * u), 18.9 + 7.1 * u)
        for t0, t1 in ((0.06, 0.94),):
            pts = [on(t0, 0.12), on(t1, 0.12), on(t1, 0.82), on(t0, 0.82)]
            n = (0.55, s * 0.6, 0.9)
            m.convex(pts + [tuple(p[i] + n[i] for i in range(3)) for p in pts], "paint_hi")
            for t, u in ((0.16, 0.22), (0.84, 0.22), (0.16, 0.72), (0.84, 0.72), (0.5, 0.22), (0.5, 0.72)):
                p = on(t, u)
                m.ellipsoid(tuple(p[i] + n[i] for i in range(3)), (0.42, 0.42, 0.42), "bolt")
        with side(m, 0, s, (12.4, 18.9), (7.7, 26.0), 0.46):
            plate(m, -8.4, 5.4, -3.0, 2.8, 0.9, "paint" if s < 0 else "paint_hi")
        # smoke dischargers in a bank below the cheek
        for k in range(4):
            x = 5.4 - k * 2.2
            m.cyl((x, s * 11.6, 20.0), (x + 0.9, s * 14.0, 22.4), 0.95, "under")
            m.cyl((x + 0.9, s * 14.0, 22.4), (x + 0.93, s * 14.08, 22.48), 0.6, "void")
    # the mantlet: a cast collar and a sleeve
    m.shell((8.0, 0, 20.6), (18.0, 0, 20.6), (6.8, 4.6), (4.6, 3.8), "paint_hi", p=3, ends=4)
    m.shell((15.0, 0, 20.6), (20.6, 0, 20.6), (3.9, 3.7), (3.4, 3.3), "under", p=2, ends=8)
    # the lance: a finned barrel, three focusing rings that glow, a cable run and a flared emitter
    z = 20.6
    m.cyl((17.0, 0, z), (43.0, 0, z), 2.2, "heavy_body")
    for s in (-1, 1):
        m.capsule((18.0, s * 2.0, z + 0.9), (42.0, s * 2.0, z + 0.9), 0.5, "tank_brass" if s > 0 else "rubber")
    for a, b in ((21.6, 25.4), (29.6, 33.6), (37.8, 41.2)):
        k = 0
        while a + k * 1.1 < b:
            m.cyl((a + k * 1.1, 0, z), (a + k * 1.1 + 0.55, 0, z), 2.95, "edge")
            k += 1
    for x in (19.6, 27.6, 35.7):
        for d in (-1.2, 0.5):
            m.cyl((x + d, 0, z), (x + d + 0.7, 0, z), 4.1, "gunmetal")
        m.cyl((x - 0.5, 0, z), (x + 0.5, 0, z), 3.8, "void" if m.wreck else "glow")
        m.box((x - 1.2, -0.9, z + 3.6), (x + 1.2, 0.9, z + 4.7), "gunmetal", chamfer=0.3)
    m.frustum((41.6, 0, z), (47.4, 0, z), 2.6, 4.6, "heavy_body", sides=14)
    m.cyl((46.6, 0, z), (47.9, 0, z), 4.9, "gunmetal")
    for s in (-1, 1):
        m.box((42.4, s * 3.2 - 0.35, z), (47.0, s * 3.2 + 0.35, z + 3.4), "edge", chamfer=0.3)
    # the commander's cupola: a drum with periscopes round it and a domed hatch, and his stubber rail
    cx, cy = -3.0, 3.6
    m.frustum((cx, cy, 25.4), (cx, cy, 29.4), 5.0, 4.1, "paint_lo")
    for k in range(7):
        with m.group((cx, cy, 28.2), rz=k * 360 / 7 + 12):
            m.box((3.3, -0.85, 0), (4.9, 0.85, 1.5), "edge", chamfer=0.35)
            m.box((4.4, -0.55, 0.2), (5.05, 0.55, 1.1), "void" if m.wreck else "lens")
    hatch(m, cx, cy, 29.5, 2.9, open_=m.wreck)
    # the loader's hatch, the sight's armoured hood, a ventilator
    hatch(m, -4.6, -4.2, 26.6, 2.3, "paint")
    m.convex([(x, y, zz) for x, w, zz in ((2.0, 1.5, 26.5), (6.4, 1.5, 26.2), (2.6, 1.0, 29.2), (5.6, 1.0, 28.8)) for y in (-3.6 - w, -3.6 + w)], "paint_hi")
    m.box((5.4, -4.5, 27.2), (6.3, -2.7, 28.4), "void" if m.wreck else "lens")
    # the basket on the back, with the crew's kit in it
    m.box((-18.8, -8.6, 17.8), (-13.0, 8.6, 18.6), "under")
    for zz in (19.8, 21.6):
        cable(m, [(-13.4, -9.0, zz), (-18.8, -8.6, zz), (-18.8, 8.6, zz), (-13.4, 9.0, zz)], 0.36, "edge")
    if m.wreck:
        return
    tarp(m, (-16.4, -7.8, 20.4), (-16.4, 1.0, 20.4), 1.9)
    crate(m, -18.2, -14.2, 2.0, 7.8, 18.6, 22.0, "ammo_box")
    with m.group((4.4, 2.4, 26.85)):
        numeral(m, "VII", 3.0)
    m.cyl((-9.0, 6.2, 25.0), (-9.0, 6.2, 27.6), 0.75, "edge")  # the aerial, whipping back
    cable(m, [(-9.0, 6.2, 27.6), (-13.0, 8.4, 33.0), (-18.6, 11.4, 36.0)], 0.2, "under")


def drudge_hull(m):
    """The Drudge Carrier: a tall troop box sloping in from over the tracks to a raised roof with two
    long doors, firing ports down its sides, a fan and the stubber's tub up front, a ribbed ramp at
    the back and the sunburst on the nose."""
    L, W, h = 50.0, 30.0, 9.0
    tracks(m, L, W, h)
    m.box((-23.0, -8.4, 2.3), (22.5, 8.4, 9.0), "under", chamfer=1.0)
    lo, hi = (10.4, 8.0), (6.6, 17.6)
    a, b = (25.2, 8.0), (12.6, 17.6)
    tier(m, -24.8, a[0], lo[0], lo[1], -21.6, b[0], hi[0], hi[1], "paint", cut=2.2, cut_t=1.2)
    m.convex([(x, y, z) for y in (-8.2, 8.2) for x, z in ((25.2, 8.1), (23.4, 3.0), (19.0, 2.4), (19.0, 8.1))], "paint_lo")
    legion_fenders(m, L, W, h, -21.0, 15.5, 9.4, (-10.0, 2.0), outer=0.76)
    # the roof over the troops: a tier up, with two long doors, ribbed and hinged on the outside
    tier(m, -20.6, -0.6, 6.9, 17.0, -19.4, -1.8, 5.7, 19.4, "paint_lo")
    for s in (-1, 1):
        y0, y1 = sorted((s * 0.35, s * 5.3))
        if m.wreck and s > 0:  # blown open
            m.box((-18.6, y0, 19.2), (-2.6, y1, 19.5), "void")
            with m.group((-10.6, s * 5.8, 19.6), rx=s * 62):
                m.box((-8.0, -0.3, -0.4), (8.0, 4.6, 0.4), "paint_hi", chamfer=0.2)
            continue
        m.box((-18.6, y0, 19.0), (-2.6, y1, 20.6), "paint_hi", chamfer=0.8)
        for x in (-15.4, -10.6, -5.8):
            m.box((x - 0.55, y0 + 0.9, 20.2), (x + 0.55, y1 - 0.9, 21.2), "paint", chamfer=0.4)
        for x in (-17.0, -4.2):
            m.capsule((x - 1.0, s * 5.7, 19.7), (x + 1.0, s * 5.7, 19.7), 0.6, "edge")
        handle(m, (-14.0, s * 1.5, 20.6), (-12.0, s * 1.5, 20.6))
    # the sloping sides: a long plate low down, firing ports above it
    for s in (-1, 1):
        with side(m, 0, s, lo, hi, 0.34):
            plate(m, -20.0, -7.4, -2.3, 2.3, 0.8, "paint_hi" if s < 0 else "paint")
            plate(m, -6.6, 6.0, -2.3, 2.3, 0.8, "paint" if s < 0 else "primer")
        for k in range(3):
            with side(m, -17.0 + k * 6.6, s, lo, hi, 0.78):
                m.box((-1.7, -1.3, -0.2), (1.7, 1.3, 0.9), "paint_lo", chamfer=0.4)
                m.box((-1.0, -0.5, 0.6), (1.0, 0.5, 1.0), "void")
    # the ramp: a sloping door with ribs and lifting rams
    for k in range(4):
        with slope(m, -6.0 + k * 4.0, (-24.8, 8.0), (-21.6, 17.6), 0.5):
            m.box((-4.2, -0.6, -0.2), (4.2, 0.6, 0.9), "paint_lo", chamfer=0.4)
    m.capsule((-25.4, -7.6, 6.8), (-25.4, 7.6, 6.8), 1.0, "edge")
    # the engine: a fan on a raised cover, its exhaust running back along the right side
    m.shell((3.0, 3.6, 17.2), (12.0, 3.6, 17.0), (3.7, 1.6), (3.5, 1.4), "paint_lo", p=5, ends=8)
    fan(m, 7.4, 3.6, 19.0, 2.6)
    m.capsule((6.0, 8.8, 13.8), (-4.0, 9.6, 13.4), 1.1, "under")
    m.shell((-13.0, 9.8, 13.4), (-3.4, 9.6, 13.4), (1.7, 1.7), (1.7, 1.7), "jacket", p=2, ends=8)
    m.cyl((-14.2, 9.8, 13.4), (-13.0, 9.8, 13.4), 1.1, "under")
    # the stubber's tub (the gun is a picture of its own), the driver's hood beside it
    m.frustum((10.0, -7.0, 11.0), (10.0, -7.0, 19.0), 4.6, 4.1, "paint_hi")
    m.cyl((10.0, -7.0, 18.9), (10.0, -7.0, 19.1), 3.1, "void")
    for k in range(10):
        q = k * math.tau / 10
        m.ellipsoid((10.0 + 3.7 * math.cos(q), -7.0 + 3.7 * math.sin(q), 19.0), (0.4, 0.4, 0.35), "bolt")
    m.convex([(x, y, z) for x, w, z in ((11.0, 2.6, 17.0), (17.6, 2.4, 13.8), (11.6, 1.8, 19.2), (15.0, 1.7, 18.4)) for y in (-0.6 - w, -0.6 + w)], "paint_hi")
    for y in (-1.6, 0.4):
        with m.group((16.2, y, 16.3), ry=55):
            m.box((-0.5, -0.7, -0.1), (0.5, 0.7, 0.35), "void" if m.wreck else "lens")
    # grenade launchers on the front corners
    for s in (-1, 1):
        m.box((13.6, s * 9.4 - 1.9, 11.0), (15.4, s * 9.4 + 1.9, 13.4), "edge", chamfer=0.4)
        for k in range(3):
            y = s * (8.1 + k * 1.35)
            m.cyl((14.2, y, 12.6), (17.0, y + s * 0.3, 14.8), 0.72, "under")
            m.cyl((17.0, y + s * 0.3, 14.8), (17.05, y + s * 0.3, 14.84), 0.46, "void")
    # the nose: the sunburst boss, lamps, a cable, hooks
    with slope(m, 3.4, a, b, 0.36):
        m.cyl((0, 0, -0.3), (0, 0, 0.5), 3.5, "bronze")
        with m.group((0, 0, 0.65)):
            m.emblem(3.2, "sunburst")
    with slope(m, -5.2, a, b, 0.26):
        with m.group((0, 0, 0.6)):
            _link(m, 5.2)
    for s in (-1, 1):
        lamp(m, 23.4, s * 9.0, 9.8, 1.3)
        m.shell((24.4, s * 4.8, 5.0), (27.2, s * 4.8, 5.0), (1.0, 1.0), (0.7, 0.8), "edge", p=3)
    if m.wreck or m.hurt:
        return
    cable(m, [(23.2, -7.2, 10.0), (22.6, -2.0, 10.7), (22.8, 4.6, 10.6), (23.4, 7.4, 10.0)], 0.4)
    for k in range(2):
        jerrycan(m, -7.4 + k * 3.8, 11.3, 10.2)
    tarp(m, (-8.6, -11.3, 12.0), (1.0, -11.3, 12.0), 1.5)
    crate(m, 3.4, 9.6, 9.9, 12.4, 10.2, 12.8)
    m.cyl((-20.2, -7.6, 16.0), (-20.2, -7.6, 18.6), 0.7, "edge")  # the aerial
    cable(m, [(-20.2, -7.6, 18.6), (-22.0, -10.0, 26.0), (-25.4, -14.0, 32.0)], 0.2, "under")


# ---------------------------------------------------------------- the Sworn

def sworn_skirts(m, L, W, h, x0, x1, n, emblem=0):
    """Lames of plate over the tracks, like the Brothers' shoulder guards: each rounded over from the
    hull and down outside, edged in steel, lapping the one behind it; the broken chain on one."""
    tw = W * 0.24
    yc = W / 2 - tw / 2
    step = (x1 - x0) / n
    for s in (-1, 1):
        for k in range(n):
            a, b = x0 + k * step, x0 + (k + 1) * step + 1.1
            mid = (a + b) / 2
            if (m.hurt and L * HURT_SPLIT <= mid - 0.55 and mid <= L * 0.26) or (m.wreck and s > 0 and k in (1, 2)):
                if k % 2 == 0 or m.hurt:
                    m.capsule((mid, s * (yc - tw * 0.5), h - 0.4), (mid, s * (yc + tw * 0.2), h - 0.2), 0.45, "edge")
                continue
            y = s * (yc + 0.1)
            with m.group((0, y, h - 2.6 + 0.55 * k), rx=-s * 10):
                m.shell((a - 0.5, 0, -0.4), (b + 0.5, 0, -0.4), (tw / 2 + 0.15, 4.4), (tw / 2 + 0.15, 4.4), "edge", p=2, ends=16)
                m.shell((a, 0, 0), (b, 0, 0), (tw / 2 - 0.3, 4.5), (tw / 2 - 0.3, 4.5), ("paint", "paint_lo")[k % 2], p=2, ends=16)
                m.shell((a + 1.0, -s * 0.5, 1.2), (b - 1.8, -s * 0.5, 1.2), (tw * 0.3, 4.1), (tw * 0.3, 4.1), "paint_hi", p=2, ends=10)  # a second layer
                for x in (a + 1.0, b - 1.9):
                    m.ellipsoid((x, s * tw * 0.34, 2.9), (0.5, 0.5, 0.5), "bronze")
                if k == emblem:
                    r = min(tw * 0.25, step * 0.34)
                    m.frustum((mid - 0.4, -s * 0.5, 4.4), (mid - 0.4, -s * 0.5, 5.7), r + 0.7, r + 0.25, "edge")
                    with m.group((mid - 0.4, -s * 0.5, 5.75)):
                        m.emblem(r, "chain", thick=0.5)


def sworn_prow(m, x0, x1, hw, deck):
    """The bone prow: a keeled ram tapering to a point, a second plate lapped over the back of it, red
    lamps in its cheeks."""
    ln = x1 - x0
    for tip, w, lift, mat in ((ln, 1.0, -0.5, "edge"), (ln - 0.9, 0.9, 0.0, "bone"), (ln * 0.62, 0.86, 0.9, "edge"), (ln * 0.62 - 0.9, 0.76, 1.4, "bone")):
        top = lambda d: deck + lift - (deck - 5.0) * d / ln
        m.convex([(x0 - 2.0, 0, top(-2.0)), (x0 + tip, 0, top(tip)), (x0 + tip, 0, 2.6)]
                 + [(x, s * hw * w * k, z) for s in (-1, 1) for x, k, z in ((x0 - 2.0, 1.0, deck * 0.55 + lift), (x0 + tip * 0.3, 0.9, deck * 0.45 + lift), (x0 - 2.0, 1.0, 3.0), (x0 + tip * 0.3, 0.9, 3.0))], mat)
    m.capsule((x0, 0, deck + 1.4), (x0 + ln * 0.55, 0, deck + 1.4 - (deck - 5.0) * 0.55), 0.5, "bronze")  # the keel strip
    for s in (-1, 1):
        x, y = x0 + ln * 0.12, s * hw * 0.98
        m.shell((x - 2.2, y, 8.6), (x + 1.2, y, 8.2), (1.4, 1.4), (1.2, 1.2), "edge", p=2, ends=6)
        with m.group((x + 1.0, y, 8.5), ry=-30):
            m.ellipsoid((0, 0, 0), (0.7, 0.95, 0.95), "void" if m.wreck else "red_glow")


def stack(m, x, y, z, r):
    """One of the Sworn's exhausts, standing up: banded casing, a glow down inside."""
    m.shell((x, y, z - 4.0), (x, y, z), (r * 1.1, r * 1.1), (r, r), "under", up=(1, 0, 0), p=2, ends=12)
    for d in (-2.6, -0.9):
        m.cyl((x, y, z + d), (x, y, z + d + 0.7), r + 0.4, "edge")
    m.cyl((x, y, z - 0.2), (x, y, z + 0.1), r * 0.62, "void" if m.wreck else "vent_glow")


def radiator(m, x0, x1, hw, z):
    """A ribbed radiator like the one on a Brother's back: a raised casing, bars over a dark core
    that glows a little."""
    xm, hl = (x0 + x1) / 2, (x1 - x0) / 2
    m.shell((x0, 0, z - 0.8), (x1, 0, z - 0.8), (hw, 2.4), (hw, 2.4), "pack_metal", p=6, ends=10)
    m.shell((x0 + 1.0, 0, z + 0.2), (x1 - 1.0, 0, z + 0.2), (hw - 1.0, 1.7), (hw - 1.0, 1.7), "void", p=6, ends=12)
    n = int((x1 - x0 - 3.0) / 1.5)
    for k in range(n + 1):
        x = x0 + 1.9 + k * (x1 - x0 - 3.8) / n
        if not m.wreck and k < n:
            m.box((x + 0.35, -hw + 2.0, z + 1.4), (x + 1.0, hw - 2.0, z + 2.0), "vent_glow")
        m.capsule((x, -hw + 1.5, z + 2.0), (x, hw - 1.5, z + 2.0), 0.38, "edge")


def pilgrim_hull(m):
    """The Pilgrim Carrier: lames of plate over the tracks, a tall casemate built up in rounded, lapping
    courses, a keeled bone prow, the rotor cannon's pedestal, doors and an oath scroll on the roof."""
    L, W, h = 52.0, 32.0, 9.0
    tracks(m, L, W, h)
    m.box((-24.0, -8.8, 2.3), (18.0, 8.4, 8.0), "under", chamfer=1.0)
    sworn_prow(m, 17.4, 29.5, 8.4, 11.6)
    tier(m, -25.0, 18.5, 9.4, 8.0, -23.6, 15.0, 8.2, 12.4, "paint_lo", cut=4.0)
    sworn_skirts(m, L, W, 10.6, -21.6, 20.2, 4, emblem=3)
    # the casemate: two rounded courses, steel showing where one laps the other
    m.shell((-22.0, 0, 13.4), (15.6, 0, 13.0), (8.3, 3.6), (7.2, 3.4), "edge", p=5, ends=12)
    m.shell((-21.6, 0, 14.2), (15.0, 0, 13.8), (7.9, 3.8), (6.8, 3.6), "paint", p=5, ends=12)
    m.shell((-17.4, 0, 17.2), (14.0, 0, 17.0), (6.7, 2.4), (6.1, 2.2), "edge", p=5, ends=12)
    m.shell((-17.0, 0, 17.9), (13.5, 0, 17.7), (6.3, 2.5), (5.7, 2.3), "paint_hi", p=5, ends=12)
    for s in (-1, 1):  # vision slits under the upper course's brow, buttresses down its sides
        for x in (-7.5, -1.0):
            m.box((x - 1.6, s * 7.1 - 0.5, 16.6), (x + 1.6, s * 7.1 + 0.5, 17.4), "void" if m.wreck else "red_glow")
        for x in (-13.0, -4.3, 4.4):
            m.shell((x, s * 5.4, 19.2), (x, s * 9.0, 12.6), (0.75, 0.9), (0.95, 1.0), "paint_dark", p=4, ends=8)
            m.ellipsoid((x, s * 6.7, 17.6), (0.45, 0.45, 0.45), "bronze")
    # the back: a radiator between two exhaust stacks
    radiator(m, -24.6, -16.6, 4.6, 16.0)
    for s in (-1, 1):
        stack(m, -21.8, s * 7.0, 19.0, 1.5)
    # the rotor cannon's pedestal (the gun and its housing are a picture of their own)
    m.frustum((8.0, 0, 18.6), (8.0, 0, 21.4), 5.2, 4.5, "edge")
    for k in range(10):
        q = (k + 0.5) * math.tau / 10
        m.ellipsoid((8.0 + 4.6 * math.cos(q), 4.6 * math.sin(q), 21.1), (0.4, 0.4, 0.4), "bronze")
    # troop doors on the roof's left, the oath scroll on its right
    if m.wreck:
        m.box((-13.6, -5.0, 20.0), (1.4, -0.4, 20.5), "void")
        with m.group((-6.0, -5.2, 20.6), rx=-58):
            m.box((-7.2, -4.4, -0.4), (7.2, 0.2, 0.4), "paint_hi", chamfer=0.2)
        return
    m.box((-14.2, -5.4, 19.6), (2.0, -0.1, 20.7), "edge", chamfer=0.4)
    for x0, x1 in ((-13.6, -6.3), (-5.9, 1.4)):
        m.box((x0, -4.9, 20.0), (x1, -0.6, 21.6), "paint", chamfer=0.7)
        handle(m, ((x0 + x1) / 2 - 1, -1.9, 21.6), ((x0 + x1) / 2 + 1, -1.9, 21.6))
    scroll(m, -12.0, 0.6, 2.8, 1.9, 20.4)


def verdict_hull(m):
    """The Verdict Tank: broad and low, heavy lames over the tracks, a stepped deck, the bone prow, a
    radiator and exhaust stacks behind, a sponson for the rotor cannon and one on each flank for a mass stubber."""
    L, W, h = 64.0, 40.0, 10.0
    tracks(m, L, W, h)
    m.box((-29.5, -11.0, 2.5), (21.0, 10.4, 9.0), "under", chamfer=1.0)
    sworn_prow(m, 20.6, 35.5, 10.6, 12.6)
    tier(m, -31.0, 23.0, 11.8, 8.4, -29.4, 18.6, 10.4, 13.4, "paint_lo", cut=5.0)
    sworn_skirts(m, L, W, 11.8, -26.8, 25.6, 5, emblem=1)
    m.shell((-28.6, 0, 13.0), (19.4, 0, 12.6), (10.4, 2.9), (9.2, 2.7), "edge", p=5, ends=12)
    m.shell((-28.0, 0, 13.7), (18.7, 0, 13.3), (9.9, 2.9), (8.7, 2.7), "paint", p=5, ends=12)
    m.frustum((0, 0, 15.6), (0, 0, 17.0), 14.6, 13.8, "edge", sides=16)  # the turret's ring
    # the engine deck
    radiator(m, -28.4, -16.0, 5.4, 16.6)
    for s in (-1, 1):
        stack(m, -26.4, s * 8.3, 20.0, 1.8)
        stack(m, -21.4, s * 8.3, 19.0, 1.6)
        for x in (15.4, 18.4):  # shoulders of plate beside the prow
            m.shell((x - 2.4, s * 6.6, 14.6 - (x - 15.4) * 0.5), (x + 1.6, s * 6.2, 14.2 - (x - 15.4) * 0.6), (3.0, 1.6), (2.6, 1.4), "paint_hi" if x < 16 else "paint_lo", p=4, ends=5)
    # the driver's cowl, slits glowing
    m.shell((10.0, 0, 15.4), (20.4, 0, 14.0), (3.0, 2.6), (2.2, 2.0), "paint_hi", p=3, ends=4)
    for y in (-0.9, 0.9):
        with m.group((19.3, y, 15.5), ry=40):
            m.box((-0.45, -0.6, -0.3), (0.45, 0.6, 0.35), "void" if m.wreck else "red_glow")
    # the sponson, standing up through the left skirt
    m.shell((11.0, -13.4, 14.6), (24.6, -13.2, 14.2), (5.4, 3.6), (4.8, 3.2), "paint_lo", p=3, ends=4)
    m.frustum((18.0, -13.0, 16.4), (18.0, -13.0, 18.8), 5.0, 4.4, "edge")
    for k in range(10):
        q = (k + 0.5) * math.tau / 10
        m.ellipsoid((18.0 + 4.5 * math.cos(q), -13.0 + 4.5 * math.sin(q), 18.5), (0.4, 0.4, 0.4), "bronze")
    for s in (-1, 1):
        verdict_sponson(m, s)


def verdict_sponson(m, s):
    """A rounded shrine of plate standing out of the skirts, for a mass stubber (a picture of its own)."""
    with m.group((-3.0, s * 19.0, 0)):
        m.shell((-7.6, 0, 13.0), (7.2, 0, 12.8), (5.4, 4.6), (4.7, 4.2), "edge", p=3, ends=4)
        m.shell((-7.2, 0, 13.8), (6.8, 0, 13.6), (5.0, 4.5), (4.3, 4.1), "paint", p=3, ends=4)
        m.frustum((0, 0, 16.6), (0, 0, 18.8), 4.5, 3.9, "edge")
        for k in range(8):
            q = (k + 0.5) * math.tau / 8
            m.ellipsoid((4.1 * math.cos(q), 4.1 * math.sin(q), 18.3), (0.4, 0.4, 0.4), "bronze")
        if m.wreck:
            m.cyl((0, 0, 18.7), (0, 0, 18.9), 2.8, "void")


def verdict_turret(m):
    """The Verdict's turret: a tall dome of lapping armoured petals round a crown with the broken chain,
    sensor eyes under the brow, a reliquary behind, and the fusion cannon in its cage of fins."""
    m.frustum((0, 0, 16.6), (0, 0, 18.4), 13.6, 14.8, "edge", sides=16)
    m.frustum((0, 0, 18.2), (0, 0, 27.0), 13.2, 6.4, "paint_dark", sides=16)
    for k in range(8):  # the lower course of petals, then the upper, turned half a step
        with m.group((0, 0, 0), rz=45 * k + 22.5):
            m.shell((14.4, 0, 18.4), (8.6, 0, 25.0), (5.6, 1.5), (3.7, 1.4), "edge", p=4, ends=6)
            m.shell((14.1, 0, 19.0), (8.4, 0, 25.6), (5.1, 1.5), (3.2, 1.4), "paint" if k % 2 else "paint_hi", p=4, ends=6)
            m.ellipsoid((13.0, 0, 21.8), (0.6, 0.6, 0.6), "bronze")
    for k in range(8):
        with m.group((0, 0, 0), rz=45 * k):
            m.shell((10.2, 0, 24.0), (4.0, 0, 28.0), (3.5, 1.2), (1.9, 1.1), "edge", p=4, ends=6)
            m.shell((9.9, 0, 24.6), (3.9, 0, 28.5), (3.05, 1.2), (1.5, 1.1), "paint_lo" if k % 2 else "paint", p=4, ends=6)
    m.frustum((0, 0, 26.0), (0, 0, 30.0), 5.0, 3.9, "edge")
    m.cyl((0, 0, 29.6), (0, 0, 30.2), 3.4, "paint_lo")
    with m.group((0, 0, 30.4)):
        m.emblem(3.2, "chain")
    # the mantlet and its brow, three eyes under it on each side
    z = 21.0
    m.shell((8.0, 0, z), (18.4, 0, z), (6.6, 5.0), (4.9, 4.3), "paint_hi", p=4, ends=5)
    m.shell((9.4, 0, z + 3.8), (15.0, 0, z + 3.2), (4.6, 1.8), (3.4, 1.4), "bone", p=3, ends=4)
    for s in (-1, 1):
        m.shell((9.6, s * 6.9, 23.6), (13.4, s * 6.3, 22.6), (1.9, 1.8), (1.5, 1.6), "edge", p=2, ends=5)
        with m.group((13.2, s * 6.3, 23.2), ry=-45):
            m.ellipsoid((0, 0, 0), (0.8, 1.15, 1.15), "void" if m.wreck else "red_glow")
    # the fusion cannon: core, coils that glow, fins between, rails along its sides, a heavy muzzle
    m.cyl((14.0, 0, z), (45.0, 0, z), 2.5, "gunmetal")
    for x in (17.95, 27.7, 37.5):
        for d in (-1.7, 0.9):
            m.cyl((x + d, 0, z), (x + d + 0.8, 0, z), 4.0, "edge")
        m.cyl((x - 0.9, 0, z), (x + 0.9, 0, z), 3.4, "void" if m.wreck else "blue_glow")
    for a, b in ((20.6, 25.4), (30.4, 35.2)):
        k = 0
        while a + k * 1.45 < b:
            x = a + k * 1.45
            m.box((x, -4.6, z - 3.4), (x + 0.6, 4.6, z + 3.4), "under", chamfer=0.0)
            m.box((x, -2.2, z + 3.2), (x + 0.6, 2.2, z + 4.3), "edge", chamfer=0.0)
            k += 1
    for s in (-1, 1):
        m.capsule((16.0, s * 3.3, z + 2.2), (40.4, s * 3.3, z + 2.2), 0.55, "bronze")
    m.shell((39.6, 0, z), (47.2, 0, z), (4.0, 4.0), (4.6, 4.6), "gunmetal", p=3, ends=10)
    for x in (41.4, 43.6):
        m.box((x, -3.0, z + 3.4), (x + 0.9, 3.0, z + 4.3), "void")
    m.cyl((46.6, 0, z), (47.4, 0, z), 2.6, "void" if m.wreck else "blue_glow")
    # the reliquary on the back: a small shrine with a pitched lid, candles beside it
    m.box((-17.4, -5.2, 18.0), (-11.0, 5.2, 21.4), "paint_dark", chamfer=0.5)
    m.convex([(x, y, zz) for y in (-4.8, 4.8) for x, zz in ((-17.0, 21.2), (-11.6, 21.2), (-14.3, 24.0))], "bone")
    if m.wreck:
        return
    m.capsule((-14.3, -4.9, 24.1), (-14.3, 4.9, 24.1), 0.45, "bronze")
    for y in (-6.6, 6.6):
        m.cyl((-13.6, y, 18.0), (-13.6, y, 21.0), 0.95, "bone_strip")
        m.ellipsoid((-13.6, y, 21.3), (0.45, 0.45, 0.7), "glow")


TYRE = 5.3                   # the Outrider's wheels: radius, and how far out they stand
AXLE, AXLE_Y = 10.2, 10.0


def outrider_wheel(m, x=0.0, y=0.0):
    """One fat lugged tyre on its hub. The front ones have a picture of their own (they steer)."""
    r = TYRE
    lugs = 17
    for a, b, ra, rb in ((-3.0, -1.9, r - 1.6, r - 0.5), (-1.9, 1.9, r - 0.5, r - 0.5), (1.9, 3.0, r - 0.5, r - 1.6)):
        m.frustum((x, y + a, r), (x, y + b, r), ra, rb, "carcass", sides=18)
    for k in range(lugs):
        for row in (-1, 1):
            ang = 360.0 * (k + (0.25 if row > 0 else -0.25)) / lugs + math.degrees(m.roll / r)
            if abs((ang + 180) % 360 - 180) > 115:
                continue
            with m.group((x, y, r), ry=ang):
                with m.group((0, row * 1.55, r - 0.45), rz=row * 16, rx=-row * 9):
                    m.box((-0.62, -1.35, -0.4), (0.62, 1.35, 0.75), "lug", chamfer=0.25)
    m.cyl((x, y - 3.2, r), (x, y + 3.2, r), 2.2, "edge")


def outrider_hull(m):
    """The Outrider: a stripped-down buggy. Fat lugged tyres on wishbones and springs, a rounded cowl,
    side pods, the driver sunk in the cab, the engine bare behind under a tall roll cage."""
    L, W = 34.0, 22.0
    r = TYRE
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * AXLE, sy * AXLE_Y
            for dx in (-1.8, 1.8):  # the wishbone and spring
                m.capsule((x + dx, sy * 4.6, 6.0), (x, sy * 8.4, 5.4), 0.55, "edge")
            m.capsule((x, sy * 5.0, 9.2), (x, sy * 7.8, 6.4), 0.8, "bronze")
            if sx < 0 and (m.hurt or (m.wreck and sy > 0)):
                m.cyl((x, y - sy * 2.6, r), (x, y - sy * 0.4, r), 2.3, "edge")  # the bare hub
                m.cyl((x, y - sy * 0.4, r), (x, y + sy * 0.5, r), 1.1, "under")
                continue
            if sx > 0 and m.steered:
                continue  # drawn on its own, so that it can steer
            outrider_wheel(m, x, y)
    # the frame, the side pods, the cowl over the nose
    m.box((-15.5, -4.6, 3.0), (13.0, 4.6, 6.4), "under", chamfer=0.6)
    for s in (-1, 1):
        m.shell((-5.6, s * 6.3, 6.6), (5.2, s * 6.0, 6.4), (2.7, 2.7), (2.3, 2.4), "edge", p=4, ends=5)
        m.shell((-5.2, s * 6.2, 7.1), (4.8, s * 5.9, 6.9), (2.4, 2.7), (2.0, 2.4), "paint", p=4, ends=5)
    m.shell((5.0, 0, 6.8), (17.6, 0, 5.6), (5.0, 3.2), (3.4, 2.0), "edge", p=4, ends=6)
    m.shell((5.2, 0, 7.4), (17.0, 0, 6.2), (4.6, 3.3), (3.0, 2.0), "paint_hi", p=4, ends=6)
    m.shell((6.6, 0, 9.0), (15.6, 0, 7.2), (1.5, 2.2), (1.0, 1.6), "paint_lo", p=3, ends=5)  # the ridge down it
    for s in (-1, 1):
        for k in range(3):  # louvres
            with m.group((8.4 + k * 1.4, s * 3.0, 10.1 - k * 0.25), ry=-20):
                m.box((-0.4, -0.9, -0.2), (0.4, 0.9, 0.2), "under")
        lamp(m, 16.4, s * 3.9, 7.4, 1.1)
        m.capsule((15.0, s * 4.4, 5.0), (18.2, s * 5.4, 5.8), 0.5, "edge")
    m.capsule((18.2, -5.4, 5.8), (18.2, 5.4, 5.8), 0.65, "edge")
    m.capsule((17.6, -3.6, 7.4), (17.6, 3.6, 7.4), 0.5, "edge")
    # the cab: a padded rim, the driver at his wheel
    m.shell((-1.6, 0, 7.2), (7.2, 0, 7.6), (4.5, 2.2), (4.1, 2.2), "paint_dark", p=4, ends=5)
    m.shell((-0.8, 0, 8.3), (6.2, 0, 8.6), (3.4, 1.6), (3.1, 1.6), "void", p=4, ends=5)
    if not m.wreck:
        _crewman(m, (2.0, 0, 7.4), 0.5, ((6.4, 2.6, 30.0), (6.4, -2.6, 30.0)))
        m.capsule((5.3, -1.6, 10.2), (5.3, 1.6, 10.2), 0.3, "rubber")
    with m.group((0, -6.1, 9.75)):
        m.emblem(1.5, "chain", thick=0.5)
    # the engine: block, manifolds, a pair of pipes sweeping back
    m.box((-15.6, -2.4, 6.0), (-8.4, 2.4, 9.4), "pack_metal", chamfer=0.6)
    for k in range(4):
        x = -14.6 + k * 1.7
        m.box((x, -1.7, 9.2), (x + 0.8, 1.7, 10.2), "edge", chamfer=0.2)
        for s in (-1, 1):
            m.capsule((x + 0.4, s * 2.0, 8.8), (x - 0.4, s * 4.0, 8.2), 0.45, "bronze")
    for s in (-1, 1):
        m.shell((-8.4, s * 4.2, 8.2), (-17.4, s * 4.6, 8.8), (0.9, 0.9), (1.2, 1.2), "under", p=2, ends=10)
        m.cyl((-17.6, s * 4.6, 8.8), (-17.4, s * 4.6, 8.8), 0.8, "void" if m.wreck else "exhaust_glow")
    # the roll cage, taller in the middle
    if m.wreck:
        cable(m, [(-14.6, -6.0, 7.0), (-12.0, -3.0, 11.0), (-4.0, 5.0, 10.0), (-2.0, 6.4, 8.0)], 0.5)
        return
    for s in (-1, 1):
        cable(m, [(-15.2, s * 6.0, 6.6), (-13.8, s * 5.4, 13.0), (-9.4, s * 5.0, 14.6), (-1.6, s * 5.0, 14.0), (0.6, s * 5.6, 8.0)], 0.5)
        cable(m, [(-13.8, s * 5.4, 13.0), (-9.4, s * 5.0, 8.4)], 0.4)
    for x, y, z in ((-13.8, 5.4, 13.0), (-9.4, 5.0, 14.6), (-1.6, 5.0, 14.0)):
        m.capsule((x, -y, z), (x, y, z), 0.5, "edge")
    if not m.hurt:
        tarp(m, (-15.0, -3.4, 12.0), (-15.0, 3.4, 12.0), 1.2)


def _crewman(m, at, k, hands):
    """One of the Sworn from the waist up, made with the infantry's own parts, k times their size, his
    waist at `at`; hands are where they'd be on a full-sized man."""
    from bake import Model
    man = Model(m.materials)
    infantry._sworn_torso(man)
    for s, hand in zip((1, -1), hands):
        sh = (0.6, s * 7.3, 37.0)
        infantry._sworn_arm(man, sh, infantry._elbow(sh, hand, s, 8.0, 4.0, 33.0), hand)
        infantry._sworn_pauldron(man, s)
    with man.group((0.8, 0, 41.4)):
        infantry._sworn_helm(man)
    infantry._scale(man.prims, k, {n: v for n, v in m.materials.items() if "#" in n and n not in m.kept})
    m.kept.update(n for n in m.materials if "#" in n)
    dx, dy, dz = at[0], at[1], at[2] - 24.0 * k
    for p in man.prims:
        for key in ("lo", "hi", "c", "a", "b"):
            if key in p:
                p[key] = p[key] + (dx, dy, dz)
        if "planes" in p:
            p["planes"] = [q + (0.0, 0.0, 0.0, q[0] * dx + q[1] * dy + q[2] * dz) for q in p["planes"]]
        if "#" in list(m.materials)[p["mat"]]:
            mat = m.materials[list(m.materials)[p["mat"]]]
            mat["p0"] = tuple(a + b for a, b in zip(mat["p0"], (dx, dy, dz)))
    m.prims += man.prims


def outrider_turret(m):
    """The Outrider's gunner standing at his pintle-mounted stubber, centred on the pintle."""
    m.cyl((0, 0, 8.6), (0, 0, 10.4), 4.4, "under")
    m.frustum((3.0, 0, 10.0), (3.0, 0, 17.0), 1.6, 1.0, "edge")
    if m.wreck:
        return
    _crewman(m, (-2.6, 0, 12.0), 0.56, ((11.4, 2.2, 34.0), (11.4, -2.2, 34.0)))
    z = 18.6
    m.box((3.0, -1.2, z - 1.1), (8.4, 1.2, z + 1.1), "gunmetal", chamfer=0.5)
    m.box((3.8, -0.5, z + 1.0), (7.4, 0.5, z + 1.7), "edge", chamfer=0.2)
    m.cyl((8.2, 0, z), (13.2, 0, z), 1.05, "jacket")
    m.cyl((13.0, 0, z), (15.2, 0, z), 0.7, "under")
    m.cyl((14.4, 0, z), (15.5, 0, z), 1.1, "gunmetal")
    m.box((4.0, 1.2, z - 2.0), (6.8, 3.8, z + 0.4), "ammo_box", chamfer=0.35)
    for s in (-1, 1):  # the gun shield, swept back in two halves
        with m.group((7.6, s * 2.9, z - 0.2), rz=-s * 24, ry=-22):
            m.box((-0.35, -1.8, -2.6), (0.35, 1.8, 2.4), "paint", chamfer=0.2)


# ---------------------------------------------------------------- the hulls' own guns

def stubber(m):
    """The Legion's hull stubber on its ball or in its tub, centred on the mount, aiming along +x."""
    z = 22.0
    m.ellipsoid((0, 0, z - 0.8), (2.7, 2.7, 2.2), "edge")
    m.box((-3.4, -1.3, z - 0.8), (3.0, 1.3, z + 1.5), "gunmetal", chamfer=0.5)
    m.box((-2.4, -0.5, z + 1.3), (1.6, 0.5, z + 2.1), "edge", chamfer=0.25)
    m.cyl((2.8, 0, z + 0.3), (8.6, 0, z + 0.3), 1.35, "jacket")
    m.cyl((8.4, 0, z + 0.3), (11.0, 0, z + 0.3), 0.75, "under")
    m.cyl((10.6, 0, z + 0.3), (12.2, 0, z + 0.3), 1.2, "gunmetal")
    m.box((-1.8, 1.2, z - 1.6), (1.4, 3.8, z + 0.9), "ammo_box", chamfer=0.35)
    m.box((-0.8, 0.7, z + 0.9), (0.6, 2.0, z + 1.4), "belt_brass")


def rotor(m):
    """The Sworn's hull rotor cannon in its domed housing, centred on the mount, aiming along +x."""
    z = 24.0
    m.shell((-4.6, 0, z - 0.6), (4.6, 0, z - 0.6), (3.9, 3.4), (3.3, 2.8), "edge", p=3, ends=4)
    m.shell((-4.3, 0, z), (4.1, 0, z), (3.6, 3.5), (3.0, 2.8), "paint_hi", p=3, ends=4)
    m.shell((-3.0, 0, z + 2.4), (2.2, 0, z + 1.9), (1.5, 1.8), (1.2, 1.4), "paint_lo", p=3, ends=4)
    with m.group((3.7, 1.9, z + 1.6), ry=-35):
        m.ellipsoid((0, 0, 0), (0.5, 0.7, 0.7), "red_glow")
    m.cyl((3.6, 0, z), (6.4, 0, z), 2.5, "gunmetal")
    for k in range(6):
        a = math.tau * (k + 0.5) / 6
        y, dz = 1.65 * math.cos(a), 1.65 * math.sin(a)
        m.cyl((6.0, y, z + dz), (15.2, y, z + dz), 0.58, "gun_steel")
    for x in (9.0, 13.4):
        m.cyl((x, 0, z), (x + 0.9, 0, z), 2.35, "edge")


def twin(m):
    """The Legion's sponson gun: two short stubbers side by side behind a shield, aiming along +x."""
    z = 22.0
    m.ellipsoid((-0.4, 0, z - 0.8), (2.9, 3.1, 2.2), "edge")
    m.box((-3.8, -2.3, z - 0.8), (1.6, 2.3, z + 1.3), "gunmetal", chamfer=0.6)
    m.convex([(x, y, h) for x, y, h in ((1.4, -3.9, z - 1.4), (1.4, 3.9, z - 1.4), (2.4, -3.9, z - 1.4), (2.4, 3.9, z - 1.4),
                                        (0.6, -3.3, z + 2.6), (0.6, 3.3, z + 2.6), (1.5, -3.3, z + 2.6), (1.5, 3.3, z + 2.6))], "paint_hi")
    for s in (-1, 1):
        y = s * 1.45
        m.cyl((2.2, y, z + 0.3), (7.2, y, z + 0.3), 1.05, "edge")
        m.cyl((7.0, y, z + 0.3), (9.0, y, z + 0.3), 0.6, "under")
        m.cyl((8.6, y, z + 0.3), (10.0, y, z + 0.3), 0.95, "edge")
        m.box((-2.6, y - 0.4, z + 1.2), (0.4, y + 0.4, z + 1.9), "belt_brass", chamfer=0.2)


def swivel(m):
    """The Goliath's front side gun, aiming along +x: two barrels one above the other on an upright post, with a tall
    curved shield standing round its outer side (+y; the game mirrors it for the left), so that it closes
    the bay while the gun points ahead and swings back out of the way as the gun comes round."""
    m.frustum((0, 0, 17.0), (0, 0, 19.0), 4.4, 3.8, "edge")
    m.cyl((0, 0, 18.0), (0, 0, 29.4), 2.2, "under")
    m.cyl((0, 0, 28.6), (0, 0, 30.0), 2.7, "edge")
    m.ellipsoid((0, 0, 30.0), (1.1, 1.1, 0.6), "bolt")
    m.box((-4.2, -2.0, 19.6), (3.4, 2.0, 27.6), "gunmetal", chamfer=0.7)  # the breeches
    for k in range(3):
        m.box((-3.6 + k * 1.0, -1.5, 27.4), (-3.1 + k * 1.0, 1.5, 28.1), "edge", chamfer=0.2)
    for z, x1 in ((21.0, 14.6), (25.4, 13.6)):  # the lower barrel is a little longer, so it shows from above
        for k in range(4):  # bellows
            m.cyl((3.2 + k * 0.8, 0, z), (3.7 + k * 0.8, 0, z), 1.75, "under")
        m.cyl((3.0, 0, z), (x1 - 0.8, 0, z), 1.2, "gun_steel")
        m.cyl((x1 - 1.6, 0, z), (x1, 0, z), 1.6, "edge")
        m.cyl((x1 - 0.1, 0, z), (x1 + 0.05, 0, z), 0.9, "void")
    m.box((6.8, -1.75, 19.4), (11.4, 1.75, 27.0), "primer", chamfer=0.8)  # their pierced sleeve
    for k in range(3):
        m.cyl((7.9 + k * 1.3, 0, 26.6), (7.9 + k * 1.3, 0, 27.1), 0.42, "void")
    cable(m, [(-3.0, -1.8, 26.0), (-1.0, -3.6, 25.0), (2.4, -3.2, 24.0), (4.6, -1.6, 22.6)], 0.5, "belt_brass")
    ring = [(6.6 * math.cos(math.radians(a)), 6.6 * math.sin(math.radians(a))) for a in (38, 66, 94, 122, 150, 178)]
    for k, (a, b) in enumerate(zip(ring, ring[1:])):  # the shield: tall facets, leaning in at the top
        m.convex([(p[0] * r, p[1] * r, z) for p in (a, b) for r, z in ((1.0, 17.0), (0.84, 17.0), (1.0, 28.0), (0.84, 28.0), (0.88, 31.0), (0.74, 31.0))],
                 "paint_lo" if k % 2 else "paint")
        m.capsule((a[0] * 0.81, a[1] * 0.81, 31.0), (b[0] * 0.81, b[1] * 0.81, 31.0), 0.42, "edge")
    for q in (52, 108, 164):  # the arms that hold it to the post
        q = math.radians(q)
        m.capsule((1.6 * math.cos(q), 1.6 * math.sin(q), 28.6), (5.4 * math.cos(q), 5.4 * math.sin(q), 28.6), 0.5, "edge")


def mass(m):
    """The Sworn's sponson gun: a stubby mass stubber in a hooded housing, aiming along +x."""
    z = 24.0
    m.shell((-4.2, 0, z - 0.6), (3.8, 0, z - 0.6), (3.5, 3.0), (2.8, 2.5), "edge", p=3, ends=4)
    m.shell((-3.9, 0, z), (3.4, 0, z), (3.2, 3.1), (2.5, 2.5), "paint_hi", p=3, ends=4)
    m.capsule((-2.8, 0, z + 3.0), (2.2, 0, z + 2.5), 0.5, "bronze")
    m.box((3.0, -1.9, z - 1.4), (8.4, 1.9, z + 1.5), "gunmetal", chamfer=0.7)
    for k in range(3):
        m.box((4.2 + k * 1.3, -1.3, z + 1.3), (4.8 + k * 1.3, 1.3, z + 1.75), "void")
    m.cyl((8.2, 0, z), (10.2, 0, z), 1.15, "gun_steel")
    m.cyl((9.8, 0, z), (11.4, 0, z), 1.7, "edge")


# ---------------------------------------------------------------- what there is

# faction, size, hull and turret builders, and the rectangles (x0, y0, x1, y1) each picture is
# drawn over. These match Vehicle.SPRITES in the game.
VEHICLES = {
    "vigil": {"faction": "legion", "L": 62.0, "W": 38.0, "hull": vigil_hull, "turret": vigil_turret,
              "hull_rect": (-34.0, -23.0, 34.0, 23.0), "turret_rect": (-20.0, -17.0, 50.0, 17.0)},
    "drudge": {"faction": "legion", "L": 50.0, "W": 30.0, "hull": drudge_hull, "hull_rect": (-28.0, -19.0, 30.0, 19.0)},
    "pilgrim": {"faction": "sworn", "L": 52.0, "W": 32.0, "hull": pilgrim_hull, "hull_rect": (-29.0, -18.0, 31.0, 18.0)},
    "verdict": {"faction": "sworn", "L": 64.0, "W": 40.0, "hull": verdict_hull, "turret": verdict_turret,
                "hull_rect": (-35.0, -25.0, 37.0, 25.0), "turret_rect": (-18.0, -17.0, 50.0, 17.0)},
    "outrider": {"faction": "sworn", "L": 34.0, "W": 22.0, "hull": outrider_hull, "turret": outrider_turret,
                 "wheel": outrider_wheel, "wheel_rect": (-7.0, -5.0, 7.0, 5.0),
                 "pitch": math.tau * 5.3 / 17, "hull_rect": (-19.0, -14.0, 20.0, 14.0), "turret_rect": (-9.0, -8.0, 17.0, 8.0)},
}

# The hulls' own guns, drawn over GUN_RECT round the mount (Vehicle.GUN_RECT in the game).
GUNS = {"stubber": ("legion", stubber), "rotor": ("sworn", rotor), "twin": ("legion", twin), "mass": ("sworn", mass),
        "swivel": ("legion", swivel)}
GUN_RECT = (-6.0, -5.0, 18.0, 5.0)
GUN_RECTS = {"swivel": (-8.0, -8.0, 18.0, 8.0)}  # those that need another (Vehicle.GUN_RECTS)
