"""Procedural blast fragments. Run python -m tools.studio.explosion_debris build,
score or sheet. Only the latter two actions require an installed archive.
"""

from itertools import combinations
from math import cos, radians, sin
from pathlib import Path
from random import Random
import sys

import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import library, ocf_probe as probe, ocf_starbases_b as stage
from tools.studio.parts import Kit

STUDIES = {
    f"debris_{kind}_{i}": f"{stem}{i}.PAK"
    for kind, stem, count in [
        ("hull", "DEBRIS", 3),
        ("shard", "DBSHARD", 4),
        ("small", "SDEBRIS", 2),
        ("rock", "RDEBRIS", 2),
    ]
    for i in range(1, count + 1)
}

# Cutting jigs for a convex blank, in hundredths of local stock dimensions.
# Each pair is a saw normal (degrees in the given view) and depth from origin.
# The two bulkheads share the same cross-section with different draw lengths.
BULKHEAD = (
    [(12, 43), (47, 51), (88, 55), (189, 34), (264, 22)],
    [(84, 64), (140, 70), (187, 43), (271, 32), (356, 46)],
    [(69, 53), (164, 48), (240, 25), (274, 33), (340, 34)],
    [(9, 47), (64, 42), (136, 42), (204, 43), (240, 43), (304, 42)],
)
ARMOR = (
    [(30, 46), (68, 43), (114, 40), (142, 43), (213, 60), (272, 51), (310, 39)],
    [(45, 36), (130, 39), (155, 43), (198, 50), (237, 47), (300, 40), (320, 39)],
    [(56, 43), (85, 48), (142, 53), (172, 45), (258, 48), (296, 46), (346, 44)],
    [(50, 49), (102, 46), (180, 50), (254, 53), (281, 47), (347, 44)],
)
BASALT = (
    [(44, 47), (106, 60), (154, 38), (223, 57), (251, 56), (293, 37), (349, 53)],
    [(22, 40), (44, 31), (76, 42), (159, 42), (213, 49), (291, 37), (307, 42)],
    [(74, 53), (133, 23), (201, 52), (244, 54), (282, 45), (358, 49)],
    [(79, 44), (141, 52), (192, 45), (265, 50), (319, 28), (17, 52)],
)
FLINT = (
    [(21, 32), (116, 45), (172, 55), (213, 47), (286, 30)],
    [(88, 40), (114, 41), (174, 53), (188, 50), (293, 39), (344, 35)],
    [(92, 39), (116, 47), (138, 50), (190, 50), (238, 43), (324, 47), (351, 40)],
    [(17, 37), (75, 42), (128, 43), (182, 51), (204, 53), (281, 46), (290, 44)],
)
# Sheet blanks, with clipped corners and torn shoulders, in centi-metres.
SHEETS = [
    [(-116, 83), (-47, 60), (5, 40), (69, 20), (117, -69), (49, -74), (-94, -82)],
    [(-221, -132), (-126, 65), (32, 99), (186, 133), (222, -18), (17, -72)],
    [(-149, 87), (26, 58), (112, 43), (141, -54), (149, -87), (-43, 26)],
    [(-154, -152), (43, 48), (134, 152), (155, -152)],
]


def unit(v):
    return v / np.linalg.norm(v)


def blank(jig, size):
    """Intersect triples of cutting planes, then wind each surviving facet."""
    normals, depths = [], []
    for direction, cuts in zip(probe.VIEWS.values(), jig):
        u, v = probe.frame(np.zeros((1, 3)), direction)[0][:2]
        for angle, depth in cuts:
            a = radians(angle)
            normals.append(cos(a) * u + sin(a) * v)
            depths.append(depth)
    n, h = np.array(normals), np.array(depths)
    triples = np.array(list(combinations(range(len(n)), 3)))
    triples = triples[abs(np.linalg.det(n[triples])) > 1e-6]
    corners = np.linalg.solve(n[triples], h[triples, None])[..., 0]
    corners = corners[(corners @ n.T <= h + 1e-6).all(axis=1)]
    corners = np.unique(corners.round(6), axis=0)
    points = corners * size / 100
    for normal, depth in zip(n, h):
        face = points[abs(corners @ normal - depth) < 1e-5]
        if len(face) < 3:
            continue
        offsets = face - face.mean(0)
        u = unit(offsets[0])
        v = np.cross(unit(normal / size), u)
        yield face[np.argsort(np.arctan2(offsets @ v, offsets @ u))]


