"""StarFront's giants: vehicles several times the size of a tank (`bake.py goliath`, or `bake.py giants`).

Built with the vehicles' own parts and materials (see vehicles.py for the axes and what makes a model
look solid from above), only far bigger, so there is more to show: decks at several heights, galleries,
stairs of armour. Their pictures come apart differently, so that each piece can be damaged on its own:

    <kind>_hull         the hull with whole tracks
    <kind>_tracks       strips along its two sides, one above the other: left then right, for each
                        quarter of a link the tracks roll, then left and right with the track broken
    <kind>_turret       the turret, turned about its own middle
    <kind>_hurt_turret  the same, knocked out
    <kind>_wreck, <kind>_wreck_turret

What a builder shows is set on the model: m.roll, m.wreck, and m.hurt (both tracks broken; the turret
knocked out).
"""
import math

from vehicles import (bolts, cable, crate, fan, handle, hatch, jerrycan, lamp, numeral, plate, side, slope,
                      tarp, tier)

PX = 0.2        # map units a pixel (coarser than the small vehicles': there is a lot of it)
PITCH = 8.0     # a giant's track link


def giant_tracks(m, L, W, tw, h, x_gap):
    """Two broad tracks, link by link. A hurt one has thrown its links behind x_gap, showing the bare
    wheels; they lie trailed out on the ground behind it."""
    r = h / 2 - 0.8
    half = L / 2 - r - 1.5
    n = int((half + math.pi * r) / PITCH) + 1
    for s in (-1, 1):
        y = s * (W / 2 - tw / 2)
        lost = m.hurt or (m.wreck and s < 0)
        m.box((x_gap if lost else -half, y - tw * 0.32, 1.0), (half, y + tw * 0.32, h - 3.4), "void")
        if lost:
            m.box((-half, y - tw * 0.32, 0.4), (x_gap, y + tw * 0.32, 5.0), "void")
        for x in (-half, half):
            m.cyl((x, y - tw * 0.36, r + 0.8), (x, y + tw * 0.36, r + 0.8), r - 0.8, "under")
            m.cyl((x, y - tw * 0.5, r + 0.8), (x, y + tw * 0.5, r + 0.8), r * 0.5, "edge")
        if lost:
            for k in range(3):  # road wheels in pairs, on their axles
                x = x_gap - 5.0 - k * 10.5
                for d in (-0.3, 0.3):
                    m.cyl((x, y + tw * (d - 0.12), 7.0), (x, y + tw * (d + 0.12), 7.0), 4.7, "link")
                    m.cyl((x, y + tw * (d - 0.15), 7.0), (x, y + tw * (d + 0.15), 7.0), 2.0, "edge")
                m.cyl((x, y - tw * 0.46, 7.0), (x, y + tw * 0.46, 7.0), 1.3, "under")
        for k in range(-n, n + 1):
            d = k * PITCH + m.roll
            a = max(0.0, (abs(d) - half) / r)
            if a > 2.5:
                continue
            e = 1 if d > 0 else -1
            x = e * (half + math.sin(a) * r) if a > 0 else d
            z = r + 0.8 + math.cos(a) * r if a > 0 else h - 0.8 - 0.4 * math.sin(math.pi * d / 18.0) ** 2
            if lost and x < x_gap:
                continue
            with m.group((x, y, z), ry=e * math.degrees(a)):
                giant_link(m, tw)
        if lost:  # the torn end hanging, and the rest lying behind
            for k in range(8):
                with m.group((x_gap - 2.0 - k * 7.6 - (10.0 if k > 1 else 0.0), y + s * (0.5 * k + 1.4 * math.sin(k * 1.7)), max(1.4, h - 2.0 - k * 7.0)),
                             rz=-s * 2.2 * k + 5 * math.sin(k * 2.1), ry=-38 if k < 2 else 0):
                    if k < 2 or x_gap - k * 7.6 < -L / 2 + 14.0:
                        giant_link(m, tw)


def giant_link(m, tw):
    """One shoe: a ribbed plate with three pads, a guide horn's slot, and lugs at the ends."""
    w = tw / 2
    m.box((-3.5, -w + 1.2, -1.1), (3.3, w - 1.2, 0.3), "link", chamfer=0.4)
    for y0, y1 in ((-w + 1.6, -w * 0.36), (-w * 0.26, w * 0.26), (w * 0.36, w - 1.6)):
        m.box((-2.6, y0, 0.0), (1.8, y1, 1.5), "pad", chamfer=0.7)
        m.box((-0.7, y0 + 0.5, 1.2), (0.1, y1 - 0.5, 2.0), "link", chamfer=0.3)
    for s in (-1, 1):
        m.box((-2.0, s * (w - 0.7) - 0.7, -1.1), (3.9, s * (w - 0.7) + 0.7, 1.0), "link", chamfer=0.4)


