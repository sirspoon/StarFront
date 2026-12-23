#!/usr/bin/env python3
"""Draws the unit insignias shown when the map is zoomed out: sprites/insignia.png, one sheet of
white shapes that scripts/insignias.gd tints and stacks (so they all go out in one draw call).

    python3 tools/sprites/insignia.py     (needs pillow)

The sheet is COLS cells across, each CELL px; the order is NAMES and must match Insignias.CELLS.
To add a unit type: draw it on the 24 x 24 grid below, add its name at the end of both lists.
"""
import math
import os
from PIL import Image, ImageDraw

CELL, SS, COLS = 128, 4, 6
NAMES = ["legion_edge", "legion_rim", "legion_field", "sworn_edge", "sworn_rim", "sworn_field",
         "line", "assault", "stubber", "heavy", "lance", "mortar",
         "flame", "bastion", "tank", "carrier", "buggy", "dot",
         "block", "giant"]


class Pen:
    """Draws on a 24 x 24 grid, scaled about the cell's centre."""
    def __init__(self, scale=1.0, dy=0.0):
        self.im = Image.new("L", (CELL * SS, CELL * SS), 0)
        self.d = ImageDraw.Draw(self.im)
        self.k = CELL * SS / 24.0 * scale
        self.dy = dy

    def p(self, x, y):
        h = CELL * SS / 2
        return (h + (x - 12) * self.k, h + (y - 12 + self.dy) * self.k)

    def poly(self, pts, on=255):
        self.d.polygon([self.p(*q) for q in pts], fill=on)

    def line(self, a, b, w, on=255):
        (x0, y0), (x1, y1) = a, b
        n = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / n * w / 2, (x1 - x0) / n * w / 2
        self.poly([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], on)

    def disc(self, x, y, r, on=255):
        self.d.ellipse([self.p(x - r, y - r), self.p(x + r, y + r)], fill=on)

    def box(self, x0, y0, x1, y1, on=255):
        self.d.rectangle([self.p(x0, y0), self.p(x1, y1)], fill=on)


def legion(grow):
    """The Legion: a stamped steel plate, corners cut off."""
    a, b, c = 2.6 - grow, 21.4 + grow, 3.4 + grow * 0.4
    pen = Pen()
    pen.poly([(a + c, a), (b - c, a), (b, a + c), (b, b - c), (b - c, b), (a + c, b), (a, b - c), (a, a + c)])
    return pen


def sworn(grow):
    """The Sworn: a chapel window, a pointed arch on a flat sill."""
    pen = Pen()
    w, top, base = 8.6 + grow, 2.4 - grow * 1.6, 21.8 + grow
    spring = 14.6
    h = spring - top
    R = (w * w + h * h) / (2 * w)  # each side of the arch is part of a circle centred on the springing line
    pts = []
    for i in range(33):
        y = spring - h * i / 32
        pts.append((12 + w - R + math.sqrt(max(R * R - (spring - y) ** 2, 0)), y))
    right = [(12 + w, base)] + pts
    pen.poly(right + [(24 - x, y) for x, y in reversed(right)])
    return pen


