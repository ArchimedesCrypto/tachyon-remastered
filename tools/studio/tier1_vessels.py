"""Procedural studio hulls. Run python -m tools.studio.tier1_vessels [study ...]."""

import argparse
from math import pi, sin, cos
from pathlib import Path
import subprocess
import sys
import tempfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import library
from tools.studio.parts import Kit

H, M, A = "Titanium", "Ceramic", "Ochre"
D, L, G, E, S = "Ink", "Pearl", "Glass", "Drive", "Signal"
SIDES = (-1, 1)
# Hull, machinery, secondary enamel, running lights, glazing.
PAINT = {
    "mineral_mining_vessel": ("272c27", "555e54", "7c7b2c", "dae2a2", "4d5360"),
    "sistine_barge": ("282524", "c8b69f", "827060", "ffdc98", "50698c"),
    "independent_piranha": ("2b2b26", "5c5b5e", "69534b", "ded3e1", "765e97"),
    "hajod_barracuda": ("28292b", "4e4e4e", "3e4f65", "aacff3", "283f59"),
}


def finish(paints, name):
    from tools.studio import ocf_civilian_kit as yard
    from tools.studio.finishes import rgb, linear

    hull, panel, trim, light, glass = PAINT[name]
    coats = {
        H: (hull, "211f1b", 0.59, False, 1024),
        M: (panel, "483c32", 0.55, False, 1024),
        A: (trim, "39281d", 0.72, True, 1024),
    }
    yard.LIVERY[name] = coats, light, "73c7ff", "ff6929"
    yard.dress(paints, name)
    for mat, code in [(G, glass), (D, "090c10")]:
        paints[mat].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            *linear(rgb(code)),
            1,
        )


def nozzle(k, x, y, z, r):
    """Aft lip at studio y, with a stepped liner and buried ignition ring."""
    k.group = "Reaction bells"
    for mat, profile in [
        (M, [(-0.97, 0.88), (-0.46, 1), (-0.29, 0.92), (0, 0.99), (0, 0.84), (-0.97, 0.62)]),
        (D, [(-0.95, 0.7), (-0.05, 0.86), (-0.05, 0.79), (-0.95, 0.51)]),
    ]:
        k.lathe(mat, (x, y, z), "y", [(a * r, b * r) for a, b in profile], 48)
    k.drum(D, (x, y - 0.82 * r, z), 0.68 * r, 0.1 * r, "y", count=36)
    k.ring(E, (x, y - 0.75 * r, z), 0.42 * r, 0.34 * r, 0.1 * r, "y", count=36)
    if k.fine:
        for j in range(24):
            a = j * pi / 12
            k.beam(
                H,
                (x + 0.96 * r * cos(a), y - 0.48 * r, z + 0.96 * r * sin(a)),
                (x + 0.99 * r * cos(a), y - 0.03 * r, z + 0.99 * r * sin(a)),
                0.09 * r,
                0.055 * r,
            )
        for d in (0.18, 0.34, 0.5):
            k.ring(
                H, (x, y - d * r, z), (0.84 - 0.16 * d) * r, (0.8 - 0.16 * d) * r, 0.045 * r, "y", count=48
            )


def blade(k, mat, x, w, outline, bevel=0):
    """Vertical swept plate, specified by aft and height."""
    k.loft(mat, [[(x + s * w / 2, y, z) for y, z in outline] for s in SIDES], bevel)


def ribs(k, x, y, z, w, length, pitch, n, mat=M):
    if k.fine:
        k.box(D, (x, y, z), (w, length, 0.15 * pitch))
        for j in range(n):
            k.box(
                mat,
                (x, y + length * ((j + 0.5) / n - 0.5), z + 0.1 * pitch),
                (w * 0.93, length * 0.48 / n, 0.17 * pitch),
                pitch * 0.03,
            )


def build(name, out):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    rate = 0.037 if spec["bounds_m"][2] > 50 else 0.27
    author.make_source(
        spec, BUILDERS[name], {H: rate, M: rate * 1.1, A: rate * 1.25}, lambda paints: finish(paints, name)
    )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


