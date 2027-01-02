"""E14.3 Bora and Fringe comm loops.

python -m tools.studio.portraits_bora_fringe render all
python -m tools.studio.portraits_bora_fringe compare --archive PATH

Only compare reads the retail archive. Outlines use the original 128-unit window
for registration. Heights, lenses and lamps use the shared 896-unit relief rig.
"""

import argparse
from functools import partial
import io
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import comm_factions, portraits
from tools.studio.comm_insignia import bora_bars, galspan, shoulder
from tools.studio.comm_kit import (
    BLACK,
    GUNMETAL,
    RUBBER,
    STEEL,
    Eye,
    beam,
    eyebrow,
    flesh,
    louvres,
    pilot_lights,
    stripe,
    suit,
    void,
    wall,
)
from tools.studio.relief import Sheet, bump, ellipsoid, plane, ramp

# Translation and neck rotation relative to the first frame. The cabin stays fixed.
POSES = {
    "bernspk": ((4, -2, 0.002, -0.006), (5, 0, -0.013, 0.004), (5, 2, -0.016, 0.019)),
    "borafsp": ((2, -2, -0.007, 0.003), (4, 3, -0.015, 0.015), (3, 4, -0.013, 0.018)),
    "boramsp": ((4, 1, -0.012, -0.006), (5, 4, -0.015, 0.008), (4, 4, -0.013, 0.017)),
    "bosdspk": ((-4, -1, 0.009, 0.006), (-5, 1, 0.012, 0.011), (-6, 3, 0.009, 0.018)),
    "celspek": ((-1, 0, 0.011, -0.004), (-4, 0, 0.014, 0.001), (0, 1, -0.004, 0.019)),
    "mishspk": ((1, -1, -0.01, 0.004), (0, 6, 0.001, 0.025), (-4, 3, -0.005, 0.026)),
    "obuspk": ((-2, 0, 0.01, -0.003), (1, 1, -0.005, 0.024), (2, 2, -0.01, 0.032)),
}
NAMES = tuple(f"{speaker}{k}" for speaker in POSES for k in range(1, 5))
LOCAL = portraits.LOCAL
SHEET = LOCAL / "wave12b_bora_fringe_compare.png"


def pts(*points):
    return np.asarray(points, float) * 7


def obu(rig):
    """Sol flight gear in a dim cabin with a warm pool of light on the right."""
    comm_factions.solcom(rig)
    for obj in rig.scene.objects:
        if obj.type == "LIGHT":
            obj.data.energy *= 0.24 if obj.visible_diffuse else 0.21
        elif obj.name.startswith("Harness lamp"):
            obj.data.materials[0].node_tree.nodes["Glow"].inputs[1].default_value = 0.12
    rig.lamp((1190, 530, 1120), (600, 540, 160), (1, 0.8, 0.59), 535, 530, gloss=False)
    for obj in rig.head.children:
        if obj.name == "Breather":
            obj.scale.z = 1.075
            obj.location.z = 0.2
        elif obj.name == "Crown strip":
            obj.location.z = -0.06
    rig.tube(
        [(570, 819, 40), (635, 771, 75), (744, 672, 100), (810, 646, 90)],
        35,
        rig.finish((0.035, 0.052, 0.059), 0.3, 0.43),
        11,
        0.08,
        head=False,
    )


def plate(rig, s, name, seed, skirt=50, head=True):
    s.age(seed, wear=0.52, scratches=18)
    rig.add(s, name, skirt, head=head)


def uniform(rig, y, color, trim, seed, patch=None):
    """Pressure suit, ribbed neck seal and shoulder padding."""
    suit(
        rig,
        pts((-5, y + 15), (22, y + 4), (68, y), (101, y - 4), (133, y + 1), (133, 134), (-4, 134)),
        ellipsoid(465, 910, 540, 348, 108, -115),
        color,
        seed,
        13,
    )
    neck = Sheet(
        pts((34, y - 16), (98, y - 16), (94, y + 9), (75, y + 16), (48, y + 14), (34, y + 8)),
        ellipsoid(460, 655, 270, 322, 100, -14),
        14,
    )
    neck.coat(RUBBER, 0.3, 0.47)
    for i in range(4):
        h = y - 3 + i * 4
        neck.groove(pts((34, h - 5), (63, h), (96, h - 4)), 5, 9, True)
    plate(rig, neck, "Neck bellows", seed + 2, head=False)
    for x in (0, 128):
        sign = 1 if x == 0 else -1
        h = y + (5 if x == 0 else 0)
        pad = [(x + sign * a, h + b) for a, b in ((-5, 7), (18, 0), (32, 2), (39, 11), (29, 27), (-5, 36))]
        suit(
            rig,
            pts(*pad),
            ellipsoid(x * 7, h * 7 + 115, 300, 200, 100, -33),
            trim,
            seed + x + 4,
            8,
            insignia=patch if x == 0 else None,
            lines=[pts((x + sign * 22, h), (x + sign * 26, h + 9), (x + sign * 18, h + 29))],
        )


def brace(rig, a, b, width, color, seed, height=-265):
    p, q = pts(a, b)
    beam(rig, stripe(p, q, width * 7), color, height, (0.04, -0.06), seed, lines=[[p, q]])


