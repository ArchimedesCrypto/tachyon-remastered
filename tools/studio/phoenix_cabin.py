"""Phoenix 52 forward cabin. Render with Blender in factory-startup background mode.

A broad canopy hoop crosses the top corners of the view. A lower arch frames
the nose glass, and a small hooded instrument head stands between the rolled
side rails.
"""

from math import cos, pi, sin
from pathlib import Path
from random import Random
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.galspan_render import frame_camera, render
from tools.studio.bulkhead import Band, eye, stud
from tools.studio.cabin import (
    Plane,
    area,
    collection,
    curve,
    cut,
    facing,
    finish,
    frame,
    knob,
    loft,
    oval,
    palette,
    slab,
    studio,
    tube,
)

# The canopy leans a little to port in the pilot's view, so both halves are traced.
RIM = (
    (-325, 323, 0.49),
    (-218, 233, 0.52),
    (-123, 157, 0.55),
    (-35, 94, 0.58),
    (49, 44, 0.60),
    (132, 8, 0.62),
    (218, -14, 0.63),
    (311, -21, 0.63),
    (404, -12, 0.63),
    (490, 11, 0.61),
    (573, 48, 0.60),
    (657, 98, 0.57),
    (744, 161, 0.55),
    (838, 237, 0.52),
    (943, 327, 0.49),
)
CROWN = (
    (-484, 263, 0.39),
    (-341, 157, 0.42),
    (-218, 69, 0.45),
    (-107, -2, 0.48),
    (-3, -56, 0.50),
    (97, -96, 0.52),
    (199, -119, 0.53),
    (309, -127, 0.53),
    (420, -118, 0.53),
    (522, -93, 0.52),
    (622, -53, 0.50),
    (725, 3, 0.48),
    (835, 74, 0.45),
    (957, 162, 0.42),
    (1097, 267, 0.39),
)
FLANGE = (
    (-545, 284, 0.39),
    (-323, 116, 0.43),
    (-203, 33, 0.46),
    (-96, -34, 0.49),
    (4, -86, 0.51),
    (102, -124, 0.53),
    (202, -146, 0.54),
    (309, -153, 0.55),
    (417, -144, 0.54),
    (517, -121, 0.53),
    (615, -83, 0.51),
    (715, -30, 0.49),
    (821, 37, 0.46),
    (939, 120, 0.43),
    (1155, 288, 0.39),
)
# Outer edge, fold and inner edge of the lower arch.
ARCH = (
    ((168, 471, 1.46), (194, 432, 1.49), (212, 411, 1.51), (230, 392, 1.53), (249, 377, 1.55), (269, 365, 1.56)),
    ((178, 471, 1.46), (194, 445, 1.48), (211, 424, 1.50), (229, 405, 1.52), (248, 389, 1.54), (269, 377, 1.55)),
    ((184, 474, 1.53), (199, 450, 1.55), (216, 430, 1.57), (233, 412, 1.58), (251, 396, 1.60), (271, 385, 1.61)),
)
PEAK = (
    ((291, 357.5, 1.57), (316, 355, 1.57), (341, 357.5, 1.57)),
    ((291, 370, 1.55), (316, 367, 1.56), (341, 370, 1.55)),
    ((292, 377.5, 1.62), (316, 375, 1.62), (340, 377.5, 1.62)),
)
AXIS = 316


def swept(points, scale=1.0, steps=4):
    return [Vector(p) for p in curve([tuple(eye(*p, scale)) for p in points], steps)]


