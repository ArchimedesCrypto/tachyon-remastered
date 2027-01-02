"""Procedural field studies. Run python -m tools.studio.asteroid_fields build|score|compare [ID ...].

Build uses NumPy, OpenCV, SciPy, scikit-image and fast-simplification outside
Blender. Studies without sketches or with fit_outlines need a local installation for read-only
silhouette measurements, as do score and compare.

Field sketches are hand-blocked planar profiles in metres about the game pivot.
MOVEROID has only one visible sprite triangle. Its edge-on projections are
lines, so a solid replacement can only match the hero and front projections.
"""

import argparse
from pathlib import Path
from random import Random
import sys
import tempfile

import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.studio import library, ocf_probe as probe

SKETCHES = tuple("asteroid_field_" + letter for letter in "abefhikn") + (
    "asteroid_ice_2",
)
NAMES = SKETCHES + ("asteroid_mover",)  # Original study set, including the sprite.
PRIMARY = (
    "asteroid_brown",
    "asteroid_green",
    "asteroid_grey",
    "asteroid_ice",
    "asteroid_crystal_7",
    "asteroid_crystal_8",
    "asteroid_gravity_1",
    "asteroid_gravity_2",
    "asteroid_gravity_3",
) + SKETCHES
PRIVATE = library.ROOT / ".local" / "starbase-review"
PALETTES = {
    "rust": ("845337", "c58151", "3c302c"),
    "olive": ("646544", "9caa62", "393c33"),
    "ash": ("777468", "c1bca6", "424044"),
    "ice": ("638fab", "cae7ef", "244459"),
    "gravity": ("704f39", "a97f60", "412f28"),
    "quartz": ("735642", "b9edff", "3576b1"),
    "beryl": ("628dae", "b9edff", "3576b1"),
}


def relief(profile, basis, grid):
    """Signed distance to an extruded sketch in metres, positive inside."""
    import cv2
    from scipy.ndimage import map_coordinates

    canvas = np.zeros((1025, 1025), np.uint8)
    cv2.fillPoly(canvas, [np.rint(512 + 12 * np.asarray(profile)).astype("i")], 1)

    def distance(image):
        return cv2.distanceTransform(image, cv2.DIST_L2, 5)

    field = (distance(canvas) - distance(1 - canvas)) / 12
    uv = [sum(a * x for a, x in zip(row, grid)) for row in basis[:2]]
    return map_coordinates(
        field, [512 + 12 * p for p in uv[::-1]], order=1, mode="nearest"
    )


def envelope(profiles, grid):
    if not profiles:
        # MOVEROID is a flat effect. Give the triangular shard a lenticular section.
        x, y, z = grid
        return np.minimum.reduce(
            [
                (24.6 - y) * 0.5 - abs(x),
                y + 15.6,
                z + 7.7,
                3 - z,
                0.6 * ((24 - y) * 0.5 - abs(x)) + 0.6 * (y + 15) - z - 6,
                y + 10 - z,
                25 - y - 2 * abs(x) - z - 6,
            ]
        )
    solid = None
    for key, profile in profiles.items():
        direction = probe.VIEWS["top" if key == "bore" else key]
        basis = probe.frame(np.zeros((1, 3, 3)), direction)[0]
        field = relief(profile, basis, grid)
        if key == "bore":
            field = -field
        solid = field if solid is None else np.minimum(solid, field)
    return solid


