"""GalSpan Cruiser. A continuous teal glacis between two swept gun decks."""

from math import cos, sin, tau

from .cruiser import Slipway, channels, section
from .galspan import weather
from .sable import Face

TILING = {"Titanium": 0.052, "Ceramic": 0.042, "Lagoon": 0.039, "Signal": 1 / 20}


def dress(paints):
    import bpy
    import numpy as np
    from .finishes import texture

    weather(paints, 1829, (20, 2))
    channels(paints)
    # Muted blue-grey enamel and cool white cabin lights on the cruiser.
    for finish, socket, tint in (
        ("Lagoon", "Base Color", (1.06, 0.82, 0.77)),
        ("Drive", "Emission", (1.86, 0.93, 0.96)),
    ):
        node = paints[finish].node_tree.nodes["Principled BSDF"].inputs[socket].links[0].from_node
        old = node.image
        w, h = old.size
        pixels = np.empty(w * h * 4, dtype=np.float32)
        old.pixels.foreach_get(pixels)
        node.image = texture(finish + " cruiser", pixels.reshape(h, w, 4)[:, :, :3] * tint)
        bpy.data.images.remove(old)


class Dock(Slipway):
    def raw(self, finish, vertices, faces, bevel=0):
        # GalSpan uses satin alloy for the same fittings cast in bronze at Bora.
        super().raw("Ceramic" if finish == "Brass" else finish, vertices, faces, bevel)


def outboard(face, reverse):
    """Address both sides of the centerline from the spine to the rail."""
    if not reverse:
        return face
    a, b, c, d = face.corners
    return Face(b, a, d, c, face.normal)


def dagger(k):
    k.group = "Glacis"
    rows = [
        (0, 7, 6, -6),
        (190, 66, 35, -32),
        (384, 113, 66, -55),
        (852, 185, 119, -93),
        (1250, 211, 139, -112),
        (1540, 213, 145, -119),
        (1820, 190, 113, -111),
        (1930, 164, 93, -86),
    ]
    rings = [
        section(
            y,
            (w * 0.23, t),
            (w * 0.69, t * 0.72),
            (w, t * 0.16),
            (w * 0.96, b * 0.39),
            (w * 0.55, b),
        )
        for y, w, t, b in rows
    ]

    def color(j, i):
        if j < 2:
            return "Ceramic" if i in (0, 1, 7, 8, 9) else "Titanium"
        if j < 5 and i in (0, 1, 7, 8, 9):
            return "Lagoon"
        return "Titanium"

    faces = k.hull(
        rings, "forebody", color, size=49, bolts=False, busy=0.17, ends=("Ceramic", "Titanium")
    )
    for i in (0, 8):
        k.frame("Titanium", faces[1, i], (0.03, 0.03, 0.97, 0.97), 3)
        for j in (2, 3, 4):
            f = outboard(faces[j, i], i > 4)
            k.tile("Titanium", f, (0.035, 0.01, 0.072, 0.99), 1, 4)
            if k.fine:
                for v in (0.24, 0.56, 0.87):
                    k.tile("Ceramic", f, (0.18, v, 0.31, v + 0.009), 1, 4, 0)
                    k.tile("Ink", f, (0.18, v + 0.015, 0.26, v + 0.024), 1, 4, 0)
    for i in (1, 7):
        k.slots(faces[1, i], (0.24, 0.46, 0.77, 0.86), 5, False, 5)
        for j in (2, 3, 4):
            f = outboard(faces[j, i], i > 4)
            k.tile("Titanium", f, (0.92, 0.006, 0.99, 0.994), 1, 4)
            if k.fine:
                for v in (0.16, 0.49, 0.82):
                    k.frame("Titanium", f, (0.23, v, 0.65, v + 0.1), 1.6, 4)
                    k.tile("Ink", f, (0.3, v + 0.03, 0.52, v + 0.05), 1, 4, 0)
    k.group = "Ventral ridge"
    keel = [
        section(y, (w, t), (w * 0.75, b + 18), (w * 0.43, b))
        for y, w, t, b in [
            (331, 34, -28, -64),
            (750, 93, -50, -135),
            (1200, 102, -83, -148),
            (1510, 137, -87, -174),
            (1800, 132, -77, -165),
            (1910, 98, -58, -114),
        ]
    ]
    underside = k.hull(
        keel,
        "keel",
        lambda j, i: "Lagoon" if i == 2 and j in (1, 2) else "Titanium",
        size=75,
        bolts=False,
        ends=(False, "Ceramic"),
    )
    for i in (0, 4):
        for j in (1, 3):
            k.louvre(underside[j, i], (0.19, 0.12, 0.75, 0.88), 12, "Titanium", False, 0.52, 5)


