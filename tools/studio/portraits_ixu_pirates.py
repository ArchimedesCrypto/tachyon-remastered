"""E14.3 IXU and pirate comm plates. All geometry is authored in relief canvas units.

python -m tools.studio.portraits_ixu_pirates render all
python -m tools.studio.portraits_ixu_pirates render ixu3spk demnspk --draft
python -m tools.studio.portraits_ixu_pirates compare --archive PATH

Only the private comparison reads the retail archive.
"""

import argparse
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import portraits
from tools.studio.comm_insignia import collar_mark
from tools.studio.comm_kit import (
    BLACK, GUNMETAL, RUBBER, STEEL, Eye, beam, eyebrow, flesh, louvres, pilot_lights,
    stripe, suit, void,
)
from tools.studio.relief import Sheet, bump, ellipsoid, plane

# Head travel (canvas x/y, yaw and nod in radians). Neck, harness and
# canopy remain fixed. The IXU eye banks share a driver on each chassis.
REST = (0, 0, 0, 0)
POSES = {
    "ixu3spk": (REST, (3, 0, .014, .006), (4, 2, .009, .013), (3, 4, -.005, .015)),
    "ixu4spk": (REST, (4, 0, .012, .003), (5, 1, .006, .007), (4, 2, -.009, .005)),
    "ixuspek": (REST, (2, 1, .012, .004), (3, 2, .004, .012), (1, 4, -.004, .014)),
    "demnspk": (REST, (-2, 0, .003, .009), (-4, 2, .006, .003), (-4, 1, .004, .015)),
    "madspk": (REST, (-2, -1, .005, .004), (-5, -1, .01, .003), (-2, 1, .006, .009)),
    "mercspk": (REST, (-3, 6, .007, -.006), (5, 4, -.007, .006), (4, 7, -.006, .013)),
}
PULSE = {
    "ixu3spk": (2.6, 3.6, 2.3, 1.8),
    "ixu4spk": (3.3, 4.2, 3.6, 2.8),
    "ixuspek": (2.4, 2.1, 3.1, 2.3),
}
LOCAL = portraits.LOCAL
IRON = (.16, .155, .15)
BLUE = (.115, .21, .36)
WINE = (.28, .038, .034)
SLATE = (.145, .15, .16)
ORANGE = (.96, .075, .006)
TEAL = (.028, .105, .11)
BROWN = (.085, .058, .042)


def panel(s, points, color, height=6, bevel=4):
    d = s.lift(points, height, bevel)
    s.coat(color, .65, .37, d)
    return d


def trim(s, lines=(), bolts=()):
    for line in lines:
        s.groove(line, 3, 4)
    for x, y in bolts:
        s.bolt(x, y, 5)


def light(rig, warm=False):
    rig.lamp((970, -340, 1330), (450, 330, 150), (1, .87, .74), 1650, (490, 260))
    rig.lamp((-490, 240, 970), (350, 340, 150), (.58, .73, 1), 920, (280, 750))
    rig.lamp((445, 510, 2100), (420, 430, 190), (1, .95, .9), 660, 540)
    rig.lamp((-440, 630, -80), (270, 420, 100), (1, .76, .5) if warm else (.6, .8, 1), 1100, 240)
    rig.lamp((1280, 520, -50), (590, 400, 90), (1, .53, .37), 1150, 300)


def gantry(rig, model):
    void(rig)
    y = (190, 350, 154)[model]
    for side, x in ((-1, 115), (1, 790)):
        def spar(a, b, width):
            beam(rig, stripe(a, b, width), BROWN, -330, (.08 * side, -.05), 441,
                 lines=[(a, b)])
        spar((x, y), (x + side * 175, y - (178 if model == 1 else 75)), 59)
        spar((x, y), (x + side * 160, y + 275), 42)
        spar((x, y), (x - side * 280, y + 440), 12)
    beam(rig, stripe((45, y), (859, y), 58), BROWN, -260, seed=442,
         lines=[[(50, y - 15), (860, y - 15)], [(50, y + 15), (860, y + 15)]])
    if model == 2:
        beam(rig, [(520, 461), (920, 450), (920, 650), (530, 660)], IRON, -205,
             lines=[[(810, 455), (810, 620)], [(550, 476), (910, 476)]])
        beam(rig, stripe((685, 540), (782, 540), 62), (.13, .25, .02), -165)
        pilot_lights(rig, [(68, 523)], (1, .8, .1))
    else:
        beam(rig, stripe((22, -30), (22, 750), 28), GUNMETAL)
        beam(rig, stripe((861, -30), (861, 750), 28), GUNMETAL)


