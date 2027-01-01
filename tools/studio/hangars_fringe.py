"""Wave 49 | Radial maintenance rooms.

    python -m tools.studio.hangars_fringe all --replace
    python -m tools.studio.hangars_fringe review --name freedom_hangar --samples 16 --replace

Transcribed from study2_CAD, features, materials and clearance (model units).
Each pad record is its horizontal finish island's XZ extrema. Socket 0 is
the origin of the inspection rays. Clearance only samples sockets 1 through 4.
FRNTHANG has additional platforms above/below the five active OPADH islands.
Berths are exact XZ sockets 1-5 from Study 53 (16.16), independent of the
rounded survey and the archive. The deck always supplies the marking height.
"""

from collections import defaultdict
from dataclasses import dataclass
from math import sin, cos, radians, pi
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
STUDIES = ROOT / "assets" / "studies"
# PAK model XYZ -> Blender (X,-Z,Y) -> Y-up glTF XYZ. No translation.
# Engine basis = identity * registry.metres_per_unit(stats) / EXPORT_SCALE.
EXPORT_SCALE = 1.0
OFFSET = (0, 0, 0)
AXES = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
BORA_PROBES = ((-45.013, -48.014), (-27.533, -26.113), (0.023, -16.624), (27.929, -25.943))


BORA_BERTHS = (
    (-45.0133056640625, -48.01399230957031),
    (-27.532867431640625, -26.1134033203125),
    (0.0227508544921875, -16.623855590820312),
    (27.929122924804688, -25.94329833984375),
    (45.86109924316406, -50.56663513183594),
)
VEGAS_BERTHS = (
    (-35.55467224121094, -49.35295104980469),
    (-16.143051147460938, -21.80322265625),
    (16.447540283203125, -13.447860717773438),
    (46.71382141113281, -24.441162109375),
    (65.72225952148438, -50.22276306152344),
)
TWILIGHT_BERTHS = (
    (-65.12239074707031, 23.8333740234375),
    (-40.70765686035156, 57.960235595703125),
    (0.4595489501953125, 70.81906127929688),
    (41.42877197265625, 58.11822509765625),
    (65.87162780761719, 22.8292236328125),
)


@dataclass(frozen=True)
class Room:
    pak: str
    low: tuple
    high: tuple
    socket: tuple
    probes: tuple
    berths: tuple
    pads: tuple
    floor: float
    roof: float
    # Primary, frame and pad median RGB, livery and work-light tint
    colors: tuple

    @property
    def hub(self):
        return {"FRNTHANG": (16.372, -66.239), "MYSTHANG": (0.49, 0)}.get(self.pak, (0, -64.288))

    @property
    def centers(self):
        return [((x + u) / 2, self.floor, (z + v) / 2) for x, z, u, v in self.pads]


ROOMS = {
    "freedom_hangar": Room(
        "BHANGA",
        (-128.938, -32.637, -93.057),
        (127.7, 44.012, 64.668),
        (0, 0.648, -64.288),
        BORA_PROBES,
        BORA_BERTHS,
        (
            (-75.908, -61.177, -25.114, -20.309),
            (-59.975, -44.804, -10.881, 7.710),
            (-21.454, -35.700, 21.454, 8.402),
            (10.560, -45.790, 59.654, 6.724),
            (23.955, -62.772, 74.749, -21.904),
        ),
        0,
        37.548,
        ((37, 29, 17), (36, 34, 36), (69, 61, 25), (191, 116, 37), (255, 173, 76)),
    ),
    "new_vegas_hangar": Room(
        "FRNTHANG",
        (-255.456, -63.553, -189.856),
        (282.304, 52.810, 223.908),
        (12.361, 0.143, -66.239),
        ((-35.555, -49.353), (-16.143, -21.803), (16.448, -13.448), (46.714, -24.441)),
        VEGAS_BERTHS,
        (
            (-69.538, -63.566, -13.647, -18.403),
            (-51.398, -43.578, 2.764, 14.280),
            (-7.371, -32.352, 40.116, 16.102),
            (29.980, -43.578, 84.142, 14.280),
            (46.391, -63.566, 102.282, -18.403),
        ),
        0,
        22.63,
        ((44, 48, 36), (60, 64, 48), (48, 48, 48), (132, 28, 24), (255, 103, 45)),
    ),
    "deep_fringe_hangar": Room(
        "MYSTHANG",
        (-268.519, -80.951, -254.605),
        (269.242, 56.179, 256.835),
        (0, 0, 0),
        ((-65.122, 23.833), (-40.708, 57.960), (0.460, 70.819), (41.429, 58.118)),
        TWILIGHT_BERTHS,
        (
            (-76.263, 5.135, -45.949, 37.429),
            (-55.108, 36.472, -20.057, 70.852),
            (-12.712, 54.386, 13.691, 77.695),
            (21.031, 36.498, 56.095, 70.859),
            (46.937, 5.140, 77.264, 37.449),
        ),
        0.458,
        46.766,
        ((28, 28, 24), (64, 68, 52), (80, 80, 80), (93, 122, 76), (126, 228, 216)),
    ),
    "liberty_hangar": Room(
        "BHANGB",
        (-91.227, -15.254, -114.225),
        (91.227, 35.751, 23.104),
        (0, 0.648, -64.288),
        BORA_PROBES,
        BORA_BERTHS,
        (
            (-75.768, -62.294, -24.974, -21.328),
            (-60.086, -45.386, -10.992, 7.166),
            (-21.454, -35.700, 21.454, 8.402),
            (10.992, -45.386, 60.086, 7.166),
            (24.974, -62.294, 75.768, -21.328),
        ),
        0,
        32.794,
        ((34, 29, 22), (25, 29, 24), (69, 61, 25), (170, 115, 35), (255, 191, 95)),
    ),
}