def hoop():
    collection("01  |  Canopy hoop")
    rng = Random(52)
    band = Band(swept(RIM), swept(CROWN))
    band.plate("Hoop core", "Seal", 0, 1, 0, 1, 6, 0, -1.2)
    # Seams fall at every other vertex of the frame, offset from the crown.
    seams = [i / 28 for i in range(1, 29, 3)]
    for a, b in zip(seams, seams[1:]):
        gap, wide = 0.0012, b - a
        band.plate("Rolled rim", "Teal steel", a + gap, b - gap, 0.0, 0.075, 5, 1.2, 0.8)
        band.plate("Rim groove", "Channel", a, b, 0.075, 0.13, 2, 0, -0.6)
        tone = rng.choice(("Teal steel", "Teal steel", "Teal dark"))
        band.plate("Hoop plate", tone, a + gap, b - gap, 0.13, 1.0, 3, 0.7)
        band.plate("Rim bead", "Rubbed teal", a + gap, b - gap, 0.13, 0.155, 1.4, 0.3, 0.9)
        # A pressed keystone with a rubbed border fills each plate.
        outline = [(a + wide * u, t) for u, t in ((0.10, 0.28), (0.90, 0.28), (0.76, 0.83), (0.24, 0.83))]
        inside = [(a + wide * u, t) for u, t in ((0.165, 0.325), (0.835, 0.325), (0.725, 0.785), (0.275, 0.785))]
        cover(band, "Keystone border", "Rubbed teal", outline, 1.6, 0.4, 1.0)
        cover(band, "Keystone field", tone, inside, 1.6, 0.4, 1.7)
        band.plate("Keystone stiffener", "Teal dark", a + wide * 0.36, a + wide * 0.64, 0.53, 0.57, 1.4, 0.5, 2.6)
        for u in (0.05, 0.95):
            for t in (0.2, 0.4, 0.6, 0.8, 0.94):
                stud(band, a + wide * u, t, 0.8, material="Rubbed teal")
        for u in (0.3, 0.5, 0.7):
            stud(band, a + wide * u, 0.21, 0.7, material="Rubbed teal")
            stud(band, a + wide * u, 0.92, 0.7, material="Rubbed teal")
    flange = Band(swept(CROWN), swept(FLANGE))
    for i in range(14):
        flange.plate("Crown flange", "Teal dark", i / 14 + 0.001, (i + 1) / 14 - 0.001, 0, 1, 3, 0.6)


def cover(band, name, material, outline, thick, width, lift):
    """Bend a four-sided cover along the hoop."""
    a, b, c, d = outline
    rings = []
    for i in range(9):
        k = i / 8
        near = (a[0] + (b[0] - a[0]) * k, a[1])
        far = (d[0] + (c[0] - d[0]) * k, d[1])
        rings.append([band.at(*near, lift), band.at(*far, lift), band.at(*far, lift - thick), band.at(*near, lift - thick)])
    return loft(name, material, rings, width)


def arch():
    collection("02  |  Nose arch")
    lines = []
    for port, peak in zip(ARCH, PEAK):
        starboard = [(2 * AXIS - x, y, d) for x, y, d in reversed(port)]
        lines.append(swept((*port, *peak, *starboard), 0.7, 6))
    crown, fold, throat = lines
    face, inner = Band(crown, fold), Band(fold, throat)
    face.plate("Arch core", "Seal", 0, 1, 0, 1, 3, 0, -1)
    stops = [0, 0.16, 0.33, 0.5, 0.67, 0.84, 1]
    for a, b in zip(stops, stops[1:]):
        face.plate("Arch face", "Brushed teal", a + 0.001, b - 0.001, 0, 1, 2.4, 0.7)
        for s in (a + 0.012, b - 0.012):
            stud(face, s, 0.5, 0.42, material="Rubbed teal")
    inner.plate("Inner core", "Seal", 0, 1, 0.2, 0.95, 1.2, 0, -0.6)
    for i in range(14):
        a, b = i / 14, (i + 1) / 14
        inner.plate("Inner arch plate", "Rubbed teal" if i % 2 else "Brushed teal", a + 0.0016, b - 0.0016, 0.05, 0.72, 2, 0.35)
        wide = b - a
        inner.plate("Inner arch pad", "Brushed teal", a + wide * 0.22, b - wide * 0.22, 0.18, 0.55, 1, 0.3, 0.7)
        inner.plate("Inner arch rim", "Rubbed teal", a + 0.0016, b - 0.0016, 0.76, 1.0, 2, 0.4, 0.3)


