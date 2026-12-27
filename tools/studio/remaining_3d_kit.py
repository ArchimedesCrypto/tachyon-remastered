"""Four-crown port, automated foundry, logistics ships and a caged mission crystal.

Dimensions use the flight packet coordinate envelope (32 units either side).
"""

from functools import partial
from math import cos, sin, tau
from types import SimpleNamespace

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .industrial import Fixture, caution, hardware
from .parts import Kit

RECIPES = {}


def study(seed, rate, lamp, signal, *, finish=hardware):
    def register(build):
        RECIPES[build.__name__] = SimpleNamespace(
            build=build,
            TILING={IRON: rate, LIGHT: rate * 1.13, OXIDE: rate * 1.2, GOLD: rate * 1.3},
            dress=partial(finish, seed=seed, lamp=lamp, signal=signal),
        )
        return build

    return register


def facets(k, name, count, phase=0):
    for i in range(count):
        yield Fixture(k, name, tau * (i + phase) / count)


def gallery(k, z, r, rows):
    """Recessed observation decks with intermittent dark cabins."""
    k.drum(DARK, (0, 0, z), r, rows * 0.49, count=48)
    for s in (-1, 1):
        k.drum(LIGHT, (0, 0, z + s * rows * 0.25), r + 0.28, 0.18, count=48, bevel=0.04)
    if not k.fine:
        k.drum("Drive", (0, 0, z), r + 0.03, 0.18, count=48)
        return
    for i, f in enumerate(facets(k, "Promenades", 24)):
        f.box(IRON, (0, -r, z), (0.16, 0.31, rows * 0.5))
        for j in range(rows):
            for n in (-2, -1, 1, 2):
                code = (i * 19 + j * 31 + n * 7) % 13
                if code > 1:
                    f.box(
                        "Drive" if code < 9 else "Signal",
                        (n * r * 0.049, -r, z + 0.48 * (j - (rows - 1) / 2)),
                        (r * 0.036, 0.06, 0.17),
                    )


