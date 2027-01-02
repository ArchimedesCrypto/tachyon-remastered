"""Procedural field studies. Run with python -m tools.studio.sector_rocks_and_junk
stock|build|sheet [study ...]. The sculpt step uses OpenCV, SciPy, scikit-image
and fast-simplification in host Python. Blender receives original meshes only.
"""

from math import cos, sin, tau
from pathlib import Path
import subprocess
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as stage, scrub  # noqa: E402
from tools.studio.pak_utility_drones import assembly  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

PRIVATE = stage.PRIVATE
CITY = "asteroid_city_tunnel"
BELT = "asteroid_belt_cluster"
TARGETS = {
    BELT: "ROIDBELT.PAK",
    **{f"asteroid_crystal_{i}": f"CROID{i}.PAK" for i in (7, 8)},
    **{f"asteroid_gravity_{i}": f"MPGROID{i}.PAK" for i in (1, 2, 3)},
    CITY: "BGROID.OCF",
    **{f"space_junk_{i:02}": f"JNK{i:02}.PAK" for i in (3, 4, 5, 7, 8, 9, 10)},
}


def reference(entries, name, textured=False):
    filename = TARGETS[name]
    if name == CITY:
        return probe.assemble(entries, filename, textured)
    if textured and filename.startswith("MPG"):
        entries = dict(entries)
        entries[filename.replace(".PAK", ".PAL")] = entries["CRYSTALS.PAL"]
    return assembly(entries, filename, textured)


def outline_field(ref, size):
    """Intersect signed distances to projected silhouettes on a cubic grid."""
    import cv2

    step = np.ptp(ref, axis=(0, 1)).max() / (size - 10)
    origin = (ref.min((0, 1)) + ref.max((0, 1))) / 2
    coordinates = np.linspace(-0.5, 0.5, size) * (size - 1)
    grid = np.meshgrid(*([coordinates] * 3), indexing="ij", sparse=True)
    field = np.full((size,) * 3, 100.0, np.float32)
    directions = list(probe.VIEWS.values()) + [
        (1, 0, 1),
        (-1, 0, 1),
        (0, 1, 1),
        (0, -1, 1),
        (1, 1, 0),
        (1, -1, 0),
        (-1, 1, 1),
        (1, -1, 1),
    ]
    for direction in directions:
        camera = probe.frame(ref, direction)
        basis, center, span = camera
        mask = probe.mask(ref, camera, 768)
        distance = cv2.distanceTransform(mask, 2, 5) - cv2.distanceTransform(
            1 - mask, 2, 5
        )
        px = 768 * step / span
        u, v = [
            sum(q * g for q, g in zip(axis, grid)) * px
            + axis @ (origin - center) * 768 / span
            for axis in basis[:2]
        ]
        sample = cv2.remap(
            distance,
            (384 + u).astype("f").reshape(size, -1),
            (216 - v).astype("f").reshape(size, -1),
            cv2.INTER_LINEAR,
            borderValue=-100,
        )
        np.minimum(field, sample.reshape(field.shape) / px, out=field)
    return field, grid, step, origin


def prepare(name):
    """Carve a noisy volume with projected outlines. No source topology or UV
    information enters the field. Cache only the two new isosurfaces locally.
    """
    if name == BELT or (name.startswith("space") and name != "space_junk_09"):
        return
    import fast_simplification
    from scipy.ndimage import gaussian_filter, zoom
    from skimage.measure import marching_cubes

    with probe.retail() as entries:
        parts = reference(entries, name)
    if name == CITY:
        parts = {k: v for k, v in parts.items() if "BUILDING" not in k}
    ref = probe.triangles(parts)
    size = 112
    field, grid, step, origin = outline_field(ref, size)
    rng = np.random.default_rng(280 + list(TARGETS).index(name))
    wreck = name == "space_junk_09"
    field = gaussian_filter(field, 0.63 if wreck else 1.15)
    if not wreck:
        # Fracture ridges at three scales, with a finer cleavage on the blue fan.
        for count, amount in [(11, 0.95), (26, 0.52), (57, 0.3)]:
            noise = zoom(rng.standard_normal((count,) * 3), size / count, order=1)
            field += (0.48 - abs(noise)) * amount * (0.43 if name.endswith("_8") else 1)
    if name == CITY:
        x, y, z = [q * step + c for q, c in zip(grid, origin)]
        for radius, r in [
            (55, np.hypot(x + 95, y + 108)),
            (48, np.hypot(z - 90, y + 108)),
        ]:
            field = np.minimum(field, (r - radius) / step)
    points, faces, *_ = marching_cubes(field, -0.18, allow_degenerate=False)
    data = {}
    for level, limit in [
        ("near", 22000 if not wreck else 4800),
        ("far", 4200 if name == CITY or wreck else 6500),
    ]:
        v, f = fast_simplification.simplify(
            points.copy(), faces.copy(), target_count=limit
        )
        data[level] = (v - (size - 1) / 2) * step + origin
        # A collapsed thin spur can leave coincident triangles.
        _, unique = np.unique(np.sort(f, axis=1), axis=0, return_index=True)
        data[level + "_faces"] = f[np.sort(unique)]
    np.savez(PRIVATE / (name + ".npz"), **data)