def stock(name):
    kind, index = name.split("_")[1:]
    i = int(index) - 1
    if kind == "shard":
        return [np.array([(x, y, 0) for x, y in SHEETS[i]]) / 100]
    if kind == "hull":
        size = [(3.22, 2.45, 3.85), (3.64, 2.77, 4.12), (3.64, 2.77, 4.35)][i]
        jig = ARMOR
    elif kind == "small":
        size = [(0.076, 0.064, 0.079), (0.0395, 0.0333, 0.152)][i]
        jig = BULKHEAD
    else:
        size = [(0.14, 0.124, 0.139), (0.106, 0.102, 0.094)][i]
        jig = [BASALT, FLINT][i]
    return list(blank(jig, np.array(size)))


def reference(name, textured=False):
    key = STUDIES[name]
    with probe.retail() as entries:
        pak = entries[key]
        textures = {}
        if textured and not key.startswith("SDEBRIS"):
            pal = entries.get(key.replace(".PAK", ".PAL"))
            rgb = pal.read(pal.size - 768, 768) if pal else None
            textures = dict(probe.pixels(pak, rgb))
        meshes, _, _ = probe.model(pak, textures)
    return {
        key: dict(
            key=key,
            meshes=meshes,
            textures=textures,
            origin=np.zeros(3),
            matrix=np.eye(3),
        )
    }


def edges(p):
    return zip(p, np.roll(p, -1, axis=0))


def clip(poly, axis, level, sign):
    result = []
    for a, b in edges(poly):
        x, y = sign * (a[axis] - level), sign * (b[axis] - level)
        if x >= 0:
            result.append(a)
        if x * y < 0:
            result.append(a + (b - a) * (x / (x - y)))
    return np.array(result)


def tear(poly, rng, spacing):
    center = poly.mean(0)
    for a, b in edges(poly):
        count = 1 + int(np.linalg.norm(b - a) / spacing)
        for i in range(count):
            p = a + (b - a) * i / count
            bite = rng.random() ** 5 * 0.16 if i else 0
            yield p + (center - p) * bite


def panel(k, face, seed, sheet):
    """Local xy tracks the longest sheared edge. z measures plating depth."""
    rng = Random(seed)
    left, bottom = face.min(0)
    right, top = face.max(0)
    span = right - left
    height = top - bottom
    mid = face.mean(0)
    k.group = "Carbonised backing"
    outline = np.array(list(tear(face, rng, 0.022 if k.fine else 0.12)))
    k.plate("Ink", outline, -0.022, -0.009)
    if min(span, height) < (0.064 if k.fine else 0.12):
        return
    # A seam ripped open between two armor leaves exposes a ladder of ribs.
    seam = mid[1] + Random(seed + 502).uniform(-0.12, 0.12) * height
    gap = min(0.043, height * 0.14)
    k.group = "Stringers"
    pitch = 0.053 if k.fine else 0.12
    for j in range(1, 1 + int(span / pitch)):
        x = left + j * pitch
        hits = [
            a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
            for a, b in edges(face)
            if min(a[0], b[0]) < x < max(a[0], b[0])
        ]
        if len(hits) == 2:
            length = abs(hits[0] - hits[1])
            k.box(
                "Brass" if j % 3 == 1 else "Titanium",
                (x, sum(hits) / 2, -0.007),
                (0.012, length, 0.009),
            )
            if k.fine:
                k.box("Ink", (x, sum(hits) / 2, -0.002), (0.005, length, 0.002))
    k.group = "Burnt bus lines"
    across = clip(clip(face, 1, seam - gap, 1), 1, seam + gap, -1)
    x0, x1 = across[:, 0].min(), across[:, 0].max()
    for j in range(3 if k.fine else 1):
        y = seam + gap * (j - 1) * 0.38
        a = x0 * 0.88 + x1 * 0.12
        b = x0 * 0.1 + x1 * 0.9
        k.box(
            "Brass" if j != 1 else "Ink",
            ((a + b) / 2, y, -0.002),
            (b - a, 0.005, 0.005),
        )
        if j == 0:
            for t in (0.25, 0.61, 0.8) if k.fine else (0.5,):
                k.box("Signal", (a + (b - a) * t, y, 0.001), (0.019, 0.0035, 0.0015))
    k.group = "Spalled armor"
    for side in (-1, 1):
        leaf = clip(face, 1, seam + side * gap, side)
        if len(leaf) < 3:
            continue
        center = leaf.mean(0)
        lip = np.array(
            list(tear(center + 0.967 * (leaf - center), rng, 0.018 if k.fine else 0.14))
        )
        if k.fine:
            k.plate("Brass", lip, -0.006, 0.0002)
        k.plate("Titanium", center + 0.961 * (lip - center), -0.001, 0.003)
        if not k.fine:
            continue
        if not sheet and seed % 3:
            # Short intermittent heat traces on the freshly severed flange.
            for a, b in edges(lip):
                if abs(a[1] - seam) < gap * 1.55 and rng.random() < 0.27:
                    k.beam("Signal", (*a, 0.001), (*b, 0.001), 0.0016, 0.0015)
        for a, b in edges(center + 0.79 * (leaf - center)):
            length = np.linalg.norm(b - a)
            if length < 0.085:
                continue
            count = max(1, int(length / 0.12))
            for i in range(count):
                x, y = a + (b - a) * (i + 0.5) / count
                k.drum("Ink", (x, y, 0.0032), 0.005, 0.001, count=6)
                k.drum("Brass", (x, y, 0.004), 0.0027, 0.001, count=6)
    if sheet:
        # Return skin on the reverse, visible when tumbling.
        k.plate("Titanium", outline * 0.97, -0.025, -0.021)