@study(1701, 0.19, "ffae52", "fff4dd")
def starbase_tower(fine):
    """EARTH_STARBASE, HUB_STARBASE, STAR_PATROL_STATION and OUTWORLDS_STARBASE."""
    k = Kit(fine)
    k.group = "Spindle"
    k.lathe(
        IRON,
        (0, 0, 0),
        "z",
        [
            (-24, 1),
            (-20, 2),
            (-17, 4),
            (-14, 5),
            (-10, 12),
            (-6, 13),
            (-3, 10),
            (1, 7),
            (7, 5),
            (13, 4),
            (18, 2.8),
            (24, 1.45),
            (28, 0.33),
        ],
        48,
        0.09,
        False,
    )
    for z, r, rows in [(-9, 12.6, 3), (-4, 12, 2), (2, 7.8, 3), (9, 5.75, 2), (15, 4, 3), (21, 2.53, 2)]:
        gallery(k, z, r, rows)
    for z, r, h in [
        (-19, 3, 1),
        (-16, 5, 1.1),
        (-11, 11.8, 0.51),
        (-6, 13.6, 1),
        (0, 9, 0.8),
        (7.8, 6, 0.38),
        (13.6, 4.55, 0.5),
        (19.7, 3, 0.4),
        (24, 1.8, 0.48),
    ]:
        k.drum(OXIDE, (0, 0, z), r, h, count=48, bevel=0.08)
        if fine:
            k.drum(LIGHT, (0, 0, z + 0.48 * h), r + 0.05, 0.12, count=48)
    k.drum("Pearl", (0, 0, 28), 0.135, 2.1)
    k.drum("Signal", (0, 0, 29), 0.18, 0.31)
    k.ring("Glass", (0, 0, 15), 4.13, 4.03, 1.28, count=48)
    if fine:
        for i, f in enumerate(facets(k, "Skirt ribs", 32)):
            f.beam(LIGHT if i % 4 == 0 else IRON, (0, -4.4, -16), (0, -12.3, -10), 0.66, 0.65, 0.065)
            f.box(IRON, (0, -12.95, -7.46), (2.35, 0.72, 1.31), 0.08)
            f.box(DARK, (0, -13.34, -7.46), (1.7, 0.12, 0.7))
            for j in range(3):
                f.box(OXIDE, (0, -13.42, -7.69 + 0.22 * j), (1.55, 0.18, 0.09))
        for f in facets(k, "Lift shafts", 12):
            for low, r, high, t in [
                (3, 6.8, 7.7, 5),
                (10, 5, 13.5, 4.2),
                (16, 3.56, 19.6, 2.6),
                (22, 2.12, 25, 1.35),
            ]:
                f.beam(LIGHT, (0, -r, low), (0, -t, high), t * 0.29, 0.39, 0.05)
                f.beam(DARK, (0, -r - 0.2, low + 0.18), (0, -t - 0.2, high - 0.18), t * 0.13, 0.07)
            f.drum(IRON, (0, -2, -21), 0.15, 4.2)
    for f in facets(k, "Docking horns", 4):
        f.beam(IRON, (0, -7, -12), (0, -17, -4), 4.6, 4.4, 0.26)
        f.box(OXIDE, (0, -13, -4), (5.8, 10, 4.4), 0.35)
        f.lathe(
            IRON,
            (0, -16, 0),
            "z",
            [(-7, 2), (-4, 4), (1, 3.3), (6, 2.68), (14, 1.98), (18, 0.83)],
            8,
            0.14,
            False,
        )
        f.box(DARK, (0, -19.45, -3.8), (4.38, 0.56, 3.72), 0.14)
        f.box("Glass", (0, -19.77, -3.8), (3.84, 0.17, 3.21))
        f.box("Drive", (0, -19.9, -2.38), (3.5, 0.15, 0.21))
        f.drum(GOLD, (0, -16, 14), 2.09, 0.64, count=8)
        f.drum("Signal", (0, -16, 18), 0.6, 0.35)
        for s in (-1, 1):
            f.beam(LIGHT, (s * 2.7, -16, -1), (s * 0.71, -16, 16), 1.94, 1.33, 0.13)
            f.beam(IRON, (s * 1.78, -16, -5), (s * 1.78, -6, 1), 1.24, 1.34, 0.09)
            if fine:
                f.box(LIGHT, (s * 2.13, -19.91, -3.8), (0.29, 0.7, 4.41), 0.07)
                f.box("Signal", (s * 1.83, -19.95, -3.8), (0.1, 0.1, 2.9))
                f.drum(IRON, (s * 0.56, -16, 18.9), 0.11, 2.83)
                f.drum("Drive", (s * 0.56, -16, 20.28), 0.14, 0.26)
        if fine:
            caution(f, 0, -19.96, -5.53, 3.7, 0.39, 9)
            for j in range(8):
                z = 1 + j * 1.63
                r = 3.3 - 0.102 * (z - 1)
                f.drum(DARK, (0, -16, z), r + 0.15, 0.29, count=8)
                f.drum(LIGHT, (0, -16, z + 0.23), r + 0.22, 0.17, count=8)
                for n in range(-2, 3):
                    f.box(
                        "Drive" if j % 3 else "Signal",
                        (n * 0.31, -16 - r * 0.93 - 0.08, z),
                        (0.19, 0.12, 0.145),
                    )
    return k


def louvers(k, x, y, z, width, height, n):
    k.box(DARK, (x, y, z), (width, 0.22, height))
    if k.fine:
        for i in range(n):
            k.box(
                IRON,
                (x, y - 0.14, z + height * ((i + 0.5) / n - 0.5)),
                (width * 0.93, 0.22, height * 0.41 / n),
            )


def bridge(k, x, y, z, width):
    k.box(DARK, (x, y, z), (width, 0.45, 1.32), 0.09)
    k.box("Glass", (x, y - 0.22, z), (width * 0.95, 0.16, 1.14))
    k.box(LIGHT, (x, y - 0.1, z + 0.72), (width * 1.06, 0.95, 0.21), 0.047)
    k.box("Drive", (x, y - 0.32, z - 0.18), (width * 0.88, 0.09, 0.19))
    if k.fine:
        for i in range(-5, 6):
            k.box(IRON, (x + i * width * 0.088, y - 0.38, z), (0.1, 0.3, 1.2))