def render(name, out, device):
    from tools.studio import picture

    picture.ANGLES["hero"] = (
        (18, -12, 9) if name in ("sistine_barge", "mineral_mining_vessel") else (14, -15, 9)
    )
    for file, view, w, h in [
        ("review", "hero", 3840, 2160),
        ("catalog", "catalog", 490, 375),
        ("loadout", "loadout", 780, 1195),
        ("plan", "top", 1280, 1280),
    ]:
        picture.render(out / "near.glb", out / (file + ".png"), view, w, 32, device, h)


def main():
    from tools.probe import blender_path
    from tools.studio import scrub

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    parser.add_argument("--device", default="CPU")
    parser.add_argument("--only", choices=("build", "render"))
    args = parser.parse_args()
    for name in args.names or BUILDERS:
        if name not in BUILDERS:
            parser.error("Unknown hull " + name)
        spec = library.specification(name)
        out = library.location(spec, library.BUNDLED)
        out.mkdir(parents=True, exist_ok=True)
        for action in [args.only] if args.only else ["build", "render"]:
            with tempfile.TemporaryDirectory(dir=out) as work:
                tmp = Path(work)
                if action == "render":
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
                        action,
                        name,
                        work,
                        args.device,
                    ],
                    check=True,
                )
                if action == "build":
                    stats = library.verify_pair(tmp, spec)
                    print(name, [v["triangles"] for v in stats.values()])
                    scrub.clean(tmp / "source.blend")
                else:
                    (tmp / "near.glb").unlink()
                    for path in tmp.glob("*.png"):
                        scrub.clean(path)
                for path in tmp.iterdir():
                    path.replace(out / path.name)


