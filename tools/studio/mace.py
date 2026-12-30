"""Mace 44. A like-for-like modern rebuild of the Bora Mace, authored from scratch.

The silhouette follows proportions measured by eye from reference screenshots: two ochre
prow horns either side of a framed cockpit, broad drooping wing shells edged in rust, twin
light guns under each leading edge, a long slotted cannon at each wingtip carrying its own
winglet, a banded radiator waist and a tail of two folded fins round a caged main engine.
All meshes, panel layouts and finishes are original. Nothing is read from an installed game.

One plan unit is 7.73 cm. Station 1 is the prow, 160 the fin tips and 80 the origin.
"""

from math import cos, sin, tau

from .bora import RUST, Deck, level, weather
from .sable import UNIT, both, fair, mix, station

SCALE = 7.0
METRE = SCALE * UNIT
DATUM = 13.0  # Plan height of the studio origin.
SIDE, AXIS, BELL = 11.5, 19.5, 6.8  # Offset of the small burners, thrust line and main bell.

TILING = {"Titanium": 0.42, "Vermilion": 0.5, "Ochre": 0.5, "Brass": 0.54}


def dress(paints):
    """Weather the shared finishes for this hull only. Runs inside Blender."""
    weather(
        paints,
        seed=44017,
        steel="473626",
        oxide="6a4329",
        ochre="776132",
        wear=0.8,
    )


# Boom sections: inner hem, inner sill, ridge, shoulder and outer hem.
BOOM = [
    level(11, (7.6, 2.4), (8, 14.2), (12, 17), (16.2, 13.4), (15.8, 2.6)),
    level(20, (7, 1.4), (8.4, 17.6), (13.2, 20), (20, 13.8), (19.6, 1.4)),
    level(40, (7, 0), (8.8, 21.6), (14.6, 24), (25.6, 17.6), (24.6, 0.6)),
    level(60, (7, 0), (9.4, 23.8), (14.4, 25.6), (25.6, 21), (24, 0.8)),
    level(73, (7, 0), (10, 25), (13, 26.2), (25, 22), (23, 1.6)),
]


def horn(k, s):
    k.group = "01 horn port" if s > 0 else "02 horn starboard"

    def ring(y, w, low, high, x=12.0):
        """An eight-sided section with a raised crown."""
        m, h = (low + high) / 2, (high - low) / 2
        return [
            (x + u * w, y, m + v * h)
            for u, v in (
                (-0.42, 1),
                (0.42, 1),
                (1, 0.42),
                (1, -0.5),
                (0.5, -1),
                (-0.5, -1),
                (-1, -0.5),
                (-1, 0.42),
            )
        ]

    rings = [
        ring(1, 1.5, 5.6, 10.4),
        ring(3.4, 3.2, 3.6, 13.6),
        ring(7, 4.2, 2.4, 16),
        ring(11.6, 4.7, 2, 17.6),
    ]
    k.mantle(rings, "horn", dict.fromkeys(range(8), ("Ochre", {"bolts": False})), s, size=60, busy=0)
    tip = [(s * x, y, z) for x, y, z in rings[0]]
    k.solid("Ochre", [tip, [(x, 0.6, z * 0.9 + 0.8) for x, _, z in tip]], 0)
    if k.fine:
        k.solid(
            "Ink", [[(x, y + d, z) for x, y, z in ring(11.4, 4.6, 2.1, 17.4)] for d in (0, 0.9)], 0, s=s
        )

    k.group = "03 boom port" if s > 0 else "04 boom starboard"
    dark = ("Ceramic", {"busy": 0.2})
    faces = k.mantle(
        BOOM,
        "boom",
        {
            0: dark,
            1: dark,
            3: ("Titanium", {"patina": 0.3}),
            4: ("Titanium", {"bolts": False}),
            (2, 0): (RUST, {}),
        },
        s,
        size=54,
        steps=8,
    )
    # Broken ochre lines run along the crest of each boom.
    for n, a, b in (
        (0, 0.0, 0.45),
        (0, 0.52, 1),
        (1, 0.0, 0.3),
        (1, 0.36, 1),
        (2, 0.06, 0.64),
        (2, 0.7, 1),
        (3, 0, 0.9),
    ):
        k.flash(faces[2, n], ((0.0, a), (0.17, a), (0.17, b), (0.0, b)), high=4.2, count=2)
    if k.fine:
        # Rust-framed cooling slot on the shoulder, a gun-bay grille beside the prow.
        slot = faces[2, 2]
        k.patch("Ink", slot, [(0.5, 0.36), (0.72, 0.36), (0.92, 0.98), (0.42, 0.98)], 1, 3.6, 0.005)
        for i in range(5):
            v = 0.46 + i * 0.1
            k.tile("Brass", slot, (0.5, v, 0.78, v + 0.04), 1, 4.6, 0.004)
        k.tile("Titanium", slot, (0.4, 0.965, 0.96, 1.0), 1, 4.8, 0.006)
        k.louvre(faces[3, 0], (0.3, 0.3, 0.6, 0.75), 6, high=4)
        k.tile("Ink", faces[2, 1], (0.62, 0.1, 0.8, 0.3), 1, 3.6, 0)
        k.tile("Titanium", faces[2, 1], (0.4, 0.46, 0.7, 0.84), 1, 3.8, 0.006)