@study(1702, 0.17, "ff4815", "bafffb")
def cassitor_station(fine):
    """CASSITOR_MAIN_STATION, CASSITOR_PRODUCTION_FACILITY and CASSITOR_SHIPYARD."""
    k = Kit(fine)
    k.group = "Central smelter"
    k.shell(IRON, [(-20, 3, -2, 2), (-14, 6, -6, 5), (10, 6, -7, 6), (19, 4, -4, 3)], 0.24)
    k.shell(OXIDE, [(-11, 2.7, 3, 6), (2, 4, 2, 10), (13, 3, 3, 8)], 0.18)
    k.shell(IRON, [(1, 2, -9, 11), (4, 3.6, -14, 15), (9, 3, -12, 14)], 0.21)
    bridge(k, 0, 0.78, 10, 4.2)
    k.box("Pearl", (0, -20.2, 1.56), (3.8, 0.49, 0.33))
    louvers(k, 0, -20.14, -0.31, 4, 2.82, 10)
    for s in (-1, 1):
        k.beam(LIGHT, (s * 4, -13, 1), (s * 5, 11, 1), 2, 8, 0.26)
        k.beam(IRON, (s * 4, -12, -3), (s * 1, 6, -13), 2, 2, 0.17)
        k.box(GOLD, (s * 2.34, -20.15, 0), (0.61, 0.61, 2.9))
        for i in range(3):
            x = s * (1 + i * 0.55)
            k.drum(IRON, (x, 5, 15), 0.18, 3.4 - i * 0.85)
            k.drum("Drive", (x, 5, 16.7 - i * 0.425), 0.2, 0.28)
        if fine:
            for i in range(10):
                k.box(IRON, (s * 2.76, -10 + i * 1.05, 6.28 + i * 0.31), (0.87, 0.62, 1.43), 0.075)
                k.box("Drive", (s * 2.76, -10 + i * 1.05, 7.02 + i * 0.31), (0.54, 0.23, 0.09))
            for i in range(5):
                k.box(LIGHT, (s * 1.6, 2.2, 11.6 + 0.53 * i), (1.73, 0.8, 0.31))
        for i in range(3):
            k.group = f"Assembly line {i + 1}"
            x = s * (15 + i * 3)
            y = -12 + i * 12
            z = 2.7 * (i - 1)
            # Swept box trusses and twin pipe headers carry the six launch presses.
            k.beam(IRON, (s * 3, y + 3, 0), (x, y, z), 6, 4.8, 0.25)
            for t in (-1, 1):
                k.beam(OXIDE, (s * 4, y + 3, 3 * t), (x, y, z + t * 3), 2, 1, 0.14)
                if fine:
                    for j in range(5):
                        u = (j + 0.5) / 5
                        k.box(
                            LIGHT,
                            (s * 4 * (1 - u) + x * u, y + 3 * (1 - u), z * u + t * 2.4),
                            (0.49, 6.55, 0.8),
                            0.062,
                        )
            k.shell(
                IRON,
                [
                    (y - 4, 3.9, z - 3, z + 3, x),
                    (y - 1, 5.5, z - 5, z + 5, x),
                    (y + 3.2, 5, z - 4, z + 4, x),
                    (y + 5, 3, z - 3, z + 3, x),
                ],
                0.21,
            )
            k.box(DARK, (x, y - 4.1, z), (6.38, 0.5, 5.1), 0.14)
            k.box("Drive", (x, y - 4.4, z + 1.83), (4.75, 0.19, 0.29))
            k.box(LIGHT, (x, y - 5.4, z - 2.54), (6.66, 3.9, 0.42), 0.075)
            for t in (-1, 1):
                k.box(OXIDE, (x + t * 3.21, y - 4.24, z), (1.05, 1.5, 5.51), 0.13)
                k.box("Signal", (x + t * 2.62, y - 4.79, z), (0.16, 0.14, 3.28))
                k.beam(
                    IRON, (x + t * 2.8, y - 3, z + 2.26), (x + t * 2.8, y + 1, z + 7.12), 1.49, 1.07, 0.09
                )
                if fine:
                    k.box(GOLD, (x + t * 2.12, y - 5.57, z - 2.28), (0.22, 3.38, 0.16))
                    for j in range(6):
                        k.box(IRON, (x + t * 3.18, y - 5, z - 2.24 + 0.89 * j), (0.96, 0.29, 0.63), 0.047)
            k.box(IRON, (x, y + 1, z + 7), (7, 2, 1.45), 0.15)
            k.box(GOLD, (x, y, z + 7), (2, 0.63, 1.59), 0.08)
            k.drum(OXIDE, (x, y, z - 5), 2.24, 3.6, count=12)
            k.drum("Drive", (x, y, z - 6.58), 2.39, 0.31, count=12)
            if fine:
                caution(k, x, y - 7.39, z - 2.54, 6.4, 0.41, 12)
                # Partly assembled drone suspended underneath the rail.
                k.shell(
                    LIGHT,
                    [
                        (y - 6, 0.43, z - 1, z, x),
                        (y - 4.4, 1.36, z - 1.6, z + 0.51, x),
                        (y - 3.8, 1, z - 1, z, x),
                    ],
                    0.08,
                )
                k.drum("Drive", (x, y - 6, z - 0.5), 0.29, 0.31, "y")
                for j in range(7):
                    k.box(
                        LIGHT if j == 4 else IRON,
                        (x + s * 4.99, y - 1.76 + j * 0.75, z),
                        (0.8, 0.54, 4.9),
                        0.066,
                    )
                    k.box("Drive", (x + s * 5.42, y - 1.76 + j * 0.75, z), (0.09, 0.28, 2.32))
                for j in range(4):
                    k.drum(IRON, (x, y, z - 5.18 - j * 0.34), 2.39, 0.16, count=16)
    return k