def piranha(fine):
    k = Kit(fine)
    k.group = "Interceptor keel"
    k.shell(
        H,
        [
            (-4.1375, 0.29, -0.72, -0.02),
            (-3.6, 0.43, -0.82, 0.16),
            (-3.24, 0.84, -0.86, 0.36),
            (-2.9, 0.93, -0.874, 0.423),
            (-1.5, 1.26, -0.72, 0.49),
            (-0.65, 1.1, -0.56, 0.47),
            (1.3, 1.09, -0.73, 0.56),
            (3.65, 0.54, -0.61, 0.4),
        ],
        0.025,
    )
    k.shell(
        M,
        [
            (-3.78, 0.29, -0.21, 0.09),
            (-3.14, 0.55, -0.15, 0.39),
            (-1.25, 0.62, 0.12, 0.52),
            (-0.6, 0.46, 0.2, 0.5),
        ],
        0.014,
    )
    k.shell(
        H,
        [
            (-1.96, 0.14, 0.31, 0.49),
            (-0.5, 0.51, 0.25, 0.55),
            (0.12, 0.54, 0.24, 0.57),
            (0.46, 0.53, 0.26, 0.69),
            (1.6, 0.55, 0.28, 0.74),
            (2.45, 0.3, 0.31, 0.58),
        ],
        0.018,
    )
    k.shell(
        G,
        [
            (-1.84, 0.14, 0.38, 0.5),
            (-0.52, 0.54, 0.37, 0.74),
            (0.07, 0.55, 0.42, 0.776),
            (0.47, 0.54, 0.39, 0.725),
        ],
        0,
    )
    k.shell(A, [(-0.05, 0.57, 0.4, 0.776), (0.04, 0.57, 0.4, 0.776)], 0.008)
    k.shell(
        H,
        [
            (-0.34, 0.38, -0.76, -0.37),
            (-0.14, 0.42, -1.142, -0.38),
            (1, 0.42, -1.142, -0.45),
            (2.8, 0.36, -0.8, -0.34),
        ],
        0.025,
    )
    ribs(k, 0, 1.13, 0.749, 0.55, 1, 0.13, 9)
    for s in SIDES:
        k.group = "Swept scythes"

        def foil(mat, outline, lo, hi):
            k.plate(mat, [(s * x, y) for x, y in outline], lo, hi, 0.012)

        foil(
            H,
            [
                (0.66, -2.44),
                (1.31, -1.93),
                (1.54, -0.65),
                (2.1, 0.36),
                (2.38, 0.72),
                (2.51, 3.19),
                (1, 3.24),
            ],
            -0.237,
            0.11,
        )
        foil(
            M,
            [(1, -2.18), (1.32, -1.91), (1.53, -0.65), (1.88, 0.11), (1.64, 3.238), (1, 3.18)],
            -0.377,
            0.282,
        )
        foil(A, [(1.5, -0.82), (1.79, 0.13), (1.59, 3.21), (1.43, 3.21)], 0.28, 0.295)
        foil(
            M,
            [
                (2.27, 0.61),
                (2.49, 0.04),
                (2.875, -0.04),
                (3.052, 2.14),
                (3.052, 3.16),
                (2.68, 2.59),
                (2.3, 2.9),
            ],
            -0.198,
            -0.007,
        )
        foil(A, [(2.74, 0.03), (2.875, -0.04), (3.052, 2.14), (3.052, 3.16), (2.88, 2.88)], -0.183, 0.003)
        k.box(S, (s * 2.82, 0.03, -0.085), (0.093, 0.068, 0.08))
        foil(H, [(1.49, 2.21), (1.79, 2.68), (1.794, 3.8), (1.54, 3.56)], -0.21, 0.06)
        k.group = "Forked tail"
        x = s * 0.69
        k.shell(
            H,
            [
                (-0.7, 0.23, -0.54, 0.32, x),
                (0.18, 0.51, -0.96, 0.58, x),
                (2.2, 0.55, -1.04, 0.67, x),
                (3.74, 0.47, -0.81, 0.48, x),
            ],
            0.023,
        )
        for t in SIDES:
            blade(
                k,
                M,
                x,
                0.19,
                [
                    (1.32, 0.39 * t),
                    (2.17, 0.72 * t),
                    (3.49, 1.389 * t),
                    (4.1375, 1.389 * t),
                    (3.63, 0.35 * t),
                ],
                0.014,
            )
            blade(
                k,
                A,
                x,
                0.21,
                [(2.94, 1.09 * t), (3.5, 1.389 * t), (3.9, 1.389 * t), (3.58, 1.09 * t)],
                0.006,
            )
        blade(
            k, H, x, 0.28, [(1.6, -0.73), (2.17, -1.04), (2.94, -1.38), (3.86, -1.38), (3.5, -0.48)], 0.015
        )
        nozzle(k, x, 4.1375, -0.17, 0.505)
        k.group = "Paired autocannons"
        for mat, y, r, length in [
            (M, -2.56, 0.121, 1.24),
            (D, -3.43, 0.087, 0.64),
            (A, -3.69, 0.114, 0.25),
        ]:
            k.drum(mat, (s * 0.3, y, -0.692), r, length, "y", count=24)
        k.ring(M, (s * 0.3, -3.94, -0.692), 0.11, 0.072, 0.32, "y", count=30)
        k.drum(D, (s * 0.3, -3.89, -0.692), 0.078, 0.08, "y")
        k.box(L, (s * 1.29, -0.31, 0.285), (0.18, 0.31, 0.016))
        if fine:
            for j in range(6):
                k.ring(H, (s * 0.3, -3.21 - 0.053 * j, -0.692), 0.103, 0.082, 0.024, "y")
            ribs(k, s * 1.29, 1.79, 0.285, 0.21, 1.29, 0.09, 13)
            ribs(k, s * 2.19, 1.65, 0.111, 0.36, 1.25, 0.09, 11)
            for i in range(3):
                k.box(L, (s * 2.72, 0.42 + i * 0.11, 0), (0.26, 0.046, 0.014), 0, s * 0.21)
            k.beam(M, (s * 0.43, -0.52, 0.68), (s * 0.1, -1.82, 0.49), 0.039, 0.048, 0.006)
            k.beam(M, (s * 0.1, -1.82, 0.46), (0, -1.83, 0.51), 0.035, 0.046)
            for j in range(5):
                k.box(A, (s * 0.69, 0.6 + 0.23 * j, 0.593 + 0.026 * j), (0.47, 0.17, 0.035), 0.009)
            k.digits("27", (s * 2.15, 2.7, 0.116), 0.23)
    return k


