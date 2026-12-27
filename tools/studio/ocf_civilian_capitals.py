"""Original civilian lofts from orthographic measurements of seven OCF assemblies.

python -m tools.studio.ocf_civilian_capitals [ship ...]   rebuild studies
python -m tools.studio.ocf_civilian_capitals --compare     private inspection plate

Stations run aft to bow in probe space, one unit to a metre. Only overall limits
and equipment envelopes are read at build time. Retail surfaces stay local.
"""

from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import ocf_probe as probe
from tools.studio.ocf_bora_fleet import pack  # noqa: F401  Shared SHP1 path for the tests.
from tools.studio.ocf_civilian_kit import (
    BLUE,
    DARK,
    DRIVE,
    GEM,
    GLASS,
    GOLD,
    IRON,
    LAMP,
    LIGHT,
    RED,
    RUST,
    Slip,
    dress,
    flat,
    run,
)

ROOT = Path(__file__).resolve().parents[2]
FLEET = {
    "haven": ("MEDFRIG.DES", "MEDFRIG.OCF"),
    "science_vessel": ("SCIVESS.DES", "SCIVESS.OCF"),
    "luxury_liner": ("LUXLINEF.DES", "LUXLINER.OCF"),
    "light_freighter": ("LTEFRGTF.DES", "LTEFRGHT.OCF"),
    "heavy_freighter": ("HVYFRTR.DES", "HVYFRTR.OCF"),
    "tycho_brahe": ("TYCHO.DES", "TYCHO.OCF"),
    "deliverance": ("DELIVER.DES", "DELIVER.OCF"),
}
PRIVATE = ROOT / ".local/starbase-review"
SHEET = PRIVATE / "wave21d_civilian_capitals_compare.png"


def folder(key):
    return ROOT / "assets/studies" / key / "r01"


def reference(entries, key, textured=False):
    des, ocf = FLEET[key]
    actual = dict(probe.config(entries[des])["MAIN"])["OCF_FILE"][0].upper()
    if actual != ocf:
        raise ValueError(f"{des} references {actual}, expected {ocf}")
    return probe.assemble(entries, actual, textured)


# Medical frigate -----------------------------------------------------------


def haven(k):
    reactor = k.skin(
        "Reactor block",
        [
            (-275, flat(25, 26, -20)),
            (-263, flat(25, 35, -29)),
            (-240, flat(25, 35, -45)),
            (-175, flat(25, 35, -45)),
        ],
        LIGHT,
    )
    k.skin("Reactor coupling", run(-176, -159, flat(15, 25, -33)), DARK)
    for z0, z1 in ((-262, -244), (-233, -214), (-206, -186)):
        for u in (0.12, 0.42, 0.72):
            k.mark(reactor, -1, z0, z1, u, (u + 0.2, u + 0.09), DARK)
    for i in range(5):
        k.mark(reactor, 0, -270 + i, -249, 0.3 + 0.09 * i, 0.33 + 0.09 * i, RED)
    k.mark(reactor, 0, -258, -254, 0.03, 0.12, BLUE)
    for s in (-1, 1):
        k.group = "Reactor frames"
        k.box(DARK, (s * 29, 5, -239.5), (12, 60, 5))
        cheek = k.skin(
            "Reactor cheeks",
            run(-237, -175, [(24, 21), (30, 15), (30, -20), (24, -26)]),
            IRON,
            s,
        )
        k.mark(cheek, 1, -229, -184, 0.08, 0.36, DARK)
        k.mark(cheek, 1, -229, -180, 0.5, 0.72, RED)
        k.mark(cheek, 1, -225, -184, 0.57, 0.65, DARK, 2.6)
        k.ports(cheek, 1, -226, -186, 0.22, 8, tall=0.05)
    for y in (13.6, -8.2):
        k.bell(0, y, -292.6, 8.2, 18, RUST)
    k.bell(0, -34, -278, 8, 20, RUST)
    k.skin("Lower thrust housing", [(-268, flat(9, -20, -39)), (-246, flat(9, -30, -42))], DARK)

    def ward(high, low):
        return [(35, high), (35, 0), (30, -0.4), (30, -9.6), (35, -10), (35, low)]

    bay = k.skin(
        "Hospital bay",
        [(-160, ward(35, -45)), (-145, ward(50, -60)), (-75, ward(50, -60)), (-60, ward(35, -45))],
        LIGHT,
    )
    k.mark(bay, 2, -159, -61, 0.08, 0.92, RED)
    k.ports(bay, 2, -156, -64, 0.5, 22, tall=0.22)
    for z in (-137, -127, -112, -102, -88):
        for edge in (0, 4):
            k.mark(bay, edge, z, z + 3.4, 0.03, 0.97, IRON)
    k.skin(
        "Ward dome",
        [
            (-144, [(14, 53), (25, 47)]),
            (-131, [(14, 65), (25, 47)]),
            (-122, [(14, 70), (25, 47)]),
            (-111, [(14, 70), (25, 47)]),
            (-104, [(15, 64), (25, 47)]),
            (-90, [(10, 53), (21, 47)]),
        ],
        LIGHT,
    )
    arch = k.skin(
        "Ward arch",
        [
            (-141, flat(10, 52, 46)),
            (-133, flat(10, 70, 46)),
            (-123, flat(10, 75, 46)),
            (-113, flat(10, 75, 46)),
            (-102, flat(10, 70, 46)),
            (-97, flat(8, 61, 46)),
            (-76, flat(5, 54, 46)),
        ],
        IRON,
    )
    k.ports(arch, -1, -139, -101, 0.5, 11, DARK, 0.62, 0.5)
    k.mark(bay, -1, -83, -76, 0.38, 0.62, RED)
    k.skin(
        "Ward airlock",
        [
            (-130, flat(10, -56, -61)),
            (-125, flat(6, -56, -70)),
            (-95, flat(6, -56, -75)),
            (-90, flat(9, -56, -61)),
        ],
        DARK,
    )

    aft = k.skin("Aft wards", run(-60, -10, [(35, 35), (70, 5), (70, -15), (35, -45)]), LIGHT, caps=True)
    fore = k.skin("Mid wards", run(20, 70, [(35, 35), (65, 15), (70, 5), (70, -15), (35, -45)]), LIGHT, caps=True)
    head = k.skin(
        "Forward wards",
        [
            (100, [(35, 35), (52, 20.5), (70, 5), (70, -15), (35, -45)]),
            (200, [(35, 35), (52, 20.5), (70, 5), (70, -15), (35, -45)]),
            (201, [(35, 35), (35.4, 5.4), (69.4, 5), (69.4, -15.2), (35, -45)]),
            (250, [(34.8, 30), (35.2, 5.4), (36.2, 5), (36.2, -25), (34, -30)]),
            (275, [(14, 13.5), (14.6, 5.4), (15, 5), (15, -13), (14, -15.4)]),
        ],
        LIGHT,
        caps=True,
    )
    k.skin("Nose lamp", [(272, flat(14, 14, 0)), (280, flat(11, 10, 0.5))], LIGHT)
    k.group = "Bow glazing"
    k.box(GLASS, (0, 8, 280), (17, 3, 1.4))
    k.box(LAMP, (0, 3.4, 280), (14, 2, 1.3))
    k.box(RED, (0, -7, 275), (22, 8, 1.8))
    for shell, edge, z0, z1 in (
        (aft, 1, -60, -10),
        (fore, 2, 20, 34),
        (fore, 2, 56, 70),
        (head, 2, 100, 268),
    ):
        inner = min(z1 - 3, 246)
        k.mark(shell, edge, z0, z1, 0.02, 0.98, RED)
        k.mark(shell, edge, z0 + 3, inner, 0.38, 0.62, DARK, 2.5)
        k.ports(shell, edge, z0 + 4, inner - 1, 0.5, round((inner - z0) / 6), tall=0.09, lift=3)
    for z in (-52, -30, 112, 164):
        shell, edge = (aft, 1) if z < 0 else (head, 2)
        for u in (0.16, 0.84):
            k.mark(shell, edge, z, z + 14, u - 0.07, u + 0.07, GOLD, 2.6)
    for z0, z1 in ((-60, -44), (-26, -10)):
        k.mark(aft, 0, z0, z1, (0.02, 0.2), 0.98, IRON)
        k.mark(aft, 2, z0, z1, 0.02, (0.98, 0.8), IRON)
    for z0, z1 in ((100, 116), (142, 160), (180, 199)):
        for edge in (0, 1, 3):
            k.mark(head, edge, z0, z1, (0.01, 0.1), (0.99, 0.9), IRON)
    for edge in (0, 3):
        k.mark(fore, edge, 33, 57, (0.05, 0.12), (0.95, 0.88), RED)
    k.mark(fore, 2, 35, 55, (0.03, 0.2), (0.97, 0.8), RED, 2.6)
    k.mark(head, -1, 222, 258, (0.15, 0.32), (0.85, 0.68), RED)
    k.mark(head, 4, 206, 246, (0.12, 0.3), (0.88, 0.7), RED)

    def waist(high, brow, low, foot):
        return [(brow, high), (30, 15), (50, 5), (50, -15), (35, -25), (35, -45), (foot, low)]

    core = k.skin(
        "Central spine",
        [
            (-10, waist(35, 29.9, -46.5, 33)),
            (-5, waist(45, 29.8, -55, 29)),
            (0, waist(45, 29.6, -65, 21)),
            (20, waist(45, 29, -65, 21)),
            (45, waist(45, 22, -79.5, 11)),
            (100, waist(45, 20, -80, 10.5)),
            (115, waist(42, 20, -47, 30)),
            (119, waist(36, 20, -46, 31)),
        ],
        LIGHT,
    )
    for z0, z1 in ((-9, 18), (72, 99)):
        k.mark(core, 2, z0, z1, 0.04, 0.96, RED)
        k.mark(core, 2, z0 + 2, z1 - 2, 0.38, 0.62, DARK, 2.5)
        k.ports(core, 2, z0 + 3, z1 - 3, 0.5, 5, tall=0.1, lift=3)
    for i in range(4):
        k.mark(core, -1, 66 + i * 7, 68.4 + i * 7, 0.08, 0.92, IRON)
    k.skin(
        "Operating theatre",
        [
            (5, [(10, 47), (20, 44)]),
            (15, [(10, 62.2), (19, 44)]),
            (35, [(10, 62.2), (19, 44)]),
            (45, [(9, 47), (19, 44)]),
        ],
        LIGHT,
    )
    k.skin("Aft clinic", [(-5, [(6, 46), (10, 44)]), (0, [(6, 53), (10, 44)]), (12, [(6, 53), (10, 44)])], IRON)
    k.skin("Forward clinic", [(38, [(6, 53), (10, 44)]), (65, [(6, 53), (10, 44)]), (70, [(6, 45.6), (10, 44)])], IRON)
    k.group = "Theatre glazing"
    for s in (-1, 1):
        k.box(GLASS, (s * 15.6, 52, 25), (3, 5, 16))
        k.box(BLUE, (s * 17, 49, 25), (3, 1.4, 20))
    ridge = k.skin(
        "Bridge deck",
        [
            (150, [(14, 36), (20, 33)]),
            (195, [(15, 45), (20, 33)]),
            (205, [(14, 45), (19, 33)]),
            (213, [(11, 36), (15, 33)]),
        ],
        LIGHT,
    )
    k.ports(ridge, 0, 158, 203, 0.4, 7, RED, 0.6, 0.35)
    crest = k.skin(
        "Bridge crest",
        [
            (152, flat(5, 40, 33)),
            (160, flat(5, 45, 33)),
            (194, flat(5, 55, 33)),
            (212, flat(5.5, 55, 33)),
            (216, flat(5.5, 45, 33)),
            (225, flat(5, 34.6, 33)),
        ],
        LIGHT,
    )
    k.mark(crest, -1, 162, 192, 0.2, 0.8, IRON)
    k.group = "Bridge glazing"
    k.box(GLASS, (0, 50, 213.8), (8, 6, 3))
    k.box(LAMP, (0, 47, 214.5), (6, 1, 3))
    k.box(LIGHT, (0, 21, 264), (20, 6, 11))
    # The rescue sled hangs from raked struts so the bay behind them reads as open.
    k.skin("Sled pylon", run(130, 200, [(15, -44), (14, -50)]), IRON)
    for z in (118, 139, 160, 181):
        for s in (-1, 1):
            k.slab(
                "Sled struts",
                [
                    [(s * x, y, z + a) for x, a in ((8, rake), (13, rake), (13, rake + 8), (8, rake + 8))]
                    for y, rake in ((-61, 1), (-49, 14))
                ],
                IRON,
            )
    sled = k.skin(
        "Rescue sled",
        [
            (100, [(20, -76), (35, -71), (54, -70), (61, -80)]),
            (115, [(30, -61), (36, -65), (55, -70), (61, -80)]),
            (210, [(30, -61), (36, -65), (55, -70), (61, -80)]),
            (220, [(30, -61), (36, -65), (50, -72), (61, -80)]),
            (235, [(26, -68), (33, -71), (44, -76), (60, -80)]),
            (252, [(6, -75), (12, -76), (18, -77.5), (27, -80)]),
            (290, [(3, -77.4), (4.6, -78), (6, -79), (8, -80)]),
        ],
        LIGHT,
    )
    for z in range(124, 206, 14):
        k.mark(sled, 1, z, z + 7, (0.3, 0.4), (0.8, 0.7), RED)
    k.mark(sled, 2, 104, 230, 0.05, 0.95, IRON)
    k.mark(sled, -1, 116, 219, 0.18, 0.35, DARK)
    k.mark(sled, -1, 116, 219, 0.65, 0.82, DARK)
    for z in (256, 265, 274):
        k.mark(sled, -1, z, z + 5, 0.05, 0.95, RED)


