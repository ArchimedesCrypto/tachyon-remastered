"""Recruitment plates. Run python -m tools.studio.wingmen_portraits render all.

The art is independent of the installation. Use keys or compare with --archive PATH
to regenerate the upload table or the private proof sheet respectively.
"""

import argparse
from io import BytesIO
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import portraits, relief
from tools.studio.comm_kit import BLACK, RUBBER, GUNMETAL, STEEL, Eye, eyebrow, flesh, louvres, stripe
from tools.studio.relief import Sheet, bump, ellipsoid, plane, ramp

ROOT = portraits.ROOT
OUT = ROOT / "assets/studies/wingmen/r01"
LOCAL = portraits.LOCAL
HEADER = ROOT / "tools/glide/wingmen_keys.h"
NAMES = {f"wing{i:02d}": i for i in range(21)}
NAMES["wing01a"] = 21
U = relief.SIZE / 92
SEA = (0.105, 0.155, 0.16)
NAVY = (0.026, 0.05, 0.08)
OCHRE = (0.48, 0.134, 0.018)
RED = (0.83, 0.025, 0.006)
ICE = (0.52, 0.69, 0.9)

# Optical centre, eye line, scale, lateral turn, head roll in degrees.
POSE = [
    (43, 43, 1.04, 3, 5),
    (46, 42, 1, 1, -4),
    (46, 40, 0.95, 1, 0),
    (44, 36, 1.03, 1, -1),
    (42, 38, 0.96, 7, -2),
    (47, 38, 1.07, 0, -4),
    (46, 40, 1.06, 0, 1),
    (48, 46, 0.97, 0, -1),
    (44, 35, 1.14, 5, 4),
    (46, 36, 0.83, 2, 2),
    (47, 44, 1.08, 0, 0),
    (46, 34, 0.92, 0, -2),
    (48, 41, 0.91, -2, 0),
    (46, 38, 0.84, 8, -4),
    (46, 39, 1.04, -2, -6),
    (47, 40, 1.15, 0, -1),
    (47, 43, 1.07, -3, 1),
    (46, 27, 1, 2, -2),
    (43, 41, 1.27, -4, 1),
    (42, 25, 0.68, 1, 0),
    (44, 24, 0.76, 3, -4),
    (47, 39, 0.95, 0, -4),
]