def center(k):
    k.group = "05 center hull"
    k.mantle(
        [
            level(9.6, (7.8, 12.4), (7.6, 3)),
            level(27, (7.4, 15), (8, 1)),
            level(60, (8, 22), (9, 0)),
            level(98, (8, 20), (9, 5)),
        ],
        "center",
        {"deck": None, 0: None, "keel": ("Titanium", {"bolts": False})},
        centered=True,
    )
    # The prow beam carries two ochre blocks between the horns.
    k.block("Ink", (0, 9.4, 8.2), (16, 3, 9.6), 0.02)
    k.block("Titanium", (0, 8, 12), (15.4, 3, 2.6), 0.03)
    k.block("Titanium", (0, 8, 4.4), (15.4, 3, 2.4), 0.03)
    for x, w in ((-3.6, 3), (1.4, 1.6), (4.4, 1.6)):
        k.block("Ochre", (x, 7.9, 12), (w, 3.4, 2.9), 0.02)
    front = k.facet((-7.4, 7.9, 5.6), (7.4, 7.9, 5.6), (7.4, 7.9, 10.8), (-7.4, 7.9, 10.8), (0, -1, 0))
    k.louvre(front, (0.04, 0.05, 0.96, 0.95), 12, "Titanium", fill=0.3, high=3)
    k.disc("Signal", (0, 6.4, 12.1), 0.5, 0.5, count=12)

    k.group = "06 cockpit"
    # A deep coaming seats the raised glazing against the sloping deck.
    k.solid("Ink", [
        both(level(10.2, (1.7, 14.6), (2.4, 8))),
        both(level(27.2, (6.2, 19.0), (6.5, 11))),
        both(level(32, (6.2, 20.4), (6.5, 12))),
    ])
    k.crew(24.4, 20.0)
    base = [(1.7, 10.2, 14.6), (6.2, 27.2, 19.0), (6.2, 32, 20.4)]
    brow = [(1.5, 11.4, 16.0), (3.9, 27.2, 25.6), (4.2, 32, 26.8)]
    roof = k.facet(
        (-brow[0][0], *brow[0][1:]), brow[0], brow[1], (-brow[1][0], *brow[1][1:]), (0, -0.4, 1)
    )
    k.tile("Glass", roof, (0, 0, 1, 1), -0.8, 0.6, 0)
    k.bar("Titanium", (-1.8, 10.4, 15), (1.8, 10.4, 15), 1, 1.5)
    for s in (-1, 1):
        side = k.facet(base[0], base[1], brow[1], brow[0], (1, 0, 0.5), s)
        k.tile("Glass", side, (0, 0, 1, 1), -0.8, 0.6, 0)
        for a, b, w in (
            (brow[0], brow[1], 0.75),
            (base[0], base[1], 0.75),
            (base[1], brow[1], 0.7),
            (base[0], brow[0], 0.7),
        ):
            k.bar("Titanium", a, b, w, 0.75, s=s)
        pane = k.facet(base[1], base[2], brow[2], brow[1], (1, 0, 0.5), s)
        k.tile("Titanium", pane, (0, 0, 1, 1), -1.2, 1.6, 0.008)
        k.tile("Ink", pane, (0.2, 0.2, 0.84, 0.84), 0.5, 2.2, 0)
        k.tile("Glass", pane, (0.24, 0.24, 0.8, 0.8), 0.5, 2.9, 0)
    k.bar("Titanium", (-3.9, 27.2, 25.8), (3.9, 27.2, 25.8), 1.1, 0.9)
    hatch = k.facet((-3.9, 27.2, 25.7), brow[1], brow[2], (-4.2, 32, 26.9), (0, 0, 1))
    k.tile("Titanium", hatch, (0, 0, 1, 1), -1.2, 1.6, 0.008)
    for u in (0.08, 0.54) if k.fine else (0.08,):
        k.tile("Ink", hatch, (u, 0.24, u + 0.38, 0.84), 0.5, 2.3, 0)

    k.group = "07 spine"
    # Blocks of pale steel alternate with recessed slate collars up to the engine hump.
    rows = [
        (32, 41, 5.0, 27.4, 28.8, "Titanium"),
        (41, 46, 6.0, 28.4, 28.8, "Ceramic"),
        (46, 49.4, 5.4, 27.8, 28.0, "Ink"),
        (49.4, 62, 5.8, 29.4, 30.8, "Titanium"),
        (62, 67.6, 5.4, 30.2, 31.2, "Ceramic"),
        (67.6, 75, 5.6, 32.0, 33.8, "Titanium"),
    ]
    for n, (y0, y1, w, z0, z1, finish) in enumerate(rows):
        rings = [
            level(y0, (w, z0), (w + 1.9, z0 - 3.2), (w + 2.2, 17)),
            level(y1, (w, z1), (w + 1.9, z1 - 3.2), (w + 2.2, 17)),
        ]
        faces = k.mantle(
            rings, f"spine {n}", dict.fromkeys(("deck", 0, 1), finish), centered=True, size=50, busy=0.4
        )
        for ring, out in zip(rings, (-1, 1)):
            face = both(ring)
            if k.fine:
                k.solid(finish, [[(x, y + d * out, z) for x, y, z in face] for d in (-0.8, 0.15)], 0)
        if k.fine and n in (0, 3):
            lid = faces["deck", 0]
            k.tile("Ink", lid, (0.2, 0.2, 0.8, 0.8), 1, 3.0, 0)
            k.tile("Titanium", lid, (0.24, 0.24, 0.76, 0.76), 1, 4.0, 0.008)
            if n:
                k.tile("Ochre", lid, (0.42, 0.3, 0.5, 0.7), 1, 4.6, 0)


