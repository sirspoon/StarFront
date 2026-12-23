"""StarFront's soldiers, as models for the sprite baker (bake.py bakes them with `infantry`
or a soldier's kind on the command line).

Each soldier's upper body is baked from straight above, facing +x: coat or armour, pack,
arms, weapon and helmet. The game turns the picture with him and draws what moves on top
in code: legs and the walk, a heavy gun's tripod, blades, the mortar and muzzle flashes.

Sizes follow the game: radius r (7 for the Legion, 10 for the Sworn, 12 for the heavy
armour) in map units; heights are roughly life size at 1 unit = 4 cm.
"""
import math

PX = 1.0 / 7.0  # map units a pixel (the game uses the same: Soldier.SPRITE_PX)


PRONE_X0 = -3.7  # lying-down pictures reach further back, for the legs (scripts/soldier.gd uses the same)


def rect(r, prone=False):
    """What each soldier's picture covers (x0, y0, x1, y1); the game works it out the same way."""
    return ((PRONE_X0 if prone else -2.3) * r, -1.45 * r, r + (40.0 if prone else 27.0), 1.45 * r)


def soldier_materials(faction, base):
    """Extra materials for soldiers, added to the vehicle set (`base`)."""
    coat = base["hull"]["col"]
    trim = base["gold"]["col"]
    m = dict(base)
    sworn = faction == "sworn"
    m.update({
        "coat": {"pattern": "cloth", "cols": [coat], "scale": 9.0, "dirt": 0.0, "wear": 0.0},
        "coat_dark": {"pattern": "cloth", "cols": [tuple(c * 0.8 for c in coat)], "scale": 9.0},
        "coat_light": {"pattern": "cloth", "cols": [tuple(min(1, c * 1.06) for c in coat)], "scale": 9.0},
        "coat_raider": {"pattern": "cloth", "cols": [tuple(c * 0.68 for c in coat)], "scale": 9.0},
        "leather": {"pattern": "plain", "col": (0.30, 0.22, 0.14), "shine": 0.1},
        "leather_dark": {"pattern": "plain", "col": (0.22, 0.16, 0.1)},
        "pack": {"pattern": "cloth", "cols": [(0.27, 0.28, 0.22)], "scale": 9.0},
        "blanket": {"pattern": "cloth", "cols": [(0.42, 0.38, 0.30), (0.25, 0.22, 0.17)], "scale": 1.6},
        "helmet": {"pattern": "plain", "col": (0.34, 0.36, 0.28), "shine": 0.2, "wear": 0.3},
        "helmet_dark": {"pattern": "plain", "col": (0.19, 0.2, 0.16), "shine": 0.1},
        "rubber": {"pattern": "plain", "col": (0.16, 0.16, 0.15), "shine": 0.15},
        "gunmetal": {"pattern": "metal", "col": (0.17, 0.17, 0.165), "wear": 0.35, "shine": 0.3},
        "gun_steel": {"pattern": "metal", "col": (0.11, 0.11, 0.105), "wear": 0.2, "shine": 0.35},
        "gun_parkerized": {"pattern": "metal", "col": (0.23, 0.23, 0.21), "wear": 0.4, "dirt": 0.2},
        "furniture": {"pattern": "metal", "col": (0.14, 0.13, 0.12), "wear": 0.2},
        "cell_dim": {"pattern": "plain", "col": (0.6, 0.32, 0.12)},
        "coil_dim": {"pattern": "plain", "col": (0.3, 0.5, 0.65)},
        "rifle_wood": {"pattern": "metal", "col": (0.3, 0.2, 0.12), "wear": 0.3, "dirt": 0.3, "shine": 0.15},
        "sash": {"pattern": "cloth", "cols": [(0.62, 0.11, 0.09)], "scale": 9.0},
        "olive": {"pattern": "plain", "col": (0.30, 0.32, 0.23), "wear": 0.3},
        "crate": {"pattern": "plain", "col": (0.32, 0.30, 0.19), "wear": 0.3},
        "warhead": {"pattern": "plain", "col": (0.5, 0.38, 0.2), "shine": 0.2},
        "plate": {"pattern": "metal", "col": tuple(c * 0.8 for c in coat), "wear": 0.4, "dirt": 0.25, "shine": 0.15} if sworn
                 else {"pattern": "plain", "col": coat, "shine": 0.1},
        "plate_light": {"pattern": "metal", "col": coat, "wear": 0.5, "shine": 0.15},
        "plate_dark": {"pattern": "metal", "col": tuple(c * 0.6 for c in coat), "wear": 0.4, "dirt": 0.3},
        "armour_dark": {"pattern": "plain", "col": tuple(c * 0.6 for c in base["armour"]["col"]), "shine": 0.2},
        "tank_brass": {"pattern": "metal", "col": (0.42, 0.36, 0.24), "shine": 0.3},
        "plume": {"pattern": "cloth", "cols": [(0.72, 0.12, 0.08)], "scale": 1.0},
        "cape": {"pattern": "cloth", "cols": [tuple(c * 0.68 for c in coat)], "scale": 9.0},
        "bone_strip": {"pattern": "plain", "col": (0.92, 0.88, 0.78)},
        "heavy_body": {"pattern": "metal", "col": (0.2, 0.19, 0.185) if sworn else (0.22, 0.23, 0.19), "wear": 0.4, "dirt": 0.2, "shine": 0.3},
        "jacket": {"pattern": "grille", "cols": [(0.2, 0.19, 0.185) if sworn else (0.22, 0.23, 0.19), (0.05, 0.05, 0.045)], "scale": 1.6},
        "ammo_box": {"pattern": "metal", "col": (0.24, 0.24, 0.17), "wear": 0.4, "dirt": 0.3},
        "lens_dim": {"pattern": "plain", "col": (0.75, 0.38, 0.14)},
        "belt_brass": {"pattern": "grille", "cols": [(0.75, 0.6, 0.3), (0.3, 0.24, 0.12)], "scale": 0.9, "shine": 0.3},
        "eye": {"pattern": "plain", "col": (1.0, 0.3, 0.14)},
        "visor": {"pattern": "plain", "col": (0.85, 0.22, 0.1)},
        "bodysuit": {"pattern": "cloth", "cols": [(0.12, 0.115, 0.11)], "scale": 9.0},
        "pack_metal": {"pattern": "metal", "col": (0.2, 0.19, 0.19), "wear": 0.3, "dirt": 0.3},
        "gauntlet": {"pattern": "metal", "col": (0.17, 0.16, 0.16), "wear": 0.3},
        "helm": {"pattern": "metal", "col": tuple(c * 0.68 for c in coat), "wear": 0.4, "dirt": 0.2, "shine": 0.15},
        "vent_dim": {"pattern": "plain", "col": (0.55, 0.22, 0.08)},
        "chain_dull": dict(base["chain"], cols=[tuple(c * 0.9 for c in coat), tuple(c * 0.7 for c in trim)]),
        "trim_metal": {"pattern": "metal", "col": tuple(c * 0.85 for c in trim), "shine": 0.25},
    })
    for k, v in m.items():  # small, flat parts facing up would turn white with a strong sheen
        m[k] = dict(v, shine=min(v.get("shine", 0.0), 0.15 if k in ("plate", "plate_light", "helm") else 0.08))
    return m


def _surf(cx, cy, cz, rx, ry, rz, x, y):
    """The height of an ellipsoid's top surface over (x, y) (its centre height outside it)."""
    q = 1.0 - ((x - cx) / rx) ** 2 - ((y - cy) / ry) ** 2
    return cz + rz * math.sqrt(max(q, 0.0))