class Pilot:
    """Build in local coordinates around the eyes. Leave the cockpit in screen space."""

    def __init__(self, rig, i):
        self.rig, self.i = rig, i
        x, y, scale, self.turn, angle = POSE[i]
        a = np.radians(angle)
        self.origin = np.array([x, y]) * U
        self.k = U * scale
        self.rot = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        self.seed = 410 + i * 20

    def p(self, points):
        return np.asarray(points) @ self.rot * self.k + self.origin

    def plate(self, points, z, color, bevel=1, convex=0, metal=0.52, rough=0.41, holes=()):
        x, y = self.p(points).T
        cx, cy = (x.min() + x.max()) / 2, (y.min() + y.max()) / 2
        base = (
            ellipsoid(cx, cy, np.ptp(x) * 0.56, np.ptp(y) * 0.61, convex * self.k, (z - convex) * self.k, 2.5)
            if convex
            else plane(z * self.k)
        )
        s = Sheet(self.p(points), base, bevel * self.k, holes=[self.p(h) for h in holes])
        s.coat(color, metal, rough)
        return s

    def panel(self, s, points, color, depth=0.55, glow=0):
        d = s.shape(self.p(points))
        s.lift(d, depth * self.k, 3)
        s.coat(color, 0.48, 0.37, d / 1.5, glow)

    def seal(self, s, label, wear=0.45, **kwargs):
        s.age(self.seed, wear=wear, scratches=14)
        self.seed += 2
        self.rig.add(s, label, 38, **kwargs)

    def tube(self, path, radius, color=RUBBER, ribs=0):
        pts = [(*self.p((x, y)), z * self.k) for x, y, z in path]
        self.rig.tube(pts, radius * self.k, self.rig.finish(color, 0.42, 0.4), ribs)

    def face(self):
        i, k, t = self.i, self.k, self.turn
        female = i in (1, 4, 9, 11, 13, 14, 15, 21)
        tone = (0.57, 0.263, 0.134) if female else (0.42, 0.183, 0.084)
        if i in (3, 14, 18):
            tone = (0.27, 0.099, 0.044)
        if i == 15:
            tone = (0.43, 0.194, 0.092)
        if i in (5, 10):
            tone = (0.55, 0.301, 0.178)
        if i in (6, 8, 11):
            tone = (0.185, 0.064, 0.027)
        if i == 13:
            tone = (0.53, 0.214, 0.089)
        jaw = 10 if female else 15 if i in (8, 18) else 13
        chin = 6 if i == 13 else 0
        s = self.plate(
            [(-21, -13), (21, -13), (20, 10), (jaw + chin, 24), (6 + chin, 30), (chin - 6, 30), (chin - jaw, 24), (-20, 10)],
            15,
            tone,
            2,
            14,
        )
        x = ((s.x - self.origin[0]) * self.rot[0, 0] + (s.y - self.origin[1]) * self.rot[0, 1]) / k
        y = ((s.x - self.origin[0]) * self.rot[1, 0] + (s.y - self.origin[1]) * self.rot[1, 1]) / k
        # Project the tip farther than the bridge when turned.
        u = x - t * (0.8 + 0.55 * bump(y, x, 10, t, 5, 12))
        nose = (9 if female else 11) + (i % 3 - 1) * 0.7
        mouth = nose + (7.5 if i in (1, 6, 8, 16, 18) else 6)
        h = 5.5 * bump(u, y, 0, nose - 3, 1.85, 5) + 3.8 * bump(u, y, 0, nose, 2.35, 1.65)
        h += 2.7 * bump(x, y, t, mouth, 8, 4) + 3.4 * bump(x, y, t, 24, 6, 3)
        h -= 1.35 * bump(u, y, 0, nose + 2, 4, 0.87)
        flesh(
            s,
            1250 + i * 5,
            tone,
            0.05 if female else 0.48,
            [(*self.p((t + side * 12, 7)), 5 * k, 3 * k, 0.45) for side in (-1, 1)],
        )
        eyes = []
        for side in (-1, 1):
            h += 2.4 * bump(u, y, side * 3.1, nose, 1.42, 1.3)
            h += 2.1 * bump(x, y, side * 12, 6, 5, 3) - 1.3 * bump(x, y, side * 14, 14, 4, 5)
            h += 1.6 * bump(x, y, side * 9 + t * 0.6, -3.6, 6, 1.6, -side * 0.14)
            nostril = bump(u, y, side * 2.65, nose + 0.92, 1.05, 0.42, -side * 0.25)
            h -= nostril * 1.4
            s.color *= 1 - 0.94 * nostril[..., None]
            c = t * 0.67
            width = 9.35 + (i % 4 - 1.5) * 0.38 - side * t * 0.26
            inner = c + side * 4
            iris = (0.07, 0.126, 0.14) if i in (1, 5, 10, 16) else (0.124, 0.058, 0.017)
            eye = Eye(
                self.p((inner, 0.35)),
                self.p((inner + side * width, -0.45)),
                (1.85 if i == 15 else 1.47 if female else 1.08) * k,
                0.87 * k,
                None,
                iris,
                ((0.45 if i == 13 else -t * 0.2) * k, -0.32 * k),
                0.217,
                1.23 if female else 0.62,
            )
            eyes.append(eye)
            crease = s.path(self.p([(inner, 2.1), (inner + side * 4, 3), (inner + side * 9, 2)]), True)
            if i in (2, 6, 8, 12, 16, 18):
                fold = s.path(self.p([(t + side * 4, nose), (t + side * 8, mouth - 3),
                                      (t + side * 10, mouth + 2)]), True)
                h -= .68 * np.exp(-(fold / (.68 * k)) ** 2)
                s.color *= (1 - .38 * np.exp(-(crease / (.52 * k)) ** 2))[..., None]
            h -= 0.27 * np.exp(-((crease / (0.37 * k)) ** 2))
        # Cupid's bow, lip seam and lower lip.
        v = x - t
        w = (7.4 if female else 8) + (i % 5 - 2) * 0.36
        taper = ramp(np.abs(v) / w, 1, 0.18) ** 0.65
        seam = y - mouth - 0.5 * bump(v, y, 0, mouth, 1.4, 3) - 0.8 * (v / w) ** 2
        top = 1.55 + 0.55 * np.exp(-(((np.abs(v) - 2) / 1.35) ** 2))
        lip = (np.exp(-(((seam + 0.8) / 1.05) ** 2)) + 1.25 * np.exp(-(((seam - 1.1) / 1.15) ** 2))) * taper
        h += lip * 1.22 - 0.6 * bump(v, y, 0, mouth + 3.45, 5, 0.9)
        tint = ramp(np.minimum(top * taper + seam, 2.17 * taper - seam), -0.28, 0.32) * ramp(abs(v), w, w - 0.8)
        s.color *= 1 - tint[..., None] * np.array((0.09, 0.76, 0.52) if female else (0.2, 0.48, 0.45))
        s.rough -= tint * 0.095
        s.color *= 1 - 0.945 * (np.exp(-((seam / 0.32) ** 2)) * ramp(abs(v), w, w - 2))[..., None]
        if i in (6, 8):
            gap = (1.55 if i == 6 else .86) * taper
            s.color *= (1 - .98 * ramp(gap - abs(seam), -.2, .2))[..., None]
        s.h += k * h
        for eye, side in zip(eyes, (-1, 1)):
            eye.sink(s)
            brow = [(t * 0.67 + side * a, b) for a, b in ((3, -2.3), (8, -4), (12, -4.4), (16, -3.2))]
            eyebrow(
                self.rig, s, self.p(brow), k * (1.4 if female else 2.15), (0.026, 0.012, 0.006), i + side + 2
            )
        self.rig.add(s, "Face", 18, skin=0.12)
        for eye in eyes:
            eye.build(self.rig)

    def galspan(self):
        t, i = self.turn, self.i
        port = [(-25, -6), (t, -8), (25, -6), (24, 7), (19, 16), (9, 22), (-9, 22), (-19, 16), (-24, 7)]
        shell = [
            (-34, -6),
            (-31, -18),
            (-24, -28),
            (-13, -34),
            (0, -36),
            (13, -34),
            (24, -28),
            (31, -18),
            (34, -6),
            (33, 7),
            (28, 18),
            (18, 29),
            (7, 34),
            (-7, 34),
            (-18, 29),
            (-28, 18),
            (-33, 7),
        ]
        s = self.plate(shell, 24, SEA, 1.3, 20, holes=[port])
        for d in (-1, 1):
            self.panel(
                s, [(d * 21 + t, -29), (d * 23 + t, -26), (d * 24 + t, -11), (d * 21 + t, -12)], RUBBER, -1
            )
            s.groove(self.p([(d * 14 + t, -33), (d * 16 + t, -12)]), 3, 4)
            s.groove(self.p([(d * 31, 13), (d * 23, 11), (d * 16, 21), (d * 20, 29)]), 4, 5)
            for a, b in ((27, -10), (30, 2), (21, 19), (12, 27)):
                s.bolt(*self.p((d * a, b)), 5)
        x, y = self.p((t, -27))
        ring = np.minimum(
            s.oval(x, y, 10 * self.k, 5.4 * self.k), -s.oval(x, y - self.k, 7.3 * self.k, 5 * self.k)
        )
        ring = np.minimum(ring, abs(s.x - x) - 2.7 * self.k)
        s.coat(BLACK, 0.45, 0.35, s.lift(ring, -4))
        disc = s.oval(x, y, 6.1 * self.k, 4.5 * self.k)
        s.coat((0.065, 0.045, 0.29) if i <= 5 else (0.012, 0.135, 0.26), 0.33, 0.32, s.lift(disc, 8))
        self.panel(
            s,
            [
                (t + a, b)
                for a, b in [(-7, -11), (-7, -16), (-3, -16), (-2, -19), (1, -19), (3, -16), (7, -16), (7, -11)]
            ],
            GUNMETAL,
        )
        self.panel(s, [(t + 4, -16), (t + 8, -16), (t + 8, -11), (t + 4, -11)], STEEL)
        self.panel(s, [(-27, -9), (0, -11), (27, -9), (26, -5), (0, -6), (-26, -5)], SEA, 1)
        self.panel(s, [(-8, 24), (8, 24), (6, 29), (-6, 29)], GUNMETAL, -0.8)
        self.seal(s, "GalSpan shell")
        for d in (-1, 1):
            self.tube(
                [(d * 25, 6, 16), (d * 21, 14, 19), (d * 15, 19, 21), (d * 9, 21, 22)],
                1.28,
                STEEL if i == 11 else GUNMETAL,
                12,
            )
        if i in (3, 4, 5):
            self.mask(t, STEEL)
        if i in (3, 4, 5, 6):
            self.tube([(6, 29, 14), (18, 34, 12), (27, 23, 9), (40, 17, -1)], 4, RUBBER, 24)

    def mask(self, t, color):
        points = [(-10, 19), (-6, 7), (-3, 5), (3, 5), (6, 7), (10, 19), (9, 30), (6, 33), (-6, 33), (-9, 30)]
        s = self.plate([(x + t, y) for x, y in points], 31, color, 1.2, 7)
        louvres(s, self.p([(t - 3, 8), (t + 3, 8), (t + 7, 21), (t - 7, 21)]).tolist(), 4, 12)
        self.panel(s, [(t - 6, 24), (t + 6, 24), (t + 5, 31), (t - 5, 31)], GUNMETAL, -1)
        for d in (-1, 1):
            s.bolt(*self.p((t + d * 7.5, 24)), 6)
        self.seal(s, "Respirator")

    def ranger(self):
        i, t = self.i, self.turn
        shell = {
            1: (0.245, 0.142, 0.077),
            2: (0.119, 0.112, 0.068),
            14: (0.047, 0.103, 0.11),
            18: (0.134, 0.126, 0.101),
            21: (0.25, 0.184, 0.108),
        }[i]
        flash = {
            1: (1, 0.68, 0.014),
            2: (0.074, 0.68, 0.009),
            14: RED,
            18: (0.17, 0.18, 0.15),
            21: (1, 0.105, 0.002),
        }[i]
        cap = [
            (-32, -6),
            (-30, -21),
            (-24, -30),
            (-14, -35),
            (0, -37),
            (16, -35),
            (26, -29),
            (31, -20),
            (33, -7),
            (19, -10),
            (-19, -10),
        ]
        s = self.plate(cap, 25, shell, 1.4, 14)
        self.panel(s, [(5, -33), (20, -31), (25, -27), (16, -22), (4, -23)], flash, 0.14)
        self.panel(s, [(22, -24), (25, -26), (29, -16), (26, -16)], GUNMETAL, -0.5)
        s.groove(self.p([(-30, -18), (-14, -20), (12, -19), (31, -14)]), 4, 6)
        for x in (-27, -3, 19, 27):
            s.bolt(*self.p((x, -15)), 5)
        self.seal(s, "Ballistic cap")
        s = self.plate(
            [
                (-32, -10),
                (-18, -15),
                (6, -16),
                (25, -13),
                (33, -8),
                (32, -5),
                (19, -8),
                (-6, -8),
                (-23, -6),
                (-32, -4),
            ],
            27,
            shell,
            1,
            5,
        )
        self.panel(s, [(-5, -13), (23, -12), (26, -10), (0, -10)], flash, 0.28, 0.07)
        self.seal(s, "Peak")
        for d in (-1, 1):
            s = self.plate(
                [(d * x, y) for x, y in [(21, -8), (30, -9), (35, 2), (33, 16), (26, 22), (21, 13)]],
                15,
                shell,
                2,
                6,
            )
            self.panel(s, [(d * x, y) for x, y in [(28, -4), (32, -3), (33, 7), (28, 10)]], shell)
            self.seal(s, "Ear pad")
            guard = [
                (20, 12),
                (30, 8),
                (34, 16),
                (30, 30),
                (21, 37),
                (5, 41),
                (-1, 39),
                (-1, 30),
                (9, 27),
                (16, 21),
            ]
            s = self.plate([(d * x, y) for x, y in guard], 23, shell, 2.4, 7, metal=0.21, rough=0.58)
            s.groove(self.p([(d * 30, 13), (d * 17, 26), (d * 4, 33)]), 4, 6)
            self.panel(
                s,
                [(d * x, y) for x, y in [(3, 32), (16, 26), (29, 15), (31, 17), (18, 29), (4, 35)]],
                RED if i == 14 else shell,
                0.7,
            )
            self.seal(s, "Cheek armour")
            if i in (14, 21):
                self.tube(
                    [(d * 11, 33, 13), (d * 24, 39, 16), (d * 35, 31, 13), (d * 60, 29, 5)], 4, RUBBER, 16
                )
        s = self.plate(
            [(-29, -22), (-24, -28), (-9, -29), (2, -28), (3, -15), (-9, -15), (-13, -9), (-26, -10)],
            30,
            GUNMETAL,
            1,
            3,
        )
        for x in (-23, -11):
            self.panel(s, [(x, -26), (x + 10, -26), (x + 10, -16), (x, -16)], BLACK, 0.85)
            self.panel(
                s,
                [(x + 1, -25), (x + 9, -25), (x + 9, -17), (x + 1, -17)],
                (0.41, 0.205, 0.092) if x == -23 and i == 1 else (0.09, 0.098, 0.084),
                0.65,
            )
        self.seal(s, "Rangefinder")
        if i != 14:
            x = -10 + t * 0.6
            s = self.plate(
                [(x + a, b) for a, b in [(-10, -11), (9, -11), (8, 6), (-7, 7)]], 26, GUNMETAL, 1.3, 2
            )
            for r, c, z in ((6, BLACK, -0.95), (4.6, STEEL, 0.42), (3, RUBBER, 0.35), (1.85, RED, 0.55)):
                d = s.oval(*self.p((x, 0)), r * self.k)
                s.lift(d, z * self.k, 3)
                s.coat(c, 0.5, 0.21, d, 0.7 if c == RED else 0)
            for d in (-1, 1):
                s.bolt(*self.p((x + d * 6.5, -6)))
            self.seal(s, "Monocular sight", glow=3, gloss=0.66)
            self.tube([(x - 7, 2, 23), (-19, 9, 19), (-18, 15, 17), (-13, 21, 14)], 1.1)
        if i == 21:
            s = self.plate(
                [
                    (-11, 19),
                    (-9, 11),
                    (-5, 6),
                    (0, 5),
                    (5, 6),
                    (9, 11),
                    (11, 19),
                    (10, 26),
                    (5, 34),
                    (-5, 34),
                    (-10, 26),
                ],
                30,
                (0.145, 0.116, 0.068),
                1.8,
                6,
            )
            self.panel(s, [(-7, 16), (-4, 10), (4, 10), (7, 16), (5, 37), (-5, 37)], RUBBER, 1.2)
            louvres(s, self.p([(-6, 16), (6, 16), (4, 35), (-4, 35)]).tolist(), 7, 9, slats=GUNMETAL)
            self.seal(s, "Dust filter")

    def guard(self):
        i, t = self.i, self.turn
        paint = {
            0: (0.165, 0.17, 0.24),
            7: (0.29, 0.24, 0.31),
            8: (0.082, 0.085, 0.123),
            12: NAVY,
            13: NAVY,
            15: (0.205, 0.108, 0.127),
            16: (0.091, 0.114, 0.132),
        }[i]
        outline = [
            (-34, -5),
            (-31, -22),
            (-23, -31),
            (-13, -36),
            (12, -36),
            (24, -31),
            (31, -19),
            (34, -4),
            (33, 8),
            (26, 20),
            (14, 30),
            (7, 33),
            (-9, 33),
            (-22, 24),
            (-31, 13),
        ]
        port = [(-24, -6), (0, -8), (25, -6), (24, 9), (17, 19), (9, 25), (-9, 25), (-19, 18), (-24, 9)]
        if i in (12, 13, 15):
            port = [
                (-23, -5),
                (23, -5),
                (23, 5),
                (18, 9),
                (10, 12),
                (10, 30),
                (-10, 30),
                (-10, 12),
                (-20, 9),
                (-23, 5),
            ]
            if i == 13:
                # The lower opening follows the turned chin, as do the hose sockets.
                port[4:8] = [(16, 12), (13, 28), (-5, 30), (-5, 12)]
        s = self.plate(outline, 24, paint, 1.35, 16, holes=[port])
        for d in (-1, 1):
            s.groove(self.p([(d * 29, -27), (d * 26, -11), (d * 29, 0), (d * 27, 10)]), 4, 6)
            s.groove(self.p([(d * 33, 6), (d * 20, 14), (d * 7, 17)]), 4, 6)
            self.panel(s, [(d * x, y) for x, y in [(22, -31), (25, -29), (24, -12), (21, -12)]], GUNMETAL, -0.7)
            for a, b in ((29, -6), (29, 4), (19, 18), (10, 26)):
                s.bolt(*self.p((d * a, b)), 5.5)
        self.panel(
            s,
            [(-29, -10), (-15, -14), (18, -14), (29, -10), (27, -4), (11, -5), (-18, -5), (-26, -3)],
            GUNMETAL,
            1,
        )
        self.seal(s, "Patrol shell")
        if i in (0, 8):
            s = self.plate(
                [(-11, -36), (-5, -38), (3, -37), (6, -14), (17, -13), (19, -6), (-8, -6)], 27, paint, 1, 4
            )
            self.panel(s, [(-2, -36), (2, -36), (3, -15), (-1, -15)], BLACK, -0.7)
            self.seal(s, "Split ridge")
        else:
            dark = i in (7, 16)
            w = 13 if dark else 11 if i == 13 else 8
            s = self.plate(
                [
                    (t - w, -35),
                    (t + w, -35),
                    (t + w - 3, -8),
                    (t + w - 5, -5),
                    (t - w + 5, -5),
                    (t - w + 3, -8),
                ],
                27,
                GUNMETAL if dark else paint,
                1,
                4,
            )
            self.panel(
                s,
                [(t - w + 2, -32), (t + w - 2, -32), (t + w - 4, -9), (t - w + 4, -9)],
                BLACK if i == 7 else (.83, .83, .79) if i == 13 else STEEL,
                -0.8,
            )
            if i == 16:
                for y in (-17, -14):
                    self.panel(s, [(t - 7, y), (t + 7, y), (t + 6, y + 1), (t - 6, y + 1)], RED, 0.28, 0.2)
            elif i != 7:
                for y in (-28, -25, -22):
                    self.panel(s, [(t - 5, y), (t - 2, y), (t - 2, y + 2), (t - 5, y + 2)], GUNMETAL, -0.45)
                self.panel(s, [(t - 4, -18), (t + 4, -18), (t + 4, -15), (t - 1, -15)], GUNMETAL, -0.3)
            self.seal(s, "Crown transponder")
        for d in (-1, 1):
            if i in (12, 13, 15):
                self.tube(
                    [
                        (d * 25, 7, 14),
                        (d * 22, 12, 19),
                        (d * 16 + (3 if i == 13 else 0), 15, 22),
                        (d * 10 + 6, 16, 21) if i == 13 else (d * 9, 16, 24),
                    ],
                    1.35,
                    STEEL,
                    9,
                )
            elif i in (8, 16):
                self.tube(
                    [(d * 24, 7, 14), (d * 19, 15, 19), (d * 13, 21, 22), (d * 9, 26, 18)], 1.42, GUNMETAL, 12
                )
        if i == 0:
            s = self.plate(
                [
                    (-33, 6),
                    (-9, 6),
                    (-5, 2),
                    (13, 2),
                    (17, 6),
                    (34, 6),
                    (32, 24),
                    (19, 26),
                    (12, 36),
                    (-5, 36),
                    (-14, 27),
                    (-30, 24),
                ],
                31,
                paint,
                1,
                7,
            )
            louvres(s, self.p([(-7, 8), (15, 8), (11, 30), (-3, 30)]).tolist(), 4, 13)
            for d in (-1, 1):
                self.panel(s, [(d * 33, 10), (d * 24, 12), (d * 19, 16), (d * 33, 16)], BLACK, -1)
                self.tube(
                    [(d * 19, 20, 23), (d * 25, 35, 22), (d * 40, 41, 10), (d * 55, 37, 5)], 4.1, RUBBER, 17
                )
            self.seal(s, "Wide respirator")
        if i == 7:
            s = self.plate(
                [(-31, -9), (30, -9), (31, 4), (24, 17), (11, 23), (-11, 23), (-25, 16), (-32, 5)],
                26,
                (0.033, 0.022, 0.047),
                1,
                10,
                0.42,
                0.255,
            )
            self.seal(s, "Smoke bubble", 0.08, gloss=0.75)
            s = self.plate([(-8, 20), (8, 20), (10, 29), (6, 33), (-6, 33), (-10, 29)], 28, STEEL, 1.2, 3)
            louvres(s, self.p([(-6, 22), (6, 22), (6, 29), (-6, 29)]).tolist(), 3)
            self.seal(s, "Chin grille")
        if i == 8:
            self.tube([(12, 27, 13), (25, 33, 12), (34, 26, 9), (50, 21, -1)], 4, RUBBER, 17)
        if i == 15:
            s = self.plate([(3, 27), (13, 20), (21, 23), (18, 38), (4, 39)], 29, STEEL, 1.5, 5)
            s.groove(self.p([(4, 28), (19, 30)]), 5, 8)
            self.seal(s, "Boom microphone")

    def robot(self):
        i = self.i
        steel = (0.33, 0.297, 0.277) if i == 17 else (0.16, 0.209, 0.292)
        stripe_color = (0.225, 0.038, 0.034) if i == 20 else steel
        # Hydraulic neck. Concentric polished rams sit behind the jaw.
        for d in (-1, 1):
            for x, r, c in ((5, 5, GUNMETAL), (11, 1.7, STEEL), (16, 1.65, GUNMETAL), (19, 0.8, STEEL)):
                self.tube(
                    [(d * x, 22, 0), (d * x * 1.13, 37, 1), (d * x * 1.38, 54, 4)], r, c, 9 if x == 16 else 0
                )
            self.tube([(d * 8, 24, 7), (d * 8, 32, 7), (d * 10, 49, 7)], 1.14, steel)
        s = self.plate(
            [
                (-76, 55),
                (-65, 48),
                (-26, 48),
                (-18, 43),
                (19, 43),
                (26, 48),
                (65, 48),
                (76, 55),
                (76, 107),
                (-76, 107),
            ],
            12,
            steel,
            2,
            10,
        )
        for d in (-1, 1):
            self.panel(s, [(d * x, y) for x, y in [(28, 45), (52, 45), (54, 77), (29, 77)]], stripe_color, 2)
            for x in (27, 37, 51, 57):
                s.groove(self.p([(d * x, 43), (d * (x + 1), 68), (d * x, 101)]), 6, 9)
            self.panel(s, [(d * x, y) for x, y in [(29, 55), (36, 55), (36, 70), (29, 70)]], GUNMETAL, -1)
            for y in (54, 70):
                s.bolt(*self.p((d * 41, y)), 7)
        self.panel(s, [(-26, 43), (26, 43), (20, 57), (-20, 57)], GUNMETAL, 2)
        self.panel(s, [(-8, 54), (-6, 50), (6, 50), (8, 54), (6, 58), (-6, 58)], STEEL, 1)
        self.panel(s, [(-6, 54), (-4, 52), (4, 52), (6, 54), (5, 56), (-5, 56)], BLACK, -1)
        if i == 20:
            self.panel(s, [(-70, 76), (70, 76), (70, 101), (-70, 101)], stripe_color)
        self.seal(s, "Servo chassis")
        for d in (-1, 1):
            self.tube([(d * 18, -1, 5), (d * 22, 0, 5), (d * 24, 1, 5)], 5, GUNMETAL, 3)
        s = self.plate(
            [
                (-20, -7),
                (-16, -16),
                (-9, -20),
                (11, -20),
                (18, -16),
                (22, -7),
                (20, 10),
                (16, 29),
                (11, 34),
                (-10, 34),
                (-15, 31),
                (-19, 13),
            ],
            21,
            steel,
            2,
            12,
            0.74,
            0.335,
        )
        self.panel(s, [(-21, -13), (-6, -17), (16, -16), (22, -9), (22, -5), (-21, -4)], stripe_color, 1)
        self.panel(s, [(-20, -4), (21, -5), (20, 4), (-19, 5)], GUNMETAL, -1)
        for d in (-1, 1):
            x = d * 9 + self.turn
            for a, b, c, z in ((7.5, 4.6, STEEL, 0.85), (6.3, 3.68, BLACK, -1), (4.85, 2.2, RED, 0.81)):
                oval = s.oval(*self.p((x, 0)), a * self.k, b * self.k)
                s.lift(oval, z * self.k, 4)
                s.coat(c, 0.64, 0.22, oval, 0.78 if c == RED else 0)
            s.groove(self.p([(d * 19, 4), (d * 15, 9), (d * 13, 29)]), 3.4, 5)
            s.bolt(*self.p((d * 18, -7)), 6)
            s.bolt(*self.p((d * 16, 12)), 4)
        self.panel(s, [(-16, 7), (-7, 5), (17, 6), (15, 27), (11, 33), (-10, 33), (-14, 27)], steel, 1.4)
        self.panel(s, [(5, 10), (15, 10), (14, 12), (5, 12)], BLACK, -0.75)
        self.seal(s, "Automaton", gloss=0.32, glow=4)
        self.tube([(-19, -14, 10), (-21, -5, 12), (-20, 9, 12), (-19, 13, 10)], 1.6, stripe_color, 7)

    def cabin(self, color):
        i = self.i
        wall = {
            2: (0.09, 0.09, 0.075),
            7: (0.115, 0.093, 0.27),
            9: (0.052, 0.049, 0.047),
            10: (0.17, 0.093, 0.145),
            11: (0.155, 0.012, 0.093),
            13: (0.13, 0.125, 0.12),
            19: (0.055, 0.05, 0.06),
        }
        s = Sheet(np.array([(-4, -4), (96, -4), (96, 96), (-4, 96)]) * U, plane(-560), 0)
        s.coat(wall.get(i, (0.001, 0.001, 0.0015)), 0.14, 0.76)
        if i == 7:
            for point in ((-3, 0), (95, 0), (-3, 48), (95, 48)):
                s.inlay((np.asarray(stripe(point, (46, 48), 4)) * U).tolist(), BLACK)
        if i in (2, 9, 13, 19):
            for y in range(8, 92, 19):
                s.groove(U * np.array([(0, y), (92, y)]), 12, 18)
                s.groove(U * np.array([(15, y), (15, y + 19)]), 4, 6)
        if i in (10, 11):
            s.color *= (1.9 * ramp(s.y, 820, 240) * ramp(s.x, 1100, -100))[..., None]
            if i == 11:
                s.color *= (s.noise(50, 130) + 0.5)[..., None]
        self.rig.add(s, "Cabin", 0, matte=True)
        if i in (3, 4, 5, 6, 7):
            for radius, width in ((52, 7), (45, 1.3)):
                path = [
                    (448 + U * radius * np.cos(a), 475 + U * radius * np.sin(a), -332)
                    for a in (np.linspace(-4.35, 1.21, 25) if i == 7 else np.linspace(-3.7, 0.6, 19))
                ]
                self.rig.tube(path, width * U, self.rig.finish(color, 0.56, 0.53), 48, 0.08)
        elif i not in (2, 10, 12):
            rails = [((8, -5), (22, 42)), ((22, 42), (-5, 66)), ((70, 35), (98, 4)), ((72, 42), (98, 65))]
            if i in (9, 19):
                rails = [((26, -6), (-6, 69)), ((80, -5), (58, 92))]
            if i in (8, 11):
                rails = [((5, -5), (5, 94))]
            if i in (13, 16):
                rails = [((-6, y), (98, y - 3)) for y in (18, 49, 74)]
            if i in (17, 20):
                rails = [
                    ((-6, 14), (99, 8)),
                    ((-5, 24), (22, 39)),
                    ((22, 39), (-6, 71)),
                    ((68, 38), (98, 9)),
                    ((68, 38), (96, 70)),
                    ((-6, 40), (98, 38)),
                ]
            for a, b in rails:
                width = 10 if i in (9, 19) else 4.6
                s = Sheet(np.asarray(stripe(a, b, width)) * U, plane(-330), 7)
                s.coat((0.125, 0.105, 0.094), 0.6, 0.44)
                s.groove(np.array([a, b]) * U, 9, 10)
                if width == 10:
                    louvres(s, (np.array(stripe(a, b, 6)) * U).tolist(), 17)
                self.seal(s, "Cockpit rail")

    def jacket(self, color):
        y = self.origin[1] / U + 27 * self.k / U
        s = Sheet(
            np.array(
                [(-8, y + 18), (8, y + 6), (30, y), (62, y), (84, y + 6), (100, y + 18), (100, 110), (-8, 110)]
            )
            * U,
            ellipsoid(448, 910, 605, 445, 138, -184),
            20,
        )
        s.coat(color, 0.29, 0.54)
        for d in (-1, 1):
            s.groove(np.array([(46 + d * 24, y), (46 + d * 30, y + 14), (46 + d * 32, 95)]) * U, 6, 9)
            s.lift(s.oval((46 + d * 39) * U, (y + 19) * U, 15 * U, 14 * U), 19, 12)
        if self.i in (3, 4, 9, 11):
            s.inlay(
                (np.array([(15, y), (77, y), (57, y + 21), (46, y + 26), (35, y + 21)]) * U).tolist(), OCHRE
            )
        if self.i == 13:
            shoulder = self.plate([(-66, 49), (-45, 32), (-22, 31), (-7, 49), (-16, 72), (-64, 76)],
                                  10, STEEL, 2, 12)
            self.panel(shoulder, [(-41, 33), (-32, 32), (-10, 57), (-16, 63)], GUNMETAL)
            self.seal(shoulder, "Port pauldron")
            for height, radius, metal in ((41, 5, GUNMETAL), (37, 2.4, STEEL)):
                self.tube([(-28, 24, 3), (-20, height-4, 12), (3, height, 15),
                           (23, height-5, 11), (27, 25, 4)], radius, metal)
        if self.i in (9, 12):
            # Stack the webbing, edge binding and the three layers of each buckle.
            layers = (
                (2, 40, 8, 13, RUBBER),
                (2, 40, 5.5, 4, GUNMETAL),
                (14, 20, 10, 11, STEEL),
                (15, 19, 7, -7, BLACK),
                (16, 18, 8, 9, STEEL),
            )
            for side in (-1, 1):
                for start, end, width, height, tint in layers:
                    path = [(46 + side * (22 + 0.32 * a), y + a) for a in (start, end)]
                    mask = s.shape(np.array(stripe(*path, width)) * U)
                    s.lift(mask, height, 5)
                    s.coat(tint, 0.37, 0.47, mask)
            for y0 in (21, 25):
                run = np.array([(19, y + y0 - 6), (46, y + y0), (73, y + y0 - 6)]) * U
                s.groove(run, 9, 12)
        self.seal(s, "Flight suit")
        s = self.plate([(-20, 17), (20, 17), (21, 36), (12, 43), (-12, 43), (-21, 36)], 4, RUBBER, 2, 6)
        for b in (33, 36, 39):
            s.groove(self.p([(-21, b - 4), (0, b), (21, b - 4)]), 8, 11)
        self.seal(s, "Neck seal")

    def build(self):
        i = self.i
        color = SEA if i in (3, 4, 5, 6, 9, 10, 11) else GUNMETAL
        self.cabin(color)
        if i == 13:
            self.rig.pose(-18, 0, .22, 0)
        elif i == 8:
            self.rig.pose(-14, -8, .12, -.13)
        if i in (17, 19, 20):
            self.robot()
        else:
            self.jacket(color)
            if i != 7:
                self.face()
            s = self.plate([(-29, -15), (29, -15), (28, 17), (14, 31), (-14, 31), (-28, 17)], 2, BLACK, 1, 4)
            self.seal(s, "Inner hood")
            if color == SEA:
                self.galspan()
            elif i in (1, 2, 14, 18, 21):
                self.ranger()
            else:
                self.guard()
        target = (450, 405, 135)
        key = (1, 0.78, 0.58) if i in (1, 2, 9, 13, 14, 18, 21) else (1, 0.91, 0.81)
        rim = {
            6: (1, 0.13, 0.35),
            11: (0.91, 0.1, 0.82),
            1: (1, 0.24, 0.06),
            14: (1, 0.09, 0.03),
            18: (1, 0.34, 0.08),
            0: (1, 0.39, 0.21),
            15: (1, 0.45, 0.36),
        }.get(i, ICE)
        self.rig.lamp((1160, -260, 1460), target, key, 2450, 340)
        self.rig.lamp((540, 560, 2100), target, (1, 0.86, 0.74), 1240, 370, gloss=False)
        self.rig.lamp((-680, 480, 260), target, rim, 1200, 320)
        self.rig.lamp((1450, 620, 50), target, ICE, 900, 260)
        self.rig.lamp((330, -740, 450), target, ICE, 820, 420, gloss=False)


