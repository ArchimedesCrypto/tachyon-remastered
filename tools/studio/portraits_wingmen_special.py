"""Original E14.3 wingman and named pilot loops.

python -m tools.studio.portraits_wingmen_special render all
python -m tools.studio.portraits_wingmen_special compare --archive PATH

Only compare reads the game archive. The contact sheet stays in .local.
"""

import argparse
from functools import partial
import io
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import comm_pilots, portraits
from tools.studio.comm_insignia import bora_bars, galspan
from tools.studio.comm_kit import (
    BLACK, GUNMETAL, RED, STEEL, Eye, beam, eyebrow, flesh, louvres, pilot_lights,
    stripe, suit, void,
)
from tools.studio.relief import Sheet, bump, dome, ellipsoid, ramp

LOOPS = {
    key: tuple(key + suffix for suffix in ("abcd" if key == "wing2sp" else "1234"))
    for key in ("pixispk", "suspk", "taraspk", "toraspk", "wing1sp", "wing2sp")
}
LOCAL = portraits.LOCAL
# Shell enamel, trim, face, iris, eye opening, eye spacing and rim light.
PALETTES = {
    "pixispk": ((.105, .027, .035), (.63, .46, .29), (.36, .156, .073), (.16, .08, .024), 15, 94, (.85, .68, 1)),
    "suspk": ((.35, .272, .155), (.42, .32, .18), (.55, .231, .116), (.05, .13, .12), 18, 97, (.54, 1, .51)),
    "taraspk": ((.19, .205, .15), (.87, .054, .012), (.262, .096, .048), (.22, .12, .04), 16, 103, (.45, .9, .72)),
    "toraspk": ((.12, .21, .27), (.67, .72, .63), (.29, .112, .046), (.045, .021, .01), 14, 90, (.38, .75, 1)),
    "wing1sp": ((.35, .35, .34), (.055, .078, .12), (.41, .163, .077), (.118, .064, .02), 13, 106, (1, .44, .21)),
    "wing2sp": ((.33, .34, .35), (.042, .063, .105), (.255, .109, .07), (.09, .133, .094), 17, 101, (.96, .38, .24)),
}
# Camera magnification, neck translation, yaw, pitch and roll.
FRAMING = {
    "pixispk": (.96, -13, 18, .055, .015, .035),
    "suspk": (1.03, 24, 10, -.105, .035, -.045),
    "taraspk": (1.06, 4, 8, -.18, .01, .145),
    "toraspk": (1.00, -29, -9, .34, -.05, -.075),
    "wing1sp": (1.22, 15, 29, -.215, .025, .11),
    "wing2sp": (1.37, -25, 58, .155, -.165, -.06),
}
BLINK = {"pixispk": 3, "suspk": 3, "toraspk": 3, "wing1sp": 2, "wing2sp": 1}
POSES = ((0, 0, 0, 0), (-2, 3, -.012, .008), (2, -4, .014, -.012), (1, 2, .005, .011))
IVORY = (.56, .52, .42)
SLATE = (.028, .04, .052)