def _strap(m, pts, rad, mat, surf, lift):
    """A strap or sash lying over the body: straight pieces between points that follow its surface."""
    p3 = [(x, y, surf(x, y) + lift) for x, y in pts]
    for a, b in zip(p3, p3[1:]):
        m.capsule(a, b, rad, mat)


def _barrel(m, x0, x1, y, z, rad, brake=True):
    """A barrel along x ending in a dark steel muzzle (a slotted brake if `brake`)."""
    m.cyl((x0, y, z), (x1, y, z), rad, "gun_steel")
    if brake:
        m.cyl((x1 - 1.6, y, z), (x1, y, z), rad * 1.45, "gun_steel")
        m.box((x1 - 1.3, y - rad * 1.5, z + rad * 0.5), (x1 - 0.9, y + rad * 1.5, z + rad * 1.5), "gunmetal")


def _receiver(m, x0, x1, y, z, w, h, mat="gunmetal"):
    """A gun's receiver: a narrow box with a sight rail along its top."""
    m.box((x0, y - w / 2, z - h / 2), (x1, y + w / 2, z + h / 2), mat, chamfer=min(0.5, w * 0.2))
    m.box((x0 + 0.3, y - 0.3, z + h / 2), (x1 - 0.3, y + 0.3, z + h / 2 + 0.35), "gun_steel")


def _heavy_gun(m, L, w, y, z, laser, belt, carry=False):
    """A heavy gun along x: receiver, perforated cooling jacket, barrel, carry handle, muzzle
    brake; a glowing lens (laser) or an ammo box and belt."""
    m.box((0.0, y - w / 2 - 1.0, z - w / 2), (L * 0.38, y + w / 2 + 1.0, z + w / 2), "heavy_body", chamfer=0.6)
    m.cyl((L * 0.38, y, z), (L * 0.42, y, z), w * 0.5, "heavy_body")
    m.cyl((L * 0.42, y, z), (L * 0.88, y, z), w * 0.5, "jacket")
    m.cyl((L * 0.88, y, z), (L - 2.5, y, z), w * 0.32, "heavy_body")
    m.cyl((L - 2.5, y, z), (L + 1.5, y, z), w * 0.5, "gun_steel")  # the muzzle brake, with its ports
    m.box((L - 1.6, y - w * 0.55, z + w * 0.15), (L - 0.8, y + w * 0.55, z + w * 0.45), "gunmetal")
    m.box((L * 0.12, y - 0.6, z + w / 2), (L * 0.28, y + 0.6, z + w / 2 + 1.8), "gunmetal", chamfer=0.3)
    if laser:
        m.cyl((L + 1.5, y, z), (L + 1.9, y, z), w * 0.36, "lens_dim")
        if not carry:
            m.capsule((L * 0.2, y + w / 2, z - 1.0), (-3.0, y + w, z - 2.0), 0.7, "rubber")
    if belt and not carry:
        m.box((L * 0.18, y + w / 2, z - w / 2 - 1), (L * 0.18 + w * 1.2, y + w / 2 + w, z + w / 2 - 1), "ammo_box", chamfer=0.4)
        m.box((L * 0.18, y + w / 2 - 1.0, z + w / 2 - 1.5), (L * 0.18 + 6.4, y + w / 2 + 0.4, z + w / 2 - 0.6), "belt_brass")