def rails():
    scale = 0.7
    for side in (-1, 1):
        collection("03  |  Port rail" if side < 0 else "04  |  Starboard rail")
        if side < 0:
            top = (-325, 323, 0.49), (176, 468, 1.46), (182, 472, 1.53), (262, 453, 2.12)
            foot = (-398, 519, 0.45), (170, 516, 1.49), (170, 516, 1.49), (259, 479, 2.01)
        else:
            top = (943, 327, 0.49), (456, 469, 1.46), (450, 473, 1.53), (365, 453, 2.12)
            foot = (995, 518, 0.46), (452, 516, 1.48), (452, 516, 1.48), (368, 479, 2.01)
        for i in (0, 2):
            face = Band([eye(*p, scale) for p in top[i : i + 2]], [eye(*p, scale) for p in foot[i : i + 2]])
            face.plate("Rail core", "Seal", 0, 1, 0, 1, 8, 0, -1.5)
            # A padded teal roll above the grey service panels.
            count = 5 if i == 0 else 2
            for k in range(count):
                a, b = k / count + 0.001, (k + 1) / count - 0.001
                rings = []
                for m in range(7):
                    s = a + (b - a) * m / 6
                    rings.append([roll(face, s, h) for h in range(12)])
                loft("Padded rail", "Teal pad", rings)
            face.plate("Rail shadow", "Channel", 0, 1, 0.37, 0.44, 2, 0, 0.2)
            plates = 4 if i == 0 else 2
            for k in range(plates):
                a, b = k / plates + 0.0015, (k + 1) / plates - 0.0015
                wide = b - a
                face.plate("Service face", "Grey steel", a, b, 0.44, 1, 3, 0.7, 0.4)
                box = [(a + wide * u, t) for u, t in ((0.27, 0.54), (0.73, 0.54), (0.86, 1.0), (0.14, 1.0))]
                cover(face, "Hatch gap", "Seal", box, 0.8, 0, 0.7)
                box = [(a + wide * u, t) for u, t in ((0.285, 0.56), (0.715, 0.56), (0.84, 1.0), (0.16, 1.0))]
                cover(face, "Hatch", "Grey steel", box, 1.6, 0.4, 1.4)
                for u in (0.05, 0.95):
                    for t in (0.52, 0.72):
                        stud(face, a + wide * u, t, 0.8, 0.4, "Rubbed teal")
                for u in (0.33, 0.67):
                    stud(face, a + wide * u, 0.63, 0.7, 1.4, "Rubbed teal")


def roll(face, s, h):
    """One point on the rounded section of the padded rail."""
    a = pi * h / 11
    t = 0.18 - 0.19 * cos(a)
    return face.at(s, t, 7 * sin(a) ** 0.7 if 0 < h < 11 else -1)


def head():
    collection("05  |  Instrument head")
    # The hood and its dark face stay clear of the open glass below the arch.
    dash = Plane((313, 440, 1.07), (380, 440, 1.07), (313, 503, 1.0))
    outline = [(262, 453), (278, 446), (292, 431), (336, 431), (350, 446), (365, 453), (372, 520), (255, 520)]
    slab("Hood shell", "Teal pad", dash, outline, 26, 1.6, -0.6)
    slab("Hood brow", "Channel", dash, [(292, 431), (336, 431), (340, 435.4), (288, 435.4)], 2.4, 0.7, 0.6)
    body = curve([(269, 520), (272, 480), (276, 463), (284, 452), (297, 443), (314, 439)], 5)
    body = [*body, *[(628 - x, y) for x, y in reversed(body[:-1])]]
    slab("Instrument body", "Charcoal", dash, body, 5, 0.9, 1.6)
    x, y = 313.6, 454.8
    for rx, ry, k, tone, lift in ((19.6, 14.6, 0.93, "Rubbed teal", 3.0), (18.2, 13.5, 0.93, "Seal", 2.6)):
        frame("Scope bezel", tone, dash, oval(x, y, rx, ry), oval(x, y, rx * k, ry * k), 3, 0.35, lift)
    slab("Scope glass", "Well", dash, oval(x, y, 17, 12.6), 1, 0, 1.9)
    # Faint fixed marks lie under the live scope.
    rng = Random(9)
    for v, h in ((y - 5.6, 7.4), (y + 3.2, 6.2)):
        slab("Scope mark", "Amber low", dash, cut(x + 0.6, v, 1.1, h, 0.1), 0.2, 0, 2.05)
    slab("Scope mark", "Amber low", dash, cut(x + 7.4, y - 6.4, 1.1, 6.2, 0.1), 0.2, 0, 2.05)
    tones = ("Amber low", "Amber low", "Amber low", "Blue low", "Red low")
    for i in range(44):
        row, a = i % 11 - 5, rng.uniform(-0.86, 0.72)
        span = 15.4 * (1 - (row / 6.2) ** 2) ** 0.5
        w = rng.choice((1.1, 1.9, 2.8))
        slab("Scope mark", rng.choice(tones), dash, cut(x + span * a, y + row * 1.95 - 0.4, w, 0.8, 0.1), 0.2, 0, 2.05)
    # Open lamp wells sit either side of the scope, stacked with red segments.
    for s in (-1, 1):

        def side(u, v):
            return (x + s * u, v)

        well = [side(28, 462.4), side(39.2, 465.6), side(41, 500), side(27, 500)]
        slab("Lamp well rim", "Slate", dash, [side(27.2, 461.2), side(40, 464.8), side(42, 500), side(26.2, 500)], 1.2, 0.3, 2.1)
        slab("Lamp well", "Well", dash, well, 0.8, 0, 2.2)
        for row in range(9):
            v, u = 465.6 + row * 2.05, 28.4
            while u < 37.8:
                w = rng.choice((1.4, 2.2, 3.2))
                if u > 34 and row == 0:
                    break
                tone = rng.choice(("Red", "Red low", "Red low", "Amber low", "Seal"))
                ends = sorted((side(u, 0)[0], side(min(u + w, 39.2), 0)[0]))
                slab("Lamp segment", tone, dash, cut(ends[0], v, ends[1] - ends[0], 1.35, 0.15), 0.4, 0.08, 2.5)
                u += w + 0.5
    slab("Tell-tale", "Red", dash, cut(x - 28.4, 456.6, 2.2, 2.2, 0.5), 0.8, 0.2, 2.2)
    tube("Body seam", "Seal", [dash.at(290.6, v, 1.7) for v in (452, 466, 500)], 0.45)
    for u in (299, 308.6, 318.2, 327.8):
        slab("Blank key", "Slate", dash, cut(u - 2.6, 474.4, 5.2, 3.2, 0.6), 1.6, 0.3, 2.4)
    knob(dash, 313.6, 485, 3.6)
    ring = [oval(313.6, 485, r, r * 0.86, 40) for r in (5.8, 4.7)]
    frame("Selector ring", "Red", dash, *ring, 1, 0.15, 2.4)
    # Close the dark gap between the head and the ends of the rails.
    shade = [(259, 462), (369, 462), (400, 520), (228, 520)]
    slab("Head shade", "Well", facing(1.56), shade, 2, 0)


