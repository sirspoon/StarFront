#!/usr/bin/env python3
"""A quick look at a baked vehicle: the hull with its turret on, on a ground colour, at full
size and at the sizes the game shows it (zoom 1 and 2), plus the normal map.

    python3 tools/sprites/preview.py vigil out.png [turret_degrees]
"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = os.path.join(ROOT, "sprites")
PX = 4  # pixels a map unit in the baked images
RECTS = {"vigil": ((-34, -21, 34, 21), (-20, -17, 50, 17))}


def compose(name, hull="hull", turret="turret", ang=0.0, frame=0, normal=False):
    hr, tr = RECTS[name]
    suf = "_n" if normal else ""
    h = Image.open(os.path.join(S, "%s_%s%s.png" % (name, hull, suf))).convert("RGBA")
    fw = (hr[2] - hr[0]) * PX
    h = h.crop((frame * fw, 0, (frame + 1) * fw, h.height))
    t = Image.open(os.path.join(S, "%s_%s%s.png" % (name, turret, suf))).convert("RGBA")
    pad = 40 * PX
    W, H = fw + 2 * pad, h.height + 2 * pad
    bg = (128, 128, 255, 255) if normal else (74, 70, 62, 255)
    img = Image.new("RGBA", (W, H), bg)
    if not normal:  # the ground shadow
        sh = Image.new("RGBA", h.size, (0, 0, 0, 0))
        sh.putalpha(h.getchannel("A").point(lambda a: a * 0.45))
        img.alpha_composite(sh, (pad + 6 * PX, pad + 7 * PX))
    img.alpha_composite(h, (pad, pad))
    # the turret: pivot at the hull's (0, 0)
    cx, cy = pad - hr[0] * PX, pad - hr[1] * PX
    big = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    big.alpha_composite(t, (int(cx + tr[0] * PX), int(cy + tr[1] * PX)))
    big = big.rotate(-ang, center=(cx, cy), resample=Image.BICUBIC)
    if not normal:
        sh = Image.new("RGBA", big.size, (0, 0, 0, 0))
        sh.putalpha(big.getchannel("A").point(lambda a: a * 0.35))
        img.alpha_composite(sh, (int(2.5 * PX), int(3.5 * PX)))
    img.alpha_composite(big)
    return img


def main():
    name, out = sys.argv[1], sys.argv[2]
    ang = float(sys.argv[3]) if len(sys.argv) > 3 else 25.0
    full = compose(name, ang=ang)
    nrm = compose(name, ang=ang, normal=True)
    wreck = compose(name, "wreck", "wreck_turret", ang + 40)
    z1 = full.resize((full.width // PX, full.height // PX), Image.LANCZOS)
    z2 = full.resize((full.width // 2, full.height // 2), Image.LANCZOS)
    W = full.width * 2 + 20
    sheet = Image.new("RGBA", (W, full.height * 2 + 20), (30, 30, 30, 255))
    sheet.alpha_composite(full, (0, 0))
    sheet.alpha_composite(nrm, (full.width + 20, 0))
    sheet.alpha_composite(wreck, (0, full.height + 20))
    sheet.alpha_composite(z2, (full.width + 20, full.height + 20))
    sheet.alpha_composite(z1, (full.width + 40 + z2.width, full.height + 20))
    sheet.save(out)


if __name__ == "__main__":
    main()
