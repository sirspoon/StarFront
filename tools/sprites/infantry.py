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
        "gunmetal": {"pattern": "metal", "col": (0.22, 0.22, 0.21), "shine": 0.3},
        "rifle_wood": {"pattern": "metal", "col": (0.38, 0.25, 0.14), "shine": 0.15},
        "sash": {"pattern": "cloth", "cols": [(0.62, 0.11, 0.09)], "scale": 9.0},
        "olive": {"pattern": "plain", "col": (0.30, 0.32, 0.23), "wear": 0.3},
        "crate": {"pattern": "plain", "col": (0.32, 0.30, 0.19), "wear": 0.3},
        "warhead": {"pattern": "plain", "col": (0.5, 0.38, 0.2), "shine": 0.2},
        "plate": {"pattern": "plain", "col": coat, "shine": 0.35 if sworn else 0.1},
        "plate_light": {"pattern": "plain", "col": tuple(min(1, c * 1.12) for c in coat), "shine": 0.4},
        "armour_dark": {"pattern": "plain", "col": tuple(c * 0.6 for c in base["armour"]["col"]), "shine": 0.2},
        "tank_brass": {"pattern": "metal", "col": (0.42, 0.36, 0.24), "shine": 0.3},
        "plume": {"pattern": "cloth", "cols": [(0.72, 0.12, 0.08)], "scale": 1.0},
        "cape": {"pattern": "cloth", "cols": [tuple(c * 0.68 for c in coat)], "scale": 9.0},
        "bone_strip": {"pattern": "plain", "col": (0.92, 0.88, 0.78)},
        "heavy_body": {"pattern": "metal", "col": (0.40, 0.38, 0.37) if sworn else (0.42, 0.44, 0.36), "shine": 0.3},
        "jacket": {"pattern": "grille", "cols": [(0.40, 0.38, 0.37) if sworn else (0.42, 0.44, 0.36), (0.08, 0.08, 0.07)], "scale": 1.6},
        "belt_brass": {"pattern": "grille", "cols": [(0.75, 0.6, 0.3), (0.3, 0.24, 0.12)], "scale": 0.9, "shine": 0.3},
        "eye": {"pattern": "plain", "col": (1.0, 0.3, 0.14)},
        "trim_metal": {"pattern": "metal", "col": tuple(c * 0.85 for c in trim), "shine": 0.25},
    })
    for k, v in m.items():  # small, flat parts facing up would turn white with a strong sheen
        m[k] = dict(v, shine=min(v.get("shine", 0.0), 0.08))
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