# Science vessel ------------------------------------------------------------


def science(k):
    deck = k.skin(
        "Engineering deck",
        [
            (-205, [(61, 5), (61, -10), (30, -17.6), (6, -19)]),
            (-107, [(61, 5), (61, -10), (50, -18), (15, -27.4)]),
            (-28, [(61, 5), (61, -10), (42, -25), (12, -33)]),
        ],
        IRON,
    )
    k.mark(deck, 0, -203, -34, 0.18, 0.88, BLUE)
    k.mark(deck, 0, -45, -31, 0.3, 0.75, GOLD, 2.6)
    k.ports(deck, 0, -196, -52, 0.06, 26, tall=0.07)
    for u in (0.04, 0.96):
        k.ports(deck, -1, -198, -36, u, 9, DARK, 0.05, 0.7)
    keel = k.skin("Ventral keel", [(-199, flat(5, -17, -48.6)), (-30, flat(11, -29, -33.6))], IRON)
    k.mark(keel, 0, -194, -50, (0.35, 0.3), 0.95, BLUE)
    k.duct(
        [(-21, 1), (21, 1), (25, -3), (25, -10), (21, -14), (-21, -14), (-25, -10), (-25, -3)], -211.6, -200
    )
    side = ((38, 1.5), (53, 1.5), (56, -2), (56, -8), (52, -9.5), (38, -12.5), (35, -9), (35, -2))
    for s in (-1, 1):
        k.duct([(s * x, y) for x, y in side], -211.6, -200)
        k.spire(s * 46.5, 5, 43, -192, 2.6, 12, 0.83, deep=4.5)
        for z in (-182, -120, -60):
            k.group = "Deck stores"
            k.box(IRON, (s * 54, 7, z), (7, 5, 17))
            k.box(LIGHT, (s * 54, 10, z), (5, 1.6, 12))
    for z in (-144.5, -74):
        k.group = "Science domes"
        for paint, profile in (
            (DARK, [(4, 42), (20, 40)]),
            (BLUE, [(19.6, 47), (25, 48.4), (31.8, 48)]),
            (IRON, [(31, 45.5), (34, 43.5)]),
            (LIGHT, [(33.4, 43), (40, 37.5), (48, 28)]),
            (IRON, [(47.4, 27.6), (51.6, 15), (54, 5)]),
        ):
            k.lathe(paint, (0, 0, z), "y", profile, 36, loop=False)
        if not k.fine:
            continue
        for y, r in ((36.6, 41.2), (44.4, 33)):
            k.ring(IRON, (0, y, z), r, r - 2.4, 0.9, "y", count=36)
        for i in range(20):

            def rib(paint, turn, low, high, width, height):
                a = (i + turn) * np.pi / 10
                ends = [(np.cos(a) * r, y, z + np.sin(a) * r) for r, y in (low, high)]
                k.beam(paint, *ends, width, height)

            k.group = "Dome ribs"
            rib(IRON, 0, (43.6, 32.6), (28, 48.4), 1.5, 1.2)
            rib(DARK, 0, (27.8, 47.8), (15.4, 51.8), 1.1, 1)
            k.group = "Dome glazing"
            rib(LAMP, 0.5, (41.2, 11), (40.9, 14), 6, 1.4)
            rib(GLASS, 0.5, (39.2, 38), (34, 43.4), 5, 1)
    k.skin(
        "Observatory spine",
        [(-184, flat(6.6, 45, 28)), (-155, flat(7, 59, 36)), (-60, flat(7, 59, 36)), (-30, flat(7, 43, 28))],
        IRON,
    )
    k.group = "Dome lock"
    k.box(BLUE, (0, 26, -30), (24, 12.4, 11))
    k.spire(0, 58, 88.5, -141, 2.2, deep=3.4)
    k.spire(0, 58, 82, -119, 1.8, deep=2.8)
    k.box(LIGHT, (0, 74.7, -129), (3.4, 2.4, 25))
    for s in (-1, 1):
        k.slab(
            "Telemetry frame",
            [
                [(x, low, a), (x, 76, a), (x, 76, b), (x, low, b)]
                for x, low, a, b in ((0, 74, -138, -128), (s * 15.4, 75, -131, -127))
            ],
            LIGHT,
        )
    neck = k.skin(
        "Laboratory neck",
        [
            (-28, [(41.5, 5), (41.5, -25), (12, -33)]),
            (-12, [(41.5, 5), (41.5, -34), (30, -35.4)]),
            (70, [(41.5, 5), (41.5, -53.4), (34, -54.6)]),
        ],
        IRON,
    )
    k.mark(neck, 0, -27, 69, 0.02, 0.97, BLUE)
    k.mark(neck, 0, -3, 69, (0.3, 0.24), (0.52, 0.86), LIGHT, 2.5)
    k.mark(neck, 0, -3, 69, (0.56, 0.62), (0.68, 0.9), GOLD, 2.8)
    k.ports(neck, 0, 8, 66, 0.4, 7, DARK, 0.06)
    stack = k.skin("Sample louvres", run(-23, 67, [(13, 48), (37.4, 16.5), (37.4, 4)]), IRON)
    for z in range(-18, 66, 8):
        k.mark(stack, 0, z, z + 3, 0.05, 0.9, DARK if z % 16 else LIGHT)
    k.ports(stack, 1, -20, 64, 0.5, 17, tall=0.24)
    k.mark(stack, -1, -20, 64, 0.35, 0.65, DARK)
    k.skin(
        "Survey keel",
        [
            (0, flat(30, -34, -38)),
            (45, [(30, -44), (24, -70)]),
            (53, [(30, -46), (24, -70)]),
            (57, [(30, -47), (29.6, -52)]),
        ],
        BLUE,
    )
    k.group = "Towed array"
    for s in (-1, 1):
        k.beam(IRON, (s * 19, -69, 49), (s * 19, -80, 49.5), 6, 3)
    k.slab(
        "Towed array",
        [[(x, -76.6, 45), (x, -80, 45), (x, -86, 61), (x, -85, 61)] for x in (-38.5, 38.5)],
        LIGHT,
    )

    def prow(high, brow, shoulder, low, chine):
        return [(20, high), (23, brow), (41.4, shoulder), (41.5, low), (chine, -61.4 if chine < 40 else -54)]

    head = k.skin(
        "Survey head",
        [
            (69, prow(24.6, 24.4, 24, -53, 41)),
            (75.5, prow(31, 30.6, 24, -53, 33)),
            (81, prow(38, 34, 23.6, -53, 33)),
            (188, prow(38, 34, 21, -53, 33)),
            (190.5, prow(34, 33.6, 21, -53, 33)),
            (204, prow(20.6, 20.4, 20, -53, 33)),
            (210, prow(7, 6.9, 6.8, -53, 40.8)),
        ],
        IRON,
    )
    k.mark(head, 2, 74, 205, 0.18, 0.86, BLUE)
    k.mark(head, 2, 72, 192, (0.22, 0.34), 0.8, LIGHT, 2.5)
    k.mark(head, 2, 72, 118, (0.55, 0.79), 0.82, GOLD, 2.8)
    for z in (108, 130, 152, 174):
        k.mark(head, 1, z, z + 14, 0.12, 0.92, BLUE)
        k.mark(head, 2, z + 5, z + 7, 0.0, 0.5, DARK, 3)
    k.mark(head, 1, 84, 101, 0.1, 0.9, LAMP)
    for u, n in ((0.1, 11), (0.42, 9), (0.6, 7), (0.92, 11)):
        k.ports(head, 2, 100, 206, u, n, DARK, 0.035, 0.45, 3)
        k.ports(head, 2, 104, 198, u + 0.05, n, LAMP, 0.018, 0.3, 3)
    k.mark(head, -1, 86, 184, 0.3, 0.7, DARK)
    k.group = "Bow instruments"
    k.box(DARK, (0, -22, 210), (26, 58, 3))
    for i in range(7):
        k.box(IRON if i % 2 else LIGHT, (0, -46 + i * 8, 211), (22, 3, 3))
    for s in (-1, 1):
        k.box(LIGHT, (s * 29, -24, 210), (9, 46, 2.4))
        k.box(GLASS, (s * 29, -10, 211), (6, 9, 2.4))
        k.box(LAMP, (s * 29, -36, 211), (2, 12, 2.4))
    k.slab(
        "Pilot house",
        [
            [(12.4, 7, 208), (33, 7, 208), (31, 21, 203), (15, 21, 203)],
            [(17, 13, 214.9), (29, 13, 214.9), (30, 21.8, 211), (16, 21.8, 211)],
        ],
        LIGHT,
    )

    def probe_mast(paint, *levels):
        k.slab(
            "Belly probes",
            [[(x0, y, a), (x1, y, a), (x1, y, b), (x0, y, b)] for y, x0, x1, a, b in levels],
            paint,
        )

    probe_mast(IRON, (-60, -7.6, 7.6, 157, 185), (-75, -4, 4, 157, 171))
    probe_mast(LIGHT, (-74, -2, 2, 159.6, 166), (-98, -1.4, 1.4, 160, 163), (-108, -0.2, 0.2, 160.6, 161))
    k.box(LIGHT, (0, -99, 161.5), (32, 1.6, 2.4))
    probe_mast(IRON, (-60, -17, 17, 123, 142), (-76.4, -9, 9, 119, 127))
    probe_mast(LIGHT, (-76, 1, 7.4, 121, 125.4), (-97, 2, 6, 114.6, 117), (-118.1, 3.8, 4.2, 108, 108.4))


