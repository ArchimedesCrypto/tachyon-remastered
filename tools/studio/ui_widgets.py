"""Clean-room 4x drawings of the 26 E13 widget sheets.

Run python -m tools.studio.ui_widgets to rebuild every plate. Each cell is drawn
from hand-placed shapes in source texel coordinates; nothing here reads the game.
"""
from collections import namedtuple
from pathlib import Path
from zlib import crc32

import numpy as np
from PIL import Image

from tools.studio.icons import S, Studio, ellipse, rect, tint

OUTPUT = Path(__file__).resolve().parents[2]/"assets/studies/ui_widgets/r01"
SCALE = 4


class Cell(Studio):
    """The icon bench at any cell size, with fixed grain across an animation."""

    def __init__(self, width, height, seed):
        self.w, self.h = width*S, height*S
        self.px = np.zeros((self.h, self.w, 4))
        self.x = ((np.arange(self.w)+.5)/S)[None]
        self.y = ((np.arange(self.h)+.5)/S)[:, None]
        self.rng = np.random.default_rng(crc32(seed.encode()))
        self.grain = self.noise(2.2, .3)*.5 + self.noise(.5, .5)*.5
        self.mottle = self.noise(4, 3)*.6 + self.noise(1.2, 1.2)*.4

    def noise(self, sx, sy):
        shape = int(self.h/S/sy)+2, int(self.w/S/sx)+2
        field = Image.fromarray(self.rng.uniform(-1, 1, shape).astype("float32"))
        return np.asarray(field.resize((self.w, self.h), Image.Resampling.BICUBIC), float)

    def paint(self, points, color, rough=.1, soft=0.):
        mask = self.mask(points)
        if soft:
            mask = self.blur(mask, soft)
        value = 1+rough*(self.mottle+.6*self.grain)
        self.over(np.asarray(tint(color))*value[..., None], mask)

    def glow(self, color, amount):
        """Add light inside what is already opaque."""
        self.px[..., :3] = np.minimum(
            255, self.px[..., :3]+np.asarray(tint(color))*(amount*self.px[..., 3]/255)[..., None])


# Selection frames --------------------------------------------------------

def bracket(p, outer, inner):
    """Two-texel tab outline with a clipped lower corner; the inside stays clear."""
    x, y = p.x, p.y
    edge = np.minimum.reduce(np.broadcast_arrays(
        x, y, 139-x, 60-y, ((139-x)*12.7+(60-y)*12-12*12.7)/np.hypot(12.7, 12)))
    k = np.clip((edge-.55)/.9, 0, 1)[..., None]
    color = np.asarray(tint(outer))*(1-k) + np.asarray(tint(inner))*k
    # A fine lit crease keeps the wide 4x stroke from reading as flat fill.
    color = color+38*np.exp(-((edge-.62)/.2)**2)[..., None]
    p.over(color, (edge >= 0) & (edge < 2))


def tab(outer, inner):
    def draw(p, frame):
        if frame in (1, 2):
            bracket(p, *((outer, inner) if frame == 1 else ("#ffffff", "#d6d6d6")))
    return draw


def monitor(width, height):
    def draw(p, frame):
        color = np.asarray(tint("#ffff00" if frame % 2 else "#00ff00"))
        edge = np.minimum.reduce(np.broadcast_arrays(p.x, p.y, width-p.x, height-p.y))
        p.over((0, 0, 0), edge >= 0)
        p.glow("#ffff00" if frame % 2 else "#00ff00", .09*np.exp(-np.maximum(edge-1, 0)/.5)*(edge >= 1))
        shade = .93+.07*np.cos((edge-.5)*np.pi*2)
        p.over(color*shade[..., None], (edge >= 0) & (edge < 1))
    return draw


# Console glass -----------------------------------------------------------

LEDS = {"G": ("#243f04", "#5f6b5c"), "D": ("#152604", "#263f06"), "T": ("#0f2424", "#34504e"),
        "V": ("#1b1d3a", "#50598a"), "C": ("#2f4c62", "#8cbcd8"), "A": ("#22324a", "#54788e"), "R": ("#341914", "#8c5048"),
        "O": ("#3a220c", "#82603a"), "B": ("#170d0a", "#3c2620"), "W": ("#28342c", "#5c675e")}