def thruster(k, x, y, z, r):
    k.lathe(
        IRON,
        (x, y, z),
        "y",
        [
            (-3 * r, 0.7 * r),
            (-2 * r, 1.21 * r),
            (-0.8 * r, 1.12 * r),
            (0, r),
            (0, 0.81 * r),
            (-r, 0.72 * r),
        ],
        32,
        0.035,
    )
    k.drum("Signal", (x, y - 0.17 * r, z), 0.85 * r, 0.12 * r, "y")
    k.ring(OXIDE, (x, y - 0.48 * r, z), 1.16 * r, r, 0.35 * r, "y")
    if k.fine:
        for i in range(4):
            k.ring(LIGHT, (x, y - r * (0.91 + 0.25 * i), z), r * (1.19 + 0.02 * i), r, 0.095 * r, "y")
        k.ring(DARK, (x, y - 0.08 * r, z), 0.61 * r, 0.52 * r, 0.11 * r, "y")
        k.drum("Pearl", (x, y - 0.09 * r, z), 0.39 * r, 0.16 * r, "y")


def container(k, s, y, z, coat):
    x = s * 6.3
    k.shell(coat, [(y - 3.55, 4.25, z - 3, z + 3, x), (y + 3.55, 4.25, z - 3, z + 3, x)], 0.096, 0.15)
    for t in (-1, 1):
        k.box(IRON, (x + t * 3.74, y, z + 2.86), (0.49, 7.31, 0.63), 0.055)
        k.box(IRON, (x + s * 4.18, y, z + t * 2.31), (0.49, 7.31, 0.49), 0.051)
    if not k.fine:
        return
    k.box(DARK, (x + s * 4.26, y, z), (0.11, 6.92, 4.11))
    for n in range(11):
        d = y + (n - 5) * 0.605
        k.box(coat, (x + s * 4.38, d, z), (0.34, 0.53, 4.03), 0.042)
        k.box(coat, (x, d, z + 3.04), (6.65, 0.51, 0.2), 0.04)
    for t in (-1, 1):
        for h in (-1, 1):
            k.box(GOLD, (x + s * 4.43, y + t * 3.12, z + h * 2.22), (0.54, 0.64, 0.69), 0.065)
            k.drum(DARK, (x + s * 4.73, y + t * 3.12, z + h * 2.22), 0.17, 0.11, "x", count=8)
        k.box(IRON, (x, y + t * 3.52, z), (7.51, 0.25, 4.95), 0.08)
        for h in (-1, 1):
            k.box(coat, (x + h * 1.78, y + t * 3.67, z), (3.43, 0.14, 4.51))
            k.drum(LIGHT, (x + h * 0.62, y + t * 3.78, z), 0.105, 4.48, count=8)
    k.box(DARK, (x + s * 4.58, y - 1.78, z + 1.1), (0.13, 2.13, 0.79))
    for j in range(4):
        k.box("Pearl", (x + s * 4.66, y - 2.52 + j * 0.41, z + 1.1), (0.08, 0.23, 0.42))