def legion_soldier(m, kind, r=7.0):
    """A Legion soldier: greatcoat with its skirts flaring behind, webbing and pouches, pack and
    blanket roll (raiders go without, in darker coats with a bandolier), arms on his weapon, a
    steel helmet over a rebreather mask and goggles. Sergeants: a red sash and a brass crest."""
    raider = kind.startswith("raider")
    leader = kind in ("sergeant", "raider_sgt", "mortar_sgt")
    coat = "coat_raider" if raider else "coat"
    # the greatcoat's skirts behind him, and the body in its coat
    skirt = [(0, -0.72), (-0.9, -0.85), (-1.3, -0.4), (-1.35, 0.4), (-0.9, 0.85), (0, 0.72)]
    if not PRONE:  # (lying down, the coat tails go along his legs instead)
        m.prism_xy([(x * r, y * r) for x, y in skirt], 19.0, 26.0, "coat_dark" if not raider else "coat_raider", inset=0.6)
    tc = (0.0, 0.0, 30.0, 0.66 * r, (0.78 if PRONE else 0.9) * r, 7.0)
    m.ellipsoid(tc[:3], tc[3:], coat)
    surf = lambda x, y: _surf(*tc, x, y)
    # what he carries on his back
    if kind == "hw_loader":
        m.box((-1.45 * r, -0.55 * r, 27.0), (-0.7 * r, 0.55 * r, 36.0), "crate", chamfer=0.5)
        for k in range(3):
            x = -1.35 * r + k * 0.22 * r
            m.box((x, -0.4 * r, 36.0), (x + 0.14 * r, 0.4 * r, 36.5), "cell_dim")
    elif kind == "hw_gunner":
        m.box((-1.3 * r, -0.5 * r, 27.0), (-0.7 * r, 0.5 * r, 36.0), "olive", chamfer=0.6)
        m.cyl((-r, 0, 36.0), (-r, 0, 36.6), 0.15 * r, "glow")
    elif kind == "mortar_gunner" and VARIANT is None:
        # the mortar's base plate slung on his back, tilted, over a small pack
        m.box((-1.1 * r, -0.4 * r, 27.0), (-0.65 * r, 0.4 * r, 33.0), "pack", chamfer=0.6)
        with (m.group((-1.0 * r, 0.0, 29.5), ry=90) if PRONE else m.group((-1.05 * r, 0.0, 33.5), ry=-35)):  # lying: flat on his back
            m.cyl((0.0, 0.0, -0.6), (0.0, 0.0, 0.6), 0.62 * r, "gun_parkerized")
            for k in (-1, 0, 1):  # the ribs under the plate
                m.box((-0.55 * r, k * 0.25 * r - 0.3, 0.5), (0.55 * r, k * 0.25 * r + 0.3, 1.1), "gunmetal")
    elif not raider:
        m.box((-1.25 * r, -0.45 * r, 27.0), (-0.65 * r, 0.45 * r, 35.5), "pack", chamfer=0.7)
        if not PRONE:
            m.capsule((-1.3 * r, -0.62 * r, 36.6), (-1.3 * r, 0.62 * r, 36.6), 0.24 * r, "blanket")
    # webbing: shoulder straps and pouches on the belt
    for s in (-1, 1):
        _strap(m, [(-0.45 * r, s * 0.55 * r), (0.0, s * 0.56 * r), (0.4 * r, s * 0.52 * r)], 0.45, "leather", surf, 0.0)
    for k in range(3):
        y = -0.55 * r + k * 0.5 * r
        x = 0.42 * r
        zt = surf(x - 1.0, y)
        m.box((x - 1.0, y - 0.85, zt - 2.0), (x + 1.0, y + 0.85, zt + 0.3), "leather_dark", chamfer=0.3)
    if raider:
        _strap(m, [(-0.45 * r, -0.7 * r), (0.0, 0.0), (0.45 * r, 0.7 * r)], 0.75, "leather", surf, 0.0)
        for k in range(4):
            t = (k + 0.5) / 4.0
            x, y = -0.45 * r + 0.9 * r * t, -0.7 * r + 1.4 * r * t
            m.ellipsoid((x, y, surf(x, y) + 0.6), (0.5, 0.5, 0.5), "brass")
    if leader and not raider:
        _strap(m, [(-0.5 * r, 0.65 * r), (0.0, 0.0), (0.4 * r, -0.7 * r)], 0.8, "sash", surf, 0.1)
    # arms: sleeves and gloved hands on the weapon
    _mark(m, "arms")
    rear, fore = (0.25 * r, 0.38 * r), (0.95 * r, 0.32 * r)
    hz = 32.5
    if kind == "lancer":
        rear, fore, hz = (0.2 * r, -0.25 * r), (0.7 * r, -0.4 * r), 36.0
    elif raider:
        fore = (0.35 * r, -0.7 * r)
    elif VARIANT == "set":
        rear, fore = _deployed_hands(r)
    hzs = (hz, hz)
    if kind == "hw_gunner" and VARIANT is None and CARRY:
        (rx_, ry_, rz_), (fx_, fy_, fz_) = _carry(r, "legion")[3]
        rear, fore, hzs = (rx_, ry_), (fx_, fy_), (rz_, fz_)
    m.hands = (rear, fore)
    for (sx, sy), (hx, hy), hz in (((0.0, 0.6 * r), rear, hzs[0]), ((0.0, -0.6 * r), fore, hzs[1])):
        m.capsule((sx, sy, 34.5), (hx, hy, hz), 0.18 * r, "coat_light" if not raider else "coat_raider")
        m.ellipsoid((hx, hy, hz), (0.19 * r, 0.19 * r, 0.17 * r), "leather_dark")
    # the weapon
    _mark(m, "weapon")
    if kind == "hw_gunner":
        if VARIANT is None and CARRY:
            _carried_gun(m, kind, r, "legion")
        elif VARIANT != "set":
            _heavy_gun(m, r + 19.0, 5.5, 2.0, 33.0, laser=True, belt=False)
    elif kind == "mortar_gunner":
        if VARIANT is None and CARRY:
            # the tube over his right shoulder, its folded bipod alongside (set up, it's a picture of its own)
            y, z, x0 = 0.72 * r, 37.6, -0.95 * r
            m.cyl((x0, y, z), (x0 + 24.0, y, z), 1.35, "gun_steel")
            m.cyl((x0 - 1.0, y, z), (x0, y, z), 1.6, "gunmetal")  # the breech cap
            m.cyl((x0 + 23.0, y, z), (x0 + 24.5, y, z), 1.65, "gunmetal")  # the muzzle ring
            for k in (6.0, 13.0):
                m.cyl((x0 + k, y, z), (x0 + k + 0.8, y, z), 1.6, "gun_parkerized")  # bands
            for dy in (-0.5, 0.5):  # the folded bipod
                m.capsule((x0 + 4.0, y + 1.9 + dy, z - 0.6), (x0 + 17.0, y + 1.9 + dy, z - 0.6), 0.35, "gunmetal")
    elif raider:
        # ripper gun: short and stubby, a folding stock, a drum magazine under it
        y = 0.3 * r + 1.3
        m.box((-0.1 * r, y - 0.35, 32.0), (0.3 * r, y + 0.35, 32.8), "gun_steel")
        _receiver(m, 0.3 * r, 0.95 * r, y, 32.5, 2.2, 1.9)
        _barrel(m, 0.95 * r, 1.1 * r + 3.0, y, 32.6, 0.55)
        m.cyl((0.62 * r, y + 2.2, 31.0), (0.62 * r, y + 2.2, 33.0), 1.7, "gun_parkerized")
    elif kind == "lancer":
        y = -0.62 * r + 2.0
        m.cyl((-1.1 * r, y, 37.5), (1.3 * r, y, 37.5), 1.8, "olive")
        for x in (-0.9 * r, 0.9 * r):  # reinforcing bands
            m.cyl((x, y, 37.5), (x + 0.8, y, 37.5), 2.0, "gun_parkerized")
        m.box((0.05 * r, y - 3.0, 36.8), (0.05 * r + 2.0, y - 1.4, 38.6), "gunmetal")  # the sight
        m.box((0.3 * r, y + 1.4, 36.0), (0.3 * r + 1.4, y + 2.6, 37.4), "gunmetal")    # grip
        m.frustum((1.3 * r, y, 37.5), (1.3 * r + 4.0, y, 37.5), 2.3, 0.9, "warhead", sides=12)
        m.cyl((1.3 * r + 4.0, y, 37.5), (1.3 * r + 5.2, y, 37.5), 0.5, "gun_steel")
    elif kind == "gunner":
        y = 0.2 * r + 1.6
        # heavy stubber: a long receiver, a ribbed barrel jacket, a box magazine on the side
        m.box((-0.15 * r, y - 0.9, 31.9), (0.2 * r, y + 0.9, 33.2), "gunmetal", chamfer=0.3)
        _receiver(m, 0.2 * r, 0.95 * r, y, 32.6, 2.6, 2.2)
        m.cyl((0.95 * r, y, 32.6), (r + 6.0, y, 32.6), 1.0, "jacket")
        _barrel(m, r + 6.0, r + 10.5, y, 32.6, 0.55)
        m.box((0.4 * r, y + 1.3, 31.0), (0.4 * r + 3.0, y + 4.4, 33.4), "gun_parkerized", chamfer=0.3)
    else:
        # lumen rifle: wooden stock, dark barrel, a glowing power cell
        y = 0.28 * r + 1.2
        m.convex([(-0.25 * r, y - 0.8, 31.6), (-0.25 * r, y + 0.8, 31.6), (-0.25 * r, y - 0.8, 33.2), (-0.25 * r, y + 0.8, 33.2),
                  (0.35 * r, y - 0.55, 32.0), (0.35 * r, y + 0.55, 32.0), (0.35 * r, y - 0.55, 33.3), (0.35 * r, y + 0.55, 33.3)], "rifle_wood")
        _receiver(m, 0.35 * r, 0.85 * r, y, 32.7, 1.5, 1.5)
        m.box((0.85 * r, y - 0.8, 32.0), (1.3 * r, y + 0.8, 33.2), "rifle_wood", chamfer=0.3)  # handguard
        _barrel(m, 1.3 * r, 1.4 * r + 4.5, y, 32.7, 0.42)
        m.box((0.5 * r, y + 0.75, 32.1), (0.5 * r + 1.8, y + 1.9, 33.1), "cell_dim")  # the power cell, glowing dully
    _mark(m, "after")
    # the helmet: a steel dome with a brim, over the rebreather and goggles; the hose to the pack
    hx, hr = 0.15 * r, 0.4 * r
    m.ellipsoid((hx, 0, 39.4), (1.1 * hr, 1.1 * hr, 0.45), "helmet_dark")
    m.ellipsoid((hx, 0, 39.6), (0.88 * hr, 0.88 * hr, 2.7), "helmet")
    m.capsule((hx - 0.75 * hr, 0, 42.1), (hx + 0.5 * hr, 0, 42.1), 0.32, "helmet")
    m.cyl((hx + 0.6 * hr, 0, 38.2), (hx + 1.3 * hr, 0, 37.9), 0.44 * hr, "rubber")
    m.cyl((hx + 1.3 * hr, 0, 37.9), (hx + 1.45 * hr, 0, 37.85), 0.24 * hr, "soot")
    for s in (-1, 1):
        m.ellipsoid((hx + 0.72 * hr, s * 0.45 * hr, 39.2), (0.22 * hr, 0.22 * hr, 0.2 * hr), "lens")
    if not raider:
        m.capsule((hx + 1.0 * hr, 0.3 * hr, 37.6), (-0.7 * r, 0.35 * r, 35.0), 0.32, "rubber")
    if leader:
        m.capsule((hx - 0.8 * hr, 0, 42.6), (hx + 0.6 * hr, 0, 42.6), 0.55, "brass")