def cabin(rig, shell, rim, seed, key):
    void(rig)
    for side in (-1, 1):
        x = 448 + side * 385
        offset = 40 * (seed % 3)
        beam(rig, stripe((x - side * offset, -50), (x + side * 74, 418), 110, 42),
             GUNMETAL, -300, (.2 * side, 0), seed)
        beam(rig, stripe((x, 118 + offset), (x - side * 125, 775), 50, 96),
             SLATE, -250, (-.18 * side, 0), seed + 1)
        beam(rig, stripe((x + side * 100, 535), (x - side * 180, 290 + offset), 68),
             shell, -214, seed=seed + 3)
        beam(rig, stripe((x, 483), (x, 772), 100), SLATE, -155, seed=seed + 5,
             lines=[[(x - 35, y), (x + 35, y)] for y in (525, 605, 660)])
        pilot_lights(rig, [(x - 16, 554), (x + 12, 554), (x - 16, 580)],
                     rim if side > 0 else RED, -130, 6, 3)
        suit(rig, [(x - 230, 950), (x - 180, 755), (x, 694), (x + 182, 800), (x + 220, 950)],
             ellipsoid(x, 889, 255, 215, 122, -77), SLATE, seed + side,
             lines=[[(x - 120, 746), (x - 35, 814), (x, 926)]])
    suit(rig, [(132, 960), (171, 700), (312, 625), (611, 640), (735, 760), (780, 952)],
         ellipsoid(448, 790, 380, 268, 146, -20), GUNMETAL, seed + 12)
    collar = Sheet([(167, 665), (330, 729), (543, 735), (724, 665), (695, 763),
                    (533, 837), (355, 837), (205, 772)], ellipsoid(448, 730, 334, 217, 160, 28), 14)
    collar.coat((.61, .132, .018) if key == "toraspk" else shell, .38, .45)
    if key == "pixispk":
        for x in (108, 783):
            pad = Sheet([(x-72, 799), (x-57, 606), (x+13, 571), (x+76, 656), (x+72, 784)],
                        ellipsoid(x, 692, 103, 159, 116, 53), 15)
            pad.coat(shell, .51, .39)
            louvres(pad, [(x-42, 654), (x+35, 644), (x+41, 729), (x-43, 739)], 4)
            rig.add(pad, "Shoulder vent", 49, head=False)
    collar.groove([(187, 713), (327, 775), (534, 784), (710, 718)], 6, 9)
    for x in (285, 558):
        collar.lift([(x, 732), (x + 50, 732), (x + 42, 829), (x + 12, 829)], 11)
        collar.bolt(x + 25, 781)
    if key == "pixispk":
        collar.inlay([(473, 821), (508, 776), (542, 821)], (.85, .74, .54), .32, .38)
    collar.age(seed)
    rig.add(collar, "Pressure lock", 55, head=False)


def face(rig, key, tone, iris, opening, spacing, seed, blink):
    s = Sheet([(222, 265), (670, 265), (666, 498), (565, 644), (340, 644), (230, 518)],
              ellipsoid(448, 405, 263, 312, 178, 48), 10)
    x, y = s.x, s.y
    s.h += 42 * bump(x, y, 448, 460, 25, 74)
    flesh(s, seed, np.asarray(tone) * (.54, .45, .38), .34, [(340, 452, 47, 28, .44), (556, 451, 47, 28, .45)])
    eyes = []
    for side in (-1, 1):
        cx = 448 + side * spacing
        s.h += 16 * bump(x, y, cx, 344, 64, 21, -.16 * side)
        s.h += 22 * bump(x, y, cx + 24 * side, 455, 63, 34, -.32 * side)
        if key == "taraspk" and side < 0:
            continue
        lash = 1.12 if key in ("suspk", "taraspk", "pixispk") else .55
        if blink:
            # Close the skin across the socket. A thin opening would let the
            # convex cornea and its highlight protrude through the eyelid.
            s.h -= 18 * bump(x, y, cx, 387, 64, 36)
            s.h += 16 * bump(x, y, cx, 393, 33, 18)
            lid = s.path([(cx - 49 * side, 399), (cx, 405), (cx + 52 * side, 390)], True)
            s.h -= 4 * np.exp(-(lid / 4) ** 2)
            s.coat((.035, .013, .009), 0, .52, ramp(lid, 4 * lash + 1, 1))
            s.color *= (1 - .19 * bump(x, y, cx, 389, 51, 18))[..., None]
        else:
            eye = Eye((cx - 49 * side, 399), (cx + 52 * side, 390), opening * .64, 7,
                      48, iris, (-4 * side, -8 if key == "wing2sp" else -3), .208, lash)
            eye.sink(s)
            eyes.append(eye)
        eyebrow(rig, s, [(cx - 58 * side, 365), (cx - 12 * side, 351),
                         (cx + 34 * side, 346), (cx + 65 * side, 355)],
                19 / lash ** .5, (.037, .017, .011), seed + side)
    rig.add(s, "Face", 25, skin=.12)
    for eye in eyes:
        eye.build(rig)