# Nebula Tours liner --------------------------------------------------------


def liner(k):
    crown = [(20, 34), (33, 31), (55, -5), (55, -32), (20, -34)]
    upper = k.skin(
        "Promenade hull",
        [(-224, crown), (160, crown), (168.6, [(20, 34), (32.6, 31), (33.6, 28), (33, 16), (20, 14)])],
        LIGHT,
    )
    k.mark(upper, -1, -223, 166, 0.01, 0.99, DARK)
    for z in range(-224, 160, 64):
        k.mark(upper, 2, z + 1, z + 63, 0.02, 0.33, GOLD)
        k.mark(upper, 2, z + 4, z + 60, 0.42, 0.97, IRON)
        k.mark(upper, 2, z + 14, z + 50, 0.05, 0.3, DARK, 2.5)
        for u in (0.12, 0.23):
            k.ports(upper, 2, z + 16, z + 48, u, 10, LAMP, 0.06, 0.6, 3)
        k.ports(upper, 2, z + 8, z + 56, 0.56, 4, BLUE, 0.2, 0.62)
        k.ports(upper, 2, z + 12, z + 60, 0.8, 9, DARK, 0.2, 0.5)
        k.ports(upper, 2, z + 10, z + 54, 0.69, 12, LAMP, 0.035, 0.5, 3)
        k.mark(upper, 1, z + 0.5, z + 2, 0.02, 0.98, BLUE)
        k.ports(upper, 1, z + 6, z + 60, 0.93, 14, LAMP, 0.03, 0.5)
    veranda = k.skin(
        "Stern veranda",
        [
            (-312.8, [(20, 33.8), (23, 33), (30.4, 23), (30, 22.6), (20, 23.6)]),
            (-224, [(20, 34), (33, 31), (55, -5), (54, -5.4), (20, -2)]),
        ],
        LIGHT,
    )
    k.mark(veranda, -1, -308, -262, 0.08, 0.92, BLUE)
    k.mark(veranda, 1, -311, -306, 0.02, 0.98, GOLD)
    k.ports(veranda, 1, -296, -230, 0.8, 16, LAMP, 0.05)
    k.mark(veranda, -1, -250, -228, 0.2, 0.8, IRON)

    # The gold lower hull is an inverted, blunted pyramid in section.
    lower = k.skin(
        "Gilded pyramid", run(-225, 160, [(20, -34.4), (55, -36.6), (29, -95), (14, -103)]), GOLD
    )
    for z in range(-224, 160, 64):
        for j in range(3):
            k.mark(lower, 1, z + 2 + j * 2.6, z + 3.3 + j * 2.6, 0.03, 0.88, IRON)
        for u in (0.17, 0.33, 0.48):
            k.mark(lower, 1, z + 15, z + 60, u - 0.045, u + 0.045, DARK, 2.3)
            k.ports(lower, 1, z + 16, z + 59, u, 13, LAMP, 0.05, 0.56, 2.9)
        for i, u in enumerate((0.59, 0.68, 0.77)):
            k.mark(lower, 1, z + 18 + 6 * i, z + 56 - 6 * i, u, u + 0.085, IRON)
            k.ports(lower, 1, z + 20 + 6 * i, z + 54 - 6 * i, u + 0.045, 10 - 3 * i, LAMP, 0.035, 0.5, 2.9)
        k.ports(lower, 2, z + 10, z + 58, 0.5, 12, LAMP, 0.09, 0.4)
    k.skin("Stern canopy", run(-255, -224, [(20, -34.2), (54, -36.6), (52, -41), (20, -40)]), GOLD)
    k.skin("Stern floor", run(-278, -224, flat(26, -95.6, -103)), GOLD)
    for s in (-1, 1):
        k.skin(
            "Stern cowl",
            [
                (-278, [(51.4, -72), (39, -95), (25, -103), (24, -97), (34, -94), (44, -72.6)]),
                (-254, [(55, -36.6), (36, -95), (20, -103), (20, -97), (31, -93), (46, -40)]),
                (-224, [(55, -36.6), (29, -95), (14, -103), (14, -97), (24, -93), (46, -40)]),
            ],
            LIGHT,
            s,
        )
        k.duct([(s * x, y) for x, y in ((5, -52), (30, -52), (32, -58), (27, -79), (5, -79))], -240, -224.6, IRON)
        k.group = "Launch platform"
        k.box(DARK, (s * 34, -17, -226), (24, 28, 4))
        k.box(LAMP, (s * 34, -9, -228), (17, 1.6, 1.6))
        k.box(BLUE, (s * 34, -22, -228), (14, 9, 1.6))
    bow = k.skin(
        "Gilded forefoot",
        [
            (159.6, [(31, -33.6), (30.4, -40), (14, -100), (13, -103)]),
            (169, [(29.6, -33.6), (29, -40), (15.6, -93), (15, -95.4)]),
            (182, [(27.4, -33.6), (27, -39), (19.4, -68), (19, -70)]),
            (197, [(25, -33.6), (24.8, -38), (24.2, -39), (24, -39.6)]),
        ],
        GOLD,
    )
    for u in (0.2, 0.4, 0.6):
        k.ports(bow, 1, 161, 178, u, 5, LAMP, 0.06)
    prow = k.skin(
        "Bridge head",
        [
            (160, [(22, 17), (30, 16), (33, 8), (37, -24), (37, -34)]),
            (168, [(22, 34), (29, 21), (32, 8), (36.6, -24), (36.6, -34)]),
            (197, [(20, 33.6), (26, 21), (29, 8), (34, -24), (34, -34)]),
            (221, [(20.6, 27), (24, 21), (27, 8), (31.6, -24), (31.4, -34)]),
            (222.4, [(20.6, 26.4), (24, 21), (27, 8), (31.4, -23), (31, -24)]),
            (232, [(21, 24), (23, 20), (26, 8), (29.4, -13), (29, -23.6)]),
            (239.6, [(22, 21.4), (22.4, 20), (25, 9.6), (25, 9), (24, 8.4)]),
        ],
        IRON,
    )
    k.mark(prow, 2, 170, 228, (0.02, 0.35), (0.3, 0.42), GOLD)
    for u in (0.55, 0.72, 0.88):
        k.ports(prow, 2, 172, 226, u, 12, LAMP, 0.045, 0.5)
    for u in (0.3, 0.7):
        k.ports(prow, 1, 172, 226, u, 12, LAMP, 0.09, 0.5)
    k.ports(prow, 3, 164, 218, 0.5, 6, DARK, 0.6, 0.7)
    k.group = "Panoramic bridge"
    for y in (14, 5, -4):
        k.box(DARK, (0, y, 232 + y * 0.35), (43, 6, 6))
        k.box(GLASS if y > 10 else BLUE, (0, y, 235.4 + y * 0.35), (38, 3, 1))
    k.box(LAMP, (0, 17.4, 238.4), (34, 1, 2))
    k.skin(
        "Captain's cabin",
        [(170, flat(9, 35, 32)), (173, flat(9, 40.8, 32)), (178.6, flat(9, 40.8, 32)), (183, flat(12, 34.4, 32))],
        IRON,
    )
    lounge = ((-224, 34.6), (-215, 37), (-160, 54), (-143, 54), (-132, 45), (-109, 45), (-96, 34.6))
    crest = ((-223, 35), (-215, 50), (-160, 62.2), (-130, 62.2), (-119, 45), (-110, 45))
    for shift in (0, 192):
        tier = k.skin(
            "Lounge terrace",
            [(z + shift, [(16.8 if y > 40 else 19, y - 0.7), (19.2, 32)]) for z, y in lounge],
            IRON,
        )
        top = k.skin(
            "Lounge crown",
            [(z + shift, [(8 if y > 40 else 10, y), (10.4, 32)]) for z, y in crest],
            IRON,
        )
        k.ports(tier, 0, -205 + shift, -140 + shift, 0.5, 14, DARK, 0.66, 0.5)
        k.ports(top, 0, -200 + shift, -134 + shift, 0.24, 12, LAMP, 0.12, 0.4)
        k.mark(top, -1, -158 + shift, -132 + shift, 0.2, 0.8, GLASS)
        k.skin(
            "Garden keel",
            [
                (z + shift, [(14, -101), foot])
                for z, foot in ((-224, (13, -103.6)), (-201, (2.4, -119.6)), (-183, (2.4, -119.6)), (-160, (13, -103.6)))
            ],
            IRON,
        )
    for name, w, low, high in (("Forward terrace", 18, 34.4, 36.6), ("Forward gallery", 6.8, 34.6, 42.2)):
        k.skin(
            name,
            [(96, flat(w, low, 32)), (104, flat(w, high, 32)), (143, flat(w, high, 32)), (168, flat(w, low, 32))],
            IRON,
        )
    k.spire(-0.9, 33, 188.1, -192, 7, 51.6, 0.631, 34, deep=8)
    k.spire(-0.6, 33, 122, 0, 4.6, 29.2, 0.636, 19.6, deep=4.6)
    k.slab(
        "Mast pennant",
        [[(-0.6, 142, z), (11, 142, z), (0.4, 178, z), (-0.6, 178, z)] for z in (-193, -191)],
        BLUE,
    )
    k.slab(
        "Mast pennant",
        [[(-0.6, 93.6, z), (6.4, 93.6, z), (0.4, 114, z), (-0.6, 114, z)] for z in (-0.8, 0.8)],
        BLUE,
    )
    for s in (-1, 1):
        for y, z, w, h in ((70, -192, 35.6, 12), (54.6, 0, 19.6, 7)):
            k.beam(IRON, (0, y, z), (s * w, y + h, z), 1.6, 3)
    fin = k.skin(
        "Ventral sail",
        [
            (32, [(14, -101), (13.8, -103.2), (13.4, -104)]),
            (65, [(14, -101), (13.4, -108), (4.6, -137)]),
            (73, [(14, -101), (13.4, -109), (3, -146)]),
            (96, [(14, -101), (13.4, -109), (2, -156)]),
            (124, [(14, -101), (13.4, -109), (1.6, -161.6)]),
            (159.6, [(14, -101), (13.4, -109), (1.4, -168.4)]),
            (166, [(9, -136), (8.6, -138), (1.3, -169.4)]),
            (175.8, [(1.6, -167), (1.4, -168.6), (1.1, -171.4)]),
        ],
        GOLD,
    )
    k.mark(fin, 1, 90, 156, 0.62, 0.7, LAMP)
    for s in (-1, 1):
        k.slab(
            "Dive planes",
            [
                [(s * x, -133, a), (s * x, low, a), (s * x, low, b), (s * x, -133, b)]
                for x, low, a, b in ((6, -137.8, 104, 141), (64, -135, 96, 118))
            ],
            IRON,
        )
        if k.fine:
            for i in range(5):
                x = s * (16 + i * 9.6)
                k.beam(DARK, (x, -133, 106 - i * 1.5), (x, -133, 134 - i * 3.6), 1, 1)