def sworn_soldier(m, kind, r=10.0):
    """A Sworn warrior in heavy plate: a breastplate over a dark undersuit, two overlapping
    shoulder plates hugging each shoulder (the broken chain painted small on the left), jointed
    arms with elbow cops and gauntlets, the armour's power plant on his back (fuel tanks for the
    Pyre Warden), and a close helmet with a beaked visor and a narrow glowing slit. Leaders: a
    cape and a red horsehair crest."""
    b = 1.2 if kind == "bastion" else 1.0
    leader = kind in ("champion", "blade_champion")
    bladed = kind in ("oathblade", "blade_champion")
    loader = kind == "hw_loader_s"
    if leader:
        cape = [(-2, -0.78 * r), (-1.5 * r, -0.7 * r), (-1.9 * r, -0.2 * r), (-1.95 * r, 0.25 * r), (-1.5 * r, 0.7 * r), (-2, 0.78 * r)]
        m.prism_xy([(x - 0.35, y * 1.03) for x, y in cape], 24.0, 26.5, "trim_metal", inset=0.2)
        m.prism_xy(cape, 24.0, 27.5, "cape", inset=0.8)
    # on his back
    if kind == "pyre_warden":
        for s in (-1, 1):
            m.capsule((-1.2 * r, s * 0.36 * r, 36.0), (-0.65 * r, s * 0.36 * r, 36.0), 0.3 * r, "tank_brass")
            m.cyl((-1.05 * r, s * 0.36 * r, 36.0), (-0.95 * r, s * 0.36 * r, 36.0), 0.32 * r, "leather_dark")
        m.capsule((-0.7 * r, 0.0, 38.0), (0.3 * r, 0.45 * r, 35.0), 0.9, "rubber")
    else:
        pack = [(-0.35 * r, -0.55 * r), (-0.95 * r, -0.5 * r), (-1.05 * r, 0.0), (-0.95 * r, 0.5 * r), (-0.35 * r, 0.55 * r)]
        m.prism_xy(pack, 30.0, 40.5, "pack_metal", inset=1.2)
        for k in range(3):  # cooling fins
            x = -(0.5 + k * 0.14) * r
            m.box((x - 0.3, -0.32 * r, 40.2), (x + 0.3, 0.32 * r, 40.9), "steel")
        for s in (-1, 1):
            ex, ey = -0.92 * r, s * 0.32 * r
            m.cyl((ex, ey, 37.0), (ex, ey, 42.5), 0.13 * r, "steel")
            m.cyl((ex, ey, 42.5), (ex, ey, 42.7), 0.08 * r, "vent_dim")
        if loader:
            m.box((-1.2 * r, -0.42 * r, 40.5), (-0.72 * r, 0.42 * r, 44.0), "crate", chamfer=0.5)
            m.capsule((-0.8 * r, -0.2 * r, 43.0), (0.1 * r, 0.5 * r, 37.0), 0.6, "belt_brass")
    # the undersuit, then the breastplate (swelling either side of a ridge down the middle)
    m.ellipsoid((0.0, 0.0, 32.0), (0.55 * r * b, 0.74 * r * b, 7.0), "bodysuit")
    m.ellipsoid((0.0, 0.0, 33.0), (0.6 * r * b, 0.77 * r * b, 7.8), "plate")  # front and back plates
    for sy in (-1, 1):
        m.ellipsoid((0.16 * r, sy * 0.26 * r * b, 34.0), (0.36 * r * b, 0.3 * r * b, 6.4), "plate")
    m.capsule((-0.25 * r, 0.0, 40.0), (0.42 * r * b, 0.0, 38.4), 0.5, "plate_light")
    if kind == "bastion":
        for k in range(2):  # extra plates over the chest
            m.ellipsoid((0.28 * r, 0.0, 37.5 + k), (0.26 * r, (0.5 - 0.12 * k) * r, 3.2), "plate")
    m.cyl((0.08 * r, 0.0, 38.5), (0.08 * r, 0.0, 41.8), 0.3 * r, "steel")  # gorget
    # arms: upper arm, elbow cop, forearm, gauntlet on the weapon
    _mark(m, "arms")
    rear_hand, rear_elbow = (0.3 * r, 0.3 * r), (0.12 * r, 0.78 * r * b)
    if bladed:
        fore_hand, fore_elbow = (0.25 * r, -0.75 * r), (-0.05 * r, -0.85 * r * b)
    else:
        fore_hand, fore_elbow = (0.85 * r, 0.2 * r), (0.45 * r, -0.62 * r * b)
    if VARIANT == "set":
        rear_hand, fore_hand = _deployed_hands(r)
        rear_elbow, fore_elbow = (0.25 * r, 0.75 * r), (0.35 * r, -0.7 * r)
    hzs = (35.0, 35.0)
    if kind == "hw_gunner_s" and VARIANT is None and CARRY:
        (rx_, ry_, rz_), (fx_, fy_, fz_) = _carry(r, "sworn")[3]
        rear_hand, fore_hand, hzs = (rx_, ry_), (fx_, fy_), (rz_, fz_)
        rear_elbow, fore_elbow = (0.3 * r, 0.95 * r), (0.55 * r, -0.4 * r)
    m.hands = (rear_hand, fore_hand)
    for sy, (ex, ey), (hx, hy), hz in ((0.6, rear_elbow, rear_hand, hzs[0]), (-0.6, fore_elbow, fore_hand, hzs[1])):
        sh = (0.0, sy * r * b, 38.0)
        el = (ex, ey, 35.5)
        m.capsule(sh, el, 0.17 * r * b, "armour")
        m.ellipsoid(el, (0.16 * r * b, 0.16 * r * b, 0.15 * r * b), "steel")
        m.capsule(el, (hx, hy, hz), 0.15 * r * b, "armour")
        m.ellipsoid((hx, hy, hz), (0.17 * r * b, 0.15 * r * b, 0.14 * r * b), "gauntlet")
    # the weapon
    _mark(m, "weapon")
    z = 35.0
    if kind == "hw_gunner_s":
        if VARIANT is None and CARRY:
            _carried_gun(m, kind, r, "sworn")
        elif VARIANT != "set":
            _heavy_gun(m, r + 21.0, 7.0, 2.0, 34.0, laser=False, belt=True)
    elif kind == "pyre_warden":
        # the flame projector: a fat fuel body, a hose in, a heat-shrouded nozzle
        m.cyl((0.1 * r, 3.6, z - 0.4), (0.9 * r, 3.6, z - 0.4), 2.6, "gunmetal")
        _receiver(m, 0.9 * r, r + 4.0, 3.6, z, 3.2, 2.6)
        m.cyl((r + 4.0, 3.6, z), (r + 9.5, 3.6, z), 1.3, "jacket")
        m.cyl((r + 9.5, 3.6, z), (r + 11.0, 3.6, z), 1.7, "gun_steel")
    elif kind == "bastion":
        for k in range(3):
            y = 0.6 + k * 2.4
            m.cyl((0.6 * r, y, z), (1.3 * r + 11.0, y, z), 0.8, "gun_steel")
        m.cyl((0.05 * r, 3.0, z), (0.8 * r, 3.0, z), 4.0, "gunmetal")  # the motor housing
        for x in (r + 4.0, r + 10.5):  # barrel clamps
            m.cyl((x, 3.0, z), (x + 1.0, 3.0, z), 3.6, "gunmetal")
        m.cyl((0.4 * r, 9.5, z - 3.0), (0.4 * r, 9.5, z + 1.0), 0.28 * r, "gun_parkerized")
    elif bladed or loader:
        # a heavy pistol
        _receiver(m, 0.35 * r, 0.9 * r, 3.6, z, 2.2, 2.2)
        _barrel(m, 0.9 * r, 1.0 * r + 2.0, 3.6, z + 0.2, 0.55, brake=False)
    elif kind == "cannoneer":
        # rotary cannon: a cluster of barrels in clamps, the housing at the back
        for k in range(3):
            y = 1.8 + k * 1.8
            m.cyl((0.6 * r, y, z), (1.4 * r + 8.0, y, z), 0.6, "gun_steel")
        m.cyl((0.1 * r, 3.6, z), (0.75 * r, 3.6, z), 3.4, "gunmetal")
        for x in (r + 2.0, 1.4 * r + 6.6):
            m.cyl((x, 3.6, z), (x + 1.2, 3.6, z), 2.9, "gunmetal")
    elif kind == "breacher":
        # the breaching gun: a heavy receiver, field coils round the barrel glowing faintly
        _receiver(m, 0.2 * r, 0.75 * r, 3.3, z, 4.0, 3.2)
        m.cyl((0.75 * r, 3.3, z), (1.2 * r + 7.0, 3.3, z), 1.2, "gun_steel")
        for k in range(4):
            x = 0.85 * r + k * 2.8
            m.cyl((x, 3.3, z), (x + 1.0, 3.3, z), 2.2, "gunmetal")
            m.cyl((x + 1.0, 3.3, z), (x + 1.5, 3.3, z), 1.9, "coil_dim")
        m.cyl((1.2 * r + 6.0, 3.3, z), (1.2 * r + 7.6, 3.3, z), 1.8, "gun_steel")
    else:
        # mass-reactive carbine: a chunky receiver, a curved box magazine, a short slotted barrel
        _receiver(m, 0.15 * r, 0.95 * r, 3.2, z, 3.2, 3.0)
        m.box((0.45 * r, 4.8, z - 2.6), (0.45 * r + 2.6, 7.4, z + 0.6), "gun_parkerized", chamfer=0.4)
        m.box((0.95 * r, 2.0, z - 1.2), (r + 4.0, 4.4, z + 1.0), "gunmetal", chamfer=0.4)  # barrel shroud
        _barrel(m, r + 4.0, r + 8.0, 3.2, z, 0.7)
        m.cyl((0.95 * r, 3.2, z), (0.95 * r + 0.5, 3.2, z), 1.65, "trim_metal")  # one bronze band
    _mark(m, "after")
    # shoulder plates: two overlapping domed plates on each shoulder, longer front to back than
    # side to side, close to the body; a dark steel edge, the broken chain painted small on the left
    for s in (-1, 1):
        for k in (1, 0):
            c = (-0.04 * r, s * (0.6 + 0.1 * k) * r * b, 40.6 - 1.6 * k)
            rad = ((0.31 - 0.04 * k) * r * b, 0.21 * r * b, 0.15 * r)
            m.ellipsoid((c[0], c[1] + s * 0.35, c[2] - 0.6), (rad[0] + 0.5, rad[1] + 0.7, rad[2]), "steel")  # the dark edge
            m.ellipsoid(c, rad, "plate" if k == 0 else "plate_dark")
        if s < 0:
            with m.group((-0.04 * r, s * 0.6 * r * b, 40.6 + 0.15 * r - 0.25)):
                m.emblem(0.09 * r, "chain_dull", thick=0.4)
    # the helmet: a close helm with a beaked visor, a narrow slit glowing faintly, a ridge or a crest
    hx = 0.1 * r
    hr = (0.27 if kind == "bastion" else 0.31) * r
    hz = 45.0
    m.ellipsoid((hx, 0, hz), (1.08 * hr, 0.88 * hr, 0.85 * hr), "helm")
    m.convex([(hx + 0.5 * hr, -0.62 * hr, hz - 2.6), (hx + 0.5 * hr, 0.62 * hr, hz - 2.6), (hx + 1.25 * hr, -0.25 * hr, hz - 2.6),
              (hx + 1.25 * hr, 0.25 * hr, hz - 2.6), (hx + 0.5 * hr, -0.62 * hr, hz + 2.3), (hx + 0.5 * hr, 0.62 * hr, hz + 2.3),
              (hx + 1.15 * hr, -0.22 * hr, hz + 1.2), (hx + 1.15 * hr, 0.22 * hr, hz + 1.2)], "armour_dark")  # the visor's beak
    m.box((hx + 0.7 * hr, -0.5 * hr, hz + 1.2), (hx + 0.84 * hr, 0.5 * hr, hz + 2.15), "visor")
    if leader:
        m.capsule((hx - 0.1 * hr, 0, hz + 0.85 * hr), (hx - 1.8 * hr, 0, hz + 0.25 * hr), 1.0, "plume")
    else:
        m.capsule((hx - 0.75 * hr, 0, hz + 0.75 * hr), (hx + 0.35 * hr, 0, hz + 0.85 * hr), 0.4, "steel")