def tender(fine):
    k = Kit(fine)
    k.group = "Processor and bridge"
    k.shell(
        H,
        [
            (-92.4465, 6.2, -12.54, 4),
            (-81, 8.71, -12.54, 7.7),
            (-75, 11.3, -12.54, 8.6),
            (-66, 14.5, -12.54, 9.7),
            (-51, 16, -14, 12),
            (47, 17, -14.7, 12),
            (58, 14, -13, 9),
            (85, 5, -11, 8),
            (92.4465, 1, -9, 6),
        ],
        0.3,
    )
    k.shell(M, [(-75, 6.2, 4, 10), (-67, 9.6, 5, 19.43), (-53, 11.2, 6, 19.43), (-45, 10, 9, 16)], 0.25)
    k.shell(H, [(-70, 6.8, 12, 15.6), (-67, 10.8, 12, 18.5), (-59, 11, 12, 18.5)], 0.23)
    k.shell(G, [(-70.3, 6.8, 13.5, 15.3), (-67, 10.95, 13.5, 16.6), (-62, 11.14, 13.5, 16.6)])
    k.box(A, (0, -64, 19.28), (12, 6, 0.45), 0.12)
    k.box(D, (0, -92.42, -4), (7.8, 0.052, 9))
    for s in SIDES:
        k.box(A, (s * 4.57, -91.4, -4), (0.72, 2.06, 10), 0.11)
        k.box(L, (s * 4.56, -92.43, -2.3), (0.44, 0.03, 2.3))
    for j in range(7):
        k.box(M, (0, -92.44, -7.8 + j * 1.24), (7, 0.013, 0.51))
    k.group = "Ore conveyor"
    k.shell(H, [(-51, 12.7, -5, 21), (39, 12.7, -5, 21), (52, 12, -5, 17), (87, 9, 2, 16.169)], 0.17, 0.16)
    for j in range(6):
        y = -43.5 + 15 * j
        k.shell(M if j in (1, 4) else H, [(y + t, 12.8, 9, 23.12) for t in (-7.22, 7.22)], 0.24, 0.21)
        k.box(A, (0, y - 6.23, 23.22), (19, 1.26, 0.308), 0.09)
        ribs(k, 0, y, 23.23, 7, 9, 0.72, 10)
        if fine:
            for s in SIDES:
                for i in range(3):
                    k.box(M, (s * 6.94, y - 3.2 + i * 3.4, 23.15), (4.85, 3.05, 0.08), 0.03)
                k.beam(A, (s * 12.85, y - 6, 17), (s * 12.85, y + 6, 10), 0.92, 1.1, 0.09)
    for s in SIDES:
        k.group = "Ore bins"
        x = s * 16.9

        def bin_section(y, scale):
            return [
                (x + s * scale * u, y, -11 + scale * v)
                for u, v in [
                    (-6, 8.8),
                    (4, 8.8),
                    (8.3285, 5),
                    (8.3285, -5.5),
                    (3, -10.2),
                    (1.5, -12.374),
                    (-2, -12.374),
                    (-8, -6),
                    (-8, 5),
                ]
            ]

        k.loft(H, [bin_section(y, 0.948) for y in (-51.46, 38.53)], 0.12)
        for j in range(6):
            y = -43.96 + 15 * j
            k.loft(M if j % 3 == 1 else H, [bin_section(y + t, 0.99) for t in (-6.88, 6.88)], 0.27)
            for t in (-6.7, 6.7):
                k.loft(A, [bin_section(y + t + d, 1) for d in (-0.54, 0.54)], 0.1)
            k.box(M, (x, y, -1.7), (6, 11, 1.7), 0.31)
            ribs(k, x, y, -0.85, 4, 8, 0.65, 8)
            k.beam(M, (s * 11, y - 6, 13), (s * 19, y + 6, -2), 1.35, 1.56, 0.12)
            k.beam(A, (s * 11, y + 6, 13), (s * 19, y - 6, -2), 1.08, 1.26, 0.12)
            if fine:
                k.box(D, (s * 25.15, y, -11), (0.12, 10, 6))
                for i in range(9):
                    k.box(M, (s * 25.2, y - 4.4 + 1.1 * i, -11), (0.05, 0.45, 5.7))
                for i in range(4):
                    k.box(L, (s * 19.3, y - 4 + i * 1.28, -0.76), (0.48, 0.7, 0.2))
        k.group = "Reduction gear"
        k.shell(
            H,
            [
                (-55, 4.1, -12, 7, s * 12.7),
                (39, 4.1, -12, 7, s * 12.7),
                (43, 7, -18.3, 8, s * 12),
                (51, 7, -18.3, 8, s * 12),
                (58, 5, -12, 6, s * 11),
            ],
            0.25,
        )
        k.shell(M, [(51, 8.25, -13, 9, s * 8.6), (86, 8.44, -13, 9, s * 8.6)], 0.19)
        # Aft fairing terminates above each bell, leaving its throat clear.
        k.shell(H, [(53, 6, 6, 12, s * 9), (91.94, 7.9, 5.6, 8, s * 9)], 0.14)
        nozzle(k, s * 8.6, 92.4465, -2, 7.56)
        k.shell(
            M,
            [
                (-84, 1.15, 1.1, 6.1, s * 6.36),
                (-80, 1.61, 1.2, 6.23, s * 6.36),
                (-68, 2.08, 2, 7.23, s * 7),
            ],
            0.19,
        )
        k.box(S, (s * 7, -82, 6.3), (1.1, 2, 0.55), 0.07)
        if fine:
            for j in range(8):
                k.box(A if j % 4 == 0 else H, (s * 15, 56 + j * 4, 6.6), (3.5, 2.8, 3.2), 0.25)
                k.box(L, (s * (0.55 + j * 0.75), -70.36, 14.24), (0.45, 0.15, 0.58))
            for j in range(7):
                k.box(A, (s * 7.6, -80 + j * 2, 6.1), (1.8, 1.27, 1.5), 0.17)
            for j in range(3):
                k.drum(M, (s * (11.5 + j * 0.63), -6, 6), 0.34, 90, "y", count=16)
    k.box(L, (0, -70.32, 14.4), (2, 0.11, 0.62))
    k.digits("4192", (0, -64, 19.52), 3.3)
    ribs(k, 0, 69, 16.6, 8, 25, 1.1, 20)
    return k


