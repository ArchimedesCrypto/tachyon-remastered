"""GalSpan carrier. Recessed launch track between six armoured lift platforms."""

from math import cos, dist, sin, tau

from .capital import BLUE, DARK, IRON, LIGHT, Dock, dress_hull, mix

TILING = {"Titanium": 0.065, "Ceramic": 0.065, "Lagoon": 0.062, "Signal": 1 / 96}
# Half-outline of the flight deck, from the nose break to the stern neck.
EDGE = [(9, -100), (47, -86), (62, -67), (62, 31), (54, 54), (32, 73), (16, 83)]


def dress(paints):
    dress_hull(paints, 918, 25, -5, 8.2, 96, 0.68, bora=False)


def sponson(k, s):
    k.group = "Flight deck"
    k.plate(IRON, [(s * x, y) for x, y in EDGE] + [(s * 9, 83)], -1, 9, 0.4)
    # Raked upper and lower lips wrap the changes of course in a single sweep.
    profile = [
        (-7, 8.2),
        (-5, 9.65),
        (0, 9.65),
        (2, 7.4),
        (2, -0.6),
        (0, -2.4),
        (-5, -2.4),
        (-7, -1),
    ]

    def rail(x, y, d, z):
        return s * (x + d), y + max(-1, min(1, y / 67)) * d * 0.65, z

    k.loft(BLUE, [[rail(x, y, d, z) for d, z in profile] for x, y in EDGE], loop=False, bevel=0.26)
    for (x, y), (X, Y) in zip(EDGE, EDGE[1:]):
        if k.fine:
            # Panel courses terminate under the belt, leaving the centre lane open.
            if x > 10:
                k.skin(
                    LIGHT,
                    (s * 9.3, y, 9),
                    (s * (x - 5), y, 9),
                    (s * 9.3, Y, 9),
                    (s * (X - 5), Y, 9),
                    (0, 0, 1),
                    6,
                )
            k.skin(
                IRON,
                (s * 9, y, -1),
                (s * max(10, x - 5), y, -1),
                (s * 9, Y, -1),
                (s * (X - 5), Y, -1),
                (0, 0, -1),
                8,
            )
        a = rail(x, y, 2, 0)
        b = rail(X, Y, 2, 0)
        n = max(1, round(dist(a, b) / 11))
        for i in range(n):

            def band(mat, u, U, z, Z, depth):
                p, q = [mix(a, b, (i + t) / n) for t in (u, U)]
                k.panel(
                    mat,
                    [(p[0], p[1], z), (q[0], q[1], z), (q[0], q[1], Z), (p[0], p[1], Z)],
                    (s, 0, 0),
                    depth,
                )

            if k.fine:
                band(BLUE, 0.012, 0.988, 0.1, 6.9, 0.18)
                band(DARK, 0.04, 0.96, 5.8, 6.2, 0.22)
            band(DARK, 0.26, 0.74, 1.9, 4.6, 0.29)
            for j in range(3 if k.fine else 1):
                band("Drive", 0.365 + j * 0.11, 0.402 + j * 0.11, 2.9, 3.34, 0.34)
    for y in (-48, 0, 48):
        w = 53 if y != 48 else 42
        k.hull(
            "Cargo vault",
            [
                (y - 22, 12, w - 7, -10, 1),
                (y - 18, 10, w, -15, 1),
                (y + 17, 10, w, -15, 1),
                (y + 22, 12, w - 5, -11, 1),
            ],
            LIGHT,
            s=s,
            cut=0.17,
            side=IRON,
            pitch=7.8,
        )
        k.group = "Storage galleries"
        if k.fine:
            for i in range(4):
                cx = s * (16 + i * (w - 21) / 4)
                k.box(DARK, (cx, y - 22.12, -5), (5.85, 0.41, 6))
                for j in range(5):
                    k.box(IRON, (cx, y - 22.37, -7.3 + j * 1.15), (5.42, 0.37, 0.82))
                k.box(BLUE, (cx, y - 22.39, -1.84), (5.73, 0.31, 0.44))
        for i in range(3):
            cy = y - 11 + i * 11
            k.box(DARK, (s * w, cy, -7.4), (0.52, 10.45, 9))
            k.box(IRON, (s * (w + 0.29), cy, -7.4), (0.45, 9.73, 8.32))
            if k.fine:
                for j in range(5):
                    k.box(LIGHT, (s * (w + 0.51), cy, -10.6 + j * 1.59), (0.37, 9.13, 1.32))
                k.box(BLUE, (s * (w + 0.81), cy, -4.3), (0.38, 8.6, 0.65))


def elevator(k, s, y):
    x = s * 35
    k.group = "Lifts"
    k.box(DARK, (x, y, 9.55), (31, 35, 1.25), 0.29)
    k.hull(
        "Lift housings",
        [
            (y - 17, 20, 50, 9.7, 12),
            (y - 14, 20, 50, 9.6, 15.1),
            (y + 14, 20, 50, 9.6, 15.1),
            (y + 17, 20, 50, 9.7, 12),
        ],
        LIGHT,
        s=s,
        cut=0.12,
        pitch=6,
    )
    k.drum(DARK, (x, y, 15.27), 10.4, 0.49, count=48)
    k.ring(IRON, (x, y, 15.57), 10, 8.6, 0.45, count=48)
    k.drum(BLUE, (x, y, 15.54), 8.45, 0.24, count=48)
    if k.fine:
        k.ring(DARK, (x, y, 15.68), 6.75, 6.32, 0.1, count=48)
        k.drum(IRON, (x, y, 15.71), 3, 0.24, count=36)
        for i in range(16):
            a = tau * i / 16
            k.box(LIGHT, (x + 9.3 * cos(a), y + 9.3 * sin(a), 15.84), (0.71, 1.2, 0.23), yaw=a)
        for t in (-1, 1):
            k.box(IRON, (x + t * 12, y, 15.26), (2.3, 25, 0.41))
            for j in range(12):
                k.box(DARK, (x + t * 12, y - 11 + j * 2, 15.49), (1.5, 0.88, 0.16))
            k.box(DARK, (s * 50, y + t * 8, 12.53), (0.41, 11, 2.7))
            for j in range(6):
                k.box(IRON, (s * 50.35, y + t * 8 - 4.3 + j * 1.7, 12.5), (0.55, 0.97, 2.33))