# Engine house half-sections: crown, bevel, shoulder and hem.
HOUSE = [
    level(73.4, (5.8, 33.6), (16, 27.6), (24, 22.4), (22.6, 3)),
    level(80, (6.4, 35), (17, 28.4), (24, 22.6), (22.6, 3)),
    level(90, (6.4, 33), (17, 27.8), (23.8, 22), (22.4, 4)),
    level(98, (6, 27.6), (16.6, 25), (23.4, 20.6), (22, 6)),
]


def house(k):
    k.group = "08 engine house"
    faces = k.mantle(
        HOUSE,
        "house",
        {("deck", 1): None, ("deck", 2): None, "keel": ("Titanium", {"bolts": False}), (1, 0): "Ceramic"},
        centered=True,
        size=54,
        busy=0.5,
        steps=8,
    )
    for s in (-1, 1):
        # Dark side windows between pale bars.
        for n, box in ((0, (0.08, 0.12, 0.94, 0.94)), (1, (0.1, 0.06, 0.9, 0.24))):
            k.tile("Ink", faces[1, n, s], box, 1, 3.6, 0.005)
            if k.fine and n == 0:
                k.louvre(faces[1, n, s], (0.16, 0.2, 0.86, 0.86), 6, "Ceramic", high=4.6)
        k.bar("Titanium", (17.4, 73.2, 28.4), (24.6, 73.2, 23.2), 1.4, 1.4, 0.012, s)
        if k.fine:
            k.louvre(faces[2, 1, s], (0.12, 0.2, 0.5, 0.8), 7, "Brass", high=4.4)
    # Bulkheads close both ends of the house.
    prow = both(HOUSE[0])
    k.solid("Titanium", [[(x * 0.98, 72.6, z * 0.98 + 0.2) for x, _, z in prow], prow], 0)
    back = [(-22, 98, 6), (22, 98, 6), (23.4, 98, 20.6), (6, 98, 27.6), (-6, 98, 27.6), (-23.4, 98, 20.6)]
    k.solid("Titanium", [back, [(x * 0.97, 99, z * 0.97 + 0.4) for x, _, z in back]], 0.012)

    # Bared machinery fills the top of the hump, spilling to starboard as on the original.
    k.group = "09 bared engine"
    bay = [
        k.facet((-6.4, *a[0][1:]), a[0], b[0], (-6.4, *b[0][1:]), (0, 0, 1))
        for a, b in zip(HOUSE[1:], HOUSE[2:])
    ]
    for face in bay:
        k.tile("Ink", face, (0, 0, 1, 1), -4, 0.6, 0)
    k.frame(bay[0], "Titanium", 5, 5.6)
    spill = faces[0, 1, -1]
    k.tile("Ink", spill, (0.02, 0.12, 0.7, 0.98), 1, 3.4, 0.004)
    if not k.fine:
        k.solid("Ceramic", [
            both(level(81, (4, 36.4), (4, 32))),
            both(level(90, (4, 34.8), (4, 31))),
            both(level(97, (3, 29.6), (3, 26))),
        ])
        return
    for i, y in enumerate((82.4, 84.8, 87.2, 89.6)):
        z = 35.2 - (y - 80) * 0.2
        k.disc("Titanium" if i % 2 else "Brass", (0, y, z), 1.0, 9.4, "x", 16)
        k.disc("Ink", (0, y, z), 1.35, 2.2, "x", 16)
    for x in (-3.6, 3.6):
        k.pipe("Titanium", [(x, 81.4, 36), (x, 90.6, 34.2), (x * 0.8, 96.8, 29.6)], 0.9)
    k.pipe("Brass", [(1.4, 90, 33.6), (1.8, 93.6, 32), (0.6, 97, 28.8)], 1.3)
    k.pipe("Brass", [(-1.6, 91, 33.2), (-2.2, 94, 31.6), (-4.4, 97, 28.6)], 1.3)
    for x, y, r in ((-9.4, 83.4, 1.7), (-10.6, 87.4, 2.0), (-8.4, 88.6, 1.2)):
        z = 35.4 - (abs(x) - 6.4) * 0.62 - max(0, y - 80) * 0.14
        k.hoop("Titanium", (x, y, z), r, r * 0.62, 3.4, "z", 18)
        k.disc("Brass", (x, y, z - 0.3), r * 0.5, 3.4, "z", 14)