def _heavy_gun(m, L, w, y, z, laser, belt):
    """A heavy gun along x: receiver, perforated cooling jacket, barrel, carry handle, muzzle
    brake; a glowing lens (laser) or an ammo box and belt."""
    m.box((0.0, y - w / 2 - 1.0, z - w / 2), (L * 0.38, y + w / 2 + 1.0, z + w / 2), "heavy_body", chamfer=0.6)
    m.cyl((L * 0.38, y, z), (L * 0.42, y, z), w * 0.5, "heavy_body")
    m.cyl((L * 0.42, y, z), (L * 0.88, y, z), w * 0.5, "jacket")
    m.cyl((L * 0.88, y, z), (L - 2.5, y, z), w * 0.32, "heavy_body")
    m.box((L - 2.5, y - w / 2 - 1.2, z - w / 2), (L + 1.5, y + w / 2 + 1.2, z + w / 2), "heavy_body", chamfer=0.5)
    m.box((L * 0.12, y - 0.6, z + w / 2), (L * 0.28, y + 0.6, z + w / 2 + 1.8), "gunmetal", chamfer=0.3)
    if laser:
        m.cyl((L + 1.5, y, z), (L + 1.9, y, z), w * 0.42, "glow")
        m.capsule((L * 0.2, y + w / 2, z - 1.0), (-3.0, y + w, z - 2.0), 0.7, "rubber")
    if belt:
        m.box((L * 0.18, y + w / 2, z - w / 2 - 1), (L * 0.18 + w * 1.2, y + w / 2 + w, z + w / 2 - 1), "crate", chamfer=0.4)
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
            m.box((x, -0.4 * r, 36.0), (x + 0.14 * r, 0.4 * r, 36.5), "glow")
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
    rear, fore = (0.25 * r, 0.38 * r), (0.95 * r, 0.32 * r)
    hz = 32.5
    if kind == "lancer":
        rear, fore, hz = (0.2 * r, -0.25 * r), (0.7 * r, -0.4 * r), 36.0
    elif raider:
        fore = (0.35 * r, -0.7 * r)
    for (sx, sy), (hx, hy) in (((0.0, 0.6 * r), rear), ((0.0, -0.6 * r), fore)):
        m.capsule((sx, sy, 34.5), (hx, hy, hz), 0.18 * r, "coat_light" if not raider else "coat_raider")
        m.ellipsoid((hx, hy, hz), (0.19 * r, 0.19 * r, 0.17 * r), "leather_dark")
    # the weapon
    if kind == "hw_gunner":
        _heavy_gun(m, r + 19.0, 5.5, 2.0, 33.0, laser=True, belt=False)
    elif kind == "mortar_gunner":
        pass  # the mortar is drawn by the game (carried, or set up on its plate)
    elif raider:
        m.box((0.1 * r, 0.3 * r, 31.5), (1.1 * r + 3.0, 0.3 * r + 2.6, 33.5), "gunmetal", chamfer=0.4)
        m.cyl((0.65 * r, 0.3 * r + 3.4, 31.0), (0.65 * r, 0.3 * r + 3.4, 33.6), 2.0, "leather_dark")
    elif kind == "lancer":
        y = -0.62 * r + 2.0
        m.cyl((-1.1 * r, y, 37.5), (1.3 * r, y, 37.5), 2.0, "olive")
        m.box((0.1 * r, y - 3.2, 37.0), (0.1 * r + 2.2, y - 1.0, 39.4), "gunmetal")
        m.frustum((1.3 * r, y, 37.5), (1.3 * r + 5.0, y, 37.5), 2.4, 0.5, "warhead", sides=12)
    elif kind == "gunner":
        y = 0.2 * r + 1.6
        m.box((0.1 * r, y - 1.6, 31.5), (1.1 * r + 10.0, y + 1.6, 33.6), "gunmetal", chamfer=0.4)
        m.box((0.3 * r, y + 1.6, 30.5), (0.3 * r + 3.5, y + 5.1, 33.5), "crate", chamfer=0.3)
        m.box((r + 9.0, y - 2.0, 31.2), (r + 11.0, y + 2.0, 33.9), "gunmetal", chamfer=0.3)
    else:
        # lumen rifle: wooden stock, dark barrel, a glowing power cell
        y = 0.28 * r + 1.2
        m.box((-0.15 * r, y - 1.2, 31.6), (0.45 * r, y + 1.2, 33.4), "rifle_wood", chamfer=0.4)
        m.cyl((0.4 * r, y, 32.6), (1.4 * r + 4.5, y, 32.6), 0.95, "gunmetal")
        m.box((0.55 * r, y + 1.0, 32.0), (0.55 * r + 2.0, y + 2.6, 33.4), "glow")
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
    """A Sworn warrior: the armour's power plant on his back with glowing exhausts (fuel tanks
    for the Pyre Warden), a sculpted breastplate, great pauldrons rimmed in gold (the broken
    chain on the left), armoured arms on his weapon, a helmet with a grilled faceplate and
    glowing eye lenses. Leaders: a cape with a gold hem and a red horsehair crest."""
    heavy_armour = kind in ("pyre_warden", "bastion")
    b = 1.2 if kind == "bastion" else 1.0
    leader = kind in ("champion", "blade_champion")
    bladed = kind in ("oathblade", "blade_champion")
    loader = kind == "hw_loader_s"
    if leader:
        cape = [(-2, -0.82 * r), (-1.6 * r, -0.72 * r), (-2.0 * r, -0.2 * r), (-2.05 * r, 0.25 * r), (-1.6 * r, 0.72 * r), (-2, 0.82 * r)]
        m.prism_xy([(x - 0.35, y * 1.03) for x, y in cape], 24.0, 26.5, "gold", inset=0.2)
        m.prism_xy(cape, 24.0, 27.5, "cape", inset=0.8)
    # on his back
    if kind == "pyre_warden":
        for s in (-1, 1):
            m.capsule((-1.25 * r, s * 0.38 * r, 37.0), (-0.65 * r, s * 0.38 * r, 37.0), 0.34 * r, "tank_brass")
            m.cyl((-1.1 * r, s * 0.38 * r, 37.0), (-1.0 * r, s * 0.38 * r, 37.0), 0.36 * r, "leather_dark")
        m.capsule((-0.7 * r, 0.0, 39.0), (0.3 * r, 0.45 * r, 35.0), 0.9, "rubber")
    else:
        pack = [(-0.4 * r, -0.6 * r), (-1.05 * r, -0.55 * r), (-1.15 * r, 0.0), (-1.05 * r, 0.55 * r), (-0.4 * r, 0.6 * r)]
        m.prism_xy(pack, 30.0, 43.0, "armour", inset=1.0)
        for k in range(3):
            x = -(0.55 + k * 0.15) * r
            m.box((x - 0.3, -0.35 * r, 42.6), (x + 0.3, 0.35 * r, 43.4), "armour_dark")
        for s in (-1, 1):
            ex, ey = -1.0 * r, s * 0.33 * r
            m.cyl((ex, ey, 38.0), (ex, ey, 46.0), 0.17 * r, "steel")
            m.cyl((ex, ey, 46.0), (ex, ey, 46.2), 0.1 * r, "vent_glow")
        if loader:
            m.box((-1.25 * r, -0.45 * r, 43.0), (-0.75 * r, 0.45 * r, 47.0), "crate", chamfer=0.5)
            m.capsule((-0.8 * r, -0.2 * r, 46.0), (0.1 * r, 0.5 * r, 37.0), 0.6, "belt_brass")
    # the torso: a sculpted breastplate, its gold edge
    tc = (0.0, 0.0, 33.0, 0.6 * r * b, 0.8 * r * b, 9.0)
    m.ellipsoid(tc[:3], tc[3:], "plate")
    m.ellipsoid((0.18 * r, 0.0, 34.0), (0.3 * r * b, 0.5 * r * b, 7.6), "plate_light")
    surf = lambda x, y: _surf(*tc, x, y)
    _strap(m, [(0.05 * r, -0.55 * r * b), (0.12 * r, 0.0), (0.05 * r, 0.55 * r * b)], 0.4, "trim_metal", surf, -0.1)
    if kind == "bastion":
        for k in range(2):
            rr = (0.45 + k * 0.15) * r
            _strap(m, [(-0.1 * r + rr * math.cos(a), rr * math.sin(a)) for a in (-1.2, -0.6, 0.0, 0.6, 1.2)], 0.45, "armour_dark", surf, -0.2)
    # arms: shoulders to gauntlets on the weapon
    rear = (0.3 * r, 0.3 * r)
    fore = (0.85 * r, 0.2 * r) if not bladed else (0.25 * r, -0.75 * r)
    for (sx, sy), (hx, hy) in (((0.0, 0.62 * r * b), rear), ((0.0, -0.62 * r * b), fore)):
        m.capsule((sx, sy, 39.0), (hx, hy, 35.0), 0.18 * r * b, "armour")
        m.ellipsoid((hx, hy, 35.0), (0.21 * r * b, 0.21 * r * b, 0.18 * r * b), "armour")
    # the weapon
    z = 35.0
    if kind == "hw_gunner_s":
        _heavy_gun(m, r + 21.0, 7.0, 2.0, 34.0, laser=False, belt=True)
    elif kind == "pyre_warden":
        m.box((0.1 * r, 1.0, z - 2.6), (1.1 * r + 8.0, 6.5, z + 2.0), "gunmetal", chamfer=0.6)
        m.box((r + 7.0, 0.2, z - 3.0), (r + 11.0, 7.2, z + 2.3), "trim_metal", chamfer=0.5)
    elif kind == "bastion":
        for k in range(3):
            y = 0.3 + k * 2.6
            m.cyl((0.3 * r, y, z), (1.3 * r + 11.0, y, z), 0.95, "gunmetal")
        m.box((0.05 * r, -1.4, z - 3.0), (0.8 * r, 7.6, z + 2.4), "gunmetal", chamfer=0.6)
        m.box((r + 10.0, -1.0, z - 2.0), (r + 12.5, 7.2, z + 1.8), "trim_metal", chamfer=0.4)
        m.cyl((0.4 * r, 9.5, z - 3.0), (0.4 * r, 9.5, z + 1.0), 0.28 * r, "crate")
    elif bladed or loader:
        m.box((0.3 * r, 2.0, z - 1.4), (1.05 * r, 5.2, z + 1.2), "gunmetal", chamfer=0.4)
        m.box((r * 1.0, 1.6, z - 1.6), (r * 1.0 + 2.2, 5.6, z + 1.4), "trim_metal", chamfer=0.3)
    elif kind == "cannoneer":
        for k in range(3):
            y = 1.4 + k * 2.0
            m.cyl((0.4 * r, y, z), (1.4 * r + 8.0, y, z), 0.8, "gunmetal")
        m.box((0.1 * r, 0.0, z - 2.4), (0.8 * r, 7.0, z + 2.0), "gunmetal", chamfer=0.6)
        m.box((r + 7.0, 0.2, z - 1.6), (r + 9.5, 7.0, z + 1.6), "trim_metal", chamfer=0.3)
    elif kind == "breacher":
        m.box((0.2 * r, 0.8, z - 2.2), (1.2 * r + 6.0, 5.8, z + 2.0), "gunmetal", chamfer=0.6)
        for k in range(3):
            x = 0.6 * r + k * 3.0
            m.box((x, 0.6, z - 2.3), (x + 1.2, 6.0, z + 2.2), "blue_glow")
        m.cyl((1.2 * r + 6.0, 3.3, z), (1.2 * r + 7.6, 3.3, z), 2.0, "blue_glow")
    else:
        # mass-reactive carbine: drum magazine, top rail, gilded muzzle
        m.box((0.15 * r, 1.4, z - 1.8), (1.15 * r + 6.5, 5.0, z + 1.4), "gunmetal", chamfer=0.5)
        m.cyl((0.55 * r, 6.2, z - 2.6), (0.55 * r, 6.2, z + 0.8), 2.3, "leather_dark")
        m.box((r + 5.5, 1.0, z - 2.0), (r + 8.1, 5.4, z + 1.6), "trim_metal", chamfer=0.4)
    # pauldrons: great rounded shoulder plates rimmed in gold, the broken chain on the left
    for s in (-1, 1):
        pc = (-0.05 * r, s * 0.72 * r * b)
        prx, pry = 0.36 * r * b, 0.4 * r * b
        m.ellipsoid((pc[0], pc[1], 40.8), (prx * 1.16, pry * 1.16, 0.13 * r), "gold")
        m.ellipsoid((pc[0], pc[1], 41.0), (prx, pry, 0.16 * r), "plate")
        top = 41.0 + 0.16 * r
        if s < 0 or not leader:
            with m.group((pc[0], pc[1], top - 0.15)):
                m.emblem(pry * 0.5, "chain" if s < 0 else "sunburst", thick=0.5)
        else:
            m.capsule((pc[0] - prx * 0.5, pc[1], top - 0.3), (pc[0] + prx * 0.5, pc[1], top - 0.3), 0.6, "bone_strip")
    # the helmet: a smooth dome, a grilled faceplate, glowing eye lenses
    hx = 0.12 * r
    hr = (0.32 if kind == "bastion" else 0.38) * r
    hz = 45.0
    if kind == "bastion":
        m.ellipsoid((hx - 0.08 * r, 0, hz - 2.5), (1.35 * hr, 1.55 * hr, 2.5), "plate")
    m.ellipsoid((hx, 0, hz), (hr, 0.92 * hr, 0.95 * hr), "armour")
    m.convex([(hx + 0.35 * hr, -0.6 * hr, hz - 1.5), (hx + 0.35 * hr, 0.6 * hr, hz - 1.5), (hx + 1.1 * hr, -0.3 * hr, hz - 1.5),
              (hx + 1.1 * hr, 0.3 * hr, hz - 1.5), (hx + 1.15 * hr, 0, hz - 1.0), (hx + 0.35 * hr, -0.6 * hr, hz + 0.9),
              (hx + 0.35 * hr, 0.6 * hr, hz + 0.9), (hx + 1.0 * hr, -0.3 * hr, hz + 0.4), (hx + 1.0 * hr, 0.3 * hr, hz + 0.4)], "armour_dark")
    for s in (-1, 1):
        m.ellipsoid((hx + 0.9 * hr, s * 0.3 * hr, hz + 0.9), (0.24 * hr, 0.19 * hr, 0.2 * hr), "eye")
    if leader:
        m.capsule((hx - 0.1 * hr, 0, hz + 0.95 * hr), (hx - 1.7 * hr, 0, hz + 0.3 * hr), 1.0, "plume")
    else:
        m.capsule((hx - 0.8 * hr, 0, hz + 0.92 * hr), (hx + 0.3 * hr, 0, hz + 0.92 * hr), 0.45, "trim_metal")


# kind: (faction, radius)
SOLDIERS = {
    "conscript": ("legion", 7.0), "gunner": ("legion", 7.0), "sergeant": ("legion", 7.0), "lancer": ("legion", 7.0),
    "raider": ("legion", 7.0), "raider_sgt": ("legion", 7.0), "hw_gunner": ("legion", 7.0), "hw_loader": ("legion", 7.0),
    "mortar_gunner": ("legion", 7.0), "mortar_loader": ("legion", 7.0), "mortar_sgt": ("legion", 7.0),
    "brother": ("sworn", 10.0), "cannoneer": ("sworn", 10.0), "breacher": ("sworn", 10.0), "champion": ("sworn", 10.0),
    "hw_gunner_s": ("sworn", 10.0), "hw_loader_s": ("sworn", 10.0), "pyre_warden": ("sworn", 12.0), "bastion": ("sworn", 12.0),
    "oathblade": ("sworn", 10.0), "blade_champion": ("sworn", 10.0),
}


def build(m, kind):
    faction, r = SOLDIERS[kind]
    (legion_soldier if faction == "legion" else sworn_soldier)(m, kind, r)