def build(fine):
    k = Dock(fine, 918, heavy=True)
    k.hull(
        "Axial hull",
        [
            (-110, -6, 6, -7, 6.5),
            (-99, -10, 10, -10, 8),
            (-72, -17, 17, -14, 8),
            (55, -18, 18, -15, 8),
            (79, -15, 15, -12, 8),
            (102, -9, 9, -9, 8),
        ],
        IRON,
        side=LIGHT,
        cut=0.15,
        pitch=7,
    )
    k.hull(
        "Ventral blade",
        [
            (-107, -2, 2, -9, -5),
            (-102, -3, 3, -27, -5),
            (-95, -4, 4, -26, -6),
            (-69, -6, 6, -13, -7),
        ],
        IRON,
        cheek=BLUE,
        cut=0.22,
        pitch=4.6,
    )
    k.windows(0, -110, 5, 9, 1.2)
    k.group = "Prow shielding"
    k.box(DARK, (0, -110.26, -0.65), (9.3, 0.42, 9.6))
    for s in (-1, 1):
        k.box(IRON, (s * 2.27, -110.52, -0.67), (4.27, 0.47, 9.25), 0.16)
        k.beam(BLUE, (s * 4.36, -110, 6.6), (s * 5.9, -98, 8.52), 1.6, 0.58)
        if fine:
            for j in range(6):
                k.box(DARK, (s * 2.27, -110.78, -4.21 + j * 1.39), (3.72, 0.21, 0.91))
                k.box(LIGHT, (s * 2.27, -110.94, -4.39 + j * 1.39), (3.52, 0.23, 0.33))
            for j in range(3):
                k.box("Drive", (s * 4.46, -110.83, 1.5 - j * 1.15), (0.24, 0.18, 0.38))
    k.beam(IRON, (0, -110, 6.5), (0, -98, 8.27), 8.2, 0.61)
    k.group = "Launch track"
    k.box(DARK, (0, -7, 8.19), (18, 183, 0.59))
    k.box(IRON, (0, -7, 8.51), (8.5, 182, 0.19))
    for s in (-1, 1):
        sponson(k, s)
        for y in (-53, -12, 29):
            elevator(k, s, y)
        k.hull(
            "Track wall",
            [
                (-100, 7, 11, 4, 9.6),
                (-77, 7, 16, 6, 12.4),
                (64, 7, 16, 6, 12.4),
                (86, 7, 12, 5, 9.7),
            ],
            BLUE,
            s=s,
            deck=LIGHT,
            cut=0.28,
            pitch=6,
        )
        k.group = "Catapult"
        k.box(BLUE, (s * 5.85, -7, 8.5), (1.86, 182, 0.45))
        k.box(LIGHT, (s * 4.39, -7, 8.57), (0.41, 182, 0.25))
        if fine:
            for j in range(30):
                y = -94 + j * 6
                k.box(IRON, (s * 2.14, y, 8.64), (4.07, 5.82, 0.13))
                k.box("Pearl", (s * 3.53, y, 8.74), (0.5, 2.86, 0.09))
                k.box(DARK, (s * 1.55, y, 8.74), (1.56, 0.44, 0.13))
                k.box("Drive", (s * 6.37, y, 8.76), (0.23, 1.24, 0.12))
            for j in range(14):
                y = -71 + 10 * j
                k.box(IRON, (s * 11.6, y, 12.52), (6, 2, 0.48))
                k.box(BLUE, (s * 11.6, y, 12.79), (5.6, 0.82, 0.25))
        k.hull(
            "Engine casings",
            [
                (53, 13, 35, -12, 1),
                (75, 11, 37, -14, 5),
                (92, 12, 37, -14, 6),
                (102, 14, 36, -12, 3),
            ],
            IRON,
            s=s,
            side=BLUE,
            pitch=7,
        )
        k.motor(s * 25, 110, -5, 8.2, 0.68)
    k.hull(
        "Hammerhead",
        [(79, -38, 38, 4, 11), (85, -49, 49, 2, 17), (100, -51, 51, 1, 17), (106, -46, 46, 2, 15)],
        IRON,
        deck=LIGHT,
        side=BLUE,
        cut=0.14,
        pitch=7,
    )
    k.group = "Stern radiator"
    k.box(DARK, (0, 106.2, 8.5), (78, 0.52, 9))
    for i in range(15):
        x = -35 + 5 * i
        k.box(BLUE, (x, 106.51, 8.5), (4.57, 0.4, 8.5))
        if fine:
            for j in range(6):
                k.box(IRON, (x, 106.78, 5.3 + j * 1.28), (4, 0.43, 0.59))
    return k