def barge(fine):
    k = Kit(fine)
    k.group = "Processional deck"
    k.shell(
        H,
        [
            (-99.346, 23, -35, -20),
            (-81, 27, -41.236, -18),
            (87, 26, -41.236, -21.236),
            (100.65, 21, -41.236, -23),
        ],
        0.49,
        0.15,
    )
    k.box(A, (0, 5, -25.5), (112, 172, 11.47), 0.44)
    k.box(A, (0, 98.26875, -25.5), (76, 15.1375, 11.47), 0.29)
    k.box(M, (0, 5, -18.2), (105, 152, 2.896), 0.31)
    for s in SIDES:
        k.group = "Processional pontoons"
        x = 55 * s
        bow = -105.8375 if s < 0 else -99.346
        k.shell(
            H,
            [
                (bow, 15, -39, -25, x),
                (-85, 15, -41.236, -21.236, x),
                (91, 15, -41.236, -21.236, x),
                (95, 14, -40, -23, x),
            ],
            0.4,
            0.19,
        )
        for y in (-56, -19, 0, 19, 56, 74):
            k.shell(A, [(y + t, 16.6865, -42.927, -19.55, x) for t in (-3.55, 3.55)], 0.35, 0.2)
            k.box(M, (x, y, -19.4), (18, 5, 0.78), 0.16)
        k.box(H, (s * 47, 88, -31), (18, 14, 19.6), 0.4)
        nozzle(k, 47 * s, 105.8375, -31, 9.6)
        nozzle(k, 62 * s, 100.72, -31, 6.9)
        k.group = "Promenades"
        k.box(H, (s * 49, -35, -20), (12, 96, 5), 0.36)
        k.box(A, (s * 49, -22, -17.5), (13, 122, 6.3), 0.58)
        k.box(M, (s * 49, -25, -14.1), (11, 109, 1.78), 0.18)
        k.box(G, (s * 49, -80, -16.1), (11.6, 7, 2.5), 0.21)
        k.box(S, (s * 66, bow + 2, -25), (1.5, 2, 1))
        if fine:
            for j in range(12):
                y = -78 + j * 14.5
                k.box(H, (s * 63, y, -20.95), (9, 12, 0.7), 0.2)
                ribs(k, s * 63, y, -20.54, 7, 10, 1.6, 9, A)
                for i in range(4):
                    k.box(L, (s * 69.97, y - 4 + 2.6 * i, -28), (0.24, 1.65, 0.69))
            for j in range(14):
                k.box(A, (s * 49, -74 + j * 7.6, -13.03), (10, 6.2, 0.36), 0.1)
    k.box(H, (-56, -90, -23), (18, 13, 6), 0.6)
    k.box(M, (-56, -90, -18.45), (20, 14, 5.52), 0.34)
    k.box(A, (44, -29, -12), (10, 34, 9.544), 0.44)
    k.group = "Nave"
    k.box(A, (7, 8, -12), (63, 145, 9), 0.68)
    k.box(M, (7, 8, 6), (58, 141, 27), 0.31)
    for z, w, d in [(-7, 61, 3), (-3, 59, 1.5), (13, 59, 1.4), (18, 61, 2.2), (20, 62, 1.3)]:
        k.box(A, (7, 8, z), (w, 144, d), 0.18)

    def vault(mat, y, length, r, base):
        k.loft(
            mat,
            [
                [
                    (7 + 28 * cos(i * pi / 16), y + t * length / 2, base + r * sin(i * pi / 16))
                    for i in range(17)
                ]
                for t in SIDES
            ],
        )

    vault(A, 8, 143, 10.1, 20)
    for y in (-10, 46):
        k.group = "Transept lanterns"
        k.box(M, (7, y, 27), (56, 26, 9), 0.4)
        k.box(A, (7, y, 31.4), (60, 28, 2), 0.17)
        k.box(G, (7, y, 34), (55, 25, 4))
        k.box(M, (7, y, 36.4), (58, 27, 1.38), 0.12)
        vault(M, y, 26, 6.3, 36.627)
        for i in range(-3, 4):
            k.box(A, (7 + i * 8.8, y, 33.86), (1.4, 26, 4.2), 0.09)
        if fine:
            for j in range(-2, 3):
                vault(A, y + j * 5.7, 0.74, 5.95, 36.977)
    k.group = "Arcades and rose window"
    for s in SIDES:
        for j in range(14):
            y = -57 + 10 * j
            x = 7 + s * 29
            k.box(A, (x, y, 5), (2, 2, 22), 0.19)
            k.box(G, (x, y + 5, 4), (1, 5.6, 13))
            if fine:
                for z in (-2, 11):
                    k.box(M, (x + s * 0.76, y, z), (2.6, 3.4, 1.8), 0.16)
                for t in (-1, 0, 1):
                    k.box(L, (x + s * 0.53, y + 5 + t * 1.54, 4), (0.13, 0.55, 10))
                k.drum(M, (x + s * 0.92, y, 5), 1, 14, count=16)
                for i in range(8):
                    a = i * pi / 8
                    b = (i + 1) * pi / 8
                    k.beam(
                        A,
                        (x + s * 0.86, y + 5 + 3.75 * cos(a), 8 + 4 * sin(a)),
                        (x + s * 0.86, y + 5 + 3.75 * cos(b), 8 + 4 * sin(b)),
                        0.72,
                        0.72,
                    )
    for j in range(15):
        y = -62 + j * 10
        vault(M, y, 0.86, 10.72, 20)
    k.drum(G, (7, -62.94, 7), 8, 1.6, "y", count=48)
    k.ring(A, (7, -64, 7), 8.54, 7.46, 2, "y", count=48)
    k.drum(L, (7, -64, 7), 1.35, 1.55, "y")
    for j in range(12):
        a = j * pi / 6
        k.beam(M, (7, -64, 7), (7 + 7.8 * cos(a), -64, 7 + 7.8 * sin(a)), 0.5, 0.55)
    if fine:
        for j in range(6):
            for s in SIDES:
                k.box(A, (7 + s * (10 + j * 3), -63.1, 5), (1.18, 2.5, 21), 0.13)
        for s in SIDES:
            k.box(A, (s * 14, -85, -18), (2, 25, 3), 0.29)
    return k


