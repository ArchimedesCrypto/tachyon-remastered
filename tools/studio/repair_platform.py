"""PLAYER_REPAIR_PLATFORM. Open approach, travelling repair arms and tank saddles."""

from .capital import DARK, GOLD, IRON, LIGHT, OXIDE
from .industrial import caution, hardware
from .parts import Kit

TILING = {IRON: 0.24, LIGHT: 0.26, OXIDE: 0.27, GOLD: 0.31}


def dress(paints):
    hardware(paints, 1008, "39ed86", "ff9e30")


def runway(k):
    k.group = "Landing cradle"
    k.box(DARK if k.fine else IRON, (0, 0, -1.66), (24, 40, 1.18), 0.2)
    if not k.fine:
        k.box(IRON, (0, 0, -0.94), (23.7, 39.9, 0.276))
    k.box(IRON, (0, 0, -4.87), (17, 38, 0.72), 0.16)
    for i in range(9):
        y = -18.8 + i * 4.7
        k.beam(OXIDE, (-13, y, -2.11), (13, y, -2.11), 0.78, 0.7, 0.07)
        for s in (-1, 1):
            k.beam(LIGHT, (s * 7.7, y, -4.91), (s * 13.45, y, -2.22), 0.61, 0.58, 0.056)
            if k.fine:
                k.box(IRON, (s * 8.1, y, -4.9), (1.48, 1.44, 1.01), 0.112)
                k.drum(OXIDE, (s * 5.5, y, -3.19), 0.58, 2.83)
    for s in (-1, 1):
        k.drum(OXIDE, (s * 4, 0, -3.61), 1.32, 38, "y")
        k.box(LIGHT, (0, s * 19.59, -2.39), (22.5, 0.94, 0.86), 0.125)
        for i in range(6):
            x = (i - 2.5) * 3.61
            k.beam(
                IRON, (x - 1.83, s * 19, -4.74), (x + 1.83, s * 19, -2.21), 0.42, 0.38
            )
        k.box(GOLD, (s * 7.42, 0, -0.77), (0.34, 39.7, 0.09))
        for j in range(10):
            y = -18 + 4 * j
            k.box("Pearl", (s * 6.92, y, -0.767), (0.13, 2.8, 0.081))
            k.box(OXIDE, (s * 10.91, y, -0.69), (1.61, 3.81, 0.47), 0.073)
            k.box(DARK, (s * 10.91, y, -0.41), (1.2, 2.76, 0.28), 0.06)
            k.box("Drive", (s * 10.91, y, -0.242), (0.45, 2.23, 0.094))
            if k.fine:
                for t in (-1, 1):
                    k.box(IRON, (s * 10.91, y + t * 0.78, -0.17), (0.88, 0.094, 0.096))
                k.vent((s * 9.06, y, -0.8), 1.44, 2.78, 10)
        for y in (-17.5, -14.8, 14.8, 17.5):
            k.beam(GOLD, (s * 3, y - 1, -0.76), (0, y + 0.66, -0.76), 0.53, 0.098)
    if k.fine:
        for i in range(-3, 4):
            for j in range(10):
                y = -18 + j * 4
                x = i * 3.36
                k.box(
                    LIGHT if (i + 3 * j) % 7 == 1 else IRON,
                    (x, y, -1),
                    (3.3, 3.94, 0.367),
                    0.051,
                )
                for t in (-1, 1):
                    k.box(DARK, (x + 1.32 * t, y + 1.68, -0.806), (0.38, 0.079, 0.032))
                    k.drum(
                        OXIDE, (x + 1.39 * t, y - 1.68, -0.819), 0.076, 0.056, count=6
                    )
        k.digits("08", (0, -10.39, -0.79), 3.53)
    k.ring(GOLD, (0, 0, -0.746), 6.18, 5.71, 0.11, count=48)
    k.ring("Pearl", (0, 0, -0.741), 5.38, 5.26, 0.113, count=48)
    k.drum(DARK, (0, 0, -0.796), 4.64, 0.136, count=48)
    k.drum(OXIDE, (0, 0, -0.724), 4.36, 0.144, count=36)
    k.drum(IRON, (0, 0, -0.659), 3.68, 0.118, count=36)
    for dx, dy in ((1, 4.82), (4.82, 1)):
        k.box(GOLD, (0, 0, -0.56), (dx, dy, 0.098))
    caution(k, 0, -20.07, -2.34, 12, 0.6, 14)