# ---------------------------------------------------------------- the reworked Sworn (trial: the Brother)
# Built from shells (rounded, tapering plates) rather than balls and tubes. The torso, helmet and
# pack are made once in the standing man's frame and tipped forward for the lying-down picture;
# the arms are posed for each, and the lying man's legs are made here too.

def _sworn_helm(m):
    """A close helm on a laminated neck, its origin at the base of the neck, facing +x."""
    m.shell((0, 0, -1.6), (0, 0, 2.2), (3.6, 3.5), (3.0, 2.9), "bodysuit", up=(1, 0, 0), p=2)
    for k in range(2):  # the neck guard's lames, flaring out behind
        m.shell((-2.5 - 0.7 * k, 0, 2.6 - 1.2 * k), (0.8, 0, 2.6 - 1.2 * k), (2.5 + 0.4 * k, 0.9), (2.9 + 0.3 * k, 0.9), "plate_dark", p=2, ends=2)
    m.shell((-3.3, 0, 5.0), (3.0, 0, 5.0), (2.6, 2.7), (2.1, 2.3), "plate", p=2, ends=3)          # the skull
    m.shell((-0.2, 0, 4.0), (4.0, 0, 3.6), (2.65, 2.3), (1.25, 1.5), "armour_dark", p=3, ends=4)  # the beaked visor
    m.shell((-3.0, 0, 7.0), (2.0, 0, 7.05), (0.42, 0.8), (0.3, 0.6), "gauntlet", p=2, ends=4)     # the ridge
    m.box((2.9, -1.15, 4.6), (3.2, 1.15, 6.0), "visor")                                      # the eye slit
    m.shell((0.6, 0, 5.9), (2.9, 0, 5.8), (2.35, 0.9), (1.75, 0.7), "plate", p=3, ends=5)            # the brow over it
    for s in (-1, 1):
        m.cyl((-0.4, s * 2.35, 4.7), (-0.4, s * 2.85, 4.7), 0.75, "gauntlet")                     # the visor's hinges


def _sworn_pack(m):
    """The power plant on his back: a shouldered casing, a ribbed radiator down its outer face,
    and an exhaust stack at each side."""
    m.shell((-6.6, 0, 26.6), (-6.6, 0, 40.0), (3.6, 2.6), (4.6, 3.0), "pack_metal", up=(-1, 0, 0), p=5, ends=8)
    m.shell((-9.0, 0, 28.2), (-9.0, 0, 38.0), (1.9, 0.9), (2.3, 0.9), "armour_dark", up=(-1, 0, 0), p=6, ends=10)
    for k in range(6):
        z = 29.4 + k * 1.45
        m.capsule((-9.9, -1.5, z), (-9.9, 1.5, z), 0.34, "steel")
    m.shell((-8.6, 0, 39.9), (-4.6, 0, 39.9), (2.3, 0.9), (2.8, 0.9), "plate_dark", p=4)  # the red cover on top
    for s in (-1, 1):
        m.shell((-7.0, s * 4.6, 30.0), (-7.0, s * 4.6, 41.2), (1.25, 1.25), (1.45, 1.45), "gauntlet", up=(-1, 0, 0), p=2, ends=10)
        m.cyl((-7.0, s * 4.6, 41.0), (-7.0, s * 4.6, 41.5), 0.85, "vent_dim")
        for z in (33.0, 37.5):
            m.cyl((-7.0, s * 4.6, z), (-7.0, s * 4.6, z + 0.7), 1.65, "steel")