@study(1703, 0.137, "ffbd61", "87deff")
def heavy_freighter(fine):
    """GENERIC_HEAVY_FREIGHTER, BORA_HVY_FREIGHTER and GALSPAN_HEAVY_FREIGHTER."""
    k = Kit(fine)
    k.group = "Keel and container frames"
    k.box(DARK, (0, 0, 0), (4, 49, 11.7), 0.37)
    k.box(IRON, (0, 0, 6), (4.76, 44, 2.3), 0.22)
    for i in range(6):
        y = -20 + i * 8
        k.box(IRON, (0, y, 0), (22.14, 0.59, 13.36), 0.095)
        for s in (-1, 1):
            k.box(DARK, (s * 10.96, y, 0), (0.6, 0.84, 12.88))
            k.beam(LIGHT, (s * 1.6, y, 7.3), (s * 10.89, y, 6.32), 0.83, 0.81, 0.08)
            if fine:
                for j in (-1, 0, 1):
                    k.box(OXIDE, (s * 11.3, y, j * 5.8), (0.64, 1.29, 1.38), 0.096)
                    k.drum("Drive", (s * 11.66, y, j * 5.8), 0.138, 0.13, "x", count=8)
            if i < 5:
                for h in (-1, 1):
                    k.group = "Upper holds" if h > 0 else "Lower holds"
                    container(k, s, y + 4, h * 3.3, [OXIDE, LIGHT, IRON, GOLD, OXIDE][(i + h) % 5])
                k.group = "Keel and container frames"
                k.beam(GOLD, (s * 2.18, y, 7.31), (s * 2.18, y + 8, 8.26), 0.42, 0.42)
                k.box(IRON, (s * 2.18, y + 4, 8.17), (0.37, 8, 0.41))
        if i < 5:
            k.box(LIGHT, (0, y + 4, 7.21), (3.38, 7.13, 0.41), 0.07)
            k.digits(f"0{i + 1}", (0, y + 4, 7.43), 2.01, DARK)
    k.group = "Pilot house"
    k.shell(IRON, [(-29, 4.4, -3, 3), (-26, 8, -5, 5), (-22, 8.3, -5.7, 5.66), (-19, 5, -4, 4)], 0.24)
    k.shell(LIGHT, [(-28, 4, 2, 5.1), (-25, 6, 1, 7.65), (-21, 4, 2, 6)], 0.13)
    k.box("Pearl", (0, -29.21, 2.52), (4.8, 0.52, 0.28))
    bridge(k, 0, -29.22, 1.31, 7.42)
    louvers(k, 0, -29.09, -1.04, 5.2, 2.29, 8)
    caution(k, 0, -29.25, -2.57, 5.86, 0.5, 10)
    k.group = "Drive block"
    k.shell(IRON, [(19, 8, -5, 5), (22, 12, -7, 7), (26, 11, -6, 6), (28, 7, -4, 4)], 0.29)
    for s in (-1, 1):
        x = s * 11.32
        k.shell(OXIDE, [(16, 1.51, -2, 2, x), (21, 4, -5.11, 5.11, x), (26, 3.71, -5, 5, x)], 0.23)
        k.shell(LIGHT, [(19, 1, 2, 4, x), (22, 2.69, 3, 6.42, x), (25, 2.44, 3, 6, x)], 0.11)
        for h in (-1, 1):
            thruster(k, x, 30, h * 2.49, 2.18)
            k.box(GOLD, (s * 6.3, -25, h * 1.88), (1.92, 4.23, 1.62), 0.15)
        thruster(k, s * 4, 30, 0, 3)
        k.drum(IRON, (s * 2.92, -24, 7.91), 0.14, 4.13)
        k.drum("Drive", (s * 2.92, -24, 9.99), 0.17, 0.29)
        if fine:
            for j in range(9):
                k.box(IRON, (x, 21.6 + j * 0.42, 6.47 - j * 0.057), (3.51, 0.27, 0.34), 0.045)
                k.box(IRON, (s * 15, 21 + j * 0.53, 0), (0.91, 0.32, 3.66), 0.04)
            k.box(OXIDE, (s * 4, 23, 6.8), (4.78, 4.8, 1.1), 0.19)
            k.vent((s * 4, 23, 7.36), 3.7, 3.7, 9)
            for j in range(5):
                k.box(IRON, (s * 3.95, -24.82 + j * 0.72, 7.21 - j * 0.26), (1.72, 0.51, 0.68), 0.063)
    return k