def chassis(rig, model, paint, cx, y):
    chrome = rig.finish(STEEL, .94, .21)
    rig.tube([(cx, y-173, -25), (cx, y+45, -25)], 114, rig.finish(GUNMETAL, .92, .23),
             ribs=8, head=False)
    for x in (-112, -73, 78, 112, 157):
        rig.tube([(cx+x*.85, y-184, 22), (cx+x, y+50, 40)], 11 if x != 157 else 18,
                 chrome, head=False)
    s = Sheet([(cx+138, y-147), (cx+182, y-147), (cx+182, y-28), (cx+138, y-28)], plane(74), 9)
    s.coat(IRON, .72, .33)
    louvres(s, [(cx+147, y-132), (cx+172, y-132), (cx+172, y-43), (cx+147, y-43)], 9)
    rig.add(s, "Servo", 35, head=False)
    for side in (-1, 1):
        x = cx + side*335
        rig.tube([(x, y+163, -56), (x+side*192, y+163, -56)], (136, 169, 162, 160),
                 rig.finish(IRON, .64, .31), head=False)
        rig.tube([(x+side*62, y+163, -56), (x+side*88, y+163, -56)], 170,
                 rig.finish(RUBBER, .66, .4), ribs=3, head=False)
    s = Sheet([(cx-365, y+132), (cx-330, y+23), (cx-268, y), (cx+264, y),
               (cx+322, y+18), (cx+354, y+120), (cx+370, 944), (cx-370, 944)],
              ellipsoid(cx, y+230, 393, 256, 157, 47, 2.7), 23)
    s.coat(IRON, .55, .42)
    panel(s, s.oval(cx, y-12, 174, 77), GUNMETAL, -18, 12)
    for side in (-1, 1):
        def part(*points):
            return [(cx+side*x, y+h) for x, h in points]
        panel(s, part((250, -10), (390, -10), (390, 230), (276, 230)), paint, 11, 8)
        panel(s, part((195, 104), (266, 104), (270, 205), (198, 205)), BLACK, -22)
        louvres(s, part((206, 127), (255, 127), (256, 196), (206, 196)), 6)
        trim(s, [part((193, 0), (195, 104)), part((198, 204), (198, 360))],
             part((216, 89), (246, 89), (295, 175), (298, 71)))
    panel(s, [(cx-380, y+212), (cx+380, y+212), (cx+380, 940), (cx-380, 940)], paint, 12, 8)
    s.groove([(cx-355, y+278), (cx+355, y+278)], 4, 5)
    panel(s, [(cx-140, y+79), (cx+139, y+79), (cx+126, y+164), (cx-130, y+164)], IRON, 15, 9)
    s.age(450, wear=.49)
    rig.add(s, "Thorax", 90, head=False)
    s = Sheet([(cx-88, y+86), (cx-60, y+47), (cx+54, y+47), (cx+87, y+79),
               (cx+62, y+129), (cx-68, y+129)], plane(245, 0, -.14, cx, y+93), 16)
    s.coat(STEEL, .85, .27)
    louvres(s, [(cx-70, y+89), (cx-49, y+70), (cx+49, y+70), (cx+66, y+88),
                (cx+55, y+113), (cx-61, y+113)], 4, slats=GUNMETAL)
    s.age(451)
    rig.add(s, "Vocoder", 100, head=False)