def crystals(kit, points, blue):
    from random import Random
    from tools.studio.rubble import splinter, unit

    span = np.ptp(points, axis=0).max()
    center = points.mean(axis=0)
    # Fans of blue beryl growing out of a discontinuous fault.
    for i in range(22 if blue else 12):
        rng = Random(473 + i)
        a = tau * i / 12
        d = np.array([cos(a), sin(a) * 0.37 + 0.22 * cos(3 * a), sin(a)])
        p = points[np.argmax((points - center) @ d)]
        for j in range(15 if kit.fine else 3):
            r = span * rng.uniform(0.005, 0.017)
            q = p + np.array([rng.uniform(-1, 1) for _ in range(3)]) * span * 0.007
            normal = unit(d + np.array([rng.uniform(-0.65, 0.65) for _ in range(3)]))
            splinter(
                kit,
                rng,
                "Ceramic" if j % 3 else "Lagoon",
                q,
                normal,
                r,
                0.67 * r,
                r * 2.3,
                rng.random() * tau,
            )


def belt(kit):
    # Thin strata are edge-on in both axial views. Break each sheet into
    # chipped plates with a shallow irregular relief and a closed underside.
    layers = [
        (0, 0, -24.74, 2.32, 65),
        (-0.77, -1.66, -19.803, 4, 5),
        (-0.77, -1.66, -14.74, 4, 45),
        (-1.58, -5.59, -9.832, 8, 25),
        (-2.61, -5.59, -4.74, 8, 60),
        (-3.56, -9.49, 0.309, 12, 50),
        (-4.43, -9.49, 5.26, 12, 5),
        (-5.41, -13.82, 10.11, 16, 60),
        (-6.44, -13.82, 15.26, 16, 20),
        (-7.48, -17.55, 20.591, 20, 45),
        (-8.18, -17.55, 25.26, 20, 65),
    ]
    for i, (x, y, z, w, angle) in enumerate(layers):
        kit.group = f"Drift {i + 1}"
        a = angle * tau / 360
        rng = np.random.default_rng(i)
        n = 14 if kit.fine else 6
        net = np.indices((n + 1, n + 1)).transpose(1, 2, 0).astype(float)
        net[1:-1, 1:-1] += rng.uniform(-0.27, 0.27, (n - 1, n - 1, 2))
        for j in range(n):
            for k in range(n):
                cell = np.array(
                    [net[j, k], net[j + 1, k], net[j + 1, k + 1], net[j, k + 1]]
                )
                outline = []
                for u, v in (cell * 0.987 + cell.mean(0) * 0.013) / n - 0.5:
                    edge = max(abs(u), abs(v))
                    wear = 0.075 * sin(21 * u + 19 * v + i) ** 2 * (edge * 2) ** 5
                    u *= 1 - wear
                    v *= 1 - wear
                    outline.append(
                        (
                            x + w * (u * cos(a) - v * sin(a)),
                            y + w * (v * cos(a) + u * sin(a)),
                        )
                    )
                kit.plate(
                    "Titanium", outline, z - 0.00016, z + rng.uniform(0.0001, 0.00035)
                )


def build(name, fine, scale):
    kit = Kit(fine)
    if name == BELT:
        belt(kit)
    elif name.startswith("space") and name != "space_junk_09":
        junk(kit, int(name[-2:]))
    else:
        level = "near" if fine else "far"
        with np.load(PRIVATE / (name + ".npz")) as surface:
            points = surface[level]
            kit.group = "Breccia" if name.startswith("asteroid") else "Smashed hull"
            kit.raw(
                "Ink" if name.startswith("space") else "Titanium",
                points,
                surface[level + "_faces"],
            )
        if "crystal" in name:
            crystals(kit, points, name.endswith("_8"))
        elif name == CITY:
            foundry(kit)
        elif name.startswith("space"):
            hulk(kit)
    for body in kit.bodies.values():
        body.points = [(x / scale, -z / scale, y / scale) for x, y, z in body.points]
    return kit