# ---------------------------------------------------------------- the Legion's Goliath

G_L, G_W, G_TW, G_H = 190.0, 112.0, 23.0, 17.0
G_GAP = -52.0                      # a broken track has lost everything behind this
PORTS, PORT_X, PORT_STEP = 15, -43.0, 6.4   # firing ports a side (GameData.VEHICLES.goliath.ports)
SPONSONS = ((59.0, 53.5), (-64.0, 46.0))  # the side guns (GameData.VEHICLES.goliath.weapons)
PYLONS = ((75.0, 28.5), (-52.0, 27.0))    # the shield's projectors (Vehicle.SPRITES)


def goliath_hull(m):
    """The Goliath: a slab of a hull slung between two enormous tracks, a gallery of firing ports along
    each flank, a tall keep right at the front carrying the turret's ring, a lower deck behind it with the great
    sunburst hatch, then engines and stacks, and a toothed ram for going through walls."""
    giant_tracks(m, G_L, G_W, G_TW, G_H, G_GAP)
    m.box((-86.0, -33.5, 3.0), (84.0, 33.5, 17.0), "under", chamfer=2.0)
    # the main deck, cut away at the front corners
    tier(m, -89.0, 90.0, 35.0, 13.0, -85.0, 81.0, 32.0, 25.0, "paint", cut=9.0, cut_t=5.0)
    a, b = (90.0, 13.0), (81.0, 25.0)
    _ram(m)
    _glacis(m, a, b)
    for s in (-1, 1):
        _gallery(m, s)
        _sponsons(m, s)
        _track_guards(m, s)
    _keep(m)
    _after_deck(m)
    _engines(m)
    for x, y in PYLONS:
        for s in (-1, 1):
            _pylon(m, x, s * y, 25.0)


def _ram(m):
    """A dozer ram across the nose: a scarred blade in five sections, teeth along its foot, braced back
    to the hull."""
    for s in (-1, 1):
        for y in (12.0, 27.0):
            m.capsule((88.0, s * y, 10.0), (96.0, s * y, 8.0), 2.0, "edge")
    for k in range(5):
        y0, y1 = -33.5 + k * 13.4, -33.5 + (k + 1) * 13.4 - 0.7
        if m.wreck and k == 3:
            continue
        back = 0.9 * abs(k - 2)
        m.convex([(x - back, y, z) for y in (y0, y1) for x, z in ((94.0, 3.0), (100.5, 2.0), (98.6, 9.0), (97.4, 15.5), (94.4, 16.0), (93.0, 9.0))],
                 ("paint_lo", "primer", "paint", "paint_lo", "paint")[k])
        m.box((94.0 - back, y0 + 0.4, 15.4), (97.8 - back, y1 - 0.4, 17.0), "edge", chamfer=0.6)
        for j in range(3):  # teeth
            y = y0 + 2.4 + j * 4.0
            m.convex([(98.0 - back, y - 1.3, 1.0), (98.0 - back, y + 1.3, 1.0), (97.6 - back, y - 1.3, 5.0), (97.6 - back, y + 1.3, 5.0), (103.0 - back, y, 1.8)], "pad")


def _glacis(m, a, b):
    """The short steep front under the keep: applique plates, lamps and a towing cable."""
    for y, mat in ((-21.0, "paint_hi"), (0.0, "paint_lo"), (21.0, "paint")):
        with slope(m, y, a, b, 0.5):
            plate(m, -5.4, 5.4, -9.0, 9.0, 1.2, mat, bevel=0.7)
    for s in (-1, 1):
        lamp(m, 88.0, s * 27.0, 17.5, 2.6)
        lamp(m, 88.0, s * 10.5, 17.5, 2.0)
        m.shell((88.0, s * 9.0, 11.0), (95.0, s * 9.0, 10.0), (2.0, 2.0), (1.4, 1.6), "edge", p=3)
    if not m.wreck:
        cable(m, [(90.0, -17.0, 15.0), (88.0, -13.0, 17.4), (87.4, 0.0, 18.2), (88.0, 13.0, 17.4), (90.0, 17.0, 15.0)], 0.7)