def ixu(rig, model):
    # Local origin at the optical bridge. IXU-4 sits lower in the shot.
    cx, cy, shoulder, paint = ((448, 224, 561, BLUE), (423, 226, 623, WINE),
                                (410, 196, 527, SLATE))[model]
    gantry(rig, model)
    chassis(rig, model, paint, cx, shoulder)

    def p(*points):
        return [(cx+x, cy+y) for x, y in points]

    # Right temple transceiver, seen at the left of the image.
    x = (-172, -161, -148)[model]
    cap = (-135, -84, -109)[model]
    s = Sheet(p((x, -88), (x+19, cap), (-70, cap), (-68, 104), (x, 91)),
              ellipsoid(cx+x+44, cy-14, 59, 162, 59, 48), 10)
    s.coat(paint, .66, .32)
    panel(s, p((x+4, -49), (x+51, -49), (x+51, 77), (x+4, 77)), GUNMETAL, -9)
    for r, color in ((21, STEEL), (16, BLACK), (10, paint)):
        panel(s, s.oval(cx+x+28, cy-23, r), color, 4)
    louvres(s, p((x+12, 6), (x+41, 6), (x+41, 65), (x+12, 65)), 6)
    s.age(453)
    rig.add(s, "Transceiver", 70)

    s = Sheet(p((-117, -72), (-87, -85), (54, -102), (138, -73), (164, -29),
                (152, 52), (129, 202), (84, 242), (-67, 242), (-105, 207)),
              ellipsoid(cx+16, cy+42, 160, 254, 149, 25, 2.6), 12)
    s.coat(GUNMETAL, .72, .34)
    panel(s, s.oval(cx+136, cy+19, 25, 61), IRON, 10)
    panel(s, s.oval(cx+142, cy+19, 12, 32), STEEL)
    trim(s, [p((-110, 211), (118, 211))])
    s.age(454)
    rig.add(s, "Cranium", 70)

    top = (-167, -128, -160)[model]
    s = Sheet(p((-124, -39), (-103, top+50), (-60, top+8), (20, top), (97, top+10),
                (143, top+51), (160, -44), (141, 9), (117, -19), (-92, -22), (-118, 0)),
              ellipsoid(cx+15, cy-20, 162, 164, 155, 74, 2.4), 8, smooth=True)
    s.coat(paint, .58, .31)
    for side in (-1, 1):
        panel(s, p((side*70, top-10), (side*89, top-10), (side*76, -65), (side*58, -65)),
              SLATE if model == 1 else IRON, -3)
    panel(s, p((-132, -55), (127, -57), (140, -12), (-130, -10)), IRON, 8)
    trim(s, [p((-118, -71), (134, -73))], p((-91, -37), (93, -37)))
    s.age(455)
    rig.add(s, "Brow casting", 87)
    rig.glint(s, cx+52, cy-64, (.8, .88, 1), 440, (310, 80))

    s = Sheet(p((-113, -23), (-92, -29), (101, -28), (123, 3), (102, 50), (-95, 45)),
              ellipsoid(cx, cy, 138, 98, 57, 155), 8)
    s.coat(BLACK, .5, .32)
    for x in (-67, 61):
        width = (40, 34, 32)[model]
        for w, h, color in ((width+6, 27, IRON), (width, 23, BLACK), (width-5, 18, (.19, .004, .003))):
            panel(s, s.oval(cx+x, cy, w, h), color, 4, 2)
        d = s.oval(cx+x, cy, width-11, 12)
        s.lift(d, 3, 10)
        s.inlay(d, (1, .009, .002), .25, .21, glow=1)
        s.inlay(s.oval(cx+x, cy-1, width-17, 4), (1, .065, .028), .1, .18, glow=1.6)
    panel(s, p((-24, -9), (19, -10), (9, 12), (-12, 12)), paint)
    s.age(456, wear=.25)
    rig.add(s, "Optics", 50, gloss=.21)

    jaw = (209, 247, 197)[model]
    s = Sheet(p((-112, 13), (-23, 22), (-10, 15), (17, 15), (30, 22), (111, 11),
                (134, 40), (115, jaw-20), (87, jaw), (-83, jaw), (-101, jaw-18)),
              ellipsoid(cx+4, cy+89, 135, 196, 92, 150, 2.7), 11)
    s.coat((.109, .106, .102), .66, .42)
    for side in (-1, 1):
        panel(s, p((side*97, 72), (side*132, 44), (side*120, jaw), (side*88, jaw)),
              STEEL, 8, 7)
        trim(s, [p((side*99, 54), (side*72, 72), (side*68, jaw-35))],
             p((side*85, 47), (side*79, jaw-22)))
    panel(s, p((-85, 27), (90, 27), (64, 54), (-60, 54)), SLATE, 7)
    for y in range(88, jaw-20, 22):
        panel(s, p((-69, y-5), (70, y-5), (63, y+7), (-62, y+7)), (.109, .106, .102), 4, 4)
    s.groove(p((-91, jaw-17), (87, jaw-17)), 3, 5)
    s.age(457, wear=.5)
    rig.add(s, "Mandible", 72)
    rig.glint(s, cx+42, cy+42, (.9, .95, 1), 430, (127, 61))
    light(rig)