def mineral_maps(name, mat):
    """Bake directional relief into grain for the flight renderer. The same
    fault mask controls the color, gloss and metallic flecks of exposed ore.
    """
    import bpy
    from tools.studio.finishes import texture

    n = 1024
    y, x = np.mgrid[:n, :n] * tau / n
    rng = np.random.default_rng(392 + list(TARGETS).index(name))
    fault = np.sin(3 * x + 2 * y) + 0.64 * np.cos(4 * y - 2 * x)
    for i in range(3, 9):
        a, b = rng.integers(1, 2**i, 2)
        fault += 2 ** (-0.72 * (i - 2)) * np.cos(a * x - b * y + 4 * fault)
    ore = np.exp(-abs(fault) * 18)
    grain = np.zeros_like(fault)
    if name == BELT:
        # A scatter of eroded stones with varied cleavage, on a wrapping tile.
        for i in range(1250):
            u, v = rng.integers(n, size=2)
            r = 5 + 65 * rng.random() ** 4
            t = np.arange(-int(r), int(r) + 1)
            d, e = t[:, None] / r, t[None, :] / r
            idx = np.ix_((u + t) % n, (v + t) % n)
            height = 1 - (d**2 + e**2) + 0.11 * fault[idx]
            height -= 0.53 * abs(d + rng.uniform(-1, 1) * e)
            grain[idx] = np.maximum(grain[idx], r * height)
    else:
        grain = abs(fault) * 1.65
    dy, dx = [np.roll(grain, 1, axis) - np.roll(grain, -1, axis) for axis in (0, 1)]
    light = np.clip(0.82 + 0.27 * (dy - dx), 0.19, 1.62)
    if name == BELT:
        light *= np.clip(grain * 0.15, 0.16, 1.14)
    tree = mat.node_tree
    for node in tree.nodes:
        if node.type != "TEX_IMAGE":
            continue
        image = node.image
        data = np.empty(n * n * 4, dtype="f")
        image.pixels.foreach_get(data)
        values = data.reshape(n, n, 4)[:, :, :3]
        color = image.name.endswith("grain")
        if color:
            values *= light[:, :, None]
            if "crystal" in name:
                values += ore[:, :, None] * [0.19, 0.49, 0.68]
        elif "crystal" in name:
            values[:, :, 1] *= 1 - 0.78 * ore
            values[:, :, 2] += 0.38 * ore
        else:
            values[:, :, 1] -= 0.14 * ore
        label = image.name
        bpy.data.images.remove(image)
        node.image = texture(label, values, color=color)


def scorch(name, paints):
    """Broad smoke blooms, flaking oxide front and impact speckle."""
    import bpy
    from tools.studio.finishes import texture

    rng = np.random.default_rng(720 + list(TARGETS).index(name))
    for key in ["Titanium", "Ceramic", "Brass", "Ochre"]:
        tree = paints[key].node_tree
        node = tree.nodes["Principled BSDF"].inputs["Base Color"].links[0].from_node
        image = node.image
        n = image.size[0]
        y, x = np.mgrid[:n, :n] * tau / n
        field = np.zeros_like(x)
        for i in range(8):
            a, b = rng.integers(1, 4 << i, 2)
            field += (
                0.78**i
                * np.sin(x * a + field + 6 * rng.random())
                * np.cos(y * b + 0.6 * field)
            )
        grit = rng.standard_normal(field.shape)
        ash = np.clip(0.74 * field + 0.13 * grit, 0, 0.84)
        rust = np.clip(-2.4 * field + 0.47 * grit - 1.49, 0, 0.89)
        data = np.empty(n * n * 4, dtype="f")
        image.pixels.foreach_get(data)
        color = data.reshape(n, n, 4)[:, :, :3]
        color *= 1 - ash[:, :, None]
        color *= 1 - rust[:, :, None]
        color += rust[:, :, None] * [0.39, 0.185, 0.09]
        label = image.name
        bpy.data.images.remove(image)
        node.image = texture(label, color)