def waist(k):
    k.group = "10 radiator waist"
    box = [level(y, (18.4, 18.6), (18.4, 8.6), (13, 6)) for y in (98, 120)]
    k.mantle(
        box,
        "waist",
        {"deck": None, 0: None, 1: "Titanium", "keel": "Titanium"},
        centered=True,
        bolts=False,
    )
    rows = 8 if k.fine else 3
    for i in range(rows):
        y = 99.4 + (i + 0.5) * 19.6 / rows
        w = 19.6 - (y - 99) * 0.07
        # Bronze and burnt plates alternate down both sides of the waist.
        finish = "Brass" if i % 2 else RUST
        for s in (-1, 1):
            k.block(finish, (s * (w + 4.8) / 2, y, 18.8), (w - 4.8, 13 / rows, 1.6), 0.014)
            k.block(finish, (s * (w - 0.6), y, 13.2), (1.6, 13 / rows, 9.6), 0.014)
    for s in (-1, 1):
        k.bar("Titanium", (7.2, 98.6, 19.8), (7.2, 119, 19.8), 0.9, 1.4, s=s)
        if k.fine:
            k.bar("Ink", (12.6, 98.6, 5.6), (12.6, 119, 7), 2.4, 2.4, s=s)
    k.turn("Ochre", (0, 0, AXIS), [(97.4, 5.1), (120.4, 5.3)], count=20, bevel=0.01)
    for y in (100.4, 109, 117.6) if k.fine else ():
        k.hoop("Brass", (0, y, AXIS), 5.6, 5, 0.9, count=20)
    if k.fine:
        for x in (-2.4, 2.4):
            k.bar("Ink", (x, 101.6, AXIS + 4.7), (x, 108, AXIS + 4.7), 0.7, 0.8)


def tail(k):
    k.group = "11 tail block"
    # The waist flares into an ochre crown over two rust intake cheeks.
    fore = level(118.6, (5.2, 24.4), (17.4, 19.6), (18, 9.4), (8, 7))
    lip = level(126.6, (13.8, 30.4), (28.6, 14), (25.4, 10.6), (9, 9))
    rear = level(133.8, (13.8, 31), (15.6, 26), (15, 11), (8, 10))
    faces = k.mantle(
        [fore, lip],
        "flare",
        {"deck": ("Ochre", {"busy": 0}), 0: (RUST, {"busy": 0.4}), 1: RUST, "keel": "Titanium"},
        centered=True,
        size=60,
        steps=8,
    )
    for s in (-1, 1):
        k.frame(faces[0, 0, s], "Brass", 4, 5)
    crown = k.mantle(
        [level(126.6, (13.8, 30.4), (15.6, 26), (15, 11), (8, 9.6)), rear],
        "crown",
        {"deck": ("Ochre", {"busy": 0.8}), 0: "Ochre", "keel": "Titanium"},
        centered=True,
        size=80,
    )
    if k.fine:
        for u in (0.16, 0.36, 0.64, 0.84):
            k.stud("Ink", crown["deck", 0], u, 0.2, 1.8, 4.2)
            k.stud("Ink", crown["deck", 0], u, 0.82, 1.8, 4.2)
    wall = k.facet((-15, 133.8, 11), (15, 133.8, 11), (13.8, 133.8, 30.6), (-13.8, 133.8, 30.6), (0, 1, 0))
    k.tile("Titanium", wall, (0, 0, 1, 1), -4, 1.6, 0.01)
    k.bar("Ochre", (-13.8, 133.6, 30.8), (13.8, 133.6, 30.8), 1.6, 1.8, 0.014)

    # Ventral shoe carries the lower edge of the tail block under the cage.
    k.solid("Titanium", [
        both(level(132, (5.2, 16.2), (4.5, 10.6))),
        both(level(145.8, (3.2, 16.3), (2.4, 10.9))),
    ])
    k.group = "12 main engine"
    c = (0, 0, AXIS)
    k.turn("Ink", c, [(133, 7.3), (136, 7.0), (143, 6.2), (143, 5), (133, 5)], count=32, loop=True)
    if k.fine:
        k.hoop("Brass", (0, 135.2, AXIS), 8, 6.4, 1.8, count=32, bevel=0.01)
    k.hoop("Titanium", (0, 144.6, AXIS), 7.9, 6.5, 2.4, count=36, bevel=0.014)
    # A cage of eight pale ribs holds the exit ring clear of the hot casing.
    for i in range(8):
        a = tau * (i + 0.5) / 8
        p, q = ((7.5 * cos(a), y, AXIS + 7.5 * sin(a)) for y in (134, 145.2))
        k.bar("Titanium", p, q, 1.3, 1.3, 0.01)
    k.burner((0, 146.4, AXIS), BELL, 1.1, 1)
    for s in (-1, 1):
        if k.fine:
            k.turn("Ink", (s * SIDE, 0, AXIS), [(133, 3.1), (138, 2.9)], bevel=0)
        k.burner((s * SIDE, 141.6, AXIS), 3.0, 1.6, 2, 20)


