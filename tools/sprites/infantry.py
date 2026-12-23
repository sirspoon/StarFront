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
        "coat_raider": {"pattern": "cloth", "cols": [(0.28, 0.215, 0.16)], "scale": 9.0},
        "trench_steel": {"pattern": "metal", "col": (0.3, 0.3, 0.28), "wear": 0.4, "dirt": 0.25},
        "helmet_raider": {"pattern": "plain", "col": (0.2, 0.19, 0.17), "shine": 0.15, "wear": 0.3},
        "raider_red": {"pattern": "plain", "col": (0.5, 0.13, 0.08), "wear": 0.4},
        "leather": {"pattern": "plain", "col": (0.30, 0.22, 0.14), "shine": 0.1},
        "leather_dark": {"pattern": "plain", "col": (0.22, 0.16, 0.1)},
        "pack": {"pattern": "cloth", "cols": [(0.27, 0.28, 0.22)], "scale": 9.0},
        "blanket": {"pattern": "cloth", "cols": [(0.42, 0.38, 0.30), (0.25, 0.22, 0.17)], "scale": 1.6},
        "helmet": {"pattern": "plain", "col": (0.34, 0.36, 0.28), "shine": 0.2, "wear": 0.3},
        "helmet_dark": {"pattern": "plain", "col": (0.19, 0.2, 0.16), "shine": 0.1},
        "blanket_wool": {"pattern": "cloth", "cols": [(0.36, 0.33, 0.26)], "scale": 9.0},
        "trousers": {"pattern": "cloth", "cols": [(0.25, 0.25, 0.2)], "scale": 9.0},
        "puttee": {"pattern": "cloth", "cols": [(0.34, 0.31, 0.24)], "scale": 9.0},
        "belt_dull": {"pattern": "metal", "col": (0.55, 0.44, 0.24), "shine": 0.2},
        "boot": {"pattern": "plain", "col": (0.17, 0.13, 0.1), "shine": 0.1},
        "rubber": {"pattern": "plain", "col": (0.16, 0.16, 0.15), "shine": 0.15},
        "gunmetal": {"pattern": "metal", "col": (0.17, 0.17, 0.165), "wear": 0.35, "shine": 0.3},
        "gun_steel": {"pattern": "metal", "col": (0.11, 0.11, 0.105), "wear": 0.2, "shine": 0.35},
        "gun_parkerized": {"pattern": "metal", "col": (0.23, 0.23, 0.21), "wear": 0.4, "dirt": 0.2},
        "furniture": {"pattern": "metal", "col": (0.14, 0.13, 0.12), "wear": 0.2},
        "cell_dim": {"pattern": "plain", "col": (0.6, 0.32, 0.12)},
        "coil_dim": {"pattern": "plain", "col": (0.3, 0.5, 0.65)},
        "rifle_wood": {"pattern": "metal", "col": (0.3, 0.2, 0.12), "wear": 0.3, "dirt": 0.3, "shine": 0.15},
        "sash": {"pattern": "cloth", "cols": [(0.46, 0.09, 0.07)], "scale": 9.0},
        "olive": {"pattern": "plain", "col": (0.30, 0.32, 0.23), "wear": 0.3},
        "crate": {"pattern": "plain", "col": (0.32, 0.30, 0.19), "wear": 0.3},
        "warhead": {"pattern": "plain", "col": (0.5, 0.38, 0.2), "shine": 0.2},
        "plate": {"pattern": "metal", "col": tuple(c * 0.8 for c in coat), "wear": 0.4, "dirt": 0.25, "shine": 0.15} if sworn
                 else {"pattern": "plain", "col": coat, "shine": 0.1},
        "plate_light": {"pattern": "metal", "col": coat, "wear": 0.5, "shine": 0.15},
        "plate_dark": {"pattern": "metal", "col": tuple(c * 0.6 for c in coat), "wear": 0.4, "dirt": 0.3},
        "armour_dark": {"pattern": "plain", "col": tuple(c * 0.6 for c in base["armour"]["col"]), "shine": 0.2},
        "tank_brass": {"pattern": "metal", "col": (0.42, 0.36, 0.24), "shine": 0.3},
        "fuel_orange": {"pattern": "metal", "col": (0.88, 0.37, 0.05), "wear": 0.35, "dirt": 0.12, "shine": 0.2},
        "plume": {"pattern": "cloth", "cols": [(0.72, 0.12, 0.08)], "scale": 1.0},
        "cape": {"pattern": "cloth", "cols": [tuple(c * 0.68 for c in coat)], "scale": 9.0},
        "bone_plate": {"pattern": "metal", "col": (0.6, 0.54, 0.42), "wear": 0.4, "dirt": 0.25},
        "bone_cloth": {"pattern": "cloth", "cols": [(0.56, 0.5, 0.39)], "scale": 9.0},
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


def _barrel(m, x0, x1, y, z, rad, brake=True):
    """A barrel along x ending in a dark steel muzzle (a slotted brake if `brake`)."""
    m.cyl((x0, y, z), (x1, y, z), rad, "gun_steel")
    if brake:
        m.cyl((x1 - 1.6, y, z), (x1, y, z), rad * 1.45, "gun_steel")
        m.box((x1 - 1.3, y - rad * 1.5, z + rad * 0.5), (x1 - 0.9, y + rad * 1.5, z + rad * 1.5), "gunmetal")


def _heavy_gun(m, L, w, y, z, laser, belt, carry=False):
    """A heavy gun along x: receiver, perforated cooling jacket, barrel, carry handle, muzzle
    brake; a glowing lens (laser) or an ammo box and belt."""
    m.box((0.0, y - w / 2 - 1.0, z - w / 2), (L * 0.38, y + w / 2 + 1.0, z + w / 2 - 0.5), "heavy_body", chamfer=1.1)
    m.box((L * 0.05, y - w * 0.32, z + w / 2 - 1.0), (L * 0.33, y + w * 0.32, z + w / 2), "gun_parkerized", chamfer=0.4)  # the top cover
    for s in (-1, 1):  # cooling slots down each side of it, and bolts at the corners
        for k in range(4):
            x = L * (0.09 + 0.06 * k)
            m.box((x, y + s * w * 0.46 - 0.45, z + w / 2 - 1.0), (x + 0.6, y + s * w * 0.46 + 0.45, z + w / 2 - 0.4), "soot")
        for x in (L * 0.03, L * 0.35):
            m.cyl((x, y + s * w * 0.46, z), (x, y + s * w * 0.46, z + w / 2 - 0.25), 0.4, "gun_steel")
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


# ---------------------------------------------------------------- shared by both sides
# Bodies are built from shells (rounded, tapering plates and rolls of cloth). Torso, helmet and pack
# are made once in the standing man's frame and tipped forward for the lying-down picture; the arms
# reach from the shoulders to wherever the weapon's grips are; the lying man's legs are made here too.

def _at(a, b, t):
    """The point a share t of the way from a to b."""
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _elbow(sh, hand, s, reach, out, z):
    """Where an elbow goes: beside the middle of the line from shoulder to hand, on the outer side
    (s = 1: his right), further out the more the arm (each half `reach` long) has to bend, up to `out`."""
    dx, dy = hand[0] - sh[0], hand[1] - sh[1]
    d = math.hypot(dx, dy) or 1.0
    bend = min(out, math.sqrt(max(reach * reach - d * d / 4.0, 0.0)))
    return ((sh[0] + hand[0]) / 2.0 - s * dy / d * bend, (sh[1] + hand[1]) / 2.0 + s * dx / d * bend, z)


def _lower(prims, dz):
    """Moves solids down by dz (kneeling)."""
    d = (0.0, 0.0, dz)
    for p in prims:
        for key in ("lo", "hi", "c", "a", "b"):
            if key in p:
                p[key] = p[key] - d
        if "planes" in p:
            p["planes"] = [q - (0.0, 0.0, 0.0, q[2] * dz) for q in p["planes"]]


def _scale(prims, k, materials):
    """Makes solids k times bigger about the origin (the heavy armour)."""
    for p in prims:
        p["lo"], p["hi"] = p["lo"] * k, p["hi"] * k
        if "planes" in p:
            p["planes"] = [q * (1.0, 1.0, 1.0, k) for q in p["planes"]]
        if "m" in p:
            p["c"], p["m"] = p["c"] * k, p["m"] / k
        if "a" in p:
            p["a"], p["b"], p["r"] = p["a"] * k, p["b"] * k, p["r"] * k
    for name, mat in materials.items():
        if "#" in name:  # a painted emblem
            mat["p0"], mat["scale"] = tuple(c * k for c in mat["p0"]), mat["scale"] * k