def _gallery(m, s):
    """The troops' fighting gallery over one track: an armoured passage with firing ports between
    buttresses, boarding doors at the back, and a roof of hatches."""
    y_in, y_out = 31.0, 53.5
    x0, x1 = PORT_X - 5.5, PORT_X + (PORTS - 1) * PORT_STEP + 5.5
    lo, hi = (y_out, 19.0), (y_out - 6.0, 30.0)
    m.convex([(x, s * y, z) for x in (x0, x1) for y, z in ((y_in, 19.0), (lo[0], 19.0))]
             + [(x, s * y, 30.0) for x in (x0 + 2.4, x1 - 2.4) for y in (y_in, hi[0])], "paint")
    m.box((x0 + 1.0, min(s * y_in, s * 51.5), 17.0), (x1 - 1.0, max(s * y_in, s * 51.5), 19.6), "under")
    for k in range(PORTS):
        x = PORT_X + k * PORT_STEP
        with side(m, x, s, lo, hi, 0.56):  # the port: a frame round a dark slot, a brow over it
            m.box((-1.9, -2.7, -0.2), (1.9, 2.7, 1.3), "paint_hi" if k % 4 else "primer", chamfer=0.5)
            m.box((-1.1, -1.3, 0.9), (1.1, 1.3, 1.45), "void")
        if k < PORTS - 1:  # a buttress between each pair of ports, running down to the sill
            bx = x + PORT_STEP / 2
            m.shell((bx, s * (hi[0] - 1.6), 29.6), (bx, s * (y_out + 0.6), 19.0), (0.8, 1.1), (1.0, 1.3), "paint_lo", p=4, ends=8)
    m.shell((x0 + 0.6, s * (y_out - 0.2), 18.8), (x1 - 0.6, s * (y_out - 0.2), 18.8), (1.1, 1.1), (1.1, 1.1), "edge", p=4, ends=16)
    # the roof: duckboard-ribbed plates, hatches between
    w0, w1 = sorted((s * (y_in + 2.0), s * (hi[0] - 1.8)))
    for k in range(5):
        x = x0 + 5.0 + k * 19.4
        if m.wreck and (k + (s > 0)) % 3 == 1:
            m.box((x, w0 + 0.6, 29.6), (x + 13.0, w1 - 0.6, 30.2), "void")
            for j in range(3):
                m.capsule((x + 2 + j * 4.4, w0 + 0.5, 30.2), (x + 3 + j * 4.4, w1 - 0.5, 30.0), 0.5, "edge")
            continue
        m.box((x, w0, 29.6), (x + 12.4, w1, 31.2), "paint_lo" if k % 2 else "paint_hi", chamfer=0.7)
        for j in range(4):
            m.box((x + 1.6 + j * 2.8, w0 + 1.4, 31.0), (x + 2.6 + j * 2.8, w1 - 1.4, 31.9), "paint", chamfer=0.35)
        if k < 4:
            hatch(m, x + 15.9, s * 39.4, 30.3, 2.5, "paint_hi" if (k + (s > 0)) % 2 else "paint", open_=m.wreck)
    # the boarding door at the back of the gallery, with its step
    m.box((x0 - 2.2, min(s * 33.0, s * 46.0), 17.4), (x0 + 1.4, max(s * 33.0, s * 46.0), 27.0), "paint_dark", chamfer=0.8)
    m.box((x0 - 5.4, min(s * 34.5, s * 45.0), 17.0), (x0 - 1.8, max(s * 34.5, s * 45.0), 18.6), "edge", chamfer=0.4)
    handle(m, (x0 - 0.4, s * 38.0, 27.0), (x0 - 0.4, s * 41.0, 27.0), 0.9, 0.4)


def _sponsons(m, s):
    """The side guns' mounts (the guns are pictures of their own: they traverse): an open bay for each of
    the front pair, a barbette for each of the rear pair."""
    _gun_bay(m, s, *SPONSONS[0])
    x, y = SPONSONS[1]
    at = s * y
    with m.group((x, at, 0)):
        m.prism_xy([(9.4 * math.cos(math.tau * (k + 0.5) / 8) * 1.08, 9.4 * math.sin(math.tau * (k + 0.5) / 8)) for k in range(8)], 18.0, 25.0, "paint_lo", inset=1.4)
        m.prism_xy([(7.8 * math.cos(math.tau * (k + 0.5) / 8) * 1.08, 7.8 * math.sin(math.tau * (k + 0.5) / 8)) for k in range(8)], 24.8, 28.6, "paint_hi", inset=1.2)
        m.frustum((0, 0, 28.0), (0, 0, 30.0), 6.0, 5.4, "edge")
        for k in range(8):
            q = math.tau * k / 8
            m.ellipsoid((8.4 * math.cos(q), 8.0 * math.sin(q), 25.0), (0.7, 0.7, 0.6), "bolt")
        if m.wreck:
            m.cyl((0, 0, 29.9), (0, 0, 30.2), 4.4, "void")
    m.box((x - 5.0, min(s * 30.0, at), 18.0), (x + 5.0, max(s * 30.0, at), 24.0), "paint", chamfer=1.2)  # the way in from the hull


