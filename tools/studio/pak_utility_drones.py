"""Run python -m tools.studio.pak_utility_drones stock|build|compare|sheet [study ...].

Only part keys, bounds and placements cross into the CAD builder. The
hand-authored stations below use rounded cross-section measurements.

The old bora_miner flight study had a 37 x 29 x 80 budget, a pilot and
an exhaust. Neither candidate matches exactly. MINERF.DES points at the
elongated DRONE.PAK driller (1.85 x 0.85 x 3.67, classified as GalSpan).
BORBMINE.DES instead describes a stationary Bora refinery (BORAMINE.OCF,
661 x 519 x 488). Keep the study ID and use the mobile driller as its
shape reference, without inferring a retail faction from the study name.

Decoded imagery stays in the private review directory.
"""

from pathlib import Path
import sys
from math import tau, sin, cos
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_starbases_b import STEEL, DARK, FACIA, TRIM, PRIVATE  # noqa: E402
from tools.studio.ocf_industrial_stations import Industrial, measure  # noqa: E402

CRAFT = {
    "tns_inquirer": "INQUIRER",
    "bora_miner": "DRONE",
    "worker_drone": "BOTA",
    "cassitor_drone": "BOTB",
    "spy_probe": "SAT1",
    "comms_satellite": "SENSORBX",
}


def assembly(entries, filename, textured=False):
    """Read a single exterior package in its native frame."""
    pak = entries[filename]
    textures = {}
    if textured:
        pal = entries[filename.replace(".PAK", ".PAL")]
        textures = dict(probe.pixels(pak, pal.read(pal.size - 768, 768)))
    meshes, _, _ = probe.model(pak, textures)
    return {
        filename: dict(
            key=filename,
            meshes=meshes,
            textures=textures,
            origin=np.zeros(3),
            matrix=np.eye(3),
        )
    }


def build(measurements, fine, scale):
    k = Utility(fine)
    k.scale = scale
    for key, k.origin, k.matrix, lo, hi in measurements:
        k.group = key
        k.ship(key, lo, hi)
    return k


