"""E14.3 GalSpan, Sol and pilot loops. Run as a module with render all or compare --archive PATH."""

import argparse
from functools import partial
import io
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import comm_factions, comm_pilots, portraits
from tools.studio.comm_insignia import bora_bars, collar_mark, shoulder
from tools.studio.comm_kit import (
    BLACK, GUNMETAL, RED, RUBBER, STEEL, Eye, beam, eyebrow, flesh, louvres, pilot_lights, stripe, suit, void,
)
from tools.studio.relief import Sheet, bump, curve, ellipsoid, plane, ramp

# Translation in 896-unit canvas coordinates, turn and nod in radians.
POSES = {
    "dorspk": ((0, 0, 0, 0), (5, 0, -.018, .002), (6, 1, -.023, .016), (8, 2, -.019, .036)),
    "kcspek": ((0, 0, 0, 0), (4, -2, -.008, -.013), (5, 0, -.006, .003), (6, 2, -.009, .016)),
    "noltspk": ((0, 0, 0, 0), (2, 0, -.007, -.004), (-2, 1, .008, .002), (10, 0, -.014, .006)),
    "randspk": ((0, 0, 0, 0), (2, -1, -.009, .003), (5, 1, -.016, .021), (6, 6, -.018, .042)),
    "ryanspk": ((0, 0, 0, 0), (4, -1, -.012, .003), (1, 5, -.004, -.008), (-2, 6, .005, -.007)),
    "samspk": ((0, 0, 0, 0), (-4, 0, .011, -.002), (4, 7, -.011, -.005), (8, 19, -.007, .003)),
    "solman": ((0, 0, 0, 0), (6, 0, -.009, .003), (-2, 1, .009, -.005), (0, 15, .003, .012)),
}
LOOPS = {key: tuple(f"{key}{i}" for i in range(1, 5)) for key in POSES}
NAMES = tuple(name for loop in LOOPS.values() for name in loop)
LOCAL = portraits.LOCAL


def pose(rig, key, phase):
    dx, dy, yaw, nod = POSES[key][phase]
    if key == "dorspk":
        rig.pose(dx - 18, dy + 4, yaw + .23, nod - .155, -.095)
    elif key == "noltspk":
        rig.pose(dx - 23, dy, yaw - .145, nod, .084)
    else:
        rig.pose(dx, dy, yaw, nod)


def draw(names, draft):
    import bpy

    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1")
    # Register only inside the Blender worker, retaining the pilot Cycles setup.
    previous, rig = None, None
    for name in names:
        key, phase = name[:-1], int(name[-1]) - 1
        if rig is None or previous != key:
            comm_pilots.PEOPLE[name] = partial(build, key=key, phase=phase)
            rig = portraits.studio(name, draft)
            previous = key
        else:
            if key != "solman":
                for obj in rig.expression:
                    bpy.data.objects.remove(obj, do_unlink=True)
                expression(rig, key, phase)
            pose(rig, key, phase)
        devices = bpy.context.preferences.addons["cycles"].preferences.devices
        if not any(d.use and d.type == "OPTIX" for d in devices):
            raise RuntimeError("No OptiX device")
        rig.scene.render.filepath = str(LOCAL / "raw" / f"{name}.png")
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)


def render(names, draft):
    from tools.probe import blender_path

    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    subprocess.run([str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1",
                    "-P", str(Path(__file__)), "--", *names, *(["--draft"] if draft else [])], check=True)
    target = LOCAL / "draft" if draft else portraits.STUDIES
    for name in names:
        portraits.finish(name, target / f"{name}.png")


def main():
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


class FactionRig:
    """Keep the stock cockpit, harness, shell and lights. Swap named fittings before meshing."""

    def __init__(self, rig, omit):
        self.rig, self.omit = rig, omit

    def __getattr__(self, name):
        return getattr(self.rig, name)

    def add(self, sheet, name, *args, **kwargs):
        if name not in self.omit:
            return self.rig.add(sheet, name, *args, **kwargs)

    def glint(self, *args):
        # The stock reflection cards target the removed visor.
        pass


def panel(s, points, height, tint, bevel=4, metal=.6):
    d = s.lift(points, height, bevel)
    s.coat(tint, metal, .37, d / 2)
    return d


