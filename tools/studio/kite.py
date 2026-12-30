"""Kite 07. A modern reconstruction of the Orion that opens Tachyon: The Fringe.

The planform, proportions, asymmetry and markings follow observations of the original ship on
screen. All geometry and materials are authored here. No retail mesh, texture or image is used.
"""

from .maintenance import BELLY, service
from .parts import Kit
from .wings import bolt, dagger, delta, drive, ease, inner, quad, scythe, seam, skin, trace, wear

# y, then half-width and height of the spine edge, then half-width and height of the chine.
CHINE = [
    (-6.36, 0.050, 0.275, 0.090, 0.205),
    (-5.60, 0.080, 0.430, 0.190, 0.270),
    (-4.76, 0.120, 0.580, 0.295, 0.310),
    (-4.04, 0.150, 0.710, 0.332, 0.335),
    (-3.60, 0.180, 0.800, 0.365, 0.350),
    (-2.50, 0.235, 0.945, 0.470, 0.380),
    (-1.50, 0.280, 0.940, 0.610, 0.390),
    (-0.80, 0.310, 0.920, 0.770, 0.375),
    (-0.15, 0.335, 0.900, 0.920, 0.350),
    (0.60, 0.360, 0.900, 1.080, 0.310),
    (1.85, 0.410, 0.936, 1.350, 0.278),
    (2.98, 0.440, 0.930, 1.540, 0.245),
    (3.50, 0.450, 0.900, 1.640, 0.220),
]
# y, half-width and height of the stern deck, then of the shoulder.
STERN = [
    (3.15, 0.575, 1.055, 1.550, 0.490),
    (5.47, 0.480, 0.755, 0.950, 0.480),
    (6.00, 0.460, 0.665, 0.785, 0.475),
    (6.38, 0.445, 0.580, 0.655, 0.465),
]


# Both shoulder covers fit in one repeat, with the centerline service plates between them.
HATCH_X, HATCH_Y = 1.74, -0.53
# Preserve the original SHP1 vertex budget at beveled UV seams.
PERIOD = 2.504
TILING = {"Titanium": 0.4, "Lagoon": 0.4, "Ceramic": 1 / PERIOD}


def shoulder_paint(steel, enamel, scuff):
    """Turn the project's GalSpan crown and swept horns outward across both access covers."""
    import numpy as np

    size = len(steel)
    v, u = (np.mgrid[:size, :size] + 0.5) / size * PERIOD
    # Box projection wraps the positive-X hatch into the right quarter of the tile.
    x = np.abs(v - (PERIOD + HATCH_Y)) / 0.29
    y = (np.abs(u - PERIOD / 2) - (HATCH_X - PERIOD / 2)) / 0.26
    # The crown points outboard against a charcoal latch plate.
    disc = 0.53 - np.hypot(x, (y + 0.12) * 0.91)
    foot = np.minimum(0.16 + 0.17 * (y - 0.4) - x, 0.90 - y)
    crown = np.maximum(disc, np.minimum(foot, y))
    wing = np.minimum.reduce(
        (
            1.38 - np.hypot(x, (y - 0.05) / 0.98),
            np.hypot(x, (y + 0.14) / 1.12) - 0.69,
            x - 0.21 - 0.30 * (y - 0.6),
            y + 0.64 - 0.72 * (x - 0.7),
        )
    )

    def coat(base, paint, distance):
        opacity = np.clip(0.5 + distance * (size * 0.46 / PERIOD), 0, 1)[..., None]
        return base + (paint - base) * opacity * (1 - 0.34 * scuff)

    plate = steel * 0.17
    plate = coat(plate, steel * 0.035, wing)
    plate = coat(plate, enamel * (0.86, 0.97, 1.04), crown)
    plate = coat(plate, plate * 0.62, np.minimum(0.016 - x, 0.96 - abs(y)))
    # Four subpixel samples per texel on the original 512-square ceramic map.
    return plate.reshape(size // 2, 2, size // 2, 2, 3).mean(axis=(1, 3))


def dress(paints):
    """Weather the shared finishes for this hull only. Runs inside Blender."""
    import bpy
    import numpy as np

    from .finishes import brushed, linear, rgb, texture

    size = 1024
    rng = np.random.default_rng(7019)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.rfftfreq(size) * size, indexing="ij")

    def cloud(scale, power=1.6, stretch=1.0):
        """Seamless noise. A stretch above one draws it out along the length of the ship."""
        reach = np.hypot(fx, fy * stretch)
        gain = np.where(reach < scale, 0, 1 / np.maximum(reach, 1) ** power)
        field = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(size, size))) * gain, s=(size, size))
        return ((field - field.mean()) / field.std())[:, :, None]

    def step(field, low, high):
        t = np.clip((field - low) / (high - low), 0, 1)
        return t * t * (3 - 2 * t)

    def blend(under, code, amount):
        return under * (1 - amount) + np.array(rgb(code)) * amount

    def shader(name):
        return paints[name].node_tree.nodes["Principled BSDF"]

    def swap(name, socket, values, color=True):
        node = shader(name).inputs[socket].links[0].from_node
        while node.type != "TEX_IMAGE":
            node = node.inputs[0].links[0].from_node
        label, old = node.image.name, node.image
        old.name = label + " superseded"
        node.image = texture(label, values, color=color)
        bpy.data.images.remove(old)

    grit = brushed(size)
    mottle, drift = cloud(2, 1.5), cloud(3, 1.9)
    streak = cloud(5, 1.3, 12.0)
    sheet = np.clip(cloud(10, 1.8), -1, 1)
    soot = step(0.55 * drift + 0.5 * mottle + 0.7 * streak, 0.2, 2.8)
    scuff = step(cloud(24, 1.05, 3.0) + 0.3 * grit, 1.8, 2.6)

    # Neutral rolled plate under smoke, with small rubbed marks. This hull has no rust.
    steel = np.array(rgb("878c90")) * (1 + 0.12 * mottle + 0.10 * streak + 0.065 * sheet + 0.055 * grit)
    steel = blend(blend(steel, "20262d", 0.58 * soot), "c9c9c5", 0.5 * scuff)
    swap("Titanium", "Base Color", steel)
    rough = np.clip(0.5 + 0.035 * grit + 0.04 * sheet + 0.27 * soot - 0.06 * scuff, 0.45, 0.80)
    metal = 0.62 - 0.2 * soot + 0.1 * scuff
    swap(
        "Titanium",
        "Roughness",
        np.concatenate([grit * 0 + 1, rough, metal], axis=2),
        False,
    )

    # Mean hull enamel in display sRGB, rounded to the nearest byte. Center
    # weathering around that target so scuffs and soot do not shift the hue.
    petrol = np.array(rgb("264a57"))
    enamel = petrol * (1 + 0.09 * mottle + 0.08 * streak + 0.05 * sheet + 0.035 * grit)
    enamel = blend(blend(enamel, "101923", 0.49 * soot), "71828c", 0.4 * scuff)
    enamel += petrol - enamel.mean(axis=(0, 1))
    swap("Lagoon", "Base Color", enamel)
    swap("Ceramic", "Base Color", shoulder_paint(steel, enamel, scuff))
    for name, code, metallic, roughness in (
        ("Lagoon", None, 0.44, 0.56),
        ("Ceramic", None, 0.43, 0.63),
        ("Pearl", "b2b7b6", 0.20, 0.58),
        ("Copper", "675348", 0.69, 0.58),
        ("Ink", "191d20", 0.72, 0.48),
    ):
        if code:
            shader(name).inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        shader(name).inputs["Metallic"].default_value = metallic
        shader(name).inputs["Roughness"].default_value = roughness