# SCR lamps are (kind, x, y, rx, ry[, frames]); no frame list means always lit.
CONSOLES = {
    "SCR1_SPR": ([(12.8, 2), (17.2, 2), (22, 5), (28, 9), (30.2, 12.2), (29.8, 15), (26, 26), (21.2, 41),
                  (19.3, 46), (14.2, 46), (2.6, 38.8), (1.9, 36), (6, 24), (10, 10)], (
        ("G", 20.4, 11.2, 1.3, 1.25), ("G", 16.3, 14.8, 1.05, .95), ("G", 24.4, 12.4, .75, 1.5),
        ("G", 23.8, 14.5, .85, 1.4), ("D", 25.5, 10.4, 2.4, .3), ("T", 10.5, 17.2, .85, .95),
        ("D", 29.3, 13.6, .5, .6), ("C", 22.5, 27.5, .95, 1.9), ("A", 21.5, 32.2, .75, 1.1),
        ("V", 20.7, 38, .8, 1.2), ("W", 20.4, 42.9, .45, .8), ("W", 7.8, 29.4, 1.05, .35),
        ("V", 7, 31.7, .95, 1), ("W", 7.4, 32.5, .5, .5), ("T", 6.4, 23.8, .4, .8),
        ("G", 18.2, 18.3, 1.45, 1.35, (0,)), ("G", 18.1, 18.4, .95, .9, (1,)), ("D", 17.6, 18.4, .7, .6, (2,)),
        ("W", 8.7, 27.4, 1.15, .36, (1, 2, 3)), ("W", 9.3, 25.4, 1.15, .36, (2, 3)),
        ("W", 10, 23.4, 1.15, .36, (3,)), ("D", 15.2, 33.4, .7, .7, (0, 2)), ("G", 15.1, 33.5, 1.4, 1.2, (1, 3)))),
    "SCR2_SPR": ([(12, 5), (18, 5), (24, 9), (30, 13.4), (31.1, 16.6), (30, 21.5), (26.6, 29.5), (23.9, 37),
                  (22, 42), (20.2, 45), (17, 45), (13, 43), (2.8, 36.6), (1.9, 34), (5, 25), (9, 13)], (
        ("V", 20.3, 11.3, 1.25, 1.35), ("V", 19.6, 9.4, .75, .6), ("V", 22.8, 9.4, 1.1, .5), ("V", 19.2, 15, 1.1, 1.2),
        ("V", 19.2, 21.3, .95, 1.05), ("V", 19.2, 27.6, 1.05, .9), ("V", 18.9, 32.6, .75, .85),
        ("A", 18.3, 35.9, .95, .9), ("A", 10.2, 40.6, 1.1, 1.2), ("V", 15, 41.6, .7, .9), ("A", 14.9, 43.2, .7, .5),
        ("B", 12.2, 16, 1.2, 1, (0,)), ("R", 12.2, 16, 1.45, 1.1, (1,)),
        ("W", 27.5, 20.9, 1.3, .8, (0,)), ("G", 27.4, 21.1, .9, .6, (1,)))),
    "SCR3_SPR": ([(16, 9), (9, 11.2), (5.4, 13.8), (3.2, 17.4), (1, 23), (0, 26.4), (0, 40), (8.3, 40),
                  (11, 34), (12.6, 29), (14.2, 25), (16, 21.8)], (
        ("D", 10.3, 15.6, .8, .55), ("G", 14.6, 16.3, 1.4, .5), ("G", 11, 18.6, .95, .8), ("G", 10.1, 20.7, .8, .8),
        ("W", 15.4, 21.6, .5, .8), ("D", 14.4, 23.3, .45, .5), ("T", 1.9, 26, .7, 1.1), ("T", 3.5, 33.4, .7, .6),
        ("G", 5, 38.4, 1.05, 1.3), ("W", 6.9, 39.5, 1.1, .4), ("T", 1.6, 39.5, .8, .4), ("T", 11.6, 31, .4, .7),
        ("G", 11, 26.8, 1, 1.1, (0,)), ("G", 9, 30.7, 1.15, 1, (0, 1)), ("D", 8.4, 29.8, .6, .7, (2,)),
        ("G", 7, 34.7, 1.2, 1.1, (0, 1, 2)))),
    "SCR4_SPR": ([(16, 3), (13, 3), (6, 5), (3.6, 7.4), (2, 11), (0, 19), (0, 28), (2.8, 28), (3.3, 27),
                  (9, 27), (11.2, 23.4), (13, 19), (14.2, 13), (16, 9)], (
        ("T", 9, 8.7, .9, .9), ("V", 7, 12.9, .75, .7), ("V", 5.3, 17, .5, .9), ("V", 7.3, 22.9, .8, .85),
        ("T", 2.6, 21.7, .8, 1.3), ("R", 13.3, 13.4, .45, 1), ("R", 13.3, 16.8, .5, 1.1), ("B", 11.7, 17.8, 1.1, 1.1),
        ("R", 12.4, 19.6, .45, .8), ("R", 11, 21.5, .9, .55), ("B", 10.6, 14.6, .7, .7, (1,)),
        ("O", 8.5, 15.3, 1.7, 1.25, (2,)), ("O", 8.8, 15.4, 1.85, 1.35, (3,)), ("A", 5, 16.5, 1.4, .8, (3,)))),
    "SCR5_SPR": ([(18, 3), (20, 3), (20, 5), (19, 5.4), (19, 11), (18, 16), (17, 19), (15.6, 21), (11.2, 21.1),
                  (11, 22), (5, 22), (5, 17.4), (6, 14), (6, 10.4), (8, 7), (12, 5)], (
        ("O", 17, 9, 1.3, .75), ("V", 8.5, 13, .5, 1.05), ("V", 7.5, 14.4, .55, .7), ("V", 16.6, 14.5, 1.2, .4),
        ("V", 13.5, 16.9, .6, .95), ("T", 12.4, 18.9, .75, .8), ("B", 12, 6.7, 1, .7), ("B", 18.6, 3.9, .5, .8),
        ("B", 18.5, 6.6, .4, .8), ("V", 12.5, 14, .35, .8, (0, 3)),
        ("O", 12, 9.1, 1.15, 1, (0,)), ("O", 12, 13.1, 1.15, 1, (1,)),
        ("O", 11, 17.1, 1.15, 1, (2,)), ("O", 10.1, 20.1, 1.15, 1, (3,)))),
    "SCR6_SPR": ([(13, 0), (24, 0), (24, 24), (9, 24), (6.3, 20.6), (6, 17), (9, 9), (11, 4)], (
        ("R", 23.2, 3.4, .7, 1.1), ("R", 22.9, 6.6, .95, 1.3), ("V", 14.4, 11.3, 1.25, 1.15), ("V", 9.9, 9.8, .7, .8),
        ("V", 10.2, 15.5, .95, .5), ("W", 13, 20.6, 1.2, 1.4),
        ("V", 20.1, 15.4, .85, 3.2, (0,)), ("R", 20, 13.8, .9, 2, (1,)), ("V", 19.9, 17.1, .8, .8, (1,)),
        ("B", 20, 18.9, .7, .5, (1,)))),
}


