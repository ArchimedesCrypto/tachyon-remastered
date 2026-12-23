"""Europa departures, south observation lounge. Original metre-scale station set."""

from math import cos, sin, tau

from .concourse import cabinet, point, portal, screen
from .parts import Kit

LOCK = (-3.22, 14.66, 3.53)
EXIT = (-6.51, 11.85)
# Shared positions of the metal sign holders and the Cycles lettering.
SIGNS = (
    ("TRANSIT", 76, 172, 11.13, 0.345),
    ("HANGAR   03", 216, 121, 13.93, 0.394),
    ("EUROPA", 98, 67, 11.01, 0.768),
    ("ORBITAL    TERMINAL", 97, 86, 11.002, 0.217),
)
# Permanent screens in the lounge. Live UI and mouse coordinates are in
# the station's 640 by 480 layout, independent of display resolution.
CABINETS = {
    "News": (292, 51, 5.27, 49, 50),
    "Settings": (410, 58, 5.27, 41, 40),
    "Traffic": (357, 51, 5.27, 33, 36),
    "Map": (269, 245, 4.68, 83, 56),
    "Contracts": (398, 327, 3.019, 77, 66),
    "Pilot": (218, 384, 2.876, 84, 77),
    "Beacon": (385, 183, 7.28, 25, 36),
    "Status": (364, 222, 6.82, 27, 33),
    "Power": (444, 232, 6.91, 33, 44),
    "Guidance": (555, 190, 8.03, 23, 26),
}