# How far lying down moves things forward against standing up (map units): the weapon (the game's
# pilot light goes by it), and an off hand holding a blade (x radius; scripts/soldier.gd uses the same).
PRONE_WEAPON = {"legion": 11.5, "sworn": 15.5}
BLADE_HAND = {"legion": (0.35, -0.7), "sworn": (0.25, -0.75)}
PRONE_BLADE_HAND = (1.7, -0.8)

# Kneeling (in cover, and a gunner at his set-up weapon): the standing man lowered by KNEEL_DROP,
# leaning forward KNEEL_LEAN degrees from the hips, one knee down and the other up in front.
KNEEL_DROP = 10.0
KNEEL_LEAN = 12.0
KNEEL_WEAPON = 1.6  # how much further forward the lean carries his weapon

# Halfway up from the ground ("rise"): his chest still leaning RISE_LEAN degrees over his knees, one
# knee down and the other coming forward. Where his hips are (x, z), and his weapon (forward, height).
RISE_LEAN = 48.0
RISE_HIP = {"sworn": (-4.0, 14.0), "legion": (-0.5, 12.5)}
RISE_WEAPON = {"sworn": (8.0, 17.0), "legion": (8.0, 14.0)}
RISE_BLADE_HAND = (1.25, -0.85)  # an off hand holding a blade (x radius; scripts/soldier.gd uses the same)


# ---------------------------------------------------------------- the Sworn

def _sworn_helm(m, leader=False, blades=False):
    """A close helm on a laminated neck, its origin at the base of the neck, facing +x. The
    Oathblades' is bone-coloured, with a tall steel fin."""
    m.shell((0, 0, -1.6), (0, 0, 2.2), (3.6, 3.5), (3.0, 2.9), "bodysuit", up=(1, 0, 0), p=2)
    for k in range(2):  # the neck guard's lames, flaring out behind
        m.shell((-2.5 - 0.7 * k, 0, 2.6 - 1.2 * k), (0.8, 0, 2.6 - 1.2 * k), (2.5 + 0.4 * k, 0.9), (2.9 + 0.3 * k, 0.9), "plate_dark", p=2, ends=2)
    m.shell((-3.3, 0, 5.0), (3.0, 0, 5.0), (2.6, 2.7), (2.1, 2.3), "bone_plate" if blades else "plate", p=2, ends=3)  # the skull
    m.shell((-0.2, 0, 4.0), (4.0, 0, 3.6), (2.65, 2.3), (1.25, 1.5), "armour_dark", p=3, ends=4)  # the beaked visor
    m.box((2.9, -1.15, 4.6), (3.2, 1.15, 6.0), "visor")                                         # the eye slit
    m.shell((0.6, 0, 5.9), (2.9, 0, 5.8), (2.35, 0.9), (1.75, 0.7), "bone_plate" if blades else "plate", p=3, ends=5)  # the brow over it
    for s in (-1, 1):
        m.cyl((-0.4, s * 2.35, 4.7), (-0.4, s * 2.85, 4.7), 0.75, "gauntlet")                     # the visor's hinges
    if leader:  # a red horsehair crest in a bronze holder, falling behind him
        m.shell((-1.6, 0, 7.5), (1.6, 0, 7.6), (0.55, 0.8), (0.4, 0.7), "trim_metal", p=2, ends=4)
        for a, b, w in (((1.2, 0, 8.3), (-2.4, 0, 8.6), 0.8), ((-1.8, 0, 8.6), (-5.0, 0.3, 7.0), 0.95), ((-4.4, 0.25, 7.3), (-7.2, 0.8, 4.6), 0.75)):
            m.shell(a, b, (w, 0.9), (w, 0.9), "plume", p=2, ends=3)
    elif blades:
        m.shell((-4.2, 0, 7.2), (2.4, 0, 7.4), (0.3, 1.9), (0.22, 0.9), "steel", p=2, ends=4)
    else:
        m.shell((-3.0, 0, 7.0), (2.0, 0, 7.05), (0.42, 0.8), (0.3, 0.6), "gauntlet", p=2, ends=4)  # the ridge


def _sworn_pack(m, loader=False):
    """The power plant on his back: a shouldered casing, a ribbed radiator down its outer face,
    and an exhaust stack at each side. A loader has an ammunition case strapped over the radiator."""
    m.shell((-6.6, 0, 26.6), (-6.6, 0, 40.0), (3.6, 2.6), (4.6, 3.0), "pack_metal", up=(-1, 0, 0), p=5, ends=8)
    if loader:
        m.box((-12.4, -3.9, 28.0), (-8.6, 3.9, 38.6), "crate", chamfer=0.5)
        for z in (30.0, 35.6):  # its straps
            m.box((-12.65, -4.1, z), (-8.4, 4.1, z + 1.0), "leather_dark")
        m.box((-12.6, -1.6, 31.9), (-12.2, 1.6, 34.7), "ammo_box")
        for y in (-2.4, -0.8, 0.8, 2.4):  # the rounds showing at its open top
            m.cyl((-10.5, y, 38.0), (-10.5, y, 39.4), 0.62, "belt_brass")
    else:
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


def _sworn_tanks(m):
    """The Pyre Warden's fuel: two banded orange tanks leaning back off a frame, valves on top."""
    m.shell((-5.4, 0, 26.5), (-5.8, 0, 39.0), (4.6, 1.6), (4.9, 1.8), "pack_metal", up=(-1, 0, 0), p=5, ends=8)
    for s in (-1, 1):
        a, b = (-7.4, s * 2.75, 25.0), (-12.6, s * 2.75, 40.5)
        m.shell(a, b, (2.5, 2.5), (2.5, 2.5), "fuel_orange", up=(-1, 0, 0), p=2, ends=4)
        for t in (0.24, 0.72):
            m.cyl(_at(a, b, t), _at(a, b, t + 0.07), 2.62, "leather_dark")
        m.cyl(_at(a, b, 0.97), _at(a, b, 1.08), 0.8, "steel")
    m.capsule((-12.9, -2.75, 41.4), (-12.9, 2.75, 41.4), 0.45, "steel")  # the pipe between them


def _sworn_torso(m, bastion=False):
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
    if bastion:  # a second layer over chest and hips
        m.shell((3.9, 0, 30.5), (3.7, 0, 39.6), (3.2, 2.0), (4.4, 2.2), "plate_dark", up=(1, 0, 0), p=4, ends=6)
        m.shell((5.2, 0, 32.5), (5.0, 0, 38.6), (2.0, 1.4), (3.0, 1.5), "plate", up=(1, 0, 0), p=4, ends=6)
        for s in (-1, 1):
            m.shell((0, s * 5.8, 19.0), (0, s * 5.0, 25.0), (1.6, 3.6), (1.4, 2.9), "plate_dark", up=(1, 0, 0), p=3, ends=8)


def _sworn_pauldron(m, s, edge="steel", lames=3, top="plate"):
    """Lames over a shoulder, the top one the widest, each with a dark steel (a leader's: bronze)
    lower edge; the broken chain painted small on the left."""
    rows = ((9.3, 37.0, 2.6, 1.3, 50), (8.25, 38.6, 3.0, 1.35, 34), (6.7, 39.9, 3.4, 1.75, 16))
    if lames > 3:  # the Bastion's: another below, and a guard standing up beside his neck
        rows = ((9.9, 35.2, 2.4, 1.3, 66),) + rows
        m.shell((-2.6, s * 4.9, 41.4), (2.4, s * 4.9, 41.4), (0.5, 1.7), (0.5, 1.5), "plate_dark", p=4, ends=4)
    for k, (y, z, l, w, tilt) in enumerate(rows):
        with m.group((-0.3, s * y, z), rx=-s * tilt):
            m.shell((-l - 0.35, s * 0.35, -0.35), (l + 0.35, s * 0.35, -0.35), (w + 0.15, 1.1), (w + 0.15, 1.1), edge, p=3, ends=3)
            m.shell((-l, 0, 0), (l, 0, 0), (w, 1.3), (w, 1.3), top if k == len(rows) - 1 else "plate" if k == len(rows) - 2 else "plate_dark", p=3, ends=3)
    if s < 0:
        with m.group((-0.3, -6.75, 41.2), rx=14):
            m.emblem(1.0, "chain_dull", thick=0.4)