# Light freighter -----------------------------------------------------------


def light(k):
    def bay(high, wide, low):
        return [(wide, high), (3.3, 1.1), (3.3, -3.9), (2.32, -4), (2.3, low)]

    for z in (-14.4, 0, 14.5):
        pod = k.skin(
            "Cargo pod",
            [
                (z - 7.7, bay(1.24, 3.24, -4.1)),
                (z - 6.8, bay(2.6, 2.96, -5.7)),
                (z - 4.6, bay(5.7, 2.3, -5.7)),
                (z + 4.9, bay(5.7, 2.3, -5.7)),
                (z + 7.7, bay(2.6, 2.96, -5.7)),
            ],
            IRON,
        )
        k.mark(pod, -1, z - 7.4, z + 7.5, 0.06, 0.94, GOLD)
        k.mark(pod, 1, z - 4.1, z + 4.1, 0.02, 0.98, GOLD)
        k.mark(pod, 0, z - 3.6, z + 3.6, 0.62, 0.97, GOLD)
        for a, b in ((-4.9, -3.6), (3.6, 4.9)):
            k.mark(pod, 1, z + a, z + b, 0.04, 0.33, BLUE, 2.6)
            k.mark(pod, 0, z + a, z + b, 0.55, 0.96, BLUE, 2.6)
            k.mark(pod, 1, z + a - 1.5, z + b + 1.5, 0.42, 0.72, DARK, 2.5)
        k.mark(pod, 0, z - 3.3, z + 3.3, 0.14, 0.5, LIGHT)
        k.ports(pod, 0, z - 3, z + 3, 0.3, 5, DARK, 0.2)
        k.mark(pod, 3, z - 6.4, z + 6.4, 0.2, 0.8, LIGHT)
        k.mark(pod, 4, z - 6, z + 6, 0.2, 0.8, GOLD)
        k.ports(pod, 3, z - 6, z + 6, 0.5, 9, DARK, 0.4)
        for s in (-1, 1):
            k.pipe(LIGHT, s * 3.36, -1.5, z - (9 if z > -14 else 7), z - 4, 0.22)
            k.pipe(DARK, s * 3.36, -2.1, z - (9 if z > -14 else 7), z - 4, 0.22)
    jaw = k.skin(
        "Command head",
        [
            (21.1, [(3, 1.1), (3.5, -0.4), (2.5, -1.7)]),
            (26.8, [(3.2, 2.8), (4.4, -0.4), (3.1, -1.7)]),
            (30.4, [(1.4, 5.7), (3.85, -0.8), (3.1, -1.7)]),
            (33.7, [(1.4, 5.1), (3.05, -1.4), (2.9, -1.7)]),
            (36.7, [(1.5, 4.4), (2.4, -0.7), (2.3, -0.9)]),
            (40.2, [(1.45, 0.72), (1.5, 0.4), (1.4, 0.14)]),
        ],
        IRON,
    )
    chin = k.skin(
        "Sensor chin",
        [
            (21.1, [(2.5, -1.5), (3.45, -3), (1.2, -5.2)]),
            (26.8, [(3.1, -1.5), (4.4, -3), (1.5, -5.7)]),
            (33.7, [(2.2, -2.4), (2, -3.9), (0.8, -5.2)]),
            (37.1, [(0.95, -3.4), (0.95, -3.8), (0.8, -4)]),
        ],
        LIGHT,
    )
    k.mark(jaw, -1, 31, 36.4, 0.15, 0.85, DARK)
    k.mark(jaw, -1, 36.9, 39.2, 0.14, 0.86, GLASS)
    k.mark(jaw, 0, 24, 34.5, 0.86, 0.93, GOLD)
    k.ports(jaw, 0, 30.6, 36, 0.52, 7, LAMP, 0.05)
    if not k.fine:
        k.mark(jaw, 0, 30.6, 36, 0.5, 0.54, LAMP)
    k.mark(jaw, 0, 22, 28, 0.2, 0.6, LIGHT)
    k.ports(chin, 0, 23, 32, 0.4, 6, DARK, 0.4)
    k.skin("Head equipment", [(23.8, flat(1.55, 3.9, 1)), (27, flat(1.1, 3.98, 1)), (28.4, flat(1, 3.98, 2))], IRON)
    k.slab(
        "Navigation blister",
        [
            [(-0.9, 5.2, 32.2), (0.9, 5.2, 32.2), (0.6, 4.7, 35), (-0.6, 4.7, 35)],
            [(-0.3, 6.1, 33), (0.3, 6.1, 33), (0.3, 5.6, 34.4), (-0.3, 5.6, 34.4)],
        ],
        IRON,
    )
    k.skin(
        "Landing skeg",
        [(12, flat(0.9, -5.4, -6.2)), (12.8, [(0.9, -5.4), (0.5, -7.7)]), (16.8, [(1, -5.4), (0.5, -7.7)])],
        IRON,
    )
    k.skin(
        "Landing blade",
        [(13.4, flat(0.24, -7, -7.9)), (15.1, flat(0.24, -7, -9.95)), (16.8, flat(0.24, -7, -9.95))],
        IRON,
    )
    spine = k.skin(
        "Dorsal spine",
        [
            (-48.1, flat(0.55, 3.48, 3.3)),
            (-42, [(0.8, 3.9), (1.35, 2.8)]),
            (-36.6, [(1.3, 4.25), (3.3, 1)]),
            (-26, [(1.4, 5.45), (3.3, 1)]),
            (-22.4, [(2, 5.6), (3.3, 1.1)]),
            (-19.3, [(2.3, 5.7), (2.5, 4.4)]),
        ],
        IRON,
    )
    k.mark(spine, -1, -47, -19.5, 0.06, 0.94, GOLD)
    k.mark(spine, 0, -40, -23.4, 0.1, 0.42, LIGHT)
    k.ports(spine, 0, -35, -24, 0.65, 5, DARK, 0.24)
    engine = k.skin(
        "Engine block",
        [
            (-36.7, [(7.5, 1.1), (7.5, -3.9), (9, -4.9), (7.8, -6.1)]),
            (-26, [(7.5, 1.1), (7.5, -3.9), (9, -5.7), (7.8, -7.75)]),
            (-22.2, [(7.5, 1.1), (7.5, -3.9), (7.9, -6.4), (6, -8.8)]),
        ],
        IRON,
    )
    for paint, u0, u1 in ((BLUE, 0.04, 0.16), (LIGHT, 0.26, 0.5), (DARK, 0.62, 0.7), (LIGHT, 0.78, 0.86)):
        k.mark(engine, 0, -36, -23, u0, u1, paint)
    k.ports(engine, 0, -35, -24, 0.38, 7, DARK, 0.12)
    mouth = ((4.5, 0.5), (6.3, 0.5), (6.95, -0.2), (6.95, -2.6), (6.3, -3.3), (4.5, -3.3), (3.85, -2.6), (3.85, -0.2))
    # Radiator stations: span, height, half thickness, trailing and leading edges.
    root = ((7.2, -7.35, 0.65, -18, -11.4), (10.6, -7.28, 0.32, -15.3, -12.3), (11.9, -7.32, 0.16, -14.2, -13.4))
    vane = (
        (11.8, -7.32, 0.16, -14.4, -13.2),
        (12.5, -7.36, 0.34, -15.9, -11.9),
        (16.5, -7.86, 0.32, -17.5, -13.5),
        (23.8, -10, 0.05, -23.8, -19.7),
    )
    for s in (-1, 1):
        k.group = "Engine eave"
        k.box(LIGHT, (s * 5.4, 0.76, -37.4), (4.2, 0.68, 2))
        k.duct([(s * x, y) for x, y in mouth], -38.6, -36.4, LIGHT)
        for paint, stations in ((LIGHT, root), (IRON, vane)):
            k.slab(
                "Heat radiators",
                [
                    [(s * x, y + t, a), (s * x, y - t, a), (s * x, y - t, b), (s * x, y + t, b)]
                    for x, y, t, a, b in stations
                ],
                paint,
            )
        if k.fine:
            for t in np.linspace(0, 1, 9):
                x, y, z = s * (13 + 9 * t), -7.05 - 2.1 * t, -14 - 6.4 * t
                k.beam(LIGHT, (x, y, z - 1.7), (x, y, z + 1.7), 0.2, 0.12)
    tray = k.skin(
        "Keel tray",
        [
            (-22.3, [(7.5, -5), (7.7, -7.6), (5, -8.9)]),
            (-21, [(7.5, -6.5), (7.5, -8.1), (4, -9.3)]),
            (-19.6, [(7.5, -6.5), (7.5, -8.1), (2.4, -10)]),
            (-6.4, [(7.5, -6.5), (7.5, -8.1), (2.4, -10)]),
        ],
        IRON,
    )
    k.mark(tray, 1, -16, -9, 0.2, 0.8, LIGHT)
    for u in (0.06, 0.72):
        k.mark(tray, -1, -20, -7, u, u + 0.22, LIGHT)
    keel = k.skin(
        "Reactor keel",
        [(-19.6, flat(2.35, -9, -10.2)), (-17.8, [(2.4, -9.4), (1.6, -13.2)]), (-6.4, [(2.4, -9.4), (1.6, -13.2)])],
        IRON,
    )
    k.mark(keel, 0, -14.6, -9.4, 0.3, 0.8, GLASS)
    k.ports(keel, 0, -17, -7.4, 0.12, 8, LAMP, 0.08)
    k.skin("Keel saddle", run(-19, -6.5, [(1, -5.4), (2.3, -6.7)]), DARK)


# Heavy freighter -----------------------------------------------------------