def turret(k, x, y, z, r):
    """Flush gun well, segmented race, turntable and paired short barrels."""
    k.group = "Battery"
    k.drum("Ink", (x, y, z - 6), r, 15, count=44)
    k.ring("Titanium", (x, y, z), r * 1.06, r * 0.85, 12, count=48)
    k.drum("Titanium", (x, y, z + 2), r * 0.72, 6, count=36)
    if not k.fine:
        return
    k.ring("Ceramic", (x, y, z + 4), r * 0.83, r * 0.79, 3, count=48)
    k.ring("Ink", (x, y, z + 5), r * 0.65, r * 0.59, 3, count=40)
    for i in range(24):
        a = tau * i / 24
        k.box("Ink", (x + 0.95 * r * cos(a), y + 0.95 * r * sin(a), z + 6), (r * 0.13, 2, 2), yaw=a)
    k.shell(
        "Titanium",
        [
            (y - 0.28 * r, 0.26 * r, z + 3, z + 12, x),
            (y + 0.15 * r, 0.41 * r, z + 3, z + 18, x),
            (y + 0.41 * r, 0.29 * r, z + 3, z + 14, x),
        ],
        0.012,
    )
    for s in (-1, 1):
        k.drum("Ink", (x + s * 0.14 * r, y - 0.52 * r, z + 9), 3, r * 0.7, "y", count=12)
        k.drum("Ceramic", (x + s * 0.14 * r, y - 0.36 * r, z + 9), 4, r * 0.36, "y", count=12)


def wing(k, s):
    k.group = "Gun decks"
    # Split the perimeter at each step in the long observation gallery.
    rings = [
        [
            (inner, y, h),
            (outer - 26, y, h),
            (outer, y, h - 12),
            (outer, y, b + 12),
            (outer - 23, y, b),
            (inner, y, b),
        ]
        for y, inner, outer, h, b in [
            (255, 42, 89, 4, -25),
            (538, 75, 176, 16, -33),
            (943, 128, 298, 30, -44),
            (1370, 148, 348, 30, -48),
            (1580, 151, 378, 24, -59),
            (1770, 142, 306, 12, -77),
        ]
    ]
    plates = k.hull(
        rings, "wing", "Titanium", s, size=43, bolts=False, ends=("Ceramic", "Titanium")
    )
    for j in range(1, 5):
        f = plates[j, 2]
        # The port ribbon runs along the ship, across the station boundaries.
        gallery = Face(*[f.corners[i] for i in (0, 3, 2, 1)], (s, 0, 0))
        k.ports(gallery, (0.03, 0.18, 0.97, 0.82), [0, 15, 18, 9, 8][j], 6)
        k.frame("Ceramic", gallery, (0.01, 0.02, 0.99, 0.98), 2.7, 8)
        k.tile("Ceramic", plates[j, 1], (0.58, 0.01, 0.88, 0.99), 0, 4)
        if k.fine:
            deck = plates[j, 0]
            k.tile("Ink", deck, (0.86, 0.01, 0.88, 0.99), 1, 4)
            k.tile("Ceramic", deck, (0.89, 0.01, 0.915, 0.99), 1, 4)
            for v in (0.09, 0.4, 0.71):
                k.louvre(deck, (0.68, v, 0.82, v + 0.12), 5, "Titanium", False, 0.47, 4.5)
    turret(k, s * 230, 1190, 34, 55)
    turret(k, s * 263, 1510, 29, 34)


def citadel(k, start, end, w, base, top):
    k.group = f"Citadel {start}"
    d = end - start
    rings = [
        section(start + t * d, (b * 0.46, z), (b, z - 32), (b + 13, base))
        for t, b, z in (
            (0, w * 0.49, base + 39),
            (0.19, w * 0.84, top - 8),
            (0.36, w, top),
            (0.86, w, top),
            (1, w * 0.72, base + 51),
        )
    ]
    plates = k.hull(
        rings, "tower", "Ceramic", size=40, bolts=False, busy=0.13, ends=("Titanium", "Ceramic")
    )
    for side in (1, 3):
        f = outboard(plates[2, side], side == 3)
        g = Face(*[f.corners[i] for i in (0, 3, 2, 1)], f.normal)
        k.ports(g, (0.04, 0.05, 0.96, 0.35), 10)
        for v in (0.15, 0.46, 0.77):
            k.tile("Titanium", f, (0.35, v, 0.97, v + 0.045), 1, 6)
    for side in (0, 4):
        k.tile("Pearl", plates[2, side], (0.05, 0.01, 0.95, 0.18), 1, 4)
        k.louvre(plates[3, side], (0.16, 0.17, 0.84, 0.83), 5, "Ceramic", False, 0.6, 5)