def _gun_bay(m, s, x, y):
    """A tall bay cut into the hull's side, open outwards, for a gun that swings out of it on an upright post: a
    dark recess between two armoured jambs, a sill bulging out over the track, a roof with a sighting head."""
    def block(pts, z0, z1, mat, inset=1.2):  # an armoured block over these corners, its top drawn in a little
        cx, cy = (sum(p[i] for p in pts) / len(pts) for i in (0, 1))
        r = max(math.hypot(p[0] - cx, p[1] - cy) for p in pts)
        k = 1.0 - inset / r
        m.convex([(x + px, s * py, z0) for px, py in pts] + [(x + cx + (px - cx) * k, s * (cy + (py - cy) * k), z1) for px, py in pts], mat)
    # the sill: half a drum standing out from the side, with a raised lip
    drum = [(12.0 * math.cos(math.pi * k / 8), y - 2.0 + 10.4 * math.sin(math.pi * k / 8)) for k in range(9)]
    block([(12.0, 33.0)] + drum + [(-12.0, 33.0)], 14.6, 18.0, "paint_lo", 0.8)
    for (ax, ay), (bx, by) in zip(drum, drum[1:]):
        m.capsule((x + ax * 0.95, s * (y - 2.0 + (ay - y + 2.0) * 0.95), 18.2), (x + bx * 0.95, s * (y - 2.0 + (by - y + 2.0) * 0.95), 18.2), 0.8, "paint")
    m.box((x - 10.4, min(s * 40.0, s * 53.0), 17.8), (x + 10.4, max(s * 40.0, s * 53.0), 18.3), "void")
    # the jambs fore and aft, cut back so that the gun can swing past them
    block([(10.0, 33.0), (17.0, 33.0), (17.0, 46.0), (13.4, 50.4), (10.0, 50.4)], 16.0, 28.0, "paint")
    block([(-10.4, 33.0), (-15.0, 33.0), (-15.0, 52.0), (-12.6, 54.4), (-10.4, 54.4)], 16.0, 28.0, "paint")
    # the roof, with a bevelled brow over the opening
    block([(17.0, 32.0), (-15.0, 32.0), (-15.0, 41.0), (-10.0, 44.4), (10.0, 44.4), (17.0, 41.0)], 25.0, 30.0, "paint_hi", 1.6)
    m.shell((x - 9.4, s * 44.2, 27.4), (x + 9.4, s * 44.2, 27.4), (1.1, 1.3), (1.1, 1.3), "edge", p=4, ends=8)
    for px, py in ((-12.4, 34.4), (14.4, 34.4), (-12.4, 40.0), (14.4, 40.0)):
        m.ellipsoid((x + px, s * py, 30.0), (0.7, 0.7, 0.6), "bolt")
    # the sighting head: a hooded box with two eyes looking forward
    if m.wreck and s > 0:
        m.cyl((x - 1.0, s * 38.0, 29.8), (x - 1.0, s * 38.0, 30.2), 3.0, "void")
        return
    m.frustum((x - 1.0, s * 38.0, 29.6), (x - 1.0, s * 38.0, 31.4), 3.4, 2.8, "edge")
    m.box((x - 6.0, s * 38.0 - 3.0, 31.0), (x + 4.4, s * 38.0 + 3.0, 35.4), "paint_dark", chamfer=1.2)
    for d in (-1.35, 1.35):
        m.cyl((x + 3.4, s * 38.0 + d, 33.4), (x + 5.6, s * 38.0 + d, 33.4), 1.25, "edge")
        m.ellipsoid((x + 5.4, s * 38.0 + d, 33.6), (0.7, 0.95, 0.95), "void" if m.wreck else "lens")


def _track_guards(m, s):
    """Guards over the inner half of the track fore and aft, and stowage on them."""
    lo, hi = (52.0, 17.8), (33.5, 22.0)
    ln = math.hypot(lo[0] - hi[0], lo[1] - hi[1])
    for x0, x1, mat in ((71.0, 80.0, "paint_lo"), (-85.0, -76.0, "paint_lo")):
        if (m.wreck and s > 0 and x0 > 0) or ((m.hurt or (m.wreck and s < 0)) and x0 < 0):
            continue
        with side(m, 0, s, lo, hi, 0.5):
            plate(m, x0, x1, -ln / 2, ln / 2 - 2.0, 1.0, mat, bevel=0.6)
    if m.wreck or m.hurt:
        return
    if s > 0:
        for k in range(2):
            jerrycan(m, 73.6 + k * 4.0, s * 40.0, 20.8)
        tarp(m, (-83.0, s * 40.0, 23.0), (-77.6, s * 40.0, 23.0), 2.2)
    else:
        crate(m, 72.4, 78.6, -44.0, -37.0, 20.4, 24.0)
        crate(m, -83.6, -78.0, -46.0, -38.0, 20.0, 24.4, "ammo_box")


KEEP_X = 42.0  # the middle of the turret's ring (Vehicle.SPRITES.goliath.turret_at)