def solman(rig):
    comm_factions.solcom(FactionRig(rig, {"Half visor", "Face", "Crown strip", "Liner"}))
    rig.camera.data.lens *= 1.09
    shell = ellipsoid(490, 420, 318, 330, 270, 0, 2.3, 390)
    s = Sheet([(388, 114), (458, 101), (552, 111), (560, 385), (534, 414), (408, 414), (378, 387)],
              lambda x, y: shell(x, y) + 36, 10)
    s.coat((.026, .03, .042), .45, .4)
    panel(s, [(398, 137), (542, 133), (544, 350), (398, 350)], -7, RUBBER)
    for y in (185, 266, 330):
        s.groove([(398, y), (544, y)], 3, 5)
    s.coat(STEEL, .6, .35, np.minimum(9 - s.edge, s.y - 370) / 2)
    s.age(401)
    rig.add(s, "Unmarked crown", 46)
    v = Sheet([(182, 394), (336, 374), (388, 380), (412, 407), (526, 407), (566, 376),
               (706, 379), (805, 402), (793, 494), (748, 566), (650, 640), (555, 673),
               (520, 631), (438, 631), (394, 673), (298, 622), (220, 549), (186, 478)],
              ellipsoid(490, 456, 342, 355, 257, 87, 2.45), 7)
    v.coat((.042, .026, .037), .3, .24)
    v.rough += .06 * (v.noise(402, 45) - .5)
    v.coat((.09, .08, .19), .5, .35, ramp(-v.edge, -7, -3))
    rig.add(v, "Panoramic visor", 28, gloss=.42)
    rig.glint(v, 431, 496, (1, .81, .75), 155, (400, 580), 1100)
    rig.glint(v, 572, 563, (.38, .34, 1), 155, (380, 320), 1000)


def face(rig, seed, cx, cy, width, skin, iris, opening, gaze, *, tilt=0, lashes=.7, stubble=.4,
         single=False, wide_jaw=False):
    """Shape the brow, cheekbones, nose bridge and lids inside the face seal."""
    a = width * .5
    jaw = ([(cx+a, cy+245), (cx-a, cy+245)] if wide_jaw else
           [(cx+a, cy+105), (cx+64, cy+197), (cx-64, cy+197), (cx-a, cy+105)])
    s = Sheet([(cx-a, cy-95), (cx+a, cy-95), *jaw],
              ellipsoid(cx, cy+76, a+12, 310, 177, 0, 2.35), 0)
    x, y = s.x, s.y
    nose = np.interp(y-cy, (-58, -10, 35, 108), (2, 12, 29, 58))
    spread = np.interp(y-cy, (-50, -10, 100), (24, 15, 28))
    s.h += nose * np.exp(-.5 * np.abs((x-cx)/spread)**2.4)
    blush = [(cx, cy+65, 24, 32, .35)]
    for side in (-1, 1):
        bx = cx + side * width * .225
        s.h += 12 * bump(x, y, bx, cy-36, 58, 16, -.12*side)
        s.h += 16 * bump(x, y, bx+side*33, cy+65, 50, 30, -.3*side)
        s.h -= 10 * bump(x, y, bx+side*44, cy+145, 40, 36)
        fold = [(cx+side*u, cy+v) for u, v in ((36, 88), (62, 130), (76, 178))]
        s.h -= 4 * np.exp(-(s.path(fold, True)/8)**2)
        bag = [(bx-42, cy+25), (bx, cy+32), (bx+42, cy+21)]
        s.h -= 1.8 * np.exp(-(s.path(bag, True)/5)**2)
        blush.append((bx+side*32, cy+64, 45, 30, .5))
    if seed in (420, 470, 480):
        for side in (-1, 1):
            bx = cx + side * width * .225
            s.h += 14 * bump(x, y, bx, cy-26, 67, 18)
            for offset in (26, 36):
                fold = [(bx-38*side, cy+offset), (bx, cy+offset+9), (bx+54*side, cy+offset-8)]
                s.h -= 3.6 * np.exp(-(s.path(fold, True)/3.6)**2)
    flesh(s, seed, skin, stubble, blush)
    eyes = []
    closed = []
    for side in ((1,) if single else (-1, 1)):
        row = cy + side * tilt
        bx = cx + side * width * .225
        w = width * .22
        if opening:
            eye = Eye((bx-side*w*.5, row+4), (bx+side*w*.5, row-4), opening, opening*.66,
                      w*.44, iris, gaze, .21, lashes)
            eye.sink(s)
            eyes.append(eye)
        else:
            # Keep the socket recessed during a blink. Wrap a continuous skin
            # surface over the ball, with a crease above the meeting lashes.
            u = (x-bx)*side / w
            v = y-row + 8*u
            socket = bump(x, y, bx, row-6, w*.63, w*.38)
            s.h -= w*.19*socket
            s.h += 10*bump(x, y, bx, row-2, 25, 14)
            crease = np.exp(-((v+15-30*u**2)/3.3)**2) * ramp(.53-np.abs(u), 0, .26)
            s.h -= 3*crease
            s.color *= (1-.34*socket-.23*crease)[..., None]
            lid = [(bx+side*w*t, row-8*t+8*(1-4*t*t)) for t in np.linspace(-.5, .5, 7)]
            d = s.groove(lid, 5, 3, True)
            s.coat((.024, .011, .008), 0, .5, ramp(-d, -4, -1))
            closed.append((side, lid))
        spine = [(bx+side*u, row+v) for u, v in ((-60, -20), (-30, -29), (18, -39), (65, -31))]
        eyebrow(rig, s, spine, 15 if lashes > 1 else 24, (.029, .016, .01), seed+side)
    rig.add(s, "Face", 10, skin=.12)
    for eye in eyes:
        eye.build(rig)
    for side, lid in closed:
        strands = []
        for px, py in curve(lid, count=7)[3:-2]:
            z = s.h[s.at(px, py)] + 3
            strands.append([(px, py, z), (px+side, py+2, z+4), (px+side*3, py+5*lashes, z+6)])
        rig.hair(strands, .6, rig.finish((.012, .008, .006), 0, .5))


