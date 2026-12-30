"""Cutlass 26. A like-for-like modern rebuild of the Bora Cutlass, authored from scratch.

The silhouette follows proportions measured by eye from reference screenshots: a narrow
sloped nose with a slung needle cannon, twin belly pods, rust-brown shoulder cowls, thick
drooping wings that carry rocket boxes at the tips, a slender neck and a split tail whose
two blades shelter a pair of round thrusters. All meshes, panel layouts and finishes are
original. Nothing is read from an installed game.

One plan unit is 6.29 cm. Station 0 is the cannon tip, 230 the tail and 115 the origin.
"""

from .bora import RUST, Deck, level, weather
from .sable import UNIT, both, fair, mix, station

SCALE = 5.7
METRE = SCALE * UNIT
TUBE, AXIS, BELL = 11.5, 4.5, 6.2  # Half the thruster pitch, its height and its radius.

TILING = {"Titanium": 0.42, "Vermilion": 0.5, "Ochre": 0.5, "Brass": 0.54}


def dress(paints):
    """Weather the shared finishes for this hull only. Runs inside Blender."""
    weather(
        paints,
        seed=26031,
        steel="49392c",
        oxide="654029",
        ochre="776132",
    )


def nose(k):
    k.group = "01 nose"
    faces = k.mantle(
        [
            level(14.2, (3.9, 0), (4.8, -2.4), (4.5, -7.6)),
            level(21.5, (5.0, 2.2), (6.7, -0.2), (6.4, -8.4)),
            level(33.4, (7.2, 3.2), (9.6, 4.6), (9.4, -9.2)),
        ],
        "nose",
        {("deck", 1): None, "keel": ("Titanium", {"bolts": False})},
        size=40,
        busy=0.2,
        centered=True,
    )
    muzzle = k.facet(
        (-4.5, 14.1, -7.4), (4.5, 14.1, -7.4), (3.9, 14.1, -0.1), (-3.9, 14.1, -0.1), (0, -1, 0)
    )
    k.tile("Titanium", muzzle, (0, 0, 1, 1), -1, 2.4, 0.01)
    k.louvre(muzzle, (0.16, 0.16, 0.84, 0.84), 5, "Titanium", upright=False, fill=0.3, high=3.6)
    for s in (-1, 1):
        cheek = faces[1, 1, s]
        # Worn ochre beside the windscreen and one round access port, as on the original.
        k.flash(faces[0, 1, s], ((0.1, 0.12), (0.95, 0.12), (0.95, 0.9), (0.1, 0.9)), high=3.0)
        k.flash(cheek, ((0.02, 0.34), (0.3, 0.4), (0.42, 0.86), (0.02, 0.92)))
        if k.fine:
            k.louvre(cheek, (0.62, 0.3, 0.84, 0.62), 5, high=4)
            k.disc("Ink", (s * 8.7, 27.5, 0.6), 0.75, 1.4, "x", 16)
            k.disc("Brass", (s * 8.9, 27.5, 0.6), 0.42, 1.6, "x", 14)

    k.group = "02 chin scoop"
    k.mantle(
        [
            level(27, (4.6, -7.6), (3.5, -18.4)),
            level(35, (9, -7.6), (6.2, -18.8)),
        ],
        "chin",
        {"deck": None},
        size=36,
        busy=0.3,
        centered=True,
    )
    mouth = k.facet((-3.5, 27, -18.2), (3.5, 27, -18.2), (4.5, 27, -8.6), (-4.5, 27, -8.6), (0, -1, 0))
    k.tile("Titanium", mouth, (0, 0, 1, 1), -1, 2.6, 0.012)
    k.louvre(mouth, (0.14, 0.12, 0.86, 0.88), 6, "Titanium", upright=False, fill=0.28, high=3.8)