def demon(rig):
    void(rig)
    beam(rig, stripe((72, -30), (242, 255), 108), GUNMETAL, lines=[[(60, 0), (220, 256)]])
    beam(rig, stripe((928, 5), (706, 308), 112), (.035, .107, .046), lines=[[(914, 0), (728, 283)]])
    beam(rig, stripe((-25, 426), (290, 604), 175), (.24, .056, .016), panels=[stripe((18, 418), (205, 530), 70)])
    for side in (-1, 1):
        x = 446 + side * 345
        beam(rig, stripe((x, 482), (x-side*178, 286), 50), IRON)
        beam(rig, stripe((x, 448), (x, 859), 34), BROWN)
        pilot_lights(rig, [(x+19, 736), (x+19, 754)], (.48, 1, .12), r=4, glow=2)
    suit(rig, [(26, 932), (54, 796), (206, 729), (455, 675), (800, 688), (978, 950)],
         ellipsoid(485, 929, 550, 286, 123, -112), (.147, .044, .026), 500)
    for side in (-1, 1):
        x = 475 + side*332
        suit(rig, [(x-154, 940), (x-160, 776), (x, 653), (x+150, 682), (x+180, 950)],
             ellipsoid(x, 850, 243, 242, 150, -84), TEAL, 502+side, metal=.4, wear=.65)
        rig.tube([(x-side*177, 566, -10), (x, 624, 55), (x-side*76, 774, 136), (x-side*92, 961, 108)],
                 25, rig.finish((.49, .36, .2), .83, .3), ribs=35, depth=.41, head=False)
        rig.tube([(x-side*202, 581, -5), (x, 620, 61), (x-side*135, 796, 106), (x-side*164, 945, 95)],
                 13, rig.finish(RUBBER), ribs=38, head=False)

    # Warm light falls across the exposed strip of skin between brow and mask.
    s = Sheet([(203, 303), (551, 253), (638, 351), (592, 590), (269, 598)],
              ellipsoid(425, 466, 236, 257, 133, 49), 16)
    flesh(s, 503, (.39, .105, .043), .5)
    s.h += 49*bump(s.x, s.y, 408, 474, 34, 87)
    eyes = [Eye((379, 427), (293, 420), 12, 9, None, (.18, .072, .02), (2, -3)),
            Eye((455, 422), (547, 407), 13, 10, None, (.18, .072, .02), (-4, -2))]
    for eye in eyes:
        eye.sink(s)
        eye.build(rig)
    eyebrow(rig, s, [(382, 405), (335, 389), (288, 393)], 17, BLACK, 504)
    eyebrow(rig, s, [(448, 402), (496, 382), (556, 382)], 19, BLACK, 505)
    rig.add(s, "Face", 35, skin=.08)
    rig.lamp((380, 528, 440), (431, 418, 162), (1, .46, .21), 53, 98)

    opening = [(250, 382), (583, 360), (602, 432), (574, 551), (480, 593), (314, 590), (259, 519)]
    s = Sheet([(185, 350), (183, 218), (287, 139), (440, 95), (610, 119), (664, 191),
               (684, 283), (732, 327), (748, 500), (699, 598), (624, 721), (419, 754),
               (274, 696), (188, 567), (148, 480)], ellipsoid(445, 412, 325, 333, 212, 53, 2.5, 371),
              14, smooth=True, holes=[opening])
    s.coat(TEAL, .47, .43)
    panel(s, [(154, 273), (191, 190), (399, 159), (413, 285), (177, 312)], (.024, .059, .063), 13)
    louvres(s, [(183, 237), (298, 221), (302, 294), (183, 306)], 5, slats=GUNMETAL)
    panel(s, [(176, 326), (655, 291), (692, 326), (660, 352), (178, 384)], TEAL, 14)
    for pts in ([(460, 230), (514, 168), (578, 134), (546, 171), (493, 238), (462, 234)],
                [(268, 184), (295, 160), (316, 157), (290, 181)],
                [(494, 341), (513, 327), (531, 326), (515, 341)],
                [(673, 278), (742, 314), (745, 356), (679, 308)],
                [(718, 438), (748, 425), (758, 503), (735, 508)]):
        s.inlay(pts, (.85, .036, .009), .17, .41, fray=7)
    trim(s, [[(308, 142), (322, 325)], [(418, 243), (658, 221), (666, 298)],
             [(219, 313), (656, 279)], [(454, 238), (460, 297)]],
         [(339, 198), (349, 271), (601, 259), (611, 324), (253, 347)])
    for side in (-1, 1):
        x = 437 + side*212
        panel(s, [(x-44, 415), (x+34, 384), (x+57, 531), (x+8, 588), (x-49, 555)], TEAL, 14, 9)
        panel(s, s.oval(x, 492, 28, 41), (.062, .143, .148), 10, 11)
        s.inlay(stripe((x-25, 568), (x+13, 545), 14), ORANGE, fray=6)
        s.bolt(x, 440)
    s.age(506, wear=.92, scratches=95)
    rig.add(s, "Demon combat shell", 116)

    s = Sheet([(205, 590), (316, 555), (359, 480), (418, 459), (487, 490), (532, 567),
               (697, 542), (643, 663), (455, 748), (310, 699)], ellipsoid(417, 590, 308, 204, 116, 200),
              15, smooth=True)
    s.coat(TEAL, .47, .38)
    for side in (-1, 1):
        line = [(425+side*86, 654), (425+side*202, 590)]
        panel(s, stripe(*line, 53, 32), GUNMETAL, 12, 7)
        s.inlay(stripe(*line, 6), ORANGE, fray=3)
        s.groove([(413+side*87, 681), (418+side*182, 637)], 6, 7)
    panel(s, s.oval(413, 607, 77, 102), RUBBER, 10, 6)
    panel(s, s.oval(413, 604, 66, 92), GUNMETAL, 10, 6)
    louvres(s, [(366, 556), (452, 551), (471, 619), (456, 651), (373, 656), (359, 619)], 7)
    trim(s, [[(353, 687), (413, 705), (484, 682)]], [(412, 536), (410, 672), (309, 614), (537, 596)])
    s.age(507, wear=.79)
    rig.add(s, "Rebreather", 86)
    light(rig, True)

