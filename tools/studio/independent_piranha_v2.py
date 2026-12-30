"""Build both studio levels and plates with python -m tools.studio.independent_piranha_v2."""

from pathlib import Path
from math import sin, cos, tau
import sys
import tempfile
import subprocess

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import library
from tools.studio.parts import Kit

NAME = "independent_piranha"
H, M, A, D, F, G, E, B = (
    "Titanium",
    "Ceramic",
    "Ochre",
    "Ink",
    "Pearl",
    "Glass",
    "Copper",
    "Lagoon",
)
SIDES = (-1, 1)


def finish(paints):
    from tools.studio import ocf_civilian_kit as yard
    from tools.studio.finishes import rgb, linear

    yard.LIVERY[NAME] = (
        {
            H: ("686c70", "393a36", 0.32, False, 1024),
            M: ("52565b", "302e29", 0.35, False, 1024),
            B: ("3b4926", "363926", 0.41, True, 512),
            A: ("4a5a32", "3b4926", 0.56, True, 1024),
        },
        "585d62",
        "57727b",
        "956937",
    )
    yard.dress(paints, NAME)
    for mat, code, metal, rough in [
        (F, "585d62", 0.7, 0.32),
        (G, "182026", 0.42, 0.115),
        (D, "24282c", 0.6, 0.45),
        (E, "16191e", 0.65, 0.52),
    ]:
        tree = paints[mat].node_tree
        inputs = tree.nodes["Principled BSDF"].inputs
        for socket in ["Base Color", "Emission"]:
            for link in list(inputs[socket].links):
                tree.links.remove(link)
        inputs["Base Color"].default_value = (*linear(rgb(code)), 1)
        inputs["Emission Strength"].default_value = 0
        inputs["Roughness"].default_value = rough
        inputs["Metallic"].default_value = metal


def cockpit(k):
    k.group = "Flight deck"
    k.box("Drive", (0, -2.51, 0.128), (0.12, 0.038, 0.017))
    k.box("Signal", (0.15, -2.51, 0.128), (0.05, 0.038, 0.017))
    panes = []
    for y, w, sill, peak in [
        (-3.96, 0.145, -0.29, -0.056),
        (-3.45, 0.31, -0.21, 0.19),
        (-2.76, 0.465, -0.12, 0.37),
        (-2.07, 0.52, -0.035, 0.47),
        (-1.50, 0.49, 0.01, 0.515),
    ]:
        row = [
            (w * u, y, peak - (peak - sill) * v)
            for u, v in [(-1, 1), (-0.62, 0.14), (0, 0), (0.62, 0.14), (1, 1)]
        ]
        panes.append(row)
        for p, q in zip(row, row[1:]):
            k.beam(F, p, q, 0.041, 0.044, 0.004)
    k.loft(G, panes)
    for rail in zip(*panes):
        for p, q in zip(rail, rail[1:]):
            k.beam(F, p, q, 0.036, 0.035, 0.004)
    k.box(D, (0, -2.52, 0.02), (0.61, 0.32, 0.19), 0.024)
    k.box(M, (0, -1.72, 0.16), (0.42, 0.17, 0.51), 0.035)
    if k.fine:
        for i in range(-3, 4):
            k.box(F, (i * 0.076, -2.51, 0.122), (0.055, 0.19, 0.025), 0.005)