def canopy(k):
    k.group = "03 cockpit"
    k.solid("Ink", [both(level(21.8, (4.6, 2.6), (4.8, 0))), both(level(33.6, (6.8, 4), (7, 1)))])
    k.crew(30.4, 6.8)
    base = [(4.6, 21.4, 2.6), (7.4, 33.4, 5.2)]
    brow = [(3.9, 30.6, 10.0), (4.4, 33.4, 11.3)]
    pane = k.facet((-4.6, 21.4, 2.6), base[0], brow[0], (-3.9, 30.6, 10.0), (0, -1, 1))
    k.tile("Glass", pane, (0, 0, 1, 1), -0.8, 0.6, 0)
    roof = k.facet((-3.9, 30.6, 10.0), brow[0], brow[1], (-4.4, 33.4, 11.3), (0, 0, 1))
    k.tile("Ink", roof, (0, 0, 1, 1), -0.8, 1.2, 0.004)
    for s in (-1, 1):
        side = k.facet(base[0], base[1], brow[1], brow[0], (1, 0, 0.6), s)
        k.tile("Glass", side, (0, 0, 1, 1), -0.8, 0.6, 0)
        for a, b, w in (
            (base[0], base[1], 0.62),
            (base[0], brow[0], 0.62),
            (brow[0], brow[1], 0.55),
            (base[1], brow[1], 0.6),
        ):
            k.bar("Titanium", a, b, w, 0.5, s=s)
        k.bar("Titanium", mix(base[0], base[1], 0.55), mix(brow[0], brow[1], 0.1), 0.35, 0.4, s=s)
    k.bar("Titanium", (-4.6, 21.4, 2.6), (4.6, 21.4, 2.6), 0.6, 0.6)
    k.bar("Titanium", (-3.9, 30.5, 10.1), (3.9, 30.5, 10.1), 0.55, 0.5)
    k.bar("Titanium", (-4.4, 33.5, 11.4), (4.4, 33.5, 11.4), 0.8, 0.7)


# Half-sections at seven stations: spine edge, shoulder, sill, chine.
BODY = [
    (33.4, (4.4, 11.0), (11.6, 7.0), (11, -7.5), (6.2, -18.0)),
    (48, (4.4, 19.0), (16.5, 6.6), (13.4, -8), (7.4, -18.2)),
    (57, (6.0, 22.2), (21.4, 8.2), (15.5, -8), (8.6, -16.8)),
    (81, (9.4, 27.8), (17.6, 20.4), (17, -6), (10.4, -12)),
    (98, (11.0, 30.2), (15.8, 25.0), (16, -3), (11, -7.4)),
    (127, (11.0, 30.4), (14.4, 24.4), (14, 2), (10.4, -1.6)),
    (139, (10.6, 29.8), (13.0, 24.0), (13, 3), (9.6, -0.4)),
    (151, (10.0, 29.0), (15.4, 22.0), (14.6, 3), (9.6, -0.6)),
]


def fuselage(k):
    k.group = "04 fuselage"
    rings = [level(y, *points) for y, *points in BODY]
    slate = ("Ceramic", {"size": 74, "busy": 0.15})
    faces = k.mantle(
        rings,
        "body",
        {
            "deck": slate,
            ("deck", 0): None,
            **{("deck", n): "Titanium" for n in (5, 6)},
            **{(1, n): ("Titanium", {"busy": 0.5}) for n in range(7)},
            **{("keel", n): ("Titanium", {"bolts": False}) for n in range(7)},
        },
        size=56,
        centered=True,
        steps=8,
    )
    prow = k.facet((-11.4, 33.3, 0), (11.4, 33.3, 0), (4.4, 33.3, 11), (-4.4, 33.3, 11), (0, -1, 0))
    k.tile("Titanium", prow, (0, 0, 1, 1), -1, 1.4, 0.008)
    # The long roof window sits between the shoulder plates.
    roof = faces["deck", 0]
    k.tile("Ink", roof, (0, 0, 1, 1), -0.8, 0.8, 0)
    k.tile("Glass", roof, (0.12, 0.05, 0.88, 0.9), 0.4, 2.2, 0)
    k.frame(roof, "Titanium", 3.2, 4.6)
    k.tile("Titanium", roof, (0.02, 0.44, 0.98, 0.475), 0.5, 3.6, 0.005)
    # An ochre swoosh sweeps from the prow across each shoulder to the spine.
    swoosh = [
        ((0.55, 0.08), (0.98, 0.03), (0.95, 1), (0.6, 1)),
        ((0.6, 0), (0.95, 0), (0.6, 1), (0.3, 1)),
        ((0.3, 0), (0.6, 0), (0.12, 0.93), (0.02, 0.93)),
    ]
    for s in (-1, 1):
        for n, corners in enumerate(swoosh):
            k.flash(faces[0, n, s], corners)
        if k.fine:
            k.louvre(faces[1, 0, s], (0.26, 0.2, 0.56, 0.5), 6, high=5.4)
            for v in (0.2, 0.55):
                k.tile("Ink", faces[0, 1, s], (0.12, v, 0.3, v + 0.07), 1, 3.0, 0)
            # Pale machined strakes separate the neck from the cowls.
            k.bar("Titanium", (15.6, 99, 26.0), (13.4, 138, 25), 0.9, 1.1, s=s)
    if k.fine:
        # Clamp bands and hatches along the spine.
        for n, v in ((4, 0.4), (4, 0.92), (5, 0.6)):
            k.tile("Ink", faces["deck", n], (0.03, v, 0.97, v + 0.035), 1, 2.9, 0)
        k.tile("Titanium", faces["deck", 4], (0.2, 0.5, 0.8, 0.82), 1, 4.0, 0.008)
        k.louvre(faces["deck", 3], (0.36, 0.3, 0.64, 0.7), 6, upright=False, high=4.2)
        for s in (-1, 1):
            k.tile(
                "Ink", faces["deck", 3], (0.5 + s * 0.3 - 0.05, 0.2, 0.5 + s * 0.3 + 0.05, 0.36), 1, 3.2, 0
            )