def crown(rig, key, paint, trim, seed):
    heavy = key.startswith("wing")
    rescue = key in ("suspk", "taraspk")
    top = 23 if heavy else 49 if rescue else 71
    width = 341 if heavy else 315 if rescue else 294
    shell = ellipsoid(448, 374, width + 8, 336 - top + 57, 256, 23, 2.55, 408)
    outline = [(448, top), (625, top + 29), (448 + width - 35, 191), (448 + width, 381),
               (448 + width - 30, 565), (634, 697), (490, 750), (337, 730), (203, 622),
               (448 - width, 439), (448 - width + 16, 241), (291, top + 34)]
    aperture = [(221, 327), (332, 303), (569, 303), (681, 333), (649, 484),
                (535, 570), (361, 570), (245, 488)]
    if key == "pixispk":
        aperture = [(291, 354), (596, 354), (625, 436), (535, 495), (354, 495), (270, 432)]
    elif heavy:
        aperture = [(228, 357), (648, 352), (654, 426), (560, 460), (324, 462), (237, 441)]
    s = Sheet(outline, shell, 14, smooth=True, holes=[aperture])
    s.coat(paint, .46, .414)
    seal = s.path(aperture + [aperture[0]])
    s.h += 10 * dome((24 - seal) / 9)
    s.coat(BLACK, .2, .5, ramp(seal, 23, 20))
    for side in (-1, 1):
        x = 448 + side * (width - 44)
        s.groove([(448 + 170 * side, top + 21), (x - 24 * side, 246), (x, 460)], 4, 7)
        s.groove([(x, 249), (x + 60 * side, 232)], 4, 5)
        for y in (270, 458, 509):
            s.bolt(x, y, 6)
    if rescue:
        d = s.lift([(241, 72), (484, 18), (458, 284), (213, 313)], 12, 7)
        s.coat(SLATE, .55, .35, d / 2)
        louvres(s, [(305, 150), (438, 127), (430, 235), (291, 251)], 6, slats=GUNMETAL)
        bora_bars(s, [(502, 142), (531, 103), (585, 82), (654, 75), (681, 91), (624, 145)],
                  [(493, 123), (666, 124)], trim)
        s.inlay([(243, 116), (276, 85), (351, 65), (319, 85)], trim, .15, .4)
    elif heavy:
        s.inlay([(442, top + 3), (467, top + 8), (480, 213), (451, 213)], trim, .4, .4)
        s.inlay([(467, top + 8), (510, top + 20), (521, 213), (480, 213)], IVORY, .4, .4)
        s.groove([(165, 266), (340, 214), (536, 213), (741, 265)], 6, 8)
        louvres(s, [(379, 244), (535, 243), (527, 283), (386, 283)], 3)
    elif key == "pixispk":
        # Rectangular metal register with a stepped inset on the retail helmet.
        panel = s.lift([(371, 115), (504, 103), (497, 259), (373, 267)], 9, 5)
        s.inlay(panel, (.42, .35, .29), .6, .39)
        s.inlay(s.lift(panel - 9, -7, 3), SLATE, .45, .4)
        s.inlay(s.lift(panel - 16, 5, 3), (.31, .25, .21), .5, .4)
        s.groove([(413, 124), (412, 217), (484, 213)], 5, 6)
        for y in (161, 192, 222):
            s.groove([(387, y), (411, y - 2)], 4, 5)
    else:
        galspan(s, 490, 152, 84, 55, .05)
        tab = s.lift([(445, 207), (526, 210), (534, 271), (440, 270)], 7, 4)
        s.inlay(tab, IVORY, .55, .38)
        for x in (470, 507):
            s.lift(s.oval(x, 237, 8), -5)
    s.age(seed, wear=.58)
    rig.add(s, "Crown", 53)
    brim = Sheet([(179, 301), (322, 272), (562, 272), (714, 304), (683, 350),
                  (566, 322), (330, 322), (204, 349)], lambda x, y: shell(x, y) + 26, 8)
    brim.coat(GUNMETAL if rescue else paint, .55, .34)
    if rescue:
        brim.inlay([(407, 314), (477, 278), (648, 294), (608, 316)], trim, .2, .41)
        brim.inlay([(387, 313), (408, 282), (477, 278), (407, 314)], IVORY, .3, .4)
    elif not heavy:
        brim.inlay(stripe((337, 299), (555, 299), 9), trim, .35, .42)
    brim.age(seed + 2)
    rig.add(brim, "Peak", 45)


def optics(rig):
    s = Sheet([(240, 324), (385, 318), (436, 361), (432, 444), (370, 489), (246, 470)],
              ellipsoid(342, 395, 157, 151, 89, 199), 8)
    s.coat(SLATE, .52, .37)
    for radius, color in ((45, STEEL), (38, BLACK), (31, GUNMETAL), (24, (.06, .003, .002))):
        d = s.oval(342, 395, radius)
        s.h += 6 * dome(d / 4)
        s.coat(color, .66, .25, d / 2)
    s.age(820)
    s.coat(RED, .24, .21, ramp(s.oval(342, 395, 15), 0, 12), 1)
    lens = rig.add(s, "Rangefinder", 60, gloss=.32, glow=6)
    lamp = rig.lamp((358, 401, 343), (428, 427, 252), RED, 8, 37)
    return lens.active_material.node_tree.nodes["Glow"], lamp.data