def seal(rig, cx, cy, width, height, wide_jaw=False):
    a = width / 2
    hole = [(cx+a*u, cy+height*v) for u, v in
            ((-.86, 0), (.86, 0), (1, .18), (.96, .66), (.64, 1), (-.64, 1), (-.96, .66), (-1, .18))]
    outline = [(cx-a-37, cy-42), (cx+a+37, cy-42), (cx+a+62, cy+65),
               (cx+a+36, cy+height*.75), (cx+112, cy+height+43), (cx-112, cy+height+43),
               (cx-a-36, cy+height*.75), (cx-a-62, cy+65)]
    if wide_jaw:
        outline = [(cx-a-86, cy-65), (cx+a+86, cy-65), (cx+a+86, cy+height+65), (cx-a-86, cy+height+65)]
    s = Sheet(outline, ellipsoid(cx, cy+95, a+110, 350, 221, -8, 2.45), 8, holes=[curve(hole, True)])
    s.coat(RUBBER, .13, .5)
    for y in range(cy+40, cy+height, 70):
        s.groove([(cx-a-90, y), (cx+a+90, y)], 4, 6)
    s.age(412, wear=.17)
    rig.add(s, "Padded seal", 46)


def kc(rig):
    comm_factions.galspan(FactionRig(rig, {"Visor"}))
    rig.camera.data.lens *= 1.11
    seal(rig, 462, 340, 358, 250, wide_jaw=True)
    rig.lamp((1230, 820, 1200), (500, 480, 150), (1, .83, .6), 1400, 310)
    rig.lamp((460, 420, 1650), (460, 410, 140), (1, .94, .84), 480, 190)


def cockpit(rig, braces, seed):
    void(rig)
    for i, (start, end, width, color) in enumerate(braces):
        beam(rig, stripe(start, end, width), color, -300 + i*10, (.09, -.05), seed+i,
             lines=[[start, end]] if width > 70 else ())


def collar(rig, color, seed, top=710, *, patch=None, marked=False):
    suit(rig, [(-40, top+124), (122, top+62), (300, top), (610, top), (770, top+66),
               (940, top+130), (940, 980), (-40, 980)], ellipsoid(450, 990, 540, 310, 98, -118),
         color, seed, 12, insignia=patch, lines=[[(180, top), (124, 820), (120, 930)], [(720, top), (782, 820), (788, 930)]])
    s = Sheet([(254, top-130), (642, top-130), (653, top+60), (570, top+124), (335, top+124), (242, top+60)],
              ellipsoid(450, top, 234, 210, 125, -22), 12)
    s.coat(GUNMETAL, .68, .36)
    for y in (top, top+38, top+75):
        s.groove([(256, y-35), (450, y), (642, y-35)], 5, 9, True)
    panel(s, [(360, top+24), (500, top+25), (486, top+100), (384, top+100)], 11, STEEL)
    if marked:
        collar_mark(s, 412, top + 68)
    s.age(seed+1)
    rig.add(s, "Neck seal", 64, head=False)
    for i in range(3):
        rig.tube([(240, top+20*i, 25), (312, top+75+20*i, 112), (445, top+105+20*i, 134),
                  (595, top+75+20*i, 112), (665, top+20*i, 25)], 15, rig.finish(color, .2, .51),
                 46, .05, head=False)


FLIGHT_SHELL = ellipsoid(442, 395, 299, 319, 267, 0, 2.4, 303)


