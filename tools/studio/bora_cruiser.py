"""Bora Cruiser. Separate upper and lower castings leave the bow battery open."""

from math import cos, sin, tau

from .bora_heavy import RUST, STEEL, oval, weather
from .cruiser import Slipway, channels, section
from .sable import Face

TILING = {"Titanium": 0.046, "Ceramic": 0.054, "Brass": 0.06, "Ochre": 0.043, "Signal": 1 / 19}


def dress(paints):
    import bpy
    import numpy as np
    from .finishes import rgb, texture

    weather(paints, 937, [])
    channels(paints)
    # A tile spans the engine pitch. All four bells share a phosphor core.
    v, u = (np.mgrid[:256, :256] + 0.5) / 256
    r = np.hypot(u - 0.5, v - 0.5)
    stops = [rgb(code) for code in ("ecfff4", "8effbc", "0bf474", "009e40", "005932")]
    glow = np.stack([np.interp(r, (0.06, 0.19, 0.31, 0.37, 0.43), c) for c in zip(*stops)], axis=2)
    shader = paints["Signal"].node_tree.nodes["Principled BSDF"]
    node = shader.inputs["Emission"].links[0].from_node
    old = node.image
    node.image = texture("Emerald arc", glow)
    bpy.data.images.remove(old)
    shader.inputs["Base Color"].default_value = (0.005, 0.44, 0.12, 1)
    shader.inputs["Emission Strength"].default_value = 5.2


def prow(k):
    k.group = "Upper jaw"
    # Station, beam radius, crown, bridge sill, belt line, lip.
    rows = [
        (0, 68, 55, 46, 38, 21),
        (105, 148, 121, 89, 47, 19),
        (438, 224, 264, 171, 64, 15),
        (715, 231, 284, 183, 70, 13),
        (760, 178, 219, 134, 49, 11),
    ]
    rings = [
        section(y, (w * 0.33, t), (w * 0.79, h), (w, b), (w * 0.97, lip))
        for y, w, t, h, b, lip in rows
    ]
    faces = k.hull(
        rings,
        "skull",
        lambda j, i: RUST if j == 3 or i == 7 else STEEL,
        size=51,
        trim=(2, 5),
        ends=("Titanium", False),
    )
    for s, i in ((1, 0), (-1, 6)):
        for j in (1, 2):
            f = faces[j, i]
            k.louvre(f, (0.18, 0.04, 0.89, 0.96), 14 if j == 1 else 11, "Ceramic", False, 0.29, 6)
            if k.fine:
                for u in (0.36, 0.65):
                    k.tile("Titanium", f, (u, 0.04, u + 0.025, 0.96), 2, 6.4, 0)
            k.frame("Titanium", f, (0.14, 0.02, 0.93, 0.98), 4, 7)
            if k.fine:
                for v in (0.22, 0.49, 0.76):
                    k.tile("Ink", f, (0.16, v, 0.91, v + 0.038), 1, 7, 0)
                    k.tile("Pearl", f, (0.25, v, 0.43, v + 0.017), 2, 7.4, 0)
            cheek = faces[j, i + s]
            lo, hi = (0.19, 0.86) if s == 1 else (0.14, 0.81)
            k.band("Ochre", cheek, (lo, 0.005, hi, 0.995), 5, 5)
            k.band(
                "Ochre",
                cheek,
                (0.91 if s == 1 else 0.04, 0.01, 0.96 if s == 1 else 0.09, 0.99),
                5,
                3,
            )
            if k.fine:
                for v in (0.055, 0.28, 0.52, 0.75, 0.95):
                    for u in (lo + 0.053, hi - 0.053):
                        k.stud("Brass", cheek, u, v, 2.2, 5.6)
        k.band("Ochre", faces[3, i + s], (0.02, 0.07, 0.98, 0.24), 5)
    k.group = "Mandible"
    jaw = [
        section(y, (w, -28), (w * 0.94, z * 0.67), (w * 0.65, z), (w * 0.24, z - 8))
        for y, w, z in [
            (15, 69, -54),
            (114, 149, -107),
            (438, 219, -172),
            (714, 227, -174),
            (759, 179, -134),
        ]
    ]
    lower = k.hull(jaw, "chin", size=53, trim=(0, 7), ends=("Titanium", False))
    k.shell(
        "Ink",
        [(56, 64, -50, 29), (136, 128, -62, 43), (437, 202, -70, 62), (760, 196, -66, 65)],
        0,
        0.15,
    )
    for s in (1, -1):
        for i in range(3):
            x = s * (12 + 21 * i)
            k.drum("Brass", (x, 43, -4), 10, 35, "y", count=16)
            k.drum("Ink", (x, 25, -4), 8, 5, "y", count=16)
            if k.fine:
                k.ring("Ceramic", (x, 21, -4), 8, 6, 6, "y", count=16)
        for j in (1, 2):
            f = lower[j, 0 if s == 1 else 6]
            k.louvre(f, (0.15, 0.08, 0.8, 0.94), 3, "Titanium", True, 0.3, 6)
            k.frame("Brass", f, (0.08, 0.05, 0.88, 0.97), 4, 7)
        for y, x in ((131, 129), (188, 142), (254, 155), (316, 170), (385, 185), (687, 205)):
            k.beam("Brass", (s * x, y, -42), (s * (x + 5), y, 36), 11, 16, 0.01)
    k.group = "Keel knife"
    blade = [
        [(x, y, z) for x, y in ((-w, a), (w, a), (w, b), (-w, b))]
        for z, w, a, b in [(-90, 51, 139, 541), (-200, 40, 198, 434), (-394, 20, 278, 311)]
    ]
    fins = k.hull(blade, "knife", size=64, trim=(0, 1), ends=(False, "Ceramic"))
    for i in (0, 1):
        k.band("Ceramic", fins[i, 0], (0.11, 0.01, 0.89, 0.99), 5)
    for i in (1, 3):
        f = fins[1, i]
        k.band("Ceramic", f, (0.32, 0.02, 0.61, 0.96), 4)
        k.slots(f, (0.17, 0.1, 0.86, 0.42), 4, False, 6)
    # Deep compression collar between the cast prow and the trunk.
    belt = k.hull(
        [
            section(y, (88, t), (200, 192), (245, 60), (226, -118), (156, -189))
            for y, t in ((683, 297), (724, 297), (777, 297))
        ],
        "collar",
        RUST,
        size=76,
        trim=(0, 9),
        ends=("Brass", "Titanium"),
    )
    for i in (0, 1, 2, 3, 5, 6, 7, 8, 9):
        k.tile("Ceramic", belt[0, i], (0.01, 0.25, 0.99, 0.8), 0, 6)
    k.shell("Titanium", [(704, 165, -155, 239), (766, 156, -142, 222), (810, 132, -109, 189)], 0.02)