def dress(name, paints):
    from tools.studio import rubble, space_junk

    if name.startswith("space"):
        space_junk.dress(paints)
        return scorch(name, paints)
    blue = name.endswith("_8")
    palette = {
        "Titanium": (
            "75a5cc" if blue else "886247" if name != BELT else "645952",
            0.32 if blue else 0.87,
            0.18 if blue else 0.07,
        )
    }
    if "crystal" in name:
        palette.update(Ceramic=("b9edff", 0.19, 0.23), Lagoon=("3576b1", 0.26, 0.35))
    if name == CITY:
        palette.update(
            Ink=("343839", 0.55, 0.65),
            Brass=("927457", 0.54, 0.75),
            Ochre=("cf852f", 0.48, 0.41),
        )
    rubble.patina(
        paints, palette, 928 + list(TARGETS).index(name), ice="crystal" in name
    )
    mineral_maps(name, paints["Titanium"])


def foundry(k):
    # A cross-bore freight station, armored at each approach.
    k.group = "Dock mouths"
    for axis, ports in [("z", (-556, 621)), ("x", (-505, 437))]:
        for pos in ports:
            sign = np.sign(pos)
            for offset, r, length, m in [
                (-92, 71, 190, "Ink"),
                (-10, 78, 24, "Brass"),
                (1, 70, 8, "Ochre"),
                (7, 63, 6, "Ink"),
                (11, 58, 3, "Drive"),
            ]:
                u = pos + sign * offset
                c = (u, -108, 90) if axis == "x" else (-95, -108, u)
                k.ring(m, c, r, 47, length, axis, count=32)
            for j in range(12):
                a = tau * j / 12
                b = -108 + 70 * sin(a)
                c = (
                    (pos, b, 90 + 70 * cos(a))
                    if axis == "x"
                    else (-95 + 70 * cos(a), b, pos)
                )
                k.box("Brass", c, (17, 15, 17), 1)
    k.group = "Headframes"
    for x, z, top, w in [
        (188, -273, 610, 67),
        (-270, -273, 555, 26),
        (-65, -273, 530, 17),
        (90, -273, 530, 17),
        (102, 296, 484, 52),
    ]:
        k.loft(
            "Ink",
            [
                [
                    (x + s * w * f, y, z + t * w * f)
                    for s, t in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
                for y, f in [(90, 1.2), (top - 90, 0.56), (top, 0.47)]
            ],
        )
        for y in range(215, top, 48):
            r = w * (1.2 - 0.74 * (y - 90) / (top - 90))
            k.box("Brass", (x, y, z), (2 * r, 15, 2 * r), 2)
            if w > 35:
                k.box("Drive", (x, y + 10, z + r * 0.96), (r * 1.45, 4, 4))
        k.box("Ochre", (x, top, z), (w, 19, w), 2)
        k.box("Signal", (x, top + 12, z), (9, 8, 9))
    for y in (504, 548):
        k.box("Brass", (-40, y, -273), (466, 16, 39), 2)
    k.box("Ink", (-40, 526, -273), (466, 32, 29))
    for i in range(17):
        x = -273 + i * 27
        k.beam(
            "Ochre" if i % 4 == 0 else "Brass",
            (x, 504, -251),
            (x + 26, 548, -251),
            5,
            6,
        )
    k.beam("Ink", (185, 395, -269), (103, 309, 296), 52, 44)
    for i in range(12):
        k.box("Ochre", (185 - 7 * i, 411 - 7 * i, -265 + 47 * i), (66, 19, 12))
    if k.fine:
        for i in range(4):
            k.ring("Brass", (190, 365 + i * 62, -218), 25, 16, 26, count=24)
            k.drum("Ink", (190, 365 + i * 62, -206), 15, 8)
        for i in range(40):
            k.box("Drive", (-255 + 11 * i, 528, -255), (6, 4, 5))


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (2560, 7 * 404), "#081322")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=21)
    for i, name in enumerate(TARGETS):
        x, y = (i // 7) * 1280, (i % 7) * 404
        spec = library.specification(name)
        for j, path in enumerate(
            [
                PRIVATE / f"{name}_stock.png",
                library.location(spec, library.BUNDLED) / "review.png",
            ]
        ):
            label = (
                spec["reference"] + "   /   retail"
                if not j
                else spec["label"] + "   /   4K"
            )
            draw.text((x + 640 * j + 14, y + 10), label, font=font, fill="#b5dbee")
            with Image.open(path) as im:
                board.paste(
                    im.resize((640, 360), Image.Resampling.LANCZOS),
                    (x + 640 * j, y + 44),
                )
    board.save(PRIVATE / "wave29c_special_rocks_junk_compare.png")


def clad(k, quad, rows, cols, depth, seed=0):
    """Rivet courses, stripped paint, vents and missing panels on a ruled surface."""
    a, b, c, d = np.array(quad, float)
    normal = np.cross(b - a, d - a)
    normal *= depth / np.linalg.norm(normal)

    def panel(mat, i, j, u, v, w, h, z, t):
        rings = []
        for rise in (z, z + t):
            ring = []
            for x, y in [(u, v), (u + w, v), (u + w, v + h), (u, v + h)]:
                s, r = (j + x) / cols, (i + y) / rows
                ring.append(
                    ((1 - s) * a + s * b) * (1 - r)
                    + ((1 - s) * d + s * c) * r
                    + rise * normal
                )
            rings.append(ring)
        k.loft(mat, rings)

    for i in range(rows):
        for j in range(cols):
            q = (seed + 7 * i + 13 * j) % 17
            paint = (
                "Brass" if q in (2, 7) else "Ceramic" if q in (6, 9, 13) else "Titanium"
            )
            if q in (1, 8, 15):
                # Fractured skin exposes an oxidised stringer and soot-black liner.
                panel("Brass", i, j, 0.06, 0.12, 0.83, 0.084, 0, 0.45)
                panel("Titanium", i, j, 0.14, 0.03, 0.09, 0.92, 0, 0.48)
                if k.fine:
                    torn = []
                    for m in range(9):
                        u = 0.025 + 0.118 * m
                        cut = 0.54 + 0.22 * sin(19 * m + seed) + 0.11 * cos(11 * m + i)
                        strip = []
                        for v, h in [
                            (cut, 0.58),
                            (0.97, 0.58),
                            (0.97, 1.04),
                            (cut, 1.34 + 0.65 * sin(7 * m)),
                        ]:
                            t, r = (j + u) / cols, (i + v) / rows
                            strip.append(
                                ((1 - t) * a + t * b) * (1 - r)
                                + ((1 - t) * d + t * c) * r
                                + h * normal
                            )
                        torn.append(strip)
                    k.loft(paint, torn)
                continue
            panel(paint, i, j, 0.024, 0.017, 0.95, 0.96, -0.17, 1)
            if q in (3, 4, 11):
                panel("Ochre", i, j, 0.035, 0.17, 0.93, 0.23, 0.8, 0.14)
            if not k.fine:
                continue
            if q % 4 == 0:
                panel("Ink", i, j, 0.13, 0.22, 0.74, 0.57, 0.82, 0.13)
                for m in range(6):
                    panel(
                        "Brass" if m == 2 else paint,
                        i,
                        j,
                        0.17,
                        0.24 + 0.09 * m,
                        0.66,
                        0.038,
                        0.94,
                        0.36,
                    )
            elif q % 3 == 0:
                panel("Ink", i, j, 0.21, 0.67, 0.58, 0.06, 0.82, 0.14)
                panel(paint, i, j, 0.16, 0.12, 0.68, 0.45, 0.82, 0.19)
            for u in (0.08, 0.88):
                for v in (0.07, 0.89):
                    panel("Ink", i, j, u, v, 0.034, 0.033, 0.81, 0.19)


def girders(k):
    stations = [
        (-25, 2.26, -1.07),
        (-11.45, 2.26, -1.07),
        (-6.25, 2.26, 3),
        (0.65, 0.35, 1.93),
        (6.95, 0.35, -1.75),
        (12.65, -2.38, -5.55),
        (18.95, -2.38, -1.12),
        (25.7, -2.38, -1.12),
    ]
    rings = [
        np.array(
            [
                (x + u * 1.5, y, z + v * 2.17)
                for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
        )
        for y, x, z in stations
    ]
    k.loft("Ink", rings)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(4):
            u = (j + 1) % 4
            k.beam("Titanium", a[j], b[j], 0.21, 0.2, 0.02)
            for m in range(4 if i == 0 else 2):
                n = 4 if i == 0 else 2
                p = a + (b - a) * (m / n)
                q = a + (b - a) * ((m + 1) / n)
                k.beam(
                    "Ochre" if (i + m) % 4 == 0 else "Ceramic", p[j], p[u], 0.18, 0.19
                )
                k.beam("Brass", p[j], q[u], 0.22, 0.2)
                if k.fine:
                    k.beam("Titanium", p[u], q[j], 0.14, 0.16)
                    k.box("Brass", p[j], (0.31, 0.34, 0.3), 0.025)
    k.box("Ink", (-2.38, 25.72, -1.12), (2.8, 0.12, 4))


def wing(k):
    edges = [
        ((-9.21, -6.7), (-9.21, 5.69), 0),
        ((1.93, -5.29), (1.97, 5.69), 0),
        ((8.38, -7.08), (10.83, 5.69), 3.86),
    ]
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        quad = [
            (x, s - 0.19, z)
            for edge, j in [(a, 0), (a, 1), (b, 1), (b, 0)]
            for x, z in [edge[j]]
            for s in [edge[2]]
        ]
        k.loft("Ink", [quad, np.array(quad) + [0, 0.265, 0]])
        clad(k, np.array(quad) + [0, 0.265, 0], 5, 6, 0.063, i * 5)
        clad(k, quad, 3, 5, -0.022, i * 3)
    for i in range(8):
        k.drum("Brass", (1.97, 0.12, -4.6 + i * 1.32), 0.075, 1.06, count=12)


def relay(k):
    rings = []
    for y, x, w, r in [
        (-23.5, -0.1, 0.12, 0.1),
        (-14.55, -0.1, 6.6, 5.67),
        (-3.8, 0.04, 3.26, 2.9),
        (6, 0.04, 3.26, 2.9),
        (16.2, -2.8, 6.1, 2.9),
        (23, 0.6, 0.12, 2.9),
    ]:
        rings.append(
            [
                (x + s * w, y, 0.22 + v * r)
                for s, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
        )
    rings[3][:2] = [(x, y, 0.21) for x, y, z in rings[3][:2]]
    k.loft("Ink", rings)
    for i, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(4):
            u = (j + 1) % 4
            clad(k, [a[j], a[u], b[u], b[j]], 4, 3, -0.125, i + j)
    # Two folded antenna rails and the remnant of a stabilizer.
    for index, (x, w, h, path) in enumerate(
        [
            (0, 2.94, 1.78, [(-2, -1), (-6, -2.1), (-24.9, 5.65)]),
            (-0.12, 2.22, 2.55, [(3, 12.7), (9, 15.1), (15, 12.3), (27.8, 2.1)]),
            (-4.8, 2.04, 2.53, [(3, 13.85), (11.6, 10.53), (20.4, 13.8)]),
        ]
    ):
        for (z, y), (zz, yy) in zip(path, path[1:]):
            a, b = [
                [
                    (x + s * w / 2, t + v * h / 2, u)
                    for s, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
                ]
                for u, t in [(z, y), (zz, yy)]
            ]
            k.loft("Ink", [a, b])
            for j in range(4):
                u = (j + 1) % 4
                k.beam("Titanium", a[j], b[j], 0.115, 0.115)
                if k.fine:
                    for m in range(6):
                        p = np.array(a) + (np.array(b) - a) * m / 6
                        q = np.array(a) + (np.array(b) - a) * (m + 1) / 6
                        k.beam(
                            "Ceramic" if index else "Brass", p[j], q[u], 0.082, 0.082
                        )


def cowl(k):
    rings = [
        [
            (r * cos(i * tau / 6) - 0.04, y, -7.82 + r * sin(i * tau / 6))
            for i in range(6)
        ]
        for y, r in [(-4.21, 3.72), (4.84, 5.18), (4.84, 4.02), (-4.21, 3.02)]
    ]
    k.loft("Ink", rings, loop=True)
    for i in range(6):
        j = (i + 1) % 6
        for m in range(3):
            a, b = rings[m : m + 2]
            clad(k, [a[i], a[j], b[j], b[i]], 5 if m != 1 else 1, 2, -0.11, i + m)
    for s in (-1, 1):
        k.loft(
            "Brass",
            [
                [(s * w, y, z), (s * 0.24, y, z), (s * 0.24, y, z + 1.5)]
                for w, y, z in [(1.83, -4.17, -4.8), (2.58, 4.8, -3.4)]
            ],
        )
    quad = [
        (-0.36, -4.37, -3.33),
        (-0.36, -6.28, 10.08),
        (-0.36, 2.77, 11.35),
        (-0.36, 4.68, -2),
    ]
    k.loft("Ink", [quad, np.array(quad) + [0.6, 0, 0]])
    clad(k, quad, 4, 7, 0.06)
    clad(k, np.array(quad) + [0.6, 0, 0], 5, 6, -0.06)


def radiator(k):
    for s in (-1, 1):
        end = 5.05 if s < 0 else 7.78
        contour = [
            (s * x, z)
            for x, z in [
                (3, -0.87),
                (6.13, -6.18),
                (5.39, -7.54),
                (7.25, -7.54),
                (7.25, end),
                (6.1 if s < 0 else 5.39, end - 0.34 if s < 0 else end),
                (5.5 if s < 0 else 6.13, end - 1.37),
                (3, 1.06),
            ]
        ]
        k.loft("Ink", [[(x, y, z) for x, z in contour] for y in (-7.77, 7.3)])
        for i, (a, b) in enumerate(zip(contour, contour[1:])):
            quad = [
                (x, y, z) for (x, z), y in [(a, -7.77), (b, -7.77), (b, 7.3), (a, 7.3)]
            ]
            clad(
                k,
                quad,
                6,
                max(1, round(np.linalg.norm(np.subtract(a, b)) / 2.6)),
                s * -0.067,
                i,
            )
        for j in range(10):
            z = -5.5 + (end + 5) * j / 10
            k.box(
                "Brass" if j % 4 == 0 else "Titanium",
                (s * 6.65, 7.33, z),
                (0.95, 0.095, 0.62),
                0.019,
            )
        for j in range(6):
            k.box(
                "Titanium", (s * 4.96, 7.35, -2.4 + 0.85 * j), (1.83, 0.15, 0.54), 0.023
            )
    k.box("Ink", (0, -0.23, 0.1), (6, 15.07, 1.9))
    for s in (-1, 1):
        for i in range(22):
            k.box(
                "Brass" if i % 5 == 0 else "Titanium",
                (0, -7.45 + 0.68 * i, 0.1 + s),
                (5.76, 0.29, 0.16),
                0.036,
            )


def collar(k):
    rings = []
    for y, r in [(-6.8, 15.83), (0.97, 13.73), (6.77, 7.91)]:
        ring = []
        for i in range(12):
            a = i * tau / 12
            x, z = r * cos(a), r * sin(a)
            if i < 3:
                x *= 0.81 if i == 0 else 0.68 if i == 1 else 0.61
                if i == 1:
                    z *= 0.85
                if y > 4:
                    x = [6.05, 7.43, 4.64][i]
                if y > 4:
                    y1 = 3.85
                else:
                    y1 = y
            else:
                y1 = y
            if i == 10:
                x *= 0.88 if y < 4 else 1
                z *= 0.89 if y < 4 else 1
            ring.append((x, y1, z))
        rings.append(np.array(ring))
    for i in range(12):
        j = (i + 1) % 12
        for m, (a, b) in enumerate(zip(rings, rings[1:])):
            quad = np.array([a[i], a[j], b[j], b[i]])
            k.loft("Ink", [quad, quad * [0.985, 1, 0.985]])
            clad(k, quad, 3, 3, -0.135, i + 2 * m)
            k.beam("Brass", a[i], b[i], 0.38, 0.31, 0.04)
            k.beam("Ochre", a[i], a[j], 0.24, 0.24)
            if k.fine:
                k.beam(
                    "Titanium",
                    a[i] * [0.986, 1, 0.986],
                    b[j] * [0.986, 1, 0.986],
                    0.25,
                    0.36,
                )


def junk(k, index):
    k.group = "Salvage"
    {3: girders, 4: wing, 5: relay, 7: cowl, 8: radiator, 10: collar}[index](k)


def hulk(k):
    k.group = "Dead thrust bank"
    for i, (x, y, z, r) in enumerate(
        [(-8, -12, 26, 9), (14, -16, 27, 8), (4, -29, 25, 6)]
    ):
        for m, outer, inner, d, w in [
            ("Ink", 1.16, 0.75, -4, 10),
            ("Brass", 1.12, 0.77, 0.8, 3),
            ("Ceramic", 1, 0.8, 2, 2),
            ("Ink", 0.86, 0.67, 1, 2.7),
            ("Ochre", 0.99, 0.91, 3, 0.5),
        ]:
            k.ring(m, (x, y, z + d), outer * r, inner * r, w, count=36)
        k.drum("Ink", (x, y, z), r * 0.81, 1, count=32)
        if k.fine:
            for j in range(24):
                a = j * tau / 24
                k.box(
                    "Brass",
                    (x + 0.56 * r * cos(a), y + 0.56 * r * sin(a), z + 1.35),
                    (r * 0.39, 0.36, 0.65),
                    yaw=a + 0.35,
                )
                k.drum(
                    "Ink",
                    (x + r * 1.065 * cos(a), y + r * 1.065 * sin(a), z + 2.4),
                    0.3,
                    0.5,
                    count=8,
                )
            k.drum("Titanium", (x, y, z + 1), r * 0.23, 2)
    k.group = "Exposed service lines"
    for i in range(8):
        x = 6 + i * 1.8
        run = [(x, 1, 23), (x, 16, 16), (x, 31, 7), (x - 4, 35, -7), (x - 7, 36, -21)]
        for a, b in zip(run, run[1:]):
            k.beam("Brass" if i % 3 else "Titanium", a, b, 1.25, 1.6)
        if k.fine:
            k.beam("Ochre", (x - 7, 36, -21), (x - 7, 32, -27 + i), 0.65, 0.85)
    for i in range(5):
        k.box("Titanium", (13, 6 + i * 6, 22 - i * 4), (17, 0.8, 2))
    k.group = "Shattered decks"
    for i, quad in enumerate(
        [
            [(-11, 1, 23), (20, 1, 22), (20, 28, 7), (-6, 26, 4)],
            [(7, -51, 16), (24, -50, 15), (31, -34, 22), (6, -34, 24)],
            [(23, -30, 24), (40, -23, 15), (31, 1, 15), (21, 0, 22)],
            [(-17, 16, -10), (-1, 15, 10), (-6, 35, 2), (-20, 29, -16)],
            [(-19, 24, -57), (9, 25, -50), (4, 38, -40), (-15, 38, -50)],
        ]
    ):
        k.loft("Ink", [np.array(quad) - [0, 0, 5], quad])
        clad(k, quad, 5, 5, 1.1, i)
    for i in range(6):
        x = -14 + 2 * i
        k.beam(
            "Brass" if i % 2 else "Titanium", (x, 22, -27), (x - 4, 38, -37), 1.2, 1.7
        )
        k.beam("Ink", (x - 4, 38, -37), (x - 10, 46 - i, -48), 1.2, 1.3)


def worker(action, name):
    import bpy
    from tools.studio import author

    with probe.retail() as entries:
        parts = reference(entries, name, action == "stock")
    ref = probe.triangles(parts)
    if action == "stock":
        probe.preview(parts)
        stage.render(
            stage.stage(ref, probe.VIEWS["hero"], 960, 8), PRIVATE / f"{name}_stock.png"
        )
        return
    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    out.mkdir(parents=True, exist_ok=True)
    scale = spec["ocf_units_per_m"]
    repeats = {
        m: 3.6 * scale / max(np.ptp(ref, axis=(0, 1)))
        for m in spec["required_materials"]
    }
    author.make_source(
        spec,
        lambda fine: build(name, fine, scale),
        repeats,
        lambda paints: dress(name, paints),
    )
    tree = bpy.data.materials["Titanium"].node_tree
    shader = tree.nodes["Principled BSDF"]
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (-275, -420)
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.004 / repeats["Titanium"]
    tree.links.new(
        shader.inputs["Base Color"].links[0].from_socket, bump.inputs["Height"]
    )
    tree.links.new(bump.outputs[0], shader.inputs["Normal"])
    scene = stage.stage(ref / scale, probe.VIEWS["hero"], 3840, 32)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    stage.render(scene, out / "review.png")
    tree.nodes.remove(bump)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


def main(action, *names):
    from tools.probe import blender_path

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet()
    for name in names or TARGETS:
        if name not in TARGETS or action not in ("stock", "build"):
            raise ValueError((action, name))
        print(action, name, flush=True)
        if action == "build":
            if name.startswith(("asteroid_gravity_", "asteroid_crystal_")):
                from tools.studio import asteroid_fields

                spec = library.specification(name)
                asteroid_fields.build(spec, library.location(spec, library.BUNDLED), 32, True)
                continue
            prepare(name)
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
                    action,
                    name,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if action == "build":
            out, _ = library.audited(library.specification(name), library.BUNDLED)
            scrub.clean(out / "source.blend")
            stage.clean_review(out / "review.png")


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])