def heavy(k):
    k.skin("Load spine", run(-58, 57, [(11, 7.2), (16, 2.3), (16, -2.6), (11, -7.2)]), DARK, smooth=True)

    def tray(low, foot):
        walls = [(8.6, 12.6), (13.3, 17.2), (19.9, 17.2), (11, 7.2), (16, 6), (17.4, -7.2)]
        return walls + [(10.9, -7.3), (foot, low)]

    for z in (-36.6, -0.2, 36.2):
        pod = k.skin(
            "Cargo cradle",
            [
                (z - 16, tray(-7.5, 10.6)),
                (z - 8.6, tray(-14.6, 2.2)),
                (z + 8.6, tray(-14.6, 2.2)),
                (z + 16, tray(-7.5, 10.6)),
            ],
            IRON,
        )
        for edge, lo, hi in ((2, 0.1, 0.92), (4, 0.05, 0.95)):
            k.mark(pod, edge, z - 15, z + 15, lo, hi, GOLD)
            k.mark(pod, edge, z - 14, z + 14, lo + 0.06, lo + 0.1, IRON, 2.6)
            k.mark(pod, edge, z - 13, z + 13, hi - 0.16, hi - 0.1, IRON, 2.6)
            k.ports(pod, edge, z - 14.6, z + 14.6, (lo + hi) / 2, 8, LIGHT, (hi - lo) * 0.42, 0.06, 2.7)
        k.mark(pod, 1, z - 15.6, z + 15.6, 0.05, 0.42, DARK)
        k.ports(pod, 1, z - 15.4, z + 15.4, 0.235, 15, RUST, 0.32, 0.5, 2.6)
        k.mark(pod, 1, z - 15.6, z + 15.6, 0.5, 0.96, LIGHT)
        k.ports(pod, 0, z - 14, z + 14, 0.5, 7, DARK, 0.6)
        k.group = "Deck rails"
        for s in (-1, 1):
            k.box(LIGHT, (s * 5, 12.9, z), (0.7, 0.8, 30))
            if k.fine:
                for i in range(7):
                    k.box(IRON, (s * 2.4, 12.8, z - 12.6 + i * 4.2), (4.4, 0.6, 1.4))
    for z in (-54.8, -18.4, 18, 54.4):
        for s in (-1, 1):
            for y in (-0.9, 0.9):
                k.pipe(IRON, s * 16, y, z - 2.4, z + 2.4, 0.6)
    head = k.skin(
        "Command head",
        [
            (56.5, [(2.4, 12.6), (8.5, 11), (11.8, 7.2), (11.3, 2.3), (12.6, 1.1), (15.7, -7.2), (1, -9.4)]),
            (68.5, [(3, 15.8), (7.7, 12.3), (10.4, 8), (8.4, 2.3), (11.5, 0.9), (14.2, -6.1), (4, -6.4)]),
            (85.8, [(5.5, 14.6), (7.9, 9.1), (8, 5.5), (6.1, 2.3), (9, 0.7), (9.6, -2.8), (3.5, -3)]),
            (99, [(4.9, 11.3), (4.8, 8), (4.3, 6), (3.5, 2.3), (5.2, 0.2), (5.6, -1.3), (1.5, -1.6)]),
            (100.4, [(4.2, 9.2), (4.1, 8.8), (3.8, 5.8), (3.2, 2.3), (4.8, 0.2), (5, -1.1), (1.5, -1.4)]),
            (108.2, [(2, 2.3), (2, 2), (1.9, 1.6), (1.9, 1.2), (1.9, 0.8), (1.8, 0.5), (1.5, 0.2)]),
        ],
        IRON,
    )
    k.mark(head, 2, 58, 82, (0.3, 0.55), (0.95, 0.7), GOLD)
    k.mark(head, 4, 60, 84, 0.08, 0.5, LIGHT)
    k.ports(head, 4, 61, 83, 0.3, 7, IRON, 0.36, 0.3, 2.8)
    k.ports(head, 1, 84, 98, 0.45, 7, LAMP, 0.3)
    k.mark(head, 0, 70, 84, 0.2, 0.8, LIGHT)
    k.mark(head, -1, 88, 98, 0.12, 0.88, GLASS)
    k.group = "Bridge band"
    k.box(DARK, (0, 7.6, 99.8), (7.6, 1.7, 2.2))
    for x in (-2.8, -1.4, 0, 1.4, 2.8):
        k.box(LAMP, (x, 7.6, 100.9), (1, 0.7, 0.3))
    chin = k.skin(
        "Winch chin",
        [
            (68.6, flat(3.4, -4, -6.4)),
            (70.6, [(3.4, -4), (2, -9.5)]),
            (84.2, [(3.4, -2.6), (2, -9.5)]),
            (86, flat(3.4, -2, -3.2)),
        ],
        GOLD,
    )
    k.mark(chin, 0, 71, 84, 0.45, 0.8, DARK)
    k.group = "Bow bumper"
    k.box(IRON, (0, -1.4, 102.2), (3, 1.2, 5.4))
    paddle = ((8.2, 78), (11, 71.4), (13.9, 71.4), (13.9, 84.6), (11, 84.6))
    for s in (-1, 1):
        k.group = "Range booms"
        k.beam(LIGHT, (s * 1.6, -9.5, 78), (s * 19.2, -9.5, 78), 1, 0.36)
        k.slab("Range booms", [[(s * x, y, z) for x, z in paddle] for y in (-9.7, -9.35)], LIGHT)
    tail = k.skin(
        "Stern plate",
        [
            (-108.7, [(12.4, 4.2), (12.6, 3.7)]),
            (-106.4, [(11, 7.2), (12.6, 3.5)]),
            (-90, [(11, 7.2), (13.8, 2.4)]),
            (-78, [(10.9, 7.2), (14.8, 1.6)]),
            (-57, [(10.8, 7.2), (14.8, 1.6)]),
        ],
        IRON,
    )
    k.mark(tail, 0, -88, -58, 0.05, 0.6, GOLD)
    k.ports(tail, -1, -104, -94, 0.5, 5, DARK, 0.5)
    k.skin("Aft bulkhead", run(-65, -57, [(11, 7), (14.9, 1.4), (15, -7.2), (11.6, -8)]), DARK)
    for s in (-1, 1):
        leg = k.skin(
            "Stern skids",
            [
                (-77.6, [(10.9, 7.2), (14.9, 1.5), (9.4, 1.4), (9, 1.7)]),
                (-64.8, [(10.8, 7.2), (22, -8.5), (11.3, -7.4), (9, 1.6)]),
                (-62.6, [(10.8, 7.2), (23.1, -14.6), (11.9, -14.6), (9, 1.6)]),
                (-57.3, [(10.8, 7.2), (23.1, -14.6), (11.9, -14.6), (9, 1.6)]),
            ],
            IRON,
            s,
        )
        k.mark(leg, 0, -72, -58, 0.1, 0.3, GOLD)
        k.mark(leg, 0, -64, -58, 0.5, 0.72, DARK)
        k.ports(leg, 0, -64, -58, 0.88, 3, LIGHT, 0.12)
        k.bell(s * 5.5, -3.7, -75.6, 5, 11, LIGHT, throat=0.58)
    wings = k.skin(
        "Cargo tailgate",
        [
            (-92.6, [(9.6, 7.8), (10.1, 7.9), (10.9, 7.9), (10.8, 7.2)]),
            (-90, [(9.4, 11.6), (14.4, 12.2), (16.6, 12), (10.8, 7.2)]),
            (-85.6, [(8.8, 12.6), (18.2, 18.9), (25.1, 19), (10.8, 7.2)]),
            (-57.3, [(10.5, 12.6), (18.7, 19), (25.1, 19), (10.8, 7.2)]),
        ],
        IRON,
    )
    k.mark(wings, 2, -83, -60, 0.12, 0.5, LIGHT)
    k.mark(wings, 1, -84, -58, 0.12, 0.88, DARK)
    k.ports(wings, 1, -84, -58, 0.5, 13, RUST, 0.6, 0.5, 2.6)
    if not k.fine:
        k.mark(wings, 1, -84, -58, 0.35, 0.65, RUST, 2.6)
    k.ports(wings, 0, -82, -60, 0.5, 6, DARK, 0.5)


# Tycho Brahe ---------------------------------------------------------------