class Assembly(Kit):
    """Skip edge radii below 5 mm. They are smaller than a pixel in the 4K review."""

    def raw(self, finish, vertices, faces, bevel=0):
        # Keep the shared wing kit unchanged. Paint the lid, latch arcs, rim
        # and center bar together so the insignia crosses their physical joints.
        if self.group == "06 Shoulders":
            if all((abs(x) - HATCH_X) ** 2 + (y - HATCH_Y) ** 2 < 0.39**2 for x, y, z in vertices):
                finish = "Ceramic"
            elif finish == "Titanium" and min(z for x, y, z in vertices) < 0:
                finish = "Ink"
        elif self.group in {"09 Port gun", "19 Lower wings"}:
            if finish == "Titanium":
                finish = "Ink"
        # The panel templates measure positive distances toward port. Convert
        # every part, including the service panels, before building Blender meshes.
        points = [(-x, y, z) for x, y, z in vertices]
        # Bend the complete blade, including its paint, fasteners and lower armor.
        # The gun and its mount stay rigid on the muzzle anchor.
        if self.group in {"07 Port scythe", "19 Lower wings"}:
            points = [
                (x + 0.19 * ease((-y - 2.55) / 1.65) * ease((y + 7.4) / 1.9) * ease(-x / 2), y, z)
                for x, y, z in points
            ]
        winding = [tuple(reversed(face)) for face in faces]
        super().raw(finish, points, winding, bevel if bevel >= 0.005 else 0)


def slope(table):
    def height(x, y):
        a, high, b, low = trace(table, y)
        t = max(0.0, (abs(x) - a) / (b - a))
        if table is CHINE:
            t *= 0.43 + 0.57 * t
        return high + (low - high) * t

    return height


flank = slope(CHINE)
cowl = slope(STERN)


def hull(k, finish, stations, bevel=0):
    """Mirrored longitudinal shell from half sections of (x, z), or (x, z, shift) points."""
    rings = []
    for y, half in stations:
        points = [(*p, 0)[:3] for p in half]
        rings.append(
            [(x, y + d, z) for x, z, d in points] + [(-x, y + d, z) for x, z, d in reversed(points)]
        )
    k.loft(finish, rings, bevel)