def mark(name):
    pen = Pen(0.66, 0.6)
    if name == "line":  # crossed rifles
        for s in (1, -1):
            q = lambda x, y: (12 + (x - 12) * s, y)
            pen.line(q(5, 20), q(20, 2.5), 2.0)
            pen.line(q(3.2, 22), q(8.2, 16.2), 4.4)
            pen.line(q(9.8, 13.2), q(12.6, 16.4), 1.8)
    elif name == "assault":  # crossed blades, points up
        for s in (1, -1):
            q = lambda x, y: (12 + (x - 12) * s, y)
            pen.poly([q(6.2, 15.4), q(18.6, 3.2), q(22, 1.4), q(20.4, 5.0), q(8.6, 17.8)])
            pen.line(q(3.8, 13.6), q(10.4, 20.2), 2.0)
            pen.line(q(2.6, 21.4), q(7, 17), 2.6)
    elif name == "stubber":  # a machine gun on its bipod, belt hanging
        pen.box(1, 9.4, 7, 14.4)
        pen.box(6, 8, 15, 13)
        pen.box(14, 9.4, 23.4, 11.6)
        pen.line((16.5, 11), (13.4, 20), 1.8)
        pen.line((16.5, 11), (20.6, 20), 1.8)
        for k in range(3):
            pen.box(8.2, 14 + k * 2.5, 11.2, 15.7 + k * 2.5)
    elif name == "heavy":  # a gun with a shield on a tripod
        pen.box(0.8, 7, 9, 12)
        pen.box(9.4, 2.4, 12.6, 15.6)
        pen.box(12, 7.4, 23.4, 11)
        pen.box(20.4, 6.2, 23.4, 12.2)
        for x in (3.4, 12, 20.6):
            pen.line((11, 14.4), (x, 22.4), 2.1)
    elif name == "lance":  # a spearhead through a plate
        pen.poly([(12, 0.4), (17.2, 9.4), (13.7, 8.2), (13.7, 23), (10.3, 23), (10.3, 8.2), (6.8, 9.4)])
        for s in (1, -1):
            q = lambda x, y: (12 + (x - 12) * s, y)
            pen.poly([q(1, 12.6), q(8.6, 12.6), q(8.6, 16.6), q(1, 16.6)])
    elif name == "mortar":  # the tube, its leg and plate, a bomb leaving it
        pen.line((6, 20), (15.4, 7.6), 4.6)
        pen.line((13.4, 11.4), (18.6, 20.4), 1.9)
        pen.box(1.6, 19.6, 22, 22.2)
        pen.disc(19.2, 3.4, 2.7)
    elif name == "flame":
        pen.poly([(12.6, 0), (17.6, 6.4), (16.6, 9.6), (19, 7.6), (21, 13.6), (19.6, 19), (15.6, 22.6), (8.4, 22.6),
                  (4.2, 19), (3, 13.4), (5.6, 8), (7.6, 11), (10.4, 6.6)])
        pen.poly([(12.4, 11.4), (15.4, 16), (14.8, 19.4), (12.2, 20.8), (9.4, 19.4), (8.8, 16.4)], 0)
    elif name == "bastion":  # a battlemented tower
        for x in (3.6, 10, 16.4):
            pen.box(x, 1.6, x + 4, 6)
        pen.box(3.6, 5.4, 20.4, 9.6)
        pen.poly([(6, 9), (18, 9), (19.4, 22.4), (4.6, 22.4)])
        pen.box(10.4, 12, 13.6, 18.4, 0)
    elif name in ("tank", "carrier"):  # from the side, on tracks
        pen.d.rounded_rectangle([pen.p(0.6, 14.4), pen.p(23.4, 21.6)], radius=3.4 * pen.k, fill=255)
        for x in (4.6, 9.5, 14.5, 19.4):
            pen.disc(x, 18, 1.5, 0)
        if name == "tank":
            pen.poly([(2, 13.6), (3.4, 10.6), (20.8, 10.6), (22.6, 13.6)])
            pen.poly([(5.2, 9.8), (6.6, 4.4), (13.6, 4.4), (15.6, 9.8)])
            pen.box(13, 5.4, 24, 7.6)
        else:
            pen.poly([(1.6, 13.6), (1.6, 4.8), (16.6, 4.8), (22.8, 11), (22.8, 13.6)])
            pen.box(4.2, 7.4, 9.2, 10.4, 0)
    elif name == "giant":  # a tower of a tank: long tracks, two decks, one great gun
        pen.d.rounded_rectangle([pen.p(-0.6, 15), pen.p(24.6, 22.4)], radius=3.6 * pen.k, fill=255)
        for x in (3.4, 7.7, 12, 16.3, 20.6):
            pen.disc(x, 18.7, 1.5, 0)
        pen.poly([(0.6, 14.2), (0.6, 10.4), (20, 10.4), (23.4, 14.2)])
        for x in (4, 8, 12, 16):
            pen.box(x, 11.6, x + 1.6, 13.2, 0)
        pen.poly([(3, 9.6), (4.4, 2), (12.6, 2), (15, 9.6)])
        pen.box(12, 3.6, 22, 7.4)
        pen.box(21, 2.6, 24.4, 8.4)
    elif name == "buggy":  # two big wheels, a roll cage and a gun
        for x in (5.4, 18.6):
            pen.disc(x, 17.6, 4.6)
            pen.disc(x, 17.6, 1.7, 0)
        pen.poly([(2, 12.2), (22.6, 12.2), (20.6, 9.4), (4, 9.4)])
        pen.box(9.4, 12, 14.6, 17)
        pen.line((8, 10), (10, 4.6), 1.8)
        pen.box(9, 3.6, 13.6, 6.4)
        pen.box(13, 4.1, 23, 5.9)
    return pen


def cell(name):
    if name.endswith(("_edge", "_rim", "_field")):
        side, part = name.split("_")
        grow = {"edge": 1.1, "rim": 0.0, "field": -1.6}[part]
        return (legion if side == "legion" else sworn)(grow)
    if name == "dot":
        pen = Pen()
        pen.disc(12, 12, 10)
        return pen
    if name == "block":
        pen = Pen()
        pen.box(0, 0, 24, 24)
        return pen
    return mark(name)


def main():
    rows = -(-len(NAMES) // COLS)
    alpha = Image.new("L", (COLS * CELL, rows * CELL), 0)
    for i, n in enumerate(NAMES):
        im = cell(n).im.resize((CELL, CELL), Image.LANCZOS)
        alpha.paste(im, (i % COLS * CELL, i // COLS * CELL))
    out = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
    out.putalpha(alpha)
    path = os.path.join(os.path.dirname(__file__), "..", "..", "sprites", "insignia.png")
    out.save(path)
    bg = Image.new("RGBA", alpha.size, (60, 66, 50, 255))
    return Image.alpha_composite(bg, out)


if __name__ == "__main__":
    import sys
    sheet = main()
    if len(sys.argv) > 1:
        sheet.save(sys.argv[1])  # a copy on a dark ground, to look at