class Utility(Industrial):
    def ship(self, key, lo, hi):
        if key not in CRAFT.values():
            raise ValueError(key)
        getattr(self, key.lower())(lo, hi)

    def spine(self, mat, rows, x=0, cut=0.13):
        """Loft chamfered transverse stations (depth, half beam, keel, roof)."""
        rings = []
        for z, w, b, t in rows:
            a = min(w * 2, t - b) * cut
            rings.append(
                [
                    (x + u, v, z)
                    for u, v in [
                        (-w + a, b),
                        (w - a, b),
                        (w, b + a),
                        (w, t - a),
                        (w - a, t),
                        (-w + a, t),
                        (-w, t - a),
                        (-w, b + a),
                    ]
                ]
            )
        self.loft(mat, rings)

    def lens(self, x, y, z, r, light="Drive", s=1):
        for mat, h, w in [
            (DARK, 0, 1),
            (TRIM, 0.09, 0.84),
            ("Glass", 0.16, 0.72),
            (light, 0.23, 0.38),
        ]:
            self.drum(mat, (x, y, z + s * h * r), r * w, r * 0.12)
        if self.fine:
            for i in range(12):
                a = tau * i / 12
                self.drum(
                    "Brass",
                    (x + 0.91 * r * cos(a), y + 0.91 * r * sin(a), z + s * 0.069 * r),
                    r * 0.05,
                    r * 0.05,
                    count=8,
                )

    def sensorbx(self, lo, hi):
        def casing(m, rows):
            self.loft(
                m,
                [
                    [
                        (
                            r * cos(i * tau / 8 + tau / 16) / cos(tau / 16),
                            r * sin(i * tau / 8 + tau / 16) / cos(tau / 16) - 0.007,
                            z,
                        )
                        for i in range(8)
                    ]
                    for z, r in rows
                ],
            )

        casing(STEEL, [(lo[2], 0.51), (-0.17, 1.51), (0.52, 1.38)])
        casing(DARK, [(0.42, 1.41), (hi[2], 1.02)])
        casing("Brass", [(0.43, 1.425), (0.54, 1.405)])
        casing(FACIA, [(2.28, 1.067), (2.41, 1.035)])
        self.lens(0, 0, 2.35, 0.92)
        self.lens(0, 0, -2.72, 0.45, "Signal", -1)
        for i in range(8):
            a = i * tau / 8

            def rail(mat, rows):
                self.loft(
                    mat,
                    [
                        [
                            (
                                r * cos(a) - u * sin(a),
                                r * sin(a) + u * cos(a) - 0.007,
                                z,
                            )
                            for u, r in [
                                (-w, h - 0.067),
                                (w, h - 0.067),
                                (w, h),
                                (-w, h),
                            ]
                        ]
                        for z, h, w in rows
                    ],
                )

            rail(FACIA, [(-2.51, 0.63, 0.11), (-0.38, 1.46, 0.51), (0.23, 1.47, 0.42)])
            rail(STEEL, [(0.56, 1.407, 0.072), (2.31, 1.078, 0.065)])
            rail("Ochre", [(0.64, 1.401, 0.047), (0.81, 1.37, 0.047)])
            self.drum("Signal", (1.22 * cos(a), 1.22 * sin(a), 2.04), 0.16, 0.24)
            if self.fine:
                for j in range(5):
                    z = -2.33 + 0.385 * j
                    h = 1.56 + 0.386 * z
                    rail(
                        TRIM,
                        [
                            (z, h, 0.48 + 0.153 * z),
                            (z + 0.317, h + 0.122, 0.52 + 0.153 * z),
                        ],
                    )
                for j in range(10):
                    z = 0.91 + 0.117 * j
                    rail(
                        "Drive" if j % 4 == 1 else "Brass",
                        [
                            (z, 1.535 - 0.186 * z, 0.052),
                            (z + 0.05, 1.525 - 0.186 * z, 0.052),
                        ],
                    )

    def drone(self, lo, hi):
        self.spine(
            DARK,
            [
                (-1.06, 0.22, -0.31, 0.18),
                (0.6, 0.22, -0.43, 0.18),
                (1.38, 0.22, -0.33, 0.03),
            ],
        )
        self.box(TRIM, (0, 0.18, 0.47), (0.43, 0.22, 0.39))
        self.lens(0, -0.14, 1.38, 0.16)
        for s in (-1, 1):
            x = 0.404 * s - 0.005
            self.spine(
                "Ochre",
                [
                    (-1.75, 0.13, -0.28, 0.24),
                    (-1.53, 0.2, -0.33, 0.295),
                    (0.27, 0.2, -0.33, 0.295),
                    (0.69, 0.2, -0.48, 0.295),
                    (0.91, 0.2, -0.555, 0.25),
                    (1.76, 0.2, -0.555, 0.08),
                    (1.91, 0.2, -0.46, -0.04),
                ],
                x,
                0.045,
            )
            self.spine(
                STEEL,
                [
                    (-1.53, 0.159, -0.12, 0.06),
                    (-1.43, 0.159, -0.174, 0.104),
                    (0.16, 0.159, -0.174, 0.104),
                    (0.27, 0.159, -0.12, 0.06),
                ],
                s * 0.765 - 0.005,
            )
            self.lens(x, -0.25, 1.909, 0.179, "Signal")
            self.lens(x, -0.02, -1.74, 0.145, "Drive", -1)
            self.box("Brass", (x, 0.296, -0.45), (0.31, 0.023, 2.16))
            self.box(FACIA, (s * 0.76, 0.108, -0.63), (0.27, 0.019, 1.53))
            if self.fine:
                for i in range(12):
                    z = -1.401 + i * 0.17
                    self.box("Ochre", (x, 0.31, z), (0.277, 0.018, 0.151))
                    self.box(TRIM, (x + s * 0.107, 0.321, z), (0.023, 0.008, 0.09))
                    self.box(
                        DARK, (s * 0.919, -0.035, z * 0.8 - 0.25), (0.024, 0.171, 0.097)
                    )
                for j in range(6):
                    z = 0.82 + j * 0.16
                    self.beam(
                        DARK,
                        (x - 0.19, 0.296 - 0.203 * (z - 0.69), z),
                        (x + 0.19, 0.273 - 0.203 * (z - 0.69), z + 0.11),
                        0.018,
                        0.081,
                    )

    def sat1(self, lo, hi):
        self.turn(STEEL, [(-0.53, 0.576), (0.53, 0.576)])
        for s in (-1, 1):
            self.spine(
                FACIA,
                [(s * 0.41, 0.41, -0.158, 0.162), (s * 1.35, 0.159, -0.158, 0.162)],
                cut=0.06,
            )
            self.lens(0, 0, 1.35 * s, 0.143, "Drive" if s > 0 else "Signal", s)
            self.turn(
                "Brass", [(s * 0.423, 0.578), (s * 0.541, 0.578), (s * 0.645, 0.37)]
            )
            self.drum(TRIM, (0, s * 0.642, 0), 0.332, 0.016, "y")
            for i in range(4):
                a = i * tau / 4

                def at(u, v, h=0):
                    return (
                        u * cos(a) - v * sin(a),
                        s * (0.538 + h),
                        u * sin(a) + v * cos(a),
                    )

                self.beam(DARK, at(0.4, 0.16), at(0.8, 0.32), 0.09, 0.108)

                def vane(mat, t0, t1, w0, w1, h):
                    def point(t, w, y):
                        return at(
                            0.665 + 2.323 * t - 0.084 * w + 0.036 * t * w,
                            0.29 + 0.948 * t + 0.21 * w - 0.097 * t * w,
                            y * (1 - 0.93 * t),
                        )

                    self.loft(
                        mat,
                        [
                            [
                                point(t, w, y)
                                for w, y in [(w0, -h), (w1, -h), (w1, h), (w0, h)]
                            ]
                            for t in (t0, t1)
                        ],
                    )

                vane(STEEL, 0, 1, -1, 1, 0.016)
                vane("Glass", 0.005, 0.996, -0.93, 0.93, 0.017)
                vane("Ochre", 0, 0.027, -1, 1, 0.016)
                if self.fine:
                    for j in range(20):
                        vane(TRIM, j / 20, j / 20 + 0.005, -1, 1, 0.018)
                    vane("Brass", 0, 1, -0.025, 0.025, 0.019)
            if self.fine:
                for j in range(5):
                    self.ring(
                        DARK, (0, s * (0.08 + j * 0.069), 0), 0.539, 0.49, 0.034, "y"
                    )

    def bota(self, lo, hi):
        self.spine(
            STEEL,
            [
                (-0.794, 0.225, 0.088, 0.356),
                (-0.35, 0.492, 0.088, 0.356),
                (0.61, 0.492, 0.088, 0.356),
            ],
            0.008,
            0.04,
        )
        self.spine(
            "Ochre",
            [
                (0.32, 0.26, 0.08, 0.35),
                (0.46, 0.24, -0.145, 0.29),
                (0.59, 0.265, -0.181, 0.25),
                (1.085, 0.14, -0.181, 0),
            ],
            0.008,
        )
        self.lens(0.008, -0.096, 1.083, 0.084)
        for s in (-1, 1):
            x = 0.008 + s * 0.36
            self.spine(
                DARK,
                [
                    (-0.83, 0.082, -0.27, -0.22),
                    (-0.78, 0.102, -0.27, -0.092),
                    (-0.52, 0.135, -0.27, -0.092),
                    (-0.42, 0.135, -0.27, 0.13),
                    (-0.24, 0.13, -0.23, 0.13),
                    (-0.13, 0.13, 0.06, 0.13),
                ],
                x,
            )
            self.lens(x, -0.18, -0.795, 0.084, "Drive", -1)
            self.loft(
                FACIA,
                [
                    [
                        (0.008 + s * u, v, z)
                        for u, v in [
                            (0.225, -0.09),
                            (0.39, -0.09),
                            (0.58, 0.09),
                            (0.58, 0.445),
                            (0.225, 0.445),
                        ]
                    ]
                    for z in (0.46, 0.818)
                ],
            )
            self.box(DARK, (x + s * 0.03, 0.218, 0.82), (0.293, 0.38, 0.021))
            self.drum("Brass", (x + s * 0.04, 0.433, 0.64), 0.129, 0.023, "y")
            self.drum(TRIM, (x + s * 0.04, 0.444, 0.64), 0.093, 0.015, "y")
            u = 0.644 if s > 0 else -0.664
            self.beam(STEEL, (s * 0.47, 0.047, 0.637), (u, -0.316, 0.637), 0.106, 0.157)
            if s > 0:
                self.spine(
                    STEEL,
                    [
                        (0.44, 0.083, -0.52, -0.35),
                        (0.63, 0.115, -0.663, -0.21),
                        (1.197, 0.04, -0.54, -0.32),
                    ],
                    u,
                )
                for t in (-1, 1):
                    self.beam(
                        TRIM,
                        (u, -0.435, 1.292),
                        (u, -0.435 + t * 0.144, 1.42),
                        0.029,
                        0.043,
                    )
                    self.beam(
                        TRIM,
                        (u, -0.435 + t * 0.144, 1.42),
                        (u, -0.435 + t * 0.034, 1.65),
                        0.029,
                        0.029,
                    )
                self.box(DARK, (u, -0.435, 1.25), (0.04, 0.07, 0.15))
            else:
                self.spine(
                    "Brass",
                    [(0.46, 0.157, -0.51, -0.25), (1.22, 0.09, -0.409, -0.25)],
                    u,
                )
                self.box(TRIM, (u, -0.323, 1.49), (0.04, 0.043, 0.57))
                for t in (-1, 1):
                    self.beam(
                        "Signal",
                        (u, -0.323, 1.77),
                        (u, -0.323 + t * 0.065, 1.858),
                        0.017,
                        0.018,
                    )
            self.drum(DARK, (u, -0.372, 0.635), 0.099, 0.201, "x")
            self.drum("Ochre", (u, -0.372, 0.635), 0.062, 0.211, "x")
            for t in (-1, 1):
                self.lens(x + s * 0.03 + 0.068 * t, 0.287, 0.833, 0.059, "Signal")
            if self.fine:
                for i in range(6):
                    self.box(
                        "Brass",
                        (x + s * 0.03, 0.068 + i * 0.021, 0.836),
                        (0.223, 0.012, 0.014),
                    )
                    self.box(
                        TRIM,
                        (s * 0.309, 0.361, -0.339 + i * 0.123),
                        (0.288, 0.012, 0.105),
                    )
                    self.box(
                        DARK,
                        (s * 0.309, 0.369, -0.339 + i * 0.123),
                        (0.225, 0.008, 0.068),
                    )
        self.box("Glass", (0, 0.356, -0.112), (0.261, 0.021, 1.01))
        if self.fine:
            for j in range(9):
                self.box("Ochre", (0, 0.369, j * 0.096 - 0.49), (0.231, 0.012, 0.047))

    def botb(self, lo, hi):
        self.spine(
            STEEL,
            [
                (-2.8, 0.54, -0.44, 0.075),
                (-1, 0.705, -0.907, 0.31),
                (1.03, 0.75, -0.907, 0.31),
                (1.42, 0.34, -0.45, 0.34),
            ],
            cut=0.29,
        )
        self.spine(
            FACIA,
            [
                (-2.8, 0.23, 0.037, 0.209),
                (-0.45, 0.276, 0.26, 0.879),
                (0.064, 0.276, 0.26, 0.879),
            ],
            cut=0.19,
        )
        self.spine(
            "Brass",
            [
                (0.61, 0.326, -0.43, 0.34),
                (1.2, 0.547, -0.765, 0.34),
                (1.66, 0.364, -0.45, 0.453),
                (2.17, 0.65, -0.566, 0.453),
                (2.85, 0.426, -0.566, 0.43),
                (3.07, 0.205, -0.394, -0.247),
            ],
            cut=0.4,
        )
        self.drum(DARK, (0, 0.186, 2.91), 0.196, 0.125)
        self.lens(0, 0.186, 2.972, 0.182, "Signal")
        self.spine(
            DARK, [(0.53, 0.116, -1.23, -0.67), (0.78, 0.119, -1.18, -0.69)], cut=0.17
        )
        self.box(DARK, (0, -1.04, 0.57), (0.228, 0.34, 0.34))
        self.spine(
            STEEL, [(0.31, 0.34, -1.34, -1.15), (0.9, 0.26, -1.33, -1.18)], cut=0.22
        )
        for s in (-1, 1):
            self.loft(
                FACIA,
                [
                    [
                        (s * u, v, z)
                        for u, v in [(0.2, -0.308), (w, -0.12), (w, 0.108), (0.2, 0.37)]
                    ]
                    for z, w in [
                        (-1.61, 0.912),
                        (0.085, 1.458),
                        (1.0, 1.29),
                        (1.31, 0.367),
                    ]
                ],
            )
            self.loft(
                STEEL,
                [
                    [
                        (s * u, v, z)
                        for u, v in [
                            (0.49, -0.62),
                            (0.74, -0.75),
                            (1.327, -0.793),
                            (1.327, -0.345),
                            (0.62, -0.083),
                            (0.49, -0.22),
                        ]
                    ]
                    for z in (-3.2, -2.04)
                ],
            )
            self.beam(
                STEEL, (s * 0.84, -0.228, -2.26), (s * 1.51, -0.581, -2.26), 0.254, 0.41
            )
            self.beam(
                FACIA, (s * 1.15, -0.15, -2.38), (s * 1.64, -0.645, -2.38), 0.143, 0.398
            )
            self.lens(s * 0.89, -0.433, -3.2, 0.3, "Drive", -1)
            self.beam(
                DARK, (s * 0.79, -0.31, -2.52), (s * 1.51, -0.755, -2.52), 0.37, 0.473
            )
            self.loft(
                "Brass",
                [
                    [
                        (s * (x + u), y + v, z)
                        for u, v in [
                            (-w + 0.117, -0.176),
                            (-w + 0.304, 0.113),
                            (w, 0.314 - 2 * w),
                            (w - 0.32, -2 * w),
                        ]
                    ]
                    for z, x, y, w in [
                        (-2.74, 1.392, -0.392, 0.295),
                        (-2.22, 1.49, -0.371, 0.391),
                        (-1, 1.54, -0.362, 0.46),
                        (-0.25, 1.365, -0.524, 0.232),
                    ]
                ],
            )
            self.box("Ochre", (s * 0.546, -0.603, 1.135), (0.26, 0.177, 0.083))
            self.beam(
                TRIM, (s * 0.102, -1.26, 0.84), (s * 0.102, -1.285, 1.484), 0.057, 0.047
            )
            self.box("Glass", (s * 0.91, 0.207, 0.41), (0.31, 0.041, 0.824))
            if self.fine:
                for j in range(9):
                    self.beam(
                        TRIM if j % 3 else "Ochre",
                        (s * 1.42, -0.285, -2.14 + j * 0.145),
                        (s * 1.864, -0.827, -2.14 + j * 0.145),
                        0.086,
                        0.113,
                    )
                    self.box(
                        TRIM, (s * 0.91, 0.23, 0.086 * j + 0.071), (0.31, 0.022, 0.035)
                    )
                    self.box(
                        DARK,
                        (s * 1.23, -0.03, 0.081 * j + 0.123),
                        (0.156, 0.286, 0.042),
                    )
                for j in range(6):
                    self.box(
                        DARK,
                        (s * 0.272, 0.603, -0.41 + 0.079 * j),
                        (0.03, 0.244, 0.034),
                    )
                self.drum(TRIM, (s * 0.43, 0.06, 2.17), 0.175, 0.206, "x")
                self.drum("Ochre", (s * 0.43, 0.06, 2.17), 0.125, 0.225, "x")

    def inquirer(self, lo, hi):
        self.spine(
            STEEL,
            [
                (-8.87, 3.62, -2.2, 3.26),
                (4.7, 3.62, -3.22, 3.25),
                (6.5, 3.19, -2.22, 2.72),
            ],
            cut=0.25,
        )
        self.spine(
            FACIA,
            [
                (5.93, 1.72, -1.98, 2.66),
                (8.15, 1.2, -0.49, 2.53),
                (11.39, 0.935, 0.22, 1.02),
            ],
            cut=0.19,
        )
        self.spine(
            "Glass",
            [
                (8.13, 1.18, 0.87, 2.55),
                (9.45, 1.05, 0.88, 2.22),
                (10.53, 0.976, 0.88, 1.58),
            ],
        )
        self.lens(0, 0.65, 11.37, 0.412, "Signal")
        # Dorsal uplink sail and its swept leading edge.
        self.loft(
            FACIA,
            [
                [(-w, y, -8.59), (w, y, -8.59), (w, y, f), (-w, y, f)]
                for y, w, f in [
                    (2.67, 0.94, 6.67),
                    (7.92, 0.49, 0.55),
                    (11.12, 0.216, -8.53),
                ]
            ],
        )
        self.beam(TRIM, (0, 10.72, -10.21), (0, 8.01, 0.39), 0.46, 0.835)
        self.beam("Ochre", (0, 7.78, 0.67), (0, 2.93, 6.28), 1.1, 0.35)
        self.drum(DARK, (0, 1, -10.18), 1.68, 3.12)
        for z, r, d in [(-14, 4.17, 2.74), (-16.3, 3.35, 4.31)]:
            self.lathe(
                "Brass",
                (0, 1, z),
                "z",
                [
                    (0, r),
                    (0.17, r),
                    (d, r * 0.51),
                    (d, r * 0.41),
                    (0.19, r * 0.893),
                    (0, r * 0.893),
                ],
                32,
            )
        self.lens(0, 1, -14.28, 2.61, "Drive", -1)

        # Hollow reflector with a tension frame and focal receiver.
        def rim(t, w, z):
            return (w * cos(t), -7.55 + w * 0.91 * sin(t), z)

        angles = [tau * i / 10 for i in range(10)]
        self.loft(
            STEEL,
            [
                [rim(a, w, z + 0.92 * abs(cos(a)) if z > 0 else z) for a in angles]
                for w, z in [(7.72, -3.05), (7.72, 2.16), (7.23, 2.16), (7.23, -2.77)]
            ],
            loop=True,
        )
        self.loft(
            DARK,
            [
                [rim(a, w, z) for a in angles]
                for w, z in [(7.26, 0.24), (1.11, -2.51), (1.11, -2.79), (7.26, 0.13)]
            ],
            loop=True,
        )
        self.drum("Brass", (0, -7.55, -0.28), 1.17, 5.76)
        self.lens(0, -7.55, 2.56, 1.17)
        for s in (-1, 1):
            self.beam(TRIM, (0, -7.55, 2.12), (7.54 * s, -7.55, 2.12), 0.23, 0.39)
            self.beam(TRIM, (0, -7.55, 2.12), (0, -7.55 + s * 6.48, 2.12), 0.23, 0.39)
            self.loft(
                FACIA,
                [
                    [
                        (s * 2, y, -3.04),
                        (s * w, y, -3.04),
                        (s * w, y, z),
                        (s * 2, y, 7.03),
                    ]
                    for y, w, z in [
                        (-3.77, 6.55, 4.06),
                        (-1.64, 4.81, 5.94),
                        (0.33, 2.96, 6.88),
                    ]
                ],
            )
            self.box("Glass", (s * 3.62, 0.72, -0.65), (0.18, 1.27, 14.86))
            self.box("Ochre", (s * 3.57, 1.62, -0.65), (0.21, 0.29, 14.86))
            if self.fine:
                for j in range(11):
                    self.box(
                        TRIM, (s * 3.726, 0.72, -7.43 + j * 1.32), (0.083, 1.33, 0.117)
                    )
                    self.box(
                        "Drive",
                        (s * 3.731, 0.46, -6.92 + j * 1.32),
                        (0.034, 0.084, 0.71),
                    )
                for j in range(7):
                    self.box(
                        "Brass",
                        (s * 1.831, 3.26, -7.85 + j * 1.62),
                        (1.37, 0.072, 1.504),
                    )
                    self.box(
                        DARK, (s * 1.83, 3.31, -7.85 + j * 1.62), (0.96, 0.061, 1.26)
                    )
        if self.fine:
            for a in angles:
                b = a + tau / 10
                self.beam(
                    TRIM,
                    rim(a, 7.48, 2.16 + 0.92 * abs(cos(a))),
                    rim(b, 7.48, 2.16 + 0.92 * abs(cos(b))),
                    0.42,
                    0.13,
                )
                self.beam("Ochre", rim(a, 1.01, -2.39), rim(a, 7.24, 0.29), 0.082, 0.11)
                self.beam("Brass", rim(a, 7.73, -3), rim(a, 7.73, 2.14), 0.224, 0.22)
                for j in range(4):
                    t = a + j * tau / 40
                    self.beam(
                        STEEL, rim(t, 1.09, -2.26), rim(t, 6.84, 0.227), 0.043, 0.06
                    )