def body(k):
    k.group = "01 Keel"
    hull(
        k,
        "Ink",
        [
            (y, [(a, 0.12), (b, z + (0.12 - z) * 0.45), (c, z)])
            for y, a, b, c, z in (
                (-6.30, 0.085, 0.080, 0.055, 0.060),
                (-5.55, 0.200, 0.190, 0.130, -0.177),
                (-4.60, 0.330, 0.310, 0.220, -0.302),
                (-2.50, 0.560, 0.530, 0.400, -0.461),
                (-0.55, 0.74, 0.70, 0.54, -0.615),
                (0.50, 0.830, 0.790, 0.620, -0.590),
                (3.20, 1.080, 1.020, 0.800, -0.566),
                (5.28, 1.020, 0.960, 0.780, -0.545),
            )
        ],
        0.016,
    )
    hull(k, "Ink", [(y, [(w * 1.04, z + 0.10), (w, z + 0.06), (0.04, z)]) for y, w, z in BELLY], 0.010)

    k.group = "02 Bow"
    hull(
        k,
        "Titanium",
        [
            (y, [(xt * 0.8, zt - 0.02), (xc * 1.04, zc - 0.012), (xc * 1.02, 0.08)])
            for y, xt, zt, xc, zc in CHINE[:5]
        ],
        0.008,
    )
    hull(
        k,
        "Titanium",
        [
            (-6.46, [(0.055, 0.245), (0.070, 0.205), (0.050, 0.095)]),
            (-6.34, [(0.070, 0.285), (0.108, 0.210), (0.080, 0.055)]),
        ],
        0.008,
    )
    k.box("Ink", (0, -6.462, 0.172), (0.062, 0.022, 0.060), 0.004)
    k.box("Drive", (0, -6.473, 0.172), (0.034, 0.012, 0.022), 0.002)

    k.group = "03 Dorsal"

    # Use the same intermediate flank section under the enamel at both distances.
    def knee(y):
        a, _, b, _ = trace(CHINE, y)
        x = a + (b - a) * 0.60
        return x, flank(x, y)

    rows = []
    for y in (-6.18, *(r[0] for r in CHINE[1:-2]), 2.90):
        xt, zt, xc, zc = trace(CHINE, y)
        rows.append((y, [(xt, zt), knee(y), (xc, zc), (xc * 0.97, zc - 0.08), (xc * 0.7, zc - 0.10)]))
    # The rear edge slants. Each corner still lies on the same flank surface.
    xt, zt, _, _ = trace(CHINE, 3.38)
    _, _, xc, zc = trace(CHINE, 2.93)
    rows.append(
        (2.93, [(xt, zt, 0.45), knee(2.93), (xc, zc), (xc * 0.97, zc - 0.10), (xc * 0.7, zc - 0.12, 0.25)])
    )
    join = next(i for i, (y, _) in enumerate(rows) if y == -4.04)
    hull(k, "Titanium", rows[: join + 1], 0.010)
    hull(k, "Lagoon", rows[join:], 0.010)
    # Steel after-rim, followed by a dark break before the stern block.
    hull(
        k,
        "Titanium",
        [
            (2.98, [(0.43, 0.900, 0.41), (1.545, 0.235, -0.04), (1.50, 0.10, -0.04), (0.6, 0.1, 0.3)]),
            (3.10, [(0.46, 0.800, 0.42), (1.500, 0.170, -0.03), (1.46, 0.08, -0.03), (0.6, 0.1, 0.3)]),
        ],
        0.012,
    )
    hull(
        k,
        "Ink",
        [
            (2.9, [(0.42, 0.74), (1.36, 0.22), (1.30, -0.16)]),
            (3.85, [(0.42, 0.74), (1.36, 0.30), (1.30, -0.16)]),
        ],
        0.01,
    )
    if k.fine:
        for s in (-1, 1):
            for a, b in (
                (-5.72, -4.80),
                (-4.76, -4.04),
                (-4.00, -3.52),
                (-3.48, -2.02),
                (-1.98, -0.62),
                (-0.58, 1.12),
                (1.16, 2.90),
            ):
                # Shallow separate sheets leave crisp joints between them.
                sheets = []
                for i in range(9):
                    y = a + (b - a) * i / 8
                    xt, _, xc, _ = trace(CHINE, y)
                    sheets.append([(s * (xt + (xc - xt) * (0.10 + 0.14 * j)), y) for j in range(7)])
                skin(k, "Titanium" if a < -4 else "Lagoon", sheets, flank, 0.016, 0.05, 0.005)
            for y, n in ((-3.0, 1), (-1.45, 1), (0.15, 2), (2.1, 2)):
                xt, _, xc, _ = trace(CHINE, y)
                x = xt + (xc - xt) * 0.66
                skin(
                    k,
                    "Ink",
                    quad(
                        (s * x, y),
                        (s * (x + 0.075), y),
                        (s * (x + 0.10), y + 0.26),
                        (s * (x + 0.025), y + 0.26),
                        4,
                    ),
                    flank,
                    0.024,
                    0.03,
                )
                skin(
                    k,
                    "Titanium",
                    quad(
                        (s * (x + 0.02), y + 0.03),
                        (s * (x + 0.055), y + 0.03),
                        (s * (x + 0.077), y + 0.23),
                        (s * (x + 0.042), y + 0.23),
                        4,
                    ),
                    flank,
                    0.030,
                    0.03,
                )
            seam(k, flank, (s * 0.52, -0.55), (s * 0.80, 1.10), 0.012, 0.022)
            seam(k, flank, (s * 0.86, 1.20), (s * 1.14, 2.84), 0.012, 0.022)

    def brow(u, v):
        y = -5.6 + 8.2 * u
        a, _, b, _ = trace(CHINE, y)
        return (a + (b - a) * (0.1 + 0.8 * abs(2 * v - 1))) * (1 if v > 0.5 else -1), y

    wear(k, flank, brow, 70, 83, "Titanium", 0.017, 0.22)
    for s in (-1, 1):
        dagger(k, flank, (s * 0.735, 1.40), (s * 0.85, 2.90), 0.19, 0.022, rim=0.016)


