"""SPCARGO_MEDICAL. Vacuum-jacketed Haven supply tank with replaceable crash cages."""

from math import tau

from .capital import DARK, GOLD, IRON, LIGHT, export_channels, lamp
from .dock import weather
from .parts import Kit
from .relay import block, point

RED = "Vermilion"
TILING = {LIGHT: 0.46, IRON: 0.58, GOLD: 0.7, RED: 0.5}


def dress(paints):
    # Haven's ward ceramic and rescue red, scaled down to individual service hatches.
    weather(
        paints,
        5031,
        {
            LIGHT: ("c9c6bc", 0.44, 0.13, 0.13, 0.30, 0.47),
            IRON: ("686b6d", 0.55, 0.27, 0.22, 0.67, 0.44),
            RED: ("a40e17", 0.42, 0.05, 0.34, 0.25, 0.45),
            GOLD: ("cf8a1c", 0.40, 0.10, 0.40, 0.30, 0.48),
        },
        [],
        1,
    )
    export_channels(paints)
    lamp(paints["Drive"], "ffad4b", 2.8)
    lamp(paints["Signal"], "ff4408", 1.6)


def section(y, r):
    h = 0.71 * r
    return [
        (x, y, z) for x, z in ((r, h), (h, r), (-h, r), (-r, h), (-r, -h), (-h, -r), (h, -r), (r, -h))
    ]


def valve(k, s, t):
    x, z = t * 0.595, s * 0.53
    for mat, d, r, h in (
        (DARK, 2.312, 0.192, 0.11),
        (IRON, 2.38, 0.154, 0.12),
        (GOLD, 2.445, 0.114, 0.075),
        (DARK, 2.49, 0.069, 0.06),
    ):
        k.drum(mat, (x, s * d, z), r, h, "y", count=24)
    k.ring(RED, (x, s * 2.514, z), 0.169, 0.131, 0.052, "y", count=36, bevel=0.008)
    for j in range(3):
        a = tau * j / 3
        dx, _, dz = point(a, 0.15, 0, 0)
        k.beam(RED, (x, s * 2.51, z), (x + dx, s * 2.51, z + dz), 0.032, 0.031)
    k.drum(LIGHT, (x, s * 2.536, z), 0.042, 0.025, "y", count=6)


def ends(k, s):
    k.group = "Bumper and pressure controls"
    k.loft(
        IRON,
        [
            section(s * y, r)
            for y, r in (
                (1.99, 1.16),
                (2.12, 1.23),
                (2.59, 1.23),
                (2.65, 1.17),
                (2.65, 1.01),
                (2.56, 0.936),
                (1.99, 0.936),
            )
        ],
        0.027,
        loop=True,
    )
    k.loft(LIGHT, [section(s * y, 0.92) for y in (2.17, 2.3)], 0.038)
    k.drum(IRON, (0, s * 2.32, 0), 0.473, 0.11, "y", count=48, bevel=0.02)
    k.drum(LIGHT, (0, s * 2.38, 0), 0.377, 0.081, "y", count=48, bevel=0.016)
    for w, h in ((0.576, 0.184), (0.184, 0.576)):
        k.box(RED, (0, s * 2.42, 0), (w, 0.013 if w > h else 0.016, h))
    for t in (-1, 1):
        valve(k, s, t)
        k.box(DARK, (0.605 * t, s * 2.31, -s * 0.48), (0.34, 0.08, 0.43), 0.024)
        if k.fine:
            for j in range(6):
                k.box(IRON, (0.605 * t, s * 2.35, -s * (0.32 + 0.062 * j)), (0.287, 0.052, 0.028))
            for j in range(8):
                k.drum(
                    DARK,
                    point(tau * (j + 0.5) / 16, 0.425 * t, 0, -s * 2.377),
                    0.021,
                    0.016,
                    "y",
                    count=6,
                )
    k.box(DARK, (0, s * 2.326, -s * 0.676), (0.72, 0.09, 0.236), 0.029)
    k.box("Glass", (0, s * 2.379, -s * 0.676), (0.626, 0.04, 0.157), 0.012)
    for j in range(5):
        k.box(
            "Drive" if j < 4 else "Signal",
            (s * (j - 2) * 0.112, s * 2.4, -s * 0.68),
            (0.077, 0.013, 0.064),
            0.005,
        )


def ward(k, a):
    k.group = "Insulated cassettes"
    block(k, a, LIGHT, 1.008, 0, 0, 0.14, 1.45, 1.69, 0.044)
    block(k, a, RED, 1.077, 0, 0, 0.014, 1.054, 0.342)
    block(k, a, RED, 1.078, 0, 0, 0.016, 0.342, 1.054)
    for s in (-1, 1):
        block(k, a, LIGHT, 1, 0, s * 1.486, 0.144, 1.446, 0.995, 0.034)
        block(k, a, RED, 1.04, 0, s * 0.922, 0.093, 1.44, 0.121, 0.012)
        block(k, a, RED, 1.073, 0, s * 1.66, 0.014, 1.422, 0.244)
        block(k, a, "Pearl", 1.076, 0, s * 1.48, 0.012, 1.41, 0.047)
        block(k, a, DARK, 1.215, 0, s * 2.35, 0.096, 1.56, 0.316, 0.04)
        for t in (-1, 1):
            block(k, a, IRON, 1.241, t * 0.525, s * 2.34, 0.123, 0.314, 0.464, 0.036)
            block(k, a, LIGHT, 1.084, t * 0.6, s * 2.65, 0.119, 0.412, 0.046, 0.012)
            if k.fine:
                for d in (0.735, 1.104, 1.894):
                    k.drum(
                        DARK,
                        point(a, 1.084, t * 0.62, s * d),
                        0.034,
                        0.019,
                        "z" if round(a * 4 / tau) % 2 else "x",
                        count=8,
                    )
                k.drum(DARK, point(a, 1.084, t * 0.62, s * 2.674), 0.034, 0.019, "y", count=8)
                block(k, a, DARK, 1.072, t * 0.385, s * 1.232, 0.046, 0.39, 0.292, 0.014)
                for j in range(6):
                    block(k, a, IRON, 1.099, t * (0.246 + 0.055 * j), s * 1.232, 0.031, 0.023, 0.242)
        if k.fine:
            for j in range(12):
                block(k, a, IRON, 1.265, (j - 5.5) * 0.058, s * 2.35, 0.038, 0.029, 0.217)
    a += tau / 8
    block(k, a, IRON, 1.207, 0, 0, 0.156, 0.399, 4.34, 0.042)
    block(k, a, DARK, 1.28, 0, 0, 0.04, 0.246, 4.05, 0.011)
    for s in (-1, 1):
        block(k, a, LIGHT, 1.298, s * 0.074, 0, 0.048, 0.054, 4.12, 0.009)
        block(k, a, RED, 1.289, 0, s * 0.92, 0.093, 0.388, 0.132, 0.012)
        block(k, a, DARK, 1.46, 0, s * 2.366, 0.182, 0.453, 0.506, 0.044)
        block(k, a, GOLD, 1.53, 0, s * 2.37, 0.078, 0.332, 0.098, 0.012)


def build(fine):
    k = Kit(fine)
    k.loft(DARK, [section(y, 1) for y in (-2.26, 2.26)], 0.022)
    for s in (-1, 1):
        ends(k, s)
    for j in range(4):
        ward(k, tau * j / 4)
    if fine:
        k.digits("05", (0, -1.22, 1.076), 0.256, DARK)
        k.digits("05", (0, 1.22, -1.076), 0.256, DARK)
    return k