def bora(rig, orange):
    """Enclosed Bora helmets. The wider green shell sits higher in its harness."""
    void(rig)
    rust, sand = (0.22, 0.055, 0.027), (0.35, 0.26, 0.155)
    if orange:
        brace(rig, (-5, 12), (28, 37), 10, rust, 312)
        brace(rig, (16, 31), (1, 53), 6, rust, 313, -235)
        brace(rig, (116, 2), (83, 31), 16, (0.07, 0.06, 0.05), 314)
    else:
        brace(rig, (-3, 40), (48, 38), 10, rust, 318)
        brace(rig, (0, 83), (21, 59), 3, rust, 319)
        brace(rig, (20, 59), (43, 59), 3, rust, 322)
        brace(rig, (0, 83), (45, 82), 4, rust, 320)
        brace(rig, (130, 1), (95, 28), 14, GUNMETAL, 321)
    beam(rig, path((-3, 76), (17, 75), (29, 82), (29, 103), (-3, 109)), (0.027, 0.025, 0.022), -235, seed=323)
    beam(rig, path((94, 100), (112, 80), (131, 78), (131, 105)), (0.02, 0.026, 0.024), -230, seed=324)
    pilot_lights(rig, [(94, 642), (103, 626), (810, 635), (783, 658)], (0.3, 0.84, 0.06), glow=0.22)
    uniform(rig, 98, (0.06, 0.055, 0.048), (0.105, 0.095, 0.078), 325, shoulder)

    # Shared helmet coordinates are for the orange shell.
    def p(*points):
        xy = pts(*points)
        if not orange:
            xy = (xy - (427, 726)) * (1.075, 1.055) + (469, 726)
        return xy.tolist()

    def hull(x, y, a, b, c, low=0):
        cx, cy = p((x, y))[0]
        return ellipsoid(cx, cy, a * (7 if orange else 7.525), b * (7 if orange else 7.385), c, low, 2.4)

    paint = (0.96, 0.078, 0.009) if orange else (0.125, 0.68, 0.012)
    dome = hull(63, 54, 40, 48, 253, 16)
    s = Sheet(
        p(
            (25, 44),
            (34, 18),
            (46, 12),
            (65, 10),
            (84, 13),
            (94, 23),
            (101, 52),
            (96, 74),
            (82, 94),
            (64, 103),
            (46, 100),
            (28, 85),
        ),
        dome,
        12,
        smooth=True,
    )
    s.coat(sand, 0.29, 0.47)
    s.lift(p((57, 16), (62, 14), (64, 39), (59, 39)), -11, 6)
    for line in (((61, 26), (94, 30)), ((36, 17), (64, 13), (89, 18)), ((60, 36), (96, 40))):
        s.groove(p(*line), 3.5, 6, True)
    bora_bars(s, p((65, 26), (68, 20), (74, 17), (86, 15), (87, 19), (80, 26)),
              p((63, 23), (85, 23.5)), paint)
    s.inlay(p((32, 22), (38, 15), (49, 12), (43, 16)), paint, 0.1, 0.44)
    panel = s.lift(p((83, 43), (84, 24), (88, 27), (91, 45)), -10)
    s.coat(GUNMETAL, 0.5, 0.44, panel / 2)
    for x, y in p((66, 32), (77, 33), (92, 36), (93, 44), (51, 17)):
        s.bolt(x, y)
    plate(rig, s, "Sand shell", 330)

    visor = Sheet(
        p((29, 47), (48, 42), (88, 46), (92, 53), (84, 66), (61, 76), (34, 67)),
        hull(59, 54, 37, 31, 125, 166),
        9,
        smooth=True,
    )
    visor.coat((0.024, 0.021, 0.023), 0.27, 0.27)
    visor.rough += 0.07 * (visor.noise(332, 35, 4) - 0.5)
    rig.add(visor, "Smoke shield", 44, gloss=0.55)
    rig.glint(visor, *p((71, 59))[0], (0.94, 0.91, 1), 240, (475, 124))
    s = Sheet(
        p((29, 42), (55, 39), (90, 43), (98, 48), (101, 56), (90, 50), (56, 48), (29, 49)),
        lambda x, y: dome(x, y) + 47,
        8,
    )
    s.coat((0.49, 0.37, 0.23), 0.32, 0.43)
    s.inlay(p((58, 47), (65, 42), (88, 44), (82, 48)), paint, 0.12, 0.4, fray=2)
    plate(rig, s, "Painted peak", 334)

    s = Sheet(
        p((26, 30), (32, 24), (59, 22), (62, 37), (45, 39), (43, 48), (26, 47)), lambda x, y: dome(x, y) * 0.68 + 141, 9
    )
    s.coat((0.043, 0.057, 0.061), 0.55, 0.42)
    s.lift(p((30, 28), (43, 26), (43, 42), (30, 44)), 10)
    louvres(s, p((47, 26), (57, 25), (58, 35), (47, 36)), 5, slats=GUNMETAL)
    s.groove(p((45, 22), (45, 47)), 4, 6)
    for x, y in p((32, 30), (41, 40), (59, 24), (28, 45)):
        s.bolt(x, y)
    plate(rig, s, "Rangefinder", 335)

    cx, cy = p((49, 58))[0]
    s = Sheet(p((36, 50), (58, 49), (59, 62), (55, 65), (39, 66)), plane(312, 0.09), 8)
    s.coat(GUNMETAL, 0.47, 0.38)
    for r, h, c in ((40, 9, STEEL), (33, -7, BLACK), (27, 9, GUNMETAL), (20, -8, BLACK)):
        s.coat(c, 0.68, 0.36, s.lift(s.oval(cx, cy, r), h) / 2)
    for x, y in p((39, 52), (56, 51), (41, 64)):
        s.bolt(x, y, 4)
    s.age(336, scratches=6)
    s.lift(s.oval(cx, cy, 15), 10, 15)
    s.coat((1, 0.025, 0.008), 0.04, 0.13, ramp(s.oval(cx, cy, 14), 0, 6), 0.64)
    rig.add(s, "Ruby monocle", 65, glow=2.4)
    rig.lamp((cx, cy, 374), (cx + 54, cy + 80, 240), (1, 0.04, 0.01), 6, 30)

    for i, outline in enumerate(
        (
            (
                (26, 44),
                (34, 48),
                (37, 65),
                (50, 73),
                (60, 74),
                (62, 104),
                (41, 100),
                (31, 91),
                (25, 78),
                (26, 65),
                (23, 58),
            ),
            (
                (97, 47),
                (102, 57),
                (98, 66),
                (101, 73),
                (91, 93),
                (75, 102),
                (61, 104),
                (62, 74),
                (81, 68),
                (88, 59),
                (90, 52),
            ),
        )
    ):
        s = Sheet(p(*outline), lambda x, y: dome(x, y) * 0.74 + 90, 16)
        s.coat((0.28, 0.20, 0.118), 0.12, 0.58)
        s.h += 10 * s.noise(340 + i, 61, 3)
        for line in (
            ((24, 63), (34, 62)),
            ((27, 82), (50, 92), (65, 92), (83, 82), (96, 65)),
            ((71, 100), (78, 86)),
            ((83, 66), (93, 75), (101, 74)),
            ((29, 68), (38, 83), (49, 88)),
        ):
            s.groove(p(*line), 5, 9, True)
        s.inlay(p((27, 71), (32, 73), (43, 84), (49, 86), (41, 86), (33, 80)), (0.91, 0.089, 0.025), 0.1, 0.49, fray=2)
        plate(rig, s, "Padded jaw", 342 + i)
    s = Sheet(
        p((59, 65), (67, 68), (72, 78), (70, 91), (64, 98), (54, 97), (48, 89), (48, 76), (53, 69)),
        hull(60, 81, 15, 20, 85, 236),
        14,
        smooth=True,
    )
    s.coat((0.12, 0.093, 0.055), 0.25, 0.47)
    s.groove(p((50, 84), (51, 74), (59, 67), (68, 73), (70, 84)), 4, 6, True)
    plate(rig, s, "Dust mask", 345)
    s = Sheet(
        p((51, 76), (54, 73), (63, 73), (67, 77), (67, 87), (64, 100), (54, 101), (51, 89)),
        hull(59, 85, 10, 21, 47, 292),
        8,
    )
    s.coat(RUBBER, 0.28, 0.46)
    louvres(s, p((52, 76), (66, 76), (64, 98), (54, 99)), 8, slats=(0.05, 0.049, 0.045))
    s.coat((0.3, 0.26, 0.19), 0.64, 0.39, s.lift(p((54, 84), (64, 84), (64, 87), (54, 87)), 7) / 2)
    plate(rig, s, "Ribbed filter", 346)
    rig.lamp((1270, -340, 1190), (545, 387, 180), (1, 0.85, 0.62), 2200 if orange else 1450, 340)
    rig.lamp((520, 560, 2100), (440, 530, 200), (1, 0.92, 0.83), 810, 410, gloss=False)
    rig.lamp((-560, 750, 300), (200, 575, 80), (1, 0.3, 0.15), 1250, 300)
    rig.lamp((210, -680, 210), (415, 90, 50), (0.71, 0.85, 1), 760, 390)