def fin(k, s):
    k.group = "13 fin port" if s > 0 else "14 fin starboard"

    def cut(y, zi, xo, zo, thick=1.8):
        return [(13.9, y, zi), (xo, y, zo), (xo - 1.5, y, zo - 0.5), (13.9, y, zi - thick)]

    main = [cut(126.6, 30.4, 29.2, 13.6, 4), cut(131, 30.6, 29, 13.9, 4), cut(144, 31, 23.4, 21, 2.6)]
    tip = [cut(145.2, 31, 23, 21.4, 2.4), cut(160, 31.6, 18.7, 25.8, 1.4)]
    lining = {1: "Titanium", 2: ("Ceramic", {"bolts": False}), 3: "Titanium"}
    faces = k.mantle(main, "fin", lining, s, size=52, busy=0.5)
    aft = k.mantle(tip, "fin tip", {**lining, 0: ("Titanium", {"size": 90})}, s, size=52, busy=0.3)
    for ring, out in ((main[0], -1), (main[-1], 1), (tip[0], -1), (tip[-1], 1)):
        k.tile("Titanium", k.facet(*ring, (0, out, 0), s), (0, 0, 1, 1), -4, 0.8, 0)
    # Three worn ochre bars slant back from the leading edge.
    for u0, u1, stop in ((0.03, 0.2, 0.98), (0.26, 0.38, 0.62), (0.44, 0.54, 0.4)):
        k.flash(faces[0, 0], ((u0, 0.12), (u1, 0.12), (u1, 1), (u0, 1)), count=2)
        k.flash(faces[0, 1], ((u0, 0), (u1, 0), (u1, stop), (u0, stop)), count=2)
    for t in (0.16, 0.5, 0.84) if k.fine else ():
        x, _, z = mix(main[-1][0], main[-1][1], t)
        k.bar("Ink", (x, 143, z - 1.1), (x, 146.4, z - 1.1), 1.6, 1.4, 0.01, s)
    if k.fine:
        k.patch("Ink", aft[0, 0], [(0.36, 0.0), (0.64, 0.0), (0.5, 0.14)], 1, 3.4, 0)
        k.louvre(faces[0, 1], (0.64, 0.3, 0.84, 0.66), 5, high=4)
        k.tile("Brass", aft[1, 0], (0.1, 0.1, 0.9, 0.9), 0.5, 2.8, 0.004)
    k.bar("Ink", (13.4, 134, 27), (13.4, 142, 28), 1.6, 3, 0.01, s)


# Wing shell sections at stations aft: root, knuckle, brim, and three points beneath.
SHELL = [
    [(26, 20.5, 9.4), (41, 32, 7.2), (45.4, 35.4, 4.4), (45, 35.4, 0.4), (38, 31, -0.4), (25, 21, 1)],
    [(26, 40, 18.2), (41, 38.6, 14), (45.8, 41, 10.6), (45.4, 41, 0.2), (38, 40, -1.6), (24, 40, 0)],
    [
        (26, 60, 21.6),
        (41, 59.6, 14.8),
        (45.8, 59.6, 11.4),
        (45.4, 59.6, 1.4),
        (38, 60, -0.6),
        (24, 60, 0.6),
    ],
]
CLOAK = [
    [
        (26, 60, 21.6),
        (41, 60, 14.8),
        (50, 60, 8.4),
        (55, 60, 4.4),
        (55, 60, -2.4),
        (52.8, 60, -2.4),
        (41, 60, 8),
        (25, 60, 14),
    ],
    [
        (26, 86, 22.4),
        (41, 86, 15.2),
        (50, 86, 8.8),
        (54.6, 86, 5),
        (54.6, 86, -2),
        (52.6, 86, -2),
        (41, 86, 10),
        (25, 86, 17),
    ],
]
TRAIL = [
    [(26, 86, 22.4), (41, 86, 15.2), (50, 86, 8.8), (49.4, 86, 6.4), (41, 86, 11.8), (25, 86, 17)],
    [(26, 97, 22.8), (36, 97, 18), (42, 97, 15), (41.6, 97, 13.4), (36, 97, 15.8), (25, 97, 19)],
    [(26, 108, 23), (27, 108, 22.6), (28, 108, 22), (27.8, 108, 21), (27, 108, 21.2), (25.4, 108, 21.4)],
]