def key(x, y, rx, ry, lean):
    """A squared-off lens that leans with the panel."""
    turn = np.linspace(0, 2*np.pi, 49)[:-1]
    u, v = (np.sign(f)*abs(f)**.62 for f in (np.cos(turn), np.sin(turn)))
    return [(x+rx*a-lean*ry*b, y+ry*b+.57*lean*rx*a) for a, b in zip(u, v)]


def console(name):
    outline, lamps = CONSOLES[name]
    lean = 0 if name == "SCR6_SPR" else .28

    def draw(p, frame):
        shape = outline
        if name == "SCR3_SPR" and frame == 3:  # The last frame is one row taller.
            shape = [(x, 41 if y == 40 else y) for x, y in outline]
        soft = p.blur(p.mask(shape), .32)
        mask = np.clip(soft*7-3.7, 0, 1)
        p.over(tint("#282d2e"), mask)
        # A narrow worn lip surrounds near-black smoked glass.
        face = np.clip(p.blur(mask, .24)*3-1.75, 0, 1)*mask
        sheen = np.clip(1-(p.x*.35+p.y)/(p.h/S), 0, 1)
        p.over(np.stack([sheen, sheen*1.4, 8.5+sheen*3], -1), face)
        if not lean:
            p.over(tint("#142404"), mask*(p.x > 23.35)*(p.y > 9.8))
        for lamp in lamps:
            kind, x, y, rx, ry = lamp[:5]
            if len(lamp) > 5 and frame not in lamp[5]:
                continue
            rim, core = LEDS[kind]
            body = p.mask(key(x, y, rx, ry, lean))*mask
            p.glow(rim, .45*p.blur(body, .55))
            p.over(tint(rim), body)
            heart = np.clip(p.blur(body, min(rx, ry, .9)*.36)*2.4-1.15, 0, 1)
            p.over(tint(core), heart*body)
            p.over(tint(core, 1.45), p.blur(p.mask(key(x-rx*.1, y-ry*.3, rx*.42, ry*.2, lean)), .08)*.55*body)
    return draw


# Scanning wall displays --------------------------------------------------

SCAN = "#17a41a"