def wing(k, s):
    k.group = "Delta"
    # Span, forward and aft edges, lower and upper skins
    stations = [
        (1.0, -0.34, 3.414, -0.41, 0.33),
        (1.47, -0.34, 3.27, -0.34, 0.25),
        (2.02, 0, 3.10, -0.234, 0.105),
        (2.66, 0, 2.923, -0.195, -0.013),
        (2.88, 0.34, 2.847, -0.19, -0.018),
        (2.96, 1.03, 2.79, -0.18, -0.023),
        (3.052, 2.41, 2.76, -0.15, -0.047),
    ]
    rows = []
    for x, a, b, low, h in stations:
        mid = (low + h) / 2
        rows.append(
            [
                (s * x, y, z)
                for y, z in [
                    (a, mid + 0.013),
                    (a + 0.12, h),
                    (b - 0.16, h),
                    (b, mid + 0.012),
                    (b, mid - 0.012),
                    (b - 0.16, low),
                    (a + 0.12, low),
                    (a, mid - 0.013),
                ]
            ]
        )
    k.loft(H, rows)
    for j, ((x, a, b, low, h), (X, c, d, L, T)) in enumerate(
        zip(stations, stations[1:])
    ):

        def skin(mat, points, t=0.007):
            k.loft(
                mat,
                [
                    [(s * (x + u * (X - x)), y, h + u * (T - h) + z) for u, y in points]
                    for z in (-0.012, t)
                ],
            )

        if j < 4:
            # Disrupted, staggered colour boundaries across the chord
            start = [0.22, 0.24, 0.66, 1.12, 1.39]
            end = [2.94, 2.52, 2.42, 2.03, 1.84]
            p, q = start[j : j + 2]
            r, v = end[j : j + 2]
            skin(
                A,
                [
                    (0, p),
                    (0.55, p + 0.07),
                    (0.55, q),
                    (1, q),
                    (1, v),
                    (0.63, v),
                    (0.63, r),
                    (0, r),
                ],
            )
            skin(M, [(0, b - 0.51), (1, d - 0.51), (1, d - 0.19), (0, b - 0.19)])
            if j < 3:
                skin(
                    B,
                    [
                        (0.12, p + 0.19),
                        (0.48, p + 0.19),
                        (0.48, p + 0.53),
                        (0.81, p + 0.61),
                        (0.81, p + 0.91),
                        (0.12, p + 0.74),
                    ],
                    0.011,
                )
        if k.fine:
            for f in (0.12, 0.88):
                for i in range(19):
                    y = (
                        (a + (c - a) * f)
                        + 0.18
                        + i * ((b - a) + (d - c - b + a) * f - 0.41) / 18
                    )
                    k.drum(
                        F,
                        (s * (x + f * (X - x)), y, h + f * (T - h) + 0.006),
                        0.009,
                        0.012,
                        count=8,
                    )
    for x, z, y in [(1.77, 0.186, -0.06), (2.48, 0.039, -0.015)]:
        k.shell(
            M,
            [
                (a, w, low, h, s * x)
                for a, w, low, h in [
                    (y, 0.061, z - 0.13, z),
                    (y + 0.23, 0.106, z - 0.15, z + 0.032),
                    (1.87, 0.09, z - 0.12, z + 0.03),
                    (2.31, 0.04, z - 0.11, z - 0.035),
                ]
            ],
            0.008,
        )
        k.box(D, (s * x, 0.95, z + 0.03), (0.082, 1.44, 0.026), 0.005)
        k.ring(D, (s * x, y + 0.024, z - 0.065), 0.055, 0.033, 0.15, "y", count=12)
        if k.fine:
            for i in range(12):
                k.box(
                    F,
                    (s * x, 0.42 + i * 0.096, z + 0.045),
                    (0.095, 0.035, 0.019),
                    0.003,
                )


def tail(k, s, upper):
    k.group = "Dorsal blades" if upper else "Ventral blades"
    shape = (
        [
            (1.8, 0.21),
            (2.76, 0.85),
            (3.1, 1.03),
            (3.45, 1.30),
            (3.79, 1.389),
            (4.137, 1.389),
            (4.137, 0.96),
            (3.988, 0.91),
            (4.04, 0.56),
            (3.58, 0.09),
            (3, 0.025),
        ]
        if upper
        else [
            (1.82, -0.39),
            (2.41, -1.16),
            (2.9, -1.389),
            (3.797, -1.389),
            (3.68, -0.97),
            (3.48, -0.87),
            (3.59, -0.39),
            (3, -0.24),
        ]
    )

    def blade(mat, outline, width):
        k.loft(
            mat,
            [
                [(s * (0.71 + 0.06 * abs(z) + side * width), y, z) for y, z in outline]
                for side in SIDES
            ],
        )

    blade(A, shape, 0.109)
    if upper:
        blade(
            M,
            [
                (2.25, 0.34),
                (3.29, 0.93),
                (3.79, 1.065),
                (3.79, 0.8),
                (3.56, 0.68),
                (3.56, 0.36),
            ],
            0.113,
        )
        blade(
            H,
            [
                (3.41, 1.23),
                (3.795, 1.356),
                (4.12, 1.356),
                (4.12, 1.267),
                (3.77, 1.267),
                (3.46, 1.178),
            ],
            0.115,
        )
        blade(
            B,
            [
                (3.82, 1.21),
                (4.11, 1.21),
                (4.11, 0.99),
                (3.95, 0.9),
                (4.01, 0.58),
                (3.82, 0.43),
            ],
            0.114,
        )
        for i in range(3):
            y = 3.11 + i * 0.112
            blade(
                F,
                [(y, 0.57), (y + 0.068, 0.57), (y + 0.21, 0.786), (y + 0.142, 0.786)],
                0.118,
            )
    else:
        blade(
            M,
            [(2.31, -0.68), (2.59, -1.02), (3.59, -1.24), (3.63, -1.02), (3.37, -0.82)],
            0.114,
        )
        blade(H, [(2.86, -1.32), (3.73, -1.32), (3.71, -1.23), (3.06, -1.23)], 0.115)