def wing(k, s):
    side = "port" if s > 0 else "starboard"
    k.group = "15 wing shell " + side
    under = ("Titanium", {"bolts": False, "busy": 0.3})
    smoked = ("Ceramic", {"size": 70, "busy": 0.2})
    burnt = (RUST, {"size": 60, "busy": 0.5})
    fore = k.mantle(
        SHELL,
        "shell",
        {
            (0, 0): ("Titanium", {"size": 80}),
            (1, 0): smoked,
            (0, 1): burnt,
            (1, 1): burnt,
            3: under,
            4: under,
            5: None,
        },
        s,
        size=52,
        steps=8,
    )
    cloak = k.mantle(
        CLOAK,
        "cloak",
        {0: burnt, 1: burnt, 2: burnt, 4: RUST, 5: under, 6: under, 7: None},
        s,
        size=60,
        steps=8,
    )
    trail = k.mantle(
        TRAIL,
        "trail",
        {0: burnt, 1: burnt, 3: under, 4: under, 5: None},
        s,
        size=60,
        busy=0.3,
        steps=8,
        bolts=False,
    )
    # Smoked access panels set in rust frames.
    for face, box in ((fore[0, 1], (0.36, 0.06, 0.96, 0.92)), (cloak[1, 0], (0.02, 0.22, 0.86, 0.98))):
        u0, v0, u1, v1 = box
        k.tile("Ink", face, box, 1, 3.6, 0)
        a, b = 3.2 / face.lengths[0], 3.2 / face.lengths[1]
        k.skin(face, "panel", 58, (u0 + a, v0 + b, u1 - a, v1 - b), "Ceramic", 4.6, 0.6)
        k.frame(face, RUST, 4, 6.4, (u0 - a, v0 - b, min(1, u1 + a), min(1, v1 + b)))
    # Two worn ochre bands sweep back to the trailing edge, the outer one longer.
    k.flash(cloak[0, 0], ((0.55, 0.06), (0.86, 0.06), (0.88, 1), (0.55, 1)), high=4.2)
    k.flash(cloak[0, 0], ((0.18, 0.74), (0.42, 0.74), (0.42, 1), (0.18, 1)), high=4.2, count=1)
    k.flash(trail[0, 0], ((0.55, 0), (0.88, 0), (1.0, 1), (0.74, 1)), high=4.2)
    k.flash(trail[0, 0], ((0.18, 0), (0.42, 0), (0.6, 1), (0.28, 1)), high=4.2)
    k.flash(trail[0, 1], ((0.3, 0), (0.7, 0), (0.7, 0.55), (0.4, 0.55)), high=4.2, count=2)
    # Mooring ring ahead of the bands.
    ring = cloak[0, 0]
    x, y, z = (c / k.scale for c in ring.at(0.3, 0.42, 3))
    if k.fine:
        k.hoop("Ink", (x, y, z), 2.2, 1.3, 1.4, "z", 20)
        k.disc("Brass", (x, y, z), 0.8, 1.6, "z", 14)

    # Rust edging: the long seam against the hull, the brow and the pale trailing arc.
    seam = [SHELL[0][0], SHELL[1][0], SHELL[2][0], CLOAK[1][0], TRAIL[1][0], TRAIL[2][0]]
    for a, b in zip(seam, seam[1:]):
        k.bar(RUST, a, b, 1.5, 2.2, 0.014, s)
    for a, b in zip(SHELL[0][:3], SHELL[0][1:3]):
        k.bar(RUST, a, b, 1.3, 1.6, 0.012, s)
    k.bar(RUST, SHELL[0][1], SHELL[1][1], 1.3, 1.6, 0.012, s)
    for ring_a, ring_b in zip(SHELL, SHELL[1:]):
        k.bar(RUST, ring_a[2], ring_b[2], 1.4, 1.6, 0.012, s)
    k.bar(RUST, (27, 60, 21.6), (41, 60, 15.4), 1.2, 1.4, 0.01, s)
    k.bar(RUST, (41, 60, 15.4), (55, 60, 4.8), 1.4, 1.6, 0.012, s)
    arc = [CLOAK[1][3], CLOAK[1][2], TRAIL[1][2], (36, 102.4, 18.4), TRAIL[2][2]]
    for a, b in zip(arc, arc[1:]):
        k.bar("Brass", a, b, 1.2, 1.7, 0.012, s)
    for ring, out in ((CLOAK[1], 1), (CLOAK[0], -1)):
        end = k.facet(ring[2], ring[3], ring[4], ring[5], (0, out, 0), s)
        k.tile("Ceramic", end, (0.04, 0.04, 0.96, 0.96), -4, 1.0, 0)

    k.group = "16 light guns " + side
    # A dark mounting slot under the brow holds two short barrels, staggered with the sweep.
    brow = k.facet(SHELL[0][5], SHELL[0][3], SHELL[0][2], SHELL[0][0], (0.4, -1, 0), s)
    k.tile("Titanium", brow, (0, 0, 1, 1), -4, 1.8, 0.01)
    k.tile("Ink", brow, (0.16, 0.24, 0.78, 0.8), 0, 2.8, 0.008)
    for x, y, z in ((31.6, 17, 5.2), (37, 22.4, 4.2)):
        c = (s * x, y, z)
        k.turn(
            "Titanium",
            c,
            [
                (0, 1.5),
                (0.6, 1.75),
                (4, 1.75),
                (4.4, 1.45),
                (13, 1.45),
                (13, 0.8),
                (3, 0.8),
                (3, 1.1),
                (0, 1.1),
            ],
            count=20,
            bevel=0,
            loop=True,
        )
        if k.fine:
            k.disc("Ink", (s * x, y + 3.2, z), 1.12, 0.8)
            k.hoop("Brass", (s * x, y + 5.6, z), 1.9, 1.4, 0.8, count=18)
            k.hoop("Ink", (s * x, y + 7.6, z), 1.7, 1.4, 0.6, count=18)

    k.group = "17 gun cradle " + side
    # Red-brown recoil gear bridges the shell and the cannon.
    k.block(RUST, (s * 46.4, 46, 4.6), (3.4, 9, 5.4), 0.02)
    if k.fine:
        k.block("Brass", (s * 47, 55.6, 3.6), (3, 6, 4), 0.02)
        for i in range(4):
            k.block("Ink", (s * 46.6, 43 + 2 * i, 7.5), (2.8, 0.7, 0.7), 0)
        for dz in (0.4, 2.4):
            k.pipe("Titanium", [(47.8, 41, dz + 1), (48.4, 50.6, dz + 1), (47, 59.6, dz + 2)], 0.7, s=s)