def sculpt(spec, path):
    """Cut a common solid, then simplify its weathered surface for each LOD."""
    import fast_simplification
    from scipy.ndimage import gaussian_filter, map_coordinates
    from skimage.measure import marching_cubes

    geo = spec["geology"]
    rng = np.random.default_rng(geo["seed"])
    ice = geo["stone"] in {"ice", "beryl"}
    sketch = "profiles" in geo and not geo.get("fit_outlines")
    if sketch:
        step = 0.32
        axis = np.arange(-31, 31, step, dtype="f")
        grid = np.meshgrid(axis, axis, axis, indexing="ij")
        field = gaussian_filter(envelope(geo["profiles"], grid), 1.8) - 0.04
    else:
        from tools.studio.sector_rocks_and_junk import outline_field

        # Sculpt in isotropic retail space before compensating for the catalog fit.
        # A common working span keeps the bedding and impact sizes comparable.
        size = 168
        step = 40 / (size - 10)
        field, _, _, _ = outline_field(probe.triangles(reference(spec)), size)
        field = gaussian_filter(field, 1.65) * step
        axis = (np.arange(size, dtype="f") - (size - 1) / 2) * step
        grid = np.meshgrid(axis, axis, axis, indexing="ij")
    # Displace a narrow band around the isosurface with fractured bedding and grit.
    band = np.nonzero(abs(field) < 3.8)
    xyz = np.stack([a[band] for a in grid])
    x, y, z = xyz
    phase = rng.uniform(0, 6)
    strata = x * 0.36 + y * 0.85 - z * 0.19 + np.sin(z * 0.6 + phase)
    fold = np.abs(np.sin(strata + phase))
    offset = (0.48 if ice else 0.24) * (fold - 0.63)
    for pitch, amplitude in [(4, 0.31), (1.7, 0.2), (0.76, 0.14), (0.36, 0.083)]:
        grain = rng.standard_normal((48, 48, 48)).astype("f")
        offset += amplitude * map_coordinates(
            grain, xyz / pitch, order=1, mode="grid-wrap"
        )
    field[band] += offset * (0.89 if sketch else 0.65)
    points, _, _, _ = marching_cubes(field, 0, step_size=3)
    centers = []
    for index in rng.permutation(len(points))[:260]:
        p = points[index]
        radius = rng.uniform(2.0, 4.3) if len(centers) < 7 else rng.uniform(0.45, 1.8)
        if any(np.linalg.norm(p - q) * step < (r + radius) * 0.94 for q, r in centers):
            continue
        centers.append((p, radius))
        width = int(1.6 * radius / step) + 1
        box = tuple(slice(max(0, int(v) - width), int(v) + width + 1) for v in p)
        d = (
            np.sqrt(sum((a[box] - (axis[0] + v * step)) ** 2 for a, v in zip(grid, p)))
            / radius
        )
        rim = 0.14 * np.exp(-(((d - 1) / 0.21) ** 2))
        bowl = 0.45 * np.maximum(1 - d * d, 0) ** 1.3
        field[box] += radius * (rim - bowl) * (0.32 if ice else 1)
    v, f, _, _ = marching_cubes(field, 0, allow_degenerate=False)
    v = v * step + axis[0]
    data = {}
    for level, count in [("near", 91000), ("far", 7840)]:
        vertices, faces = fast_simplification.simplify(
            v, f, target_count=min(len(f), count)
        )
        data[level] = vertices
        data[level + "_faces"] = faces
    np.savez(path, **data)


def reference(spec, textured=False):
    info = spec.get("retail") or {"pak": spec["reference"], "m_per_unit": 1}
    with probe.retail() as entries:
        pak = entries[info["pak"]]
        palette = None
        if textured:
            key = info["pak"].replace(".PAK", ".PAL")
            if key.startswith("MPGROID"):
                key = "CRYSTALS.PAL"
            if key in entries:
                pal = entries[key]
                palette = pal.read(pal.size - 768, 768)
        textures = dict(probe.pixels(pak, palette)) if textured else {}
        meshes = probe.model(pak, textures)[0]
    return {
        "rock": dict(
            key="rock",
            meshes=meshes,
            textures=textures,
            origin=np.zeros(3),
            matrix=np.eye(3) * info["m_per_unit"],
        )
    }


def score(spec, folder):
    target = probe.triangles(reference(spec))
    low, high = np.asarray(spec["study_bounds_m"])
    lower, upper = target.min((0, 1)), target.max((0, 1))
    scores = {}
    for lod in ("near", "far"):
        triangles = probe.glb_triangles(folder / (lod + ".glb"))
        # CROID8 includes invisible cards in its catalog bounds. Its visible
        # silhouette is measured in the sector studies' original PAK frame.
        if spec.get("reference") != "CROID8.PAK":
            triangles = lower + (triangles - low) * (upper - lower) / (high - low)
        scores[lod] = probe.scores(target, triangles, width=2048)
    return scores


def crystal_tips(kit, stone):
    """Let the terminal prisms carry the outer extent without stretching the host.

    Distances are in the 40-unit sculpt frame. X spans both lateral fans.
    Negative Blender Y is the forward fan on the blue crystal.
    """
    from tools.studio.rubble import splinter

    crust = np.array(kit.bodies["Impact crust", "Titanium", 0].points)
    rng = Random(338)
    kit.group = "Terminal crystals"
    for axis, sign, reach in (
        (0, -1, 1.55 if stone == "beryl" else 0.82),
        (0, 1, 1.55 if stone == "beryl" else 0.82),
        (1, -1, 1.43) if stone == "beryl" else (1, 1, 0.69),
    ):
        direction = np.eye(3)[axis] * sign
        point = crust[np.argmax(crust @ direction)]
        splinter(kit, rng, "Ceramic", point, direction, 0.48, 0.34, reach, 0.32)