def machinery(k, s):
    k.group = "Shoulder ducts"
    x = s * 1.227

    def lip(y, w, low, h):
        return [
            (x + s * u * w, y, z)
            for u, z in [
                (-1, h - 0.09),
                (-0.61, h),
                (0.8, h),
                (1, h - 0.06),
                (0.83, low),
                (-0.85, low),
            ]
        ]

    k.loft(
        M,
        [
            lip(-0.39, 0.238, -0.32, 0.247),
            lip(0.23, 0.318, -0.36, 0.29),
            lip(2.2, 0.235, -0.32, 0.236),
            lip(3.19, 0.085, -0.19, 0.088),
        ],
    )
    k.loft(D, [lip(-0.402, 0.217, -0.29, 0.215), lip(-0.38, 0.217, -0.29, 0.215)])
    if k.fine:
        for i in range(6):
            k.box(F, (x, -0.411, -0.215 + i * 0.067), (0.344, 0.036, 0.021), 0.004)
        for i in range(9):
            k.box(
                D,
                (x, 0.48 + i * 0.091, 0.286 - i * 0.0025),
                (0.304, 0.054, 0.017),
                0.003,
            )
    k.group = "Chin cannons"
    k.shell(
        M,
        [
            (-3.25, 0.084, -0.56, -0.28, s * 0.492),
            (-2.76, 0.17, -0.61, -0.156, s * 0.715),
            (-2.03, 0.138, -0.45, -0.08, s * 0.85),
        ],
        0.011,
    )
    k.ring(D, (s * 0.492, -3.24, -0.421), 0.082, 0.045, 0.247, "y", count=16)
    k.drum(E, (s * 0.492, -3.31, -0.421), 0.046, 0.016, "y", count=16)
    k.group = "Turbines"
    x = s * 0.48
    n = 40 if k.fine else 16
    k.lathe(
        M,
        (x, 0, -0.05),
        "y",
        [(2.61, 0.49), (3.14, 0.46), (3.46, 0.39), (3.46, 0.32), (2.61, 0.31)],
        n,
    )
    k.lathe(
        D,
        (x, 0, -0.05),
        "y",
        [(3.22, 0.358), (3.55, 0.379), (3.75, 0.333), (3.75, 0.293), (3.25, 0.218)],
        n,
    )
    k.drum(E, (x, 3.355, -0.05), 0.308, 0.05, "y", count=n)
    if k.fine:
        for i in range(24):
            a = i * tau / 24

            def point(y, r):
                return (x + r * cos(a), y, -0.05 + r * sin(a))

            k.beam(F, point(3.47, 0.376), point(3.736, 0.334), 0.039, 0.033, 0.003)
        for i in range(4):
            k.ring(
                E,
                (x, 3.5 + i * 0.056, -0.05),
                0.305,
                0.237 + i * 0.014,
                0.022,
                "y",
                count=32,
            )