def draw(names):
    import bpy
    from tools.studio import comm_pilots

    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Expected Blender 3.3.1")
    # Keep the mesh denser than the final plate while bounding per-head memory.
    relief.CELLS = 672
    relief.STEP = relief.SIZE / relief.CELLS
    for name in names:
        relief._noise.clear()
        comm_pilots.PEOPLE[name] = lambda rig, i=NAMES[name]: Pilot(rig, i).build()
        rig = portraits.studio(name, False)
        devices = bpy.context.preferences.addons["cycles"].preferences.devices
        if not any(d.use and d.type == "OPTIX" for d in devices):
            raise RuntimeError("Cycles requires an OptiX device")
        rig.scene.render.filepath = str(LOCAL / "raw" / f"{name}.png")
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)


def finish(name):
    from PIL import Image, ImageFilter

    with Image.open(LOCAL / "raw" / f"{name}.png") as raw:
        image = raw.convert("RGB").resize((512, 512), Image.LANCZOS)
    a = np.asarray(image, float) / 255
    hot = a * np.clip(a.max(2, keepdims=True) * 2.2 - 1.2, 0, 1) * (np.ptp(a, 2)[..., None] + 0.15)
    for radius, gain in ((4, 0.4), (14, 0.35)):
        soft = Image.fromarray((np.clip(hot, 0, 1) * 255).astype(np.uint8)).filter(
            ImageFilter.GaussianBlur(radius)
        )
        a = 1 - (1 - a) * (1 - gain * np.asarray(soft, float) / 255)
    # Pull down the brighter cabin midtones without losing metal glints.
    i = NAMES[name]
    gamma = {1: 0.99, 2: 1.23, 3: 1.15, 5: 1.13, 6: 1.26, 8: 1.2, 9: 1.29, 11: 1.23, 12: 1.18, 16: 1.19, 18: 1.15, 14: 1.13, 19: 1.23}.get(
        i, 1.055
    )
    yy, xx = np.mgrid[-1:1:512j, -1:1:512j]
    vignette = 1 - 0.078 * (xx**2 + yy**2)
    a = a**gamma * vignette[..., None]
    if i in (2, 3, 7, 10, 11, 12, 19):
        a *= (1.04, 1, 0.915)
    # Square recruitment prints retain the whole image and a quieter signal.
    a = 0.48 * a + 0.52 * portraits.raster(a, NAMES[name])
    plate = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    plate.putalpha(255)
    OUT.mkdir(parents=True, exist_ok=True)
    plate.save(OUT / f"{name}.png", optimize=True)


