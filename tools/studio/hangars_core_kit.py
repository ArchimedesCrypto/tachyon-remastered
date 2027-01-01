"""Architectural kit. Local +Z points out of a berth, +Y points up."""

from collections import defaultdict
from math import cos, sin, radians, pi

import numpy as np

from tools.studio.hangars_core import frame, stations


class Kit:
    def __init__(self, room, near):
        self.room, self.near = room, near
        self.skins = defaultdict(lambda: ([], [], []))
        self.at()

    def at(self, origin=(0, 0, 0), basis=np.eye(3)):
        self.origin, self.basis = np.array(origin), basis

    def face(self, key, points, uv=None):
        pts = np.asarray(points)
        if uv is None:
            u = pts[1] - pts[0]
            u = u / np.linalg.norm(u)
            n = np.cross(u, pts[-1] - pts[0])
            v = np.cross(n / np.linalg.norm(n), u)
            pitch = {
                "Stripe": 4,
                "Port": 6,
                "Wall": 32,
                "Frame": 14,
                "Shutter": 23,
            }.get(key, 16)
            uv = (pts - pts[0]) @ np.stack([u, v], axis=1) / pitch
        verts, faces, charts = self.skins[key]
        faces.append(list(range(len(verts), len(verts) + len(pts))))
        verts.extend(pts @ self.basis.T + self.origin)
        charts.append(uv)

    def solid(self, key, a, b, *, open_base=False):
        # Sections wind toward the second cap.
        self.face(key, a[::-1])
        self.face(key, b)
        for i in range(len(a)):
            if open_base and i == 1:  # horizontal bottom edge of a box
                continue
            self.face(key, [a[i - 1], a[i], b[i], b[i - 1]])

    def box(self, key, x, y, z, w, h, d, bevel=0, roll=0, *, open_base=False):
        a, b = w / 2, h / 2
        f = min(bevel, a * 0.8, b * 0.8) if self.near else 0
        outline = [(-a, -b), (a, -b), (a, b), (-a, b)]
        if f:
            outline = [
                (-a + f, -b),
                (a - f, -b),
                (a, -b + f),
                (a, b - f),
                (a - f, b),
                (-a + f, b),
                (-a, b - f),
                (-a, -b + f),
            ]
        s, c = sin(radians(roll)), cos(radians(roll))
        self.solid(
            key,
            *[
                [(x + i * c - j * s, y + i * s + j * c, k) for i, j in outline]
                for k in (z - d / 2, z + d / 2)
            ],
            open_base=open_base,
        )

    def pipe(self, key, start, end, r, n=12):
        axis = np.subtract(end, start).astype(float)
        axis /= np.linalg.norm(axis)
        u = np.cross(axis, np.eye(3)[np.argmin(abs(axis))])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        ring = [r * (cos(t) * u + sin(t) * v) for t in np.arange(n) * 2 * pi / n]
        self.solid(key, start + np.array(ring), end + np.array(ring))

    def girder(self, x, y, z, w, h, d):
        self.box("Frame", x, y, z, w, h, d, 0.42)
        if self.near:
            for side in (-1, 1):
                self.box("Trim", x, y + side * h * 0.48, z, w + 0.21, 0.24, d, 0.07)
            self.box("Black", x, y, z - d / 2 - 0.04, w * 0.84, h * 0.53, 0.12, 0.15)

    def shell(self):
        r = self.room
        left, b, back = r.low
        h, t, front = r.high
        x, z = r.hub
        rim = [(left, back)]
        for pos, rot, w in stations(r):
            for side in (-1, 1):
                edge = pos + rot @ [side * (w / 2 + 3), 0, 1.1]
                rim.append(
                    (
                        np.clip(edge[0], left, h),
                        front if pos[2] > front - 2 else min(front, edge[2]),
                    )
                )
        rim.append((h, back))
        # Clockwise in the XZ plan. Single skins face the interior.
        for i, (a, c) in enumerate(rim):
            u, v = rim[i - 1]
            self.face("Wall", [(u, t, v), (a, t, c), (a, b, c), (u, b, v)])
            self.face("Frame", [(x, b, z), (u, b, v), (a, b, c)])
            self.face("Wall", [(x, t, z), (a, t, c), (u, t, v)])
        # Transfer platform and lower maintenance level.
        self.box("Frame", x, r.floor - 8, z, (h - left) * 0.83, 1.5, (z - back) * 1.76)
        self.box("Wall", x, r.floor - 2.4, z, 39, 2, (z - back) * 1.7)
        for i in range(-3, 4):
            self.girder(
                x + i * 18, t - 2, back + (z - back) * 0.45, 2, 3, (z - back) * 0.88
            )
            self.box(
                "Arc",
                x + i * 18,
                t - 3.55,
                back + (z - back) * 0.43,
                0.67,
                0.21,
                (z - back) * 0.72,
            )
        for side in (-1, 1):
            self.box(
                "Trim", x + side * 17, r.floor - 1.32, z, 0.6, 0.2, (z - back) * 1.65
            )
        # Rear operations gallery with a recessed continuous window band.
        self.box("Frame", x, 13, back + 1, (h - left) * 0.81, 15, 2, 2)
        self.box("Port", x, 14, back + 2.1, (h - left) * 0.78, 4, 0.3)
        if self.near:
            for j in range(-12, 13):
                self.box("Trim", x + j * (h - left) * 0.032, 14, back + 2.5, 0.55, 7, 1)
            for j in range(-5, 6):
                self.box("Arc", x + j * 12, 8, back + 2.2, 9, 0.25, 0.6)

    def pad(self, index, origin, basis, w):
        r = self.room
        a, c, b, d = r.pads[index]
        x, z = r.hub
        # Intersect the measured extents with the radial sector. A narrow
        # expansion joint separates adjacent islands despite overlapping AABBs.
        poly = np.array([[a, c], [a, d], [b, d], [b, c]], float)
        radial = basis[np.ix_([0, 2], [0, 2])]
        for plane in ([1, 0.32492], [-1, 0.32492]):
            dist = (poly - [x, z]) @ radial @ plane - 0.19
            cut = []
            for i, p in enumerate(poly):
                if (dist[i - 1] > 0) != (dist[i] > 0):
                    cut.append(
                        p + (poly[i - 1] - p) * dist[i] / (dist[i] - dist[i - 1])
                    )
                if dist[i] > 0:
                    cut.append(p)
            poly = np.array(cut)
        center = np.array([(a + b) / 2, (c + d) / 2])
        local = (poly - center) @ radial
        self.at((center[0], r.floor, center[1]), basis)
        top = np.insert(local, 1, 0.0, axis=1)
        self.face("Deck", top, local / 51 + 0.5)
        for i, p in enumerate(top):
            q = top[i - 1]
            self.face("Frame", [q - [0, 2.021, 0], p - [0, 2.021, 0], p, q])
            mid = (q + p) / 2
            length = np.linalg.norm(p - q)
            turn = frame(np.degrees(np.arctan2(q[2] - p[2], p[0] - q[0])))
            self.at([*self.origin], basis @ turn)
            mx, _, mz = turn.T @ mid
            self.box("Safety", mx, 0.012, mz - 0.59, length * 0.92, 0.024, 0.24)
            if self.near or length > 6:
                self.box("Black", mx, 0.018, mz - 1.08, length * 0.87, 0.036, 0.54)
                for j in range(6):
                    self.box(
                        "Arc" if j in (0, 5) else "Trim",
                        mx + (j - 2.5) * length * 0.14,
                        0.05,
                        mz - 1.08,
                        length * 0.102,
                        0.05,
                        0.26,
                    )
            self.at(self.origin, basis)
        # The structural supports stay under the measured island centre.
        self.box("Frame", 0, -2.57, 0, 18, 1.1, 32, 0.32)
        for side in (-1, 1):
            self.box(
                "Trim",
                side * 8,
                -(r.floor - r.low[1]) / 2 - 1,
                0,
                3,
                r.floor - r.low[1] - 2,
                8,
                0.6,
            )

        # Clockwise XZ edges have inward normals (dz, -dx). The deepest
        # perimeter band reaches 1.08 + 0.54/2 = 1.35 units into the deck.
        socket = np.array(r.berths[index])
        edges = np.roll(poly, -1, axis=0) - poly
        normals = edges[:, ::-1] * [1, -1] / np.linalg.norm(edges, axis=1)[:, None]
        clearance = np.min(np.sum((socket - poly) * normals, axis=1))
        if clearance <= 2:
            raise ValueError(f"{r.pak} berth {index + 1} outside safe deck interior")
        scale = min(1.0, (clearance - 2) / 15.639)
        self.at((socket[0], r.floor, socket[1]), basis @ np.diag([scale, 1, scale]))
        self.markings()
        if self.near:
            self.hardware()
        self.at(origin, basis)

    def markings(self):
        # The old 1024px tile spanned 51 units. Draw its dial just once,
        # leaving the repeating underlying plate seams and wear continuous.
        unit = 51 / 1024

        def point(radius, angle):
            t = radians(angle)
            return (radius * unit * cos(t), 0.012, radius * unit * sin(t))

        rings = [("Safety", 304, 5), ("Ivory", 122, 3)]
        if self.near:
            rings.extend([("Black", 314, 4), ("Ivory", 246, 2)])
        segments = 12 if self.near else 5
        for key, radius, width in rings:
            for start in range(0, 360, 45):
                angles = np.linspace(start + 3, start + 42, segments + 1)
                for a, b in zip(angles, angles[1:]):
                    self.face(
                        key,
                        [
                            point(radius, a),
                            point(radius - width, a),
                            point(radius - width, b),
                            point(radius, b),
                        ],
                    )
        for angle in range(0, 360, 5 if self.near else 15):
            tip = 284 if angle % 15 == 0 else 272
            self.face(
                "Safety",
                [
                    point(tip, angle - 0.32),
                    point(262, angle - 0.32),
                    point(262, angle + 0.32),
                    point(tip, angle + 0.32),
                ],
            )

    def hardware(self):
        for side in (-1, 1):
            for j in range(10):
                theta = 2 * pi * (j + 0.25 * side) / 10
                u, v = 10 * cos(theta), 10 * sin(theta)
                self.pipe("Black", (u, -0.04, v), (u, 0.025, v), 0.44, 8)
                self.pipe("Ivory", (u, 0.023, v), (u, 0.05, v), 0.24, 6)
                # The deck itself closes the slot at y=0.
                self.box(
                    "Black", side * 9, 0.02, -5 + j, 1.6, 0.04, 0.81, open_base=True
                )
                for k in range(4):
                    self.box(
                        "Wall",
                        side * 9,
                        0.046,
                        -5 + j + (k - 1.5) * 0.18,
                        1.44,
                        0.034,
                        0.089,
                    )
            self.box("Stripe", side * 7.5, 0.021, 8, 3.6, 0.04, 1.3)

    def bay(self, index, w):
        r = self.room
        b = self.box
        top = r.high[1]
        sill, lintel = r.sill, r.lintel
        y, h = (sill + lintel) / 2, lintel - sill
        # Recessed split pressure door and stepped ODORFRMH / IBDOOR surround.
        b("Black", 0, y, -1.32, w + 2.9, h + 3, 1, 1.8)
        for sign in (-1, 1):
            b("Shutter", sign * w * 0.25, y, -1.99, w * 0.49, h, 0.54, 1.1)
            self.girder(sign * (w / 2 + 0.63), y, -2.85, 2.55, h + 4.2, 3.4)
            b("Trim", sign * (w / 2 - 0.96), y, -3.4, 0.8, h - 0.8, 2, 0.3)
            b("Arc", sign * (w / 2 - 1.5), y, -3.32, 0.23, h * 0.78, 0.36)
            b("Stripe", sign * w * 0.25, sill + 1, -2.32, w * 0.449, 1.32, 0.17)
            b("Pilot", sign * 1.1, y, -2.35, 0.23, 3, 0.3)
            if self.near:
                for j in range(5):
                    b(
                        "Frame",
                        sign * w * 0.25,
                        sill + h * (j + 0.5) / 5,
                        -2.36,
                        w * 0.39,
                        0.25,
                        0.27,
                        0.1,
                    )
                    b(
                        "Wall",
                        sign * (w / 2 + 0.64),
                        sill + h * j / 4,
                        -4.63,
                        3.2,
                        1.2,
                        0.61,
                        0.29,
                    )
                    for dx in (-1, 1):
                        px = sign * (w / 2 + 0.64) + dx
                        self.pipe(
                            "Black",
                            (px, sill + h * j / 4, -4.9),
                            (px, sill + h * j / 4, -5.1),
                            0.17,
                            6,
                        )
                b("Trim", sign * (w * 0.25), y + 0.2, -2.55, w * 0.36, 1.9, 0.2, 0.42)
                b("Ivory", sign * (w * 0.25), y + 0.2, -2.68, w * 0.32, 0.15, 0.08)
                for j in range(3):
                    b(
                        "Safety",
                        sign * (w * 0.35 - j * 0.9),
                        y + 0.2,
                        -2.76,
                        0.38,
                        1.55,
                        0.14,
                        roll=-25,
                    )
                b(
                    "Wall",
                    sign * (w / 2 - 2),
                    lintel - 1,
                    -3.94,
                    6,
                    1.44,
                    2,
                    0.22,
                    sign * 45,
                )
        self.girder(0, lintel + 1.35, -3, w + 5, 2.64, 3.2)
        b("Arc", 0, lintel + 0.38, -4.69, w * 0.68, 0.4, 0.26)
        b("Wall", 0, sill - 1.25, -3, w + 4, 2.5, 4, 0.62)
        gap = top - lintel - 3
        b("Frame", 0, top - gap / 2, -2, w + 3, gap, 2.3, 0.47)
        b("Port", 0, lintel + 5, -3.26, w * 0.94, 3.5, 0.35)
        b("Trim", 0, lintel + 3, -4.3, w + 3, 0.58, 4)
        # Berth identifiers on projecting fascia, viewed from negative Z.
        b("Black", 0, lintel + 1.72, -4.8, 6, 3, 0.55, 0.4)
        for code in ("bc", "abdeg", "abcdg", "bcfg", "acdfg")[index]:
            x, j = dict(
                a=(0, 1),
                b=(-0.55, 0.5),
                c=(-0.55, -0.5),
                d=(0, -1),
                e=(0.55, -0.5),
                f=(0.55, 0.5),
                g=(0, 0),
            )[code]
            b(
                "Ivory",
                x,
                lintel + 1.72 + j,
                -5.13,
                1 if not x else 0.21,
                0.21 if not x else 0.89,
                0.16,
            )
        if self.near:
            for j in range(-6, 7):
                b("Frame", j * w * 0.075, lintel + 5, -3.67, 0.33, 3.98, 0.72)
                b("Frame", j * w * 0.076, lintel + 3.65, -6.1, 0.13, 1.42, 0.13)
            for dy in (3.4, 4.2):
                b("Safety", 0, lintel + dy, -6.1, w * 0.96, 0.1, 0.12)
            for x in (-0.35, 0, 0.35):
                b("Black", x * w, lintel + 8.7, -3.4, w * 0.22, 2.9, 0.74, 0.4)
                for k in range(6):
                    b(
                        "Wall",
                        x * w,
                        lintel + 7.65 + k * 0.4,
                        -3.84,
                        w * 0.208,
                        0.19,
                        0.32,
                    )
        # Distinct structural profiles share door hardware but differ in load path.
        for s in (-1, 1):
            if r.pak == "GALHNGA":
                b("Ivory", s * (w / 2 - 1), lintel + 6, -5, 3, 15, 4, 0.75, -s * 19)
                b("Trim", s * w * 0.3, lintel + 11, -5, w * 0.36, 2.7, 4, 0.52)
            elif r.pak == "GALHNGB":
                b("Frame", s * (w / 2 - 0.6), lintel, -5, 4, 12, 5, 0.57, s * 35)
                b("Trim", s * (w / 2 - 0.6), lintel, -7.6, 1.65, 11, 0.51, 0.41, s * 35)
            elif r.pak == "AGTHANG":
                b("Wall", s * w * 0.29, lintel + 11, -4, w * 0.53, 6, 5, 0.67, s * 16)
                b(
                    "Trim",
                    s * w * 0.29,
                    lintel + 10,
                    -6.6,
                    w * 0.49,
                    0.87,
                    0.6,
                    0.27,
                    s * 16,
                )
            else:
                b("Trim", s * w * 0.32, lintel + 8, -5, 1.3, 18, 3, 0.39, s * 34)
                b("Safety", s * w * 0.32, lintel + 8, -6.6, 0.4, 16, 0.5, 0.1, s * 34)
        self.roof(w)

    def roof(self, w):
        t = self.room.high[1]
        b = self.box
        for s in (-1, 1):
            x = s * w * 0.29
            self.girder(x, t - 3, -26, 2.8, 5, 44)
            b("Arc", x, t - 5.59, -26, 0.81, 0.22, 39)
            if self.near:
                for j in range(8):
                    z = -7 - j * 5
                    b("Frame", x, t - 5.72, z, 2, 0.56, 0.43)
                    b("Trim", x, t - 6, z, 0.46, 1.42, 0.52)
                for k in range(3):
                    px = s * (w * 0.29 - 2.6 - k * 0.84)
                    self.pipe("Shutter", (px, t - 3, -47), (px, t - 3, -5), 0.32)
        for j in range(3):
            z = -11 - j * 15
            span = w * (1 - j * 0.21)
            self.girder(0, t - 6.5, z, span, 1.5, 1.8)
            if self.near:
                b("Frame", 0, t - 1, z, span, 1.25, 1.4)
                for k in range(8):
                    b(
                        "Wall",
                        (k - 3.5) * span / 8,
                        t - 3.62,
                        z,
                        0.57,
                        7,
                        0.98,
                        0.12,
                        (-1) ** k * 40,
                    )
                b("Arc", 0, t - 7.3, z, span * 0.44, 0.25, 0.87)
        if self.room.pak == "GALHNGA":
            # Suspended maintenance carriage and twin jaws.
            b("Ivory", 0, 34, -41, 13, 4, 6, 1.6)
            b("Trim", 0, 30, -41, 5, 5, 5, 0.6)
            for s in (-1, 1):
                b("Frame", s * 3, 26, -41, 1.5, 6, 2, 0.5, -28 * s)
                b("Safety", s * 4, 22, -41, 1.7, 4, 2, 0.35, 25 * s)
                self.pipe("Trim", (s * 5, 35, -41), (s * 5, t - 7, -41), 0.69, 8)
            b("Arc", 0, 32, -42, 7, 0.5, 1.6)
        if self.room.pak == "HUBHANG":
            for s in (-1, 1):
                for j in range(10 if self.near else 1):
                    b("Wall", s * 14, 4.45 - j * 0.45, -5.7 - j * 0.86, 4, 0.46, 0.91)
            self.solid(
                "Frame",
                *[
                    [(x, 0.22, -16), (x, -0.3, -16), (x, 4.3, -5), (x, 4.82, -5)]
                    for x in (5, -5)
                ],
            )

    def pillar(self, x, z, angle):
        self.at((x, 0, z), frame(angle))
        t = self.room.high[1]
        base = self.room.low[1]
        b = self.box
        self.girder(0, (t + base) / 2, 0, 5.5, t - base, 4.5)
        b("Trim", 0, 13, -2.6, 4, 23, 1, 0.66)
        b("Arc", 0, 13, -3.19, 1.1, 20, 0.34)
        for y in (2, 25):
            b("Wall", 0, y, -1, 7, 3, 6, 1)
        if self.near:
            for s in (-1, 1):
                self.pipe("Shutter", (s * 2.9, 3, -2.5), (s * 2.9, t - 1, -2.5), 0.52)
                for k in range(6):
                    b("Frame", s * 2.9, 5 + k * 4, -2.5, 1.5, 0.5, 1.5, 0.13)
            for k in range(5):
                b("Frame", 0, 5 + k * 4, -3.5, 3.4, 0.35, 0.48)
            self.pipe("Black", (0, -10, -2), (0, -10, -2.9), 2.38, 24)
            for j in range(10):
                b("Shutter", 0, -10, -3.1, 0.24, 4.3, 0.38, roll=j * 18)

    def tank(self, x, z, base, top, radius):
        self.at((x, 0, z))
        if base > 0:
            self.box(
                "Frame",
                0,
                (base - 8) / 2,
                0,
                radius * 1.8,
                base + 8,
                radius * 1.8,
                0.46,
            )
        self.pipe("Shutter", (0, base, 0), (0, top, 0), radius, 20 if self.near else 8)
        if self.near:
            for q in (0.04, 0.15, 0.8, 0.94):
                y = base + (top - base) * q
                self.pipe("Trim", (0, y, 0), (0, y + 0.52, 0), radius * 1.075, 20)
            self.pipe("Frame", (0, top, 0), (0, top + 0.9, 0), radius * 0.72, 16)
            self.pipe("Safety", (0, top + 0.9, 0), (0, top + 1.2, 0), radius * 0.37, 12)

    def build(self):
        self.shell()
        self.apron()
        r = self.room
        for i, (origin, basis, w) in enumerate(stations(r)):
            self.pad(i, origin, basis, w)
            self.bay(i, w)
            self.gantry(w)
        for i, angle in enumerate(range(-90, 91, 36)):
            if r.pak == "GALHNGB":
                x, z = [
                    (-66.325, -64.292),
                    (-53.633, -25.089),
                    (-20.38, -0.939),
                    (20.582, -1.022),
                    (53.831, -25.177),
                    (66.45, -64.175),
                ][i]
            else:
                radius = {"HUBHANG": 91, "GALHNGA": 81, "AGTHANG": 91}[r.pak]
                x, z = np.array(r.hub) + (frame(angle) @ [0, 0, radius])[[0, 2]]
            self.pillar(x, z, angle)
        if r.pak == "HUBHANG":
            for x, arm, y in [
                (-71.18, -72.944, 12),
                (-56.04, -56.436, 14),
                (58.248, 58.12, 12),
                (73.387, 74.627, 14),
            ]:
                self.tank(x, -8.645, -7.967, 19.816, 6.02)
                self.at((arm, y, 0))
                self.box("Trim", 0, 0, 4.8, 1.5, 1.73, 13.35, 0.32)
                self.pipe("Frame", (0, -2, 10.7), (0, 2, 10.7), 0.93, 8)
                if self.near:
                    self.pipe("Safety", (0, 1, -2), (0, 1, 10.7), 0.27)
        elif r.pak == "AGTHANG":
            for x, z in [
                (-16.6, 7),
                (-53.93, -24.5),
                (92.19, -60.2),
                (31.63, 10.94),
                (72.7, -14.81),
            ]:
                self.tank(x, z, 1.737, 10.1, 2.12)
            self.tank(-50.068, -76.27, 3.756, 22.155, 4.62)
        return self.skins

    def apron(self):
        """Recessed lift, track trenches, gallery buttresses and service deck."""
        r = self.room
        x, z = r.hub
        self.at((x, r.floor, z))
        back = r.low[2] - z
        reach = r.pads[2][1] - z
        b = self.box
        b("Frame", 0, -3.8, reach / 2, 19, 3.5, reach + 4, 0.5)
        b("Shutter", 0, -1.42, reach / 2, 18, 0.5, reach)
        b("Black", 0, -1.31, 0, 23, 0.32, 21, 1.3)
        self.pipe("Frame", (0, -1.25, 0), (0, -1.09, 0), 9.9, 32)
        self.pipe("Trim", (0, -1.1, 0), (0, -1.06, 0), 8.7, 32)
        self.pipe("Shutter", (0, -1.08, 0), (0, -1.04, 0), 8.38, 32)
        for s in (-1, 1):
            b("Frame", s * 14, -1.4, 0, 3, 0.34, -back * 1.66, 0.12)
            b("Arc", s * 14, -1.21, 0, 0.22, 0.12, -back * 1.61)
            b("Stripe", s * 10.5, -1.09, 0, 0.8, 0.12, 18)
            b("Frame", s * 7, -1.17, reach * 0.68, 0.9, 0.23, reach * 0.64)
            b("Safety", s * 7, -1.03, reach * 0.68, 0.18, 0.1, reach * 0.61)
            if self.near:
                for j in range(12):
                    b(
                        "Black",
                        s * 14,
                        -1.11,
                        back * (j - 5.5) * 0.134,
                        2.66,
                        0.16,
                        1.3,
                        0.04,
                    )
                    for k in range(5):
                        b(
                            "Wall",
                            s * 14,
                            -1.01,
                            back * (j - 5.5) * 0.134 + 0.22 * (k - 2),
                            2.35,
                            0.1,
                            0.1,
                        )
                for j in range(7):
                    b("Ivory", s * 5.8, -1.11, 12 + j * 2.31, 0.31, 0.12, 1.36)
                for j in range(6):
                    b(
                        "Shutter",
                        s * 8,
                        -1 + j * 0.18,
                        reach - 3 + j * 0.5,
                        1,
                        0.25,
                        0.55,
                    )
        if self.near:
            for k in range(24):
                rot = frame(k * 15)
                self.at((x, r.floor, z), rot)
                b("Pilot" if k % 3 == 0 else "Ivory", 0, -1.044, 9.31, 0.8, 0.1, 0.21)
            self.at((x, r.floor, z))
            for j in range(-5, 6):
                px = j * 11
                b("Frame", px, 3, back + 3, 3.1, 16, 5, 0.71)
                b("Trim", px, 3, back + 5.5, 1.5, 14, 0.47, 0.35)
                b("Pilot", px, 8, back + 5.84, 0.46, 1.7, 0.25)
                b("Wall", px, 25, back + 3, 3.5, 13, 6, 0.72)
                b("Frame", px, 25, back + 6, 2.41, 10, 0.4, 0.3)
                for k in range(8):
                    b("Trim", px, 21 + k, back + 6.41, 2, 0.38, 0.57)
            b("Wall", 0, 10, back + 4, 126, 1.45, 6, 0.3)
            for j in range(-30, 31):
                b("Frame", j * 2, 11.33, back + 6.71, 0.13, 1.5, 0.13)
            b("Safety", 0, 12, back + 6.71, 121, 0.12, 0.14)
            for s in (-1, 1):
                for j in range(3):
                    self.pipe(
                        "Trim", (s * 22, -5 + j, back + 4), (s * 22, -5 + j, 20), 0.4
                    )
        self.at()

    def gantry(self, w):
        """Service catwalk below the pressure door, supported by the pit wall."""
        r = self.room
        b = self.box
        y = r.sill - 2.81
        b("Frame", 0, y, -3.7, w + 2, 1, 6, 0.28)
        for s in (-1, 1):
            b("Trim", s * w * 0.38, y - 6, -3.6, 3, 12, 4, 0.41)
            b("Black", s * w * 0.32, y, -6.75, w * 0.35, 0.69, 0.3)
            b("Arc", s * w * 0.32, y, -6.94, w * 0.3, 0.19, 0.15)
            if self.near:
                for j in range(7):
                    b(
                        "Shutter",
                        s * (0.165 + j * 0.054) * w,
                        y + 1.12,
                        -6.32,
                        0.16,
                        1.48,
                        0.19,
                    )
                b("Safety", s * w * 0.325, y + 1.82, -6.32, w * 0.33, 0.14, 0.15)
                for j in range(3):
                    self.pipe(
                        "Frame",
                        (s * w * 0.48, y - 2 - j, -3),
                        (s * w * 0.05, y - 2 - j, -3),
                        0.4,
                    )
        if self.near and r.pak == "AGTHANG":
            for j in range(8):
                b("Frame", 0, 47 + j * 2.4, -3.5, w * 0.91, 0.47, 1.8, 0.1)
            for s in (-1, 1):
                b("Trim", s * w * 0.38, 55, -5, 1.6, 22, 2, 0.3, s * 19)
                b("Arc", s * w * 0.38, 55, -6.1, 0.36, 18, 0.36, 0.1, s * 19)