# Shoulder cowl rings: inner crest, outer crest, outer hem, inner hem.
COWL = [
    [(21.6, 57.5, 8.6), (32.6, 74, 9.0), (32.2, 75, 3), (17, 60, 1)],
    [(17.8, 81, 21), (33, 81, 20), (33, 83, 3.4), (15, 82, 1)],
    [(16.2, 98, 26), (33.2, 98, 22.8), (33.2, 98, 3.4), (14, 98, 1)],
    [(15.4, 119, 26), (33, 115, 20), (33, 114, 5), (13, 118, 3)],
    [(15, 128, 23.4), (32.6, 122, 14.6), (31.6, 119, 7), (13, 124, 5)],
]


def cowl(k, s):
    k.group = "05 cowl port" if s > 0 else "06 cowl starboard"
    faces = k.mantle(
        COWL,
        "cowl",
        {0: (RUST, {"size": 46, "busy": 0.5}), 1: (RUST, {"busy": 0.4}), 2: RUST, 3: None},
        s,
        size=58,
        steps=8,
    )
    for n in range(4):
        lid = faces[0, n]
        # Each lid is a sunken plate inside a rubbed bronze rim.
        if k.fine:
            k.frame(lid, "Ink", 9.5, 4.2)
        k.frame(lid, "Brass", 6.5, 6.8)
    prow = k.facet(*COWL[0], (0.5, -1, 0), s)
    k.tile(RUST, prow, (0.02, 0.03, 0.98, 0.97), -5, 2.4, 0.01)
    stern = k.facet(*COWL[-1], (0, 1, -0.3), s)
    k.tile(RUST, stern, (0.02, 0.03, 0.98, 0.97), -5, 2.4, 0.01)
    if k.fine:
        for n in (1, 2):
            k.louvre(faces[1, n], (0.5, 0.2, 0.8, 0.56), 6, "Titanium", False, high=4.6)


# Wing sections from root to tip: leading edge, brow, crest, upper and lower trailing edge, belly.
SPAN = [
    (35.6, [(67.5, 0.4), (83, 9.4), (101, 14.8), (119.6, 8.6), (119.6, 4), (96, -1.4)]),
    (52, [(81, 0.2), (92, 8.8), (105, 14.0), (119.6, 8.4), (119.6, 4), (102, -1.2)]),
    (62, [(90, -0.2), (98, 7.4), (107, 12.0), (119.4, 7.6), (119.4, 3.6), (106, -1.4)]),
    (68, [(95.6, -1), (101.4, 5.0), (108, 8.8), (118.4, 5.6), (118.4, 2.2), (108, -2.2)]),
    (75.5, [(101.8, -3.6), (105, 0.4), (110, 2.6), (117, 0.6), (117, -2), (110, -5)]),
    (79.8, [(105.4, -5.6), (107, -3.2), (111, -2.4), (115.4, -3.2), (115.4, -5.6), (110, -6.2)]),
]
# Outer edge and paint of each spanwise band: bare root, patched skin, twin ochre stripes, tip.
BANDS = [
    (41, "Titanium"),
    (50.4, "Mixed"),
    (53.4, "Ochre"),
    (55, "Titanium"),
    (58.6, "Ochre"),
    (68, "Mixed"),
    (75.5, "Ochre"),
    (79.8, "Ochre"),
]


def section(x):
    for (x0, a), (x1, b) in zip(SPAN, SPAN[1:]):
        if x <= x1:
            return [(x, *mix(p, q, (x - x0) / (x1 - x0))) for p, q in zip(a, b)]