def cheeks(k):
    """Rounded steel fairings with a small recessed inlet at each forward end."""
    k.group = "04 Cheeks"
    count = 15 if k.fine else 5

    def section(y, w, low, high, shear=0.0):
        root = 0.16 if y < -4 else 0.24
        half = (high - low) / 2
        points = [(root, y, low)]
        for i in range(count):
            a = -1.5708 + 3.1416 * i / (count - 1)
            c, d = max(0.0, 1 - abs(a / 1.5708) ** 2.6) ** 0.5, a / 1.5708
            x = root + 0.02 + (w - root - 0.02) * c
            points.append((x, y + shear * (x - 0.6), low + half * (1 + d)))
        points.append((root, y, high))
        # Remove the coincident lower and upper seam points.
        return points[1:-1]

    for s in (-1, 1):

        def shell(finish, rows, bevel=0):
            rings = [[(s * x, y, z) for x, y, z in section(*r)] for r in rows]
            if rows[0][0] >= -3.57 and len(rows) > 2:
                mid = count // 2
                roots = [(r[0][0], r[0][1], r[mid][2]) for r in rings]
                k.loft("Lagoon", [[root, *r[mid:]] for root, r in zip(roots, rings)], bevel)
                rings = [[*r[: mid + 1], root] for root, r in zip(roots, rings)]
            k.loft(finish, rings, bevel)

        shell("Ink", [(-4.93, 0.46, -0.10, 0.27), (-4.72, 0.50, -0.12, 0.29)], 0.004)
        shell(
            "Titanium",
            [(-4.76, 0.485, -0.19, 0.335), (-4.20, 0.605, -0.24, 0.375), (-3.60, 0.735, -0.27, 0.400)],
            0.006,
        )
        shell("Ink", [(-3.64, 0.755, -0.25, 0.385), (-3.52, 0.765, -0.26, 0.390)])
        shell(
            "Titanium",
            [(-3.57, 0.780, -0.275, 0.410), (-2.60, 0.880, -0.29, 0.440), (-1.90, 0.945, -0.28, 0.450)],
            0.006,
        )
        shell("Ink", [(-1.94, 0.935, -0.25, 0.435), (-1.80, 0.945, -0.25, 0.435)])
        shell(
            "Titanium",
            [(-1.87, 0.955, -0.27, 0.452), (-1.20, 1.010, -0.24, 0.452), (-0.55, 1.080, -0.2, 0.445)],
            0.006,
        )
        # A dark fairing separates the shoulder from the keel.
        shell(
            "Ink",
            [
                (-0.62, 1.090, -0.18, 0.440, 0.45),
                (0.30, 1.200, -0.16, 0.392, 0.20),
                (1.40, 1.330, -0.14, 0.330),
                (2.60, 1.475, -0.10, 0.270),
            ],
            0.006,
        )
        # Slanted blast plate beside the inlet.
        k.beam("Titanium", (s * 0.375, -5.30, 0.03), (s * 0.545, -4.70, 0.06), 0.028, 0.23, 0.006)
        k.beam("Titanium", (s * 0.23, -5.30, -0.11), (s * 0.45, -4.66, -0.16), 0.16, 0.04, 0.008)
        if k.fine:
            for i in range(3):
                k.box("Titanium", (s * (0.36 + i * 0.05), -4.93, 0.07), (0.012, 0.05, 0.24), 0.002)
            for y, x in ((-4.45, 0.612), (-3.85, 0.72), (-3.2, 0.815), (-2.3, 0.905)):
                k.box("Ink", (s * x, y, 0.06), (0.03, 0.10, 0.030), 0.003)