def respirator(rig, key, paint, trim, seed):
    heavy = key.startswith("wing")
    rescue = key in ("suspk", "taraspk")
    light = not heavy and not rescue
    for side in (-1, 1):
        def pair(points):
            return [(448 + side * x * (.81 if rescue else 1), y) for x, y in points]

        if light:
            hose = rig.finish(SLATE, .44, .34, .2)
            rig.tube([(448 + side * x, y, z) for x, y, z in
                      ((257, 446, 202), (221, 545, 245), (133, 596, 283), (81, 600, 303))],
                     (17, 23, 21, 19), hose, 13, .28)
        else:
            s = Sheet(pair([(71, 522), (231, 467), (308, 408), (345, 501), (290, 644),
                            (162, 722), (69, 663)]), ellipsoid(448, 541, 379, 303, 277, 42, 2.3), 13)
            s.coat(paint, .55, .4)
            d = s.lift(pair([(125, 544), (278, 497), (308, 518), (258, 585), (128, 598)]), -12, 6)
            s.coat(BLACK, .33, .42, d / 2)
            s.inlay(pair([(137, 561), (286, 517), (277, 533), (133, 579)]), trim, .5, .36)
            s.groove(pair([(134, 625), (235, 619), (290, 653)]), 4, 6)
            for x, y in ((271, 469), (149, 639), (242, 593)):
                s.bolt(448 + side * x, y, 7)
            s.age(seed + side)
            rig.add(s, "Mandible", 49)
    w = 185 if heavy else {"suspk": 151, "pixispk": 113, "taraspk": 77, "toraspk": 94}[key]
    bottom = 761 if heavy or key == "taraspk" else 664 if key == "pixispk" else 704
    s = Sheet([(408, 438), (486, 438), (448 + w, 535), (448 + w - 11, 655),
               (503, bottom), (393, bottom), (459 - w, 655), (448 - w, 535)],
              ellipsoid(448, 576, w + 25, 244, 119, 233, 2.5), 13, smooth=key in ("suspk", "toraspk"))
    s.coat(IVORY if light else STEEL if rescue else paint, .55, .37)
    s.groove([(402, 465), (448, 460), (493, 466)], 3, 5)
    v = w * .67
    louvres(s, [(448 - .72 * v, 505), (448 + .72 * v, 505), (448 + v, 602),
                (448 - v, 602)], 3 if heavy else 5, 14, STEEL if not rescue else SLATE, rib=14)
    d = s.lift([(448 - v, 615), (448 + v, 615), (493, bottom - 18), (403, bottom - 18)], -11, 6)
    s.coat(SLATE, .46, .39, d / 2)
    for y in range(634, bottom - 24, 23):
        s.lift(stripe((408, y), (488, y), 12), 7, 3)
    for side in (-1, 1):
        s.bolt(448 + side * .82 * w, 564, 6)
        s.bolt(448 + side * 30, 476, 4)
    s.age(seed, wear=.62)
    rig.add(s, "Filter", 80)
    if light:
        side = -1 if key == "pixispk" else 1
        rig.tube([(448 + side * x, y, z) for x, y, z in
                  ((52, 657, 268), (101, 735, 259), (225, 798, 222), (262, 941, 180))],
                 (31, 37, 41, 43), rig.finish(GUNMETAL, .61, .38), 23, .31)


def pilot(rig, key, indices):
    paint, trim, tone, iris, opening, spacing, rim = PALETTES[key]
    seed = 400 + 31 * list(LOOPS).index(key)
    cabin(rig, paint, rim, seed, key)
    rig.faces = {}
    for closed in sorted({i == BLINK.get(key) for i in indices}):
        before = set(rig.scene.objects)
        face(rig, key, tone, iris, opening, spacing, seed + 7, closed)
        rig.faces[closed] = set(rig.scene.objects) - before
    crown(rig, key, paint, trim, seed + 14)
    respirator(rig, key, paint, trim, seed + 18)
    if key == "taraspk":
        rig.signal = optics(rig)
    rig.lamp((-470, -440, 1290), (420, 395, 160), (1, .878, .76), 2050, 432)
    rig.lamp((656, 511, 1980), (449, 456, 196), (1, .882, .81), 1400, 392)
    rig.lamp((1460, 390, 74), (655, 427, 71), rim, 1580, 283)
    rig.lamp((-600, 833, 128), (206, 538, 58), (.85, .56, .41), 962, 328, gloss=False)
    rig.lamp((382, -660, -70), (410, 118, 51), (.61, .78, 1), 760, 318)


