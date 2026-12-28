"""Procedural field studies. Run python -m tools.studio.asteroid_fields build|score|compare [ID ...].

Build uses NumPy, OpenCV, SciPy, scikit-image and fast-simplification outside
Blender. Only score and compare need an installation of the game.

The designs store hand-blocked planar profiles in metres about the game pivot.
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

NAMES = tuple("asteroid_field_" + letter for letter in "abefhikn") + (
    "asteroid_ice_2",
    "asteroid_mover",
)
PRIVATE = library.ROOT / ".local" / "starbase-review"
PALETTES = {
    "rust": ("845337", "c58151", "3c302c"),
    "olive": ("646544", "9caa62", "393c33"),
    "ash": ("777468", "c1bca6", "424044"),
    "ice": ("638fab", "cae7ef", "244459"),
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
    return map_coordinates(field, [512 + 12 * p for p in uv[::-1]], order=1, mode="nearest")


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
    ice = geo["stone"] == "ice"
    step = 0.32
    axis = np.arange(-31, 31, step, dtype="f")
    grid = np.meshgrid(axis, axis, axis, indexing="ij")
    field = gaussian_filter(envelope(geo["profiles"], grid), 1.8) - 0.04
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
        offset += amplitude * map_coordinates(grain, xyz / pitch, order=1, mode="grid-wrap")
    field[band] += offset * 0.89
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
        d = np.sqrt(sum((a[box] - (axis[0] + v * step)) ** 2 for a, v in zip(grid, p))) / radius
        rim = 0.14 * np.exp(-(((d - 1) / 0.21) ** 2))
        bowl = 0.45 * np.maximum(1 - d * d, 0) ** 1.3
        field[box] += radius * (rim - bowl) * (0.32 if ice else 1)
    v, f, _, _ = marching_cubes(field, 0, allow_degenerate=False)
    v = v * step + axis[0]
    data = {}
    for level, count in [("near", 91000), ("far", 7840)]:
        vertices, faces = fast_simplification.simplify(v, f, target_count=min(len(f), count))
        data[level] = vertices
        data[level + "_faces"] = faces
    np.savez(path, **data)


def reference(spec, textured=False):
    info = spec["retail"]
    with probe.retail() as entries:
        pak = entries[info["pak"]]
        textures = dict(probe.pixels(pak, None)) if textured else {}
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
    return {
        lod: probe.scores(target, probe.glb_triangles(folder / (lod + ".glb")), width=2048)
        for lod in ("near", "far")
    }


def assemble(geo, mesh, fine):
    from tools.studio.parts import Kit
    from tools.studio.rubble import splinter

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
    for i in range((800 if ice else 520) if fine else 32):
        a, b, c = surface[rng.choice(triangles)]
        normal = np.cross(c - a, b - a)
        normal /= np.linalg.norm(normal)
        if abs(normal[2]) > 0.99999:
            continue
        width = rng.uniform(0.14, 0.63) * (1.5 if i < 32 else 0.73)
        height = width * (1.45 if ice else 0.49)
        splinter(
            kit,
            rng,
            "Ink" if i % 3 == 0 else "Ceramic",
            (a + b + c) / 3,
            normal,
            width,
            width * 0.46,
            height,
            rng.uniform(0.3, 0.85),
        )
    return kit


def dress(geo, paints):
    from tools.studio.rubble import patina
    from tools.studio.finishes import rgb

    ice = geo["stone"] == "ice"
    base, ore, dark = PALETTES[geo["stone"]]
    patina(
        paints,
        {
            "Titanium": (base, 0.34 if ice else 0.81, 0.02 if ice else 0.085),
            "Ceramic": (ore, 0.23 if ice else 0.53, 0.02 if ice else 0.36),
            "Ink": (dark, 0.45 if ice else 0.86, 0.07),
        },
        geo["seed"],
        ice=ice,
    )
    # A periodic warped vein network links polished grains in the regolith.
    y, x = np.mgrid[:1024, :1024] * (2 * np.pi / 1024)
    phase = geo["seed"] % 23
    warp = np.sin(4 * x + 3 * y) + 0.31 * np.sin(13 * y - 7 * x + phase)
    seam = abs(np.sin(5 * y - 2 * x + warp) + 0.7 * np.cos(3 * x + warp + phase))
    vein = np.exp(-18 * seam) * (0.6 + 0.37 * np.cos(5 * x + y))
    for node in paints["Titanium"].node_tree.nodes:
        if node.type != "TEX_IMAGE":
            continue
        image = node.image
        pixels = np.empty((1024, 1024, 4), "f")
        image.pixels.foreach_get(pixels.ravel())
        if image.colorspace_settings.name == "sRGB":
            pixels[:, :, :3] += vein[:, :, None] * np.array(rgb(ore)) * 0.66
        else:
            pixels[:, :, 1] -= 0.28 * vein
            if not ice:
                pixels[:, :, 2] += 0.54 * vein
        image.pixels.foreach_set(np.clip(pixels, 0, 1).ravel())
        image.update()
        image.pack()


def author(spec, folder):
    import bpy
    from tools.studio.author import make_source, export_level

    geo = spec["geology"]
    with np.load(folder / "mesh.npz") as mesh:
        make_source(
            spec,
            lambda fine: assemble(geo, mesh, fine),
            {"Titanium": 0.094, "Ceramic": 0.23, "Ink": 0.31},
            lambda paints: dress(geo, paints),
        )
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
    aim(scene, blender(center + 130 * basis[2]), blender(center), 58, ortho=span * 1.025)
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
        verify_pair(stage, spec)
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
                "asteroid_fields.py", ["reference", name, folder, 8], Path(temp) / "reference.log"
            )
        for side, (label, path) in enumerate(
            [
                (spec["retail"]["pak"], PRIVATE / (name + ".png")),
                (name + "   |   " + spec["label"], folder / "review.png"),
            ]
        ):
            x, y = side * 640, i * 390
            labels.text((x + 14, y + 8), label, fill="#edf2ff")
            with Image.open(path) as image:
                sheet.paste(image.resize((640, 360), Image.Resampling.LANCZOS), (x, y + 30))
    sheet.save(PRIVATE / "wave29b_asteroid_fields_compare.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("build", "score", "compare"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--replace", action="store_true")
    args = parser.parse_args()
    names = args.names or NAMES
    if not set(names) <= set(NAMES):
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