def spine(k):
    k.group = "13 Spine"

    def ridge(finish, y0, y1, a, b, lift, depth=0.06, bevel=0.005):
        """A strip on the centerline between two half-width scales."""
        n = 6 if k.fine else 2
        rows = []
        for i in range(n + 1):
            y = y0 + (y1 - y0) * i / n
            w = trace(CHINE, y)[0]
            rows.append([(w * (a + (b - a) * j / 2), y) for j in range(3)])
        skin(k, finish, rows, flank, lift, depth, bevel)

    # Sensor grille ahead of the inset flight deck.
    ridge("Titanium", -6.20, -5.18, -0.92, 0.92, 0.018)
    ridge("Ink", -5.98, -5.46, -0.42, 0.42, 0.028)
    k.group = "13 Flight deck"
    # Station, crown, half-width and sill. The coaming follows the glazing
    # all the way to the fairing, with the rail just outside the glass.
    canopy = [
        (-5.080, 0.574, 0.100, 0.490),
        (-4.930, 0.612, 0.120, 0.510),
        (-4.670, 0.691, 0.155, 0.550),
        (-4.380, 0.763, 0.180, 0.600),
        (-4.030, 0.847, 0.210, 0.665),
        (-3.630, 0.883, 0.220, 0.755),
    ]
    hull(
        k,
        "Ink",
        [
            (y, [(w, sill + 0.012), (w + 0.025, sill - 0.015), (w + 0.030, sill - 0.16)])
            for y, _, w, sill in canopy
        ],
        0.005,
    )
    hull(
        k,
        "Glass",
        [
            (y, [(w * 0.27, top), (w * 0.8, top * 0.72 + sill * 0.28), (w, sill)])
            for y, top, w, sill in canopy
        ],
    )
    for side in (-1, 1):
        rail = [(side * (w + 0.009), y, sill) for y, _, w, sill in canopy]
        if k.fine:
            for start, end in zip(rail, rail[1:]):
                k.beam("Titanium", start, end, 0.022, 0.026, 0.004)
        k.beam("Ink", (0, -5.08, 0.568), rail[0], 0.014, 0.016)

    k.group = "13 Spine"
    # Match the aft glass section, then broaden into the service deck.
    fairing = [
        (-3.630, 0.883, 0.060),
        (-3.480, 0.897, 0.100),
        (-3.000, 0.934, 0.155),
        (-2.350, 0.984, 0.235),
        (-1.500, 0.966, 0.280),
        (-0.800, 0.952, 0.310),
        (-0.150, 0.938, 0.335),
        (0.440, 0.919, 0.350),
        (0.780, 0.905, 0.360),
    ]

    def section(y, top, w):
        edge = max(0.220, trace(CHINE, y)[0] * 1.12)
        return y, [(w, top), (w + (edge - w) * 0.725, top - 0.036), (edge, top - 0.128)]

    sections = [section(*row) for row in fairing]
    hull(k, "Lagoon", sections[:6])
    hull(k, "Titanium", sections[5:])
    if k.fine:
        for side in (-1, 1):
            wear(
                k,
                flank,
                lambda u, v: (side * (0.13 + 0.08 * u), -5.04 + 0.75 * u + 0.02 * v),
                10,
                50 + side,
                "Titanium",
                0.035,
                0.08,
            )
            seam(k, flank, (side * 0.155, -5.04), (side * 0.245, -4.13), 0.026, 0.023)
        ridge("Ink", -5.90, -5.54, -0.16, 0.16, 0.034)
        for i in range(6):
            y = -5.90 + i * 0.07
            k.box("Titanium", (0, y, flank(0, y) + 0.030), (0.058, 0.026, 0.016), 0.003)
        for i in range(5):
            y = -0.90 + i * 0.05
            k.box("Ink", (0, y, flank(0, y) + 0.032), (0.40, 0.014, 0.012))
        for s in (-1, 1):
            for y in (-0.55, -0.48, -0.41, -0.34):
                k.box(
                    "Ink",
                    (s * 0.135, y, flank(0, y) + 0.036),
                    (0.18, 0.026, 0.014),
                    0.003,
                )
            for y in (-3.62, -2.94, -2.30, -1.70):
                w = trace(CHINE, y)[0]
                k.box(
                    "Ink",
                    (s * w * 0.73, y, flank(0, y) + 0.026),
                    (w * 0.72, 0.014, 0.012),
                )
                bolt(k, s * w * 0.73, y + 0.10, flank(0, y + 0.1) + 0.026)
        ridge("Ink", -2.85, -2.35, -0.14, 0.14, 0.028)

    k.group = "14 Ram intake"

    # The sill projects forward of the crown. Return the outer skin through
    # the throat, leaving the entire mouth open down to the spine.
    def duct(y, crown, width, inset=0, rake=0):
        half = [
            (width - 0.13 - 0.235 * rake - inset, y, crown - inset),
            (width - 0.060 - 0.11 * rake - inset, y - rake * 0.18, crown - 0.035 - inset),
            (width - 0.025 - inset, y - rake * 0.45, crown - 0.125 - inset * 0.5),
            (width - inset, y - rake, 0.858 + inset * 0.75),
        ]
        return half + [(-x, v, z) for x, v, z in reversed(half)]

    rim = duct(0.845, 1.329, 0.49, rake=0.40)
    opening = duct(0.845, 1.329, 0.49, 0.052, 0.40)
    throat = duct(1.16, 1.284, 0.49, 0.065)
    k.loft("Lagoon", [rim, duct(1.21, 1.29, 0.51), throat, opening], 0.004, loop=True)
    k.loft("Ink", [throat, duct(1.20, 1.284, 0.49, 0.065)])
    k.loft(
        "Ink",
        [
            duct(0.885, 1.322, 0.49, 0.049, 0.36),
            throat,
            duct(1.16, 1.284, 0.49, 0.078),
            duct(0.885, 1.322, 0.49, 0.062, 0.36),
        ],
        loop=True,
    )
    for x in (-0.21, 0, 0.21):
        # Recess the center stay behind the lip so the deck stays clear to the opening.
        foot, depth = (0.64, 0.115) if x else (0.879, 0.064)
        k.beam("Ink", (x, foot, 0.90), (x, 0.915, 1.280), 0.028, depth, 0.006)
        if k.fine:
            k.beam(
                "Titanium",
                (x, foot - depth * 0.36, 0.931),
                (x, 0.915 - depth * 0.44, 1.269),
                0.012,
                0.017,
            )
    if k.fine:
        for i in range(6):
            k.box("Ink", (0, 1.10, 0.945 + 0.049 * i), (0.68, 0.105, 0.021), 0.005)

    k.group = "15 Roof"
    top = [
        (1.18, 0.350, 1.270, 0.480, 1.15, 0.515, 0.84),
        (2.0, 0.395, 1.205, 0.490, 1.115, 0.555, 0.84),
        (3.42, 0.395, 1.080, 0.515, 0.965, 0.600, 0.78),
    ]
    hull(
        k,
        "Lagoon",
        [(y, [(a, b), (c, d), (e, f)]) for y, a, b, c, d, e, f in top],
        0.012,
    )
    hull(
        k,
        "Lagoon",
        [
            (3.41, [(0.392, 1.045), (0.512, 0.945), (0.59, 0.74)]),
            (3.56, [(0.405, 0.960), (0.520, 0.890), (0.59, 0.72)]),
        ],
        0.010,
    )

    def roof(x, y):
        return trace([(r[0], r[2]) for r in top], y)[0]

    skin(
        k,
        "Lagoon",
        quad((-0.215, 1.44), (0.215, 1.44), (0.225, 3.36), (-0.225, 3.36), 4),
        roof,
        0.016,
        0.05,
        0.006,
    )
    skin(
        k,
        "Ink",
        quad((-0.165, 1.58), (0.165, 1.58), (0.170, 2.94), (-0.170, 2.94), 4),
        roof,
        0.022,
        0.05,
        0.004,
    )
    k.drum("Titanium", (0, 1.22, roof(0, 1.22) + 0.01), 0.055, 0.05, bevel=0.008)
    k.box("Signal", (0, 1.22, roof(0, 1.22) + 0.036), (0.034, 0.034, 0.016), 0.003)
    if k.fine:
        for s in (-1, 1):
            skin(
                k,
                "Titanium",
                quad(
                    (s * 0.03, 1.66),
                    (s * 0.135, 1.66),
                    (s * 0.14, 2.86),
                    (s * 0.03, 2.86),
                    4,
                ),
                roof,
                0.030,
                0.03,
                0.006,
            )
            seam(k, roof, (s * 0.262, 1.21), (s * 0.300, 3.34), 0.010, 0.006)
            for i in range(9):
                y = 1.72 + i * 0.135
                k.box(
                    "Ink",
                    (s * 0.084, y, roof(0, y) + 0.031),
                    (0.075, 0.050, 0.010),
                    0.002,
                )
        for i in range(3):
            y = 3.05 + i * 0.1
            k.box("Ink", (0, y, roof(0, y) + 0.018), (0.30, 0.024, 0.012), 0.002)
    for s in (-1, 1):
        # Stacked cooling strakes sit in the canted roof side.
        k.beam("Ink", (s * 0.474, 1.22, 0.970), (s * 0.504, 2.62, 0.920), 0.05, 0.16, 0.006)
        for i in range(3):
            k.beam(
                "Titanium",
                (s * (0.474 + 0.022 * i), 1.26, 1.028 - i * 0.052),
                (s * (0.506 + 0.022 * i), 2.58, 0.974 - i * 0.050),
                0.050,
                0.026,
                0.006,
            )