def scan(p, glass, wires, frame, level, tilt, left, field, wire="#2c8a34"):
    """A bright line wipes down the plot. The part it has not reached is blank."""
    y = p.y-level+tilt*(p.x-left)
    above = np.clip(-y*2+.5, 0, 1) if frame else np.ones_like(y)
    mask = p.mask(glass)
    plot = np.zeros_like(mask)
    for w, a, *lines in wires:
        plot = np.maximum(plot, a*p.mask(*lines, width=w))
    heat = np.exp(-np.maximum(-y, 0)/5)*(.45 if frame else 0)
    p.glow(wire, mask*plot*above*(.4+heat))
    if frame:
        p.glow(field, mask*np.clip(y*2+.5, 0, 1)*(.55+.75*np.exp(-np.maximum(y, 0)/4)))
        power = 1.25 if frame == 7 else .85  # The sweep flares as it lands.
        p.glow(SCAN, mask*power*(.26*np.exp(-(y/1.7)**2)+.5*np.exp(-(y/.68)**4)))
        p.glow("#59e85a", mask*power*.26*np.exp(-(y/.22)**2))
    p.glow("#0d2a0e", mask*.12*(.5+.5*np.cos(p.y*np.pi*4)))


def rusted(p, frame):
    p.paint(rect(0, 0, 32, 44), "#1f1b16", .13)
    p.ink([(0, .15), (32, .15)], .3, "#2a2620", .7)
    p.ink([(14.5, 0), (14.5, 3.6)], .14, "#0f0c09", .8)
    p.ink([(0, 38.6), (3, 38)], .14, "#100d0a", .7)
    # Right wall, scuffed where the bracket is fixed.
    p.paint([(29, 0), (32, 0), (32, 44), (29, 44)], "#1d1915", .15)
    p.paint([(28.2, 25), (32, 25.4), (32, 29.6), (29, 30)], "#2a2014", .2, .3)
    p.paint([(29, 31), (31.6, 31), (30.8, 36.6), (28.4, 36.6)], "#2c2114", .2, .3)
    p.paint([(24, 43), (32, 42.6), (32, 44), (24, 44)], "#2a2013", .15, .15)
    p.paint([(29, 40), (31.4, 40), (31.4, 43), (28.6, 43)], "#241c12", .15, .25)
    p.plate(rect(30, 31, 32, 32.9, .15), paint="#7a5932", bevel=.35, rim=.15)
    for x, y in ((2.5, 21.4), (14.5, 2.4), (26.5, 2.4)):
        p.over(tint("#3a2d1d"), p.blur(p.mask(ellipse(x, y, .55)), .12))
    # Recess: lintel, stepped reveal on the right and the lower return.
    p.paint([(3.6, 3.6), (28.6, 3.2), (28.6, 42.4), (23, 38), (3, 38)], "#110f0d", .12)
    p.paint([(23.6, 16.8), (28, 16.4), (27.4, 21.6), (24, 22.4)], "#17120c", .15, .4)
    p.paint([(23, 25), (25, 27), (26, 39), (21, 38), (22.6, 34)], "#19130d", .15, .3)
    p.paint([(3.6, 3.7), (28.8, 3.2), (28.8, 4.6), (23, 9.6), (23, 6), (3.6, 6)], "#070707", .1)
    p.ink([(28.3, 4), (28.3, 42)], .7, "#0b0a09", .95)
    p.ink([(28.9, 4), (28.9, 24)], .16, "#332c24", .6)
    p.paint([(20.4, 37), (23, 37), (28, 42), (26.6, 42.2)], "#281f14", .15, .2)
    p.paint([(0, 38), (20.6, 38), (27, 43), (0, 43)], "#1d1a16", .12)
    p.ink([(3, 38.1), (20.6, 38.1)], .22, "#383128", .5)
    glass = [(4, 5.6), (22.9, 5), (23, 31), (22, 37), (3, 37.4), (3.1, 20), (3.8, 14)]
    p.over((2, 4, 2), p.mask(glass))
    level = 9.6+4.42*(frame-1)
    drawn = np.clip((level-p.y)/2, 0, 1) if frame else 1
    p.glow("#0c160c", p.blur(p.mask([(4, 10), (13, 10), (13, 15), (3.6, 15)]), .2)*.75*drawn)
    p.glow("#080e08", p.blur(p.mask([(3, 15), (15, 14), (15, 22), (3, 22)]), .2)*.8*drawn)
    wires = ((.5, .9, [(12.5, 6), (12.5, 10)], [(19.4, 5.8), (19.4, 28.6)], [(3, 21.4), (14.5, 21.4)],
              [(3, 31.3), (13, 31.2), (23, 30.4)], [(14.4, 20.6), (14.4, 27)], [(8.5, 31), (8.5, 37.4)],
              [(3, 28.4), (12.6, 28.4)], [(12.5, 24), (12.5, 29)], [(20.5, 28), (20.5, 36.8)]),
             (.42, .62, [(22.3, 5.4), (21.4, 14), (21.5, 24)], [(18.4, 9.4), (16.4, 16), (16.4, 18), (14.4, 20.6)],
              [(4, 14.6), (13, 14.6)], [(6, 10.4), (13, 10.2)], [(13.4, 15.8), (13.4, 18)], [(13.5, 31.2), (13.5, 37.4)],
              [(18.4, 30.8), (18.4, 37)], [(9.5, 21.6), (9.5, 26)], [(6.5, 23), (6.5, 25.6)], [(18.4, 22), (22, 24.6)],
              [(5.4, 28.8), (5.6, 31)], [(20, 9), (22.4, 9)]),
             (.36, .5, [(5, 32), (8.5, 35), (11.4, 32.4)], [(17.4, 13), (18, 22)], [(10, 21.6), (12.4, 28)],
              [(9, 34.6), (12.4, 34.4)], [(4, 36.4), (12, 36)], [(15, 24), (19, 25)]))
    scan(p, glass, wires, frame, level, .012+.004*frame, 13, "#071f06")


