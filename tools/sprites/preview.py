#!/usr/bin/env python3
"""A quick look at baked vehicles: each hull with its turret on, on a ground colour, with its
wreck beside it, and the same at the size the game shows it at zoom 1.

    python3 tools/sprites/preview.py out.png [names ...]   (default: every vehicle)
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vehicles import GUN_RECT, VEHICLES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = os.path.join(ROOT, "sprites")
PX = 6  # pixels a map unit in the baked images
TURRET_AT = {"outrider": (-2.72, 0.0)}  # pivots off the hull's centre (Vehicle.SPRITES turret_at)
MOUNTS = {"vigil": [("stubber", 22, 9), ("twin", 4, 17.4), ("twin", 4, -17.4)], "drudge": [("stubber", 10, -7)], "pilgrim": [("rotor", 8, 0)],
          "verdict": [("rotor", 18, -13), ("mass", -3, 19), ("mass", -3, -19)]}  # GameData.VEHICLES


def compose(name, wreck=False, ang=25.0, frame=0):
    v = VEHICLES[name]
    hr = v["hull_rect"]
    h = Image.open(os.path.join(S, "%s_%s.png" % (name, "wreck" if wreck else "hull"))).convert("RGBA")
    fw = int(round((hr[2] - hr[0]) * PX))
    h = h.crop((frame * fw, 0, (frame + 1) * fw, h.height))
    pad = 30 * PX
    W, H = fw + 2 * pad, h.height + 2 * pad
    img = Image.new("RGBA", (W, H), (74, 70, 62, 255))
    sh = Image.new("RGBA", h.size, (0, 0, 0, 0))
    sh.putalpha(h.getchannel("A").point(lambda a: a * 0.45))
    img.alpha_composite(sh, (pad + 6 * PX, pad + 7 * PX))
    if "wheel" in v and not wreck:  # the front wheels, steering a little
        wr = v["wheel_rect"]
        w = Image.open(os.path.join(S, name + "_wheel.png")).convert("RGBA")
        w = w.crop((0, 0, int((wr[2] - wr[0]) * PX), w.height)).rotate(-20, expand=True, resample=Image.BICUBIC)
        for y in (-10.0, 10.0):  # Vehicle.SPRITES wheel_at
            img.alpha_composite(w, (int(pad + (10.2 - hr[0]) * PX - w.width / 2), int(pad + (y - hr[1]) * PX - w.height / 2)))
    img.alpha_composite(h, (pad, pad))
    for gun, mx, my in MOUNTS.get(name, []) if not wreck else []:
        g = Image.open(os.path.join(S, "vgun_%s.png" % gun)).convert("RGBA")
        img.alpha_composite(g, (int(pad + (mx + GUN_RECT[0] - hr[0]) * PX), int(pad + (my + GUN_RECT[1] - hr[1]) * PX)))
    if "turret" in v and not (wreck and name == "outrider"):
        tr = v["turret_rect"]
        t = Image.open(os.path.join(S, "%s_%s.png" % (name, "wreck_turret" if wreck else "turret"))).convert("RGBA")
        ox, oy = TURRET_AT.get(name, (0.0, 0.0))
        cx, cy = pad + (ox - hr[0]) * PX, pad + (oy - hr[1]) * PX
        big = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        big.alpha_composite(t, (int(cx + tr[0] * PX), int(cy + tr[1] * PX)))
        big = big.rotate(-(ang + (40 if wreck else 0)), center=(cx, cy), resample=Image.BICUBIC)
        sh = Image.new("RGBA", big.size, (0, 0, 0, 0))
        sh.putalpha(big.getchannel("A").point(lambda a: a * 0.5))
        img.alpha_composite(sh, (int(3 * PX), int(4 * PX)))
        img.alpha_composite(big)
    return img


def main():
    out = sys.argv[1]
    names = sys.argv[2:] or list(VEHICLES)
    rows = []
    for n in names:
        a, b = compose(n), compose(n, wreck=True)
        small = a.resize((a.width // PX * 2, a.height // PX * 2), Image.LANCZOS)
        rows.append((a, b, small))
    W = max(a.width + b.width + s.width for a, b, s in rows) + 40
    H = sum(a.height for a, _, _ in rows) + 10 * len(rows)
    sheet = Image.new("RGBA", (W, H), (30, 30, 30, 255))
    y = 0
    for a, b, s in rows:
        sheet.alpha_composite(a, (0, y))
        sheet.alpha_composite(b, (a.width + 20, y))
        sheet.alpha_composite(s, (a.width + b.width + 40, y))
        y += a.height + 10
    sheet.save(out)


if __name__ == "__main__":
    main()