def manifold(k, side):
    """Twin return lines, accumulator and a ribbed bypass on each sloping cowl."""
    from math import cos, sin, tau

    k.group = "17 Manifold"

    def deck(x, y, lift):
        return side * x, y, cowl(x, y) + lift

    for finish, margin, lift in (("Titanium", 0, 0.045), ("Ink", 0.028, 0.048)):
        rows = []
        for i in range(7):
            y = 3.97 + margin + (1.48 - 2 * margin) * i / 6
            t = (y - 3.97) / 1.48
            rows.append([(side * x, y) for x in (0.60 - 0.07 * t + margin, 1.235 - 0.335 * t - margin)])
        skin(k, finish, rows, cowl, lift, 0.05, 0.006)

    def tube(finish, path, count=12):
        # Parallel XZ sections allow elbows and swaged fittings to share rings.
        rings = []
        for (x, y, z), radius in path:
            rings.append(
                [
                    (
                        x + radius * cos(tau * i / count),
                        y,
                        z + radius * sin(tau * i / count),
                    )
                    for i in range(count)
                ]
            )
        k.loft(finish, rings)

    for line, (start, end, radius) in enumerate(
        ((0.72, 0.63, 0.043), (0.90, 0.746, 0.033), (1.09, 0.835, 0.032))
    ):

        def point(t, lift=0.088):
            return deck(start + (end - start) * t, 4.03 + 1.36 * t, lift)

        # Heat-stained channels under each return, confined to the manifold tray.
        seam(k, cowl, (side * start, 4.03), (side * end, 5.39), radius * 2.7, 0.052, "Copper")
        metal = "Ink" if line == 1 else "Titanium"
        tube(
            metal,
            [
                (point(t, h), radius)
                for t, h in (
                    (0, 0.038),
                    (0.035, 0.075),
                    (0.065, 0.088),
                    (0.50, 0.088),
                    (0.94, 0.088),
                    (0.97, 0.075),
                    (1, 0.035),
                )
            ],
        )
        if line == 2:
            tube(
                "Titanium",
                [
                    (point(t), r)
                    for t, r in (
                        (0.14, 0.045),
                        (0.165, 0.062),
                        (0.19, 0.071),
                        (0.48, 0.071),
                        (0.505, 0.062),
                        (0.53, 0.045),
                    )
                ],
                16,
            )
            for t in (0.21, 0.46):
                tube("Ink", [(point(t + d), 0.076) for d in (-0.014, 0.014)])
        if line == 1:
            for i in range(21):
                t = 0.18 + i * 0.029
                tube("Titanium", [(point(t + d), 0.039) for d in (0, 0.009)], 8)
        for t in (0.095, 0.81, 0.89):
            tube("Ink", [(point(t + d), radius + 0.014) for d in (-0.022, 0.022)])
            for d in (-0.014, 0.014):
                tube(
                    "Titanium",
                    [(point(t + d + u), radius + 0.017) for u in (-0.005, 0.005)],
                )

        # Counter-wound wire strands wrap the accumulator bands.
        if line == 2:
            for t in (0.21, 0.46):
                for winding in (-1, 1):
                    for i in range(16):
                        strand = []
                        for j in range(3):
                            angle = tau * (i + winding * j * 0.5) / 16
                            x, y, z = point(t + (j - 1) * 0.013)
                            strand.append((x + 0.077 * cos(angle), y, z + 0.077 * sin(angle)))
                        for a, b in zip(strand, strand[1:]):
                            k.beam("Titanium", a, b, 0.005, 0.005)

    # Flank feed beneath the outer deck flange.
    for z in (0.20, 0.32):

        def flank_point(t, inset=0):
            return side * (1.258 - 0.20 * t - inset), 4.40 + 1.02 * t, z + 0.06 * t

        tube(
            "Ink",
            [
                (flank_point(t, inset), 0.047)
                for t, inset in ((0, 0.065), (0.06, 0), (0.94, 0), (1, 0.065))
            ],
        )
        for t in (0.08, 0.14, 0.51, 0.85, 0.91):
            tube("Titanium", [(flank_point(t + d), 0.057) for d in (-0.016, 0.016)])
    k.group = "17 Stern deck"