def ledge(p, frame):
    p.paint(rect(0, 0, 32, 42), "#030503", .05)
    p.paint([(0, 0), (32, 0), (32, .9), (13, 2), (0, 3)], "#1b1711", .15, .12)
    p.paint([(20, 0), (32, 0), (32, 1), (20, 1.5)], "#0e0c09", .1, .5)
    p.paint([(0, 1), (4.8, 1), (4.8, 2.7), (0, 3.1)], "#2f2416", .15, .15)
    p.ink([(0, 3.1), (13, 2.1), (32, 1)], .2, "#2e281f", .35)
    p.ink([(12, 6.5), (21, 6.2), (29, 5.4)], .5, "#0a0a0a")
    # Side reveals with a darker return next to the glass.
    p.paint([(0, 8), (4.4, 7.8), (6, 12), (6, 25), (5, 35), (3.4, 42), (0, 42)], "#0e0e0e", .07)
    p.paint([(4, 8), (4.6, 8), (6.2, 12), (6.2, 27), (5, 35), (4, 35)], "#0a0a0a", .06, .15)
    p.paint([(32, 3.8), (31, 4.6), (24.8, 11), (24.8, 33), (30.4, 39), (24, 42), (32, 42)], "#0a0a0a", .07)
    p.paint([(32, 4), (30.9, 4.8), (30.9, 42), (32, 42)], "#0e0e0e", .06, .1)
    p.ink([(24.9, 11), (31.2, 4.5)], .18, "#202020", .6)
    glass = [(6, 8.6), (21, 8.2), (22, 7.4), (25, 7.8), (25, 31.8), (24, 33), (9, 34.6), (6, 35.4)]
    p.over((2, 5, 2), p.mask(glass))
    # The room's warm light catches the lower half of the pane.
    haze = p.blur(p.mask([(6, 21.6), (14, 19.4), (20, 16), (25, 14.4), (25, 36), (6, 36)]), .55)*p.mask(glass)
    p.glow("#15140c", haze*(.88+.12*p.mottle))
    p.glow("#05130a", p.mask([(6, 15.4), (18, 15), (9, 21.6), (6, 22)])*.5)
    wires = ((.46, .8, [(15.5, 8.2), (15.5, 16)], [(9.6, 15.5), (9.6, 12.5), (15.5, 12.5)], [(6, 15.6), (15.5, 15.6)],
              [(21.5, 7.4), (21.5, 15)]),
             (.4, .5, [(21.5, 15), (21.4, 28), (22.4, 33)], [(23.7, 10), (22, 12.4), (20.4, 15.6), (17, 20.8)],
              [(24, 8), (23.6, 20), (23.4, 27)], [(16.4, 18), (16.4, 33.6)], [(12.5, 21.4), (12.5, 27)],
              [(7, 21.8), (14, 20.8), (17, 20.6)], [(6, 29.4), (12, 29.2)], [(12, 26.2), (16.4, 26.2)],
              [(6.6, 27), (11, 33.4)], [(9.4, 25), (9.4, 29)], [(16.4, 28.2), (24, 27.4)], [(11.4, 34), (11.4, 30.4), (14, 29)]),
             (.34, .34, [(7, 24.4), (24, 22.6)], [(8, 9), (8, 14)], [(18.8, 13), (19, 24)], [(13.6, 22), (14.4, 33)],
              [(6.4, 31.6), (15, 31)], [(19, 27), (19, 33)]))
    level = 11.1+3.55*(frame-1)
    scan(p, glass, wires, frame, level+.8, .095, 6, "#0a2108", "#257030")
    # Brushed grey sill, seen from above.
    sill = [(5.6, 35), (9, 34.2), (16, 33.2), (24.6, 33), (30, 38.4), (29.8, 39), (23.4, 39.3), (15, 40.2), (9, 41.1), (6, 42), (3.7, 42)]
    p.paint(sill, "#3f3f3f", .045)
    p.glow("#0c0c0c", p.mask(sill)*np.clip((p.y-34)/8, 0, 1)*.4)
    p.ink([(5.6, 35.1), (9, 34.3), (16, 33.3), (24.6, 33.1)], .22, "#5a5c58", .7)
    p.ink([(24.7, 32.8), (30.2, 38.5)], .55, "#1b1510")
    p.ink([(30, 39), (23.4, 39.4), (15, 40.3), (9, 41.2), (6, 42.1)], .4, "#262320")