def raider(rig):
    void(rig)
    beam(rig, stripe((-60, 264), (598, -94), 94), (.2, .043, .043),
         lines=[[(-50, 257), (470, -34)]])
    beam(rig, stripe((-40, 266), (356, 286), 73), (.24, .092, .067),
         panels=[stripe((166, 237), (163, 318), 36)])
    beam(rig, stripe((552, 253), (921, 175), 84), IRON, lines=[[(627, 269), (916, 206)]])
    beam(rig, stripe((-35, 480), (449, 479), 57), BROWN)
    pilot_lights(rig, [(87, 535), (102, 535)], (1, .56, .02))
    suit(rig, [(280, 524), (612, 553), (859, 930), (70, 941)],
         ellipsoid(517, 880, 380, 434, 170, -113), RUBBER, 520)
    # Mismatched salvaged shoulder bells, each fitted around a rubber pressure joint.
    for side in (1, -1):
        x = 442 + side*307
        s = Sheet([(x-246, 948), (x-244, 649), (x-149, 512), (x+39, 501), (x+234, 610),
                   (x+274, 943)], ellipsoid(x, 794, 301, 319, 175, -75 if side == 1 else -15), 15)
        s.coat((.185, .166, .15), .59, .41)
        for offset, width in ((-148, 61), (-42, 60), (63, 24)):
            line = [(x+offset-63, 479), (x+offset+85, 613)]
            s.inlay(stripe(*line, width), ORANGE, .21, .4, fray=7)
        panel(s, s.oval(x+side*-101, 785, 162, 194), RUBBER, -16, 9)
        panel(s, s.oval(x+side*-101, 785, 145, 171), IRON, 9, 8)
        s.inlay(stripe((x-240, 718), (x+189, 908), 61), ORANGE, fray=12)
        s.inlay(stripe((x-88, 544), (x+156, 745), 20), ORANGE, fray=6)
        s.groove([(x-210, 856), (x+137, 912)], 9, 13)
        trim(s, [[(x-85, 488), (x+40, 587)]], [(x-109, 662), (x+68, 672)])
        s.h += 6*s.noise(523, 60, 5)
        s.age(522+side, wear=1, scratches=98)
        rig.add(s, "Salvaged shoulder", 65, head=False)
    for x, y in ((558, 841), (577, 806), (598, 769)):
        rig.tube([(x-216, y-105, 8), (x-90, y, 124), (x, y-20, 137),
                  (x+54, y-126, 79), (x+49, y-164, 0)],
                 18, rig.finish(GUNMETAL, .7, .34), ribs=27, head=False)
    for center, line in ((280, [(110, 946), (264, 740), (422, 936)]),
                         (881, [(683, 935), (855, 591), (963, 569), (968, 932)])):
        s = Sheet(line, ellipsoid(center, 910, 227, 391, 126, 97), 18)
        s.coat((.36, .316, .256), .69, .39)
        trim(s, [[(684, 906), (875, 641)], [(312, 762), (416, 918)]], [(262, 828), (843, 781)])
        s.age(525, wear=.95, scratches=81)
        rig.add(s, "Harness", 95, head=False)

    s = Sheet([(247, 273), (304, 153), (486, 154), (629, 301), (644, 529), (543, 654),
               (384, 657), (290, 563)], ellipsoid(462, 439, 247, 285, 171, 18), 18, smooth=True)
    s.coat(GUNMETAL, .56, .41)
    panel(s, [(264, 428), (417, 497), (523, 499), (470, 619), (317, 607)], IRON, 14)
    louvres(s, [(326, 536), (469, 555), (455, 601), (343, 595)], 5, slats=GUNMETAL)
    s.inlay(stripe((498, 616), (478, 662), 15), ORANGE)
    s.age(527, wear=.92)
    rig.add(s, "Jaw guard", 63)

    s = Sheet([(258, 295), (639, 289), (651, 420), (613, 504), (497, 526), (342, 482),
               (281, 426)], ellipsoid(491, 364, 241, 230, 189, 57), 10, smooth=True)
    s.coat((.017, .012, .014), .38, .225)
    panel(s, [(251, 435), (409, 489), (558, 505), (653, 405), (646, 550), (266, 540)], IRON, 7)
    s.inlay(stripe((615, 473), (644, 424), 20), ORANGE, fray=4)
    s.rough += .12*(s.noise(528, 40, 4)-.5)
    rig.add(s, "Smoked face shield", 95, gloss=.39)
    rig.glint(s, 504, 403, (.82, .88, 1), 138, (76, 136))
    s = Sheet([(267, 287), (315, 157), (438, 117), (564, 128), (655, 230),
               (663, 347), (306, 356)], ellipsoid(477, 323, 229, 238, 217, 69), 11, smooth=True)
    s.coat(IRON, .58, .43)
    panel(s, [(297, 126), (478, 110), (533, 288), (302, 307)], GUNMETAL, 8)
    panel(s, [(269, 316), (662, 303), (683, 351), (272, 372)], BLACK)
    s.inlay([(361, 327), (513, 315), (557, 344), (367, 355)], (.66, .62, .51), fray=5)
    # Two red slashes with narrow amber centres continue across the white peak.
    for a, b, width in [((398, 193), (454, 276), 23), ((428, 186), (478, 270), 21),
                        ((418, 310), (432, 362), 16), ((464, 310), (499, 355), 22)]:
        s.inlay(stripe(a, b, width), (.91, .038, .005), .16, .38, fray=2)
        s.inlay(stripe(a, b, width * .45), (1, .36, .008), .16, .38, fray=1)
    for a, b, width in [((584, 306), (574, 338), 8), ((652, 304), (655, 342), 11)]:
        s.inlay(stripe(a, b, width), (1, .155, .002), .16, .38, fray=4)
    trim(s, [[(505, 122), (551, 182), (570, 255), (667, 252)], [(294, 314), (655, 298)]],
         [(369, 239), (541, 292), (639, 278)])
    s.age(529, wear=.97, scratches=128)
    rig.add(s, "Slashed helmet", 78)

    s = Sheet([(232, 282), (273, 245), (315, 323), (304, 461), (266, 510), (230, 447)],
              ellipsoid(269, 376, 57, 154, 110, 100), 10, smooth=True)
    s.coat(GUNMETAL, .74, .38)
    panel(s, s.oval(269, 382, 32, 91), IRON, 15, 11)
    panel(s, s.oval(271, 386, 21, 50), SLATE, -6)
    trim(s, bolts=[(272, 315), (270, 451)])
    s.age(530, wear=.87)
    rig.add(s, "Receiver", 114)
    light(rig, True)