def path(*points):
    # Sheet.lift and inlay distinguish polygon lists from distance arrays.
    return pts(*points).tolist()


def face(rig, center, eye_y, tone, seed, gaze=0, feminine=False):
    """Keep both eyelid states registered to the same helmet and lights."""
    rig.eyelids = {}
    for closed in (False, True):
        previous = set(rig.head.children)
        expression(rig, center, eye_y, tone, closed, seed, gaze, feminine)
        rig.eyelids[closed] = set(rig.head.children) - previous


def expression(rig, center, eye_y, tone, blink, seed, gaze, feminine):
    """Bridge, cheekbones and sockets under an open face seal."""
    cx, cy = center * 7, eye_y * 7
    s = Sheet(
        path(
            (center - 26, eye_y - 13), (center + 26, eye_y - 13), (center + 26, eye_y + 26), (center - 26, eye_y + 26)
        ),
        ellipsoid(cx, cy + 48, 196, 235, 171, 0, 2.3),
        3,
    )
    x, y = s.x, s.y
    width = np.interp(y - cy, (-25, 0, 60, 108), (30, 17, 22, 34))
    s.h += np.interp(y - cy, (-40, 0, 65, 106), (3, 17, 43, 56)) * np.exp(-0.5 * np.abs((x - cx) / width) ** 2.4)
    flesh(s, seed, tone, 0.18 if not feminine else 0, [(cx, cy + 55, 32, 36, 0.4)])
    eyes = []
    for sign in (-1, 1):
        dx = sign * (0.76 if gaze * sign > 0 and not feminine else 1)
        mid = cx + dx * 93
        s.h += 18 * bump(x, y, mid + 20 * dx, cy + 50, 48, 28, -0.28 * sign)
        s.h += 10 * bump(x, y, mid, cy - 32, 58, 17)
        s.h -= 2.4 * bump(x, y, mid, cy + 25, 34, 4, -0.08 * sign)
        eye = Eye(
            (cx + 49 * dx, cy + 4),
            (cx + 139 * dx, cy - 3),
            9 if feminine else 12,
            9,
            None,
            (0.085, 0.061, 0.03) if not feminine else (0.028, 0.014, 0.009),
            (gaze, -4),
            0.198,
            1.15 if feminine else 0.69,
        )
        if blink:
            line = s.path(eye.lower, True)
            # The lid covers the same recessed orbit as the open eye. Keep
            # the lower lash line anchored while the upper fold descends.
            orbit = bump(x, y, mid, cy - 5, 49, 28)
            fold = s.path([(u, v - 8) for u, v in eye.upper], True)
            s.h -= 17 * orbit + 2.5 * np.exp(-((fold / 4) ** 2))
            s.h += 10 * bump(x, y, mid, cy - 3, 29, 13) - 4 * np.exp(-((line / 4) ** 2))
            s.color *= 1 - orbit[..., None] * (0.29, 0.44, 0.48)
            s.color *= 1 - 0.28 * np.exp(-((fold / 4) ** 2))[..., None]
            s.coat((0.021, 0.012, 0.01), 0, 0.5, ramp(line, 4, 1))
            lashes = []
            for t in np.linspace(0.09, 0.96, 36):
                u = cx + (49 + 90 * t) * dx
                v = cy + 4 - 7 * t + 9 * np.sin(np.pi * t)
                z = s.h[s.at(u, v)] + 3
                lashes.append([(u, v, z), (u + dx * t * 4, v + 3, z + 5), (u + dx * t * 8, v + eye.lashes * 7, z + 8)])
            rig.hair(lashes, 0.75, rig.finish((0.018, 0.011, 0.008), 0, 0.5))
        else:
            eye.sink(s)
            eyes.append(eye)
        eyebrow(
            rig,
            s,
            [(cx + 39 * dx, cy - 24), (mid, cy - 35), (cx + 120 * dx, cy - 38), (cx + 151 * dx, cy - 29)],
            12 if feminine else 17,
            (0.033, 0.016, 0.008),
            seed + sign,
            300,
        )
    if gaze:
        # Keep the exposed skin entirely inside the off-axis shell.
        s.edge = np.minimum(s.edge, np.minimum(s.x - 285, 625 - s.x))
    rig.add(s, "Face", 10, skin=0.12)
    for eye in eyes:
        eye.build(rig)