# Slot machine ------------------------------------------------------------

NUMERALS = {
    "SLT_SPR1": ("#4e4164", [(3, 2.55), (8.6, 2.55), (8.6, 18)]),
    "SLT_SPR2": ("#4b4061", [(-2, 2.55), (12.25, 2.55), (12.25, 8.2), (2.15, 8.6), (2.15, 14.3), (14.8, 14.3)]),
    "SLT_SPR3": ("#4a3f5f", [(-2, 2.55), (12.25, 2.55), (12.25, 8.35), (1, 8.35)],
                 [(1, 8.35), (12.25, 8.35), (12.25, 14.35), (-2, 14.35)]),
}


def numeral(name):
    ground, *paths = NUMERALS[name]

    def draw(p, frame):
        value = 1+.035*p.mottle+.02*p.grain
        base = np.asarray(tint(ground))*value[..., None]
        if name == "SLT_SPR2":
            base = base*(1-.05*np.clip(p.x-13, 0, 2)/2)[..., None]
        elif name == "SLT_SPR3":
            base = base*(1+.3*np.clip((p.x-12)/4, 0, 1)*np.clip(1.2-abs(p.y-9)/22, 0, 1))[..., None]
        p.over(base, np.ones((p.h, p.w)))
        # Round neon tube, darker above and left, hotter towards the foot.
        best = np.full((p.h, p.w), 99.)
        light = np.zeros_like(best)
        for path in paths:
            r = 1.5
            pts = []
            for i, q in enumerate(path):
                if i in (0, len(path)-1):
                    pts.append(q)
                    continue
                a, b = np.array(path[i-1], float), np.array(path[i+1], float)
                c = np.array(q, float)
                u, v = (a-c)/np.hypot(*(a-c)), (b-c)/np.hypot(*(b-c))
                for t in np.linspace(0, 1, 9):
                    pts.append(tuple((1-t)**2*(c+u*r)+2*t*(1-t)*c+t*t*(c+v*r)))
            for i, (a, b) in enumerate(zip(pts, pts[1:])):
                dx, dy = b[0]-a[0], b[1]-a[1]
                t = ((p.x-a[0])*dx+(p.y-a[1])*dy)/(dx*dx+dy*dy)
                beyond = np.maximum(-t, t-1)*np.hypot(dx, dy)
                t = np.clip(t, 0, 1)
                ox, oy = p.x-a[0]-t*dx, p.y-a[1]-t*dy
                d = np.hypot(ox, oy)
                tips = [q for j, q in ((0, a), (len(pts)-2, b)) if i == j]
                if any(0 < q[0] < 16 and 0 < q[1] < 16 for q in tips):
                    d = np.where(beyond > 0, np.maximum(d, 1.6+beyond), d)  # Square end.
                take = d < best
                best = np.where(take, d, best)
                light = np.where(take, (ox*.75+oy)/1.75, light)
        p.over(tint("#1d6a28"), np.clip((2.35-best)/.75, 0, 1)*.62)
        body = np.clip((1.82-best)/.18, 0, 1)
        heat = np.clip(.5+.5*light+.012*(p.y-6)+.05*np.clip(p.y-12, 0, 4), 0, 1.25)
        color = np.stack([np.interp(heat, (.55, .8, 1.1), (0, 45, 150)),
                          np.interp(heat, (0, .5, .72), (126, 222, 255)),
                          np.interp(heat, (.55, .8, 1.1), (0, 45, 150))], -1)
        shine = np.exp(-((light-.42)/.13)**2)*body*.38
        p.over(color, body)
        p.over((226, 255, 226), shine)
    return draw