def tycho(k):
    waist = [(59.5, 7), (62, 3), (54, 2.8), (54, -2.8), (62, -3)]
    mid = k.skin(
        "Research decks",
        run(
            -59,
            59,
            [(17, 48.4), (25, 43), (25.3, 21.4), (38.7, 21), (55, 5.8), (57, 2.2)]
            + [(49.7, 2), (49.7, -3.3), (57, -3.5), (43, -26), (30.5, -29.6), (7, -31.7)],
        ),
        IRON,
        bare=(6,),
    )
    stern = k.skin(
        "Stern decks",
        [
            (z, crown + [(35, 15)] + waist + keel)
            for z, crown, keel in (
                (-144.4, [(14, 18.8), (20.8, 18.6), (21, 18), (33, 15.6)], [(57, -8), (34, -9.8), (3, -13)]),
                (-131, [(14, 41), (20.8, 40), (21.2, 18.4), (33.4, 16.2)], [(47, -21), (34.6, -23.6), (3, -28)]),
                (-124, [(15, 44.4), (20.8, 41.2), (21.2, 18.4), (33.4, 16.6)], [(47, -21.4), (34.4, -24), (3, -28)]),
                (-59, [(14, 48), (21, 43), (21.3, 19.6), (33, 19)], [(46, -23), (32, -26.8), (3, -28)]),
            )
        ],
        IRON,
        bare=(7,),
    )
    bow = k.skin(
        "Forward decks",
        [
            (z, [(neck, deck), (34, brow), (35, 15)] + waist + [(46.6, -27.4), (33.6, -30.4), (6, -33.7)])
            for z, neck, deck, brow in ((59, 16, 19.6, 19), (100, 14, 19, 17.6), (142, 8.6, 19, 15.8), (154.4, 8, 19.6, 15.2))
        ],
        IRON,
        bare=(5,),
    )
    # The dark waist gallery and gold rubbing strakes run almost the full length.
    # The third figure is the shoulder edge above the gallery on each shell.
    for shell, z0, z1, edge in ((stern, -143, -60, 4), (mid, -58, 58, 3), (bow, 60, 153, 2)):
        k.mark(shell, edge, z0, z1, 0.45 if shell is mid else 0.3, 0.98, GOLD)
        k.mark(shell, edge + 1, z0, z1, 0.05, 0.95, GOLD)
        k.mark(shell, edge + 5, z0, z1, 0.02, 0.55 if shell is bow else 0.26, GOLD)
        k.ports(shell, edge + 3, z0 + 2, z1 - 2, 0.62, round((z1 - z0) / 4.2), LAMP, 0.16, 0.62)
        if not k.fine:
            k.mark(shell, edge + 3, z0 + 2, z1 - 2, 0.54, 0.7, LAMP)
        k.ports(shell, edge + 3, z0 + 3, z1 - 3, 0.3, round((z1 - z0) / 7), LAMP, 0.1, 0.4)
        k.ports(shell, edge + 5, z0 + 6, z1 - 6, 0.68, round((z1 - z0) / 16), DARK, 0.16, 0.6)
    for shell, z in ((mid, -50), (mid, -14), (mid, 22), (stern, -98)):
        k.mark(shell, 1, z, z + 26, (0.72, 0.36), 0.92, GOLD)
        k.mark(shell, 1, z - 2, z + 13, 0.2, 0.32, BLUE, 2.6)
        k.ports(shell, 1, z, z + 30, 0.97, 9, LAMP, 0.03)
    k.mark(mid, 2, -57, 57, 0.08, 0.3, DARK)
    k.mark(mid, 3, -40, 40, 0.1, 0.32, LIGHT)

    k.group = "Landing pad"
    k.box(DARK, (0, 48.5, -9), (30, 1, 62))
    for s in (-1, 1):
        k.box(GOLD, (s * 15, 48.8, -9), (1.4, 1, 62))
        k.box(BLUE, (0, 48.8, -9 + s * 29), (17, 1, 1.6))
        k.box(LIGHT, (0, 48.8, -9 + s * 5), (9, 1, 0.8))
        for i in range(5 if k.fine else 2):
            for x, w in ((-9.4, 2.7), (0, 4), (9.4, 2.7)):
                z = -9 + s * (9 + i * 3.8)
                for t in (-1, 1):
                    k.beam(GEM, (x, 48.9, z - s * 1.6), (x + t * w, 48.9, z + s * 1.2), 1, 0.9)
    k.skin("Dorsal link", run(-152, -130, flat(13.6, 38, 26.2)), DARK)
    prong = k.skin(
        "Dorsal probe",
        [
            (-223, flat(8.6, 21.6, 20)),
            (-220, [(8.6, 27), (9.4, 20)]),
            (-208, [(9, 34), (11.6, 20)]),
            (-150.6, [(20.4, 42.4), (21, 19.8)]),
        ],
        IRON,
    )
    k.ports(prong, 0, -212, -156, 0.7, 12, LIGHT, 0.12)
    for u in (0.3, 0.6):
        k.mark(prong, 0, -205, -153, u - 0.02, u + 0.02, DARK)
    k.ports(prong, -1, -204, -156, 0.5, 9, LIGHT, 0.6, 0.16)

    mouth = ((8, 8.4), (27, 12.4), (29.6, 9), (29.6, -9), (27, -12.4), (8, -8.4), (6, -6), (6, 6))
    shoe = [(8.5, -25), (33, -24.6), (17, -37.6), (8.7, -39)], [(8.5, -25), (33, -24.6), (32, -26.6), (8.7, -27.8)]
    full = [(7, -31), (31, -29), (12.3, -59.6), (4.7, -60.6)]
    stub = [(7, -31), (31, -29), (30, -31), (7, -32.4)]
    skid = [(6, -32), (34, -29), (15.6, -67), (3.5, -71.9)]
    for s in (-1, 1):
        k.duct([(s * x, y) for x, y in mouth], -151.4, -143, DARK, 0.78)
        prod = k.skin(
            "Ventral probes",
            [
                (-232.6, [(3.6, -23.6), (14, -23.2), (13.6, -24.4), (4, -24.6)]),
                (-226, [(3.9, -23.6), (15.6, -23.2), (13.6, -33.4), (5.6, -33.4)]),
                (-216, [(4.4, -23.8), (18, -23.2), (13, -40), (8, -40)]),
                (-131, [(8, -25.6), (34.6, -23.2), (15.6, -57.6), (7.4, -58.6)]),
                (-115, [(8.5, -26), (34, -23.4), (15.8, -61), (7.5, -62.6)]),
                (-99, [(8.6, -26), (34, -23.4), (16, -61.6), (7.2, -62.8)]),
            ],
            IRON,
            s,
        )
        for u in (0.25, 0.5, 0.75):
            k.mark(prod, 1, -205, -102, u - 0.02, u + 0.02, LIGHT)
        k.ports(prod, 1, -140, -104, 0.38, 6, LAMP, 0.06)
        k.skin("Coolant shoe", [(-95, shoe[1]), (-87, shoe[0]), (-67, shoe[0]), (-65, shoe[1])], IRON, s)
        for a, b, c, d in ((-59, -55, 1, 6.4), (23, 29, 54, 58.6)):
            bay = k.skin("Instrument bays", [(a, stub), (b, full), (c, full), (d, stub)], IRON, s)
            k.mark(bay, 1, b + 3, c - 3, 0.16, 0.92, DARK)
            k.ports(bay, 1, b + 6, c - 6, 0.4, round((c - b) / 6), LIGHT, 0.12)
            k.ports(bay, 1, b + 6, c - 6, 0.7, round((c - b) / 5), LAMP, 0.05)
        k.pipe(LIGHT, s * 12.5, -47.6, -118, 152, 4.8, 42)
        keel = k.skin(
            "Forward keels",
            [(119.4, skid), (155.6, skid), (169.6, [(6, -32), (34.4, -28), (33, -31.4), (6.6, -34.6)])],
            IRON,
            s,
        )
        for u in (0.3, 0.45, 0.6):
            k.ports(keel, 1, 122, 152, u, 7, LAMP, 0.045)
        k.mark(keel, 1, 121, 154, 0.7, 0.78, LIGHT)
    lower = k.skin(
        "Ram decks",
        [
            (154, [(62, -3), (46.8, -27), (34, -30), (6, -33.7)]),
            (159.6, [(62, -3.2), (47, -26.8), (34.6, -29.4), (6, -33.7)]),
            (170, [(35.4, -3.4), (35.2, -27), (35, -28.4), (6, -33.6)]),
            (208, [(35, -3.2), (34.8, -19), (34, -21.4), (6.6, -27.4)]),
            (213, [(30, -3.2), (34, -17), (32, -20.2), (7, -26.4)]),
            (225, [(8.6, -5), (10, -20), (10, -22), (7.4, -24)]),
        ],
        IRON,
    )
    k.mark(lower, 0, 172, 206, 0.12, 0.92, GOLD)
    k.group = "Bow gallery"
    k.box(DARK, (0, 0, 182), (59, 6.6, 60))
    k.box(DARK, (0, -14, 218), (13, 21, 12))
    if k.fine:
        for s in (-1, 1):
            for i in range(11):
                k.box(LAMP, (s * 29.6, 0.6, 157 + i * 5), (0.8, 1.8, 3))
    foredeck = k.skin(
        "Foredeck",
        [
            (154, [(8, 20), (35, 15), (35, 3)]),
            (207, [(8, 9.4), (34.6, 4.8), (34, 2)]),
            (217, [(8, 7), (15, 5.4), (18, 2)]),
            (225, [(5.6, 2.8), (6.6, 2.4), (7.4, 2)]),
        ],
        IRON,
    )
    k.mark(foredeck, 0, 160, 205, 0.2, 0.7, GOLD)
    k.mark(foredeck, 1, 156, 205, 0.1, 0.9, GOLD)
    crest = k.skin(
        "Survey crest",
        [
            (153, flat(7.6, 20.4, 3)),
            (187, flat(7.6, 37.8, 3)),
            (201, flat(7.6, 34.4, 3)),
            (208, flat(7.6, 29.8, 3)),
            (216, flat(7.6, 9, 3)),
            (225.2, flat(7.2, 2.6, 2)),
        ],
        IRON,
    )
    k.ports(crest, 0, 172, 206, 0.4, 5, LAMP, 0.05)
    k.mark(crest, -1, 160, 185, 0.25, 0.75, LIGHT)
    tower = k.skin(
        "Command tower",
        [
            (58, [(11.5, 42), (16, 38), (16, 18)]),
            (74, [(11.5, 42), (16.2, 38), (16.2, 18)]),
            (74.6, [(12, 42), (20, 38), (20, 18)]),
            (81, [(14, 42.4), (20, 37), (20, 18)]),
            (94, [(14.6, 48.6), (20, 34), (20, 18)]),
            (99, [(14, 48.4), (19.5, 33.6), (19.5, 18)]),
        ],
        IRON,
    )
    k.mark(tower, 1, 60, 73, 0.45, 0.75, GOLD)
    k.mark(tower, 1, 60, 72, 0.15, 0.27, BLUE)
    k.ports(tower, 1, 76, 98, 0.5, 5, LAMP, 0.08)
    deck = k.skin(
        "Bridge wing",
        [
            (98, [(14, 48.4), (19.5, 33.6), (10.4, 33.5)]),
            (110, [(13, 47.8), (15.8, 41), (8, 40.8)]),
            (134, [(5.4, 45), (7.4, 40), (4, 39.6)]),
            (139.4, [(3.6, 39.8), (4, 39.3), (3, 39)]),
        ],
        IRON,
    )
    for u in (0.3, 0.55, 0.8):
        k.ports(deck, 0, 100, 134, u, 9, LAMP, 0.09)
    k.skin(
        "Bridge pedestal",
        [
            (98, [(10.6, 35), (10.6, 28.8), (14, 28.6), (14, 18)]),
            (110, [(8.4, 41), (8.4, 28.9), (12.4, 28.6), (12.6, 18)]),
            (126, [(6, 40), (6.2, 28.8), (9.2, 28.6), (10, 17.6)]),
            (131, [(5.4, 29), (5.8, 28.7), (8.8, 28.4), (9.4, 17.4)]),
            (137, [(4.6, 28.4), (5, 28), (7.6, 27.6), (8.6, 17.4)]),
            (143, [(4, 19.6), (4.4, 19.4), (7, 19), (8, 17.4)]),
        ],
        IRON,
    )
    k.group = "Bridge glazing"
    for y, z in ((33, 129), (36, 127)):
        k.box(GLASS, (0, y, z), (9, 1.6, 5))
    k.spire(0, 48, 70.4, 102, 1, 7.4, 0.6, 4)
    k.spire(0, 45, 56, 128, 0.7, 4, 0.6, 2.4)
    k.spire(0, 36, 47, 194, 0.7, 4, 0.6, 2.4)


# Deliverance ---------------------------------------------------------------