def flight(rig, sam):
    """Rand and Sam share a steel flight helmet. Sam wears the deep brow and longer face seal."""
    if sam:
        rig.camera.data.lens *= 1.14
    bronze = (.18, .13, .105)
    cockpit(rig, [
        ((-26, 0), (206, 537), 138, (.055, .049, .05)),
        ((720, 446), (964, 168), 160, GUNMETAL),
        ((720, 397), (944, 142), 36, STEEL),
        ((-40, 702), (185, 495), 42, bronze),
        ((712, 553), (946, 750), 69, bronze),
        ((718, 566), (940, 780), 16, STEEL),
        ((-60, 685), (280, 734), 44, (.13, .047, .024)),
        ((575, 719), (944, 656), 40, (.13, .047, .024)),
    ], 430)
    pilot_lights(rig, [(834, 736), (854, 745), (39, 627)], (1, .39, .06), -184, 4, 2)
    collar(rig, (.108, .098, .09), 440, marked=not sam)
    for side in (-1, 1):
        cx = 448 + side*278
        suit(rig, [(cx-65, 949), (cx-56, 804), (cx, 730), (cx+58, 793), (cx+68, 952)],
             ellipsoid(cx, 908, 90, 200, 80, -28), (.023, .033, .05), 444+side, 6, .26, .44)
    brow = 415 if sam else 352
    seal(rig, 447, brow+4, 344, 218)
    shell = FLIGHT_SHELL
    gap = [(228, brow), (660, brow), (650, 532), (598, 587), (536, 623), (342, 623), (251, 552)]
    s = Sheet([(448, 90), (578, 112), (669, 215), (696, 316), (725, 394), (697, 505),
               (622, 592), (520, 652), (373, 652), (252, 596), (184, 533), (155, 451),
               (168, 344), (218, 260), (248, 158), (342, 105)], shell, 13, smooth=True, holes=[gap])
    s.coat((.063, .079, .097), .58, .41)
    for side in (-1, 1):
        def rail(points):
            return [(448+side*x, y) for x, y in points]

        panel(s, rail([(181, 176), (210, 232), (230, brow-14), (186, brow-14)]), 11, GUNMETAL)
        for y in (241, 268, 295):
            s.groove(rail([(180, y), (252, y+10)]), 4, 6)
        panel(s, rail([(237, 330), (267, 365), (278, 456), (262, 516), (231, 475)]), 15, STEEL)
        panel(s, rail([(205, 518), (224, 533), (185, 586), (119, 617), (110, 595)]), 10, STEEL)
        for x, y in ((201, 276), (245, 474), (197, 554), (137, 604)):
            s.bolt(448+side*x, y)
    s.age(460)
    rig.add(s, "Flight shell", 52)
    s = Sheet([(236, brow-78), (644, brow-82), (664, brow+3), (457, brow+12), (230, brow+4)],
              lambda x, y: shell(x, y)+23, 9)
    s.coat(GUNMETAL, .56, .39)
    panel(s, [(256, brow-58), (354, brow-66), (375, brow-24), (255, brow-16)], 10, STEEL)
    for x in (309, 336):
        s.coat(RED, .1, .33, s.oval(x, brow-77, 6)/2, 1)
    s.age(461)
    rig.add(s, "Brow rail", 36, glow=2)
    for side in (-1, 1):
        rig.tube([(448+side*x, y, h) for x, y, h in ((225, 485, 173), (193, 540, 214),
                  (151, 573, 233), (82, 590, 248))], (12, 17, 20, 18), rig.finish(GUNMETAL, .71, .29), 11)
    y = 520 if sam else 434
    s = Sheet([(398, y+15), (423, y), (475, y), (498, y+15), (550, y+143), (540, y+205),
               (495, y+226), (393, y+226), (354, y+201), (345, y+136)],
              ellipsoid(448, y+135, 118, 180, 96, 213, 2.7), 13)
    s.coat((.36, .365, .37), .67, .37)
    panel(s, [(411, y+19), (480, y+19), (513, y+136), (376, y+136)], -12, BLACK)
    for j, (top, bottom, width) in enumerate(((29, 47, 32), (57, 73, 40), (82, 128, 51), (163, 206, 52))):
        if j == 3:
            panel(s, [(382, y+152), (508, y+152), (503, y+212), (388, y+212)], -10, RUBBER)
        panel(s, [(450-width, y+top), (440+width, y+top), (447+width, y+bottom), (443-width, y+bottom)],
              13, (.52, .51, .49))
    s.groove([(351, y+144), (545, y+144)], 3, 4)
    for x in (371, 523):
        s.bolt(x, y+163)
    s.age(463)
    rig.add(s, "Silver breather", 62)
    rig.lamp((-570, 450, 900), (360, 520, 160), (.89, .94, 1), 2050, 410)
    rig.lamp((1100, -370, 630), (530, 300, 140), (.66, .78, 1), 970, 370)
    rig.lamp((505, 710, 1820), (450, 480, 160), (1, .76, .53), 2110 if sam else 1540, 270)
    rig.lamp((1300, 670, -40), (620, 580, 100), (.75, .79, 1), 930, 260)