def _sworn_arm(m, sh, el, hand, grip=(1, 0, 0)):
    """An armoured arm: a dark sleeve showing at the joints, plates on upper arm and forearm, an
    elbow cop, and a gauntlet with its fingers closed along `grip`."""
    m.capsule(sh, el, 1.35, "bodysuit")
    m.capsule(el, hand, 1.2, "bodysuit")
    m.shell(_at(sh, el, 0.05), _at(sh, el, 0.84), (1.85, 1.85), (1.6, 1.6), "plate", p=2, ends=6)
    m.shell(_at(el, hand, 0.14), _at(el, hand, 0.8), (1.95, 1.85), (1.35, 1.3), "plate", p=3, ends=6)
    m.shell(_at(el, hand, 0.68), _at(el, hand, 0.84), (1.65, 1.55), (1.75, 1.65), "gauntlet", p=2, ends=8)  # the cuff
    m.ellipsoid((el[0], el[1], el[2] + 0.3), (1.65, 1.65, 1.6), "steel")
    g = [c * 1.35 for c in grip]
    m.shell(tuple(hand[i] - g[i] for i in range(3)), tuple(hand[i] + g[i] for i in range(3)), (1.35, 1.3), (1.2, 1.2), "gauntlet", p=3, ends=4)


def _sworn_leg(m, hip, knee, ankle, toe):
    """A lying man's leg from behind: cuisse, the soft back of the knee, a greave swelling at the
    calf, and a sabaton lying on its side."""
    m.capsule(hip, knee, 2.1, "bodysuit")
    m.capsule(knee, ankle, 1.5, "bodysuit")
    m.shell(_at(hip, knee, -0.05), _at(hip, knee, 0.8), (3.1, 3.0), (2.45, 2.4), "plate", p=3, ends=6)
    m.shell((knee[0], knee[1], knee[2] - 1.6), (knee[0] - 0.01, knee[1], knee[2] + 0.6), (1.9, 2.0), (1.9, 2.0), "steel", up=(1, 0, 0), p=3)  # knee plate, under him
    m.shell(_at(knee, ankle, 0.16), _at(knee, ankle, 0.62), (2.2, 2.2), (2.6, 2.6), "plate", p=2, ends=5)
    m.shell(_at(knee, ankle, 0.5), _at(knee, ankle, 0.98), (2.5, 2.4), (1.6, 1.6), "plate", p=2, ends=6)
    a, b = _at(knee, ankle, 0.22), _at(knee, ankle, 0.8)
    m.shell((a[0], a[1], a[2] + 2.1), (b[0], b[1], b[2] + 1.7), (0.35, 0.5), (0.3, 0.5), "steel", p=2)  # the greave's closing seam
    m.shell(_at(ankle, toe, -0.25), _at(ankle, toe, 0.62), (1.75, 1.9), (1.65, 1.5), "plate_dark", p=3, ends=4)
    m.shell(_at(ankle, toe, 0.5), _at(ankle, toe, 1.0), (1.6, 1.4), (1.2, 1.0), "gauntlet", p=3, ends=3)


def _sworn_cape(m, hip=None, mat="cape", folds=range(7), rise=False):
    """A leader's cape (an Oathblade's half cape: just the `folds` behind his sword arm) in heavy folds, its tattered hem edged in bronze: hanging out behind him, or
    (hip: where a lying man's hips are) spread over his back and thighs, dragged a little to one side."""
    ragged = (0.9, -0.2, 0.5, -0.7, 0.2, -0.3, 1.0)
    for k in folds:
        t = (k - 3) / 3.0
        if hip is None:
            a, b = (-3.0, t * 5.2, 34.0 - abs(t)), (-17.4 + ragged[k] + 2.4 * t * t, t * 7.4, 23.0 - 1.5 * abs(t))
            if rise:  # over his bent back
                a, b = (3.6, t * 5.0, 26.0 - 1.4 * t * t), (-16.6 + ragged[k] + 1.6 * t * t, t * 7.5, 14.0 - 1.8 * t * t)
        else:
            a, b = (hip + 10.0, t * 4.8, 11.0 - 1.4 * t * t), (hip - 13.0 + ragged[k], t * 7.6 + 1.0, 8.8 - 1.8 * t * t)
        lift = 0.35 * (k % 2)
        a, b = (a[0], a[1], a[2] + lift), (b[0], b[1], b[2] + lift)
        m.shell(a, b, (1.7, 0.9), (2.5, 1.1), mat, p=2, ends=30)
        m.shell(a, b, (1.72, 0.94), (2.54, 1.16), "tank_brass", p=2, ends=30, clip=(0.88, 0.95))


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


def _rotary(m, x1, x2, y, z, R, drum):
    """A rotary cannon: motor housing back to x1 - 7, six barrels from x1 to x2 in clamps, a carrying
    handle, and a drum of rounds feeding it from the right."""
    m.shell((x1 - 7.5, y, z), (x1, y, z), (R * 0.86, R * 0.86), (R * 1.1, R * 1.1), "gunmetal", p=3, ends=8)
    m.cyl((x1 - 0.2, y, z), (x1 + 1.0, y, z), R * 1.08, "gun_steel")
    m.box((x1 - 5.8, y - 0.9, z + R * 0.7), (x1 - 1.4, y + 0.9, z + R * 1.25), "gun_parkerized", chamfer=0.3)
    m.cyl((x1 - 3.4, y + R * 0.6, z - 1.2), (x1 - 3.4, y + R + 0.8, z - 0.6), 1.2, "belt_brass")  # the feed
    m.cyl((x1 - 3.4, y + R + drum * 0.8, z - 2.6), (x1 - 3.4, y + R + drum * 0.8, z + 1.2), drum, "gunmetal")
    m.cyl((x1 - 3.4, y + R + drum * 0.8, z + 1.2), (x1 - 3.4, y + R + drum * 0.8, z + 1.5), drum * 0.45, "gun_steel")
    for k in range(6):
        a = math.pi * (k + 0.5) / 3.0
        by, bz = y + math.cos(a) * R * 0.68, z + math.sin(a) * R * 0.68
        m.cyl((x1 + 0.5, by, bz), (x2, by, bz), R * 0.24, "gun_steel")
        m.cyl((x2, by, bz), (x2 + 0.1, by, bz), R * 0.13, "soot")
    for t in (0.36, 0.9):
        x = x1 + (x2 - x1) * t
        m.cyl((x, y, z), (x + 1.0, y, z), R * 0.98, "gunmetal")


def _pistol(m, y, z):
    """The Sworn's heavy pistol."""
    m.box((2.6, y - 0.9, z - 1.0), (5.2, y + 0.9, z + 0.6), "furniture", chamfer=0.3)
    m.box((3.8, y - 1.15, z - 1.0), (10.0, y + 1.15, z + 1.2), "gunmetal", chamfer=0.45)
    for k in range(4):  # the slide's grooves
        m.box((4.3 + 0.55 * k, y - 0.95, z + 1.05), (4.55 + 0.55 * k, y + 0.95, z + 1.3), "gun_steel")
    m.box((7.2, y - 0.4, z + 1.1), (8.8, y + 0.4, z + 1.32), "soot")  # the ejection port
    m.cyl((10.0, y, z + 0.2), (12.0, y, z + 0.2), 0.62, "gun_steel")