def magazine(k, x, y):
    """A mine retained between the two rails by breakaway shoes."""
    k.lathe(
        IRON,
        (x, y, 0),
        "z",
        [(-2.14, 0.75), (-1.57, 1.7), (-0.61, 2.13), (0.61, 2.13), (1.57, 1.7), (2.14, 0.75)],
        24,
        0.051,
        False,
    )
    k.drum(GOLD, (x, y, 0), 2.23, 0.82, count=24)
    k.drum(DARK, (x, y, 2), 1.22, 0.43, count=20)
    k.drum("Drive", (x, y, 2.25), 0.83, 0.21, count=16)
    if k.fine:
        for s in (-1, 1):
            k.drum(OXIDE, (x, y, s * 0.67), 2.21, 0.28)
            k.drum(DARK, (x, y, s * 1.11), 1.97, 0.14)
        k.ring(LIGHT, (x, y, 2.31), 1.13, 0.75, 0.2, count=20)
        k.drum(DARK, (x, y, 2.37), 0.48, 0.14)
        for j in range(8):
            a = tau * j / 8
            u, v = cos(a), sin(a)
            k.beam(IRON, (x + u * 1.6, y + v * 1.6, 1.16), (x + u * 2.02, y + v * 2.02, 2.04), 0.29, 0.28)
            k.drum("Drive", (x + u * 2.02, y + v * 2.02, 2.04), 0.14, 0.17, count=8)


@study(1704, 0.23, "ff380a", "7bdeff")
def minelayer_vessel(fine):
    """GENERIC_MINELAYER, BORA_MINELAYER, GALSPAN_MINELAYER and GENERIC_MINETENDER."""
    k = Kit(fine)
    k.group = "Armoured prow"
    k.shell(
        IRON,
        [
            (-18, 2.37, -1.34, 1.27),
            (-13, 6, -2.71, 2.64),
            (-6, 6.81, -3.74, 3.1),
            (-3, 3.2, -3, 3),
            (13, 2.91, -2.41, 2.48),
        ],
        0.19,
    )
    k.shell(LIGHT, [(-15, 1.46, 1, 2.41), (-10, 3, 1, 4.31), (-4, 2.91, 1, 4.56), (1, 2, 1, 3.15)], 0.11)
    bridge(k, 0, -10.93, 3.63, 4.55)
    louvers(k, 0, -18.11, 0, 3.26, 1.65, 6)
    k.box("Pearl", (0, -18.26, 1.06), (2.94, 0.25, 0.15))
    k.shell(OXIDE, [(-3, 2.82, 1, 3.2), (3, 2.59, 1, 4.16), (11, 2.53, 1, 3.76)], 0.18)
    k.drum(IRON, (0, 6, 4.1), 1.86, 0.56, count=16)
    k.ring(GOLD, (0, 6, 4.48), 1.65, 1.22, 0.26, count=16)
    k.drum(DARK, (0, 6, 4.49), 1.19, 0.27, count=16)
    k.digits("09", (0, 6, 4.64), 1.12)
    thruster(k, 0, 15, 0, 2.38)
    for s in (-1, 1):
        x = s * 7
        k.group = "Launch carriage"
        k.shell(
            OXIDE, [(-13, 1.12, -1.31, 1, x), (-8, 3, -3.18, 2.53, x), (-4, 3.13, -3.08, 2.73, x)], 0.21
        )
        k.shell(IRON, [(-11, 1.38, -1, 2, x), (-7, 2.41, -1.3, 3.13, x), (-4, 2.38, -1, 3.12, x)], 0.15)
        k.box(GOLD, (x, -9, 2.74), (2.31, 1.46, 0.62), 0.066)
        k.box("Signal", (x, -13.11, 0.36), (1.42, 0.28, 0.21))
        k.beam(IRON, (s * 4, -9, -1), (s * 12, -5, 0), 3.3, 2.92, 0.15)
        k.beam(IRON, (s * 2, 9, -2.61), (s * 12, 7, -2.52), 2.3, 1.09, 0.12)
        for t in (-1, 1):
            u = x + t * 2.41
            k.box(IRON, (u, 6, -1.51), (0.95, 23, 2.54), 0.11)
            k.box(LIGHT, (u, 6, -0.23), (0.73, 23.42, 0.37), 0.056)
            k.box(GOLD, (u, 16.91, -0.96), (1.18, 1.83, 2.43), 0.11)
            k.box("Drive", (u, 17.86, -0.42), (0.72, 0.14, 0.43))
            if fine:
                for j in range(5):
                    k.box(DARK, (u, -3.81 + j * 4.63, 0.07), (0.84, 1.72, 0.36), 0.039)
                    k.box(GOLD, (u, -3.81 + j * 4.63, 0.28), (0.72, 0.55, 0.15))
        for i in range(4):
            k.group = "Armed canisters"
            magazine(k, x, -1.55 + i * 4.75)
        k.group = "Outboard drive"
        u = s * 12
        k.shell(
            IRON,
            [
                (-8, 0.71, -1, 1, u),
                (-3, 2.04, -2.15, 2.2, u),
                (5, 2.05, -2.36, 2.53, u),
                (9, 1.85, -2, 2, u),
            ],
            0.17,
        )
        k.shell(LIGHT, [(-5, 1, 1, 1.96, u), (2, 1.54, 1, 3.02, u), (6, 1.43, 1, 2.85, u)], 0.12)
        thruster(k, u, 12, 0, 1.86)
        louvers(k, u, -8.11, 0, 1.22, 1.62, 6)
        k.drum(IRON, (s * 1.72, -5, 5.12), 0.08, 2.59)
        k.drum("Drive", (s * 1.72, -5, 6.42), 0.11, 0.21)
        if fine:
            caution(k, x, -13.09, -0.54, 1.72, 0.46, 5)
            for i in range(10):
                k.box(OXIDE, (u + s * 2.07, -2.83 + i * 1.07, 0), (0.31, 0.71, 1.81), 0.064)
                k.box(IRON, (u, -1 + i * 0.68, 2.73 + min(i, 4) * 0.09), (2.22, 0.41, 0.21), 0.038)
            for i in range(5):
                k.box(LIGHT, (s * 2.81, i * 2, 1.32), (0.59, 1.61, 3.84), 0.09)
            k.vent((x, -5.61, 3.16), 2.47, 2.21, 8)
    return k