def gal(rig, cel):
    """Blue disc, paired crescents and an open GalSpan pressure helmet."""
    wall(rig, (0.072, 0.105, 0.116), 370, lines=[([(-10, 345), (920, 382)], 5), ([(723, 0), (736, 354)], 7)])
    for points in (
        [(-40, 96, -260), (202, 34, -260), (506, 26, -260), (924, 47, -260)],
        [(-30, 450, -215), (70, 335, -210), (187, 217, -230), (344, 86, -240)],
        [(0, 920, -210), (115, 710, -190), (201, 495, -194)],
    ):
        rig.tube(points, 14, rig.finish(RUBBER, 0.48, 0.34), head=False)
        rig.tube([(x, y + 17, z) for x, y, z in points], 5, rig.finish(STEEL, 0.58, 0.35), head=False)
    if cel:
        brace(rig, (-5, 72), (43, 43), 18, BLACK, 371, -190)
    else:
        brace(rig, (113, -3), (112, 26), 21, (0.125, 0.16, 0.16), 372, -180)
    uniform(rig, 100 if cel else 105, (0.052, 0.067, 0.077), (0.08, 0.108, 0.128), 375)
    if cel:
        suit(
            rig,
            path((40, 116), (55, 111), (76, 111), (93, 116), (97, 131), (37, 131)),
            ellipsoid(466, 865, 244, 143, 80, 12),
            (0.59, 0.192, 0.042),
            380,
            7,
            bevel=12,
        )
    hose = rig.finish((0.035, 0.048, 0.06), 0.48, 0.34, 0.4)
    rig.tube(
        [(501, 695, 65), (613, 756, 125), (694, 745, 110), (782, 653, 75), (901, 592, 35)],
        35,
        hose,
        15,
        0.15,
        head=False,
    )
    face(
        rig,
        66 if cel else 64,
        52 if cel else 53,
        (0.168, 0.057, 0.023) if cel else (0.42, 0.158, 0.084),
        381,
        feminine=cel,
    )
    if cel:
        outline = (
            (66, 1),
            (95, 5),
            (111, 16),
            (120, 36),
            (119, 57),
            (110, 75),
            (90, 93),
            (71, 104),
            (51, 101),
            (29, 84),
            (20, 60),
            (20, 31),
            (31, 12),
            (45, 4),
        )
        aperture = ((30, 49), (100, 49), (98, 60), (86, 77), (73, 85), (54, 85), (38, 72), (31, 59))
        center, top, eye = 66, 11, 48
        alloy = (0.079, 0.105, 0.124)
        for side in (-1, 1):
            x = 66 + side * 29
            fitting = Sheet(path((x-9, 67), (x+9, 65), (x+7, 86), (x, 91), (x-8, 84)),
                            ellipsoid(x*7, 540, 89, 118, 55, 221), 8)
            fitting.coat((.015, .08, .24), .48, .37)
            fitting.bolt(x*7, 510, 13)
            fitting.groove(path((x-6, 79), (x+6, 78)), 6, 7)
            plate(rig, fitting, "Blue cheek latch", 381 + side)
    else:
        outline = (
            (57, 7),
            (82, 8),
            (98, 16),
            (111, 31),
            (114, 54),
            (109, 77),
            (94, 94),
            (72, 101),
            (47, 96),
            (29, 83),
            (23, 62),
            (25, 36),
            (37, 16),
        )
        aperture = ((34, 46), (87, 44), (94, 55), (94, 72), (83, 80), (53, 84), (37, 76))
        center, top, eye = 60, 12, 43
        alloy = (0.092, 0.155, 0.19)
    shell = ellipsoid(468, 355, 387 if cel else 338, 365 if cel else 335, 266, 5, 2.26, 400)
    s = Sheet(pts(*outline), shell, 14, smooth=True, holes=[pts(*aperture)])
    s.coat(alloy, 0.47, 0.424)
    s.coat((0.044, 0.092, 0.142), 0.46, 0.4, ramp(s.x, 670, 766))
    for x in (center - 29, center + 29):
        s.groove(pts((x + 1, 10), (x, 23), (x, eye - 3)), 4, 6, True)
        for y in (24, eye - 6):
            s.bolt(x * 7 + 12, y * 7)
    for y in (53, 68, 84):
        s.groove(pts((16, y), (32, y + 1)), 4, 6)
        s.groove(pts((96, y), (121, y - 3)), 4, 6)
    cx, cy = center * 7, top * 7
    galspan(s, cx, cy + 6, 105 if cel else 89, 73 if cel else 44, 0 if cel else -.085)
    if cel:
        crest = path((57, 40), (57, 34), (61, 34), (64, 27), (69, 27), (74, 35), (74, 40))
        s.coat((0.56, 0.58, 0.56), 0.6, 0.35, s.lift(crest, 10) / 2)
        s.lift(s.oval(465, 229, 11), -6)
    else:
        s.lift(path((42, 23), (65, 21), (67, 30), (40, 32)), 7)
    plate(rig, s, "Disc helmet", 383)
    brim = Sheet(
        pts((27, eye - 7), (60, eye - 9), (100, eye - 8), (99, eye + 1), (60, eye), (27, eye + 2)),
        lambda x, y: shell(x, y) + 18,
        8,
    )
    brim.coat(alloy, 0.44, 0.43)
    brim.groove(pts((25, eye), (61, eye - 2), (99, eye - 1)), 3, 4, True)
    plate(rig, brim, "Peak", 384)
    s = Sheet(
        pts((26, 39), (102, 39), (101, 76), (74, 92), (42, 89), (27, 75)),
        ellipsoid(458, 402, 311, 328, 223, 0, 2.5),
        8,
        holes=[pts((41, eye + 1), (87, eye + 1), (90, 64), (84, 76), (53, 80), (42, 71))],
    )
    s.coat((0.034, 0.03, 0.047), 0.3, 0.49)
    for x in (37, 92):
        s.groove(pts((x, 46), (x + 1, 66), (x - 2, 75)), 4, 7, True)
    plate(rig, s, "Face seal", 385)
    for sign in (-1, 1):
        rig.tube(
            [
                (460 + sign * 237, 378, 95),
                (460 + sign * 233, 412, 199),
                (460 + sign * 204, 510, 231),
                (460 + sign * 143, 553, 258),
                (460 + sign * 75, 579, 276),
            ],
            16,
            hose,
            11,
            0.19,
        )
        points = [(66 + sign * x, y) for x, y in ((10, 85), (26, 77), (45, 61), (44, 69), (30, 84), (12, 94))]
        s = Sheet(pts(*points), lambda x, y: shell(x, y) + 25, 9)
        s.coat((0.31, 0.34, 0.35) if cel else alloy, 0.54, 0.4)
        plate(rig, s, "Jaw blade", 386 + sign)

    def mask(*points):
        return [(x * 7 + (7 if cel else -32), y * 7 + (0 if cel else -25)) for x, y in points]

    s = Sheet(
        mask((60, 61), (68, 60), (73, 63), (81, 80), (80, 94), (73, 101), (56, 101), (49, 96), (49, 81), (55, 68)),
        ellipsoid(462 if cel else 424, 543, 136, 182, 89, 238, 2.5),
        14,
    )
    s.coat((0.32, 0.29, 0.27) if cel else (0.65, 0.625, 0.55), 0.44, 0.38)
    facet = s.lift(mask((70, 63), (74, 65), (81, 80), (80, 94), (76, 95), (76, 81)), 8)
    s.coat(STEEL, 0.63, 0.33, facet / 2)
    louvres(s, mask((59, 65), (68, 65), (70, 70), (57, 70)), 2)
    louvres(s, mask((57, 72), (70, 72), (73, 84), (54, 84)), 5, slats=(0.24, 0.26, 0.26) if cel else GUNMETAL)
    s.groove(mask((49, 86), (79, 86)), 3, 5)
    s.coat(GUNMETAL, 0.5, 0.37, s.lift(mask((55, 90), (71, 90), (70, 97), (56, 97)), -8) / 2)
    s.lift(mask((57, 92), (69, 92), (68, 96), (58, 96)), 6)
    for x, y in mask((52, 89), (74, 90), (53, 95), (73, 96)):
        s.bolt(x, y)
    plate(rig, s, "Oxygen valve", 391)
    rig.lamp((1220, 36, 1370), (500, 400, 138), (0.86, 0.95, 1), 2160, 375)
    rig.lamp((624, 647, 1700), (455, 422, 130), (1, 0.82, 0.68), 1230, 355, gloss=False)
    rig.lamp((-610, 580, 450), (275, 510, 120), (0.7, 0.5, 1) if cel else (1, 0.31, 0.34), 1240, 295)
    rig.lamp((220, -510, 320), (380, 130, 60), (0.69, 0.87, 1), 1220, 460)
    rig.lamp((1300, 710, 10), (690, 580, 35), (0.57, 0.7, 1), 1070, 240)