def command(k):
    k.group = "Admiralty"
    rows = [
        (1460, 125, 146, -62),
        (1610, 219, 219, -83),
        (1770, 256, 237, -88),
        (1870, 236, 175, -84),
        (1910, 202, 111, -76),
    ]
    plates = k.hull(
        [
            section(y, (w * 0.48, t), (w * 0.87, t - 57), (w, 39), (w * 0.84, b))
            for y, w, t, b in rows
        ],
        "stern",
        lambda j, i: "Titanium" if i in (2, 3, 4) else "Ceramic",
        size=60,
        bolts=False,
        ends=(False, "Titanium"),
    )
    for i in (0, 6):
        for v in (0.06, 0.29, 0.52, 0.75):
            k.tile("Pearl", plates[1, i], (0.03, v, 0.97, v + 0.21), 1, 4)
        k.frame("Titanium", plates[1, i], (0.15, 0.13, 0.83, 0.9), 2.5, 6)
        k.tile("Titanium", plates[2, i], (0.03, 0.12, 0.97, 0.26), 1, 4)
        k.slots(plates[2, i], (0.19, 0.36, 0.78, 0.83), 5, False, 5)
    k.shell(
        "Ceramic",
        [(1525, 31, 159, 199), (1630, 63, 177, 262), (1730, 68, 210, 267), (1800, 57, 199, 232)],
        0.022,
    )
    k.ports(
        Face((-29, 1570, 226), (29, 1570, 226), (33, 1600, 244), (-33, 1600, 244), (0, -1, 1)),
        (0.02, 0, 0.98, 1),
        12,
        7,
    )
    k.shell("Pearl", [(1612, 21, 239, 268), (1647, 40, 251, 284), (1720, 29, 258, 275)], 0.012)
    for s in (1, -1):
        for i in range(5):
            k.box("Titanium", (s * (45 + 21 * i), 1912, -81), (14, 13, 30), 0.008)
        k.exhaust(s * 100, 2010, 20, 89, 159)
        if k.fine:
            for y in (1922, 1940, 1958):
                k.ring("Titanium", (s * 100, y, 20), 98, 82, 7, "y", count=48)


def outrigger(k, s):
    k.group = "Flank nacelles"
    rings = [
        [
            (x * s, y, z)
            for x, z in (
                (a, t),
                (b - 40, t),
                (b, t - 42),
                (b - 24, h + 32),
                (b - 70, h),
                (a, h + 13),
            )
        ]
        for y, a, b, t, h in [
            (1360, 143, 266, -9, -103),
            (1580, 167, 383, 35, -163),
            (1790, 171, 390, 66, -186),
            (1910, 206, 352, 28, -163),
        ]
    ]
    panels = k.hull(
        rings,
        "casing",
        lambda j, i: "Ceramic" if i in (1, 3) else "Titanium",
        size=60,
        bolts=False,
        ends=(False, "Titanium"),
    )
    for j in (1, 2):
        for v in (0.06, 0.36, 0.66):
            k.louvre(panels[j, 2], (0.18, v, 0.84, v + 0.28), 9, "Titanium", True, 0.44, 7)
        k.frame("Ceramic", panels[j, 2], (0.12, 0.025, 0.91, 0.975), 4, 7)
    k.group = "Radiator spars"
    for i in range(3):
        x = s * (246 + 34 * i)
        z = -121 + 54 * i
        k.drum("Ink", (x, 1904, z), 26, 59, "y", count=24)
        k.ring("Ceramic", (x, 1928, z), 23, 16, 15, "y", count=24)
        k.box("Ink", (x, 2204, z), (19, 592, 24), 0.018)
        k.box("Ink", (x, 2204, z + 11), (16, 591, 4))
        if k.fine:
            for j in range(18):
                y = 1958 + 30 * j
                k.box("Titanium", (x, y, z), (22, 3, 26))
                k.box("Titanium", (x + s * 10, y + 14, z), (3, 22, 8))
            k.box("Titanium", (x, 2490, z), (22, 19, 27), 0.008)


def build(fine):
    k = Dock(fine, 1250)
    dagger(k)
    for s in (-1, 1):
        wing(k, s)
        outrigger(k, s)
    citadel(k, 490, 927, 65, 72, 162)
    citadel(k, 926, 1492, 88, 111, 192)
    command(k)
    return k.complete()