def mercenary(rig):
    void(rig)
    beam(rig, stripe((18, 15), (297, 379), 174), (.038, .033, .036),
         lines=[[(52, -21), (337, 343)]])
    beam(rig, stripe((-30, 521), (263, 225), 52), IRON, lines=[[(0, 503), (254, 241)]])
    beam(rig, stripe((641, 360), (871, 360), 81), IRON, panels=[stripe((737, 323), (737, 399), 23)])
    beam(rig, stripe((850, 399), (937, 244), 62), GUNMETAL)
    beam(rig, stripe((-32, 642), (146, 790), 27), BROWN)
    suit(rig, [(-33, 937), (2, 809), (332, 733), (613, 746), (946, 815), (956, 946)],
         ellipsoid(451, 940, 682, 246, 120, -67), IRON, 540, metal=.3)
    for x in (237, 732):
        beam(rig, stripe((x, 741), (x-17, 862), 98), (.032, .046, .05), 65, bevel=14,
             lines=[[(x-49, 824), (x+31, 836)]])
    rig.tube([(448, 686, 0), (448, 819, 0)], 137, rig.finish(IRON, .83, .34), ribs=4, head=False)
    s = Sheet([(237, 757), (424, 780), (640, 749), (665, 827), (506, 878), (329, 862), (230, 813)],
              ellipsoid(441, 807, 249, 174, 126, 45), 14, smooth=True)
    s.coat(GUNMETAL, .65, .39)
    panel(s, [(350, 764), (538, 765), (524, 834), (394, 845)], STEEL, 9)
    trim(s, [[(259, 808), (392, 860), (514, 855), (646, 804)], [(426, 775), (434, 845)]],
         [(326, 820), (560, 817)])
    collar_mark(s, 409, 812)
    s.age(541)
    rig.add(s, "Pressure seal", 55, head=False)

    s = Sheet([(185, 271), (261, 139), (606, 134), (685, 233), (718, 448), (671, 591),
               (529, 702), (383, 710), (236, 626), (179, 490)],
              ellipsoid(447, 406, 292, 358, 208, 29), 14, smooth=True)
    s.coat((.034, .036, .037), .53, .4)
    for side in (-1, 1):
        x = 449 + side*198
        panel(s, stripe((x+side*53, 534), (x-side*86, 654), 32), IRON, 9)
        panel(s, s.oval(x-side*59, 612, 18), STEEL, 7)
        s.bolt(x-side*59, 612)
        panel(s, stripe((x+side*54, 378), (x+side*40, 262), 17), STEEL, 7)
    s.age(542)
    rig.add(s, "Ballistic shell", 93)

    s = Sheet([(185, 336), (690, 326), (693, 513), (580, 599), (335, 603), (209, 540)],
              ellipsoid(447, 434, 284, 302, 231, 39), 13, smooth=True)
    s.coat((.013, .018, .022), .4, .204)
    s.rough += .12*(s.noise(543, 82, 4)-.45)
    rig.add(s, "Polarized visor", 81, gloss=.31)
    rig.glint(s, 431, 430, (.76, .86, 1), 153, (218, 70))

    s = Sheet([(214, 372), (233, 207), (278, 140), (396, 96), (551, 104), (630, 153),
               (664, 245), (679, 360), (547, 378), (394, 395), (224, 380)],
              ellipsoid(438, 343, 274, 269, 217, 76, 2.5), 12, smooth=True)
    s.coat((.042, .056, .061), .62, .41)
    panel(s, [(262, 231), (607, 216), (636, 342), (261, 363)], GUNMETAL, 12)
    panel(s, [(276, 303), (572, 286), (582, 350), (274, 362)], IRON, 7)
    panel(s, [(353, 155), (571, 146), (514, 342), (383, 348)], IRON, 19, 10)
    panel(s, [(370, 169), (550, 163), (509, 266), (389, 270)], GUNMETAL, -9)
    louvres(s, [(387, 187), (529, 182), (506, 247), (399, 252)], 5, slats=GUNMETAL)
    panel(s, [(385, 277), (519, 272), (504, 324), (394, 327)], BLACK, -9)
    panel(s, [(397, 291), (501, 287), (493, 315), (403, 317)], STEEL, 14)
    panel(s, [(283, 286), (342, 284), (348, 313), (284, 316)], BLACK, -8)
    for x in (308, 330):
        s.inlay(s.oval(x, 299, 5, 7), (1, .009, .002), glow=.31)
    trim(s, [[(282, 152), (270, 255)], [(585, 155), (590, 213)], [(236, 367), (650, 352)],
             [(313, 137), (547, 126)]], [(297, 184), (612, 246), (364, 328), (531, 322)])
    s.age(545, wear=.7, scratches=68)
    rig.add(s, "Sight housing", 98)
    s = Sheet([(350, 624), (396, 507), (417, 483), (478, 483), (511, 527), (542, 653),
               (511, 695), (384, 694)], ellipsoid(444, 606, 119, 159, 92, 228), 13, smooth=True)
    s.coat(RUBBER, .34, .37)
    panel(s, [(361, 627), (421, 498), (471, 498), (524, 622), (502, 678), (381, 678)],
          (.46, .43, .38), 9, 8)
    louvres(s, [(418, 529), (473, 529), (503, 598), (391, 598)], 4, slats=(.55, .5, .46), rib=13)
    panel(s, [(389, 625), (501, 625), (493, 672), (393, 672)], BLACK, -12)
    panel(s, [(408, 630), (482, 630), (475, 668), (412, 668)], STEEL, 15)
    trim(s, [[(390, 610), (499, 610)]], [(379, 639), (509, 639)])
    s.age(546, wear=.65)
    rig.add(s, "Filter cartridge", 81)
    light(rig, True)