def _sworn_weapon(m, kind, prone):
    """What he carries, as it lies when he stands (at z = 35)."""
    z = 35.0
    if kind == "pyre_warden":
        # the flame projector: a banded fuel body, a hose in, a heat-shrouded nozzle
        y = 3.6
        m.shell((0.6, y, z - 0.4), (11.4, y, z - 0.4), (2.5, 2.5), (2.3, 2.3), "gunmetal", p=2, ends=8)
        for x in (3.0, 8.6):
            m.cyl((x, y, z - 0.4), (x + 0.8, y, z - 0.4), 2.65, "tank_brass")
        m.box((4.6, y - 0.7, z + 1.8), (7.8, y + 0.7, z + 3.0), "gun_parkerized", chamfer=0.3)
        m.box((11.0, y - 1.6, z - 1.5), (16.0, y + 1.6, z + 1.4), "gun_parkerized", chamfer=0.5)
        m.cyl((16.0, y, z), (21.6, y, z), 1.35, "jacket")
        m.cyl((21.4, y, z), (23.0, y, z), 1.75, "gun_steel")
        m.cyl((23.0, y, z), (23.1, y, z), 1.0, "soot")
        m.capsule((14.0, y - 1.7, z - 0.4), (22.0, y - 1.5, z - 0.4), 0.4, "tank_brass")  # the pilot's gas line
        m.capsule((0.8, y + 0.4, z - 1.0), (-2.6, y + 3.6, z - 1.6), 0.8, "rubber")
    elif kind == "bastion":
        _rotary(m, 9.6, 26.6, 3.4, z, 3.7, 2.9)
    elif kind == "cannoneer":
        _rotary(m, 8.2, 22.0, 3.4, z, 2.9, 2.3)
    elif kind == "breacher":
        # the breaching gun: a heavy receiver, field coils round the barrel glowing faintly
        y = 3.3
        m.shell((-0.8, y, z - 0.3), (3.0, y, z), (0.95, 1.5), (1.1, 1.2), "furniture", p=4)
        m.box((2.0, y - 2.0, z - 1.7), (8.4, y + 2.0, z + 1.6), "gunmetal", chamfer=0.7)
        m.box((3.0, y - 1.1, z + 1.5), (6.6, y + 1.1, z + 2.6), "gun_parkerized", chamfer=0.4)
        m.box((3.6, y + 1.9, z - 1.4), (7.0, y + 4.0, z + 0.6), "gun_steel", chamfer=0.4)  # its power cell
        m.box((4.2, y + 2.4, z + 0.5), (6.4, y + 3.4, z + 0.75), "coil_dim")
        m.cyl((8.4, y, z), (19.0, y, z), 1.2, "gun_steel")
        for k in range(4):
            x = 8.9 + k * 2.5
            m.cyl((x, y, z), (x + 1.0, y, z), 2.2, "gunmetal")
            m.cyl((x + 1.0, y, z), (x + 1.5, y, z), 1.9, "coil_dim")
        for s in (-1, 1):  # rails either side of the coils
            m.box((8.2, y + s * 2.2 - 0.3, z - 0.4), (18.4, y + s * 2.2 + 0.3, z + 0.4), "gun_parkerized")
        m.cyl((18.0, y, z), (19.6, y, z), 1.9, "gun_steel")
    elif kind in ("oathblade", "blade_champion", "hw_loader_s"):
        _pistol(m, 3.6, z)
    else:
        _sworn_carbine(m, 1.5, 3.2, z)


# where each weapon is held (right hand, left hand) as he stands; the rest hold the carbine
SWORN_GRIPS = {"cannoneer": ((2.6, 5.2), (10.8, 1.2)), "bastion": ((3.2, 5.6), (13.0, 0.8)), "breacher": ((3.0, 4.6), (10.6, 1.4)),
               "pyre_warden": ((4.0, 5.2), (13.2, 1.9)), "hw_loader_s": ((4.4, 4.2), (6.6, 2.4)), "oathblade": ((4.4, 4.0), None),
               "blade_champion": ((4.4, 4.0), None)}


def sworn_soldier(m, kind, r, variant):
    """A Sworn warrior in heavy plate, standing or lying down to shoot (propped on his elbows, one
    leg straight back and the other drawn up a little). `variant` as in build()."""
    prone, deployed = (variant or "").startswith("prone"), (variant or "").endswith("set")
    leader = kind in ("champion", "blade_champion")
    blades = kind in ("oathblade", "blade_champion")
    cape = {"champion": {}, "blade_champion": {"mat": "bone_cloth"}, "oathblade": {"mat": "bone_cloth", "folds": range(3)}}.get(kind)
    k = {"pyre_warden": 1.14, "bastion": 1.18}.get(kind, 1.0)
    # the weapon and his hands on it
    rear, fore = SWORN_GRIPS.get(kind, ((5.6, 3.4), (11.2, 1.6)))
    kneel = variant in ("crouch", "set")
    rise = variant == "rise"
    dx, wz = (PRONE_WEAPON["sworn"], 6.0) if prone else RISE_WEAPON["sworn"] if rise else (KNEEL_WEAPON if kneel else 0.0, 35.0)
    hz = wz - 1.4
    grip = (0.8, 0.6, 0.0)
    if deployed:
        rear, fore = _deployed_hands(r)
        hands = (rear + (hz,), fore + (hz,))
    elif kind == "hw_gunner_s":
        # on his shoulder until it's set up; lying down, still over his shoulder and along his back
        _carried_gun(m, kind, r, "sworn", 16.5 if prone else 29.0 if rise else None)
        hands = ((14.0, 9.6, 8.0), (18.5, -3.0, 2.0)) if prone else ((12.0, 9.0, 24.0), (14.0, 1.5, 19.0)) if rise else _carry(r, "sworn")[3]
    else:
        with m.group((dx, 0, wz - 35.0)):
            _sworn_weapon(m, kind, prone)
        if fore is None:  # a blade in his off hand (drawn by the game)
            bx, by = PRONE_BLADE_HAND if prone else RISE_BLADE_HAND if rise else BLADE_HAND["sworn"]
            left, grip = (bx * r, by * r, hz), (0.9, -0.3, 0.0)
        else:
            left = (fore[0] + dx, fore[1], hz)
        hands = ((rear[0] + dx, rear[1], hz), left)
    hands = [tuple(c / k for c in h) for h in hands]
    if kneel:
        _lower(m.prims, KNEEL_DROP * k)
    n0 = len(m.prims)

    def trunk():
        if kind == "pyre_warden":
            _sworn_tanks(m)
        else:
            _sworn_pack(m, kind == "hw_loader_s")
        _sworn_torso(m, kind == "bastion")

    def shoulders():
        for s in (-1, 1):
            _sworn_pauldron(m, s, "trim_metal" if leader else "steel", 4 if kind == "bastion" else 3, "bone_plate" if blades else "plate")

    if prone:
        hip, hip_z = (-11.0 if deployed else -7.0), 5.6
        _sworn_leg(m, (hip - 2.0, -3.1, 5.0), (hip - 12.6, -4.8, 3.4), (hip - 22.0, -5.8, 2.8), (hip - 25.3, -8.3, 1.9))
        _sworn_leg(m, (hip - 1.8, 3.2, 5.0), (hip - 10.8, 7.4, 3.4), (hip - 20.0, 6.7, 2.8), (hip - 23.0, 9.5, 1.9))
        if cape is not None:
            _sworn_cape(m, hip, **cape)
        with m.group((hip, 0, hip_z), ry=82):  # chest a little off the ground
            with m.group((0, 0, -23.0)):
                trunk()
        sx = hip + 15.0
        with m.group((sx, 0, 8.2), ry=38):  # the shoulders reach forward with the arms, so their plates stand up again
            with m.group((0, 0, -38.0)):
                shoulders()
        sh, sz, reach, out, ez, neck, tilt = sx + 0.6, 7.4, 10.0, 3.6, 2.6, (sx + 2.4, 0.5, 8.6), {"ry": 24, "rz": 4}
    elif rise:
        hx, hip_z = RISE_HIP["sworn"]
        s, c = math.sin(math.radians(RISE_LEAN)), math.cos(math.radians(RISE_LEAN))
        _sworn_leg(m, (hx, -3.1, hip_z - 1.0), (5.0, -8.0, 10.0), (-3.0, -7.6, 3.0), (0.6, -8.4, 1.8))
        _sworn_leg(m, (hx, 3.2, hip_z - 2.0), (-4.4, 6.8, 3.4), (-14.4, 7.0, 2.9), (-17.8, 7.8, 1.9))
        if cape is not None:
            _sworn_cape(m, rise=True, **cape)
        with m.group((hx, 0, hip_z), ry=RISE_LEAN):
            with m.group((0, 0, -23.0)):
                trunk()
                shoulders()
        sh, sz, reach, out, ez = hx + 14.5 * s, hip_z + 14.5 * c, 9.0, 3.0, 17.0
        neck, tilt = (hx + 17.6 * s, 0.3, hip_z + 17.6 * c), {"ry": 26, "rz": 2}
    else:
        if cape is not None:
            _sworn_cape(m, **cape)
        lean = KNEEL_LEAN if kneel else 0.0
        with m.group((0, 0, 23.0), ry=lean):
            with m.group((0, 0, -23.0)):
                trunk()
                shoulders()
        fwd = math.sin(math.radians(lean))
        sh, sz, reach, out, ez, neck, tilt = 0.5 + 14.5 * fwd, 37.5, 8.0, 2.6, 33.0, (0.6 + 17.6 * fwd, 0, 40.4 if kneel else 40.6), {}
    for s, hand in ((1, hands[0]), (-1, hands[1])):
        if s < 0 and fore is None and not prone and not rise:
            el = (-1.6, -8.8, 32.0)  # the blade arm, bent at his side
        else:
            el = _elbow((sh, s * 7.3), hand, s, reach, out, ez)
        _sworn_arm(m, (sh, s * 7.3, sz), el, hand, grip if s < 0 else (1, 0, 0))
    with m.group(neck, **tilt):
        _sworn_helm(m, leader, blades)
    if kneel:
        _lower(m.prims[n0:], KNEEL_DROP)
        _sworn_leg(m, (0.0, -3.2, 12.0), (12.4, -6.0, 12.0), (11.2, -6.4, 3.2), (15.0, -7.0, 1.8))
        m.shell((11.2, -5.7, 12.9), (15.0, -6.6, 12.2), (1.9, 1.8), (1.5, 1.5), "steel", p=2, ends=3)  # the raised knee's plate
        _sworn_leg(m, (0.0, 3.2, 11.0), (1.5, 6.0, 3.6), (-9.6, 6.6, 3.0), (-13.4, 7.2, 2.0))
    if k != 1.0:
        body = m.prims[n0:]
        _scale(body, k, m.materials)