def _sworn_torso(m):
    """The breast and back plates over a dark undersuit, waist lames and the fauld at his hips."""
    m.shell((0, 0, 20.5), (0, 0, 34), (5.0, 3.6), (5.6, 3.8), "bodysuit", up=(1, 0, 0), p=2)
    for k in range(3):  # waist lames, each tucked under the one above
        z = 24.4 + 1.9 * k
        m.shell((0, 0, z), (0, 0, z + 2.5), (5.3 + 0.12 * k, 4.0), (5.0 + 0.12 * k, 3.7), "plate_dark", up=(1, 0, 0), p=3, ends=8)
    m.shell((0, 0, 20.0), (0, 0, 25.0), (6.7, 4.9), (5.4, 4.0), "plate", up=(1, 0, 0), p=3, ends=8)
    m.shell((0, 0, 24.5), (0, 0, 25.9), (5.75, 4.35), (5.75, 4.35), "leather_dark", up=(1, 0, 0), p=3, ends=8)  # belt
    m.shell((0, 0, 29.4), (0, 0, 40.6), (5.5, 4.3), (7.1, 4.7), "plate", up=(1, 0, 0), p=3, ends=5)
    for s in (-1, 1):  # the breastplate's two halves, and the shoulder blades' plates
        m.shell((2.6, s * 2.6, 31.0), (2.2, s * 3.0, 40.0), (2.5, 2.6), (2.9, 2.8), "plate", up=(1, 0, 0), p=3, ends=4)
        m.shell((-3.0, s * 4.3, 31.5), (-2.8, s * 4.9, 40.4), (1.6, 1.9), (2.4, 2.4), "plate", up=(-1, 0, 0), p=3, ends=5)
    for k in range(2):  # the gorget, in two rings
        m.shell((0.2, 0, 38.6 + k), (0.2, 0, 41.0 + 0.9 * k), (4.9 - 0.9 * k, 4.4 - 0.8 * k), (4.4 - 0.9 * k, 4.0 - 0.8 * k), "plate_dark", up=(1, 0, 0), p=2, ends=8)


def _sworn_pauldron(m, s):
    """Three lames over a shoulder, the top one the widest, each with a dark steel lower edge."""
    for k, (y, z, l, w, tilt) in enumerate(((9.3, 37.0, 2.6, 1.3, 50), (8.25, 38.6, 3.0, 1.35, 34), (6.7, 39.9, 3.4, 1.75, 16))):
        with m.group((-0.3, s * y, z), rx=-s * tilt):
            m.shell((-l - 0.35, s * 0.35, -0.35), (l + 0.35, s * 0.35, -0.35), (w + 0.15, 1.1), (w + 0.15, 1.1), "steel", p=3, ends=3)
            m.shell((-l, 0, 0), (l, 0, 0), (w, 1.3), (w, 1.3), ("plate_dark", "plate", "plate")[k], p=3, ends=3)
    if s < 0:
        with m.group((-0.3, -6.75, 41.2), rx=14):
            m.emblem(1.0, "chain_dull", thick=0.4)


def _sworn_arm(m, sh, el, hand, grip=(1, 0, 0)):
    """An armoured arm: a dark sleeve showing at the joints, plates on upper arm and forearm, an
    elbow cop, and a gauntlet with its fingers closed along `grip`."""
    sh, el, hand = (tuple(float(v) for v in p) for p in (sh, el, hand))
    at = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    m.capsule(sh, el, 1.35, "bodysuit")
    m.capsule(el, hand, 1.2, "bodysuit")
    m.shell(at(sh, el, 0.05), at(sh, el, 0.84), (1.85, 1.85), (1.6, 1.6), "plate", p=2, ends=6)
    m.shell(at(el, hand, 0.14), at(el, hand, 0.8), (1.95, 1.85), (1.35, 1.3), "plate", p=3, ends=6)
    m.shell(at(el, hand, 0.68), at(el, hand, 0.84), (1.65, 1.55), (1.75, 1.65), "gauntlet", p=2, ends=8)  # the cuff
    m.ellipsoid((el[0], el[1], el[2] + 0.3), (1.65, 1.65, 1.6), "steel")
    g = [c * 1.35 for c in grip]
    m.shell(tuple(hand[i] - g[i] for i in range(3)), tuple(hand[i] + g[i] for i in range(3)), (1.35, 1.3), (1.2, 1.2), "gauntlet", p=3, ends=4)


def _sworn_carbine(m, x, y, z):
    """The mass-reactive carbine, its butt at x: padded stock, slab-sided receiver with a sight
    rail, box magazine, vented shroud and a short ported barrel."""
    m.shell((x - 2.6, y, z - 0.3), (x + 1.4, y, z), (0.95, 1.5), (0.8, 1.1), "furniture", p=4)
    m.box((x - 3.1, y - 1.05, z - 1.6), (x - 2.4, y + 1.05, z + 1.1), "rubber", chamfer=0.25)
    m.box((x + 0.8, y - 1.35, z - 1.5), (x + 8.6, y + 1.35, z + 1.4), "gunmetal", chamfer=0.55)
    m.box((x + 1.4, y - 0.4, z + 1.3), (x + 8.2, y + 0.4, z + 1.9), "gun_steel")
    for k in range(5):  # the rail's teeth
        m.box((x + 1.8 + 1.3 * k, y - 0.55, z + 1.6), (x + 2.4 + 1.3 * k, y + 0.55, z + 2.1), "gun_parkerized")
    m.box((x + 2.4, y - 0.75, z + 1.9), (x + 4.8, y + 0.75, z + 3.1), "gun_steel", chamfer=0.3)  # the sight
    m.cyl((x + 4.8, y, z + 2.5), (x + 4.95, y, z + 2.5), 0.45, "visor")
    with m.group((x + 5.6, y + 1.2, z - 0.4), rz=-10):  # the magazine
        m.box((-1.2, 0, -1.8), (1.2, 2.7, 0.7), "gun_parkerized", chamfer=0.35)
        m.box((-1.35, 2.2, -1.9), (1.35, 2.9, 0.8), "gun_steel", chamfer=0.2)
    m.box((x + 8.4, y - 1.15, z - 1.2), (x + 13.0, y + 1.15, z + 1.15), "gunmetal", chamfer=0.45)
    for k in range(3):  # cooling slots
        m.box((x + 9.2 + 1.2 * k, y - 0.6, z + 1.0), (x + 9.7 + 1.2 * k, y + 0.6, z + 1.22), "soot")
    m.cyl((x + 8.3, y, z), (x + 8.9, y, z), 1.6, "trim_metal")  # one bronze band
    _barrel(m, x + 13.0, x + 16.5, y, z, 0.75)


def sworn_brother(m, r=10.0):
    """A Sworn Brother on his feet, his carbine across to his right."""
    _sworn_pack(m)
    _sworn_torso(m)
    for s in (-1, 1):
        _sworn_pauldron(m, s)
    _sworn_arm(m, (0.4, 7.4, 37.5), (2.6, 8.2, 32.8), (5.6, 3.4, 33.6))
    _sworn_arm(m, (0.6, -7.4, 37.5), (6.2, -5.6, 33.4), (11.2, 1.6, 33.6), grip=(0.8, 0.6, 0))
    _sworn_carbine(m, 1.5, 3.2, 35.0)
    with m.group((0.6, 0, 40.6)):
        _sworn_helm(m)


