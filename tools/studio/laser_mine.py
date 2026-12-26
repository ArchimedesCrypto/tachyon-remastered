"""PIRATE_MINE_HVYLASER. Eight contact probes around a split armoured globe."""

from math import cos, sin, tau

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .industrial import Fixture, hardware
from .parts import Kit

TILING = {IRON: 1.18, LIGHT: 1.12, OXIDE: 1.05, GOLD: 1.3, "Vermilion": 1.25}


def dress(paints):
    hardware(paints, 711, "ff2609", "ffa325")


def probe(k):
    # Local Z follows the probe axis through the pressure hull.
    k.lathe(
        OXIDE,
        (0, 0, 0),
        "z",
        [(1.32, 0.35), (1.63, 0.38), (1.77, 0.29)],
        24,
        loop=False,
    )
    k.drum(DARK, (0, 0, 1.78), 0.267, 0.19)
    k.lathe(
        LIGHT,
        (0, 0, 0),
        "z",
        [(1.82, 0.19), (2.03, 0.19), (2.56, 0.07), (2.84, 0.032)],
        18,
        loop=False,
    )
    k.drum("Vermilion", (0, 0, 1.92), 0.209, 0.13)
    k.drum("Drive", (0, 0, 2.59), 0.074, 0.075, count=12)
    if k.fine:
        for z, r in (
            (1.62, 0.392),
            (1.76, 0.317),
            (1.84, 0.282),
            (2.03, 0.202),
            (2.5, 0.107),
        ):
            k.drum(IRON, (0, 0, z), r, 0.046, bevel=0.008)
        for i in range(10):
            a = tau * i / 10
            k.drum("Pearl", (cos(a) * 0.31, sin(a) * 0.31, 1.73), 0.024, 0.042, count=6)


def casing(k, sign, index):
    # Mitred gores with a reveal at the equator for the sensor belt.
    def gore(mat, rows, width=0.253):
        k.loft(
            mat,
            [
                [(r * sin(a), -r * cos(a), z * sign) for a in (-width, 0, width)]
                + [
                    (r * sin(a) * 0.78, -r * cos(a) * 0.78, z * sign)
                    for a in (width, 0, -width)
                ]
                for z, r in rows
            ],
            0.012 if len(rows) > 2 else 0,
        )

    gore(
        IRON if index % 3 else OXIDE,
        [(0.32, 1.61), (0.67, 1.54), (1.14, 1.23), (1.47, 0.82), (1.56, 0.51)],
    )
    gore("Vermilion", [(0.37, 1.632), (0.57, 1.593)])
    if k.fine:
        gore(GOLD, [(0.59, 1.586), (0.637, 1.577)])
        gore(LIGHT, [(1.435, 0.893), (1.49, 0.824)], 0.224)
        for x in (-0.29, 0.29):
            k.drum(LIGHT, (x, -1.547, sign * 0.351), 0.032, 0.119, "y", count=8)
        for j in range(4 if index % 3 == 0 else 0):
            z = 0.76 + j * 0.077
            k.box(
                DARK,
                (0, -1.54 + (z - 0.67) * 0.66, sign * z),
                (0.36 - j * 0.026, 0.057, 0.042),
            )
        for t in (-1, 1):
            k.drum(DARK, (t * 0.145, -1.032, sign * 1.307), 0.039, 0.113, "y", count=8)
            k.drum(LIGHT, (t * 0.145, -1.085, sign * 1.307), 0.024, 0.044, "y", count=6)
        k.box(OXIDE, (0, -1.565, sign * 0.19), (0.716, 0.12, 0.125), 0.021)
        for x in (-0.28, 0.28):
            k.box("Pearl", (x, -1.637, sign * 0.19), (0.048, 0.035, 0.076))