def _keep(m):
    """The keep at the front: a tall block with sloping walls and cut corners, slit windows lit from inside,
    the driver's row of visors looking out under the gun, and the turret's great ring."""
    lo, hi = (31.0, 24.0), (26.4, 40.0)
    tier(m, 4.0, 80.0, lo[0], lo[1], 11.0, 73.0, hi[0], hi[1], "paint_lo", cut=14.0, cut_t=11.0)
    for s in (-1, 1):
        for k in range(2):
            x = 19.5 + k * 22.4
            with side(m, 0, s, lo, hi, 0.5):
                plate(m, x, x + 20.0, -6.6, 6.0, 1.1, ("paint", "paint_hi", "primer")[(k + (s > 0) * 2) % 3], bevel=0.7)
            for j in range(3):
                with side(m, x + 4.6 + j * 5.4, s, lo, hi, 0.58):
                    m.box((-0.6, -2.6, 0.6), (0.6, 2.6, 1.35), "void" if m.wreck else "lamp")
    with slope(m, 0, (80.0, 24.0), (73.0, 40.0), 0.42):
        plate(m, -6.0, 6.0, -13.0, 13.0, 1.1, "paint_hi", bevel=0.7)
        m.box((-1.7, -11.2, 0.8), (1.7, 11.2, 1.9), "paint_lo", chamfer=0.5)
        for y in (-8.0, -4.0, 0.0, 4.0, 8.0):
            m.box((-0.9, -1.4, 1.6), (0.9, 1.4, 2.3), "void" if m.wreck else "lamp")
    m.frustum((KEEP_X, 0, 39.0), (KEEP_X, 0, 41.6), 27.4, 25.6, "edge", sides=20)
    m.frustum((KEEP_X, 0, 41.0), (KEEP_X, 0, 42.4), 24.6, 24.0, "paint_dark", sides=20)
    for k in range(20):
        q = math.tau * k / 20
        m.ellipsoid((KEEP_X + 26.0 * math.cos(q), 26.0 * math.sin(q), 41.4), (0.8, 0.8, 0.7), "bolt")


def _after_deck(m):
    """The lower deck behind the keep: the great round hatch with the sunburst over the troop hold, a stair up
    to the keep each side of a door, small hatches, vents and lashed stores."""
    tier(m, -52.0, 8.0, 29.0, 24.0, -49.5, 8.0, 26.0, 29.0, "paint_lo", cut=4.0, cut_t=3.0)
    cx = -22.0
    m.frustum((cx, 0, 28.0), (cx, 0, 31.4), 19.0, 17.4, "edge", sides=24)
    m.frustum((cx, 0, 31.0), (cx, 0, 32.6), 16.6, 15.6, "bronze", sides=24)
    m.cyl((cx, 0, 32.0), (cx, 0, 32.9), 14.4, "paint_dark")
    with m.group((cx, 0, 33.0)):
        m.emblem(11.4, "sunburst", thick=0.9)
    for k in range(16):
        q = math.tau * k / 16
        m.ellipsoid((cx + 18.0 * math.cos(q), 18.0 * math.sin(q), 31.2), (0.8, 0.8, 0.7), "bolt")
    m.box((2.0, -5.0, 28.0), (9.0, 5.0, 37.0), "paint_dark", chamfer=0.8)  # the keep's back door
    for s in (-1, 1):
        for k in range(4):  # steps
            m.box((-1.6 + k * 2.6, min(s * 8.0, s * 15.0), 28.4), (1.4 + k * 2.6, max(s * 8.0, s * 15.0), 30.6 + k * 2.4), "edge", chamfer=0.35)
        hatch(m, -43.4, s * 19.4, 29.4, 3.4, "paint_hi" if s > 0 else "paint", open_=m.wreck)
        for k in range(4):
            m.box((-6.4 + k * 2.3, min(s * 18.6, s * 24.6), 28.6), (-5.0 + k * 2.3, max(s * 18.6, s * 24.6), 30.0), "edge", chamfer=0.3)
    if not m.wreck:
        tarp(m, (-46.0, -8.0, 30.6), (-46.0, 8.0, 30.6), 2.6)