def wing(k, s):
    k.group = "07 wing port" if s > 0 else "08 wing starboard"
    rings = [section(35.6), *(section(x) for x, _ in BANDS)]
    paint = {3: "Ink", 4: ("Titanium", {"bolts": False}), 5: ("Titanium", {"bolts": False})}
    mixed = ("Titanium", {"busy": 0.4, "patina": 0.6})
    for n, (_, finish) in enumerate(BANDS):
        stripe = finish == "Ochre" and n < 6
        coat = mixed if finish == "Mixed" or stripe else (finish, {"busy": 0.3})
        paint[0, n] = coat if n > 5 else ("Ceramic", {"busy": 0.3, "size": 60})
        paint[1, n] = coat
        paint[2, n] = ("Ochre", {"busy": 0}) if stripe else coat if n < 6 else ("Ink", {"bolts": False})
    faces = k.mantle(rings, "wing", paint, s, size=44, busy=0.2, steps=6)
    # A dark smoked leading edge, and flap seams along the trailing edge.
    edge = [(x, *ring[0]) for x, ring in SPAN]
    for a, b in zip(edge, edge[1:]):
        k.bar("Ink", a, b, 1.1, 1.1, 0.01, s)
    if k.fine:
        for n in (1, 5):
            k.tile("Ink", faces[2, n], (0.38, 0.02, 0.43, 0.98), 1, 3.0, 0)
        k.louvre(faces[1, 5], (0.2, 0.3, 0.7, 0.62), 5, high=4.2)
        k.tile("Ink", faces[2, 0], (0.12, 0.2, 0.86, 0.84), 1, 2.8, 0)
        k.louvre(faces[2, 0], (0.16, 0.24, 0.82, 0.8), 6, upright=False, fill=0.4, high=4.6)
    # The pivot between the cowl and the wing root.
    k.solid(
        "Titanium",
        [
            [(32, y, zb), (36.4, y, zb), (36.4, y, zt), (32, y, zt)]
            for y, zb, zt in ((80.5, 2, 9.6), (100, 1.4, 16.2), (119, 3, 9.8))
        ],
        0.016,
        s=s,
    )
    if k.fine:
        for y, r in ((86, 1.7), (92, 1.9), (110, 1.9), (115.5, 1.7)):
            z = 9.6 + (y - 80.5) * 0.338 if y < 100 else 16.2 - (y - 100) * 0.337
            k.disc("Brass", (s * 34.2, y, z + 0.3), r, 1.4, "z", 18)
            k.disc("Ink", (s * 34.2, y, z + 0.9), r * 0.55, 0.9, "z", 14)

    k.group = "09 rocket box port" if s > 0 else "10 rocket box starboard"
    pod = [
        [(67.6, 93, -4.4), (81.2, 93, -4.4), (77.8, 93, -20.4), (71.2, 93, -20.4)],
        [(67.6, 109, -4.4), (81.2, 109, -4.4), (77.8, 109, -20.4), (71.2, 109, -20.4)],
        [(68, 119, -4.4), (81, 119, -4.4), (78.2, 119, -13.4), (71, 119, -13.4)],
        [(71.4, 131, -4.4), (79, 131, -4.4), (77.6, 131, -7), (72.8, 131, -7)],
    ]
    faces = k.mantle(pod, "pod", {}, s, size=46, busy=0.6)
    # Red coachlines run along the upper edge and the skid.
    for i, j, dz in ((0, 1, -0.9), (2, 3, 0.6)):
        for a, b in zip(pod, pod[1:]) if i == 0 else (pod[:2],):
            for m in (i, j):
                p, q = ((x, y, z + dz) for x, y, z in (a[m], b[m]))
                k.bar("Copper", p, q, 1.0, 0.7, 0.004, s)
    k.bar("Copper", (67.6, 92.8, -5.2), (81.2, 92.8, -5.2), 0.7, 0.8, 0.004, s)
    k.bar("Copper", (71.2, 92.8, -20), (77.8, 92.8, -20), 0.7, 0.8, 0.004, s)
    front = k.facet(*pod[0], (0, -1, 0), s)
    k.tile("Titanium", front, (0, 0.055, 1, 0.965), -0.6, 1.8, 0.008)
    k.tile("Ink", front, (0.06, 0.1, 0.94, 0.94), 0, 2.6, 0.01)
    # Fourteen rockets in rows of five, four, three and two.
    for row, count in enumerate((5, 4, 3, 2)):
        z = -7.0 - 3.4 * row
        for i in range(count):
            x = s * (74.4 + (i - (count - 1) / 2) * 2.35)
            if k.fine:
                k.hoop("Titanium", (x, 92.3, z), 1.08, 0.82, 1.4, count=14)
                k.turn(
                    "Brass",
                    (x, 92.2, z),
                    [(-0.9, 0.3), (-0.55, 0.62), (0.2, 0.8), (1, 0.8)],
                    count=12,
                    bevel=0,
                )
            else:
                k.disc("Brass", (x, 92.4, z), 0.9, 1.4)
    tail = k.facet(*pod[-1], (0, 1, 0), s)
    k.tile("Ink", tail, (0.08, 0.1, 0.92, 0.9), -0.5, 1.4, 0)
    if k.fine:
        k.louvre(faces[1, 0], (0.3, 0.3, 0.6, 0.7), 6, high=4)
        k.louvre(faces[3, 0], (0.3, 0.3, 0.6, 0.7), 6, high=4)