def flight_expression(rig, phase, sam):
    brow = 415 if sam else 352
    eye_y = 461 if sam else 413
    if sam:
        face(rig, 450, 447, eye_y, 374, (.65, .31, .115), (.12, .067, .026),
             (16, 17, 15, 0)[phase], ((-4, -3), (-1, -3), (1, -3), (0, 0))[phase], lashes=1.3, stubble=0)
    else:
        face(rig, 455, 447, eye_y, 384, (.47, .195, .091), (.092, .054, .029),
             (10, 11, 8, 6)[phase], ((0, -2), (-2, -3), (-1, -2), (1, -1))[phase], stubble=.66)
    b = brow-42
    s = Sheet([(332, 116), (384, 98), (538, 100), (575, 128), (553, b), (372, b)],
              lambda x, y: FLIGHT_SHELL(x, y)+48, 9)
    s.coat((.088, .099, .118), .63, .36)
    panel(s, [(353, 133), (553, 133), (532, b-76), (389, b-77)], 13, (.21, .20, .19))
    panel(s, [(417, 139), (530, 140), (520, b-96), (426, b-96)], -9, (.116, .102, .095))
    for y in range(157, b-94, 27):
        s.groove([(362, y), (417, y)], 4, 6)
    panel(s, [(382, b-64), (548, b-64), (543, b-20), (391, b-20)], -9, BLACK)
    t = (5, 5, 7, 10)[phase]
    s.age(462)
    s.coat(RED, 0, .33, np.minimum(t-np.abs(s.y-b+43), 72-np.abs(s.x-464))/2, (1, .85, 1.25, 1.65)[phase])
    rig.add(s, "Transmission lamp", 50, glow=2.1)


def expression(rig, key, phase):
    """Remesh the face and active brow lamp while retaining the fixed hardware."""
    existing = set(rig.head.children)
    if key in ("randspk", "samspk"):
        flight_expression(rig, phase, key == "samspk")
    elif key == "kcspek":
        face(rig, 420, 462, 405, 392, (.28, .12, .058), (.056, .032, .015),
                 (8, 10, 8, 7)[phase], ((-3, -3), (0, -3), (1, -2), (-2, -2))[phase], tilt=4, wide_jaw=True)
    elif key == "dorspk":
        face(rig, 470, 455, 411, 394, (.206, .071, .033), (.06, .032, .017),
             (12, 11, 14, 0)[phase], ((3, -4), (2, -4), (0, -2), (0, 0))[phase], tilt=-9)
    elif key == "ryanspk":
        face(rig, 475, 436, 409, 366, (.38, .152, .088), (.125, .075, .041),
             (12, 11, 9, 8)[phase], ((-2, -3), (0, -3), (2, -2), (-1, -2))[phase], single=True)
    else:
        face(rig, 480, 491, 413, 348, (.26, .107, .053), (.052, .039, .012),
             (10, 11, 10, 7)[phase], ((-1, -2), (1, -3), (-2, -3), (-3, -2))[phase], single=True)
    rig.expression = set(rig.head.children) - existing