def compare(archive):
    """Four columns of paired frames for each speaker, private to the worktree."""
    import io
    from PIL import Image, ImageDraw, ImageFont
    from tachyon.archive import Region, directory

    page = Image.new("RGB", (4336, 3600), (20, 24, 31))
    pen = ImageDraw.Draw(page)
    large = ImageFont.load_default(34)
    small = ImageFont.load_default(22)
    pen.text((32, 22), "E14.3    /    IXU & PIRATES     +     COMM TRANSMISSIONS", (233, 236, 244), large)
    with archive.open("rb") as stream:
        _, entries = directory(Region(stream, "archive", 0, archive.stat().st_size))
        for row, name in enumerate(POSES):
            y = 86 + row*584
            for col in range(4):
                frame = f"{name}{col+1}"
                x = 32 + col*1076
                entry = entries[frame.upper()+".PCX"]
                with Image.open(io.BytesIO(entry.read(0, entry.size))) as im:
                    old = im.convert("RGB")
                    old.putalpha(im.point([0] + [255]*255, "L"))
                    old = old.resize((512, 512), Image.NEAREST)
                pen.text((x, y), f"{frame.upper()}    Previous 128 x 128", (244, 181, 95), small)
                page.paste(old, (x, y+40), old)
                pen.text((x+524, y), "Enhanced 512 x 512", (101, 226, 180), small)
                with Image.open(portraits.STUDIES / f"{frame}.png") as new:
                    page.paste(new, (x+524, y+40), new)
    path = LOCAL / "wave12d_ixu_pirates_compare.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)
    print(path)