def belly_pod(k, s):
    k.group = "11 belly pod port" if s > 0 else "12 belly pod starboard"
    axis = (s * 13.2, 0, -16.6)
    # A thick-walled barrel with an open bore feeds the armoured breech behind it.
    k.turn(
        "Titanium",
        axis,
        [(43, 3.2), (44, 3.6), (62, 3.7), (62, 2), (50, 2), (50, 2.6), (43, 2.7)],
        loop=True,
    )
    k.disc("Ink", (axis[0], 49.6, axis[2]), 2.75, 1)
    for y in (47.5, 55) if k.fine else ():
        k.hoop("Brass", (axis[0], y, axis[2]), 3.9, 3.4, 1.1)
    if k.fine:
        k.block("Ink", (s * 14, 55, -12.4), (3.4, 11, 2))
        k.pipe("Brass", [(16.4, 50, -14.6), (17.6, 56, -12), (19, 62, -10)], 0.7, s=s)
    box = [
        [
            (10, y, top),
            (21, y, top),
            (22, y, top - 3),
            (21.4, y, low + 1.6),
            (18.6, y, low),
            (10.4, y, low),
        ]
        for y, top, low in ((60, -4.6, -19.8), (75, -4.6, -20.2), (82, -5.6, -15.6))
    ]
    faces = k.mantle(box, "breech", {5: None}, s, size=40, busy=0.6)
    for ring, out in ((box[0], -1), (box[-1], 1)):
        p, q = ring[0], ring[4]
        end = k.facet(ring[1], (21.4, *ring[3][1:]), q, p, (0, out, 0), s)
        k.tile("Titanium", end, (0.03, 0.03, 0.97, 0.97), -0.5, 1.8, 0.01)
    k.bar("Copper", (21.8, 60, -5.6), (21.8, 75, -5.6), 0.7, 0.9, 0.004, s)
    k.bar("Copper", (20.8, 60, -19.4), (20.8, 75, -19.8), 0.7, 0.8, 0.004, s)
    k.louvre(faces[2, 0], (0.3, 0.25, 0.7, 0.7), 6, high=4)
    # Round target lamp on its own stub.
    k.disc("Titanium", (s * 18.4, 59.6, -2.4), 2.2, 5)
    if k.fine:
        k.hoop("Brass", (s * 18.4, 57.0, -2.4), 2.3, 1.6, 1)
    k.disc("Ink", (s * 18.4, 57.2, -2.4), 1.65, 0.6)
    k.disc("Signal" if s > 0 else "Drive", (s * 18.4, 56.8, -2.4), 0.6, 0.5, count=12)


def chin_gun(k):
    k.group = "13 chin cannon"

    def web(z, y0, y1, w):
        return [(0, y0, z), (w, y0 + 2, z), (w, y1 - 1, z), (0, y1, z), (-w, y1 - 1, z), (-w, y0 + 2, z)]

    k.solid("Titanium", [web(-17, 31, 41, 1.6), web(-25.6, 29.5, 37, 1.2)])
    if k.fine:
        for s in (-1, 1):
            k.bar("Brass", (1.7, 37.5, -17.5), (1.4, 35, -25.5), 0.6, 0.6, s=s)
    # Lozenge receiver, deepest behind the pylon.
    body = [
        (17, -28.0, -30.4, 0.9),
        (23, -25.6, -31.6, 2.1),
        (31, -24.4, -32.2, 2.5),
        (42, -24.6, -31.4, 2.4),
        (46.5, -26.2, -29.6, 1.5),
    ]
    rings = [
        [(0.5 * w, y, t), (w, y, t - 0.3 * (t - b)), (w, y, b + 0.35 * (t - b)), (0.4 * w, y, b)]
        for y, t, b, w in body
    ]
    k.mantle(rings, "receiver", {"keel": ("Titanium", {"bolts": False})}, size=34, busy=0.5, centered=True)
    axis = (0, 0, -29.2)
    k.turn("Titanium", axis, [(5, 0.62), (14, 0.95), (18, 1.25), (18, 0.3), (5, 0.3)], count=18, loop=True)
    k.turn("Copper", axis, [(0, 0.34), (0.3, 0.46), (5.2, 0.6), (5.2, 0.2), (0, 0.2)], count=16, loop=True)
    if k.fine:
        k.hoop("Copper", (0, 17, -29.2), 1.6, 1, 1)
    for y in (11, 13, 15) if k.fine else ():
        k.hoop("Ink", (0, y, -29.2), 1.25, 0.7, 0.6, count=16)


# Tail flank rings: inner crest, outer crest, outer hem, inner hem.
FLANK = [
    [(10, 151, 27.4), (28.6, 143, 15.2), (26.6, 145, 1.6), (12, 150, -0.6)],
    [(10, 163, 32.2), (28.4, 162, 15.4), (26.4, 162, 0.8), (9, 162, -1)],
    [(10, 192.6, 28.2), (23.6, 192.6, 15), (21.4, 192.6, 0), (9, 190, -0.8)],
]