def tank(k, s, y):
    k.group = "Propellant saddles"
    x = s * 15.54
    k.lathe(
        LIGHT,
        (x, y, 0),
        "y",
        [
            (-6.4, 0.77),
            (-5.88, 1.64),
            (-5.31, 1.93),
            (5.31, 1.93),
            (5.88, 1.64),
            (6.4, 0.77),
        ],
        36,
        loop=False,
    )
    for t in (-1, 1):
        k.drum(IRON, (x, y + t * 6.37, 0), 0.95, 0.54, "y", 0.076)
        k.drum(DARK, (x, y + t * 6.69, 0), 0.638, 0.26, "y")
        k.drum("Signal", (x, y + t * 6.84, 0), 0.27, 0.096, "y")
        k.drum(GOLD, (x, y + t * 4.72, 0), 2.01, 0.8, "y")
        k.drum(OXIDE, (x, y + t * 3.41, 0), 2.17, 0.58, "y", 0.064)
        k.box(IRON, (x, y + t * 3.41, -1.97), (4.36, 0.89, 0.89), 0.092)
        k.beam(
            OXIDE,
            (12.84 * s, y + t * 3.41, -2.36),
            (x + 1.51 * s, y + t * 3.41, -2.38),
            1.2,
            0.58,
            0.08,
        )
        k.beam(
            IRON,
            (12.86 * s, y + t * 3.41, -2.49),
            (x + 1.82 * s, y + t * 3.41, -0.65),
            0.95,
            0.46,
            0.048,
        )
        if k.fine:
            k.drum(IRON, (14.28 * s, y + t * 5.77, 1.02), 0.183, 2.65, "x")
            k.drum(OXIDE, (13.36 * s, y + t * 5.77, 0.42), 0.22, 1.5)
            k.drum(GOLD, (13.36 * s, y + t * 5.77, 1.04), 0.302, 0.34)
            for u in (-1, 1):
                k.drum(
                    DARK, (x, y + t * 3.41 + u * 0.36, 0), 2.014, 0.136, "y", count=36
                )
            k.box(OXIDE, (x + 2.11 * s, y + t * 3.41, 0), (0.445, 1.19, 1.41), 0.09)
    if k.fine:
        for z in (-0.51, 0.51):
            k.drum(IRON, (x + 1.92 * s, y, z), 0.136, 10.85, "y")
        k.box(IRON, (x, y, 1.92), (1.18, 4.56, 0.276), 0.054)
        k.vent((x, y, 2.07), 0.81, 3.77, 12)


def crane(k, s, y):
    k.group = "Port manipulator" if s > 0 else "Starboard manipulator"
    # A sliding collar carries a pinned boom and a telescoping tool holder.
    shoulder = (11.9 * s, y, 10.88)
    elbow = (6.52 * s, y, 12.37)
    wrist = (s * (4.27 if s > 0 else 2.18), y, 8.83 if s > 0 else 10.36)
    k.box(OXIDE, shoulder, (2.93, 4.41, 2.78), 0.236)
    k.beam(GOLD, shoulder, elbow, 1.48, 1.51, 0.106)
    k.beam(IRON, elbow, wrist, 1.15, 1.19, 0.089)
    for x, b, z in (shoulder, elbow, wrist):
        k.drum(DARK, (x, b, z), 1.096, 1.94, "y", 0.074)
        k.drum(GOLD, (x, b, z), 0.887, 2.14, "y", 0.071)
        k.drum(IRON, (x, b, z), 0.56, 2.39, "y", 0.038)
        if k.fine:
            k.drum(LIGHT, (x, b, z), 0.29, 2.51, "y", count=8)
    x, b, z = wrist
    k.drum(LIGHT, (x, b, z - 1.52), 0.462, 2.26)
    k.drum(OXIDE, (x, b, z - 2.82), 0.744, 1.24, bevel=0.1)
    k.drum("Signal", (x, b, z - 3.46), 0.439, 0.205)
    for t in (-1, 1):
        k.beam(
            IRON, (x + t * 0.611, b, z - 2.95), (x + t * 0.93, b, z - 3.97), 0.29, 0.38
        )
        k.beam(
            GOLD, (x + t * 0.93, b, z - 3.94), (x + t * 0.53, b, z - 4.49), 0.28, 0.32
        )
        if k.fine:
            k.beam(
                LIGHT,
                (11.33 * s, y + t * 0.79, 10.11),
                (6.36 * s, y + t * 0.79, 11.51),
                0.23,
                0.23,
            )
            k.beam(
                OXIDE,
                (11.33 * s, y + t * 0.79, 10.11),
                (8.35 * s, y + t * 0.79, 10.96),
                0.418,
                0.396,
            )
            k.beam(
                GOLD,
                (6.54 * s, y + t * 0.63, 12.37),
                (x, y + t * 0.63, z),
                0.124,
                0.271,
            )
            k.drum(IRON, (x + t * 0.93, b, z - 3.97), 0.25, 0.44, "y")
    if k.fine:
        # Feed hose sags under the boom, returning to the wrist swivel.
        hose = [
            (10.7 * s, y, 10.2),
            (9.27 * s, y, 9.43),
            (7.9 * s, y, 9.34),
            (6.35 * s, y, 9.79),
            (x, y, z),
        ]
        for start, end in zip(hose, hose[1:]):
            k.beam(DARK, start, end, 0.214, 0.21)
        k.drum(GOLD, (x, y, z - 2.51), 0.772, 0.253)
        k.drum(DARK, (x, y, z - 3.26), 0.753, 0.118)
        caution(k, 11.9 * s, y - 2.22, 10.96, 2.34, 1.53, 4)
        for j in range(4):
            k.drum(DARK, (x, b, z - 1.19 - j * 0.22), 0.541, 0.12)