def cannon(k, s):
    side = "port" if s > 0 else "starboard"
    k.group = "18 cannon " + side
    c = (s * 50, 0, 0)
    # A bored core runs inside an outer jacket cut by long slots.
    k.turn(
        "Ink",
        c,
        [(28.6, 2.9), (60, 2.9), (60, 1.6), (36, 1.6), (36, 2.3), (28.6, 2.4)],
        count=24 if k.fine else 18,
        bevel=0,
        loop=True,
    )
    if k.fine:
        k.disc("Ink", (c[0], 36.4, 0), 2.35, 0.8)
    k.turn(
        "Titanium",
        c,
        [(28, 3.5), (28.8, 4.0), (31.6, 4.0), (31.6, 2.7), (28, 2.6)],
        count=28,
        bevel=0.008,
        loop=True,
    )
    k.turn(
        "Titanium",
        c,
        [(44.6, 3.7), (45.6, 4.1), (61, 4.1), (61, 2.7), (44.6, 2.7)],
        count=28,
        bevel=0.008,
        loop=True,
    )
    for i in range(6):
        a = tau * (i + 0.5) / 6
        p, q = ((c[0] + 3.3 * cos(a), y, 3.3 * sin(a)) for y in (31, 45.4))
        k.bar("Titanium", p, q, 1.7, 1.5, 0.01)
    if k.fine:
        for y in (48, 57.6):
            k.hoop("Brass", (c[0], y, 0), 4.4, 3.9, 0.8, count=28)
    # The after body carries an ochre line and tapers underneath.
    k.turn("Titanium", c, [(60, 3.9), (84, 3.9), (100, 3.9), (108, 3.5)], count=20, bevel=0.01)
    k.bar("Ochre", (50, 86.6, 3.8), (50, 107, 3.7), 2.2, 0.8, 0, s)
    k.bar("Ochre", (50, 46, 4.0), (50, 59.4, 4.0), 1.8, 0.7, 0, s)
    if k.fine:
        k.hoop("Ink", (c[0], 108, 0), 3.5, 2.3, 0.8, count=20)
        k.disc("Ink", (c[0], 107.8, 0), 2.6, 1.0)
        for y in (90, 96, 102):
            k.hoop("Ink", (c[0], y, 0), 4.05, 3.7, 0.5, count=20)
    k.block("Ceramic", (c[0], 95, -3.8), (3.4, 14, 1.4), 0.02)

    k.group = "19 winglet " + side
    outline = [(59, 40.4, 58), (65, 42.4, 58), (72, 45.8, 59), (78, 50, 59), (82.6, 56, 60)]
    rings = []
    for x, y0, y1 in outline:
        t = (x - 59) / 23.6
        z, h = -3.4 - 3.6 * t, 1.5 - 1.1 * t
        ym = y0 + (y1 - y0) * 0.45
        rings.append(
            [(x, y0, z), (x, ym, z + h), (x, y1, z + 0.3 * h), (x, y1, z - 0.3 * h), (x, ym, z - h)]
        )
    paint = {0: ("Titanium", {"patina": 0}), 1: "Titanium", 3: "Titanium", 4: "Titanium", 2: None}
    faces = k.mantle(rings, "winglet", paint, s, size=64, busy=0.3, bolts=False)
    for n in range(4):
        # Ochre trailing edge and a thinner line along the spar.
        k.tile("Ochre", faces[1, n], (0.42, 0, 0.98, 1), 1, 3.2, 0.004, 0.6)
        if n < 3 and k.fine:
            k.tile("Ochre", faces[0, n], (0.8, 0, 0.97, 1), 1, 3.2, 0.004, 0.6)
    root = k.facet(*(rings[0][i] for i in (0, 1, 2, 3)), (-1, 0, 0), s)
    k.tile("Brass", root, (0.04, 0.1, 0.96, 0.9), -4, 1.6, 0.004)
    # The ochre yoke arches over the cannon and grips the winglet root.
    yoke = [(44.6, 49, 4.6), (47.6, 49, 5.6), (52, 49, 5.4), (55.6, 49, 2.4), (59.6, 49, -2.4)]
    for a, b in zip(yoke, yoke[1:]):
        k.bar("Ochre", a, b, 2.2, 1.6, 0.014, s)
    k.bar("Ochre", (58.6, 49, -2), (64, 49.6, -2.6), 1.8, 1.2, 0.012, s)