def tail(k):
    k.group = "14 tail bridge"
    faces = k.mantle(
        [
            level(149, (9.8, 28.8), (9.6, -0.6)),
            level(163, (10, 32.0), (9.4, -0.8)),
            level(188.4, (10, 28.6), (9.4, -0.4)),
        ],
        "bridge",
        {("deck", 1): None, 0: None, "keel": ("Titanium", {"bolts": False})},
        centered=True,
        size=66,
    )
    deck = faces["deck", 1]
    k.skin(deck, "bridge deck", 60, (0, 0, 1, 0.1), "Ceramic", busy=0)
    k.tile("Titanium", deck, (0.02, 0.1, 0.98, 0.62), -0.4, 2.2, 0.01)
    k.frame(deck, "Titanium", 5, 5.4, (0.06, 0.14, 0.94, 0.58))
    k.skin(deck, "service lid", 44, (0.12, 0.19, 0.88, 0.53), high=3.8, busy=1)
    k.tile("Ink", deck, (0.02, 0.63, 0.98, 0.83), -0.4, 0.9, 0)
    if k.fine:
        k.louvre(deck, (0.2, 0.66, 0.8, 0.8), 9, high=2.8)
    k.tile("Ochre", deck, (0.02, 0.84, 0.98, 0.99), -0.4, 4.6, 0.014)
    # Low sill below the open arch and a thin tie between the bell collars.
    k.solid("Titanium", [
        both(level(187, (10, 11), (10, -1.3))),
        both(level(202, (8, 10.8), (8, -1.3))),
    ])
    k.block("Titanium", (0, 220, 4.9), (15, 2, 0.7))
    # The recessed stern wall between the booms.
    wall = k.facet((-9.4, 188.4, 0), (9.4, 188.4, 0), (10, 188.4, 28), (-10, 188.4, 28), (0, 1, 0))
    k.tile("Titanium", wall, (0, 0, 1, 1), -0.6, 1.2, 0.01)
    k.louvre(wall, (0.28, 0.42, 0.72, 0.9), 7, "Brass", upright=False, high=3)
    k.tile("Ink", wall, (0.35, 0.08, 0.65, 0.34), 0, 2.2, 0.01)
    if k.fine:
        for x in (-2, 0, 2):
            k.pipe("Brass", [(x, 188, 8), (x, 190, 6), (x, 188, 3)], 0.8)