def _engines(m):
    """The engine deck: three fans under guards, louvres, and a rank of exhaust stacks each side."""
    tier(m, -86.0, -54.0, 24.0, 24.5, -84.0, -56.0, 22.0, 28.0, "paint_lo", cut=2.0)
    for y in (-14.0, 0.0, 14.0):
        fan(m, -64.6, y, 28.4, 5.6)
    for k in range(6):
        with m.group((-82.0 + k * 1.9, 0, 28.2), ry=-28):
            m.box((-0.8, -11.0, -0.3), (0.8, 11.0, 0.5), "edge")
    for s in (-1, 1):
        for k in range(3):
            x, y = -83.0 + k * 7.6, s * 27.6
            if m.wreck and s > 0 and k == 1:
                continue
            h = 38.0 - k * 1.6
            m.frustum((x, y, 23.0), (x, y, h), 3.3, 2.7, "under")
            for d in (28.0, h - 2.4):
                m.cyl((x, y, d), (x, y, d + 1.2), 3.4, "edge")
            m.cyl((x, y, h - 0.1), (x, y, h + 0.1), 1.9, "void" if m.wreck else "exhaust_glow")
        m.shell((-86.6, s * 19.0, 21.0), (-86.6, s * 7.0, 21.0), (2.6, 2.6), (2.6, 2.6), "jacket", up=(0, 0, 1), p=3, ends=10)
    # two bays of great ribbed doors at the stern
    for s in (-1, 1):
        with slope(m, s * 12.0, (-89.0, 13.0), (-85.0, 25.0), 0.42):
            m.box((-5.4, -8.0, -0.2), (4.6, 8.0, 1.0), "paint_dark", chamfer=0.5)


def _pylon(m, x, y, z):
    """One of the shield's projectors: a brass post in a collar, a caged blue globe on top."""
    m.frustum((x, y, z - 3.0), (x, y, z + 3.0), 4.4, 3.0, "edge")
    m.cyl((x, y, z), (x, y, z + 8.0), 1.5, "bronze")
    for k in range(3):
        m.cyl((x, y, z + 3.6 + k * 1.6), (x, y, z + 4.2 + k * 1.6), 2.5, "bronze")
    if m.wreck:
        return
    m.ellipsoid((x, y, z + 10.0), (2.6, 2.6, 2.6), "shield_glow")
    for k in range(4):
        q = math.tau * (k + 0.5) / 4
        cable(m, [(x + 2.4 * math.cos(q), y + 2.4 * math.sin(q), z + 7.6), (x + 3.2 * math.cos(q), y + 3.2 * math.sin(q), z + 10.2),
                  (x + 1.0 * math.cos(q), y + 1.0 * math.sin(q), z + 13.0)], 0.4, "bronze")


