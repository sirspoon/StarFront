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


def rect(r):
    """What each soldier's picture covers (x0, y0, x1, y1); the game works it out the same way."""
    return (-2.3 * r, -1.45 * r, r + 27.0, 1.45 * r)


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


def _heavy_gun(m, L, w, y, z, laser, belt):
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
        m.capsule((L * 0.2, y + w / 2, z - 1.0), (-3.0, y + w, z - 2.0), 0.7, "rubber")
    if belt:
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
    m.prism_xy([(x * r, y * r) for x, y in skirt], 19.0, 26.0, "coat_dark" if not raider else "coat_raider", inset=0.6)
    tc = (0.0, 0.0, 30.0, 0.66 * r, 0.9 * r, 7.0)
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
    elif not raider:
        m.box((-1.25 * r, -0.5 * r, 27.0), (-0.65 * r, 0.5 * r, 35.5), "pack", chamfer=0.7)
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
    m.hands = (rear, fore)
    for (sx, sy), (hx, hy) in (((0.0, 0.6 * r), rear), ((0.0, -0.6 * r), fore)):
        m.capsule((sx, sy, 34.5), (hx, hy, hz), 0.18 * r, "coat_light" if not raider else "coat_raider")
        m.ellipsoid((hx, hy, hz), (0.19 * r, 0.19 * r, 0.17 * r), "leather_dark")
    # the weapon
    _mark(m, "weapon")
    if kind == "hw_gunner":
        if VARIANT != "set":
            _heavy_gun(m, r + 19.0, 5.5, 2.0, 33.0, laser=True, belt=False)
    elif kind == "mortar_gunner":
        pass  # the mortar is drawn by the game (carried, or set up on its plate)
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
    m.ellipsoid((0.04 * r, 0.0, 33.0), (0.56 * r * b, 0.74 * r * b, 7.5), "plate")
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
    m.hands = (rear_hand, fore_hand)
    for sy, (ex, ey), (hx, hy) in ((0.6, rear_elbow, rear_hand), (-0.6, fore_elbow, fore_hand)):
        sh = (0.0, sy * r * b, 38.0)
        el = (ex, ey, 35.5)
        m.capsule(sh, el, 0.17 * r * b, "armour")
        m.ellipsoid(el, (0.16 * r * b, 0.16 * r * b, 0.15 * r * b), "steel")
        m.capsule(el, (hx, hy, 35.0), 0.15 * r * b, "armour")
        m.ellipsoid((hx, hy, 35.0), (0.17 * r * b, 0.15 * r * b, 0.14 * r * b), "gauntlet")
    # the weapon
    _mark(m, "weapon")
    z = 35.0
    if kind == "hw_gunner_s":
        if VARIANT != "set":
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
        dx = sh_x - standing_shoulder_x + 0.25 * r
        n1 = len(m.prims)
        with m.group((dx, 0, PRONE_Z - (33.0 if faction == "legion" else 35.0))):
            m.marks = {}
            builder(m, kind, r)
        keep = m.prims[m.marks["weapon"]:m.marks["after"]]
        del m.prims[n1:]
        m.prims.extend(keep)
        rear, fore = hands
    sleeve = "coat_light" if faction == "legion" else "armour"
    glove = "leather_dark" if faction == "legion" else "gauntlet"
    for sy, (hx, hy) in ((0.55, rear), (-0.55, fore)):
        hand = (hx + dx, hy, PRONE_Z)
        m.capsule((sh_x - 1.0, sy * r, PRONE_Z + 2.5), hand, 0.17 * r, sleeve)
        m.ellipsoid(hand, (0.18 * r, 0.17 * r, 0.15 * r), glove)


def build(m, kind, variant=None):
    global VARIANT
    faction, r = SOLDIERS[kind]
    VARIANT = variant
    if variant in ("prone", "prone_set"):
        VARIANT = "set" if variant == "prone_set" else None
        _prone(m, kind, r, variant == "prone_set")
    elif variant == "gun":
        L, w, z, laser, belt = HEAVY[kind]
        _heavy_gun(m, r + L, w, 2.0, z, laser=laser, belt=belt)
    else:
        (legion_soldier if faction == "legion" else sworn_soldier)(m, kind, r)
    VARIANT = None