def dress(materials):
    base.dress(dict(materials, Lagoon=materials["Brass"]), "frontier_starbase")


def worker(name, action):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    scale = spec["ocf_units_per_m"]
    with probe.retail() as entries:
        parts = assembly(entries, spec["reference"], textured=action == "stock")
    ref = probe.triangles(parts)
    if action in ("stock", "compare"):
        if action == "stock":
            probe.preview(parts)
        else:
            bpy.ops.wm.open_mainfile(
                filepath=str(out / "source.blend"), use_scripts=False
            )
            ref = ref / scale
        for key, direction in probe.VIEWS.items():
            base.render(
                base.stage(ref, direction, 960, 8),
                PRIVATE / f"{name}_{action}_{key}.png",
            )
        return
    measurements = list(measure(parts))
    author.make_source(
        spec,
        lambda fine: build(measurements, fine, scale),
        {m: 2.5 / max(spec["bounds_m"]) for m in spec["required_materials"]},
        dress,
    )
    scene = base.stage(ref / scale, (0.87, 0.55, 0.48), 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    base.render(scene, out / "review.png")


def sheet():
    """Two rows per assembly, with matched cameras side by side."""
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (4 * 960, len(CRAFT) * 1220), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for row, name in enumerate(CRAFT):
        title = library.specification(name)["label"]
        for column, key in enumerate(probe.VIEWS):
            x = column % 2 * 1920
            y = row * 1220 + column // 2 * 610
            draw.text(
                (x + 22, y + 21),
                f"{title}  /  {key.upper()}",
                font=font,
                fill="#a5d8e6",
            )
            for index, (mode, label) in enumerate(
                [("stock", "Decoded reference"), ("compare", "4K remaster")]
            ):
                top = y + 70
                left = x + index * 960
                with Image.open(PRIVATE / f"{name}_{mode}_{key}.png") as frame:
                    board.paste(frame, (left, top))
                draw.text((left + 618, y + 21), label, font=font, fill="#ffffff")
    board.save(PRIVATE / "wave21f3_utility_drones_compare.png")


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet()
    for name in names or CRAFT:
        if name not in CRAFT or action not in ("stock", "compare", "build"):
            raise ValueError((name, action))
        with (PRIVATE / f"{name}_{action}.log").open("w") as log:
            subprocess.run(
                [
                    blender_path(),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    __file__,
                    "--",
                    name,
                    action,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if action == "build":
            out, _ = library.audited(library.specification(name), library.BUNDLED)
            scrub.clean(out / "source.blend")
            base.clean_review(out / "review.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])