def gantry(k, s):
    k.group = "Runway truss"
    x = 12.27 * s
    k.box(OXIDE, (x, 0, -1.31), (2.48, 39, 3.11), 0.23)
    k.box(IRON, (x, 1.5, 10.49), (1.61, 30.31, 1.61), 0.146)
    k.box(GOLD, (x, 1.5, 11.27), (1.84, 30.58, 0.42), 0.074)
    k.box("Signal", (x, -13.77, 11.14), (1.28, 0.118, 0.37))
    k.box(IRON, (x, -19.46, -1.3), (2.18, 0.411, 2.76), 0.136)
    k.box(DARK, (x, -19.69, -1.3), (1.63, 0.21, 2.1), 0.064)
    for z in (-1.82, -1.29, -0.76):
        k.box("Drive", (x, -19.83, z), (1.28, 0.126, 0.269))
    if k.fine:
        for j in range(13):
            y = -18 + j * 3
            k.box(IRON, (x, y, 0.205), (1.95, 2.87, 0.243), 0.063)
            for t in (-1, 1):
                k.drum(LIGHT, (x + 0.73 * t, y - 1, 0.338), 0.098, 0.089, count=6)
    for y in (-10, 12):
        k.box(IRON, (x, y, 5.14), (1.75, 2.72, 10.62), 0.162)
        k.box(OXIDE, (x, y, 1.06), (2.59, 4.36, 2.73), 0.21)
        k.box(GOLD, (x, y, 8.57), (1.94, 2.93, 1.12), 0.065)
        for t in (-1, 1):
            k.beam(LIGHT, (x, y + t, 5.42), (x, y + 4.33 * t, 10.45), 0.84, 0.75, 0.064)
            k.beam(OXIDE, (x, y + t, 4.99), (x, y + 4.81 * t, 0.1), 0.68, 0.73, 0.059)
        if k.fine:
            for t in (-1, 1):
                k.drum(OXIDE, (x + s * 0.94, y + t * 0.86, 5.61), 0.195, 6.9)
                k.box(DARK, (x, y + t * 1.391, 5.32), (1.3, 0.167, 4.76))
                for j in range(9):
                    k.box(
                        LIGHT, (x, y + t * 1.52, 3.55 + j * 0.452), (1.07, 0.235, 0.15)
                    )
            k.box("Signal", (x + s * 0.976, y, 6.19), (0.146, 0.426, 3.39))
            k.box(DARK, (x, y, 11.71), (1.59, 2.38, 0.59), 0.092)
            k.drum("Signal", (x, y, 12.19), 0.288, 0.462)
    if k.fine:
        for i in range(12):
            y = -12.15 + i * 2.47
            k.box(DARK, (x + s * 0.8, y, 10.43), (0.17, 2.28, 1.13))
            k.beam(
                LIGHT,
                (x + s * 0.929, y - 1, 10.02),
                (x + s * 0.929, y + 1, 10.89),
                0.189,
                0.21,
            )
            k.box(IRON, (x, y, 11.54), (1.22, 2.34, 0.18), 0.044)
            k.box("Signal", (x, y, 9.63), (0.67, 1.38, 0.18))
    for y in (-9.4, 9.4):
        tank(k, s, y)
    crane(k, s, -4.7 if s < 0 else 5.41)


def build(fine):
    k = Kit(fine)
    runway(k)
    for s in (-1, 1):
        gantry(k, s)
    k.group = "Control bridge"
    k.box(OXIDE, (0, 12, 10.56), (24, 2.4, 1.59), 0.165)
    k.box(IRON, (0, 12, 11.17), (10.27, 4.21, 3.21), 0.271)
    k.box(DARK, (0, 9.89, 11.39), (9.37, 0.351, 1.41), 0.116)
    k.box("Glass", (0, 9.679, 11.39), (9, 0.124, 1.15))
    for j in range(-4, 5):
        k.box("Signal", (j, 9.603, 11.49), (0.762, 0.093, 0.28))
    caution(k, 0, 9.82, 10.19, 8.94, 0.586, 12)
    for s in (-1, 1):
        k.beam(GOLD, (s * 12.34, 12, 5), (s * 7.86, 12, 10.48), 1.19, 0.86, 0.081)
        k.box("Drive", (s * 8.34, 10.75, 10.55), (3.01, 0.19, 0.39))
        if fine:
            k.vent((s * 2.54, 12, 12.786), 3.62, 2.51, 9)
            for i in range(8):
                k.box(DARK, (s * (0.5 + i * 0.594), 14.123, 11.27), (0.275, 0.19, 1.93))
    return k