def deliverance(k):
    k.skin(
        "Tail spine",
        [
            (-245, [(9, 9.4), (31.6, 4.4), (31.6, -3), (9, -8)]),
            (-208, [(9, 9.8), (32.6, 4.4), (32.6, -3), (9, -8.2)]),
        ],
        IRON,
    )
    tail = k.skin(
        "Tail block",
        [
            (
                -303,
                [(4.6, 5.6), (10, 12.4), (23, 11, -2), (36, 4.6, -5.4)]
                + [(36, -6, -5.4), (23, -10, -2), (10, -12), (4.6, -5)],
            ),
            (
                -233,
                [(9, 9.4), (22, 17), (33, 15.2, -1.4), (51.6, 6.2, -5)]
                + [(51.6, -8.2, -5), (33, -13.6, -1.4), (22, -15.4), (9, -8)],
            ),
        ],
        IRON,
        caps=True,
    )
    boom = k.skin(
        "Engine boom",
        [
            (
                -211,
                [(9, 9.8), (20, 18.8), (36, 16.4, -4), (54, 6.4, -9)]
                + [(54, -8.6, -9), (36, -14.4, -4), (20, -17.4), (9, -8.4)],
            ),
            (
                -135,
                [(9.6, 10.8), (26, 20.6), (43, 18, -4), (66.4, 7.4, -9)]
                + [(66.4, -10, -9), (43, -16.2, -4), (26, -19), (9.6, -9.4)],
            ),
            (
                -64,
                [(14, 14), (34, 22.4), (48, 20, -3.6), (77.4, 8.6, -11)]
                + [(77.4, -11.8, -11), (48, -18, -3.6), (34, -20.4), (14, -12)],
            ),
        ],
        RUST,
        caps=True,
    )
    for z0, z1 in ((-209, -176), (-172, -128), (-124, -76)):
        for edge in (2, 3, 4):
            k.mark(boom, edge, z0, z1, 0.05, 0.95, DARK)
        k.mark(boom, 2, z0 + 6, z1 - 9, 0.3, 0.7, IRON, 2.6)
        k.ports(boom, 3, z0 + 4, z1 - 4, 0.5, 5, IRON, 0.5, 0.18, 2.8)
    k.mark(tail, 2, -300, -240, 0.1, 0.9, RUST)
    k.ports(tail, 3, -296, -244, 0.5, 5, DARK, 0.5)
    ridge = k.skin(
        "Boom ridge",
        [
            (-132, flat(5, 9.6, -9)),
            (-126, flat(6.6, 14, -11.4)),
            (-114, flat(9, 18, -15.6)),
            (-60, flat(12, 23, -20.4)),
            (-16, flat(12, 23, -20)),
        ],
        RUST,
    )
    k.mark(ridge, -1, -112, -20, 0.2, 0.8, IRON)
    k.skin(
        "Boom root",
        run(-68, -20, [(12, 20), (19, 10.4), (34.6, 6.8), (34.6, -4.6), (19, -8.4), (12, -18)]),
        IRON,
    )
    hull = k.skin(
        "Citadel",
        [
            (-37, [(12, 11.4), (33, 11), (52, 10), (64, 4.6), (64, -10.4), (52, -12.6), (32, -22)]),
            (-17, [(20, 23), (32, 22.6), (56, 10), (65, 5.6), (65, -14), (50, -19.4), (34, -27)]),
            (13, [(24, 34), (36, 23), (56, 12.4), (67, 7.6), (67, -18), (50, -25.6), (33, -34)]),
            (75, [(24, 41.6), (45, 23), (57, 18), (71, 11), (71, -22.6), (52, -42), (32, -48.6)]),
            (115, [(19, 35), (42, 29), (55, 21), (73, 10), (73, -20), (45, -36.6), (28, -50.6)]),
            (146, [(22, 26), (36, 25), (52, 12), (74, -7), (74, -10), (50, -26.4), (22, -50.6)]),
            (181, [(23, 23), (32, 15), (40, 8), (62, -7), (62, -9.4), (45, -23), (17, -50.6)]),
            (206, [(16, -8.6), (20, -9), (30, -9.4), (54, -10), (53.6, -11), (45, -11.6), (16, -12.6)]),
        ],
        RUST,
    )
    k.mark(hull, 0, -14, 110, 0.08, 0.7, IRON)
    k.mark(hull, 1, 20, 178, 0.1, 0.9, IRON)
    k.mark(hull, 3, 0, 112, 0.2, 0.8, DARK)
    k.ports(hull, 3, 4, 108, 0.5, 14, LIGHT, 0.4, 0.3, 2.8)
    k.mark(hull, 5, 20, 170, 0.15, 0.85, IRON)
    k.mark(hull, 2, 24, 108, 0.2, 0.8, LIGHT)
    k.mark(hull, -1, 82, 176, 0.18, 0.82, LIGHT)
    k.ports(hull, 0, 118, 176, 0.5, 7, DARK, 0.5)
    head = k.skin(
        "Forecastle",
        [
            (183, [(20, 22.6), (32, 11), (46, -1), (45, -3), (22, -28)]),
            (206, [(20, 22.8), (31, 11), (54.8, -10), (30, -20), (22.6, -27.6)]),
            (237, [(22, 29), (29, 14), (54.8, -10), (36, -7), (21, -26.6)]),
            (277, [(19, 28), (26, 9), (40, -10), (30, -8), (14, -18.6)]),
            (289, [(18, 9.6), (24, 3), (35, -10), (28, -8.6), (10.6, -13)]),
            (307, [(17, 2.6), (20, 0), (28, -9.4), (20, -9.6), (6, -10.2)]),
        ],
        IRON,
    )
    k.mark(head, 1, 186, 236, 0.1, 0.55, RUST)
    k.mark(head, 1, 240, 284, 0.55, 0.9, GOLD)
    k.mark(head, -1, 288.6, 306, 0.1, 0.9, GOLD)
    for u in (0.25, 0.5, 0.75):
        k.ports(head, 0, 242, 276, u, 7, LAMP, 0.09, 0.6)
    k.ports(head, 1, 242, 274, 0.25, 7, LAMP, 0.07, 0.6)
    k.group = "Forecastle glazing"
    for y, z in ((24, 279.8), (19.6, 282.8), (15.2, 285.8)):
        k.box(DARK, (0, y, z), (35, 3.4, 2.4))
        for x in (-12, -4, 4, 12):
            k.box(LAMP if y > 17 else GLASS, (x, y, z + 1.4), (6.4, 1.3, 0.8))
    island(k)
    for s in (-1, 1):
        k.skin(
            "Citadel rails",
            [
                (100, [(37, 21), (39, 26), (43, 27.6), (50, 22), (48, 16)]),
                (164, [(18, 20), (22, 31), (26, 33.4), (33, 24), (32, 12)]),
                (180, [(16, 18), (18, 22.6), (22, 23), (30, 16), (29, 8)]),
            ],
            RUST,
            s,
        )
        weapon_wing(k, s)
        nacelle(k, s)


def island(k):
    """The bridge stands off the centreline, as it does in the original."""
    name, x = "Bridge island", 18.6

    def level(y, points):
        return [(a, y, z) for a, z in points]

    def ridge(paint, low, high, *stations):
        k.slab(
            name,
            [[(x - low, 66, z), (x + low, 66, z), (x + high, y, z), (x - high, y, z)] for z, y in stations],
            paint,
        )

    k.slab(
        name,
        [level(y, [(16, a), (23.4, a), (24, b), (16, b)]) for y, a, b in ((32, 13, 75), (57, 25, 84))],
        RUST,
    )
    foot = np.array([(17, 10), (22, 10), (28.6, 66), (23, 97), (14, 97), (9, 66)], float)
    brow = np.array([(14, 19), (23, 19), (34.6, 66), (26.6, 101), (12, 101), (4.6, 66)], float)
    k.slab(name, [level(57, foot), level(66.4, brow)], IRON)
    if k.fine:
        for y, t in ((59.6, 0.28), (63, 0.66)):
            ring = foot + (brow - foot) * t
            for p, q in zip(ring, np.roll(ring, -1, 0)):
                count = max(1, round(np.linalg.norm(q - p) / 9))
                for j in range(count):
                    ends = [p + (q - p) * (j + u) / count for u in (0.16, 0.84)]
                    k.beam(LAMP, *((a, y, z) for a, z in ends), 1.1, 1.1)
        for i in range(5):
            for a in (16, 23.6):
                k.box(LAMP, (a, 38 + i * 4, 48 + i * 2), (1, 1, 20))
    ridge(IRON, 3.2, 2.6, (22, 69), (57, 72.6))
    ridge(IRON, 7, 5, (68, 70), (74, 73.2), (86, 71.4), (87.6, 67))
    k.slab(
        name,
        [
            level(y, [(a, c), (b, c), (b, d), (a, d)])
            for y, a, b, c, d in ((66, 13, 26, 56, 68.6), (81.4, 14, 25, 57.6, 67.4))
        ],
        IRON,
    )
    k.box(GLASS, (x, 69.6, 87), (10, 2.4, 1.6))
    k.beam(IRON, (x, 70, 41), (x, 79, 39), 2.4, 2.4)
    dish = ((-5, 80), (0, 77), (5, 80), (5, 84), (0, 86), (-5, 84))
    k.slab(name, [[(x + a, y, z) for a, y in dish] for z in (37, 40.6)], LIGHT)
    k.spire(x, 71, 111.4, 51, 1.4, deep=1.6)


def weapon_wing(k, s):
    wing = k.skin(
        "Weapon wings",
        [
            (
                -50,
                [(64, 4), (76, 9.6, -4), (93, 5, -10), (105, 1, -15), (111, -7, -17)]
                + [(112.4, -12, -17), (106, -20, -15), (76, -29, -4), (64, -22)],
            ),
            (
                -10,
                [(65.4, 7), (78, 12.6), (90, 9.4), (99, 6.4), (118, -5)]
                + [(126, -15), (118, -22.6), (77, -29), (66, -22)],
            ),
            (
                50,
                [(69, 10), (81, 18), (92, 15), (106, 7), (133, -9)]
                + [(139, -18), (133, -27), (81, -29), (69, -22)],
            ),
            (
                112,
                [(73, 12.6), (85, 23), (89, 21), (104, 12.4), (147, -13)]
                + [(153, -22), (146, -31.4), (85, -30), (73, -22)],
            ),
            (
                122,
                [(73.6, 12), (84.6, 21.4), (98, 14), (102.6, 6), (143, -11.6)]
                + [(149.6, -22), (143, -31), (84, -29), (73.8, -22)],
            ),
            (
                128,
                [(73.8, 11), (84.4, 20.4), (103.6, 11), (108, -3.4), (141, -11.4)]
                + [(147, -21.4), (141, -30.4), (84, -28.6), (74, -22)],
            ),
            (
                238,
                [(76.6, 0.8), (79, 2), (94, -2.4), (97, -4), (100, -5)]
                + [(105.6, -14.6), (100, -21.6), (82, -21.6), (77.6, -21)],
            ),
            (
                246,
                [(77.6, -3), (79.4, -2.4), (90, -4), (94, -5), (96, -6.6)]
                + [(98, -12), (95, -14.6), (82, -15), (77.8, -14)],
            ),
        ],
        IRON,
        s,
    )
    k.mark(wing, 1, -40, 110, 0.1, 0.9, RUST)
    for z in range(-34, 90, 24):
        k.mark(wing, 2, z, z + 17, 0.1, 0.92, DARK)
        k.mark(wing, 3, z, z + 17, 0.06, 0.52, DARK)
        k.ports(wing, 3, z + 1, z + 16, 0.3, 4, LIGHT, 0.3, 0.3, 2.8)
    k.mark(wing, 3, -44, 111, (0.66, 0.6), (0.98, 0.96), GOLD)
    k.mark(wing, 4, -44, 111, 0.05, 0.6, GOLD)
    k.mark(wing, 6, -40, 110, 0.2, 0.8, RUST)
    k.mark(wing, 1, 132, 234, 0.12, 0.88, RUST)
    k.mark(wing, 3, 132, 232, 0.2, 0.42, RUST)
    k.group = "Wing cannon"
    for y, r in ((-3, 1.5), (-7, 1.1)):
        k.beam(LIGHT, (s * 112, y + 4, 134), (s * 99, y, 246), 2 * r, 2 * r)