def service(k):
    k.group = "20 fittings"
    k.disc("Drive", (0, 44, -1.1), 0.7, 0.5, "z", 14 if k.fine else 6)
    if not k.fine:
        return
    for s in (-1, 1):
        # Lines beneath the booms, steering jets and a keel lamp.
        for x, finish in ((18, "Brass"), (20, "Titanium")):
            k.pipe(finish, [(x, 24, 0.2), (x + 0.6, 46, -0.9), (x, 72, -0.4), (x - 1, 97, 4)], 0.9, s=s)
        for y in (34, 58, 82):
            k.block("Ink", (s * 19.2, y, 0 if y < 80 else 2), (5, 1.6, 2))
        for y in (14.6, 17, 19.4):
            k.disc("Ink", (s * (16.6 + (y - 11) * 0.43), y, 9), 0.7, 1.6, "x", 14)
            k.disc("Brass", (s * (16.8 + (y - 11) * 0.43), y, 9), 0.4, 1.7, "x", 12)
    k.disc("Titanium", (0, 44, 0.2), 3, 1.6, "z", 24)
    k.disc("Ink", (0, 44, -0.5), 2.2, 1.2, "z", 24)


def profile(part, x, y, z):
    """Fair the raised foredeck, lowered engine house and drooping outer panels."""
    r = abs(x)
    if part == "cockpit":
        y += 1.26
        z += station(y, (-4.1, 0.98), (-3.04, 0.68), (-2.82, 0.76), (-2.46, 0.68))
    elif part == "spine":
        y += station(y, (-3.72, 1.26), (-0.38, 0))
        z += station(y, (-2.46, 0.59), (-1.6, 0.43), (-0.4, -0.025)) * station(z, (0.3, 0), (0.95, 1))
    elif part == "center hull":
        crown = station(y, (-5.7, 0.46), (-5, 0.69), (-4.1, 0.67), (-2.5, 0.68), (-1, 0))
        keel = station(
            y, (-5, 0.43), (-4, 0), (-2.75, -0.13), (-1.5, 0.1), (-0.55, 0.06), (0.58, -0.09), (1.3, -0.5)
        )
        z += keel + (crown - keel) * station(z, (-0.7, 0), (0, 1))
    elif part.startswith(("boom", "horn")) or part == "fittings":
        x *= station(y, (-5.4, 1), (-5, 0.91), (-4.4, 1))
        z += station(y, (-5.25, 0.095), (-4, 0), (-2.8, -0.065), (-1.6, 0.07), (0, 0))
    elif part in ("engine house", "bared engine"):
        crown = station(y, (-0.55, -0.04), (0, -0.195), (0.58, -0.45), (1.4, -0.15))
        keel = station(y, (-0.55, 0), (0.55, -0.14), (1.34, -0.56))
        z += keel + (crown - keel) * station(z, (-0.4, 0), (1.1, 1))
    elif part == "radiator waist":
        z += station(z, (-0.45, -0.345), (0.8, 0.28)) * station(y, (2.16, 1), (2.81, 0.36))
    elif part == "tail block":
        z -= station(y, (3, 0.16), (4.15, 0.235)) * station(z, (-0.2, 1), (0.55, 0))
    elif part == "main engine":
        # Flatten the central nozzle around the thrust line. The outboard
        # burners retain their round sections and all three exit datums.
        if r < 0.63:
            center = (AXIS - DATUM) * METRE
            z = center + 0.49 * (z - center)
    elif part.startswith("fin"):
        z += station(y, (4.05, 0), (5, 0.11), (6.18, 0.2))
        x *= station(y, (4.1, 1), (5, 0.94 if x > 0 else 0.99), (6.2, 1))
    elif part.startswith("wing shell"):
        z -= station(r, (1.9, 0), (2.85, 0.15), (4.03, 0.265)) * station(z, (-0.25, 1), (0.5, 0.3))
    elif part.startswith(("cannon", "gun cradle")):
        z += station(y, (-4.02, 0), (-3, -0.19), (-1.5, -0.28), (0.3, -0.28), (0.65, -0.15), (1.67, 0.17))
    elif part.startswith("winglet"):
        y += station(r, (4.6, 0), (5.3, 0.05), (6.3, 0))
        z -= station(r, (3.4, 0.22), (5.25, 0.14), (6.38, 0))
    return x, y, z


def build(fine):
    k = Deck(fine, SCALE, 80, DATUM, patina=0.16)
    center(k)
    house(k)
    waist(k)
    tail(k)
    for sign in (-1, 1):
        horn(k, sign)
        wing(k, sign)
        cannon(k, sign)
        fin(k, sign)
    service(k)
    fair(k, profile)
    return k