# The sword arm in two pieces, each lying along +x from its joint, that the game turns and stretches
# as he swings (scripts/soldier.gd ARM_LENGTH uses the same lengths; nothing shows of the arm
# baked into his own picture, under the shoulder plate).
ARM_LENGTH = {"sworn": (7.5, 7.5), "legion": (6.0, 6.0)}


def arm_rect(length):
    return (-3.0, -3.0, length + 3.0, 3.0)


def sword_arm(m, faction, fore):
    """The upper arm, or (fore) the forearm with its elbow and hand."""
    L = ARM_LENGTH[faction][1 if fore else 0]
    a, b = (0, 0, 33.0), (L, 0, 33.0)
    if faction == "sworn":
        if fore:
            m.capsule(a, b, 1.2, "bodysuit")
            m.shell(_at(a, b, 0.12), _at(a, b, 0.8), (1.95, 1.85), (1.35, 1.3), "plate", p=3, ends=6)
            m.shell(_at(a, b, 0.66), _at(a, b, 0.82), (1.65, 1.55), (1.75, 1.65), "gauntlet", p=2, ends=8)  # the cuff
            m.ellipsoid((0, 0, 33.3), (1.65, 1.65, 1.6), "steel")
            m.shell((L, -1.2, 33.0), (L, 1.2, 33.0), (1.35, 1.3), (1.25, 1.2), "gauntlet", p=3, ends=4)
        else:
            m.capsule(a, b, 1.35, "bodysuit")
            m.shell(_at(a, b, 0.0), _at(a, b, 0.84), (1.95, 1.85), (1.6, 1.6), "plate", p=2, ends=6)
    elif fore:
        m.shell(_at(a, b, -0.14), _at(a, b, 0.84), (1.5, 1.45), (1.2, 1.15), "coat_raider", p=2, ends=5)
        m.shell(_at(a, b, 0.12), _at(a, b, 0.72), (1.75, 1.7), (1.45, 1.4), "trench_steel", p=3, ends=6)
        m.shell((L, -1.0, 33.0), (L, 1.0, 33.0), (1.1, 1.05), (1.0, 0.95), "leather", p=3, ends=4)
    else:
        m.shell(_at(a, b, -0.1), _at(a, b, 1.1), (1.65, 1.65), (1.45, 1.45), "coat_raider", p=2, ends=4)
        for j in range(2):
            m.shell(_at(a, b, 0.05 + 0.3 * j), _at(a, b, 0.42 + 0.3 * j), (2.1 - 0.15 * j, 2.05 - 0.15 * j), (1.9 - 0.15 * j, 1.85 - 0.15 * j), "trench_steel", p=2, ends=5)


# ---------------------------------------------------------------- the Legion

def _legion_helm(m, leader=False, raider=False):
    """A steel helmet with a rolled brim over a rebreather and goggles, its origin at the base of
    the neck, facing +x. Sergeants: a brass crest."""
    m.capsule((0, 0, -1.0), (0.3, 0, 3.0), 1.5, "rubber")
    dome = "helmet_raider" if raider else "helmet"
    m.shell((-3.7, 0, 3.0), (3.5, 0, 3.3), (3.15, 0.45), (2.9, 0.4), "helmet_dark", p=2, ends=2)  # the brim
    m.shell((-3.0, 0, 4.0), (2.8, 0, 4.0), (2.55, 2.5), (2.35, 2.3), dome, p=2, ends=2)           # the dome
    if raider:  # a broad red band painted across it from ear to ear
        m.shell((-3.0, 0, 4.0), (2.8, 0, 4.0), (2.6, 2.56), (2.4, 2.36), "raider_red", p=2, ends=2, clip=(-0.32, 0.12))
    m.shell((-2.9, 0, 3.9), (2.7, 0, 3.9), (2.62, 1.0), (2.42, 1.0), "leather_dark", p=2, ends=2, clip=(-0.98, 0.7))  # its band
    if leader:
        m.shell((-2.8, 0, 6.2), (2.3, 0, 6.3), (0.42, 1.2), (0.36, 0.9), "brass", p=2, ends=4)
        m.shell((2.0, 0, 3.6), (3.3, 0, 3.4), (1.3, 0.7), (0.9, 0.4), "brass", p=2, ends=4)
    else:
        m.shell((-2.3, 0, 6.2), (1.9, 0, 6.2), (0.28, 0.42), (0.24, 0.4), dome, p=2, ends=4)
    for s in (-1, 1):  # goggles
        m.cyl((2.3, s * 1.05, 2.3), (3.5, s * 1.15, 2.1), 0.85, "rubber")
        m.cyl((3.5, s * 1.15, 2.1), (3.6, s * 1.15, 2.1), 0.62, "lens")
    m.shell((1.6, 0, 1.0), (4.5, 0, 0.4), (1.6, 1.4), (1.0, 0.95), "rubber", p=2, ends=4)  # the mask and its filter
    m.cyl((3.6, 0.9, 0.5), (4.7, 1.7, 0.2), 0.85, "helmet_dark")


def _legion_torso(m, raider, leader, prone):
    """A belted greatcoat with a short shoulder cape and turned-up collar, webbing over it."""
    coat, dark, light = ("coat_raider",) * 3 if raider else ("coat", "coat_dark", "coat_light")
    if not prone:  # the skirts hanging (lying down they go with his legs)
        m.shell((-1.2, 0, 11.0), (-0.3, 0, 25.0), (6.5, 6.0), (5.0, 3.6), dark, up=(1, 0, 0), p=3, ends=8)
        for y in (-3.4, 0.0, 3.4):  # pleats behind
            m.capsule((-6.4, y * 1.2, 11.5), (-3.6, y, 25.0), 0.7, coat)
    m.shell((0, 0, 22.0), (0, 0, 36.4), (4.9, 3.3), (5.7, 3.3), coat, up=(1, 0, 0), p=3, ends=6)
    m.shell((0.1, -6.6, 34.0), (0.1, 6.6, 34.0), (2.5, 2.3), (2.5, 2.3), coat, p=2, ends=3)
    if not raider:
        m.shell((0, 0, 30.4), (0, 0, 37.0), (6.7, 4.1), (4.6, 3.1), light, up=(1, 0, 0), p=2, ends=6)  # the shoulder cape
    m.shell((-0.1, 0, 35.6), (-0.1, 0, 38.6), (3.1, 3.0), (3.0, 2.9), dark, up=(1, 0, 0), p=2, ends=8)  # collar
    m.shell((0, 0, 24.0), (0, 0, 25.6), (5.25, 3.65), (5.25, 3.65), "leather", up=(1, 0, 0), p=3, ends=8)  # belt
    m.box((-3.95, -0.8, 23.9), (-3.4, 0.8, 25.7), "tank_brass")
    m.capsule((-3.3, 0, 26.4), (-3.3, 0, 31.0), 0.28, dark)  # the back seam
    for s in (-1, 1):
        m.shell((3.6, s * 2.4, 23.0), (3.6, s * 2.4, 26.6), (1.3, 1.1), (1.3, 1.1), "leather_dark", up=(1, 0, 0), p=4)  # ammunition pouches
        m.shell((-2.2, s * 4.6, 22.0), (-2.2, s * 4.6, 25.8), (1.2, 1.3), (1.2, 1.3), "leather_dark" if s < 0 else "olive", up=(-1, 0, 0), p=3)  # pouch, canteen
        for a, b in (((-3.9, s * 1.6, 25.6), (-3.7, s * 3.2, 32.0)), ((-3.7, s * 3.2, 32.0), (-2.2, s * 3.9, 36.0)), ((-2.2, s * 3.9, 36.0), (1.8, s * 3.8, 36.0)),
                     ((1.8, s * 3.8, 36.0), (3.7, s * 3.0, 31.5))):  # the straps of his webbing
            m.capsule(a, b, 0.42, "leather")
    if raider:  # a steel back and breast plate, a bandolier across it, and grenades on his belt
        m.shell((0, 0, 28.6), (0, 0, 36.6), (4.9, 3.75), (5.3, 3.55), "trench_steel", up=(1, 0, 0), p=4, ends=8)
        for y in (-3.6, 3.6):
            m.cyl((-3.4, y, 30.2), (-4.0, y, 30.2), 0.4, "gun_steel")
        path = [(1.6, -4.4, 36.4), (-1.8, -3.9, 36.6), (-4.1, -1.8, 32.6), (-4.2, 1.2, 29.0), (-3.6, 3.8, 26.2)]
        for a, b in zip(path, path[1:]):
            m.shell(a, b, (0.95, 0.5), (0.95, 0.5), "leather", up=(-1, 0, 0.3), p=3)
        for a, b in zip(path[1:], path[2:]):
            for t in (0.2, 0.6):
                x, y, z = _at(a, b, t)
                m.capsule((x - 0.5, y - 0.5, z - 0.4), (x - 0.5, y + 0.5, z + 0.4), 0.4, "belt_dull")
        for y in (-2.7, -1.2):
            m.shell((-4.2, y, 21.6), (-4.2, y, 24.2), (0.75, 0.75), (0.65, 0.65), "gun_parkerized", up=(-1, 0, 0), p=2, ends=3)
    elif leader:  # a red sash from shoulder to hip
        path = [(3.5, 2.8, 30.0), (2.6, 4.3, 35.6), (-2.2, 4.5, 36.3), (-4.1, 2.8, 33.0), (-4.2, -1.0, 28.6), (-3.2, -4.4, 25.4)]
        for a, b in zip(path, path[1:]):
            m.shell(a, b, (0.72, 0.5), (0.72, 0.5), "sash", up=(-1, 0, 0.4), p=2, ends=8)
        m.shell((-3.4, -4.7, 25.0), (-3.0, -5.3, 20.6), (0.8, 0.5), (1.1, 0.5), "sash", up=(-1, 0, 0), p=2)