def scout(rig, ryan):
    """Offset rangefinder, single ruby sight, segmented jaw and short filter."""
    rust, green = (.29, .092, .042), (.032, .195, .056)
    if ryan:
        cockpit(rig, [((-50, 50), (291, 278), 96, rust), ((-42, 489), (244, 177), 54, rust),
                      ((615, 266), (943, 20), 75, green), ((691, 206), (918, 425), 32, STEEL),
                      ((-30, 498), (305, 397), 104, rust), ((35, 467), (87, 740), 52, rust),
                      ((692, 430), (934, 320), 68, GUNMETAL)], 490)
        pilot_lights(rig, [(62, 419), (82, 414), (48, 460)], (1, .32, .11), -170, 4, 2)
        pilot_lights(rig, [(118, 562), (155, 542), (809, 578)], green, -171, 5, 3)
        collar(rig, (.16, .15, .14), 500, 676, patch=shoulder)
    else:
        cockpit(rig, [((-35, 88), (614, 57), 96, (.064, .058, .041)),
                      ((767, 306), (953, 335), 54, (.06, .1, .073)),
                      ((928, 196), (851, 986), 37, green), ((-10, 654), (253, 656), 149, BLACK)], 510)
        pilot_lights(rig, [(21, 557), (33, 557)], RED, -189, 3, .8)
        collar(rig, (.044, .042, .039), 520, 776)
        for j in range(4):
            y = 315 + j * 68
            beam(rig, stripe((-18, y), (176, y-44), 55), GUNMETAL, -122, seed=516+j)
            pilot_lights(rig, [(30, y-7), (57, y-13), (88, y-19)], green if j%2 else RED, -90, 6, 1)
    cx = 448 if ryan else 516
    tint = (.44, .314, .207) if ryan else (.105, .118, .047)
    paint = (.97, .127, .018) if ryan else (.016, .235, .009)
    seal(rig, cx-10, 347, 338, 244)
    shell = ellipsoid(cx, 351, 307, 315, 269, 0, 2.35, 402)

    def local(points):
        return [(cx+x, y) for x, y in points]

    s = Sheet(local([(-251, 287), (-218, 145), (-154, 84), (-48, 60), (75, 65), (184, 96),
                     (231, 165), (257, 298), (277, 385), (245, 529), (161, 642), (34, 708),
                     (-88, 691), (-207, 585), (-288, 468), (-294, 385)]), shell, 13, smooth=True,
              holes=[local([(-210, 348), (191, 348), (179, 507), (118, 588), (34, 623),
                            (-79, 610), (-180, 522)])])
    s.coat(tint, .29, .45)
    panel(s, local([(-90, 75), (88, 70), (169, 100), (151, 121), (-92, 124)]), -10, (.063, .044, .029))
    panel(s, local([(-5, 128), (24, 129), (15, 283), (-18, 291)]), -13, BLACK)
    panel(s, local([(188, 171), (207, 212), (216, 306), (173, 295)]), 12, GUNMETAL)
    if ryan:
        bora_bars(s, local([(39, 192), (75, 139), (146, 114), (193, 121), (194, 140), (137, 199)]),
                  local([(32, 172), (175, 174)]), paint)
        s.inlay(local([(-200, 136), (-168, 99), (-83, 72), (-99, 88)]), paint, fray=2)
    else:
        bora_bars(s, local([(18, 78), (91, 102), (162, 151), (116, 199), (41, 188), (67, 164)]),
                  local([(30, 166), (150, 178)]), paint)
    for y in (166, 242, 295):
        s.groove(local([(20, y), (130, y+7), (220, y+28)]), 3, 5, True)
    for x, y in ((37, 243), (156, 222), (160, 270), (216, 325), (-203, 192), (-114, 122)):
        s.bolt(cx+x, y, 4)
    s.age(530, wear=.65)
    rig.add(s, "Scout helmet", 48)
    s = Sheet(local([(-230, 310), (-83, 301), (121, 304), (231, 319), (250, 367), (87, 352),
                     (-216, 354)]), lambda x, y: shell(x, y)+28-.18*(y-320), 8)
    s.coat(tint, .42, .39)
    panel(s, local([(-44, 320), (206, 316), (204, 350), (-38, 351)]), 8, (.68, .56, .34))
    s.inlay(local([(-24, 349), (25, 322), (185, 319), (161, 347)]), paint, .08, .36, .45 if ryan else .95, fray=2)
    s.age(531)
    rig.add(s, "Painted brim", 39, glow=1.3)
    s = Sheet(local([(-254, 194), (-155, 170), (1, 171), (7, 272), (-77, 285), (-78, 327),
                     (-232, 335), (-250, 299)]), lambda x, y: .76*shell(x, y)+113, 9)
    s.coat((.057, .063, .061), .51, .43)
    panel(s, local([(-222, 201), (-106, 188), (-106, 314), (-219, 310)]), 9, GUNMETAL)
    panel(s, local([(-202, 219), (-122, 208), (-121, 285), (-202, 284)]), -10, RUBBER)
    panel(s, local([(-89, 184), (-10, 183), (-8, 261), (-83, 263)]), 12, (.163, .178, .172))
    louvres(s, local([(-198, 230), (-128, 224), (-129, 275), (-199, 277)]), 4, 7, GUNMETAL)
    for x in (-233, -96):
        for y in (211, 307):
            s.bolt(cx+x, y)
    s.age(532)
    rig.add(s, "Rangefinder", 54)
    x0 = cx-67 if ryan else cx-88
    s = Sheet([(x0-108, 361), (x0+55, 362), (x0+56, 466), (x0-54, 464), (x0-96, 428)],
              plane(249, .09, 0), 9)
    s.coat((.2, .21, .2) if ryan else GUNMETAL, .48, .39)
    for radius, depth, color in ((41, 12, STEEL), (33, -8, BLACK), (25, 9, GUNMETAL), (17, -10, BLACK)):
        panel(s, s.oval(x0, 414, radius), depth, color)
    for p in ((x0+44, 376), (x0+43, 451), (x0-89, 375)):
        s.bolt(*p, 4)
    s.age(533)
    s.coat(RED, 0, .1, s.oval(x0, 414, 9)/2, 1)
    rig.add(s, "Ruby sight", 66, glow=2.8)
    jaw = ellipsoid(cx, 445, 333, 335, 246, 7, 2.4)
    for side in (-1, 1):
        def cheek(points):
            return local([(x*side, y) for x, y in points])

        s = Sheet(cheek([(228, 303), (285, 332), (300, 436), (273, 551), (212, 633),
                         (99, 698), (6, 714), (26, 636), (119, 586), (188, 530), (212, 448)]),
                  jaw, 15, smooth=True)
        s.coat((.143, .122, .088), .38, .48)
        panel(s, cheek([(215, 372), (277, 357), (288, 435), (244, 487), (208, 456)]), 11, tint)
        panel(s, cheek([(44, 643), (148, 574), (214, 504), (188, 592), (81, 677)]), 11, tint)
        for p in ([(204, 451), (301, 447)], [(158, 554), (232, 623)], [(86, 608), (116, 704)]):
            s.groove(cheek(p), 4, 7)
        s.bolt(cx+side*245, 418, 8)
        s.age(536+side)
        rig.add(s, "Jaw guard", 56)
    def filter_points(points):
        if ryan:
            return local(points)
        return [(cx + 1.29*x - .19*(y-470), 470 + 1.09*(y-470)) for x, y in points]

    s = Sheet(filter_points([(-26, 471), (11, 474), (63, 546), (76, 616), (45, 681), (6, 710),
                     (-53, 691), (-94, 616), (-92, 555)]), ellipsoid(cx-10 if ryan else cx-40, 590, 124 if ryan else 165, 152, 93, 203, 2.6), 13, smooth=True)
    s.coat((.163, .129, .084), .48, .44)
    panel(s, filter_points([(-66, 528), (-20, 488), (20, 518), (53, 571), (28, 672), (-42, 668)]), 10, GUNMETAL)
    louvres(s, filter_points([(-36, 530), (11, 530), (35, 603), (-53, 603)]), 5, 9, (.112, .12, .11))
    panel(s, filter_points([(-49, 613), (30, 613), (17, 651), (-40, 651)]), -8, BLACK)
    panel(s, filter_points([(-35, 622), (16, 622), (12, 643), (-28, 643)]), 9, GUNMETAL)
    s.age(538)
    rig.add(s, "Filter", 62)
    rig.lamp((1150, -330, 1180), (560, 380, 130), (1, .9, .71), 2350 if ryan else 1240, 340)
    rig.lamp((680, 625, 1780), (530, 460, 170), (1, .82, .65), 910, 280)
    rig.lamp((-680, 600, 380), (310, 545, 110), (1, .27, .092), 1780, 290)
    rig.lamp((1250, 575, 40), (700, 490, 110), (.35, 1, .54), 735, 230)
    if not ryan:
        rig.lamp((940, 514, 561), (564, 483, 165), (1, .81, .54), 340, 160)