def wreck(name, faces, fine, size):
    sheet = "shard" in name
    k = Kit(fine)
    seed = list(STUDIES).index(name) * 101
    if not sheet:
        k.group = "Bulkhead"
        for f in faces:
            k.raw("Ink", f * 0.984, [tuple(range(len(f)))])
    for i, face in enumerate(faces):
        center = face.mean(0)
        u = unit(max((a - b for a, b in edges(face)), key=np.linalg.norm))
        normal = unit(np.cross(face[1] - face[0], face[2] - face[0]))
        if sheet:
            normal = np.array([0.0, 0.0, 1.0])
        basis = np.stack((u, np.cross(normal, u), normal))
        local = (face - center) @ basis[:2].T
        if not sheet and np.ptp(local[:, 1]) < 0.035:
            continue
        sub = Kit(fine)
        panel(sub, local, i + seed, sheet)
        for (group, mat, _), body in sub.bodies.items():
            k.group = group
            p = np.array(body.points)
            if sheet:
                # Keep edge-on projections subpixel even on the longest shard.
                p[:, 2] *= 0.006
                p[:, 2] += 0.000055 + 0.00009 * p[:, 0] + 0.000026 * abs(p[:, 1])
                p = center + p @ basis

                if name.endswith("_1"):
                    p[:, 2] += 0.0061 / size
            else:
                p = center * 0.99 + p @ basis
            k.raw(mat, p, body.faces)
    if sheet and name.endswith("_1"):
        # Offset blank. A curled burr crosses the spin plane at its hub.
        k.group = "Folded tang"
        k.beam("Ink", (0, 0, 0.0061 / size), (0, 0.002, -0.001), 0.003, 0.003)
    return k


def rock(faces, fine, seed):
    """Midpoint fracture with shared displacements across cleavage boundaries."""
    rng = Random(seed)
    k = Kit(fine)
    tris = []
    for j, f in enumerate(faces):
        for a, b in edges(f):
            tris.append((f.mean(0), a, b, "Ore" if j % 5 == 1 else "Stone"))
    for depth in range(4 if fine else 2):
        cache = {}

        def midpoint(a, b):
            p = (a + b) * 0.5
            key = tuple(p.round(7))
            if key not in cache:
                cache[key] = p * (0.995 + rng.uniform(-0.057, 0.028) * 0.56**depth)
            return cache[key]

        split = []
        for a, b, c, m in tris:
            d, e, f = midpoint(a, b), midpoint(b, c), midpoint(c, a)
            split.extend([(a, d, f, m), (b, e, d, m), (c, f, e, m), (d, e, f, m)])
        tris = split
    for m in ("Stone", "Ore"):
        k.group = "Crust" if m == "Stone" else "Cleavage"
        lookup = {}
        indices = [
            tuple(lookup.setdefault(tuple(p), len(lookup)) for p in (a, b, c))
            for a, b, c, mat in tris
            if mat == m
        ]
        k.raw(m, list(lookup), indices)
    return k