def design(name):
    room = ROOMS[name]
    return dict(
        id=name,
        revision="r01",
        schema=1,
        max_texture=1024,
        type="scenery-study",
        units="m",
        axes={"forward": "+Z", "up": "+Y"},
        retail={"package": room.pak, "m_per_unit": EXPORT_SCALE},
        levels=[
            dict(id="near", triangles=95000, min_height_px=180),
            dict(id="far", triangles=9000, min_height_px=0),
        ],
        anchors={
            **{f"pad.{i:02}": (AXES @ p * EXPORT_SCALE).tolist() for i, p in enumerate(room.centers, 1)},
            **{
                f"berth.{i:02}": (AXES @ (x, room.floor, z) * EXPORT_SCALE).tolist()
                for i, (x, z) in enumerate(room.berths, 1)
            },
        },
        bounds_m=[max(b - a + 0.01, 1.34 * abs(a), 1.34 * abs(b)) for a, b in zip(room.low, room.high)],
        required_materials=list(FINISHES),
    )


FINISHES = {k: (k, 0.52, 0.47, {"wear": "Patina"}) for k in ("Armor", "Frame", "Landing", "Trim", "Grille")}
FINISHES.update(
    Recess=("181d21", 0.32, 0.65, {}),
    Alloy=("899093", 0.7, 0.34, {}),
    Signal=("Signal", 0.04, 0.35, {"glow": 5}),
    Work=("Work", 0.03, 0.32, {"glow": 7}),
)