def dor(rig):
    """Twin white crown stripes, a narrow eye slit and a wraparound armoured mask."""
    slate = (.063, .068, .087)
    cockpit(rig, [
        ((31, -16), (265, 431), 134, (.12, .104, .103)),
        ((-56, 607), (281, 409), 72, GUNMETAL),
        ((-34, 545), (236, 401), 19, STEEL),
        ((632, 470), (965, 409), 78, slate),
        ((-36, 640), (111, 920), 44, (.14, .055, .031)),
    ], 540)
    pilot_lights(rig, [(36, 668), (45, 689)], (1, .36, .08), -183, 4, 1)
    collar(rig, (.034, .042, .052), 550, 727)
    shell = ellipsoid(459, 417, 300, 348, 270, 0, 2.32, 362)
    gap = [(219, 370), (669, 335), (678, 475), (232, 526)]
    s = Sheet([(175, 367), (216, 258), (307, 163), (401, 112), (527, 90), (628, 118),
               (685, 206), (710, 307), (765, 396), (760, 540), (703, 646), (568, 731),
               (394, 765), (259, 726), (190, 646), (186, 501)], shell, 15, smooth=True, holes=[gap])
    s.coat(slate, .57, .42)
    panel(s, [(263, 251), (374, 137), (544, 98), (619, 126), (646, 274), (349, 292)], 12, (.094, .092, .113))
    panel(s, [(480, 110), (576, 117), (636, 149), (608, 208), (482, 220)], -10, (.113, .11, .147))
    for x, w in ((372, 33), (433, 31)):
        s.inlay([(x, 124), (x+w, 113), (x+w-10, 252), (x-10, 255)], (.65, .68, .83), .29, .38)
    s.inlay([(405, 118), (433, 115), (423, 254), (395, 255)], BLACK)
    panel(s, [(191, 298), (285, 251), (483, 229), (494, 315), (197, 344)], 17, GUNMETAL)
    panel(s, [(481, 228), (654, 207), (703, 297), (499, 323)], 9, (.114, .111, .134))
    panel(s, [(685, 315), (735, 359), (762, 422), (743, 560), (686, 593)], 13, (.2, .19, .21))
    for p in ([(227, 308), (352, 284), (471, 277)], [(514, 270), (672, 251)],
              [(684, 453), (757, 441)], [(695, 503), (738, 499)], [(185, 437), (226, 422)]):
        s.groove(p, 4, 6)
    for x, y in ((263, 288), (464, 253), (513, 247), (659, 263), (718, 395), (706, 542)):
        s.bolt(x, y)
    s.age(553)
    rig.add(s, "Striped shell", 53)
    seal(rig, 455, 361, 340, 150)
    s = Sheet([(188, 339), (304, 316), (521, 292), (690, 285), (708, 325), (302, 371), (186, 383)],
              lambda x, y: shell(x, y)+29-.22*(y-314), 9)
    s.coat((.028, .034, .046), .56, .41)
    s.age(554)
    rig.add(s, "Sloped brow", 42)
    hose = rig.finish((.078, .083, .094), .43, .38, .22)
    for points in ([(339, 658, 198), (338, 754, 159), (262, 829, 126), (121, 856, 98), (-45, 858, 50)],
                   [(563, 632, 198), (636, 713, 180), (755, 819, 161), (840, 811, 126), (951, 706, 70)]):
        rig.tube(points, (37, 43, 46, 45, 42), hose, 33, .14)
    s = Sheet([(189, 497), (338, 470), (553, 449), (717, 435), (727, 479), (565, 522),
               (732, 523), (736, 586), (599, 633), (516, 741), (369, 759), (305, 665),
               (194, 639)], ellipsoid(448, 546, 319, 326, 230, 87, 2.4), 13)
    s.coat((.087, .101, .121), .61, .39)
    for points in ([(204, 575), (313, 506), (341, 605)], [(552, 492), (640, 530), (558, 566)]):
        panel(s, points, 12, (.304, .307, .36))
    panel(s, [(311, 511), (355, 474), (524, 458), (576, 504), (512, 735), (377, 756)], 17, slate)
    panel(s, [(346, 514), (518, 493), (500, 600), (357, 612)], -14, BLACK)
    panel(s, [(368, 524), (499, 510), (495, 590), (373, 596)], 12, (.16, .177, .186))
    louvres(s, [(364, 617), (500, 608), (478, 710), (392, 717)], 4, 12, GUNMETAL)
    for p in ([(192, 552), (302, 487)], [(579, 606), (711, 558)], [(336, 592), (360, 687)]):
        s.groove(p, 4, 6)
    for p in ((213, 611), (321, 582), (545, 555), (655, 564), (382, 493), (494, 482)):
        s.bolt(*p)
    s.age(555)
    s.inlay([(372, 565), (491, 555), (490, 567), (373, 576)], (1, .56, .47), 0, .28, 1)
    rig.add(s, "Wraparound breather", 69, glow=1.45)
    intake = Sheet([(247, 550), (440, 513), (469, 700), (304, 745), (232, 670)],
                   ellipsoid(344, 622, 163, 154, 78, 304), 12)
    intake.coat(slate, .57, .41)
    louvres(intake, [(267, 566), (421, 539), (440, 677), (289, 709)], 6, 12, GUNMETAL)
    rig.add(intake, "Port intake", 73)
    x, y = 678, 641
    s = Sheet([(x-42, y), (x, y-45), (x+42, y), (x, y+45)], plane(218), 9, smooth=True)
    s.coat(GUNMETAL, .75, .35)
    for r, h, color in ((32, 12, STEEL), (24, -13, BLACK), (14, 9, STEEL)):
        panel(s, s.oval(x, y, r), h, color)
    s.age(557)
    rig.add(s, "Intake valve", 66)
    rig.lamp((1420, 520, 521), (632, 461, 150), (1, .37, .205), 2480, 302)
    rig.lamp((750, -240, 1370), (464, 244, 155), (.78, .79, 1), 1540, 390)
    rig.lamp((-790, 432, 674), (256, 474, 120), (.67, .8, 1), 1200, 371)
    rig.lamp((484, 503, 1640), (451, 437, 161), (1, .75, .55), 1190, 241)