def profile(rig, mish):
    """Opposing three-quarter views with forehead radios and lateral filters."""
    void(rig)
    pewter = (0.18, 0.156, 0.134)
    if mish:
        brace(rig, (-4, 14), (92, 15), 11, (0.125, 0.094, 0.086), 410)
        brace(rig, (53, -5), (132, 30), 8, pewter, 411)
        brace(rig, (116, 25), (123, 93), 12, GUNMETAL, 412)
        beam(
            rig,
            path((-4, 67), (30, 52), (46, 69), (7, 129), (-4, 129)),
            (0.139, 0.107, 0.095),
            -156,
            (0.11, 0.06),
            413,
            lines=[path((0, 80), (39, 67)), path((4, 95), (30, 83))],
        )
        bank = Sheet(path((-9, 78), (21, 60), (44, 104), (2, 129)), plane(-110), 8)
        bank.coat(GUNMETAL, .37, .48)
        for row in range(7):
            for col in range(4):
                x, y = -6 + col*6 + row*3, 81 - col*3 + row*6
                key = path((x,y), (x+5,y-2.5), (x+7,y+1.5), (x+2,y+4))
                bank.inlay(bank.lift(key, 5), BLACK, .34, .45)
                if (row + col) % 3:
                    bank.coat((.24, .63, .17) if row % 3 else (.82, .33, .05), .2, .35,
                              bank.oval(7*x+24, 7*y+5, 5)/2, .35)
        plate(rig, bank, "Navigation keypad", 414, head=False)
    else:
        brace(rig, (135, -2), (87, 42), 17, GUNMETAL, 416)
        brace(rig, (-5, 51), (32, 54), 9, pewter, 417)
        brace(rig, (26, 42), (10, 115), 10, GUNMETAL, 418)
        brace(rig, (94, 96), (135, 87), 24, GUNMETAL, 419)
        for i in range(3):
            brace(rig, (113 + i * 5, 80), (102 + i * 5, 102), 3, BLACK, 420 + i, -210)

    if mish:
        suit_shell = Sheet(path((15, 136), (33, 97), (54, 85), (99, 80), (129, 104), (139, 138)),
                           ellipsoid(632, 835, 475, 294, 171, -91), 18, smooth=True)
        suit_shell.coat((.134, .143, .153), .15, .61)
        plate(rig, suit_shell, "Grey flight suit", 425, head=False)
        harness = Sheet(path((98, 85), (109, 90), (67, 134), (52, 134)), plane(112), 7)
        harness.coat(RUBBER, .2, .55)
        harness.groove(path((105, 87), (61, 134)), 4, 5)
        plate(rig, harness, "Diagonal webbing", 426, head=False)
        for z, r, color in ((126, 42, RUBBER), (161, 14, STEEL)):
            rig.tube([(230, 587, z), (288, 691, z), (446, 733, z), (621, 678, z), (700, 555, z)],
                     r, rig.finish(color, .43, .42), head=False)
        clasp = Sheet(path((49, 99), (62, 100), (61, 111), (48, 110)), plane(186), 9)
        clasp.coat(STEEL, .63, .38)
        clasp.bolt(387, 734, 16)
        plate(rig, clasp, "Neck clasp", 427, head=False)
    else:
        uniform(rig, 98, (0.105, 0.096, 0.089), pewter, 425)
        for sign in (-1, 1):
            x = 64 + sign * 34
            strap = path((x, 89), (x + 12, 90), (x + 12 - sign * 14, 135), (x - sign * 14, 135))
            s = Sheet(strap, plane(79, 0.015, 0.075), 9)
            s.coat((0.069, 0.086, 0.088), 0.18, 0.52)
            s.h += 0.52 * np.sin(s.y * 1.65) + 3 * s.noise(430, 40)
            s.coat(STEEL, 0.62, 0.38, s.lift(path((x - 11, 108), (x + 21, 111), (x + 21, 118), (x - 11, 115)), 9) / 2)
            plate(rig, s, "Flight webbing", 431 + sign, head=False)
        collar = Sheet(
            path((30, 90), (65, 98), (96, 84), (89, 101), (66, 112), (43, 109), (33, 104)),
            ellipsoid(446, 678, 290, 250, 111, 10),
            10,
        )
        collar.coat((0.15, 0.139, 0.133), 0.6, 0.4)
        collar.groove(path((28, 97), (54, 106), (68, 107), (92, 96)), 5, 9, True)
        plate(rig, collar, "Collar", 434, head=False)

    if mish:
        outline = (
            (32, 29),
            (41, 17),
            (59, 12),
            (83, 12),
            (114, 15),
            (112, 41),
            (105, 65),
            (98, 79),
            (77, 86),
            (56, 86),
            (38, 79),
            (30, 61),
        )
        gap = ((39, 51), (82, 49), (75, 57), (61, 66), (42, 61))
        window = ((46, 52), (77, 50), (72, 57), (62, 64), (46, 59))
        center, eye, turn = 52, 55, -10
        alloy = (0.029, 0.038, 0.047)
        radio = ((33, 26), (47, 26), (43, 49), (29, 49))
        shell = ellipsoid(476, 355, 296, 294, 267, 10, 2.35)
    else:
        outline = (
            (20, 52),
            (26, 31),
            (38, 20),
            (57, 14),
            (78, 17),
            (92, 30),
            (99, 48),
            (96, 66),
            (86, 82),
            (70, 92),
            (42, 88),
            (25, 77),
        )
        gap = ((36, 42), (93, 45), (91, 63), (74, 69), (53, 63), (36, 56))
        window = ((43, 45), (85, 47), (83, 63), (70, 67), (44, 58))
        center, eye, turn = 68, 52, 8
        alloy = (0.129, 0.116, 0.099)
        radio = ((70, 22), (82, 24), (87, 41), (74, 40))
        shell = ellipsoid(414, 372, 300, 298, 266, 11, 2.35)
    face(rig, center, eye, (0.37, 0.136, 0.054) if mish else (0.45, 0.23, 0.129), 436, turn, mish)
    s = Sheet(pts(*outline), shell, 12, smooth=True, holes=[pts(*gap)])
    s.coat(alloy, 0.46, 0.395)
    s.coat((0.048, 0.063, 0.074), 0.47, 0.42, ramp(s.x, 570, 720) if mish else ramp(s.x, 346, 204))
    if mish:
        rig.glint(s, 365, 264, (1, 0.92, 0.74), 650, (410, 440))
        s.inlay(path((53, 25), (61, 14), (73, 14), (65, 25)), pewter, 0.36, 0.43, fray=1.5)
        s.groove(path((34, 26), (66, 25), (102, 21)), 4, 6, True)
        s.lift(path((84, 46), (102, 40), (101, 60), (84, 64)), 6)
        s.groove(path((90, 16), (92, 38), (92, 61), (87, 75)), 3, 6, True)
    else:
        s.lift(path((49, 18), (68, 16), (73, 40), (51, 40)), 7)
        s.groove(path((26, 41), (50, 39), (93, 42)), 3, 6, True)
        s.groove(path((47, 17), (50, 40)), 4, 8)
        s.lift(path((23, 47), (34, 45), (34, 59), (22, 58)), 6)
    for x, y in pts((49, 36), (56, 20), (89, 35), (96, 54), (30, 54), (49, 73), (78, 74)):
        s.bolt(x, y)
    s.groove(pts((24, 61), (47, 69), (71, 72), (103, 62)), 4, 7, True)
    plate(rig, s, "Graphite shell", 440)

    s = Sheet(pts(*radio), lambda x, y: shell(x, y) + 28, 7)
    s.coat((0.27, 0.237, 0.202), 0.51, 0.42)
    s.h += 7 * ramp(s.edge, 6, 10) - 8 * ramp(s.edge, 14, 18)
    s.coat(GUNMETAL, 0.54, 0.39, ramp(s.edge, 10, 13))
    for i in range(3):
        a, b, c, d = pts(*radio)
        t = 0.24 + 0.165 * i
        s.groove([a * (1 - t) + d * t, b * (1 - t) + c * t], 3, 5)
    s.coat(STEEL, 0.43, 0.36, ramp(s.y, (47 if mish else 39) * 7 - 24, (47 if mish else 39) * 7 - 20))
    plate(rig, s, "Forehead radio", 441)

    s = Sheet(
        path((30, 38), (94, 39), (94, 65), (68, 74), (34, 66)),
        ellipsoid(444, 383, 279, 202, 212, 2, 2.35),
        7,
        holes=[pts(*window)],
    )
    s.coat(RUBBER, 0.23, 0.46)
    s.coat((0.24, 0.23, 0.209), 0.62, 0.36, ramp(s.edge, 7, 3))
    plate(rig, s, "Open seal", 442)
    if mish:
        jaw = ((39, 70), (57, 68), (82, 61), (104, 58), (97, 70), (69, 81), (49, 81))
        hose = [(357, 535, 254), (445, 542, 245), (562, 509, 221), (659, 474, 171)]
        filter_x, filter_y = 36, 70
        for dy in (0, 32):
            rig.tube([(245, 487+dy, 307), (367, 512+dy, 319), (531, 484+dy, 297),
                      (687, 420+dy, 202)], (12, 14, 12, 9), rig.finish(STEEL, .64, .4))
    else:
        jaw = ((21, 59), (52, 60), (77, 67), (96, 64), (90, 79), (62, 89), (32, 78))
        hose = [(239, 474, 181), (327, 509, 238), (420, 532, 251), (509, 541, 253)]
        filter_x, filter_y = 74, 72
    s = Sheet(pts(*jaw), lambda x, y: shell(x, y) + 28, 10)
    s.coat((0.045, 0.057, 0.066), 0.48, 0.39)
    s.groove(pts((28, 69), (53, 76), (72, 76), (98, 65)), 4, 7, True)
    for x, y in pts((38, 66), (58, 70), (79, 70), (92, 66)):
        s.bolt(x, y)
    plate(rig, s, "Jaw lock", 444)
    rig.tube(hose, 13, rig.finish((0.064, 0.074, 0.08), 0.65, 0.33, 0.4), 15, 0.2)
    if not mish:
        rig.tube(
            [(560, 535, 235), (630, 541, 215), (685, 592, 140), (707, 666, 60), (712, 712, -58)],
            19,
            rig.finish(GUNMETAL, 0.42, 0.32),
            15,
            0.18,
        )

    def mask(*points):
        return path(*[(filter_x + (1.43*x + .32*y if mish else x), filter_y + y) for x, y in points])

    s = Sheet(
        mask((-9, -4), (-5, -10), (2, -12), (9, -7), (12, 3), (10, 10), (4, 13), (-7, 12), (-10, 5)),
        ellipsoid(filter_x * 7, filter_y * 7, 131 if mish else 89, 104, 76, 234),
        11,
        smooth=not mish,
    )
    s.coat((0.174, 0.147, 0.129), 0.49, 0.42)
    s.lift(mask((-8, -5), (5, -5), (7, 8), (-7, 10)), 7)
    louvres(s, mask((-7, -4), (4, -4), (5, 7), (-6, 8)), 5, slats=GUNMETAL)
    s.groove(mask((-8, 9), (6, 9), (8, 4)), 3, 6)
    for x, y in mask((-6, -6), (5, -6), (-4, 10), (6, 10)):
        s.bolt(x, y, 4)
    plate(rig, s, "Side breather", 446)
    if mish:
        pilot_lights(rig, [(452, 517)], (1, 0.25, 0.03), 274, 6, 2)
        rig.glint(s, 399, 470, (1, 0.75, 0.54), 103, (95, 270))
    rig.lamp((178 if mish else 1170, 130, 1300), (436, 385, 176), (1, 0.854, 0.704), 1260 if mish else 1590, 365)
    rig.lamp((410, 670, 1800), (460, 445, 159), (1, 0.9, 0.8), 870, 365, gloss=False)
    rig.lamp((-650, 510, 505), (290, 440, 116), (0.62, 0.77, 1), 1130, 300)
    rig.lamp((1390, 410, 205), (650, 420, 143), (0.91, 0.71, 1) if mish else (1, 0.83, 0.64), 1540, 339)
    rig.lamp((485, -719, 215), (440, 125, 66), (0.83, 0.89, 1), 650, 365)