def nacelle(k, s):
    shelf = k.skin(
        "Nacelle shelf",
        [
            (z, shoulder + [(157, -22 if z else -17), (162, low), (162, -40), (157, -40), (156.8, low - 1)] + root)
            for z, shoulder, low, root in (
                (-8, [(116, -14.6), (150, -16)], -23, [(116, -23)]),
                (113, [(146, -21), (152, -21.6)], -29, [(146, -30)]),
            )
        ],
        RUST,
        s,
    )
    k.mark(shelf, 3, 0, 108, 0.2, 0.7, DARK)
    k.skin("Shelf root", run(-18, -6, [(114, -14.6), (137, -15.4), (137, -21.6), (114, -22.6)]), RUST, s)
    pod = k.skin(
        "Drive nacelle",
        [
            (-7, [(133, -38), (187, -38), (197, -54), (188, -79), (131, -79), (121, -54)]),
            (70, [(140, -44), (180, -44), (185, -52), (181, -68.4), (138, -68.4), (133.6, -52)]),
            (152, [(151, -38.6, 5), (168, -38.6, 5), (172.6, -50), (172, -57.4, -4), (146.6, -57.4, -4), (146, -50)]),
        ],
        IRON,
        s,
        caps=True,
    )
    k.skin(
        "Nacelle roof",
        [
            (-7, [(133, -38), (187, -38), (186, -45), (134, -45)]),
            (156, [(151, -38.4), (168, -38.4), (170, -46), (148, -46)]),
        ],
        IRON,
        s,
    )
    for z in (4, 96):
        for edge in range(6):
            k.mark(pod, edge, z, z + 5, 0.01, 0.99, RUST)
    k.mark(pod, 2, 14, 90, 0.2, 0.75, RUST)
    k.mark(pod, 3, 6, 130, 0.25, 0.75, RUST)
    k.mark(pod, 4, 14, 90, 0.25, 0.8, RUST)
    k.skin("Nacelle collar", run(-18, -6, [(137, -43), (180, -43), (180, -67), (137, -67)]), DARK, s)
    k.skin(
        "Reactor cowl",
        [
            (
                -54,
                [(142, -35.6, -12), (176, -35.6, -12), (190.4, -54, -4)]
                + [(178, -72.4, 3), (141, -72.4, 3), (127, -54, -4)],
            ),
            (-17, [(130, -38), (188, -38), (197, -54), (187, -69.6), (131, -69.6), (121, -54)]),
        ],
        IRON,
        s,
        caps=True,
    )
    # Flared field skirts take the space of the flat glow cards in the original.
    throat = np.array([(145, -37), (175, -37), (189, -54), (179, -72), (141, -72), (128, -54)], float)
    flare = np.array([(134, -27.4), (184, -27.4), (206.6, -54), (188, -80.6), (133, -80.6), (112, -54)], float)
    disc = np.array([(131, -24.4), (190, -24.4), (212.4, -55), (188, -83.8), (131, -83.8), (106.8, -55)], float)

    def ring(points, z, scale=1.0, rake=0.0):
        middle = points.mean(0)
        return [
            (s * x, y, z - (y - middle[1]) * rake) for x, y in middle + (points - middle) * scale
        ]

    k.group = "Field skirts"
    k.loft(DARK, [ring(throat, -58, 1, 0.3), ring(disc, -73.4), ring(disc, -75), ring(throat, -66, 0.9)], loop=True)
    k.loft(DARK, [ring(throat, -62), ring(flare, -128.6), ring(flare, -128.6, 0.93), ring(throat, -70, 0.9)], loop=True)
    k.loft(DRIVE, [ring(throat, -66, 0.9), ring(throat, -76, 0.86)])
    k.loft(DRIVE, [ring(disc, -75.6, 0.8), ring(disc, -76.4, 0.72), ring(throat, -76, 0.99), ring(throat, -74, 0.99)], loop=True)
    # The field wash is brightest at the throat on both skirts.
    near, out = np.array(ring(throat, -57.4, 1.02, 0.3)), np.array(ring(disc, -72.8))
    glow = [near * (1 - t) + out * t for t in (0.02, 0.4)]
    k.loft(DRIVE, [*glow, glow[1] - [0, 0, 1], glow[0] - [0, 0, 1]], loop=True)
    hoop = throat * 0.7 + flare * 0.3
    k.loft(
        DRIVE,
        [ring(throat, -63, 1.015), ring(hoop, -82, 1.012), ring(hoop, -82, 0.99), ring(throat, -63, 0.99)],
        loop=True,
    )
    if not k.fine:
        return
    for t in (0.25, 0.5, 0.75):
        hoop, z = throat * (1 - t) + flare * t, -62 - 66.6 * t
        k.loft(
            IRON,
            [ring(hoop, z + a, b) for a, b in ((-0.8, 1.004), (0.8, 1.004), (0.8, 0.96), (-0.8, 0.96))],
            loop=True,
        )
    inside = ring(throat, -70, 0.93), ring(flare, -127, 0.95)
    outside = ring(throat, -68, 1.03), ring(flare, -128, 1.003)
    for i in range(6):
        for t in (0, 0.25, 0.5, 0.75):

            def rib(paint, ends, width, height):
                a, b = (np.array(r[i]) * (1 - t) + np.array(r[(i + 1) % 6]) * t for r in ends)
                k.beam(paint, tuple(a), tuple(b), width, height)

            rib(DRIVE if t in (0, 0.5) else IRON, inside, 1.8, 1.4)
            rib(IRON, outside, 2.4, 1)


SHIPS = {
    "haven": (haven, 17),
    "science_vessel": (science, 14.5),
    "luxury_liner": (liner, 19),
    "light_freighter": (light, 2.3),
    "heavy_freighter": (heavy, 5.2),
    "tycho_brahe": (tycho, 14.5),
    "deliverance": (deliverance, 17),
}


def build(key, parts, fine):
    shape, pitch = SHIPS[key]
    k = Slip(fine, pitch)
    shape(k)
    k.fittings(parts)
    return k.fit(probe.triangles(parts))


# Build, review and comparison ----------------------------------------------


def render(key, parts, retail=False):
    import bpy
    from tools.studio import picture

    scene = bpy.context.scene
    # Hidden far objects retain their metre-scale world matrices. Exclude
    # them from the inspection camera and the lighting rig after exporting.
    if not retail:
        for obj in list(bpy.data.collections["far"].objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    span = max(np.ptp(probe.triangles(parts), axis=(0, 1)))
    for obj in scene.objects:
        if obj.parent is None:
            obj.scale *= 18 / span
    bpy.context.view_layer.update()
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for card in prefs.devices:
        card.use = card.type == "OPTIX"
    if not any(card.use for card in prefs.devices):
        raise RuntimeError("OptiX unavailable")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 16 if retail else 128
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.max_bounces = 5
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = (1536, 864) if retail else (3840, 2160)
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(PRIVATE / (key + ".png") if retail else folder(key) / "review.png")
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    picture.environment(scene)
    picture.camera(scene, "broadside")
    bpy.ops.render.render(write_still=True)


def author_ship(key, parts):
    import bpy
    from tools.studio import author, contract

    design = contract.read_design(ROOT / "art" / (key + ".json"))
    pitch = max(design["bounds_m"]) / 7
    author.make_source(
        design,
        lambda fine: build(key, parts, fine),
        {m: 1 / pitch for m in design["required_materials"]},
        lambda paints: dress(paints, key),
    )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder(key) / "source.blend"), compress=True)
    for level in ("far", "near"):
        author.export_level(design, level, folder(key) / (level + ".glb"))


def generate(key, mode):
    import subprocess
    from PIL import Image
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            scrub.blender_path(),
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            __file__,
            "--",
            key,
            mode,
        ],
        check=True,
    )
    if mode != "compare":
        scrub.clean(folder(key) / "source.blend")
        if mode != "draft":
            path = folder(key) / "review.png"
            with Image.open(path) as image:
                clean = image.convert("RGB")
            clean.info.clear()
            clean.save(path)


def lenient_pixels(resource, palette):
    """TYENG.PAK has one surplus run-length pixel. Trim it for the private preview."""
    (at,) = resource.fields(60, "I")
    if not at:
        return
    (count,) = resource.fields(at, "I")
    at += 4
    for _ in range(count):
        name, embedded, _, width, height, size = resource.fields(at, "12sHHIII")
        packed = iter(resource.read(at + 28, size))
        at += 28 + size
        rgb = resource.read(at, 768) if embedded else palette
        if embedded:
            at += 768
        indices = bytearray()
        for value in packed:
            indices.extend([value] if value < 192 else [next(packed)] * (value & 63))
        image = np.frombuffer(bytes(indices[: width * height]), "u1").reshape(height, width)
        yield name.split(b"\0")[0], np.frombuffer(rgb, "u1").reshape(256, 3)[image]


def compare():
    """Pair transient textured OCF previews with the finished 4K reviews."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 1536, 864
    canvas = Image.new("RGB", (2 * width, 132 + len(FLEET) * (height + 96)), "#0a101a")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, value, size, color="#c5d5e4"):
        draw.text((x, y), value, font=ImageFont.truetype("arial.ttf", size), fill=color)

    label(32, 33, "DECODED RETAIL .OCF", 49, "#edc68f")
    label(width + 32, 33, "4K REMASTER", 49, "#91d7ee")
    with probe.retail() as entries:
        for i, key in enumerate(FLEET):
            y = 132 + i * (height + 96)
            ref = probe.triangles(reference(entries, key))
            scores = probe.scores(ref, probe.glb_triangles(folder(key) / "near.glb"))
            mean = sum(scores.values()) / len(scores)
            print(key, scores, mean, flush=True)
            draw.rectangle((0, y, width * 2, y + 95), fill="#192738")
            label(32, y + 22, key.replace("_", " ").upper(), 41)
            for j, (view, score) in enumerate(scores.items()):
                label(760 + j * 450, y + 27, f"{view.upper()}   {score:.6f}", 35)
            label(2600, y + 27, f"MEAN   {mean:.6f}", 35, "#92ecc2")
            for x, path in [(0, PRIVATE / (key + ".png")), (width, folder(key) / "review.png")]:
                with Image.open(path) as image:
                    canvas.paste(
                        image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS),
                        (x, y + 96),
                    )
    canvas.save(SHEET)


if __name__ == "__main__":
    if "--" in sys.argv:
        key, mode = sys.argv[-2:]
        if mode == "compare":
            probe.pixels = lenient_pixels
        with probe.retail() as entries:
            reference_parts = reference(entries, key, mode == "compare")
        if mode == "compare":
            probe.preview(reference_parts)
            render(key, reference_parts, True)
        else:
            author_ship(key, reference_parts)
            if mode != "draft":
                render(key, reference_parts)
    else:
        import argparse

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--compare", action="store_true")
        parser.add_argument("--draft", action="store_true")
        parser.add_argument("ships", nargs="*")
        args = parser.parse_args()
        if args.compare and args.ships:
            parser.error("--compare includes the entire fleet")
        for key in args.ships or FLEET:
            if key not in FLEET:
                parser.error(key)
            generate(key, "compare" if args.compare else "draft" if args.draft else "build")
        if args.compare:
            compare()