def compare(archive):
    """Private 7-row sheet. Each pair shows a nearest-neighbour reference and its rendered plate."""
    from PIL import Image, ImageDraw, ImageFont
    from tachyon.archive import Region, directory

    size, gap, header = portraits.SIZE, 20, 60
    pitch = size * 2 + 3 * gap
    page = Image.new("RGB", (4*pitch+gap, len(LOOPS)*(size+header+gap)), (24, 26, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(22)
    with archive.open("rb") as stream:
        _, entries = directory(Region(stream, "archive", 0, archive.stat().st_size))
        for row, loop in enumerate(LOOPS.values()):
            for col, name in enumerate(loop):
                x, y = gap+col*pitch, row*(size+header+gap)
                entry = entries[f"{name.upper()}.PCX"]
                with Image.open(io.BytesIO(entry.read(0, entry.size))) as image:
                    old = image.convert("RGB")
                    old.putalpha(image.point([0]+[255]*255, "L"))
                old = old.resize((size, size), Image.NEAREST)
                pen.text((x, y+18), f"{name.upper()}   Previous 128 x 128", (240, 180, 90), font)
                page.paste(old, (x, y+header), old)
                x += size+gap
                pen.text((x, y+18), f"{name.upper()}   Enhanced 512 x 512", (120, 235, 140), font)
                with Image.open(portraits.STUDIES / f"{name}.png") as plate:
                    page.paste(plate, (x, y+header), plate)
    path = LOCAL / "wave12c_galspan_sol_compare.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    page.save(path)
    print(path)


def build(rig, key, phase):
    if key == "solman":
        solman(rig)
    elif key == "kcspek":
        kc(rig)
    elif key == "dorspk":
        dor(rig)
    elif key in ("randspk", "samspk"):
        flight(rig, key == "samspk")
    else:
        scout(rig, key == "ryanspk")
    if key != "solman":
        expression(rig, key, phase)
    pose(rig, key, phase)


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        given = sys.argv[sys.argv.index("--") + 1:]
        draw([n for n in given if n != "--draft"], "--draft" in given)
    else:
        main()