def build(name, fine):
    faces = stock(name)
    size = np.ptp(np.vstack(faces), axis=0).max()
    scaled = [f / size for f in faces]
    if "rock" in name:
        k = rock(scaled, fine, 817 + int(name[-1]))
    else:
        k = wreck(name, scaled, fine, size)
    for body in k.bodies.values():
        body.points = (
            np.array(body.points)[:, [0, 2, 1]] * [size, -size, size]
        ).tolist()
    return k


def maps(name):
    """Periodic burn fronts or mineral deposits. Bake relief for the SHP1 albedo."""
    from tools.studio.finishes import brushed

    rng = np.random.default_rng(239 + list(STUDIES).index(name))
    n = 1024
    y, x = np.mgrid[:n, :n]

    def noise(count):
        raw = rng.standard_normal((count, count))
        pos = np.arange(n) * count / n
        i = pos.astype(int)
        t = pos - i
        t *= t * (3 - 2 * t)
        for axis, w in [(1, t), (0, t[:, None])]:
            raw = (1 - w) * raw.take(i, axis) + w * raw.take((i + 1) % count, axis)
        return raw

    cloud = sum(noise(2**j) * 0.7 ** (j - 2) for j in range(2, 10))
    grit = rng.standard_normal((n, n))
    if "rock" in name:
        strata = noise(8) + 0.21 * cloud + 0.085 * noise(56)
        seam = np.exp(-abs(strata) * 17)
        height = 0.35 * cloud - 0.43 * abs(strata) + 0.12 * grit
        for _ in range(165):
            u, v = rng.integers(n, size=2)
            radius = min(67, 4 + rng.exponential(10))
            a = np.arange(-int(radius * 1.4), int(radius * 1.4) + 1)
            r = np.hypot(a[:, None], a) / radius
            height[np.ix_((u + a) % n, (v + a) % n)] += 0.39 * np.exp(
                -(((r - 1) * 7) ** 2)
            ) - 1.45 * np.maximum(0, 1 - r * r)
        shade = np.clip(
            0.97
            + 0.32 * height
            + 1.3 * (np.roll(height, 2, 0) - np.roll(height, 2, 1)),
            0.19,
            1.86,
        )
        for mat, tint, rough, metal in [
            ("Stone", [0.38, 0.347, 0.32], 0.86, 0.035),
            ("Ore", [0.42, 0.46, 0.49], 0.51, 0.26),
        ]:
            color = shade[..., None] * tint + seam[..., None] * [0.24, 0.175, 0.1]
            yield mat, color, rough - 0.19 * seam + 0.065 * height, metal + 0.29 * seam
    else:
        mill = brushed(n)[:, :, 0]
        heat = np.clip(0.47 + 0.22 * cloud + 0.09 * mill, 0, 1)
        soot = np.clip(heat * 2.6 - 1.18, 0, 1)
        p, q = x % 256, y % 128
        edge = np.minimum.reduce([p, 255 - p, q, 127 - q])
        joint = np.where(edge < 2, 0.22, np.where(edge < 4, 1.44, 1))
        fastener = np.hypot(p % 224 - 16, q % 96 - 16)
        joint[fastener < 5] = 0.28
        joint[fastener < 3] = 1.29
        abrasion = np.clip(0.21 * grit + 0.26 * mill + 0.13 * cloud - 0.39, 0, 0.7)
        band = (q > 74) & (q < 90) & (x < 390) & ((x + y) % 56 < 31)
        tint = np.array([0.47, 0.51, 0.54]) + 0.085 * np.cos(
            heat[..., None] * 9 + [2, 1, 0]
        )
        tint[band] = [0.78, 0.5, 0.19]
        light = joint * (1 - 0.78 * soot + 0.16 * mill + 0.048 * grit) + abrasion
        yield (
            "Titanium",
            tint * light[..., None],
            0.46 + 0.36 * soot + 0.08 * mill,
            0.76 - 0.53 * soot,
        )
        oxide = 0.41 + 0.20 * np.sin(heat[..., None] * 11 + [0, 1, 2])
        yield (
            "Brass",
            oxide * (1 + 0.18 * mill - 0.39 * soot)[..., None],
            0.39 + 0.23 * soot,
            0.78 - 0.23 * soot,
        )