def _sworn_leg(m, hip, knee, ankle, toe):
    """A lying man's leg from behind: cuisse, the soft back of the knee, a greave swelling at the
    calf, and a sabaton lying on its side."""
    at = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    m.capsule(hip, knee, 2.1, "bodysuit")
    m.capsule(knee, ankle, 1.5, "bodysuit")
    m.shell(at(hip, knee, -0.05), at(hip, knee, 0.8), (3.1, 3.0), (2.45, 2.4), "plate", p=3, ends=6)
    m.shell((knee[0], knee[1], knee[2] - 1.6), (knee[0] - 0.01, knee[1], knee[2] + 0.6), (1.9, 2.0), (1.9, 2.0), "steel", up=(1, 0, 0), p=3)  # knee plate, under him
    m.shell(at(knee, ankle, 0.16), at(knee, ankle, 0.62), (2.2, 2.2), (2.6, 2.6), "plate", p=2, ends=5)
    m.shell(at(knee, ankle, 0.5), at(knee, ankle, 0.98), (2.5, 2.4), (1.6, 1.6), "plate", p=2, ends=6)
    a, b = at(knee, ankle, 0.22), at(knee, ankle, 0.8)
    m.shell((a[0], a[1], a[2] + 2.1), (b[0], b[1], b[2] + 1.7), (0.35, 0.5), (0.3, 0.5), "steel", p=2)  # the greave's closing seam
    m.shell(at(ankle, toe, -0.25), at(ankle, toe, 0.62), (1.75, 1.9), (1.65, 1.5), "plate_dark", p=3, ends=4)
    m.shell(at(ankle, toe, 0.5), at(ankle, toe, 1.0), (1.6, 1.4), (1.2, 1.0), "gauntlet", p=3, ends=3)


def sworn_brother_prone(m, r=10.0):
    """A Sworn Brother lying down to shoot: propped on his elbows behind the carbine, one leg
    straight back and the other drawn up a little, feet turned out."""
    hip_x, hip_z = -7.0, 5.6
    _sworn_leg(m, (hip_x - 2.0, -3.1, 5.0), (hip_x - 12.6, -4.8, 3.4), (hip_x - 22.0, -5.8, 2.8), (hip_x - 25.3, -8.3, 1.9))
    _sworn_leg(m, (hip_x - 1.8, 3.2, 5.0), (hip_x - 10.8, 7.4, 3.4), (hip_x - 20.0, 6.7, 2.8), (hip_x - 23.0, 9.5, 1.9))
    with m.group((hip_x, 0, hip_z), ry=82):  # chest a little off the ground
        with m.group((0, 0, -23.0)):
            _sworn_pack(m)
            _sworn_torso(m)
    sx = hip_x + 15.0
    for s in (-1, 1):  # the shoulders reach forward with the arms, so their plates stand up again
        with m.group((sx, s * 0.3, 8.2), ry=38):
            with m.group((0, 0, -38.0)):
                _sworn_pauldron(m, s)
    wx, wz = 17.0, 6.0
    _sworn_arm(m, (sx + 0.6, 7.2, 7.4), (sx + 6.6, 9.3, 2.6), (wx + 4.0, 3.9, wz - 1.4))
    _sworn_arm(m, (sx + 0.6, -7.2, 7.4), (sx + 8.4, -6.0, 2.6), (wx + 9.4, 2.0, wz - 1.4), grip=(0.8, 0.6, 0))
    _sworn_carbine(m, wx, 3.2, wz)
    with m.group((sx + 2.4, 0.5, 8.6), ry=24, rz=4):  # head up, cheek towards the stock
        _sworn_helm(m)


REWORKED = {"brother": (sworn_brother, sworn_brother_prone)}


# kind: (faction, radius)
SOLDIERS = {
    "conscript": ("legion", 7.0), "gunner": ("legion", 7.0), "sergeant": ("legion", 7.0), "lancer": ("legion", 7.0),
    "raider": ("legion", 7.0), "raider_sgt": ("legion", 7.0), "hw_gunner": ("legion", 7.0), "hw_loader": ("legion", 7.0),
    "mortar_gunner": ("legion", 7.0), "mortar_loader": ("legion", 7.0), "mortar_sgt": ("legion", 7.0),
    "brother": ("sworn", 10.0), "cannoneer": ("sworn", 10.0), "breacher": ("sworn", 10.0), "champion": ("sworn", 10.0),
    "hw_gunner_s": ("sworn", 10.0), "hw_loader_s": ("sworn", 10.0), "pyre_warden": ("sworn", 12.0), "bastion": ("sworn", 12.0),
    "oathblade": ("sworn", 10.0), "blade_champion": ("sworn", 10.0),
}


# A heavy gun set up on its tripod is drawn apart from its gunner: the gunner pulls back
# DEPLOY_BACK x radius and the gun moves DEPLOY_FWD forward (scripts/soldier.gd uses the same).
DEPLOY_BACK = 0.5
DEPLOY_FWD = 1.5
HEAVY = {"hw_gunner": (19.0, 5.5, 33.0, True, False), "hw_gunner_s": (21.0, 7.0, 34.0, False, True)}
VARIANT = None  # None: the man as he carries it; "set": the gunner without it, hands on its grips; "gun": the gun alone
PRONE = False   # building a lying-down picture
CARRY = True    # an unset heavy gun rides on his right shoulder (lying down, it lies in front of him)


def _carry(r, faction):
    """A heavy gun on his shoulder: where it lies (y, z, how far back its butt is) and his hands
    (the right one under its front, the left across his chest on its side)."""
    L, w = HEAVY["hw_gunner" if faction == "legion" else "hw_gunner_s"][:2]
    y = 0.75 * r
    z = (35.0 if faction == "legion" else 42.0) + w / 2
    back = 0.85 * r
    hands = ((0.75 * r, y + 0.2 * w, z - w / 2 - 0.6), (0.95 * r, y - w / 2 - 0.4, z - 1.0))
    return y, z, back, hands


def _carried_gun(m, kind, r, faction):
    L, w, _, laser, belt = HEAVY[kind]
    y, z, back, _ = _carry(r, faction)
    with m.group((-back, y, z)):
        _heavy_gun(m, r + L, w, 0.0, 0.0, laser=laser, belt=belt, carry=True)


def _deployed_hands(r):
    """Where a gunner's hands go on the grips of his set-up gun, in his own frame."""
    gx = DEPLOY_BACK * r + DEPLOY_FWD
    return (gx + 2.0, 2.0 + 2.6), (gx + 3.2, 2.0 - 2.6)


def _mark(m, name):
    """Notes where a part of the model starts (the lying-down pose rebuilds the arms and weapon)."""
    if not hasattr(m, "marks"):
        m.marks = {}
    m.marks[name] = len(m.prims)


# Lying down: the standing body tipped forward onto its front (the pack on his back now on top),
# his hips PRONE_HIP x radius behind his centre; arms and weapon rebuilt flat in front of him.
PRONE_HIP = -0.5
PRONE_REACH = 0.65  # how far ahead of his shoulders a lying man's weapon is pushed (x radius)
PRONE_Z = 5.0      # how high his weapon and hands are off the ground
HIP_HEIGHT = 24.0  # the standing hip height the body tips about
SHOULDER = {"legion": 34.5, "sworn": 38.0}


def prone_shift(faction, r):
    """How far back a lying gunner sits behind his set-up gun (his hands on its grips), against
    where a lying man normally lies: scripts/soldier.gd moves his legs back by the same."""
    (gx, _), _ = _deployed_hands(r)
    reach = SHOULDER[faction] - HIP_HEIGHT + 0.45 * r  # hips to hands
    return (gx - reach) - PRONE_HIP * r