def shard(k, finish, radius, half, shift=0):
    """Offset hexagonal crowns cut into triangular pavilion facets."""
    rings = []
    for z, r, twist in [
        (-1, 0.046, 0),
        (-0.56, 0.92, 0),
        (0.35, 1, 0.37),
        (0.65, 0.72, 0.58),
        (1, 0.055, 0.86),
    ]:
        ring = []
        for i in range(6):
            a = tau * (i + twist) / 6
            ring.append((shift + radius * r * cos(a), radius * r * sin(a), half * z))
        rings.append(ring)
    faces = [tuple(reversed(range(6))), tuple(range(24, 30))]
    for j in range(4):
        for i in range(6):
            a, b = j * 6 + i, j * 6 + (i + 1) % 6
            faces.extend([(a, b, b + 6), (a, b + 6, a + 6)])
    k.raw(finish, [p for row in rings for p in row], faces)


def crystal_finish(paints, **settings):
    """Map a luminous axial vein and split growth bands onto the cut faces."""
    import bpy
    import numpy as np

    from .finishes import texture

    hardware(paints, **settings)
    shader = paints["Drive"].node_tree.nodes["Principled BSDF"]
    node = shader.inputs["Emission"].links[0].from_node
    old = node.image
    v, u = (np.mgrid[:512, :512] + 0.5) / 512
    u, v = np.minimum(u, 1 - u), np.minimum(v, 1 - v)
    vein = np.exp(-12 * u - 4 * v)
    bands = (0.5 + 0.5 * np.cos(tau * (u * 21 + v * 7))) ** 12
    energy = np.clip(1.42 - 4 * u - 1.72 * v + 0.16 * bands, 0, 1)
    color = np.stack((vein, 0.09 + 0.82 * energy, 0.37 + 0.65 * energy), axis=2)
    node.image = texture("Resonance", color)
    bpy.data.images.remove(old)
    shader.inputs["Emission Strength"].default_value = 6