def assemble(spec, mesh, fine):
    from tools.studio.parts import Kit
    from tools.studio.rubble import splinter

    geo = spec["geology"]
    single = spec["required_materials"] in (["Stone"], ["Titanium"])
    crystal = geo["stone"] in {"quartz", "beryl"}
    lod = "near" if fine else "far"
    points = mesh[lod][:, [0, 2, 1]] * [1, -1, 1]
    faces = mesh[lod + "_faces"]
    # Edge collapses can leave coincident triangles at isolated grain tips.
    _, unique = np.unique(np.sort(faces), axis=0, return_index=True)
    faces = faces[np.sort(unique)]
    kit = Kit(fine)
    kit.group = "Impact crust"
    kit.raw("Titanium", points.tolist(), faces.tolist())
    # Embed the same large inclusions at both levels, using the detailed mantle.
    rng = Random(geo["seed"])
    ice = geo["stone"] == "ice"
    kit.group = "Pressure crystals" if ice else "Mineral outcrops"
    surface = mesh["near"][:, [0, 2, 1]] * [1, -1, 1]
    triangles = mesh["near_faces"]
    count = (800 if ice else 520) if fine else (29 if crystal else 32)
    for i in range(count):
        a, b, c = surface[rng.choice(triangles)]
        normal = np.cross(c - a, b - a)
        length = np.linalg.norm(normal)
        if length < 1e-10:
            continue
        normal /= length
        if abs(normal[2]) > 0.99999:
            continue
        width = rng.uniform(0.14, 0.63) * (1.5 if i < 32 else 0.73)
        if crystal:
            width *= 0.62
        height = width * (1.6 if crystal else 1.25 if ice else 0.49)
        finish = "Ink" if i % 3 == 0 else "Ceramic"
        if single:
            finish = "Titanium"
        elif crystal:
            finish = "Lagoon" if i % 3 == 0 else "Ceramic"
        elif "Glass" in spec["required_materials"]:
            finish = ("Ink", "Ceramic", "Lagoon", "Glass", "Ceramic")[i % 5]
        splinter(
            kit,
            rng,
            finish,
            (a + b + c) / 3,
            normal,
            width,
            width * 0.46,
            height,
            rng.uniform(0.3, 0.85),
        )
    if crystal:
        crystal_tips(kit, geo["stone"])
    # Fit the whole assembly, including crystal tips, in Blender coordinates.
    target = np.array(spec["study_bounds_m"])[:, [0, 2, 1]] * [1, -1, 1]
    all_points = np.concatenate([body.points for body in kit.bodies.values()])
    low = all_points.min(0)
    span = np.ptp(all_points, axis=0)
    for body in kit.bodies.values():
        unit = (np.asarray(body.points) - low) / span
        body.points = (target.min(0) + unit * np.ptp(target, axis=0)).tolist()
    return kit


def dress(geo, paints):
    from tools.studio.rubble import patina
    from tools.studio.finishes import rgb

    ice = geo["stone"] == "ice"
    base, ore, dark = PALETTES[geo["stone"]]
    crystal = geo["stone"] in {"quartz", "beryl"}
    palette = {
        "Titanium": (base, 0.89, 0.0),
        "Ceramic": (ore, 0.69 if ice or crystal else 0.87, 0.0),
        "Ink": (dark, 0.92, 0.0),
        "Lagoon": (dark, 0.73, 0.0),
        "Glass": (ore, 0.64, 0.0),
    }
    patina(
        paints,
        {key: palette[key] for key in palette if key in paints},
        geo["seed"],
        ice=ice or geo["stone"] == "beryl",
    )
    for key, mat in paints.items():
        glossy = (ice or crystal) and key in {"Ceramic", "Glass", "Lagoon"}
        for node in mat.node_tree.nodes:
            if (
                node.type != "TEX_IMAGE"
                or node.image.colorspace_settings.name == "sRGB"
            ):
                continue
            image = node.image
            pixels = np.empty(len(image.pixels), "f")
            image.pixels.foreach_get(pixels)
            pixels[1::4] = np.clip(pixels[1::4], 0.59 if glossy else 0.824, 0.958)
            image.pixels.foreach_set(pixels)
            image.update()
            image.pack()
    # Tint mineral veins without adding directional highlights or metal.
    y, x = np.mgrid[:1024, :1024] * (2 * np.pi / 1024)
    phase = geo["seed"] % 23
    warp = np.sin(4 * x + 3 * y) + 0.31 * np.sin(13 * y - 7 * x + phase)
    seam = abs(np.sin(5 * y - 2 * x + warp) + 0.7 * np.cos(3 * x + warp + phase))
    vein = np.exp(-18 * seam) * (0.6 + 0.37 * np.cos(5 * x + y))
    for node in paints["Titanium"].node_tree.nodes:
        if node.type != "TEX_IMAGE" or node.image.colorspace_settings.name != "sRGB":
            continue
        image = node.image
        pixels = np.empty((1024, 1024, 4), "f")
        image.pixels.foreach_get(pixels.ravel())
        pixels[:, :, :3] += vein[:, :, None] * np.array(rgb(ore)) * 0.66
        image.pixels.foreach_set(np.clip(pixels, 0, 1).ravel())
        image.update()
        image.pack()