BUILDERS = {
    "demnspk": demon,
    "mercspk": mercenary,
    "madspk": raider,
    "ixu3spk": lambda rig: ixu(rig, 0),
    "ixu4spk": lambda rig: ixu(rig, 1),
    "ixuspek": lambda rig: ixu(rig, 2),
}


def draw(speakers, draft):
    import bpy
    from tools.studio import comm_pilots

    for name in speakers:
        # Use the pilot studio unchanged. Keep the registration local to this shot.
        build = BUILDERS[name]
        with patch.dict(comm_pilots.PEOPLE, {name: build}):
            rig = portraits.studio(name, draft)
        rig.scene.render.use_persistent_data = True
        for i, pose in enumerate(POSES[name]):
            rig.pose(*pose)
            if name in PULSE:
                driver = bpy.data.materials["Optics"].node_tree.nodes["Glow"]
                driver.inputs[1].default_value = PULSE[name][i]
            rig.scene.render.filepath = str(LOCAL / "raw" / f"{name}{i+1}.png")
            if "FINISHED" not in bpy.ops.render.render(write_still=True):
                raise RuntimeError(name)
            if draft:
                break


def render(speakers, draft):
    from tools.probe import blender_path

    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    subprocess.run([str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1",
                    "-P", str(Path(__file__)), "--", *speakers, *(["--draft"] if draft else [])],
                   check=True)
    output = LOCAL / "draft" if draft else portraits.STUDIES
    for name in speakers:
        frames = tuple(f"{name}{i}" for i in range(1, 5))
        for frame in frames[:1] if draft else frames:
            target = output / f"{frame}.png"
            portraits.finish(frame, target)
            if frame == "ixuspek2":
                interference(target)


def interference(target):
    """Brief chroma dropout on the slate unit's second transmission."""
    from PIL import Image

    with Image.open(target) as im:
        a = np.array(im)
    rng = np.random.default_rng(143)
    noise = rng.normal(0, 7, (256, 256, 1)).repeat(2, 0).repeat(2, 1)
    a[..., :3] = np.clip(a[..., :3] + noise * (1, -.75, .85), 0, 255)
    Image.fromarray(a).save(target, optimize=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("names", nargs="+", choices=("all", *POSES))
    make.add_argument("--draft", action="store_true", help="render frame one only at preview settings")
    check = commands.add_parser("compare")
    check.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "compare":
        return compare(args.archive)
    render(list(POSES) if "all" in args.names else args.names, args.draft)


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        given = sys.argv[sys.argv.index("--") + 1:]
        draw([n for n in given if n != "--draft"], "--draft" in given)
    else:
        main()