def paint(room, folder):
    """Periodic milled plate, grime in seams, chipped lips, countersunk bolts and slots."""
    from PIL import Image

    rng = np.random.default_rng(4902)
    y, x = np.indices((1024, 1024))

    def noise(n):
        field = Image.fromarray(rng.normal(size=(n, n)).astype("f"))
        return np.asarray(field.resize((1024, 1024), Image.Resampling.BICUBIC))

    grain = noise(1024) * 0.028 + noise(128) * 0.035 + noise(32) * 0.046 + noise(8) * 0.054

    def save(key, rgb):
        np.save(folder / (key + ".npy"), np.clip(rgb, 0, 255).astype(np.uint8))

    for i, key in enumerate(("Armor", "Frame", "Landing", "Trim", "Grille")):
        u, v = ((x + (y // 256 % 2) * 128) % 512, y % 256) if i == 0 else (x % 256, y % 256)
        dx, dy = np.minimum(u, (511 if i == 0 else 255) - u), np.minimum(v, 255 - v)
        edge = np.minimum(np.minimum(dx, dy), (dx + dy - 14) * 0.707)
        ao = 1 - 0.58 * np.exp(-np.maximum(0, edge) / 9)
        shade = ao + grain + 0.13 * noise(4).round() * 0.35
        shade += 0.5 * ((edge >= 3) & (edge < 5)) - 0.32 * (edge < 2)
        radius = np.hypot(dx - 20, dy - 20)
        shade += 0.46 * (radius < 7) - 0.88 * (radius < 5) + 0.4 * (radius < 2)
        if i == 4:
            slot = np.hypot(np.maximum(0, abs(x % 128 - 64) - 44), y % 32 - 16)
            shade += 0.46 * (slot < 10) - 1.18 * (slot < 8)
        if i == 2:
            shade -= 0.24 * ((abs(dx - 32) < 2) | (abs(dy - 32) < 2))
        color = (*room.colors[:4], (43, 46, 47))[i]
        save(key, shade[..., None] * np.array(color) * (1.53 if i != 3 else 1.14))
    save("Patina", np.stack((0 * x, 133 + grain * 240, 125 - grain * 200), axis=2)[::2, ::2])
    for key, color in (("Work", (188, 224, 255)), ("Signal", room.colors[4])):
        save(key, np.ones((32, 32, 3)) * color)


class Fabricator:
    """Work in a bay's transverse, vertical, radial frame. Quads wind outward on solids."""

    def __init__(self, room, near):
        self.room, self.near = room, near
        self.skins = defaultdict(lambda: ([], [], []))
        self.frame(0)

    def frame(self, degrees, origin=(0, 0)):
        a = radians(degrees)
        self.c, self.s, self.origin = cos(a), sin(a), origin

    def world(self, p):
        x, y, z = p
        return self.origin[0] + self.c * x + self.s * z, y, self.origin[1] + self.c * z - self.s * x

    def face(self, mat, *pts):
        points, faces, charts = self.skins[self.part, mat]
        faces.append(tuple(range(len(points), len(points) + len(pts))))
        points.extend(map(self.world, pts))
        normal = np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0]))
        a = int(np.argmax(abs(normal)))
        pitch = 6 if mat == "Grille" else 15
        charts.append([(p[(a + 1) % 3] / pitch, p[(a + 2) % 3] / pitch) for p in pts])

    def box(self, mat, pos, size, inside=False):
        center = np.array(pos)
        axes = np.diag(size) * 0.5
        for k in range(3):
            a, b, c = axes[k], axes[(k + 1) % 3], axes[(k + 2) % 3]
            for side in (-1, 1):
                mid, u = center + side * a, b * side * (-1 if inside else 1)
                self.face(mat, mid - u - c, mid + u - c, mid + u + c, mid - u + c)

    def bar(self, mat, start, end, width, depth=None, sides=4):
        a, b = np.array(start), np.array(end)
        n = (b - a) / np.linalg.norm(b - a)
        u = np.cross(n, (0, 1, 0) if abs(n[1]) < 0.96 else (1, 0, 0))
        u /= np.linalg.norm(u)
        v = np.cross(n, u)
        angles = (np.arange(sides) + 0.5) * 2 * pi / sides
        ring = [(u * width * cos(t) + v * (depth or width) * sin(t)) / (2 * cos(pi / sides)) for t in angles]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            self.face(mat, a + p, a + q, b + q, b + p)
        self.face(mat, *(a + p for p in reversed(ring)))
        self.face(mat, *(b + p for p in ring))

    def deck(self, mat, outline, y, bottom, edge="Frame"):
        # Counterclockwise in XZ means downward in XYZ.
        top = [(x, y, z) for x, z in outline]
        foot = [(x, bottom, z) for x, z in outline]
        self.face(mat, *reversed(top))
        self.face("Recess", *foot)
        for i in range(len(top)):
            self.face(edge, top[i - 1], top[i], foot[i], foot[i - 1])

    def digit(self, number, x, y, z, scale, vertical=False):
        # Keep coplanar floor strokes clear of the horizontal bars.
        height = 0.85 if vertical else 0.80
        strokes = (
            (0, 1, 1, 0.18),
            (0.5, 0.5, 0.18, height),
            (0.5, -0.5, 0.18, height),
            (0, -1, 1, 0.18),
            (-0.5, -0.5, 0.18, height),
            (-0.5, 0.5, 0.18, height),
            (0, 0, 1, 0.18),
        )
        for k in ("12", "01643", "01236", "1256", "05623")[number - 1]:
            u, v, w, h = (a * scale for a in strokes[int(k)])
            if vertical:
                self.box("Work", (x - u, y + v, z), (w, h, 0.06))
            else:
                self.face(
                    "Alloy",
                    (x - u - w / 2, y, z + v - h / 2),
                    (x - u - w / 2, y, z + v + h / 2),
                    (x - u + w / 2, y, z + v + h / 2),
                    (x - u + w / 2, y, z + v - h / 2),
                )