def mast(k, y, z, height):
    k.group = "Aerials"
    k.lathe(
        "Brass",
        (0, y, z),
        "z",
        [(-16, 28), (13, 25), (29, 10), (height * 0.63, 5), (height, 2)],
        16,
        0,
        False,
    )
    for h, w in ((0.41, 35), (0.69, 64)):
        k.box("Ceramic", (0, y, z + height * h), (w * 2, 5, 6))
        if k.fine:
            k.drum("Ceramic", (0, y, z + height * h), 9, 15, count=12)
            for s in (-1, 1):
                k.box("Brass", (s * w, y, z + height * h + 6), (3, 4, 22))


def hold(k, start, end, w, top, bottom):
    k.group = f"Hold {start}"
    rings = [
        section(y, (b - 54, top), (b, top - 38), (b, bottom + 55), (b - 60, bottom))
        for y, b in ((start, w - 37), (start + 56, w), (end - 47, w), (end, w - 36))
    ]
    faces = k.hull(
        rings,
        "cargo",
        lambda j, i: RUST if i in (0, 2, 4, 6) else STEEL,
        size=64,
        trim=(1, 2, 5, 6),
        ends=("Brass", "Brass"),
    )
    for s, i in ((1, 1), (-1, 5)):
        f = faces[1, i]
        for a, b in ((0.045, 0.43), (0.475, 0.72), (0.76, 0.95)):
            k.louvre(f, (0.17, a, 0.82, b), 9, "Titanium", True, 0.35, 7)
            if k.fine:
                if a < 0.1:
                    k.hatch(f, (0.26, a + 0.035, 0.75, b - 0.035), "Titanium", 10)
                    for u in (0.38, 0.53):
                        k.tile("Ink", f, (u, a + 0.063, u + 0.046, b - 0.061), 1, 11)
                else:
                    for v in (a + 0.03, b - 0.04):
                        k.tile("Ceramic", f, (0.18, v, 0.81, v + 0.012), 1, 9)
                for u in (0.14, 0.85):
                    for j in range(8):
                        k.stud("Brass", f, u, a + (b - a) * (j + 0.5) / 8, 2.2, 11)
            k.frame("Ceramic", f, (0.12, a - 0.015, 0.87, b + 0.014), 7, 10)
            if k.fine:
                k.tile("Brass", f, (0.14, a + 0.02, 0.86, a + 0.038), 1, 11)
                k.tile("Brass", f, (0.14, b - 0.038, 0.86, b - 0.02), 1, 11)
        k.band("Ochre", faces[2, i], (0.05, 0.15, 0.96, 0.38), 5)

        # Two deep, individually tapered fins below each freight deck.
        def foot(z, x, d, a, b):
            return [(s * (x + u), v, z) for u, v in ((-d, a), (d, a), (d, b), (-d, b))]

        fins = [
            foot(bottom + 32, 140, 46, start + 47, end - 45),
            foot(bottom - 87, 113, 31, start + 117, end - 100),
            foot(bottom - 154, 96, 24, start + 169, end - 138),
        ]
        flanks = k.hull(
            fins,
            "skeg",
            lambda j, i: "Ochre" if j and i in (0, 2) else STEEL,
            size=76,
            trim=(0, 1),
            ends=(False, "Brass"),
        )
        k.band("Ochre", flanks[1, 1], (0.015, 0.015, 0.36, 0.97), 5)
        k.band("Ochre", flanks[1, 1], (0.79, 0.015, 0.99, 0.97), 5)
        if k.fine:
            for v in (0.12, 0.22, 0.6, 0.7):
                k.tile("Ink", flanks[0, 1], (v, 0.06, v + 0.035, 0.96), 1, 4)
            k.band("Ochre", faces[1, i], (0.025, 0.02, 0.07, 0.98), 5)
            for v in (0.066, 0.116, 0.166, 0.216, 0.266):
                k.tile("Ink", f, (0.025, v, 0.07, v + 0.022), 3, 6, 0)


