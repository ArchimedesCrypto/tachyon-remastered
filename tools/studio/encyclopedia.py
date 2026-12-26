"""Build E14 plates with python -m tools.studio.encyclopedia (Blender 3.3.1, OptiX)."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

import numpy as np

# Blender runs this file as a standalone script without Pillow or the host package.
if __package__:
    from PIL import Image, ImageDraw, ImageFilter

    from tools.probe import accessor, unpack_glb
    from . import library, plotter
    from .contract import check

    OUTPUT = library.ROOT / "assets/studies/encyclopedia/r01"
    PREVIEW = library.ROOT / ".local/encyclopedia-preview"


# Camera position in Blender axes (+Z up, -Y bow), and deep-field tint.
VIEWS = {
    "kite": ((12, -15, 8), (39, 32, 25)),
    "sable": ((12, -15, 9), (92, 82, 116)),
    "poseidon": ((11, -15, 6), (31, 42, 93)),
    "pegasus": ((12, -16, 8), (73, 48, 79)),
    "phoenix": ((10, -14, 9), (57, 31, 70)),
    "archangel": ((11, -16, 7), (27, 75, 91)),
    "cutlass": ((12, -15, 8), (110, 51, 19)),
    "mace": ((12, -15, 8), (149, 60, 14)),
    "battleaxe": ((15, -12, 5), (74, 46, 19)),
    "claymore": ((13, -15, 9), (80, 36, 17)),
    "warhammer": ((11, -15, 10), (89, 45, 13)),
    "bora_frigate": ((13, -15, 8), (54, 25, 123)),
    "bora_destroyer": ((17, -10, 4), (37, 21, 84)),
    "bora_cruiser": ((17, -12, 7), (99, 16, 126)),
    "bora_carrier": ((13, -15, 9), (10, 77, 88)),
    "bora_miner": ((13, -14, 8), (109, 12, 51)),
    "galspan_destroyer": ((14, -14, 9), (76, 19, 136)),
    "galspan_cruiser": ((14, -14, 10), (38, 19, 105)),
    "galspan_carrier": ((12, -15, 6), (91, 32, 14)),
    "galspan_miner": ((16, -12, 6), (41, 65, 13)),
    "ibis": ((14, -15, 9), (73, 16, 105)),
    "tern": ((12, -15, 9), (13, 52, 97)),
    "haven": ((11, -15, 10), (23, 33, 54)),
    "science_vessel": ((17, -12, -5), (28, 20, 78)),
}


def blender_worker():
    import bpy

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import picture

    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Use Blender 3.3.1 for the E14 plates")
    source, target, ship = sys.argv[sys.argv.index("--") + 1 :]
    picture.ANGLES["catalog"] = VIEWS[ship][0]
    picture.render(source, target, "catalog", 512, 32, "OPTIX", 512)


def verified(ship):
    folder, report = library.audited(library.specification(ship), library.BUNDLED)
    source = folder / "near.glb"
    check(sha256(source.read_bytes()).hexdigest() == report["near"]["sha256"], "Study changed")
    return source


def render(source, ship, folder):
    target = folder / (ship + ".png")
    library.blender("encyclopedia.py", [source, target, ship], target.with_suffix(".log"))
    return target


def blueprint(doc, blob, direction):
    # Transform the camera basis to glTF (+Y up, +Z bow).
    x, y, z = direction
    eye = np.array([x, z, -y], float)
    eye /= np.linalg.norm(eye)
    right = np.array([-y, 0, -x], float)
    right /= np.linalg.norm(right)
    basis = np.column_stack((right, np.cross(right, eye), eye))
    faces, pens = [], []
    for mesh in doc["meshes"]:
        for part in mesh["primitives"]:
            position = part["attributes"]["POSITION"]
            vertices = np.asarray(accessor(doc, blob, position, "VEC3")) @ basis
            ids = np.asarray(accessor(doc, blob, part["indices"], "SCALAR")).reshape(-1, 3)
            faces.append(vertices[ids])
            pens.append(np.full(len(ids), part["material"], np.int32))

    triangles = np.vstack(faces)
    low, high = triangles.min((0, 1)), triangles.max((0, 1))
    # Plotter coordinates span 256 units. Leave 7% clear on each side.
    triangles -= (low + high) / 2
    triangles *= 220 / max((high - low)[:2])
    triangles += (128, 128, 1 - triangles[:, :, 2].min())
    field = plotter.rasterize(triangles, np.concatenate(pens), plotter.SIZE)
    depth, inside, edges, rim = plotter.strokes(field)

    def reduce_layer(layer):
        return Image.fromarray((255 * layer).astype("uint8")).resize((512, 512), Image.Resampling.LANCZOS)

    lines = reduce_layer(np.maximum(edges * 0.83, rim))
    glow = np.asarray(lines.filter(ImageFilter.GaussianBlur(2))) / 255
    relief = np.asarray(reduce_layer(inside * (0.35 + 0.65 * depth / depth.max()))) / 255
    row, col = np.indices((512, 512))
    grid = ((row % 32 == 0) | (col % 32 == 0)) * 0.08 + (row % 3 == 0) * 0.035
    rgb = (1 + grid[..., None]) * (8, 34, 83)
    rgb += relief[..., None] * (0, 18, 41) + glow[..., None] * (30, 94, 132)
    rgb += np.asarray(lines)[..., None] / 255 * (170, 194, 186)
    return Image.fromarray(rgb.clip(0, 255).astype("uint8"))


def beauty(foreground, tint, seed):
    """Layer a seeded, multi-scale cloud field and stars behind the Cycles alpha."""
    rng = np.random.default_rng(seed)
    y, x = np.indices((512, 512))
    cloud = np.zeros_like(x, dtype=float)
    for level in range(8):
        size = 4 << level
        noise = rng.standard_normal((size, size)).astype("float32")
        cloud += (
            np.asarray(Image.fromarray(noise).resize((512, 512), Image.Resampling.BICUBIC)) * 0.62**level
        )
    band = np.exp(-(((y - 390 + 0.56 * x + 34 * cloud) / 155) ** 2))
    dust = band * np.clip(0.46 + cloud * 0.23, 0, 1.4)
    rgb = (2, 3, 8) + dust[..., None] * tint
    for _ in range(630):
        i, j = rng.integers(1, 511, 2)
        flux = rng.power(0.45) * 176
        rgb[i, j] += flux * np.array([0.84, 0.91, 1])
        rgb[i - 1 : i + 2, j - 1 : j + 2] += flux * 0.09
    background = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
    with Image.open(foreground) as hull:
        left, top, right, bottom = hull.getchannel("A").getbbox()
        check(min(left, top, 512 - right, 512 - bottom) >= 20, "Clipped hull")
        background.paste(hull, mask=hull.getchannel("A"))
    return background


def contact_sheet(prefix):
    sheet = Image.new("RGB", (6 * 256, 4 * 280), "#040812")
    draw = ImageDraw.Draw(sheet)
    for index, ship in enumerate(VIEWS):
        x, y = index % 6 * 256, index // 6 * 280
        with Image.open(OUTPUT / f"{prefix}_{ship}.png") as plate:
            sheet.paste(plate.resize((256, 256), Image.Resampling.LANCZOS), (x, y))
        draw.text((x + 8, y + 260), ship, fill="#a4cbef")
    sheet.save(PREVIEW / f"{prefix}_sheet.png")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=PREVIEW) as tmp:
        for index, (ship, (direction, tint)) in enumerate(VIEWS.items()):
            print(ship, flush=True)
            source = verified(ship)
            plan = blueprint(*unpack_glb(source.read_bytes()), direction)
            plan.save(OUTPUT / f"a_{ship}.png")
            foreground = render(source, ship, Path(tmp))
            beauty(foreground, tint, index).save(OUTPUT / f"b_{ship}.png")
    for prefix in "ab":
        contact_sheet(prefix)


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        blender_worker()
    else:
        main()