def emitter(k, x):
    k.group = "Laser projectors"
    k.lathe(
        IRON,
        (x, 0, 0),
        "y",
        [(-2.29, 0.22), (-1.88, 0.247), (-1.57, 0.34), (-0.79, 0.39)],
        32,
        loop=False,
    )
    k.drum(OXIDE, (x, -1.44, 0), 0.4, 0.4, "y", 0.04)
    k.drum(GOLD, (x, -1.72, 0), 0.333, 0.108, "y")
    k.ring(LIGHT, (x, -2.25, 0), 0.277, 0.195, 0.27, "y")
    k.drum(DARK, (x, -2.316, 0), 0.198, 0.075, "y")
    k.drum("Drive", (x, -2.36, 0), 0.137, 0.03, "y")
    if k.fine:
        k.ring(DARK, (x, -2.376, 0), 0.098, 0.059, 0.013, "y")
        k.drum("Signal", (x, -2.38, 0), 0.055, 0.012, "y")
        for i in range(6):
            k.drum(DARK, (x, -1.815 - i * 0.055, 0), 0.311 - i * 0.009, 0.031, "y")
        for i in range(12):
            a = tau * i / 12
            k.drum(
                IRON,
                (x + 0.235 * cos(a), -2.38, 0.235 * sin(a)),
                0.019,
                0.04,
                "y",
                count=6,
            )


def build(fine):
    k = Kit(fine)
    k.lathe(
        DARK,
        (0, 0, 0),
        "z",
        [
            (-1.54, 0.51),
            (-1.11, 1.19),
            (-0.55, 1.5),
            (-0.3, 1.56),
            (0.3, 1.56),
            (0.55, 1.5),
            (1.11, 1.19),
            (1.54, 0.51),
        ],
        48,
        loop=False,
    )
    for s in (-1, 1):
        k.group = "Polar locks"
        k.drum(OXIDE, (0, 0, s * 1.516), 0.58, 0.25, count=36)
        k.ring(LIGHT, (0, 0, s * 1.63), 0.464, 0.33, 0.124, count=36)
        k.drum(DARK, (0, 0, s * 1.655), 0.33, 0.066)
        k.drum("Signal", (0, 0, s * 1.69), 0.207, 0.04)
        k.drum("Pearl", (0, 0, s * 1.716), 0.079, 0.021)
        if fine:
            for j in range(12):
                a = tau * j / 12
                k.drum(
                    DARK,
                    (0.395 * cos(a), 0.395 * sin(a), s * 1.692),
                    0.026,
                    0.019,
                    count=6,
                )
        for i in range(12):
            casing(Fixture(k, "Fragment jackets", i * tau / 12), s, i)
        for i in range(4):
            probe(
                Fixture(
                    k,
                    "Contact sensors",
                    tau * (i + 0.5) / 4,
                    0.91 if s > 0 else tau / 2 - 0.91,
                )
            )
        emitter(k, s * 1.08)
    for i in range(8):
        if i in (1, 7):
            continue
        eye = Fixture(k, "Ranging optics", i * tau / 8)
        r = 0.47 if i == 0 else 0.246
        eye.drum(IRON, (0, -1.554, 0), r, 0.31, "y", 0.022, 36)
        eye.ring(OXIDE, (0, -1.712, 0), r * 0.94, r * 0.72, 0.11, "y", count=36)
        eye.drum("Drive", (0, -1.729, 0), r * 0.72, 0.055, "y", count=36)
        eye.drum("Signal", (0, -1.765, 0), r * 0.36, 0.026, "y")
        eye.lathe(
            "Glass",
            (0, -1.76, 0),
            "y",
            [(0, r * 0.74), (-0.067, r * 0.57), (-0.091, r * 0.23)],
            36,
            loop=False,
        )
        if fine:
            eye.ring(DARK, (0, -1.763, 0), r * 0.539, r * 0.349, 0.024, "y", count=36)
            eye.ring(LIGHT, (0, -1.774, 0), r * 0.429, r * 0.39, 0.017, "y", count=36)
            for j in range(16):
                a = tau * j / 16
                eye.drum(
                    DARK,
                    (r * 0.628 * cos(a), -1.763, r * 0.628 * sin(a)),
                    r * 0.041,
                    0.023,
                    "y",
                    count=8,
                )
            for j in range(8):
                a = tau * j / 8
                eye.drum(
                    "Pearl",
                    (r * 0.83 * cos(a), -1.772, r * 0.83 * sin(a)),
                    r * 0.055,
                    0.027,
                    "y",
                    count=6,
                )
    return k