# Accent at the outer edge, the band behind it and the foot highlight.
REELS = (("#5206a6", "#2c0a58", "#53229a"), ("#8604a2", "#430c56", "#822398"),
         ("#07708c", "#123450", "#246f8c"), ("#08910e", "#12401f", "#218232"))


def reels(left, right, link):
    """Two neon reel surrounds and their link. An open side runs into the next sheet."""
    def draw(p, frame):
        accent, middle, foot = (np.asarray(tint(c)) for c in REELS[frame])
        dark = np.asarray(tint("#1b1138" if frame < 2 else "#151430"))
        lines = .5+.5*np.cos(p.y*np.pi)  # The original's two-texel raster.
        for x0, x1, holes, ends in (left, right):
            inside = (p.x >= x0) & (p.x < x1) & ~((p.x >= holes[0]) & (p.x < holes[1]) & (p.y >= 8) & (p.y < 68))
            sides = [p.y, 76-p.y] + ([p.x-x0] if ends[0] else []) + ([x1-p.x] if ends[1] else [])
            edge = np.minimum.reduce(np.broadcast_arrays(*sides))
            bottom = np.clip((edge-(76-p.y)+.35)/.35, 0, 1)
            k = np.clip(edge/8, 0, 1)
            ramp = np.stack([np.interp(k, (0, .13, .45, .92), (accent[c], accent[c]*.84, middle[c], dark[c]))
                             for c in range(3)], -1)
            low = np.stack([np.interp(k, (0, .5, .7, .95), (foot[c]*.92, foot[c]*.76, middle[c]*.95, dark[c]))
                            for c in range(3)], -1)
            color = ramp*(1-bottom[..., None])+low*bottom[..., None]
            color = color*(1-(.3*lines*np.clip(k*1.8, 0, 1))[..., None])
            color += (accent*.3+8)*np.exp(-((edge-.45)/.2)**2)[..., None]
            color += (accent*.22+6)*np.exp(-((edge-7.72)/.16)**2)[..., None]
            p.over(color, inside)
        x0, x1 = link
        v = p.y-35
        near = np.minimum(p.x-x0, x1-p.x)
        reach = np.clip((near+3.2)/3.2, 0, 1)*((v >= 0) & (v < 8))
        color = np.stack([np.interp(v, (0, 1, 2.6, 4, 5.4, 8), (accent[c], accent[c]*.8, accent[c]*.68, foot[c]*.86,
                                                              foot[c], foot[c]*1.03)) for c in range(3)], -1)
        color = color + (accent*.3+8)*np.exp(-((v-.45)/.2)**2)[..., None]
        color = color + (foot*.35+10)*np.exp(-((v-7.5)/.2)**2)[..., None]
        p.over(np.broadcast_to(color, (p.h, p.w, 3)), np.broadcast_to(reach, (p.h, p.w)))
    return draw


# Panel lamps -------------------------------------------------------------

# Size, lens centre, radii, housing, then (rim, glass, core) unlit and lit.
LIGHTS = {
    "LGT1_SPR": ((5, 5), (2.5, 2.35), (1.75, 1.85), "#141214", ("#38190f", "#583013", "#56491f"), ("#8a2410", "#ea6204", "#f8b432")),
    "LGT2_SPR": ((3, 3), (1.4, 1.5), (1.05, 1.1), "#0c1015", ("#11283a", "#1c4256", "#26586e"), ("#154a70", "#2290dc", "#62c4ff")),
    "LGT3_SPR": ((4, 3), (1.98, 1.5), (1.6, 1.12), "#1c1610", ("#352810", "#5e5222", "#6c602e"), ("#6e4c14", "#c89a22", "#f4d048")),
    "LGT4_SPR": ((4, 3), (1.9, 1.6), (1.3, 1.15), "#15120f", ("#33270f", "#695f2a", "#776c34"), ("#7a5316", "#f0be2c", "#ffec62")),
    "LGT5_SPR": ((3, 6), (1.4, 2.9), (.95, 2.3), "#100f1a", ("#171c4a", "#20457a", "#2c5f74"), ("#1814a0", "#1450ff", "#48ccff")),
    "LGT6_SPR": ((4, 4), (2, 2), (1.05, 1.1), "#181c1d", ("#220d0e", "#3a0f10", "#4c1716"), ("#54161a", "#a40a0c", "#d8241c")),
}