def flank(k, s):
    k.group = "15 tail port" if s > 0 else "16 tail starboard"
    lid = ("Titanium", {"size": 42, "busy": 0.3})
    faces = k.mantle(FLANK, "flank", {(0, 0): lid, 3: None}, s, size=58, busy=0.45, steps=8)
    # Two ochre stripes, the inner one running back to the hinge.
    lid, long = faces[0, 0], faces[0, 1]
    k.flash(lid, ((0.2, 0.06), (0.52, 0.06), (0.5, 1), (0.18, 1)), high=4.6, count=5)
    k.flash(lid, ((0.66, 0.06), (0.82, 0.06), (0.8, 1), (0.64, 1)), high=4.6, count=5)
    k.flash(long, ((0.18, 0), (0.5, 0), (0.5, 0.42), (0.18, 0.42)))
    k.flash(long, ((0.18, 0.43), (0.36, 0.43), (0.38, 0.96), (0.2, 0.96)))
    k.flash(long, ((0.64, 0), (0.8, 0), (0.79, 0.3), (0.63, 0.3)))
    # The swept intake: bright rim, woven guard and an ochre lip underneath.
    mouth = k.facet(*FLANK[0], (0, -1, 0), s)
    k.tile("Titanium", mouth, (0, 0, 1, 1), -0.8, 2.6, 0.012)
    k.grille(mouth, (0.07, 0.1, 0.94, 0.62), 15, 9, high=4.2)
    k.tile("Ochre", mouth, (0.03, 0.7, 0.97, 0.97), 1, 4.4, 0.01)
    k.bar("Ochre", (28.9, 143, 15.2), (26.8, 144.8, 1.4), 1.5, 1.5, 0.014, s)
    k.bar("Titanium", (10, 151, 27.6), (28.8, 142.9, 15.4), 1.1, 1.1, 0.012, s)
    # Rear bulkhead carries the blade hinge above and the tube collar below.
    back = k.facet(*FLANK[-1], (0, 1, 0), s)
    k.tile("Ink", back, (0, 0, 1, 1), -0.6, 1.4, 0.01)
    k.bar("Titanium", (10, 192, 28.6), (23.8, 192, 15.4), 1.2, 1.3, 0.01, s)

    k.group = "17 blade port" if s > 0 else "18 blade starboard"

    def chord(yi, yo):
        """A slanted cut through the blade, from its inner to its outer edge."""
        zi, zo = 28.4 - (yi - 194) * 0.1, 15.2 + (yo - 194) * 0.105
        xo = 23.4 - (yo - 194) * 0.172
        return [(10, yi, zi), (xo, yo, zo), (xo - 0.9, yo, zo - 1.5), (10, yi, zi - 1.9)]

    cuts = [chord(194.4, 194.4), chord(213, 220), chord(218.6, 226.6), chord(221.6, 230)]
    under = {2: ("Titanium", {"bolts": False}), 1: "Titanium", 3: "Titanium"}
    paint = {**under, (0, 0): ("Ochre", {"busy": 0.3}), (0, 1): "Ink", (0, 2): "Ochre"}
    faces = k.mantle(cuts, "blade", paint, s, size=70, busy=0.15)
    for ring, out in ((cuts[0], -1), (cuts[-1], 1)):
        k.tile("Ochre", k.facet(*ring, (0, out, 0), s), (0, 0, 1, 1), -0.6, 0.8, 0)
    # Half-round hinge plate, bolted across the joint.
    a, b = cuts[0][0], cuts[0][1]
    if k.fine:
        ledge = k.facet(a, b, (b[0], 199, b[2]), (a[0], 199, a[2]), (0.4, 0, 1), s)
        half = [(0.36, 0.0), (0.64, 0.0), (0.60, 0.55), (0.55, 0.78), (0.45, 0.78), (0.40, 0.55)]
        k.patch("Ink", ledge, half, 1, 4.2, 0.006)
        k.stud("Brass", ledge, 0.5, 0.36, 3, 5.2, 3)
    for t in (0.2, 0.8):
        x, _, z = mix(a, b, t)
        k.bar("Ink", (x, 190.5, z - 1.4), (x, 197, z - 1.6), 1.8, 1.4, 0.01, s)
    k.bar("Titanium", (12, 200, 25), (12, 201, 9.5), 1.2, 5, 0.012, s)
    k.bar("Titanium", (12.6, 214, 23), (12, 214, 9.5), 1.0, 4, 0.012, s)

    k.group = "19 thruster port" if s > 0 else "20 thruster starboard"
    c = (s * TUBE, 0, AXIS)
    k.turn(
        "Titanium",
        c,
        [(186, 5.2), (190, 6.0), (204, 6.2), (218, 6.2), (218, 5), (186, 4)],
        count=32,
        loop=True,
    )
    k.disc("Ink", (c[0], 216.5, AXIS), 5.4, 2, count=32)
    for y, finish, r in (
        (191.4, "Ochre", 6.9),
        (198.6, "Ink", 6.35),
        (205, "Titanium", 6.6),
        (211.6, "Ink", 6.35),
    ):
        if k.fine or finish != "Ink":
            k.hoop(finish, (c[0], y, AXIS), r, 5.6, 0.7 if finish == "Ink" else 2.2, count=32, bevel=0.01)
    if k.fine:
        for i, (dx, dz) in enumerate(((6.3, 0), (-6.3, 0), (4.4, -4.4), (-4.4, -4.4))):
            k.bar(
                "Titanium" if i % 2 else "Brass",
                (c[0] + dx, 193, AXIS + dz),
                (c[0] + dx, 217, AXIS + dz),
                0.8,
                0.9,
            )
        k.block("Ink", (c[0], 202, AXIS - 6.2), (3.4, 5, 1))
        k.block("Titanium", (c[0], 209, AXIS - 6.2), (2.6, 4, 1.2))
    k.burner((c[0], 227, AXIS), BELL, 1.6, 3)


def service(k):
    k.group = "21 fittings"
    if not k.fine:
        return
    for s in (-1, 1):
        # Fuel and hydraulic runs under the neck, and a lamp on each tail flank.
        for x, z, finish in ((11.4, -2.6, "Brass"), (9.8, -3.6, "Titanium")):
            k.pipe(finish, [(x + 2, 100, z - 2.4), (x, 126, z + 1.2), (x - 0.4, 150, z + 2.6)], 0.8, s=s)
        k.block("Ink", (s * 10.6, 118, -3.4), (4.4, 2.2, 2.2))
        k.block("Ink", (s * 10.4, 138, -1.4), (4, 2.2, 2.2))
        for y in (60, 63, 66):
            k.disc("Ink", (s * (17.2 + (y - 60) * 0.02), y, 1.4), 0.6, 1, "x", 14)
    k.disc("Titanium", (0, 58, -17.2), 2.6, 1.4, "z", 24)
    k.disc("Ink", (0, 58, -17.9), 1.9, 1.0, "z", 24)
    k.disc("Drive", (0, 58, -18.4), 0.6, 0.5, "z", 14)