def pad(f, i):
    room, num = f.room, i + 1
    twilight = room.pak == "MYSTHANG"
    x, y, z = room.centers[i]
    left, front, right, rear = room.pads[i]
    f.part = f"Lift {num:02}"
    f.frame((i - 2) * 36, room.hub)

    # Clip each measured island to its spoke. Leave an expansion gap at the joints.
    def local(u, v):
        u, v = u - room.hub[0], v - room.hub[1]
        return u * f.c - v * f.s, u * f.s + v * f.c

    cut = 4.6 if twilight else 2.7
    poly = [
        local(a, b)
        for a, b in (
            (left + cut, front),
            (right - cut, front),
            (right, front + cut),
            (right, rear - cut),
            (right - cut, rear),
            (left + cut, rear),
            (left, rear - cut),
            (left, front + cut),
        )
    ]
    for side in (-1, 1):
        clipped = []
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = (v * 0.324 - side * u - 0.12 for u, v in (p, q))
            if a >= 0:
                clipped.append(p)
            if (a < 0) != (b < 0):
                clipped.append(tuple(u + (v - u) * a / (a - b) for u, v in zip(p, q)))
        poly = clipped
    f.deck("Landing", poly, y, y - 1.7, "Trim")
    for j, (u, v) in enumerate(poly):
        a, b = poly[j - 1]

        def inset(t, fraction):
            cx, cz = local(x, z)
            return (
                (a + (u - a) * t) * (1 - fraction) + cx * fraction,
                y + 0.008,
                (b + (v - b) * t) * (1 - fraction) + cz * fraction,
            )

        for t, span, key in ((0.025, 0.042, "Recess"), (0.067, 0.02, "Trim")):
            f.face(key, inset(0, t), inset(0, t + span), inset(1, t + span), inset(1, t))
        if f.near:
            for k in range(10):
                t = k / 10
                f.face(
                    "Alloy" if k % 4 else "Signal",
                    inset(t, 0.037),
                    inset(t + 0.013, 0.055),
                    inset(t + 0.062, 0.055),
                    inset(t + 0.049, 0.037),
                )
        if f.near:
            for t in (0.18, 0.5, 0.82):
                f.bar(
                    "Signal",
                    (a + (u - a) * (t - 0.04), y - 0.07, b + (v - b) * (t - 0.04)),
                    (a + (u - a) * (t + 0.04), y - 0.07, b + (v - b) * (t + 0.04)),
                    0.4,
                    0.12,
                )
    # CCW convex deck. Signed distances to each supporting line also test containment.
    outline = np.array(poly)
    edges = np.roll(outline, -1, axis=0) - outline
    inward = edges[:, [1, 0]] * (-1, 1) / np.linalg.norm(edges, axis=1)[:, None]

    def distances(point):
        return ((point - outline) * inward).sum(axis=1)

    berth = room.berths[i]
    clearance = distances(local(*berth))
    # The inner edge of the perimeter trim is 8.7% of the way to the survey center.
    trim = 0.087 * distances(local(x, z))
    available = (clearance - np.maximum(2.0, trim + 0.15)).min()
    if available <= 0:
        raise ValueError(f"{room.pak} berth {num} outside usable deck")

    f.frame((i - 2) * 36, berth)
    radius = 9 if twilight else 12
    scale = min(1.0, available / (radius + 1.3))  # Include outer tabs even at Far.
    count = 96 if f.near else 16
    for k in range(count):
        a, b = 2 * pi * k / count, 2 * pi * (k + 1) / count

        def pt(r, t):
            r *= scale
            return (r * cos(t), y + 0.012, r * sin(t))

        for r, w, key in (
            (radius, 0.55, "Trim"),
            (radius - 0.82, 0.13, "Alloy"),
            (radius - 2, 0.15, "Work"),
            (radius * 0.58, 0.36, "Recess"),
            (radius * 0.54, 0.1, "Alloy"),
        ):
            if (not f.near and r != radius) or (key == "Work" and k % 12 > 2):
                continue
            f.face(key, pt(r, a), pt(r, b), pt(r + w, b), pt(r + w, a))
        if f.near and k % 3 == 0:
            for r, w, key in ((radius + 0.6, 0.7, "Alloy"), (radius - 1.6, 0.64, "Recess")):
                f.face(key, pt(r, a), pt(r, a + 0.019), pt(r + w, a + 0.019), pt(r + w, a))
    f.digit(num, 0, y + 0.015, 0, radius * 0.29 * scale)
    if f.near:
        for sign in (-1, 1):
            for j in range(7):
                d = sign * radius * 0.37 * scale
                f.box("Recess", (d, y + 0.005, (j * 0.74 - 2.2) * scale), (0.46 * scale, 0.012, 0.5 * scale))
        for a in range(16):
            angle = a * pi / 8
            r = (radius - 0.41) * scale
            px, pz = r * cos(angle), r * sin(angle)
            f.bar("Alloy", (px, y - 0.13, pz), (px, y + 0.018, pz), 0.21 * scale, sides=8)