def light(name):
    (width, height), (x, y), (rx, ry), case, *states = LIGHTS[name]

    def draw(p, frame):
        rim, glass, core = states[frame]
        p.paint(rect(0, 0, width, height), case, .16)
        p.glow("#0c0e10", np.clip(1-p.y/1.2, 0, 1)*(p.x < width)*(p.y < height)*.6)
        if frame:
            p.glow(rim, p.blur(p.mask(ellipse(x, y, rx, ry)), .55)*.6*(p.x < width)*(p.y < height))
        p.over(tint("#060607"), p.mask(ellipse(x, y, rx+.22, ry+.22))*.75)
        p.over(tint(rim), p.mask(ellipse(x, y, rx, ry)))
        p.over(tint(glass), p.blur(p.mask(ellipse(x, y+.05, rx*.76, ry*.76)), .1))
        p.over(tint(core), p.blur(p.mask(ellipse(x, y+(0 if frame else -.25), rx*.4, ry*.42)), .16)*.95)
        p.over((255, 246, 232), p.blur(p.mask(ellipse(x-rx*.3, y-ry*.5, .24, .15)), .07)*(.55 if frame else .2))
        if name == "LGT6_SPR":
            # Its two colour-key texels are open notches beside the lens.
            p.px[(p.x[0] >= 3) & ((p.y >= 2) & (p.y < 3))] = 0
    return draw


# Sheets ------------------------------------------------------------------

Sheet = namedtuple("Sheet", "width height step frames draw")
SHEETS = {
    "AGLDSPR7": Sheet(256, 256, 60, 4, tab("#fbe900", "#cebf00")),
    "GGLDSPR7": Sheet(256, 256, 60, 4, tab("#e98a00", "#c07200")),
    "GLD_SPR7": Sheet(256, 256, 60, 4, tab("#c500ea", "#9900b6")),
    "GLD_SPR1": Sheet(32, 256, 50, 4, monitor(19, 50)),
    "GLD_SPR2": Sheet(32, 128, 22, 4, monitor(22, 22)),
    "GLD_SPR3": Sheet(128, 256, 40, 4, monitor(78, 40)),
    "GLD_SPR4": Sheet(64, 512, 66, 4, monitor(45, 66)),
    "SCR1_SPR": Sheet(32, 256, 48, 4, console("SCR1_SPR")),
    "SCR2_SPR": Sheet(32, 128, 48, 2, console("SCR2_SPR")),
    "SCR3_SPR": Sheet(16, 256, 48, 4, console("SCR3_SPR")),
    "SCR4_SPR": Sheet(16, 128, 32, 4, console("SCR4_SPR")),
    "SCR5_SPR": Sheet(32, 128, 24, 4, console("SCR5_SPR")),
    "SCR6_SPR": Sheet(32, 64, 24, 2, console("SCR6_SPR")),
    "BSC1_SPR": Sheet(32, 512, 44, 8, rusted),
    "BSC2_SPR": Sheet(32, 512, 42, 8, ledge),
    "SLT_SPR1": Sheet(16, 16, 16, 1, numeral("SLT_SPR1")),
    "SLT_SPR2": Sheet(16, 16, 16, 1, numeral("SLT_SPR2")),
    "SLT_SPR3": Sheet(16, 16, 16, 1, numeral("SLT_SPR3")),
    "SLT_SPR4": Sheet(256, 512, 76, 4, reels((0, 102, (8, 94), (1, 1)), (127, 178, (135, 178), (1, 0)), (102, 127))),
    "SLT_SPR5": Sheet(256, 512, 76, 4, reels((0, 51, (0, 43), (0, 1)), (77, 178, (85, 171), (1, 1)), (51, 77))),
    "LGT1_SPR": Sheet(8, 18, 5, 2, light("LGT1_SPR")),
    "LGT2_SPR": Sheet(4, 8, 3, 2, light("LGT2_SPR")),
    "LGT3_SPR": Sheet(4, 8, 3, 2, light("LGT3_SPR")),
    "LGT4_SPR": Sheet(4, 8, 3, 2, light("LGT4_SPR")),
    "LGT5_SPR": Sheet(4, 16, 6, 2, light("LGT5_SPR")),
    "LGT6_SPR": Sheet(4, 8, 4, 2, light("LGT6_SPR")),
}


def render(name):
    sheet = SHEETS[name]
    plate = Image.new("RGBA", (sheet.width*SCALE, sheet.height*SCALE))
    for frame in range(sheet.frames):
        # One seed per sheet keeps still surfaces still between frames.
        cell = Cell(sheet.width, sheet.step, name)
        sheet.draw(cell, frame)
        plate.paste(cell.finish(), (0, frame*sheet.step*SCALE))
    return plate


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name in SHEETS:
        render(name).save(OUTPUT/(name.lower()+".png"), optimize=True)


if __name__ == "__main__":
    main()