def walkways(k):
    k.group = "Pressure deck"
    k.box("Rubber", (0, 9.5, -0.18), (25, 19, 0.3))
    for row in range(14):
        for col in range(-6, 7):
            x, y = col * 1.63, 0.65 + row * 1.294
            finish = ("Deck", "Iron", "Deck", "Steel")[(row + abs(col) // 2) % 4]
            k.box(finish, (x, y, -0.044), (1.607, 1.276, 0.086), 0.017)
            for dx in (-0.61, 0.61):
                k.box("Rubber", (x + dx, y - 0.492, 0), (0.19, 0.05, 0.009), 0.004)
    for side in (-1, 1):
        for col in (1.67, 4.31):
            for j in range(11):
                x, y = col * side, 1.4 + j * 1.31
                k.box("Aluminium", (x, y, 0.006), (0.188, 1.29, 0.019), 0.005)
                k.box("Charcoal", (x, y, 0.019), (0.136, 1.283, 0.014), 0.004)
                k.box("Ice" if side > 0 else "White", (x, y, 0.03), (0.03, 0.86, 0.009))
                for dx in (-1, 1):
                    k.box("Ochre", (x + 0.162 * dx, y, 0.002), (0.039, 1.27, 0.005))
    k.group = "Flight stairs"
    for i in range(7):
        x, y, z = LOCK[0], 10.58 + i * 0.475, 0.147 * (i + 1)
        k.box("Charcoal", (x, y, z * 0.5), (3.78, 0.485, z), 0.024)
        k.box("Aluminium", (x, y, z), (3.69, 0.48, 0.082), 0.014)
        k.box("Rubber", (x, y - 0.105, z + 0.042), (3.38, 0.081, 0.017))
        for s in (-1, 1):
            k.box("Ice", (x + 1.43 * s, y - 0.25, z - 0.036), (0.44, 0.024, 0.04))
    k.box("Steel", (LOCK[0], 14.62, 0.52), (4.08, 2.07, 1.04), 0.026)
    for s in (-1, 1):
        x = LOCK[0] + s * 1.798
        for j in range(4):
            k.box(
                "Nickel",
                (x, 10.58 + j * 0.95, 0.661 + j * 0.294),
                (0.11, 0.11, 1.06),
                0.012,
            )
        k.beam("Steel", (x, 10.51, 1.164), (x, 13.59, 2.116), 0.161, 0.142, 0.021)
        k.beam("Ice", (x, 10.51, 1.233), (x, 13.59, 2.187), 0.041, 0.044)


def airlocks(k):
    """Front lift on the left. The flight tube sits one deck above it."""
    x, y = EXIT
    k.group = "Elevator shaft"
    k.box("Charcoal", (-7.8, 13.8, 4), (7.11, 1.43, 8.7), 0.09)
    for i in range(9):
        k.box("Steel", (x, y + 1.018, 4.26 + i * 0.367), (4.67, 0.44, 0.32), 0.025)
    portal(k, x, y, "Passenger lift", "Amber")
    for s in (-1, 1):
        k.box("Aluminium", (x + s * 1.915, y + 0.321, 3.03), (0.235, 0.87, 6.05), 0.081)
        k.box("Copper", (x + s * 1.915, y - 0.126, 2.96), (0.111, 0.05, 5.81), 0.011)
    screen(k, "Charcoal", 76, 172, 11.18, 84, 18.7, 0.31, 0.038)
    screen(k, "Amber", 76, 182, 11.17, 48, 1.6)
    # Enamel maker's panel. Leave the top edge clear of the station menu.
    screen(k, "Nickel", 98, 69, 11.23, 176, 71, 0.4, 0.098)
    screen(k, "Rubber", 98, 69, 11.137, 171, 67, 0.22, 0.089)
    screen(k, "Glass", 98, 69, 11.062, 166, 61, 0.16, 0.065)
    for s in (-1, 1):
        screen(k, "Ice", 98 + 71 * s, 69, 11.04, 1.84, 36.7)
        for j in range(5):
            screen(k, "Copper", 98 + s * (59 - j * 4), 47, 11.037, 2.33, 1.61)

    k.group = "Flight lock"
    x, y, z = LOCK
    k.box("Iron", (-4.63, y + 1.86, 3.48), (9.7, 0.64, 7.9), 0.046)
    k.drum("Rubber", (x, y + 0.83, z), 2.69, 1.54, "y", 0.047, 96)
    for finish, outer, inner, depth, length in (
        ("Steel", 2.83, 2.42, 0.18, 0.95),
        ("Aluminium", 2.78, 2.577, -0.253, 0.54),
        ("Rubber", 2.575, 2.52, -0.19, 0.44),
        ("Ochre", 2.502, 2.346, -0.26, 0.23),
        ("Ice", 2.335, 2.272, -0.30, 0.21),
        ("Steel", 2.266, 2.015, -0.07, 0.24),
        ("Nickel", 2.011, 1.89, 0.036, 0.15),
    ):
        k.ring(finish, (x, y + depth, z), outer, inner, length, "y", 0.017, 112)
    for i in range(36):
        a = tau * (i + 0.5) / 36
        c, s = cos(a), sin(a)
        k.drum(
            "Charcoal",
            (x + c * 2.673, y - 0.55, z + s * 2.673),
            0.043,
            0.075,
            "y",
            count=12,
        )
        if i % 3 == 1:
            k.beam(
                "Steel",
                (x + c * 2.38, y - 0.48, z + s * 2.38),
                (x + c * 2.91, y - 0.48, z + s * 2.91),
                0.197,
                0.233,
                0.031,
            )
            k.drum(
                "Ice",
                (x + c * 2.67, y - 0.60, z + s * 2.67),
                0.032,
                0.029,
                "y",
                count=16,
            )
    k.group = "Retracting iris"
    for i in range(9):
        a = tau * i / 9

        def radial(r, arc, depth):
            return x + cos(a + arc) * r, y + depth, z + sin(a + arc) * r

        k.loft(
            "Steel" if i % 3 else "Nickel",
            [
                [
                    radial(0.49, 0.0, h),
                    radial(1.98, 0.36, h),
                    radial(1.98, 1.045, h),
                    radial(0.49, 0.68, h),
                ]
                for h in (-0.008, 0.07)
            ],
            0.016,
        )
        k.beam(
            "Charcoal",
            radial(0.72, 0.18, -0.021),
            radial(1.87, 0.46, -0.021),
            0.072,
            0.04,
            0.006,
        )
    k.drum("Charcoal", (x, y - 0.06, z), 0.604, 0.14, "y", 0.026, 48)
    k.ring("Ice", (x, y - 0.142, z), 0.434, 0.39, 0.073, "y", 0.007, 52)
    k.drum("Nickel", (x, y - 0.112, z), 0.294, 0.074, "y", 0.019, 12)
    screen(k, "Charcoal", 216, 121, 13.98, 113, 19.7, 0.4, 0.06)
    screen(k, "Ice", 216, 131.6, 13.958, 77, 1.37)


def gallery(k):
    k.group = "Glazed gallery"
    # The full-height bay is open to the distant Jovian surface in the render.
    k.box("Charcoal", (5.14, 15.65, 0.73), (10.57, 1.95, 1.48), 0.082)
    k.box("Nickel", (5.14, 14.76, 1.52), (10.61, 0.69, 0.177), 0.025)
    k.box("Ochre", (5.14, 14.568, 1.424), (10.58, 0.28, 0.091), 0.014)
    k.box("Ice", (5.14, 14.351, 1.542), (10.31, 0.064, 0.047))
    for x in (0.014, 6.982, 10.079):
        k.box("Steel", (x, 15.12, 4.35), (0.28, 1.176, 6.233), 0.074)
        k.box("Aluminium", (x, 14.49, 4.35), (0.173, 0.18, 6.224), 0.039)
        for z in (1.96, 5.96):
            k.box("Charcoal", (x, 14.41, z), (0.425, 0.362, 0.681), 0.037)
            k.box("Ice", (x, 14.218, z), (0.087, 0.051, 0.326))
    for x in (0.2, 6.82, 9.898):
        s = 1 if x < 5 else -1
        for y, width, finish in ((15.2, 0.29, "Charcoal"), (14.8, 0.132, "Aluminium")):
            k.beam(finish, (x, y, 3.35), (x + s * 1.53, y, 1.58), width, width, 0.023)
            k.beam(finish, (x, y, 5.59), (x + s * 1.66, y, 7.18), width, width, 0.023)
    for i in range(11):
        x = 0.46 + i * 0.926
        k.box("Steel", (x, 14.416, 0.734), (0.878, 0.147, 1.235), 0.045)
        for j in range(6):
            k.box("Rubber", (x, 14.326, 0.438 + j * 0.108), (0.71, 0.055, 0.052), 0.009)
    k.group = "Overhead trusses"
    k.box("Rubber", (0, 9.36, 7.34), (22, 15.41, 0.39), 0.054)
    for j in range(6):
        y = 4.42 + 1.928 * j
        k.box("Iron", (0, y, 7.021), (20.68, 1.889, 0.369), 0.053)
        for i in (-2, -1, 0, 1, 2):
            x = i * 3.86
            k.box("Steel", (x, y, 6.785), (3.707, 1.63, 0.16), 0.044)
            k.box("Charcoal", (x, y - 0.132, 6.656), (2.869, 0.422, 0.181), 0.029)
            k.box("White", (x, y - 0.139, 6.537), (2.66, 0.16, 0.064), 0.023)
        k.box("Aluminium", (0, y + 0.944, 6.757), (20.65, 0.217, 0.637), 0.038)
        for s in (-1, 1):
            if s < 0 and j >= 2:
                continue
            k.beam(
                "Steel",
                (s * 4.62, y + 0.87, 6.636),
                (s * 8.97, y + 0.87, 3.16),
                0.526,
                0.47,
                0.065,
            )
    k.group = "Far service pier"
    # Lights in the distance give the window a second plane of focus.
    k.box("Iron", (12.5, 36.63, 1.41), (22.85, 1.77, 0.416), 0.067)
    for i in range(16):
        x = 4.71 + 1.187 * i
        k.box("Steel", (x, 36.09, 2.41), (0.129, 0.32, 2.38), 0.036)
        k.beam("Nickel", (x, 36.09, 1.434), (x + 1.182, 36.09, 3.338), 0.082, 0.091)
        if i % 2 == 0:
            k.drum("Amber", (x, 36.09, 3.75), 0.083, 0.237)
    k.box("Aluminium", (12.5, 36.09, 3.421), (22.85, 0.213, 0.178), 0.036)
    for j in range(3):
        x, y, h = 11.21 + 1.21 * j, 35.8 + 1.13 * j, 6.55 - j * 0.814
        k.drum("Nickel", (x, y, h / 2), 0.41, h, count=32)
        for z in (0.73, h * 0.85, h - 0.13):
            k.ring("Charcoal", (x, y, z), 0.536, 0.32, 0.287, count=24)
        k.ring("White", (x, y, h - 0.363), 0.495, 0.342, 0.08, count=24)
    k.group = "Walkway rail"
    for x in (-3.34, 3.37):
        for i in range(5):
            y = 5.1 + i * 1.21
            k.box("Steel", (x, y, 0.58), (0.123, 0.178, 1.171), 0.027)
            k.box("Charcoal", (x, y, 0.147), (0.298, 0.337, 0.294), 0.025)
            k.box("Copper", (x, y, 0.922), (0.174, 0.207, 0.089), 0.013)
        for z, thickness, metal in (
            (0.62, 0.061, "Aluminium"),
            (1.203, 0.13, "Nickel"),
        ):
            k.drum(metal, (x, 7.45, z), thickness * 0.5, 5.052, "y", 0.009, 16)


def consoles(k):
    k.group = "Bridge table"
    # Cantilever the desk over the central spine and divide it into two
    # workstations. Use copper inlays for the handholds on the near side.
    outline = [
        (-1.73, 3.48),
        (-1.48, 3.224),
        (0.98, 3.224),
        (1.422, 3.581),
        (1.566, 4.962),
        (0.991, 5.539),
        (-1.32, 5.539),
        (-1.724, 5.16),
    ]
    for material, z, h, bevel in (
        ("Iron", 0.734, 0.383, 0.048),
        ("Copper", 1.12, 0.044, 0.01),
        ("Ivory", 1.17, 0.291, 0.068),
        ("Charcoal", 1.462, 0.086, 0.017),
        ("Steel", 1.552, 0.063, 0.014),
    ):
        k.plate(material, outline, z, z + h, bevel)
    k.box("Charcoal", (-0.09, 4.347, 0.47), (1.914, 1.485, 0.913), 0.089)
    for s in (-1, 1):
        k.box(
            "Aluminium", (-0.14 + 1.122 * s, 4.375, 0.487), (0.372, 1.74, 0.923), 0.065
        )
        k.box("Steel", (-0.14 + 1.124 * s, 4.318, 0.097), (0.589, 1.829, 0.18), 0.036)
        k.box("Ochre", (-0.14 + 1.122 * s, 3.495, 0.537), (0.147, 0.095, 0.651), 0.02)
    # The navigator's screen sits above a sunken circular repeater.
    for finish, r, z, length in (
        ("Rubber", 0.554, 1.64, 0.105),
        ("Nickel", 0.512, 1.698, 0.071),
        ("Glass", 0.466, 1.749, 0.048),
    ):
        k.drum(finish, (-0.174, 4.104, z), r, length, count=64)
    for rad in (0.31, 0.424):
        k.ring("Ice", (-0.174, 4.104, 1.778), rad, rad - 0.006, 0.012, count=80)
    for i in range(24):
        a = tau * i / 24
        k.box(
            "Ice" if i % 3 else "White",
            (-0.174 + 0.374 * cos(a), 4.104 + 0.374 * sin(a), 1.78),
            (0.022 if i % 3 else 0.068, 0.009, 0.019),
            yaw=a,
        )
    for name, finish in (("Map", "Ivory"), ("Pilot", "Iron"), ("Contracts", "Ochre")):
        x, v, depth, w, h = CABINETS[name]
        k.group = name + " station"
        u, y, z = point(x, v, depth)
        k.box("Charcoal", (u, y + 0.306, z - 0.105), (0.413, 0.333, 0.782), 0.046)
        screen(k, finish, x, v, depth + 0.148, w + 29, h + 26, 0.316, 0.079)
        screen(k, "Charcoal", x, v, depth + 0.105, w + 19, h + 18, 0.228, 0.048)
        if name != "Map":
            for s in (-1, 1):
                screen(
                    k,
                    "Nickel",
                    x + s * (w / 2 + 11.42),
                    v,
                    depth + 0.074,
                    4.7,
                    h + 8,
                    0.136,
                    0.014,
                )
        cabinet(k, x, v, depth, w, h)
    k.group = "Console covers"
    for u in (144, 481):
        screen(k, "Charcoal", u, 409, 3.216, 25, 71, 0.122, 0.04)
        for i in range(6):
            screen(k, "Aluminium", u, 387 + i * 8, 3.186, 18.5, 3.56, 0.062, 0.009)
    for i in range(4):
        screen(k, "Charcoal", 303, 372 + i * 6.52, 3.194, 56, 4.87, 0.048, 0.009)
        screen(k, "Steel", 303, 371.5 + i * 6.52, 3.172, 47, 1.685, 0.042, 0.005)
    screen(k, "Iron", 405, 418, 3.193, 99, 38, 0.118, 0.035)
    for i in range(3):
        x = 378 + 27 * i
        k.drum("Rubber", point(x, 418, 3.169), 0.067, 0.052, "y", 0.01, 24)
        k.ring("Aluminium", point(x, 418, 3.126), 0.054, 0.039, 0.046, "y", 0.006, 24)
        k.drum(
            "Ice" if i == 0 else "Ochre",
            point(x, 418, 3.134),
            0.032,
            0.031,
            "y",
            0.005,
            24,
        )
    for j in range(6):
        screen(k, "Steel", 476, 247 + j * 4.26, 7.054, 23, 1.87, 0.143)
    k.group = "Key tray"
    for q in (-1, 1):
        for i in range(6):
            for j in range(3):
                x = -0.185 + q * (0.598 + 0.088 * i)
                y = 3.931 + 0.132 * j
                finish = ("Nickel", "Iron", "Steel")[(i + 3 * j) % 3]
                k.box(finish, (x, y, 1.656), (0.074, 0.107, 0.067), 0.013)
                if j == 0 and i % 2 == 0:
                    k.box("Amber", (x, y - 0.021, 1.691), (0.05, 0.013, 0.006))
    screen(k, "Rubber", 306, 418, 3.197, 74, 17, 0.132, 0.026)
    for i in range(11):
        screen(
            k,
            "Nickel" if i % 4 else "Amber",
            275 + 6 * i,
            418,
            3.161,
            3.46,
            9,
            0.06,
            0.005,
        )
    k.group = "Overhead annunciator"
    screen(k, "Steel", 350, 45, 5.55, 208, 91, 0.483, 0.113)
    screen(k, "Charcoal", 350, 49, 5.49, 191, 82, 0.38, 0.078)
    screen(k, "Aluminium", 350, 89, 5.347, 191, 5.66, 0.306, 0.018)
    screen(k, "Ice", 349, 90.1, 5.297, 121, 1.39)
    for u in (261, 320, 387, 439):
        screen(k, "Ochre", u, 12, 5.13, 4.93, 44, 0.51, 0.015)
    for name in ("News", "Settings", "Traffic"):
        cabinet(k, *CABINETS[name])
    k.group = "Gallery instruments"
    k.box("Iron", (1.368, 7.691, 1.096), (2.387, 0.821, 2.185), 0.104)
    k.box("Aluminium", (1.368, 7.522, 2.112), (2.628, 0.985, 0.23), 0.053)
    k.box("Copper", (1.368, 7.171, 2.216), (2.399, 0.212, 0.071), 0.013)
    for name in ("Beacon", "Status", "Power", "Guidance"):
        u, v, d, w, h = CABINETS[name]
        x, y, z = point(u, v, d)
        k.group = name + " arm"
        bottom = 0 if name == "Guidance" else 1.921
        k.box(
            "Steel", (x, y + 0.271, (z + bottom) / 2), (0.174, 0.231, z - bottom), 0.032
        )
        k.drum("Copper", (x, y + 0.25, z), 0.223, 0.551, "x", 0.011, 24)
        cabinet(k, u, v, d, w, h)


def departures():
    kit = Kit(True)
    walkways(kit)
    airlocks(kit)
    gallery(kit)
    consoles(kit)
    return kit