def gallery(f, d, height, width, number):
    """A recessed cyclopean shutter with side guides and an operations gallery."""
    box, bar = f.box, f.bar
    vegas = f.room.pak == "FRNTHANG"
    liberty = f.room.pak == "BHANGB"
    span = 19.76 if f.room.pak == "BHANGA" else 14 if liberty else 16
    h = 15.44 if f.room.pak == "BHANGA" else 12
    y = 6.74 if f.room.pak == "BHANGA" else 0
    top = y + h
    box("Armor", (0, (height - 6) / 2, d + 1), (width, height + 6, 2))
    box("Recess", (0, y + h * 0.5, d - 0.24), (span * 2 + 2, h + 2, 0.48))
    # The leaves are split at the centre and stop behind the locking dogs.
    for s in (-1, 1):
        box("Frame", (s * span * 0.5, y + h * 0.5, d - 0.6), (span - 0.28, h, 0.26))
        box("Trim", (s * (span + 0.6), y + h * 0.5, d - 1), (1.4, h + 1, 1.8))
        box("Signal", (s * (span + 0.6), y + h * 0.54, d - 1.95), (0.25, h * 0.6, 0.2))
        bar("Alloy", (s * (span - 4), top, d - 1.2), (s * span, top - 4, d - 1.2), 1.15)
        if f.near:
            for j in range(5):
                yy = y + h * (j + 0.5) / 5
                box("Armor", (s * span * 0.52, yy, d - 0.8), (span * 0.88, h * 0.18, 0.21))
                box("Grille", (s * span * 0.54, yy, d - 0.94), (span * 0.62, h * 0.095, 0.14))
                box("Alloy", (s * 0.69, yy, d - 1), (0.82, h * 0.17, 0.59))
                for t in (-1, 1):
                    box("Recess", (s * 0.69, yy + t * 0.59, d - 1.31), (0.32, 0.32, 0.08))
            for j in range(14):
                u = s * (j + 0.5) * span / 14
                bar("Trim", (u - 0.24, y + 0.33, d - 1.26), (u + 0.24, y + 1.24, d - 1.26), 0.55)
            for j in range(4):
                u = s * (span + 2.4 + j * 1.21)
                bar("Alloy" if j % 2 else "Trim", (u, -4, d - 1), (u, height - 0.9, d - 1), 0.81, sides=10)
                for yy in (2, top - 2, top + 3):
                    bar("Frame", (u, yy, d - 1), (u, yy + 0.7, d - 1), 1.08, sides=10)
    box("Frame", (0, top + 0.85, d - 1.15), (span * 2 + 4, 1.7, 2.3))
    box("Work", (0, top + 0.72, d - 2.34), (span * 1.6, 0.25, 0.16))
    # Cantilevered deck and lit observation slit
    cy = top + 2.3
    box("Grille", (0, cy, d - 2.25), (width, 0.76, 4.5))
    box("Trim", (0, cy, d - 4.5), (width, 0.49, 0.22))
    box("Recess", (0, cy + 2.55, d - 0.5), (width * 0.82, 3.8, 1))
    box("Frame", (0, cy + 2.67, d - 2), (5.5, 4.84, 2.5))
    f.digit(number, 0, cy + 2.7, d - 3.28, 1.62, True)
    for s in (-1, 1):
        n = 12 if f.near else 2
        step = (width * 0.4 - 3.4) / n
        for j in range(n):
            u = s * (3.4 + step * (j + 0.5))
            box(
                "Work" if (j + number) % 5 else "Signal",
                (u, cy + 3, d - 1.12),
                (step * 0.76, 1.11 if j % 4 else 0.52, 0.23),
            )
            if f.near:
                box("Alloy", (u, cy + 1, d - 4.38), (0.12, 1.7, 0.12))
                box("Frame", (u, cy + 2.5, d - 1.4), (0.13, 3.65, 0.8))
                bar("Frame", (u, cy - 0.43, d - 4), (u, cy - 3, d - 0.3), 0.25)
        if f.near:
            for yy in (0.95, 1.76):
                box("Alloy", (s * width * 0.25, cy + yy, d - 4.38), (width * 0.5, 0.105, 0.105))
            for j in range(8):
                u = s * (3.4 + j * 1.51)
                box("Grille", (u, cy + 6, d - 0.52), (1.36, 2.57, 1.04))
                box("Signal" if vegas else "Trim", (u, cy + 4.53, d - 1.04), (1.29, 0.17, 0.14))


def truss(f, start, end, high, low):
    """Twin chord Warren girder with cable tray, ceramic isolators and strip fixtures."""
    bar, box = f.bar, f.box

    def y(t):
        return high + (low - high) * (t - start) / (end - start)

    def rail(mat, x, offset, w, h, a=start, b=end):
        bar(mat, (x, y(a) + offset, a), (x, y(b) + offset, b), w, h)

    rail("Frame", 0, 0, 3.9, 1)
    rail("Armor", 0, -3.8, 3.65, 0.78)
    rail("Work", 0, -4.26, 1.1, 0.18, start + 2, end - 2)
    box("Frame", (0, (low - 6) / 2, end - 1.6), (4.2, low + 6, 3.2))
    box("Trim", (0, low * 0.36, end - 3.36), (2.75, low * 0.71, 0.32))
    bar("Frame", (0, low * 0.46, end - 1), (0, y(end - 13) - 3.65, end - 13), 2.8)
    for s in (-1, 1):
        count = 14 if f.near else 4
        for j in range(count):
            a = start + (end - start) * j / count
            b = start + (end - start) * (j + 1) / count
            bar(
                "Alloy" if f.near else "Frame",
                (s * 1.36, y(a) - 3.7 * (j % 2), a),
                (s * 1.36, y(b) - 3.7 * (1 - j % 2), b),
                0.44,
            )
            if f.near:
                box("Frame", (s * 1.4, y(a) - 1.9, a), (0.45, 3.78, 0.48))
                box("Recess", (s * 0.62, y(a) - 4.27, a), (1.4, 0.34, 0.46))
                bar("Trim", (s * 1.66, y(a) - 3.74, a), (s * 2.12, y(a) - 3.74, a), 0.74, sides=8)
        if f.near:
            rail("Trim", s * 1.84, -3.79, 0.32, 0.28)
            for x in (0.52, 1.29):
                bar("Alloy", (s * x, 0.1, end - 3.96), (s * x, low - 5, end - 3.96), 0.49, sides=10)
            for k in range(9):
                box("Frame", (s * 0.95, low * 0.09 * k + 0.55, end - 3.85), (1.72, 0.34, 1.28))
                box("Signal", (s * 0.95, low * 0.09 * k + 0.55, end - 4.51), (0.72, 0.14, 0.12))