def _legion_pack(m, kind, deployed):
    """What he carries on his back (a mortar's base plate only until it's set up)."""
    if kind.startswith("raider"):
        return
    if kind == "hw_loader":  # a crate of power cells on a carrying frame
        m.box((-8.9, -3.9, 25.6), (-3.9, 3.9, 36.8), "crate", chamfer=0.4)
        for z in (27.4, 33.6):
            m.box((-9.15, -4.1, z), (-3.8, 4.1, z + 0.9), "leather_dark")
        for k in range(3):
            y = -2.5 + k * 2.5
            m.box((-8.1, y - 0.75, 36.6), (-4.7, y + 0.75, 37.1), "cell_dim")
            m.box((-9.1, y - 0.55, 29.4), (-8.7, y + 0.55, 32.6), "cell_dim")
        return
    if kind == "hw_gunner":  # the gun's power box
        m.shell((-6.2, 0, 25.6), (-6.2, 0, 36.6), (3.6, 2.5), (3.6, 2.5), "olive", up=(-1, 0, 0), p=6, ends=10)
        for k in range(4):
            m.box((-8.95, -2.2, 27.2 + k * 1.3), (-8.4, 0.4, 27.8 + k * 1.3), "gun_steel")
        m.box((-8.95, 1.0, 27.0), (-8.5, 2.6, 31.6), "gun_parkerized")
        m.cyl((-8.8, 1.8, 34.2), (-9.0, 1.8, 34.2), 0.7, "cell_dim")
        m.cyl((-6.4, -1.4, 36.2), (-6.4, -1.4, 37.4), 1.0, "gun_steel")
        m.cyl((-6.2, 1.4, 36.4), (-6.2, 1.4, 36.9), 0.7, "cell_dim")
        m.capsule((-6.4, -1.4, 37.4), (-3.0, -4.6, 35.8), 0.45, "rubber")
        return
    m.shell((-5.6, 0, 25.4), (-5.4, 0, 35.4), (3.5, 2.3), (3.2, 2.0), "pack", up=(-1, 0, 0), p=4, ends=7)
    if kind == "mortar_gunner" and not deployed:  # the mortar's base plate slung over his pack
        with m.group((-8.0, 0.0, 31.0), ry=78):
            m.cyl((0, 0, -0.5), (0, 0, 0.5), 4.4, "gun_parkerized")
            m.cyl((0, 0, -0.9), (0, 0, 0.0), 1.3, "gun_steel")
            for a in range(3):  # the ribs under it
                with m.group(rz=a * 60):
                    m.box((-3.9, -0.3, -0.95), (3.9, 0.3, -0.4), "gunmetal")
        return
    m.shell((-6.0, 0, 31.0), (-5.6, 0, 36.2), (3.75, 2.25), (3.3, 2.0), "coat_dark", up=(-1, 0, 0), p=4, ends=6)  # the flap
    for s in (-1, 1):
        m.box((-8.45, s * 1.8 - 0.35, 28.0), (-7.4, s * 1.8 + 0.35, 34.6), "leather")
        m.box((-8.6, s * 1.8 - 0.5, 29.6), (-8.2, s * 1.8 + 0.5, 30.6), "tank_brass")
        m.shell((-5.2, s * 4.2, 25.8), (-5.2, s * 4.2, 30.6), (1.0, 1.5), (0.95, 1.4), "pack", up=(-1, 0, 0), p=3)  # side pockets
    if kind == "mortar_gunner":
        return
    # his blanket roll across the top
    m.shell((-6.2, -4.8, 36.6), (-6.2, 4.8, 36.6), (1.65, 1.6), (1.65, 1.6), "blanket_wool", p=2, ends=10)
    for s in (-1, 1):
        m.cyl((-6.2, s * 2.6 - 0.35, 36.6), (-6.2, s * 2.6 + 0.35, 36.6), 1.75, "leather_dark")
        m.cyl((-6.2, s * 4.75, 36.6), (-6.2, s * 4.85, 36.6), 0.8, "leather_dark")


def _legion_arm(m, sh, el, hand, coat, cuff, grip=(1, 0, 0)):
    """A coat sleeve, creased at the elbow, with a turned-back cuff and a gloved hand."""
    m.shell(_at(sh, el, -0.12), _at(sh, el, 1.12), (1.65, 1.65), (1.4, 1.4), coat, p=2, ends=4)
    m.shell(_at(el, hand, -0.14), _at(el, hand, 0.84), (1.5, 1.45), (1.2, 1.15), coat, p=2, ends=5)
    m.shell(_at(el, hand, 0.6), _at(el, hand, 0.86), (1.4, 1.35), (1.5, 1.45), cuff, p=2, ends=8)
    g = [c * 1.1 for c in grip]
    m.shell(tuple(hand[i] - g[i] for i in range(3)), tuple(hand[i] + g[i] for i in range(3)), (1.05, 1.0), (0.95, 0.9), "leather", p=3, ends=4)


def _legion_leg(m, hip, knee, ankle, toe, coat, tail):
    """A lying man's leg from behind: trousers, a wound puttee, a nailed boot, and half of his
    coat's skirts lying over the thigh."""
    m.shell(_at(hip, knee, -0.05), _at(hip, knee, 1.08), (2.2, 2.1), (1.65, 1.6), "trousers", p=2, ends=5)
    m.shell(_at(knee, ankle, -0.1), _at(knee, ankle, 0.62), (1.6, 1.55), (1.6, 1.55), "trousers", p=2, ends=5)
    for k in range(3):  # the puttee's turns
        t = 0.3 + 0.16 * k
        m.shell(_at(knee, ankle, t), _at(knee, ankle, t + 0.2), (1.72 - 0.1 * k, 1.68 - 0.1 * k), (1.6 - 0.1 * k, 1.56 - 0.1 * k), "puttee", p=2, ends=8)
    m.shell(_at(knee, ankle, 0.74), _at(knee, ankle, 1.12), (1.45, 1.4), (1.3, 1.35), "boot", p=2, ends=6)
    m.shell(_at(ankle, toe, -0.3), _at(ankle, toe, 1.0), (1.2, 1.3), (1.1, 0.8), "boot", p=3, ends=4)
    m.shell(_at(ankle, toe, -0.32), _at(ankle, toe, 0.16), (1.25, 1.4), (1.2, 1.35), "leather_dark", p=4, ends=6)  # the heel
    end = _at(hip, knee, 0.86)
    s = 1 if hip[1] > 0 else -1
    m.shell((hip[0] + 1.6, hip[1] * 0.85, hip[2] + 0.5), (end[0], end[1] + s * 0.3, end[2] + 0.9), (2.3, 2.0), (2.75, 1.7), tail, p=3, ends=8)