def render(names):
    from tools.probe import blender_path

    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(blender_path()),
            "-b",
            "-t",
            "4",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            str(Path(__file__)),
            "--",
            *names,
        ],
        check=True,
    )
    for name in names:
        finish(name)


def retail(archive):
    from PIL import Image
    from tachyon.archive import Region, directory

    with archive.open("rb") as stream:
        entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))[1]
        for name in NAMES:
            entry = entries[name.upper() + ".PCX"]
            with Image.open(BytesIO(entry.read(0, entry.size))) as image:
                if image.mode != "P" or image.size != (92, 92):
                    raise ValueError(entry.name)
                yield name, image


def draw_key(image):
    """Hash the whole level-zero upload, including the unused right and bottom."""
    palette = np.array(image.getpalette(), np.uint16).reshape(-1, 3)
    r, g, b = (palette >> 3).T
    words = 0x8000 | (r << 10) | (g << 5) | b
    words[0] = 0
    pixels = np.zeros((128, 128), dtype="<u2")
    pixels[:92, :92] = words[np.asarray(image)]
    tag = 14695981039346656037
    for byte in pixels.tobytes():
        tag = ((tag ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return tag


def keys(archive):
    tags = {name: draw_key(image) for name, image in retail(archive)}
    if len(set(tags.values())) != len(NAMES):
        raise ValueError("Roster key collision")
    lines = [
        "// Generated by tools.studio.wingmen_portraits keys --archive PATH.",
        "// FNV-1a of 128x128 little-endian ARGB1555, index zero and padding clear.",
        "#pragma once",
        "#include <cstdint>",
        "",
        "namespace wingmen_keys {",
        "struct Wingman { const char* stem; std::uint64_t tag; };",
        "constexpr Wingman wingmen[] = {",
    ]
    lines.extend(f'    {{"{name.upper()}", 0x{tag:016x}ULL}},' for name, tag in tags.items())
    lines.extend(["};", "} // namespace wingmen_keys", ""])
    HEADER.write_text("\n".join(lines), encoding="ascii")


def compare(archive):
    from PIL import Image, ImageDraw, ImageFont

    page = Image.new("RGB", (2220, 11 * 574 + 16), (24, 26, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(21)
    for j, (name, old) in enumerate(retail(archive)):
        x, y = 24 + 1104 * (j % 2), 12 + 574 * (j // 2)
        pen.text((x, y), f"{name.upper()}    Previous    92 x 92", (240, 180, 90), font)
        pen.text((x + 532, y), f"{name.upper()}    Enhanced    512 x 512", (120, 235, 140), font)
        page.paste(old.convert("RGB").resize((512, 512), Image.NEAREST), (x, y + 36))
        with Image.open(OUT / f"{name}.png") as plate:
            page.paste(plate, (x + 532, y + 36), plate)
    LOCAL.mkdir(parents=True, exist_ok=True)
    page.save(LOCAL / "wave12i_wingmen_compare.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("names", nargs="+", choices=("all", *NAMES))
    for command in ("keys", "compare"):
        commands.add_parser(command).add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "render":
        render(list(NAMES) if "all" in args.names else args.names)
    elif args.command == "keys":
        keys(args.archive)
    else:
        compare(args.archive)


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        draw(sys.argv[sys.argv.index("--") + 1 :])
    else:
        main()