def chamber(room, near):
    f = Fabricator(room, near)
    lo, hi = np.array(room.low), np.array(room.high)
    f.part = "Pressure hull"
    f.box("Armor", (lo + hi) / 2, hi - lo, inside=True)
    twilight, vegas = room.pak == "MYSTHANG", room.pak == "FRNTHANG"
    freedom = room.pak == "BHANGA"
    depth = {"BHANGA": 126, "BHANGB": 84, "FRNTHANG": 90, "MYSTHANG": 153}[room.pak]
    for i in range(5):
        pad(f, i)
        f.frame((i - 2) * 36, room.hub)
        f.part = f"Sector {i + 1:02}"
        d = 119 if freedom and i in (0, 4) else depth
        w = d * 0.32492
        h = room.roof
        if twilight:
            # Detached landing tables over a deep service well. Short transfer bridges.
            f.box("Grille", (0, -0.87, 49), (12, 2.58, 14))
            for s in (-1, 1):
                f.box("Trim", (s * 5.84, -0.61, 49), (0.51, 2.04, 14))
                f.box("Signal", (s * 5.84, 0.425, 49), (0.18, 0.04, 13))
                f.bar("Frame", (s * 7, -1.36, 71), (s * 7, -34, 45), 2.5)
                f.box("Armor", (s * 19, 10, d), (14, 54, 18))
            f.box("Frame", (0, -17, 43), (30, 33, 4))
        else:
            f.deck("Grille", [(-8, 25), (8, 25), (w, d), (-w, d)], -1.76, -3.6)
        if vegas:
            # Stacked maintenance decks. The upper platform's underside rises toward the hub.
            for level in (-27.786, 27.786):
                f.deck("Frame", [(-10, 31), (10, 31), (w, d), (-w, d)], level, level - 2)
                f.box("Signal", (0, level - 1, 30.9), (19, 0.36, 0.26))
            f.face("Armor", (-10, 25.7, 31), (10, 25.7, 31), (w, 17, d), (-w, 17, d))
        elif not twilight:
            f.face("Armor", (-7, h, 21.55), (7, h, 21.55), (w, h, d), (-w, h, d))
        portal(f, d)
        gallery(f, d, room.roof if not vegas else 46.685, w * 2, i + 1)
        machinery(f, twilight, vegas)
    for i in range(6):
        f.part = f"Keel {i + 1:02}"
        f.frame(-90 + 36 * i, room.hub)
        truss(
            f,
            27 if not twilight else 7,
            57 if twilight else 80,
            room.roof - 0.56,
            21.369 if twilight else 22.5 if vegas else room.roof - 2,
        )
    return f.skins


def machinery(f, twilight, vegas):
    """Cooling racks around the pit and the exposed underside of the roof."""
    box, bar = f.box, f.bar
    r = 41 if twilight else 25
    y = -1 if twilight else -3
    width = r * 0.615
    box("Frame", (0, y - 5, r), (width, 10, 2))
    box("Grille", (0, y - 5, r - 1), (width - 0.5, 7.8, 0.45))
    box("Trim", (0, y - 0.7, r - 1), (width, 0.72, 0.72))
    box("Signal", (0, y - 1.4, r - 1.48), (width * 0.89, 0.21, 0.18))
    for side in (-1, 1):
        x = side * width * 0.42
        bar("Armor", (x, y, r - 1), (x, f.room.low[1] + 1, r - 1), 2.4, sides=8)
        for yy in (-3, -8):
            bar("Alloy", (x, y + yy, r - 1), (x, y + yy - 0.47, r - 1), 2.71, sides=8)
    if not f.near:
        for side in (-1, 1):
            for j in range(3):
                x = side * (1.4 + 1.27 * j)
                bar("Frame", (x, y - 9, r - 3), (x, f.room.low[1] + 1, r - 3), 0.83)
        return
    for j in range(-4, 5):
        x = width * j * 0.084
        box("Frame", (x, y - 5, r - 1.53), (0.31, 7.25, 0.51))
        for k in range(5):
            box("Trim" if k == 0 else "Armor", (x, y - 2.7 - k * 1.2, r - 1.84), (1.1, 0.55, 0.18))
    for side in (-1, 1):
        for j in range(3):
            x = side * (1.4 + 1.27 * j)
            bar("Alloy", (x, y - 9, r - 1), (x, y - 9, r - 3), 0.79, sides=8)
            bar("Frame", (x, y - 9, r - 3), (x, f.room.low[1] + 1, r - 3), 0.83, sides=8)
            if not twilight:
                high = 24.9 if vegas else f.room.roof - 0.82
                low = 18 if vegas else high
                bar("Frame", (x, high, 32), (x, low, 76), 0.82, sides=8)
                for k in range(6):
                    z = 34 + k * 8
                    yy = high + (low - high) * (z - 32) / 44
                    box("Trim", (x, yy, z), (1.03, 1.06, 0.48))
        if not twilight:
            for k in range(4):
                z = 37 + k * 10
                yy = high + (low - high) * (z - 32) / 44 - 1
                box("Frame", (side * 6, yy, z), (10, 0.46, 1.7))
                box("Work", (side * 7.4, yy - 0.28, z), (4, 0.11, 0.42))