def _lumen_rifle(m, y, z):
    """Lumen rifle: wooden stock and handguard, a dark barrel, a glowing power cell, a sling."""
    m.convex([(-2.0, y - 0.7, z - 1.3), (-2.0, y + 0.7, z - 1.3), (-2.0, y - 0.7, z + 0.6), (-2.0, y + 0.7, z + 0.6),
              (2.8, y - 0.6, z - 0.7), (2.8, y + 0.6, z - 0.7), (2.8, y - 0.6, z + 0.6), (2.8, y + 0.6, z + 0.6)], "rifle_wood")
    m.box((-2.4, y - 0.75, z - 1.35), (-1.9, y + 0.75, z + 0.65), "gun_steel")  # butt plate
    m.box((2.4, y - 0.85, z - 0.8), (6.4, y + 0.85, z + 0.8), "gunmetal", chamfer=0.3)
    m.cyl((3.0, y, z + 1.35), (5.9, y, z + 1.35), 0.5, "gun_steel")  # the sight tube
    m.box((3.4, y + 0.8, z - 0.7), (5.3, y + 1.9, z + 0.4), "cell_dim", chamfer=0.2)
    m.box((3.2, y + 0.8, z - 0.8), (3.5, y + 2.0, z + 0.5), "gun_steel")
    m.shell((6.2, y, z - 0.1), (10.0, y, z), (0.85, 0.8), (0.7, 0.65), "rifle_wood", p=3, ends=8)
    m.cyl((8.9, y, z), (9.3, y, z), 0.85, "tank_brass")
    _barrel(m, 10.0, 14.3, y, z, 0.45)
    for a, b in (((-1.2, y + 0.8, z - 1.0), (2.8, y + 2.0, z - 1.4)), ((2.8, y + 2.0, z - 1.4), (9.0, y + 0.8, z - 0.6))):
        m.capsule(a, b, 0.25, "leather")


def _legion_weapon(m, kind, prone):
    """What he carries, as it lies when he stands (at z = 32.7)."""
    z = 32.7
    if kind.startswith("raider"):
        # ripper gun: short and stubby, a folding stock, a drum magazine beside it
        y = 3.3
        for dy in (-0.55, 0.55):
            m.capsule((-1.2, y + dy, z - 0.2), (2.4, y + dy, z - 0.2), 0.22, "gun_steel")
        m.capsule((-1.2, y - 0.55, z - 0.2), (-1.2, y + 0.55, z - 0.2), 0.3, "gun_steel")
        m.box((2.0, y - 1.1, z - 1.0), (6.8, y + 1.1, z + 0.95), "gunmetal", chamfer=0.4)
        m.box((2.6, y - 0.3, z + 0.9), (6.2, y + 0.3, z + 1.3), "gun_steel")
        m.cyl((4.6, y + 2.3, z - 1.6), (4.6, y + 2.3, z + 0.3), 1.65, "gunmetal")
        m.cyl((4.6, y + 2.3, z + 0.3), (4.6, y + 2.3, z + 0.55), 0.7, "gun_steel")
        m.cyl((6.8, y, z), (8.4, y, z), 0.95, "jacket")
        _barrel(m, 8.4, 10.7, y, z, 0.55)
    elif kind == "lancer":
        # the tank lance: a launch tube over his right shoulder, its shaped charge at the front
        y, z = 4.3, (z + 1.0 if prone else 38.6)
        m.cyl((-7.4, y, z), (9.0, y, z), 1.6, "olive")
        m.frustum((-8.8, y, z), (-7.2, y, z), 2.1, 1.6, "gun_parkerized", sides=14)  # the blast cone behind
        for x in (-4.6, 0.8, 7.6):
            m.cyl((x, y, z), (x + 0.8, y, z), 1.78, "gun_parkerized")
        m.box((2.4, y - 3.0, z - 0.6), (4.8, y - 1.5, z + 0.9), "gunmetal", chamfer=0.3)  # the sight
        m.cyl((4.8, y - 2.25, z + 0.15), (4.95, y - 2.25, z + 0.15), 0.5, "lens")
        m.shell((-2.6, y, z - 1.2), (0.4, y, z - 1.2), (1.9, 1.1), (1.9, 1.1), "leather_dark", p=3)  # shoulder pad
        m.frustum((9.0, y, z), (10.4, y, z), 1.5, 2.3, "warhead", sides=14)
        m.frustum((10.4, y, z), (13.6, y, z), 2.3, 0.8, "warhead", sides=14)
        m.cyl((10.1, y, z), (10.6, y, z), 2.35, "gun_steel")
        m.cyl((13.6, y, z), (14.6, y, z), 0.5, "gun_steel")
    elif kind == "gunner":
        # heavy stubber: a long receiver, a ribbed barrel jacket, a box of belted rounds on its side
        y = 3.2
        m.shell((-2.4, y, z - 0.4), (1.6, y, z), (0.85, 1.4), (0.8, 0.9), "rifle_wood", p=4)
        m.box((1.2, y - 1.3, z - 1.2), (7.0, y + 1.3, z + 1.1), "gunmetal", chamfer=0.4)
        m.box((2.2, y - 1.1, z + 1.0), (5.6, y + 1.1, z + 1.7), "gun_parkerized", chamfer=0.35)  # feed cover
        m.box((2.8, y + 1.2, z + 0.1), (5.0, y + 2.4, z + 0.9), "belt_brass")
        m.box((2.4, y + 2.0, z - 2.0), (5.4, y + 4.4, z + 0.4), "ammo_box", chamfer=0.3)
        m.cyl((7.0, y, z), (13.2, y, z), 1.0, "jacket")
        m.capsule((7.8, y - 0.9, z + 0.8), (10.0, y - 0.9, z + 0.8), 0.3, "rubber")  # carrying handle
        _barrel(m, 13.2, 17.5, y, z, 0.55)
        for s in (-1, 1):  # the bipod: spread when he lies down, else folded back under the barrel
            m.capsule((12.6, y + s * 0.5, z - 0.6), (13.6, y + s * 3.0, 32.7 - 4.6) if prone else (7.6, y + s * 0.8, z - 1.2), 0.32, "gun_steel")
    else:
        _lumen_rifle(m, 3.2, z)


def _mortar_tube(m):
    """The mortar's tube along x with its bipod folded against it, as it's carried."""
    m.cyl((0, 0, 0), (24, 0, 0), 1.35, "gun_steel")
    m.cyl((-1, 0, 0), (0, 0, 0), 1.6, "gunmetal")  # the breech cap
    m.cyl((23, 0, 0), (24.5, 0, 0), 1.65, "gunmetal")  # the muzzle ring
    m.cyl((24.5, 0, 0), (24.6, 0, 0), 1.1, "soot")
    for x in (6.0, 13.0):
        m.cyl((x, 0, 0), (x + 0.8, 0, 0), 1.6, "gun_parkerized")  # bands
    for dy in (-0.5, 0.5):  # the folded bipod
        m.capsule((4.0, 1.9 + dy, -0.6), (17.0, 1.9 + dy, -0.6), 0.35, "gunmetal")


LEGION_GRIPS = {"gunner": ((2.4, 3.9), (8.8, 2.4)), "lancer": ((3.0, 4.4), (6.6, 3.6)), "raider": ((2.6, 3.8), None),
                "raider_sgt": ((2.6, 3.8), None)}