def machinery(k):
    k.group = "Pressure trunk"
    k.drum("Ink", (0, 1070, 94), 132, 660, "y", count=32)
    for j in range(13):
        y = 799 + 44 * j
        k.drum("Ink", (0, y, 94), 136, 19, "y", count=32)
        k.drum("Brass" if j % 4 == 0 else "Titanium", (0, y + 8, 94), 140, 9, "y", count=32)
    if k.fine:
        for i in range(14):
            q = tau * i / 28
            k.beam(
                "Brass",
                (139 * cos(q), 772, 94 + 139 * sin(q)),
                (139 * cos(q), 1410, 94 + 139 * sin(q)),
                4,
                5,
            )
    hold(k, 766, 1324, 222, 87, -205)
    hold(k, 1318, 1778, 202, 59, -180)
    k.group = "Reactor hood"
    rings = [
        oval(0, y, z, w, h, 12)
        for y, z, w, h in [
            (1285, 90, 139, 130),
            (1420, 101, 213, 197),
            (1655, 104, 225, 204),
            (1810, 73, 201, 176),
            (1907, 26, 184, 182),
        ]
    ]
    faces = k.hull(
        rings,
        "reactor",
        lambda j, i: RUST if i in (2, 5, 11) else STEEL,
        size=64,
        ends=(False, "Brass"),
    )
    for s, i in ((1, 0), (-1, 4)):
        for j in (1, 2):
            k.louvre(faces[j, i], (0.14, 0.09, 0.67, 0.92), 7, "Brass", False, 0.46, 6)
            k.frame("Ceramic", faces[j, i], (0.1, 0.05, 0.72, 0.96), 4, 7)
        k.beam("Titanium", (s * 151, 1762, 167), (s * 280, 1930, 207), 9, 10)
        k.beam("Brass", (s * 153, 1780, -103), (s * 263, 1910, -166), 10, 12)
        for z in (-95, 95):
            k.exhaust(s * 95, 2000, z, 86, 158)
    for i in (1, 3):
        k.band("Ochre", faces[1, i], (0.06, 0.16, 0.94, 0.32), 4)
        k.band("Ochre", faces[1, i], (0.06, 0.39, 0.94, 0.43), 4)
        k.slots(faces[1, i], (0.18, 0.6, 0.86, 0.91), 5, False, 5)
    mast(k, 501, 267, 209)
    mast(k, 1483, 302, 139)
    k.group = "Conning deck"
    k.box("Pearl", (0, 463, 296), (54, 12, 3))
    k.shell(
        "Brass",
        [(393, 35, 238, 267), (448, 59, 248, 296), (555, 56, 246, 296), (620, 46, 251, 280)],
        0.016,
    )
    k.ports(
        Face((-41, 399, 270), (41, 399, 270), (41, 434, 290), (-41, 434, 290), (0, -1, 0)),
        (0, 0, 1, 1),
        9,
        7,
    )


def build(fine):
    kit = Slipway(fine, 1000)
    prow(kit)
    machinery(kit)
    return kit.complete()