def goliath_turret(m):
    """The Goliath's turret: a tower of slabs drawn in as it rises, cheeks bolted on, a rangefinder arm
    across its brow, cupolas, a loading crane behind, and the Ruin cannon."""
    z0, z1, z2 = 42.4, 54.0, 62.0
    lower = [(34.0, 12.0), (20.0, 27.0), (-26.0, 26.0), (-35.0, 17.0)]
    mid = [(27.0, 9.4), (15.6, 21.0), (-22.0, 20.4), (-29.0, 13.4)]
    top = [(17.0, 7.0), (10.6, 13.6), (-16.0, 13.4), (-20.6, 9.0)]
    ring = lambda pts, z, k=1.0: [(x * k, s * y * k, z) for x, y in pts for s in (-1, 1)]
    dead = m.wreck or m.hurt
    m.convex(ring(lower, z0, 0.94) + ring(lower, z0 + 3.4), "paint_lo")
    m.convex(ring(lower, z0 + 3.3) + ring(mid, z1), "paint")
    m.convex(ring(mid, z1 - 0.4, 0.93) + ring(mid, z1 + 1.6, 0.9), "paint_dark")
    m.convex(ring(top, z1 + 1.4, 1.14) + ring(top, z2), "paint_hi")
    # cheeks and flank plates on the lower slope
    for s in (-1, 1):
        a, b, c, d = lower[0], lower[1], mid[1], mid[0]
        def on(t, u):
            p = [a[i] + (b[i] - a[i]) * t for i in (0, 1)]
            q = [d[i] + (c[i] - d[i]) * t for i in (0, 1)]
            return (p[0] + (q[0] - p[0]) * u, s * (p[1] + (q[1] - p[1]) * u), z0 + 3.3 + (z1 - z0 - 3.3) * u)
        if not (dead and s > 0):
            for t0, t1, mat in ((0.05, 0.47, "paint_hi"), (0.53, 0.95, "paint")):
                pts = [on(t0, 0.1), on(t1, 0.1), on(t1, 0.86), on(t0, 0.86)]
                nn = (0.9, s * 0.9, 1.5)
                m.convex(pts + [tuple(p[i] + nn[i] for i in range(3)) for p in pts], mat)
                for t in (t0 + 0.05, t1 - 0.05):
                    for u in (0.2, 0.76):
                        p = on(t, u)
                        m.ellipsoid(tuple(p[i] + nn[i] for i in range(3)), (0.7, 0.7, 0.7), "bolt")
        lo, hi = (26.4, z0 + 3.3), (20.7, z1)
        for k, mat in enumerate(("paint", "primer", "paint_hi") if s > 0 else ("paint_hi", "paint", "paint_lo")):
            if dead and s < 0 and k == 1:
                continue
            with side(m, 0, s, lo, hi, 0.5):
                plate(m, -22.0 + k * 13.6, -9.6 + k * 13.6, -4.0, 4.0, 1.2, mat, bevel=0.7)
        # a bank of smoke tubes low on each side at the back
        for k in range(4):
            x = -24.0 + k * 3.4
            m.cyl((x, s * 24.0, z0 + 5.0), (x - 0.8, s * 28.6, z0 + 8.6), 1.3, "under")
            m.cyl((x - 0.8, s * 28.6, z0 + 8.6), (x - 0.82, s * 28.7, z0 + 8.7), 0.8, "void")
    _ruin_cannon(m, dead)
    # the rangefinder: an arm across the brow with a hooded eye at each end
    m.shell((6.0, -23.0, z1 + 4.4), (6.0, 23.0, z1 + 4.4), (1.7, 1.7), (1.7, 1.7), "edge", up=(0, 0, 1), p=3, ends=16)
    for s in (-1, 1):
        if dead and s > 0:
            continue
        m.box((3.2, s * 22.4 - 2.6, z1 + 1.6), (10.0, s * 22.4 + 2.6, z1 + 7.0), "paint_hi", chamfer=0.9)
        with m.group((9.6, s * 22.4, z1 + 5.0), ry=-30):
            m.ellipsoid((0, 0, 0), (0.9, 1.7, 1.7), "void" if dead else "lens")
    # on top: the commander's cupola with its periscopes, two hatches, a ventilator, the number
    cx, cy = -6.0, 6.2
    m.frustum((cx, cy, z2 - 0.6), (cx, cy, z2 + 3.6), 5.8, 4.8, "paint_lo")
    for k in range(8):
        with m.group((cx, cy, z2 + 2.0), rz=k * 45 + 10):
            m.box((3.9, -1.0, 0), (5.7, 1.0, 1.9), "edge", chamfer=0.4)
            m.box((5.2, -0.65, 0.3), (5.85, 0.65, 1.4), "void" if dead else "lens")
    hatch(m, cx, cy, z2 + 3.8, 3.2, open_=dead)
    hatch(m, -6.0, -6.6, z2 + 0.3, 3.2, "paint", open_=m.wreck)
    hatch(m, 5.4, 6.0, z2 + 0.3, 2.3, "paint_lo")
    fan(m, -14.6, 0.0, z2 + 0.4, 2.8)
    bolts(m, (12.6, -6.4, z2), (12.6, 6.4, z2), 6, 0.6)
    # the shell crane folded along the back, chains and all, and shells in their racks
    m.box((-34.0, -15.0, z0 + 3.0), (-27.0, 15.0, z0 + 5.0), "under")
    if not m.wreck:
        for k in range(4):
            y = -10.5 + k * 7.0
            m.shell((-31.0, y - 2.7, z0 + 7.2), (-31.0, y + 2.7, z0 + 7.2), (2.5, 2.5), (2.5, 2.5), "tank_brass" if k % 2 else "bronze", p=3, ends=10)
        m.shell((-28.0, -17.0, z1 + 1.0), (-24.0, 14.0, z1 + 2.4), (1.5, 1.5), (1.1, 1.1), "edge", p=4, ends=16)
        m.cyl((-28.0, -17.0, z1 - 4.0), (-28.0, -17.0, z1 + 3.0), 2.2, "under")
        with m.group((2.0, -7.6, z2 + 0.05)):
            numeral(m, "IX", 5.6)
        cable(m, [(-18.0, 10.0, z2 - 1), (-26.0, 14.0, z2 + 3), (-34.0, 19.0, z2 + 5)], 0.3, "under")
    else:
        m.cyl((2.0, -5.0, z2 - 0.4), (2.0, -5.0, z2 + 0.15), 4.6, "void")