def legion_soldier(m, kind, r, variant):
    """A Legion soldier: a belted greatcoat with a shoulder cape, webbing, pack and blanket roll
    (raiders go without, in darker coats with a bandolier), a steel helmet over a rebreather and
    goggles. Sergeants: a red sash and a brass crest. `variant` as in build()."""
    prone, deployed = (variant or "").startswith("prone"), (variant or "").endswith("set")
    raider = kind.startswith("raider")
    leader = kind in ("sergeant", "raider_sgt", "mortar_sgt")
    coat, dark, light = ("coat_raider",) * 3 if raider else ("coat", "coat_dark", "coat_light")
    rear, fore = LEGION_GRIPS.get(kind, ((2.6, 3.4), (7.8, 2.7)))
    kneel = variant in ("crouch", "set")
    rise = variant == "rise"
    dx, wz = (PRONE_WEAPON["legion"], 5.0) if prone else RISE_WEAPON["legion"] if rise else (KNEEL_WEAPON if kneel else 0.0, 32.7)
    hz = wz - 0.9
    if kind == "lancer":
        hz = wz - 0.4 if prone else wz + 4.1
    grip = (0.8, 0.6, 0.0)
    if deployed:
        rear, fore = _deployed_hands(r)
        if prone and kind == "mortar_gunner":
            rear, fore = (6.6, 5.6), (6.6, -5.6)  # either side of the base plate
        hands = (rear + (hz,), fore + (hz,))
    elif kind in ("hw_gunner", "mortar_gunner"):
        # on his shoulder until it's set up; lying down, still over his shoulder and along his back
        if kind == "hw_gunner":
            _carried_gun(m, kind, r, "legion", 11.0 if prone else 23.0 if rise else None)
        else:
            with m.group((-8.0, 5.9, 10.0) if prone else (-7.0, 5.9, 23.0) if rise else (-6.6, 5.9, 38.0)):
                _mortar_tube(m)
        hands = ((13.0, 6.6, 6.0), (15.0, -2.2, 1.4)) if prone else ((9.5, 6.4, 19.0), (11.0, 1.4, 16.0)) if rise else _carry(r, "legion")[3]
    else:
        with m.group((dx, 0, wz - 32.7)):
            _legion_weapon(m, kind, prone)
        if fore is None:  # a blade in his off hand (drawn by the game)
            bx, by = PRONE_BLADE_HAND if prone else RISE_BLADE_HAND if rise else BLADE_HAND["legion"]
            left, grip = (bx * r, by * r, hz), (0.9, -0.3, 0.0)
        else:
            left = (fore[0] + dx, fore[1], hz)
        hands = ((rear[0] + dx, rear[1], hz), left)
    if prone:
        hip = -9.6 if deployed and kind == "mortar_gunner" else -8.2 if deployed else -5.0  # (clear of the mortar's base plate)
        k = (0.8 if kind == "mortar_gunner" else 0.86) if deployed else 1.0  # (legs drawn up a little, to stay in the picture)
        _legion_leg(m, (hip - 1.0, -2.2, 4.0), (hip - 9.4 * k, -3.6, 2.6), (hip - 16.8 * k, -4.4, 2.1), (hip - 19.0 * k, -6.4, 1.4), coat, dark)
        _legion_leg(m, (hip - 1.0, 2.2, 4.0), (hip - 7.8 * k, 5.2, 2.6), (hip - 15.0 * k, 4.6, 2.1), (hip - 16.9 * k, 6.7, 1.4), coat, dark)
        with m.group((hip, 0, 4.2), ry=82):
            with m.group((0, 0, -23.0)):
                _legion_pack(m, kind, deployed)
                _legion_torso(m, raider, leader, prone)
        sx = hip + 12.0
        sh, sy, sz, reach, out, ez, neck, tilt = sx, 5.4, 6.0, 7.6, 2.8, 2.0, (sx + 1.8, 0.3, 5.8), {"ry": 26, "rz": 4}
    elif rise:
        hx, hip_z = RISE_HIP["legion"]
        s, c = math.sin(math.radians(RISE_LEAN)), math.cos(math.radians(RISE_LEAN))
        _legion_leg(m, (hx, -2.4, hip_z - 1.0), (6.0, -6.0, 8.5), (0.0, -5.8, 2.6), (3.0, -6.4, 1.4), coat, dark)
        _legion_leg(m, (hx, 2.4, hip_z - 2.0), (-1.4, 5.0, 2.8), (-10.0, 5.0, 2.4), (-12.6, 5.6, 1.4), coat, dark)
        with m.group((hx, 0, hip_z), ry=RISE_LEAN):
            with m.group((0, 0, -23.0)):
                _legion_pack(m, kind, deployed)
                _legion_torso(m, raider, leader, True)
        sh, sy, sz, reach, out, ez = hx + 11.2 * s, 5.6, hip_z + 11.2 * c, 6.8, 2.3, 14.0
        neck, tilt = (hx + 14.2 * s, 0.2, hip_z + 14.2 * c), {"ry": 28, "rz": 2}
    else:
        lean = KNEEL_LEAN if kneel else 0.0
        with m.group((0, 0, 23.0), ry=lean):
            with m.group((0, 0, -23.0)):
                _legion_pack(m, kind, deployed)
                _legion_torso(m, raider, leader, prone or kneel)
        fwd = math.sin(math.radians(lean))
        sh, sy, sz, reach, out, ez, neck, tilt = 0.2 + 11.2 * fwd, 5.7, 34.2, 6.0, 1.8, 31.4, (0.6 + 14.2 * fwd, 0, 37.0 if kneel else 37.2), {}
    for s, hand in ((1, hands[0]), (-1, hands[1])):
        if s < 0 and fore is None and not prone and not rise:
            el = (-1.4, -6.6, 30.6)  # the blade arm, bent at his side
        else:
            el = _elbow((sh, s * sy), hand, s, reach, out, ez)
        _legion_arm(m, (sh, s * sy, sz), el, hand, coat, dark if raider else light, grip if s < 0 else (1, 0, 0))
        if raider and s < 0:  # his blade arm is armoured: lames on the shoulder, a steel vambrace
            a = (sh, s * sy, sz)
            for j in range(3):
                m.shell(_at(a, el, -0.3 + 0.3 * j), _at(a, el, 0.1 + 0.3 * j), (2.25 - 0.15 * j, 2.2 - 0.15 * j), (2.05 - 0.15 * j, 2.0 - 0.15 * j), "trench_steel", p=2, ends=5)
            m.shell(_at(el, hand, 0.12), _at(el, hand, 0.72), (1.75, 1.7), (1.45, 1.4), "trench_steel", p=3, ends=6)
    with m.group(neck, **tilt):
        _legion_helm(m, leader, raider)
    if kneel:
        _lower(m.prims, KNEEL_DROP)
        # his skirts spread on the ground behind him, one knee up in front, the other foot tucked back
        m.shell((-2.6, 0, 1.5), (-0.6, 0, 14.5), (6.3, 6.0), (4.9, 3.6), dark, up=(1, 0, 0), p=3, ends=8)
        for y in (-3.4, 0.0, 3.4):
            m.capsule((-7.9, y * 1.2, 2.0), (-3.9, y, 14.0), 0.7, coat)
        _legion_leg(m, (0.4, -2.4, 11.6), (9.6, -4.7, 10.6), (8.6, -5.0, 2.6), (11.4, -5.5, 1.4), coat, dark)
        _legion_leg(m, (0.0, 2.4, 9.6), (1.6, 4.6, 2.8), (-7.8, 5.0, 2.4), (-10.6, 5.4, 1.4), coat, dark)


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


def _carry(r, faction):
    """A heavy gun on his shoulder: where it lies (y, z, how far back its butt is) and his hands
    (the right one under its front, the left across his chest on its side)."""
    L, w = HEAVY["hw_gunner" if faction == "legion" else "hw_gunner_s"][:2]
    y = (0.9 if faction == "legion" else 0.75) * r
    z = (35.0 if faction == "legion" else 42.0) + w / 2
    back = 0.85 * r
    hands = ((0.75 * r, y + 0.2 * w, z - w / 2 - 0.6), (0.95 * r, y - w / 2 - 0.4, z - 1.0))
    return y, z, back, hands


def _carried_gun(m, kind, r, faction, lying_z=None):
    """The gun on his shoulder (lying_z: how high it lies along a lying man's back)."""
    L, w, _, laser, belt = HEAVY[kind]
    y, z, back, _ = _carry(r, faction)
    z = lying_z or z
    with m.group((-back, y, z)):
        _heavy_gun(m, r + L, w, 0.0, 0.0, laser=laser, belt=belt, carry=True)


def _deployed_hands(r):
    """Where a gunner's hands go on the grips of his set-up gun, in his own frame."""
    gx = DEPLOY_BACK * r + DEPLOY_FWD
    return (gx + 2.0, 2.0 + 2.6), (gx + 3.2, 2.0 - 2.6)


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
    """variant: None: the man as he carries his weapon; "crouch": kneeling; "rise": halfway up from the ground; "set": a
    gunner kneeling back from his set-up gun, hands on its grips; "gun": that gun alone; "mortar": the set-up mortar alone; "prone" and "prone_set":
    lying down."""
    faction, r = SOLDIERS[kind]
    if variant == "mortar":
        mortar_piece(m, r)
    elif variant == "gun":
        L, w, z, laser, belt = HEAVY[kind]
        _heavy_gun(m, r + L, w, 2.0, z, laser=laser, belt=belt)
    else:
        (legion_soldier if faction == "legion" else sworn_soldier)(m, kind, r, variant)