@study(1705, 0.69, "07216c", "ceffff", finish=crystal_finish)
def mission_core_crystal(fine):
    """COMPUTER_CORE, LASER_CORE, CRYSTAL_WHITE_UNIQUE, KC2_CRYSTAL and VACUUM_TRANSLUCENCY_MODULE."""
    k = Kit(fine)
    k.group = "Resonator"
    shard(k, "Glass", 1.96, 3.12)
    shard(k, "Drive", 1.02, 2.87)
    for i, f in enumerate(facets(k, "Crystal lattice", 6)):
        shard(f, "Signal" if i % 3 else "Drive", 0.19, 1.71 - i * 0.13, 1.24)
        if fine:
            f.beam("Drive", (1.69, 0, -1.74), (1.81, 0.72, 1.09), 0.031, 0.031)
            f.beam("Signal", (1.69, 0, -1.74), (0.06, 0, -3.07), 0.023, 0.023)
    for s in (-1, 1):
        k.group = "Flux coupling"
        k.lathe(
            IRON,
            (0, 0, 0),
            "z",
            [
                (s * z, r)
                for z, r in [
                    (2.84, 0.42),
                    (3.23, 1.28),
                    (3.6, 2.84),
                    (4.22, 3.02),
                    (4.75, 2.42),
                    (5.1, 1.34),
                ]
            ],
            48,
            0.046,
            False,
        )
        for z, r, t, mat in [
            (3.05, 1.11, 0.14, "Drive"),
            (3.37, 2.32, 0.23, OXIDE),
            (3.62, 3.17, 0.19, LIGHT),
            (3.84, 3.07, 0.14, DARK),
            (4.12, 3.23, 0.29, IRON),
            (4.51, 2.83, 0.14, GOLD),
            (4.81, 2.39, 0.22, OXIDE),
            (5, 1.86, 0.17, DARK),
            (5.18, 1.29, 0.26, IRON),
        ]:
            k.drum(mat, (0, 0, s * z), r, t, count=48, bevel=0.025)
        k.ring(LIGHT, (0, 0, s * 5.32), 1.16, 0.87, 0.19, count=36, bevel=0.032)
        k.drum("Drive", (0, 0, s * 5.31), 0.89, 0.12)
        k.drum("Pearl", (0, 0, s * 5.4), 0.63, 0.12, count=12)
        k.ring(OXIDE, (0, 0, s * 2.73), 2.49, 2.28, 0.18, count=48, bevel=0.035)
        k.ring("Drive", (0, 0, s * 2.68), 2.31, 2.18, 0.083, count=48)
        if fine:
            for i, f in enumerate(facets(k, "Pole shoes", 24)):
                f.box(LIGHT if i % 3 == 0 else IRON, (0, -2.67, s * 4.48), (0.56, 0.73, 0.68), 0.051)
                f.drum(DARK, (0, -2.73, s * 4.84), 0.157, 0.094, count=10)
                f.drum(IRON, (0, -2.73, s * 4.9), 0.106, 0.083, count=6)
                f.box("Drive", (0, -3.09, s * 3.87), (0.48, 0.051, 0.082))
                f.beam(IRON, (0, -1.63, s * 3.22), (0, -2.37, s * 2.77), 0.21, 0.19, 0.019)
                f.box(OXIDE, (0, -1.59, s * 5.11), (0.28, 0.44, 0.23), 0.027)
            for j in range(4):
                k.ring(IRON, (0, 0, s * (3.69 + j * 0.11)), 3.18, 2.94, 0.052, count=48)
    # The service opening faces the inspection camera between two supply rails.
    for f in facets(k, "Field cage", 3, 0.75):
        f.drum(OXIDE, (0, -3, 0), 0.37, 7.71, count=16)
        f.box(IRON, (0, -3.23, 0), (0.76, 0.52, 4.33), 0.091)
        f.box(DARK, (0, -3.52, 0), (0.46, 0.12, 3.6), 0.042)
        f.box("Drive", (0, -3.59, 0), (0.15, 0.04, 3.12))
        for s in (-1, 1):
            f.box(LIGHT, (0, -3, s * 3.3), (1.01, 0.86, 1.99), 0.11)
            f.box(GOLD, (0, -3.03, s * 2.52), (1.09, 1.04, 0.41), 0.051)
            f.drum(IRON, (s * 0.46, -2.87, 0), 0.12, 6.41, count=12)
            if fine:
                for i in range(5):
                    f.drum(LIGHT, (s * 0.46, -2.87, (i - 2) * 0.96), 0.151, 0.16, count=12)
                for i in range(6):
                    f.box(IRON, (0, -3.46, s * (2.91 + i * 0.21)), (0.86, 0.19, 0.105), 0.021)
                f.drum(DARK, (0, -3.58, s * 2.5), 0.16, 0.14, "y", count=12)
                f.drum("Signal", (0, -3.66, s * 2.5), 0.093, 0.058, "y", count=12)
    return k


RECIPES["mission_core_crystal"].TILING["Drive"] = 1 / 6