def portal(f, d):
    """Separate pressure arches from the distant service wall."""
    box, bar = f.box, f.bar
    pak = f.room.pak
    r, x, h = {
        "MYSTHANG": (52, 14, 14.382),
        "FRNTHANG": (78, 22, 17),
        "BHANGA": (92, 26, 29),
        "BHANGB": (78, 22, 22),
    }[pak]
    if pak == "MYSTHANG":
        # Five tall light wells behind the open door lintels.
        box("Armor", (0, 30, r + 1), (2 * x + 5, 29, 4))
        for j in range(-3, 4):
            box("Grille", (j * 4, 30, r - 1.3), (3, 27, 0.81))
            box("Work", (j * 4, 32, r - 1.77), (0.32, 21, 0.26))
    for s in (-1, 1):
        box("Frame", (s * x, (h - 6) / 2, r), (3.5, h + 6, 4))
        box("Trim", (s * x, h * 0.42, r - 2.23), (2.16, h * 0.88, 0.54))
        box("Signal", (s * x, h * 0.44, r - 2.58), (0.4, h * 0.68, 0.2))
        bar("Frame", (s * x, h - 6, r), (s * (x - 6), h, r), 3, 3.4)
        bar("Alloy", (s * x, h - 6, r - 1.93), (s * (x - 6), h, r - 1.93), 0.69)
        if pak == "BHANGB":
            box("Armor", (s * x, 2.179, r - 2.4), (5, 4.358, 4))
        if pak == "FRNTHANG":
            bar("Trim", (s * x, h, r), (s * 9, 24, 36), 1.9, 0.82)
            bar("Signal", (s * x, h - 0.6, r), (s * 9, 23.4, 36), 0.52, 0.24)
        if pak == "BHANGA":
            # Twin pressure reservoirs with banding and feed lines.
            u = s * 27
            bar("Armor", (u, -3, d - 13), (u, 28, d - 13), 8, sides=16 if f.near else 6)
            for y in (1, 19, 27):
                bar("Trim", (u, y, d - 13), (u, y + 0.8, d - 13), 8.55, sides=16 if f.near else 6)
        if f.near:
            for j in range(7):
                y = h * (j + 0.5) / 7
                box("Recess", (s * x, y, r - 2.68), (2.88, 0.33, 0.31))
                for sign in (-1, 1):
                    u = s * x + sign * 0.96
                    bar("Alloy", (u, y, r - 2.74), (u, y, r - 2.98), 0.24, sides=6)
        for j in range(3):
            u = s * (x - 3 - j * 1.12)
            sides = 8 if f.near else 4
            bar("Alloy", (u, h + 1, r), (u, h + 4, r), 0.65, sides=sides)
            bar("Frame", (u, h + 4, r), (u, h + 4, d - 2), 0.72, sides=sides)
    box("Armor", (0, h + 1, r), (2 * x + 4, 2, 4.5))
    box("Grille", (0, h + 1, r - 2.33), (2 * x - 3, 1.5, 0.41))
    box("Signal", (0, h + 0.52, r - 2.62), (2 * x - 6, 0.18, 0.22))
    box("Work", (0, h - 0.15, r), (x, 0.31, 1.28))


def author(name, folder):
    import bpy
    from tools.studio.author import export_level, item, normals
    from tools.studio.special_mission_props import finish, skin_mesh

    spec = design(name)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    images = {}
    materials = {k: finish(k, row, folder, images) for k, row in FINISHES.items()}
    root = item(name, None, scene.collection)
    root["contract"], root["revision"] = spec["schema"], spec["revision"]
    anchors = bpy.data.collections.new("Anchors")
    scene.collection.children.link(anchors)
    for key, position in spec["anchors"].items():
        item("anchor." + key, None, anchors, root).location = position
    for level in ("near", "far"):
        group = bpy.data.collections.new(level)
        scene.collection.children.link(group)
        for (part, key), (points, faces, uvs) in chamber(ROOMS[name], level == "near").items():
            label = f"{part} | {key} | {level}"
            xyz = np.array(points) @ AXES.T * EXPORT_SCALE
            mesh = skin_mesh(label, xyz.tolist(), faces, uvs, materials[key])
            normals(item(label, mesh, group, root))
        group.hide_viewport = group.hide_render = level == "far"
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    for level in ("near", "far"):
        export_level(spec, level, folder / (level + ".glb"))