def assemble(aspect="4:3"):
    palette()
    finish("Teal steel", (0.066, 0.094, 0.092), 0.55, 0.46, 0.85, 0.6)
    finish("Teal dark", (0.046, 0.066, 0.065), 0.5, 0.48, 0.85, 0.55)
    finish("Rubbed teal", (0.125, 0.155, 0.148), 0.7, 0.42, 0.7, 0.5)
    finish("Brushed teal", (0.074, 0.090, 0.086), 0.45, 0.54, 0.7, 0.5)
    finish("Teal pad", (0.017, 0.033, 0.033), 0.1, 0.52, 0.7, 0.2)
    finish("Grey steel", (0.17, 0.173, 0.182), 0.45, 0.5, 0.75, 0.55)
    finish("Channel", (0.013, 0.018, 0.018), 0.3, 0.55, 0.5, 0.35)
    hoop()
    arch()
    rails()
    head()
    studio("Phoenix 52", (0.050, 0.058, 0.066), 1.1, -0.2)
    frame_camera(aspect)
    area("Canopy light", (0.92, 0.97, 1), (0, 0.30, -0.05), (0, -0.2, -0.9), 5.5, 0.5, 0.24)
    for side in (-1, 1):
        tone = (1, 0.95, 0.88) if side < 0 else (0.84, 0.92, 1)
        area("Hoop return", tone, (-0.12 * side, -0.02, -0.12), (0.30 * side, 0.16, -0.5), 2.2, 0.24)
        area("Rail light", tone, (0.1 * side, 0.12, -0.16), (0.26 * side, -0.2, -0.6), 0.9, 0.2)
    area("Arch return", (0.92, 0.97, 1), (0, -0.24, -0.62), (0, -0.15, -1.1), 1.1, 0.4, 0.12)
    for side in (-1, 1):
        area("Nose rail light", (0.95, 0.97, 1), (0.1 * side, 0.1, -0.5), (0.18 * side, -0.4, -1.1), 0.5, 0.15)
    area("Head light", (0.95, 0.97, 1), (-0.15, 0.10, -0.62), (0, -0.30, -1.05), 1.3, 0.2)


if __name__ == "__main__":
    render(assemble)