def profile(part, x, y, z):
    """Sweep the forebody into the neck and draw the stern into two narrow blades."""
    r = abs(x)
    if part in ("nose", "chin scoop", "cockpit", "fuselage", "fittings"):
        # Carry the glazing and crew aft as one unit. Ease back to the old
        # station spacing at the tail bridge, leaving the gun datum fixed.
        advance = station(
            y, (-6.4, 0.72), (-5.91, 0.945), (-5.08, 0.945), (-3.65, 0.58), (-2.14, 0.34), (0.75, 0), (2.2, 0)
        )
        if part == "nose":
            advance += station(r, (0.3, 0), (0.46, -0.35 if x > 0 else -0.04))
        y += advance
        if part == "nose":
            x *= station(y, (-5.25, 1), (-4.76, 1.31), (-4.1, 1.16))
        elif part == "cockpit":
            z += station(z, (0.43, 0), (0.62, 0.155))
        elif part == "fuselage":
            x *= station(y, (-4.22, 1.12), (-3.25, 1.11), (-2.7, 1))
        elif part == "fittings" and y < -2.7:
            z += 0.1
        if part in ("fuselage", "fittings"):
            crown = station(
                y, (-4.2, 0), (-3.6, -0.07), (-1.8, -0.31), (-0.8, -0.12), (1.5, -0.2), (2.25, -0.04)
            )
            keel = station(y, (-4.2, 0), (-3.1, -0.15), (-1.85, -0.45), (0.75, -0.44), (2.2, -0.04))
            z += keel + (crown - keel) * station(z, (-0.1, 0), (1.1, 1))
    elif part.startswith("cowl"):
        y += station(y, (-3.65, 0.55), (-2, 0.37), (0.8, 0.1))
        z -= station(z, (0.1, 0), (1.6, 0.135))
    elif part.startswith("wing"):
        # Rotate the leading edge farther aft than the flaps.
        sweep = station(r, (2.3, 0.85), (3.25, 0.8), (4.2, 0.43), (5, 0.3))
        y += station(y, (-1.45, sweep), (0.3, 0.23))
        z += station(r, (2.3, 0.04), (3.2, 0.11), (4.15, 0.18), (4.5, 0)) * station(z, (0, 1), (0.6, 0))
        z -= station(r, (2.8, 0), (3.25, 0.06), (4.15, 0)) * station(z, (0.3, 0), (0.8, 1))
    elif part.startswith("rocket box"):
        y += station(y, (-1.4, 0.42), (1, 0.24))
        z += station(y, (0, -0.04), (0.67, 0.19), (1.25, 0)) * station(z, (-0.8, 1), (-0.3, 0))
    elif part.startswith("belly pod"):
        x *= station(z, (-0.56, 0.935), (-0.32, 1.016))
        z -= station(z, (-1.2, 0.18), (0, 0))
        y += station(y, (-4.5, 0.38), (-2.1, 0.66))
    elif part == "chin cannon":
        y += station(y, (-6.4, 0), (-6.16, 0.43), (-5.3, 0.5), (-4.3, 0.63))
        z += station(y, (-7.24, 0), (-6.55, 0.05), (-5.85, 0.05), (-5.6, 0))
    elif part == "tail bridge":
        y -= station(y, (3, 0), (4.74, 0.35))
    elif part.startswith("tail "):
        width = station(y, (2.9, 1), (3.25, 1.02), (4.55, 0.94))
        x *= width if x > 0 else station(y, (2.35, 1), (3, 0.71), (4.6, 0.85))
        z -= station(z, (0, 0.065), (1, 0))
    elif part.startswith("blade"):
        x *= station(y, (4.8, 1), (5.27, 1), (5.9, 0.79), (7.2, 0.95))
    elif part.startswith("thruster"):
        # Reduce the collars inboard without disturbing the burner axes.
        axis = TUBE * METRE
        x = (1 if x > 0 else -1) * (axis + (r - axis) * station(y, (5.7, 1), (6.1, 0.88)))
        z = AXIS * METRE + (z - AXIS * METRE) * station(y, (5.4, 1), (5.85, 0.74))
    return x, y, z


def build(fine):
    k = Deck(fine, SCALE, 115, 0, patina=0.13)
    nose(k)
    canopy(k)
    fuselage(k)
    chin_gun(k)
    tail(k)
    for sign in (-1, 1):
        cowl(k, sign)
        wing(k, sign)
        belly_pod(k, sign)
        flank(k, sign)
    service(k)
    fair(k, profile)
    return k