def assemble(fine):
    k = Kit(fine)
    k.group = "Keel"
    k.shell(
        H,
        [
            (-4.137, 0.19, -0.78, -0.19),
            (-3.64, 0.39, -0.758, -0.185),
            (-3.45, 0.425, -0.72, -0.166),
            (-2.913, 0.862, -0.764, -0.095),
            (-2.76, 0.93, -0.77, -0.081),
            (-2.07, 1.11, -0.72, -0.018),
            (-1.38, 1.23, -0.69, 0.075),
            (-1.20, 1.358, -0.67, 0.102),
            (-0.34, 1.47, -0.61, 0.206),
            (0, 1.47, -0.65, 0.23),
            (2.37, 1.32, -0.56, 0.241),
            (3.31, 0.88, -0.376, 0.18),
        ],
        0.006,
    )
    k.shell(
        M,
        [
            (-4.08, 0.122, -0.768, -0.5),
            (-3.45, 0.28, -0.716, -0.49),
            (-2.76, 0.54, -0.87, -0.39),
            (-2.07, 0.69, -0.81, -0.36),
            (-1.37, 0.59, -0.66, -0.36),
        ],
    )
    k.shell(
        M,
        [
            (0, 0.41, -0.65, -0.31),
            (0.34, 0.672, -1.14, -0.25),
            (0.69, 0.716, -1.14, -0.24),
            (1.38, 0.71, -0.99, -0.27),
            (2.07, 0.654, -0.87, -0.31),
            (3.28, 0.39, -0.46, -0.251),
        ],
    )
    cockpit(k)
    k.group = "Spine"
    k.shell(
        A,
        [
            (-1.51, 0.501, -0.1, 0.522),
            (-1.38, 0.563, -0.11, 0.55),
            (-0.34, 0.828, -0.12, 0.72),
            (0, 0.89, -0.11, 0.776),
            (1.38, 0.916, -0.07, 0.75),
            (2.41, 0.72, -0.02, 0.723),
            (2.77, 0.59, 0.01, 0.52),
            (3.32, 0.31, 0.02, 0.194),
        ],
        0.008,
    )
    for s in SIDES:
        wing(k, s)
        machinery(k, s)
        for upper in (True, False):
            tail(k, s, upper)
        k.beam(
            M, (s * 0.504, -1.39, 0.146), (s * 0.934, 0.17, 0.28), 0.132, 0.168, 0.015
        )
        k.beam(
            A, (s * 0.934, 0.17, 0.28), (s * 0.786, 2.74, 0.285), 0.194, 0.234, 0.014
        )
        k.beam(
            M,
            (s * 0.339, -3.275, -0.144),
            (s * 0.922, -1.49, 0.042),
            0.117,
            0.079,
            0.009,
        )
        k.box(D, (s * 0.314, 1.83, 0.743), (0.289, 0.621, 0.027), 0.008)
        if fine:
            for i in range(11):
                k.box(
                    M,
                    (s * 0.314, 1.556 + i * 0.054, 0.761 - i * 0.0014),
                    (0.27, 0.031, 0.024),
                    0.004,
                )
    k.shell(
        M,
        [
            (-1.27, 0.146, 0.37, 0.57),
            (-0.14, 0.24, 0.49, 0.768),
            (0.3, 0.226, 0.51, 0.783),
            (1.14, 0.156, 0.52, 0.768),
            (2.43, 0.09, 0.48, 0.724),
        ],
        0.006,
    )
    return k


def worker(mode, out, device):
    import bpy
    from tools.studio import author, picture

    spec = library.specification(NAME)
    if mode == "build":
        author.make_source(spec, assemble, {H: 0.31, M: 0.34, A: 0.32}, finish)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
        for level in ("near", "far"):
            author.export_level(spec, level, out / (level + ".glb"))
    else:
        picture.ANGLES["hero"] = (16, -11, 4.9)
        for file, view, w, h in [
            ("plan", "top", 1280, 1280),
            ("review", "hero", 3840, 2160),
            ("catalog", "catalog", 490, 375),
            ("loadout", "loadout", 780, 1195),
        ]:
            picture.render(
                out / "near.glb", out / (file + ".png"), view, w, 24, device, h
            )


def main():
    import argparse
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="CPU")
    parser.add_argument("--only", choices=["build", "render"])
    args = parser.parse_args()
    spec = library.specification(NAME)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    for mode in [args.only] if args.only else ["build", "render"]:
        with tempfile.TemporaryDirectory(dir=out) as folder:
            tmp = Path(folder)
            if mode == "render":
                (tmp / "near.glb").write_bytes((out / "near.glb").read_bytes())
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
                    mode,
                    folder,
                    args.device,
                ],
                check=True,
            )
            if mode == "build":
                library.verify_pair(tmp, spec)
                scrub.clean(tmp / "source.blend")
            else:
                (tmp / "near.glb").unlink()
                for path in tmp.glob("*.png"):
                    scrub.clean(path)
            for path in tmp.iterdir():
                path.replace(out / path.name)


if __name__ == "__main__":
    if "--" in sys.argv:
        mode, path, device = sys.argv[-3:]
        worker(mode, Path(path), device)
    else:
        main()