def stern(k):
    k.group = "16 Stern"
    rows = []
    for y, a, high, b, low in STERN:
        # The lower lip is wider than the roof edge, giving the stern its canted corners.
        out, lip = trace(
            [(3.15, 1.54, -0.30), (5.47, 1.10, 0.06), (6.00, 0.89, 0.26), (6.38, 0.67, 0.39)], y
        )
        rows.append((y, [(a, high), (b, low), (out, lip), (a, lip + 0.02)]))
    a, high, b, low = trace(STERN, 3.71)
    front = (3.15, [(a, high, 0.56), (1.55, 0.49), (1.54, -0.30), (a, -0.28, 0.4)])
    hull(k, "Titanium", [front, *rows[1:]], 0.016)
    # Dark engine bay: side walls and floor project beyond a recessed bulkhead.
    hull(
        k,
        "Ink",
        [
            (3.10, [(1.22, -0.05), (1.12, -0.41), (0.82, -0.58)]),
            (5.32, [(1.02, 0.02), (0.96, -0.41), (0.77, -0.56)]),
        ],
        0.012,
    )
    for s in (-1, 1):
        k.loft(
            "Ink",
            [
                [
                    (s * (x + d), y, z)
                    for d, z in ((0, 0.05), (w, 0.05), (w - 0.06, -0.58), (-0.06, -0.65))
                ]
                for y, x, w in ((5.25, 0.88, 0.10), (6.12, 0.865, 0.07))
            ],
            0.010,
        )
        k.beam("Titanium", (s * 1.02, 5.32, -0.16), (s * 0.94, 6.13, -0.19), 0.07, 0.08, 0.008)
        k.box("Titanium", (s * 0.66, 5.98, -0.665), (0.44, 0.22, 0.10), 0.016)
        k.beam("Titanium", (s * 0.914, 5.26, -0.60), (s * 0.880, 6.14, -0.60), 0.05, 0.10, 0.010)
    hull(
        k, "Ink", [(5.25, [(0.84, -0.54), (0.80, -0.635)]), (6.20, [(0.82, -0.55), (0.76, -0.61)])], 0.010
    )
    if k.fine:
        for i in range(9):
            x = (i - 4) * 0.19
            k.box("Titanium", (x, 5.345, -0.33), (0.045, 0.06, 0.60), 0.006)
        for z in (-0.12, -0.36, -0.58):
            k.beam("Ink", (-0.86, 5.40, z), (0.86, 5.40, z), 0.05, 0.03, 0.006)
        for s in (-1, 1):
            k.beam("Copper", (s * 0.12, 5.35, -0.50), (s * 0.12, 6.05, -0.56), 0.035, 0.035, 0.006)
            k.beam("Titanium", (s * 0.20, 5.35, -0.52), (s * 0.20, 6.05, -0.58), 0.05, 0.05, 0.008)

    k.group = "17 Stern deck"
    skin(
        k,
        "Ink",
        quad((-0.550, 3.76), (0.550, 3.76), (0.475, 5.90), (-0.475, 5.90), 6 if k.fine else 2, 2),
        cowl,
        0.010,
        0.05,
        0.004,
    )
    k.group = "17 Stern armor"
    skin(
        k,
        "Lagoon",
        quad((-0.528, 3.78), (0.528, 3.78), (0.452, 5.87), (-0.452, 5.87), 6 if k.fine else 2, 2),
        cowl,
        0.040,
        0.05,
        0.008,
    )
    k.group = "17 Stern deck"
    # Stepped enamel cap inside the titanium rails.
    skin(
        k,
        "Lagoon",
        quad((-0.325, 3.86), (0.325, 3.86), (0.305, 5.10), (-0.305, 5.10), 3),
        cowl,
        0.062,
        0.05,
        0.010,
    )
    skin(
        k,
        "Ink",
        quad((-0.272, 3.92), (0.272, 3.92), (0.255, 5.04), (-0.255, 5.04), 3),
        cowl,
        0.066,
        0.05,
    )
    skin(
        k,
        "Titanium",
        quad((-0.250, 3.95), (0.250, 3.95), (0.234, 5.01), (-0.234, 5.01), 3),
        cowl,
        0.076,
        0.05,
        0.008,
    )
    if k.fine:
        for a, b, w in ((4.02, 4.30, 0.19), (4.35, 4.66, 0.19), (4.71, 4.94, 0.18)):
            skin(k, "Ink", quad((-w, a), (w, a), (w, b), (-w, b)), cowl, 0.080, 0.03, 0.002)
            skin(
                k,
                "Titanium",
                quad(
                    (-w + 0.016, a + 0.016),
                    (w - 0.016, a + 0.016),
                    (w - 0.016, b - 0.016),
                    (-w + 0.016, b - 0.016),
                ),
                cowl,
                0.088,
                0.03,
                0.006,
            )
        for i in range(6):
            y = 4.40 + i * 0.04
            k.box("Ink", (0, y, cowl(0, y) + 0.089), (0.26, 0.014, 0.012))
        k.drum("Ink", (0, 4.16, cowl(0, 4.16) + 0.088), 0.075, 0.016, count=28)
        k.drum("Titanium", (0, 4.16, cowl(0, 4.16) + 0.092), 0.045, 0.018, bevel=0.004, count=24)
        k.box("Titanium", (0, 4.82, cowl(0, 4.82) + 0.094), (0.20, 0.035, 0.028), 0.006)
        for s in (-1, 1):
            for y in (3.90, 4.48, 5.06):
                bolt(k, s * 0.29, y, cowl(0, y) + 0.063)
            seam(k, cowl, (s * 0.40, 3.86), (s * 0.35, 5.78), 0.010, 0.044)
        for y in (5.24, 5.52):
            seam(k, cowl, (-0.40, y), (0.40, y), 0.012, 0.044)
    for s in (-1, 1):
        # Sloping steel cowls support the recessed manifold trays.
        segments = 4 if k.fine else 2
        for y0, y1 in ((3.62, 4.58), (4.61, 5.56)):
            rows = []
            for i in range(segments + 1):
                y = y0 + (y1 - y0) * i / segments
                a, _, b, _ = trace(STERN, y)
                start = max(a + 0.06, 0.0)
                rows.append([(s * (start + (b - 0.05 - start) * j / 3), y) for j in range(4)])
            skin(k, "Ink", rows, cowl, 0.006, 0.04)
            inset = []
            for i, r in enumerate(rows):
                shift = 0.018 if i == 0 else -0.018 if i == segments else 0
                inset.append([(x + s * d, y + shift) for (x, y), d in zip(r, (0.018, 0, 0, -0.018))])
            skin(k, "Titanium", inset, cowl, 0.026, 0.05, 0.008)
        if k.fine:
            manifold(k, s)
            for i in range(4):
                k.beam(
                    "Ink",
                    (s * (1.468 - i * 0.021), 3.50 + i * 0.10, 0.28),
                    (s * (1.462 - i * 0.019), 3.50 + i * 0.10, 0.02),
                    0.045,
                    0.035,
                    0.004,
                )
    wear(k, cowl, lambda u, v: ((u - 0.5) * 0.8, 5.14 + 0.45 * v), 24, 89, "Titanium", 0.041, 0.2)
    wear(k, cowl, lambda u, v: ((u - 0.5) * 1.1, 5.92 + 0.22 * v), 26, 97, "Ink", 0.001, 0.2)
    for s in (-1, 1):
        wear(
            k,
            cowl,
            lambda u, v: (s * (0.70 + (0.45 - 0.35 * v) * u), 3.8 + 1.4 * v),
            18,
            101 + s,
            "Ink",
            0.028,
        )
    k.box("Ink", (0, 6.05, cowl(0, 6.05) + 0.012), (0.90, 0.035, 0.035), 0.006)
    if k.fine:
        for i in range(7):
            k.box("Ink", ((i - 3) * 0.13, 6.20, cowl(0, 6.2) + 0.002), (0.075, 0.10, 0.016), 0.003)


def build(fine):
    k = Assembly(fine)
    body(k)
    cheeks(k)
    drive(k)
    for side in (-1, 1):
        inner(k, side)
    scythe(k)
    delta(k)
    spine(k)
    stern(k)
    service(k)
    return k