def build(rig, speaker):
    if speaker == "obuspk":
        obu(rig)
    elif speaker in ("borafsp", "boramsp"):
        bora(rig, speaker == "borafsp")
    elif speaker in ("bernspk", "celspek"):
        gal(rig, speaker == "celspek")
    else:
        profile(rig, speaker == "mishspk")


def draw(names, draft):
    """Reuse the pilot studio and keep the cabin fixed throughout each loop."""
    import bpy
    from tools.studio import comm_pilots

    current = None
    for name in names:
        speaker, frame = name[:-1], int(name[-1])
        if current != speaker:
            current = speaker
            pilots = comm_pilots.PEOPLE
            try:
                comm_pilots.PEOPLE = {**pilots, name: partial(build, speaker=speaker)}
                rig = portraits.studio(name, draft)
            finally:
                comm_pilots.PEOPLE = pilots
            if not any(
                d.use and d.type == "OPTIX" for d in bpy.context.preferences.addons["cycles"].preferences.devices
            ):
                raise RuntimeError("An OptiX device is required")
        for closed, objects in getattr(rig, "eyelids", {}).items():
            for obj in objects:
                obj.hide_render = closed != (frame == 4)
        rig.pose(*((0, 0, 0, 0) if frame == 1 else POSES[speaker][frame - 2]))
        rig.scene.render.filepath = str(LOCAL / "raw" / f"{name}.png")
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)