def draw(key, draft, indices):
    """Build the helmet once, switch eyelids and articulate the head for each shot."""
    import bpy

    first = LOOPS[key][0]
    comm_pilots.PEOPLE[first] = partial(pilot, key=key, indices=indices)
    rig = portraits.studio(first, draft)
    rig.camera.data.lens *= FRAMING[key][0]
    prefs = bpy.context.preferences.addons["cycles"].preferences
    if not any(d.type == "OPTIX" and d.use for d in prefs.devices):
        raise RuntimeError("An active OptiX device is required")
    for i in indices:
        name = LOOPS[key][i]
        for closed, objects in rig.faces.items():
            for obj in objects:
                obj.hide_render = closed != (i == BLINK.get(key))
        if key == "taraspk":
            power = .2 * (.52, 1.35, .17, .82)[i]
            glow, lamp = rig.signal
            glow.inputs[1].default_value = 6 * power
            lamp.energy = 8 * power
        dx, dy, yaw, pitch = POSES[i]
        _, x, y, turn, lift, roll = FRAMING[key]
        rig.pose(x+dx, y+dy, turn+yaw, lift+pitch, roll)
        rig.scene.render.filepath = str(LOCAL / "raw" / f"{name}.png")
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)


def render(key, draft, indices=range(4)):
    from tools.probe import blender_path

    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    subprocess.run([str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1",
                    "-P", str(Path(__file__)), "--", key, *map(str, indices),
                    *(["--draft"] if draft else [])], check=True)
    target = LOCAL / "draft" if draft else portraits.STUDIES
    for i in indices:
        name = LOOPS[key][i]
        portraits.finish(name, target / f"{name}.png")


def compare(archive):
    """All four frames of each speaker. Keep the retail row at integer zoom."""
    from PIL import Image, ImageDraw, ImageFont
    from tachyon.archive import Region, directory

    size, margin, header = portraits.SIZE, 16, 48
    step = size + margin
    block = 2 * (step + header)
    page = Image.new("RGB", (4 * step + margin, len(LOOPS) * block + margin), (22, 25, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(22)
    with archive.open("rb") as stream:
        _, entries = directory(Region(stream, "archive", 0, archive.stat().st_size))
        for row, names in enumerate(LOOPS.values()):
            for col, name in enumerate(names):
                x, y = margin + col * step, row * block + margin
                entry = entries[name.upper() + ".PCX"]
                with Image.open(io.BytesIO(entry.read(0, entry.size))) as pcx:
                    old = pcx.convert("RGB")
                    old.putalpha(pcx.point([0] + [255] * 255, "L"))
                old = old.resize((size, size), Image.Resampling.NEAREST)
                pen.text((x, y), f"{name.upper()}   Previous  128 × 128", (246, 185, 98), font)
                page.paste(old, (x, y + header), old)
                y += step + header
                pen.text((x, y), f"{name.upper()}   Enhanced  512 × 512", (132, 228, 174), font)
                with Image.open(portraits.STUDIES / f"{name}.png") as new:
                    page.paste(new, (x, y + header), new)
    LOCAL.mkdir(parents=True, exist_ok=True)
    path = LOCAL / "wave12e_wingmen_special_compare.png"
    page.save(path)
    print(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("speaker", choices=("all", *LOOPS))
    make.add_argument("--draft", action="store_true")
    make.add_argument("--frame", type=int, choices=range(1, 5))
    check = commands.add_parser("compare")
    check.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "compare":
        return compare(args.archive)
    for key in LOOPS if args.speaker == "all" else (args.speaker,):
        render(key, args.draft, [args.frame - 1] if args.frame else range(4))


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        key, *frames = sys.argv[sys.argv.index("--") + 1:]
        draw(key, "--draft" in frames, [int(i) for i in frames if i != "--draft"] or range(4))
    else:
        main()