def author(spec, folder):
    import bpy
    from tools.studio.author import make_source, export_level

    geo = spec["geology"]
    span = np.ptp(spec["study_bounds_m"], axis=0).max()
    repeats = {
        ("Titanium" if key == "Stone" else key): (
            3.76 if key in {"Titanium", "Stone"} else 9.2
        )
        / span
        for key in spec["required_materials"]
    }
    with np.load(folder / "mesh.npz") as mesh:
        make_source(
            spec,
            lambda fine: assemble(spec, mesh, fine),
            repeats,
            lambda paints: dress(geo, paints),
        )
    if "Stone" in spec["required_materials"]:
        bpy.data.materials["Titanium"].name = "Stone"
    if any(not image.packed_file for image in bpy.data.images):
        raise RuntimeError("Unpacked study texture")
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "source.blend"), compress=True)
    for level in spec["levels"]:
        export_level(spec, level["id"], folder / (level["id"] + ".glb"))


def render(spec, folder, samples, retail=False):
    from tools.studio.alpha_starbase import open_model, daylight, capture
    from tools.studio.special_mission_props import aim

    scene = open_model(folder / "near.glb", samples)
    if retail:
        import bpy

        parts = reference(spec, True)
        triangles = probe.triangles(parts)
        probe.preview(parts)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.device = "GPU"
        scene.cycles.samples = 8
        scene.cycles.use_denoising = True
    else:
        triangles = probe.glb_triangles(folder / "near.glb")
    basis, center, span = probe.frame(triangles, probe.VIEWS["hero"])

    def blender(p):
        return p[[0, 2, 1]] * [1, -1, 1]

    scene.cycles.denoiser = "OPTIX"
    daylight(scene, 6.8, 0.42)
    aim(
        scene, blender(center + 130 * basis[2]), blender(center), 58, ortho=span * 1.025
    )
    if retail:
        capture(scene, PRIVATE / (spec["id"] + ".png"), 768, 432)
    else:
        capture(scene, folder / "review.png", 3840, 2160)


def build(spec, folder, samples, replace):
    from tools.studio import scrub
    from tools.studio.contract import verify_pair
    from tools.studio.special_mission_props import install

    with tempfile.TemporaryDirectory() as temp:
        stage = Path(temp)
        sculpt(spec, stage / "mesh.npz")
        library.blender(
            "asteroid_fields.py",
            ["author", spec["id"], stage, samples],
            stage / "build.log",
            timeout=600,
        )
        stats = verify_pair(stage, spec)
        for level, data in stats.items():
            if [data["minimum"], data["maximum"]] != spec["study_bounds_m"]:
                raise ValueError(f"{spec['id']} {level} changed the catalog fit")
        for name in ("source.blend", "review.png"):
            scrub.clean(stage / name)
        for name in ("source.blend", "near.glb", "far.glb", "review.png"):
            install(stage / name, folder / name, replace)


def compare(names):
    """Render installed references into the ignored review area only."""
    from PIL import Image, ImageDraw

    PRIVATE.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (1280, 390 * len(names)), "#171c24")
    labels = ImageDraw.Draw(sheet)
    for i, name in enumerate(names):
        spec = library.specification(name)
        folder = library.location(spec, library.BUNDLED)
        with tempfile.TemporaryDirectory() as temp:
            library.blender(
                "asteroid_fields.py",
                ["reference", name, folder, 8],
                Path(temp) / "reference.log",
            )
        for side, (label, path) in enumerate(
            [
                (
                    spec.get("retail", {}).get("pak", spec.get("reference")),
                    PRIVATE / (name + ".png"),
                ),
                (name + "   |   " + spec["label"], folder / "review.png"),
            ]
        ):
            x, y = side * 640, i * 390
            labels.text((x + 14, y + 8), label, fill="#edf2ff")
            with Image.open(path) as image:
                sheet.paste(
                    image.resize((640, 360), Image.Resampling.LANCZOS), (x, y + 30)
                )
    sheet.save(PRIVATE / "wave29b_asteroid_fields_compare.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "score", "compare"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    names = args.names or PRIMARY
    if not set(names) <= set(PRIMARY):
        parser.error("Unknown asteroid study")
    if args.action == "compare":
        compare(names)
        return
    for name in names:
        spec = library.specification(name)
        folder = library.location(spec, library.BUNDLED)
        if args.action == "build":
            build(spec, folder, args.samples, args.replace)
        elif args.action == "score":
            print(name, score(spec, folder), flush=True)


if __name__ == "__main__":
    if "--" in sys.argv:
        action, key, directory, samples = sys.argv[sys.argv.index("--") + 1 :]
        spec = library.specification(key)
        if action == "author":
            author(spec, Path(directory))
        render(spec, Path(directory), int(samples), action == "reference")
    else:
        main()