def render(names, draft):
    from tools.probe import blender_path

    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(blender_path()),
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            __file__,
            "--",
            *names,
            *(["--draft"] if draft else []),
        ],
        check=True,
    )
    target = LOCAL / "draft" if draft else portraits.STUDIES
    for name in names:
        portraits.finish(name, target / f"{name}.png")


def compare(archive):
    from PIL import Image, ImageDraw, ImageFont
    from tachyon.archive import Region, directory

    page = Image.new("RGB", (4 * 536 + 24, 14 * 578 + 24), (24, 26, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(22)
    with archive.open("rb") as stream:
        _, entries = directory(Region(stream, "archive", 0, archive.stat().st_size))
        for i, name in enumerate(NAMES):
            entry = entries[name.upper() + ".PCX"]
            with Image.open(io.BytesIO(entry.read(0, entry.size))) as pcx:
                old = pcx.convert("RGB")
                old.putalpha(pcx.point([0] + [255] * 255, "L"))
            with Image.open(portraits.STUDIES / f"{name}.png") as enhanced:
                for j, (plate, label, tint) in enumerate(
                    (
                        (old.resize((512, 512), Image.NEAREST), "Previous 128 x 128", "#efb568"),
                        (enhanced, "Enhanced 512 x 512", "#88e8a2"),
                    )
                ):
                    x, y = 24 + i % 4 * 536, 24 + (i // 4 * 2 + j) * 578
                    pen.text((x, y), f"{name.upper()}    {label}", tint, font)
                    page.paste(plate, (x, y + 42), plate)
    LOCAL.mkdir(parents=True, exist_ok=True)
    page.save(SHEET)
    print(SHEET)


def main():
    if "--factory-startup" in sys.argv:
        given = sys.argv[sys.argv.index("--") + 1 :]
        return draw([n for n in given if n != "--draft"], "--draft" in given)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("names", nargs="+", choices=("all", *NAMES))
    make.add_argument("--draft", action="store_true")
    check = commands.add_parser("compare")
    check.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "compare":
        return compare(args.archive)
    render(NAMES if "all" in args.names else args.names, args.draft)


if __name__ == "__main__":
    main()