def blender(action, name, folder, samples):
    from tools.probe import blender_path

    result = subprocess.run(
        [
            str(blender_path()),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            action,
            name,
            str(folder),
            str(samples),
        ],
        cwd=folder,
        capture_output=True,
    )
    if result.returncode:
        print((result.stdout + result.stderr)[-2400:].decode(errors="replace"))
        result.check_returncode()


def build(name, replace=False):
    from tools.studio import scrub
    from tools.studio.contract import verify_pair
    from tools.studio.special_mission_props import install

    target = STUDIES / name / "r01"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        paint(ROOMS[name], folder)
        blender("author", name, folder, 0)
        stats = verify_pair(folder, design(name))
        print(name, [r["triangles"] for r in stats.values()], flush=True)
        scrub.clean(folder / "source.blend")
        for file in ("near.glb", "far.glb", "source.blend"):
            install(folder / file, target / file, replace)


def render(name, folder, samples):
    from tools.studio.alpha_starbase import open_model, capture
    from tools.studio.special_mission_props import aim, lamp

    room = ROOMS[name]
    scene = open_model(STUDIES / name / "r01" / "near.glb", samples)
    scene.cycles.max_bounces = 3
    scene.cycles.denoiser = "OPTIX"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.use_persistent_data = True
    hx, hz = room.hub
    twilight = room.pak == "MYSTHANG"
    vegas = room.pak == "FRNTHANG"

    def coord(x, y, z):
        return (AXES @ [x + hx, y, z + hz]).tolist()

    def light(a, b, power, size, color):
        lamp(scene, power * (0.043 if twilight else 0.065), coord(*a), coord(*b), size, color)

    ice, amber = (0.54, 0.74, 1), (1, 0.54, 0.23)
    if twilight:
        ice, amber = (0.35, 0.87, 1), (1, 0.62, 0.27)
    for i, (x, y, z) in enumerate(room.centers):
        x, z = x - hx, z - hz
        high = 15 if vegas else 27
        light((x, high, z), (x, 0, z), 43000 if vegas else 103000, 15, ice)
        light((x * 1.3, 10, z * 1.3), (x * 1.72, 7, z * 1.72), 24000, 10, amber)
        light((x, 8, z), (x, room.roof, z), 37000, 13, ice)
        if twilight or room.pak == "BHANGA":
            light((x * 1.82, 18, z * 1.82), (x * 2.4, 14, z * 2.4), 103000, 18, ice)
    light((0, 12, 0), (0, 5, 55), 165000, 35, (1, 0.89, 0.74))

    def shot(key, eye, target, lens, ortho=None, clip=0.1):
        cam = aim(scene, coord(*eye), coord(*target), lens, ortho=ortho)
        cam.data.clip_start = clip
        if ortho:
            cam.rotation_euler = (0, 0, pi)
        w = 3840 if key in ("review", "plan") else 1920
        capture(scene, folder / (key + ".png"), w, w * 9 // 16)

    shot("review", (0, 17 if vegas else 19 if twilight else 25, -24), (0, 9 if twilight else 6, 54), 15)
    shot("plan", (0, 150, 40), (0, 0, 40), 50, 184, 145)
    for j, angle in enumerate((-62, -21, 21, 62)):
        a = radians(angle)
        shot("turn" + str(j), (0, 6, 0), (54 * sin(a), 5, 54 * cos(a)), 22)
    shot("detail0", (11, 8, 22), (-5, 5, 66), 26)
    shot("detail1", (-12, 3, 38), (4, 0.3, 57), 32)
    shot("detail2", (4, 8, 15), (17, room.roof - 5, 50), 24)
    shot("detail3", (33, 12, 21), (-40, 4, 45), 24)


def review(name, samples, replace=False):
    from PIL import Image
    from tools.studio.special_mission_props import install

    target = STUDIES / name / "r01"
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        blender("render", name, folder, samples)
        for key, source in (("review", None), ("plan", None), ("sheet", "detail"), ("turnaround", "turn")):
            out = folder / (key + ".png")
            if source:
                plate = Image.new("RGB", (3840, 2160))
                for j in range(4):
                    with Image.open(folder / (source + str(j) + ".png")) as im:
                        plate.paste(im, (j % 2 * 1920, j // 2 * 1080))
            else:
                with Image.open(out) as im:
                    plate = im.convert("RGB")
            plate.save(out)
            install(out, target / out.name, replace)
        print(name, "reviewed", flush=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        action, key, tmp, count = sys.argv[sys.argv.index("--") + 1 :]
        if action == "author":
            author(key, Path(tmp))
        elif action == "render":
            render(key, Path(tmp), int(count))
    else:
        import argparse

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("mode", choices=("build", "review", "all"))
        parser.add_argument("--name", choices=ROOMS)
        parser.add_argument("--replace", action="store_true")
        parser.add_argument("--samples", type=int, default=10)
        args = parser.parse_args()
        if args.samples < 1:
            parser.error("--samples must be positive")
        for name in [args.name] if args.name else ROOMS:
            if args.mode != "review":
                build(name, args.replace)
            if args.mode != "build":
                review(name, args.samples, args.replace)