def raider(fine):
    k = Kit(fine)
    k.group = "Lance"
    k.shell(
        H,
        [
            (-8.96, 0.17, -0.56, 0.26),
            (-7.885, 0.73, -1.44, 0.649),
            (-6.3, 1.24, -1.81, 1.092),
            (-4.73, 1.46, -1.84, 1.66),
            (-1, 1.64, -1.56, 2.11),
            (2, 1.69, -1.34, 1.93),
            (6.3, 1.32, -1.45, 1.42),
            (7.118, 0.41, -1.2, 0.87),
        ],
        0.046,
    )
    k.shell(
        H,
        [
            (-8.75, 0.25, -2.4, -0.13),
            (-7.87, 0.47, -3.04, -0.81),
            (-6.4, 0.58, -3.449, -1),
            (-4.45, 0.61, -3.449, -0.94),
            (-3.96, 0.45, -1.74, -0.96),
        ],
        0.036,
    )
    k.shell(
        A,
        [
            (-8.89, 0.16, -0.12, 0.32),
            (-7.75, 0.56, 0.06, 0.7),
            (-5.42, 0.82, 0.29, 1.25),
            (-3.21, 0.95, 0.73, 1.71),
        ],
        0.027,
    )
    k.shell(
        G,
        [
            (-5.48, 0.3, 1.12, 1.46),
            (-4.31, 0.72, 1.12, 1.79),
            (-2.36, 0.9, 1.31, 1.96),
            (-1.6, 0.81, 1.47, 1.98),
        ],
        0.024,
    )
    k.shell(M, [(-2.43, 0.936, 1.32, 1.966), (-2.29, 0.936, 1.32, 1.977)], 0.013)
    k.shell(M, [(-1.84, 0.85, 1.48, 1.994), (-0.1, 0.9, 1.59, 2.127), (3, 0.61, 1.21, 1.82)], 0.025)
    for s in SIDES:
        k.group = "Scapular armour"
        k.shell(
            H,
            [
                (-5.56, 0.2, -1.53, 0.26, s * 1.78),
                (-4.6, 0.26, -1.79, 0.42, s * 1.72),
                (-3.1, 0.73, -1.84, 0.55, s * 1.76),
                (0, 1.22, -1.95, 1.13, s * 2.2),
                (2, 1.26, -2.06, 1.77, s * 2.45),
                (6.65, 1.33, -2.24, 2.11, s * 2.33),
                (7.54, 0.59, -1.36, 1.13, s * 2.42),
            ],
            0.035,
        )
        k.shell(
            H,
            [
                (-0.58, 0.44, -1.33, 0.37, s * 3.29),
                (1, 0.85, -1.68, 0.44, s * 3.05),
                (3, 1.39, -1.832, 0.452, s * 3.046),
                (6.73, 1.29, -1.837, 0.452, s * 3.146),
            ],
            0.032,
            0.19,
        )
        k.shell(
            M,
            [
                (1.41, 0.16, -1.42, 0.05, s * 3.87),
                (3.14, 0.29, -1.65, 0.34, s * 4.11),
                (6.31, 0.31, -1.65, 0.34, s * 4.11),
            ],
            0.018,
        )
        k.shell(
            H,
            [
                (2.35, 1.07, -1.86, 1.39, s * 1.7),
                (6.61, 1.42, -2.14, 1.91, s * 1.7),
                (8.14, 0.87, -2, 1.9, s * 1.66),
            ],
            0.042,
        )
        nozzle(k, s * 1.73, 8.96, -0.1, 0.91)
        k.shell(
            A,
            [
                (-2.56, 0.12, -1.33, -0.37, s * 2.87),
                (0.5, 0.44, -1.47, 0.34, s * 2.82),
                (3, 0.37, -1.65, 0.47, s * 2.88),
            ],
            0.027,
        )
        k.group = "Split rudders"
        blade(
            k,
            H,
            1.49 * s,
            1.19,
            [(-1.29, 1.5), (0.8, 2.49), (4.72, 3.652), (6.7, 3.652), (7.76, 1.67), (5, 0.21), (0.05, 0.37)],
            0.028,
        )
        blade(k, M, 1.49 * s, 1.23, [(1.2, 2.53), (4.76, 3.6), (5.9, 3.6), (4.79, 3.04)], 0.023)
        blade(k, A, 1.49 * s, 1.26, [(4.76, 3.03), (6.45, 3.48), (7.25, 1.94), (6.78, 1.84)], 0.016)
        blade(
            k,
            H,
            1.54 * s,
            1.25,
            [(-0.63, -1.25), (-0.3, -3.652), (0.4, -3.652), (5.1, -2.62), (7.61, -1.99), (5.87, -0.61)],
            0.036,
        )
        blade(k, A, 1.54 * s, 1.3, [(-0.17, -3.53), (0.38, -3.53), (3.99, -2.71), (0.13, -2.94)], 0.012)
        k.group = "Mandible rails"
        k.shell(
            H,
            [
                (-7.94, 0.12, -1.65, -0.78, s * 0.602),
                (-7.54, 0.2, -1.76, -0.64, s * 0.84),
                (-6.31, 0.31, -1.78, 0.17, s * 1.19),
                (-4.7, 0.42, -1.81, 0.48, s * 1.5),
                (-2.4, 0.47, -1.59, 0.85, s * 1.73),
            ],
            0.034,
        )
        k.shell(
            M,
            [
                (-6.22, 0.13, -0.65, 0.06, s * 1.32),
                (-4.57, 0.23, -0.46, 0.69, s * 1.58),
                (-2.32, 0.34, -0.57, 1.11, s * 1.67),
            ],
            0.018,
        )
        k.ring(M, (s * 0.602, -7.96, -1.24), 0.156, 0.103, 0.48, "y", count=30)
        k.drum(D, (s * 0.602, -7.91, -1.24), 0.12, 0.1, "y")
        k.box(S, (s * 4.21, 3.29, 0.345), (0.116, 0.43, 0.07))
        k.box(L, (s * 3.56, 2.91, 0.442), (0.13, 0.77, 0.026))
        if fine:
            ribs(k, 3.5 * s, 5, 0.45, 0.67, 2.18, 0.18, 14)
            ribs(k, 1.51 * s, 5.71, 3.593, 0.6, 1.6, 0.19, 10)
            for i in range(7):
                y = 1.22 + i * 0.57
                k.beam(M, (s * 2.09, y, 1.37), (s * 2.1, y + 0.56, 1.87 + 0.17 * i), 0.14, 0.18, 0.017)
                k.box(A, (s * 2.88, y, 1.34 + i * 0.037), (0.46, 0.29, 0.16), 0.024)
            for i in range(3):
                k.box(L, (s * 4.11, 5.32 + 0.18 * i, 0.357), (0.36, 0.07, 0.026))
            for i in range(6):
                k.drum(M, (s * 0.43, -5.31 - i * 0.31, -3.23), 0.16, 0.12, "y", count=16)
            k.beam(M, (s * 0.6, -4.24, 1.62), (s * 0.78, -2.32, 1.81), 0.081, 0.08, 0.009)
            k.beam(A, (s * 0.56, -7.97, -1.71), (s * 0.59, -5, -2.84), 0.11, 0.13, 0.017)
    ribs(k, 0, 0.55, 2.023, 0.76, 1.7, 0.18, 11)
    return k


BUILDERS = {
    "hajod_barracuda": raider,
    "sistine_barge": barge,
    "mineral_mining_vessel": tender,
    "independent_piranha": piranha,
}

if __name__ == "__main__":
    if "bpy" in sys.modules:
        action, name, folder, device = sys.argv[sys.argv.index("--") + 1 :]
        if action == "build":
            build(name, Path(folder))
        else:
            render(name, Path(folder), device)
    else:
        main()