def dress(materials, name, span):
    import bpy
    from tools.studio.finishes import texture

    for key, color, rough, metal in maps(name):
        if key not in materials:
            materials[key] = bpy.data.materials.new(key)
        mat = materials[key]
        mat.use_nodes = True
        mat.use_backface_culling = True
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        out = nodes.new("ShaderNodeOutputMaterial")
        out.location = (300, 0)
        links.new(shader.outputs[0], out.inputs[0])
        paint = nodes.new("ShaderNodeTexImage")
        paint.image = texture(key + " patina", color)
        paint.location = (-850, 300)
        links.new(paint.outputs[0], shader.inputs["Base Color"])
        wear = nodes.new("ShaderNodeTexImage")
        wear.image = texture(
            key + " MR",
            np.stack((np.ones_like(rough), rough, metal), axis=2),
            color=False,
        )
        wear.location = (-850, -55)
        channels = nodes.new("ShaderNodeSeparateColor")
        channels.location = (-450, -100)
        links.new(wear.outputs[0], channels.inputs[0])
        links.new(channels.outputs[1], shader.inputs["Roughness"])
        links.new(channels.outputs[2], shader.inputs["Metallic"])
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-400, 200)
        bump.inputs["Distance"].default_value = span * (
            0.011 if "rock" in name else 0.002
        )
        bump.inputs["Strength"].default_value = 0.67
        links.new(paint.outputs[0], bump.inputs["Height"])
        links.new(bump.outputs[0], shader.inputs["Normal"])
    if "Ink" in materials:
        black = materials["Ink"].node_tree.nodes["Principled BSDF"]
        black.inputs["Roughness"].default_value = 0.81
        black.inputs["Metallic"].default_value = 0.28
        black.inputs["Base Color"].default_value = (0.011, 0.012, 0.016, 1)
    if "Signal" in materials:
        materials["Signal"].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"
        ].default_value = 1.8


def worker(action, name):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    direction = probe.VIEWS["hero"]
    if action == "sheet":
        parts = reference(name, True)
        probe.preview(parts)
        scene = stage.stage(probe.triangles(parts), direction, 960, 8)
        stage.render(scene, stage.PRIVATE / f"{name}_stock.png")
        return
    out.mkdir(exist_ok=True, parents=True)
    points = np.vstack(stock(name))
    span = np.ptp(points, axis=0).max()
    repeats = {key: 1.55 / span for key in spec["required_materials"]}
    author.make_source(
        spec,
        lambda fine: build(name, fine),
        repeats,
        lambda mats: dress(mats, name, span),
    )
    scene = stage.stage(points, direction, 3840, 32)
    scene.camera.data.clip_start = 0.001
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    stage.render(scene, out / "review.png")
    for key in repeats:
        tree = bpy.data.materials[key].node_tree
        normal = tree.nodes["Principled BSDF"].inputs["Normal"]
        if normal.is_linked:
            tree.links.remove(normal.links[0])
    for level in ("near", "far"):
        author.export_level(spec, level, out / f"{level}.glb")


def sheet():
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (1920, 604 * len(STUDIES)), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for i, (name, pak) in enumerate(STUDIES.items()):
        y = i * 604
        out = library.location(library.specification(name), library.BUNDLED)
        draw.text(
            (22, y + 15),
            pak + ("  /  geometry only" if "small" in name else ""),
            font=font,
        )
        draw.text((982, y + 15), name + "  /  4K", font=font, fill="#87e0fa")
        for x, path in [
            (0, stage.PRIVATE / f"{name}_stock.png"),
            (960, out / "review.png"),
        ]:
            with Image.open(path) as image:
                board.paste(
                    image.resize((960, 540), Image.Resampling.LANCZOS), (x, y + 64)
                )
    board.save(stage.PRIVATE / "wave29a_explosion_debris_compare.png")


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub
    from tools.glide import model, registry

    stage.PRIVATE.mkdir(exist_ok=True, parents=True)
    for name in names or STUDIES:
        if name not in STUDIES or action not in ("build", "sheet", "score"):
            raise ValueError((action, name))
        spec = library.specification(name)
        if action == "score":
            out, stats = library.audited(spec, library.BUNDLED)
            ref = probe.triangles(reference(name))
            print(
                name,
                len(model.encode(spec, out, stats)),
                registry._reductions(name, stats),
            )
            for level in ("near", "far"):
                t = probe.glb_triangles(out / f"{level}.glb")
                print(
                    level, len(t), *(f"{v:.5f}" for v in probe.scores(ref, t).values())
                )
            continue
        print(action, name, flush=True)
        with (stage.PRIVATE / f"{name}_{action}.log").open("w") as log:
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
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        if action == "build":
            out, _ = library.audited(spec, library.BUNDLED)
            scrub.clean(out / "source.blend")
            stage.clean_review(out / "review.png")
    if action == "sheet":
        sheet()


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])