def _ruin_cannon(m, dead):
    """The Ruin cannon: a short, monstrous siege gun. A cast mantlet, recoil cylinders, a stepped and
    banded barrel and a flared, slotted muzzle. Knocked out, its barrel is split and sagging."""
    z = 51.0
    m.shell((18.0, 0, z - 1.0), (39.0, 0, z - 1.0), (14.5, 9.4), (10.4, 8.0), "paint_hi", p=4, ends=5)
    m.shell((24.0, 0, z + 5.0), (36.0, 0, z + 4.0), (6.0, 4.6), (5.0, 3.6), "paint", p=4, ends=5)
    with m.group((38.0, 0, z), ry=7 if dead else 0, rz=-4 if dead else 0):
        for s in (-1, 1):  # recoil cylinders
            m.cyl((-4.0, s * 8.0, 2.4), (15.0, s * 8.0, 2.4), 2.1, "edge")
            m.cyl((14.0, s * 8.0, 2.4), (20.0, s * 8.0, 2.4), 1.2, "gun_steel")
        m.frustum((-4.0, 0, 0), (20.0, 0, 0), 8.6, 7.6, "under", sides=20)
        m.frustum((18.0, 0, 0), (50.0, 0, 0), 6.8, 5.8, "heavy_body", sides=20)
        for x, r in ((-1.0, 9.6), (9.0, 9.2), (19.0, 8.8), (31.0, 7.6), (42.0, 7.2)):  # bands
            m.cyl((x, 0, 0), (x + 2.6, 0, 0), r, "bronze" if x in (19.0, 42.0) else "edge")
            for k in range(5):
                q = math.radians(-60 + 30 * k)
                m.ellipsoid((x + 1.3, r * math.sin(q), r * math.cos(q)), (0.6, 0.6, 0.6), "bolt")
        for k in range(4):  # the sleeve's cooling ribs
            m.cyl((23.0 + k * 2.0, 0, 0), (24.0 + k * 2.0, 0, 0), 7.4, "under")
        if dead:
            for y, a in ((-3.4, -14), (3.2, 12), (0.4, 3)):  # burst open
                with m.group((50.0, y, 1.0), rz=a, ry=-10):
                    m.convex([(0, -2.4, -2), (0, 2.4, -2), (0, -2.0, 3), (0, 2.0, 3), (9.0, 0, 1.0)], "edge")
            return
        m.frustum((49.0, 0, 0), (55.0, 0, 0), 6.4, 9.2, "heavy_body", sides=20)
        m.cyl((54.0, 0, 0), (64.0, 0, 0), 9.4, "bronze")
        m.cyl((63.0, 0, 0), (65.4, 0, 0), 10.2, "edge")
        for x in (56.4, 60.2):
            m.box((x, -6.4, 7.0), (x + 1.7, 6.4, 9.6), "void")
        m.cyl((65.0, 0, 0), (65.5, 0, 0), 6.0, "void")


# faction, builders, the rectangles each picture is drawn over, how wide the strips along the sides are
# that hold the tracks (in <kind>_tracks), and how far apart their links are. As in Vehicle.SPRITES in the game.
GIANTS = {
    "goliath": {"faction": "legion", "hull": goliath_hull, "turret": goliath_turret, "pitch": PITCH,
                "hull_rect": (-118.0, -70.0, 106.0, 70.0), "turret_rect": (-40.0, -34.0, 108.0, 34.0), "strip": 39.0},
}


def bake_giant(name, pool, q):
    import numpy as np
    from PIL import Image

    import bake
    import vehicles
    g = GIANTS[name]
    print(name + ":")

    def model(build, roll=0.0, wreck=False, hurt=False):
        m = bake.Model(vehicles.vehicle_materials(g["faction"], bake.materials(g["faction"], burn=0.9 if wreck else 0.0)))
        m.roll, m.wreck, m.hurt, m.kept, m.steered = roll, wreck, hurt, set(), False
        build(m)
        return m

    def picture(rect, m, height=None):
        r = bake.bake(m, rect, px=PX, pool=pool, ao_dist=22.0, **q)
        if height:
            bake.save_height(r[0], r[1], rect, PX, height)
        return bake.to_images(*r[:2], gain=1.32 if g["faction"] == "legion" else 1.5, depth=0.6, worn=0.5)

    hr, tr = g["hull_rect"], g["turret_rect"]
    whole = picture(hr, model(g["hull"]), name + "_hull")
    bake.save_strip([whole], name + "_hull")
    # the sides alone: rolled on by a quarter of a link at a time, and broken
    rows = []
    for m in [None] + [model(g["hull"], roll=k * g["pitch"] / 4.0) for k in (1, 2, 3)] + [model(g["hull"], hurt=True)]:
        cut = int(round(g["strip"] / PX))
        for y0, y1 in ((hr[1], hr[1] + g["strip"]), (hr[3] - g["strip"], hr[3])):
            if m is None:
                box = (0, 0, whole[0].width, cut) if y0 == hr[1] else (0, whole[0].height - cut, whole[0].width, whole[0].height)
                rows.append([im.crop(box) for im in whole])
            else:
                rows.append(picture((hr[0], y0, hr[2], y1), m))
    strips = []
    for k in (0, 1):
        strips.append(Image.fromarray(np.concatenate([np.asarray(r[k]) for r in rows]), "RGBA"))
    bake.save_strip([tuple(strips)], name + "_tracks")
    bake.save_strip([picture(hr, model(g["hull"], wreck=True), name + "_wreck")], name + "_wreck")
    bake.save_strip([picture(tr, model(g["turret"]), name + "_turret")], name + "_turret")
    bake.save_strip([picture(tr, model(g["turret"], hurt=True), name + "_hurt_turret")], name + "_hurt_turret")
    bake.save_strip([picture(tr, model(g["turret"], wreck=True), name + "_wreck_turret")], name + "_wreck_turret")
