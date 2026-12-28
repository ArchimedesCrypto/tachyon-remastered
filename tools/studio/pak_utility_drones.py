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

    def aperture(self, x, y, z, radius, light=None):
        """Recess the glass and pilot light behind a stepped metal bezel."""
        center = (x, y, z)
        self.drum(DARK, center, radius, 0.08 * radius)
        self.lathe(
            TRIM,
            center,
            "z",
            [
                (0, radius),
                (0.16 * radius, 0.92 * radius),
                (0.16 * radius, 0.79 * radius),
                (0, 0.68 * radius),
            ],
        )
        self.ring(
            "Brass",
            (x, y, z + 0.11 * radius),
            0.72 * radius,
            0.51 * radius,
            0.14 * radius,
        )
        self.drum("Glass", (x, y, z + 0.05 * radius), 0.5 * radius, 0.03 * radius)
        if light:
            self.drum(
                "Signal", (x, y, z + 0.07 * radius), light * radius, 0.02 * radius
            )
        if self.fine:
            for i in range(8):
                angle = tau * i / 8
                self.drum(
                    DARK,
                    (
                        x + 0.85 * radius * cos(angle),
                        y + 0.85 * radius * sin(angle),
                        z + 0.16 * radius,
                    ),
                    0.036 * radius,
                    0.015 * radius,
                    count=8,
                )

    def grille(self, x, y, z, width, height, rows):
        """Forward-facing intake with a deep shadow line and inset louvers."""
        depth = width * 0.06
        self.box("Brass", (x, y, z), (width, height, depth))
        self.box(
            DARK, (x, y, z + depth * 0.5), (width * 0.9, height * 0.91, depth * 0.25)
        )
        rows = rows if self.fine else 4
        pitch = height * 0.84 / rows
        for i in range(rows):
            self.box(
                STEEL,
                (x, y - height * 0.42 + (i + 0.5) * pitch, z + depth * 0.75),
                (width * 0.82, pitch * 0.33, depth * 0.5),
            )
        self.box(
            "Brass", (x, y, z + depth), (width * 0.055, height * 0.93, depth * 0.35)
        )

    def drone(self, lo, hi):
        self.spine(
            "Brass",
            [
                (-1.06, 0.22, -0.31, 0.18),
                (0.6, 0.22, -0.43, 0.18),
                (1.38, 0.22, -0.33, 0.03),
            ],
        )
        self.grille(0, -0.14, 1.38, 0.34, 0.26, 10)
        self.box(DARK, (0, 0.19, -0.18), (0.42, 0.04, 1.61))
        for i in range(-2, 3):
            u = i * 0.077
            self.drum(TRIM if i % 2 else STEEL, (u, 0.224, -0.18), 0.032, 1.57)
            if self.fine:
                for z in (-0.76, -0.18, 0.39):
                    self.drum("Brass", (u, 0.224, z), 0.038, 0.104)
        for z in (-0.87, -0.41, 0.04, 0.56):
            self.box(STEEL, (0, 0.25, z), (0.42, 0.064, 0.068))
        self.drum("Signal", (0, 0.254, 0.596), 0.009, 0.012)
        for s in (-1, 1):
            x = 0.404 * s - 0.005
            self.spine(
                FACIA,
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
            self.box("Ochre", (x, -0.25, 1.911), (0.348, 0.38, 0.009))
            self.aperture(x, -0.25, 1.916, 0.16)
            self.lens(x, -0.02, -1.74, 0.145, "Drive", -1)
            self.box(STEEL, (x, 0.296, -0.45), (0.35, 0.023, 2.16))
            for i in range(9):
                z = -1.401 + i * 0.235
                self.box(FACIA, (x, 0.31, z), (0.293, 0.018, 0.207))
            # Follow the knuckles of the prongs with a continuous warning band.
            self.spine(
                "Ochre",
                [
                    (z, 0.17, h - 0.008, h + 0.012)
                    for z, h in [
                        (0.62, 0.295),
                        (0.69, 0.295),
                        (0.91, 0.25),
                        (1.76, 0.08),
                        (1.91, -0.04),
                    ]
                ],
                x,
            )
            pod = s * 0.765 - 0.005
            self.box("Ochre", (pod, 0.108, -0.63), (0.26, 0.019, 1.53))
            self.grille(pod, -0.03, 0.27, 0.24, 0.119, 5)
            if self.fine:
                for i in range(12):
                    self.box(
                        "Brass",
                        (s * 0.919 - 0.005, -0.035, -1.334 + i * 0.124),
                        (0.024, 0.145, 0.077),
                    )
                for side in (-1, 1):
                    self.box(
                        STEEL, (x + side * 0.181, -0.25, 1.913), (0.018, 0.375, 0.013)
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
            "Brass",
            [
                (0.32, 0.26, 0.08, 0.35),
                (0.46, 0.24, -0.145, 0.29),
                (0.59, 0.265, -0.181, 0.25),
                (1.085, 0.14, -0.181, 0),
            ],
            0.008,
        )
        self.aperture(0.008, -0.096, 1.086, 0.072, 0.115)
        self.grille(0.008, 0.291, 0.611, 0.396, 0.104, 5)
        self.box("Brass", (0.008, 0.358, 0.03), (0.466, 0.015, 1.064))
        self.box("Ochre", (0.008, 0.367, 0.03), (0.426, 0.012, 1.027))
        for s in (-1, 1):
            x = 0.008 + s * 0.36
            self.spine(
                STEEL,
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
            self.grille(x + s * 0.03, 0.218, 0.823, 0.293, 0.38, 13)
            self.ring("Brass", (x + s * 0.04, 0.445, 0.64), 0.129, 0.101, 0.013, "y")
            self.drum(STEEL, (x + s * 0.04, 0.444, 0.64), 0.093, 0.015, "y")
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
                        STEEL,
                        (u, -0.435, 1.292),
                        (u, -0.435 + t * 0.144, 1.42),
                        0.029,
                        0.043,
                    )
                    self.beam(
                        STEEL,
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
                self.box(STEEL, (u, -0.323, 1.49), (0.04, 0.043, 0.57))
                for t in (-1, 1):
                    self.beam(
                        STEEL,
                        (u, -0.323, 1.77),
                        (u, -0.323 + t * 0.065, 1.858),
                        0.017,
                        0.018,
                    )
            self.drum(DARK, (u, -0.372, 0.635), 0.099, 0.201, "x")
            self.drum(TRIM, (u, -0.372, 0.635), 0.062, 0.245, "x")
            self.drum(DARK, (u, -0.372, 0.635), 0.037, 0.253, "x", count=8)
            if self.fine:
                # Telescoping tool cylinder, gland and hinge pins.
                h = -0.435 if s > 0 else -0.323
                for z, r, length, mat in [
                    (1.166, 0.053, 0.099, "Brass"),
                    (1.219, 0.048, 0.021, TRIM),
                    (1.251, 0.033, 0.058, DARK),
                ]:
                    self.drum(mat, (u, h, z), r, length)
                self.ring(
                    TRIM, (0.008 + 0.58 * s, 0.255, 0.64), 0.137, 0.111, 0.014, "x"
                )
                self.drum("Brass", (0.008 + 0.58 * s, 0.255, 0.64), 0.107, 0.011, "x")
                self.box(DARK, (x, 0.36, -0.028), (0.188, 0.012, 0.736))
                for i in range(12):
                    self.box(STEEL, (x, 0.368, -0.36 + i * 0.06), (0.162, 0.011, 0.026))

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
        self.aperture(0, 0.186, 2.974, 0.182, 0.38)
        self.grille(0, 0.581, 0.065, 0.43, 0.464, 12)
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
            self.box("Ochre", (s * 0.546, -0.603, 1.135), (0.26, 0.126, 0.083))
            self.box("Brass", (s * 0.534, -0.332, 1.183), (0.26, 0.353, 0.18))
            self.grille(s * 0.534, -0.332, 1.274, 0.257, 0.35, 10)
            self.beam(
                TRIM, (s * 0.102, -1.26, 0.84), (s * 0.102, -1.285, 1.484), 0.057, 0.047
            )

            # Seat the slats parallel to the sloping shoulder skin.
            def shoulder(mat, z, length, width, h):
                self.loft(
                    mat,
                    [
                        [
                            (
                                s * u,
                                0.37 - 0.262 * (u - 0.2) / (1.274 - 0.184 * d) + v,
                                d,
                            )
                            for u, v in [
                                (0.91 - width, -0.018),
                                (0.91 + width, -0.018),
                                (0.91 + width, h),
                                (0.91 - width, h),
                            ]
                        ]
                        for d in (z, z + length)
                    ],
                )

            shoulder(DARK, 0.085, 0.76, 0.164, 0.012)
            if self.fine:
                for j in range(9):
                    self.beam(
                        "Brass",
                        (s * 1.42, -0.285, -2.14 + j * 0.145),
                        (s * 1.864, -0.827, -2.14 + j * 0.145),
                        0.086,
                        0.113,
                    )
                    shoulder("Brass", 0.11 + j * 0.084, 0.034, 0.142, 0.026)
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


# Keep the flight-study material roles and give them craft-scale finishes.
# Hull, raised armor, graphite machinery.
DRONE_PALETTES = {
    "worker_drone": ("56616b", "717b84", "40474d"),
    "cassitor_drone": ("464f58", "606b76", "363d44"),
    "bora_miner": ("676b65", "a5974b", "404541"),
}


def drone_finish(materials, name):
    """Staggered plate joints, captive fasteners and scuffed safety enamel."""
    import bpy
    from tools.studio.finishes import freight_paint, linear, rgb, texture

    hull, armor, graphite = DRONE_PALETTES[name]
    combat = name == "cassitor_drone"
    for key, tint, metal, rough in [
        (DARK, "161b21", 0.53, 0.64),
        (TRIM, "71797d", 0.8, 0.36),
        ("Glass", "10171c", 0.42, 0.19),
        ("Drive", "273843", 0.5, 0.41),
        ("Signal", "d20b06" if combat else "875629", 0.24, 0.29),
    ]:
        mat = materials[key]
        shader = mat.node_tree.nodes["Principled BSDF"]
        mat.diffuse_color = (*linear(rgb(tint)), 1)
        shader.inputs["Base Color"].default_value = mat.diffuse_color
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        if key in {"Drive", "Signal"}:
            lamp = shader.inputs["Emission"].links[0].from_node
            lamp.image = texture(key + " diode", np.full((32, 32, 3), rgb(tint)))
            shader.inputs["Emission Strength"].default_value = (
                1.25 if combat and key == "Signal" else 0.28
            )

    y, x = np.mgrid[:1024, :1024]
    coat, wear = freight_paint("ffffff")
    # Use the same scratches for the paint break-up and exposed bare metal.
    chips = np.clip((wear[:, :, 2] - 0.43) / 0.48, 0, 1)
    grain = coat[:, :, 0] + chips * 0.65
    for key, tint, pitch, metal in [
        (STEEL, hull, 256, 0.72),
        (FACIA, armor, 256, 0.44 if name == "bora_miner" else 0.61),
        ("Brass", graphite, 128, 0.69),
        ("Ochre", "e5b832", 0, 0.28),
    ]:
        mat = materials[key]
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        shader = nodes["Principled BSDF"]
        mat.diffuse_color = (*linear(rgb(tint)), 1)
        tone = grain.copy()
        if pitch:
            row = (y + 47) // pitch
            col = x + 93 + (row % 2) * pitch
            u = col % (2 * pitch)
            v = (y + 47) % pitch
            dx, dy = np.minimum(u, 2 * pitch - u), np.minimum(v, pitch - v)
            edge = np.minimum(dx, dy)
            recess = (dx - 16) ** 2 + (dy - 16) ** 2
            tone *= 0.92 + 0.045 * ((row + col // (2 * pitch)) % 4)
            tone *= 1 - 0.32 * np.exp(-edge / 10)
            tone[edge < 3] *= 0.34
            tone[(edge >= 3) & (edge < 6)] *= 1.65
            tone[recess < 46] *= 0.29
            tone[recess < 21] *= 2.7
            tone[(recess < 14) & (abs(dx - 16) < 2)] *= 0.32
            paint = tone[:, :, None] * rgb(tint)
        else:
            # UV0 is planar on the dorsal plates. Fold across the miner's
            # centerline to reverse the diagonal on the opposing boom.
            across = np.minimum(x, 1024 - x) if name == "bora_miner" else x
            stripe = ((across + y) * 5) % 1024 < 512
            paint = tone[:, :, None] * np.where(
                stripe[:, :, None], rgb(tint), rgb("202121")
            )
        albedo = paint * (1 - chips[:, :, None]) + chips[:, :, None] * rgb("81807a")
        shader.inputs["Base Color"].links[0].from_node.image = texture(
            key + " plates", albedo
        )
        roughness = 0.69 if name == "bora_miner" else 0.49
        surface = np.stack(
            [
                np.ones_like(tone),
                roughness + (wear[:, :, 1] - 0.414) * 0.83 + 0.13 * (1 - tone),
                metal + (0.9 - metal) * chips + 0.09 * (tone - 1),
            ],
            axis=2,
        )
        # Blender 3.3 glTF only detects the packed G/B channels through
        # Separate Color. Replace any legacy Separate RGB nodes from finishes.
        if shader.inputs["Metallic"].is_linked:
            old = shader.inputs["Metallic"].links[0].from_node
            mr = old.inputs[0].links[0].from_node
            nodes.remove(old)
        else:
            mr = nodes.new("ShaderNodeTexImage")
            mr.location = (-850, -80)
        split = nodes.new("ShaderNodeSeparateColor")
        split.location = (-430, -60)
        links.new(mr.outputs[0], split.inputs[0])
        links.new(split.outputs[1], shader.inputs["Roughness"])
        links.new(split.outputs[2], shader.inputs["Metallic"])
        mr.image = texture(
            key + " surface" if pitch else "Safety enamel MR",
            surface[::2, ::2],
            color=False,
        )
    for img in list(bpy.data.images):
        if not img.users:
            bpy.data.images.remove(img)


def dress(materials, name):
    if name in DRONE_PALETTES:
        drone_finish(materials, name)
    else:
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
    repeats = {m: 2.5 / max(spec["bounds_m"]) for m in spec["required_materials"]}
    if name in DRONE_PALETTES:
        repeats["Ochre"] = {
            "worker_drone": 0.99,
            "bora_miner": 0.52,
            "cassitor_drone": 1.9,
        }[name]
    author.make_source(
        spec,
        lambda fine: build(measurements, fine, scale),
        repeats,
        lambda materials: dress(materials, name),
    )
    scene = base.stage(ref / scale, (0.87, 0.55, 0.48), 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    base.render(scene, out / "review.png")


def sheet(*names):
    """Two rows per assembly, with matched cameras side by side."""
    from PIL import Image, ImageDraw, ImageFont

    selected = names or CRAFT
    board = Image.new("RGB", (4 * 960, len(selected) * 1220), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for row, name in enumerate(selected):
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
                [
                    ("stock", "Decoded Retail Reference"),
                    ("compare", "New Polished 4K Remaster"),
                ]
            ):
                top = y + 70
                left = x + index * 960
                with Image.open(PRIVATE / f"{name}_{mode}_{key}.png") as frame:
                    board.paste(frame, (left, top))
                draw.text((left + 534, y + 21), label, font=font, fill="#ffffff")
    filename = (
        "wave27a_drones_polish_compare.png"
        if names
        else "wave21f3_utility_drones_compare.png"
    )
    board.save(PRIVATE / filename)


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet(*names)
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