def _prone(m, kind, r, deployed):
    faction = SOLDIERS[kind][0]
    builder = legion_soldier if faction == "legion" else sworn_soldier
    hip = PRONE_HIP * r + (prone_shift(faction, r) if deployed else 0.0)
    # the body, tipped forward about the hips, without its arms and weapon
    n0 = len(m.prims)
    with m.group((hip, 0, 6.5), ry=88):
        with m.group((0, 0, -HIP_HEIGHT)):
            builder(m, kind, r)
    marks = m.marks
    hands = m.hands
    del m.prims[marks["arms"]:marks["after"]]
    sh_x = hip + SHOULDER[faction] - HIP_HEIGHT
    standing_shoulder_x = 0.0
    if deployed:
        rear, fore = _deployed_hands(r)
        dx = 0.0
    else:
        # the weapon, laid flat in front of him with its butt at his shoulder
        dx = sh_x - standing_shoulder_x + PRONE_REACH * r
        n1 = len(m.prims)
        with m.group((dx, 0, PRONE_Z - (33.0 if faction == "legion" else 35.0))):
            m.marks = {}
            builder(m, kind, r)
        keep = m.prims[m.marks["weapon"]:m.marks["after"]]
        del m.prims[n1:]
        m.prims.extend(keep)
        rear, fore = hands
    legion = faction == "legion"
    sleeve = "coat_light" if legion else "armour"
    glove = "leather_dark" if legion else "gauntlet"
    # arms: elbows planted out to the sides and forward, forearms in to the weapon
    for sy, (hx, hy) in ((1.0, rear), (-1.0, fore)):
        hand = (hx + dx, hy, PRONE_Z)
        sh = (sh_x - 0.8, sy * 0.58 * r, PRONE_Z + 3.0)
        ex = max(sh_x + 0.3 * r, (sh_x + hand[0]) / 2.0)
        el = (ex, sy * max(0.92 * r, abs(hy) + 0.45 * r), 2.6)
        m.capsule(sh, el, 0.19 * r, sleeve)
        if not legion:
            m.ellipsoid(el, (0.16 * r, 0.16 * r, 0.15 * r), "steel")  # elbow cop
        m.capsule(el, hand, 0.16 * r, sleeve)
        m.ellipsoid(hand, (0.19 * r, 0.17 * r, 0.15 * r), glove)
    # hips and legs stretched out behind, a little apart, boots heel-up
    leg_len = (2.2 if legion else 2.0) * r
    m.ellipsoid((hip - 0.1 * r, 0.0, 5.5), (0.45 * r, 0.62 * r, 3.6), "coat_dark" if legion else "bodysuit")
    if legion:
        m.box((hip - 0.05 * r - 1.0, -0.62 * r, 6.0), (hip - 0.05 * r + 1.0, 0.62 * r, 9.4), "leather", chamfer=0.4)  # belt
    else:
        m.ellipsoid((hip - 0.05 * r, 0.0, 6.8), (0.42 * r, 0.6 * r, 3.0), "plate_dark")  # tassets
    for sy in (-1.0, 1.0):
        top = (hip - 0.2 * r, sy * 0.27 * r, 5.0)
        knee = (hip - 0.2 * r - leg_len * 0.48, sy * 0.36 * r, 3.6)
        ankle = (hip - 0.2 * r - leg_len * 0.9, sy * 0.43 * r, 3.2)
        if legion:
            m.capsule(top, (top[0] - leg_len * 0.3, top[1] * 1.15, 4.6), 0.3 * r, "coat")  # coat tails over the thighs
            m.capsule(top, knee, 0.25 * r, "coat_dark")
            m.capsule(knee, ankle, 0.21 * r, "coat_dark")
            m.ellipsoid((ankle[0] - 0.1 * r, ankle[1], 3.6), (0.3 * r, 0.21 * r, 0.24 * r), "leather_dark")  # boot heel up
        else:
            m.capsule(top, knee, 0.24 * r, "armour")
            m.ellipsoid((knee[0], knee[1], 4.6), (0.2 * r, 0.18 * r, 0.14 * r), "steel")  # knee plate
            m.capsule(knee, ankle, 0.2 * r, "armour")
            m.capsule((knee[0] - 0.2 * r, knee[1], 5.2), (ankle[0] + 0.2 * r, ankle[1], 5.0), 0.06 * r, "steel")  # greave ridge
            m.ellipsoid((ankle[0] - 0.1 * r, ankle[1], 3.6), (0.3 * r, 0.21 * r, 0.24 * r), "plate_dark")  # sabaton


def mortar_piece(m, r):
    """A set-up mortar on its own, in the gunner's frame: the base plate MORTAR_PLATE ahead of
    him, the tube leaning forward up to its muzzle 9 units further on (scripts/soldier.gd
    draws the flash there), on a bipod with a sight."""
    px = r + 5.0
    m.cyl((px, 0.0, 0.0), (px, 0.0, 1.0), 4.3, "gun_parkerized")
    for k in (-1, 0, 1):
        m.box((px - 4.0, k * 1.8 - 0.35, 1.0), (px + 4.0, k * 1.8 + 0.35, 1.6), "gunmetal")
    m.ellipsoid((px, 0.0, 1.8), (1.6, 1.6, 1.0), "gun_steel")  # the ball socket
    a, b = (px, 0.0, 1.8), (px + 9.0, 0.0, 17.0)
    m.cyl(a, b, 1.35, "gun_steel")
    m.cyl((px + 8.6, 0.0, 16.3), b, 1.65, "gunmetal")  # the muzzle ring
    col = (px + 6.2, 0.0, 12.2)
    m.cyl((col[0] - 0.4, 0.0, col[2] - 0.7), (col[0] + 0.4, 0.0, col[2] + 0.7), 1.9, "gunmetal")  # the collar
    for sy in (-1.0, 1.0):
        m.capsule((col[0], sy * 0.8, col[2] - 1.0), (px + 11.5, sy * 4.6, 0.4), 0.45, "gunmetal")  # bipod legs
        m.ellipsoid((px + 11.5, sy * 4.6, 0.3), (0.9, 0.9, 0.3), "rubber")
    m.capsule((px + 10.0, -3.0, 4.6), (px + 10.0, 3.0, 4.6), 0.35, "gun_parkerized")  # the cross brace
    m.box((col[0] - 1.0, -3.6, col[2] - 0.6), (col[0] + 1.2, -1.8, col[2] + 1.4), "gunmetal", chamfer=0.3)  # the sight
    m.cyl((col[0] + 1.2, -2.7, col[2] + 0.9), (col[0] + 1.6, -2.7, col[2] + 0.9), 0.5, "lens_dim")


def build(m, kind, variant=None):
    global VARIANT, CARRY, PRONE
    faction, r = SOLDIERS[kind]
    VARIANT = variant
    if kind in REWORKED and variant in (None, "prone"):
        REWORKED[kind][1 if variant else 0](m, r)
    elif variant in ("prone", "prone_set"):
        VARIANT = "set" if variant == "prone_set" else None
        CARRY, PRONE = False, True
        _prone(m, kind, r, variant == "prone_set")
        CARRY, PRONE = True, False
    elif variant == "mortar":
        mortar_piece(m, r)
    elif variant == "gun":
        L, w, z, laser, belt = HEAVY[kind]
        _heavy_gun(m, r + L, w, 2.0, z, laser=laser, belt=belt)
    else:
        (legion_soldier if faction == "legion" else sworn_soldier)(m, kind, r)
    VARIANT = None
