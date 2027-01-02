"""Offline acceptance checks for the 18 individual field rocks."""

from io import BytesIO
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model, registry
from tools.probe import accessor, unpack_glb
from tools.studio import asteroid_fields as fields, library, scrub


FAMILIES = {
    "rust": ("field_a", "brown", "field_i"),
    "olive": ("field_b", "field_f", "green"),
    "ash": ("grey", "field_e", "field_h", "field_k", "field_n"),
    "gravity": ("gravity_1", "gravity_2", "gravity_3"),
    "ice": ("ice", "ice_2"),
    "quartz": ("crystal_7",),
    "beryl": ("crystal_8",),
}


def pixels(doc, blob, slot):
    source = doc["textures"][slot["index"]]["source"]
    view = doc["bufferViews"][doc["images"][source]["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(BytesIO(blob[start : start + view["byteLength"]])) as image:
        return np.array(image.convert("RGB"))


def normal_metrics(doc, blob):
    """Measure the mantle, excluding the intentionally sharp inclusion tips."""
    primitives = [mesh["primitives"][0] for mesh in doc["meshes"]]
    main = max(primitives, key=lambda p: doc["accessors"][p["indices"]]["count"])
    faces = np.asarray(accessor(doc, blob, main["indices"], "SCALAR")).reshape(-1, 3)

    def corners(key):
        return np.asarray(accessor(doc, blob, main["attributes"][key], "VEC3"))[faces]

    a, b, c = corners("POSITION").transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    area = np.linalg.norm(cross, axis=1)
    normals = corners("NORMAL")
    mean = normals.mean(axis=1)
    dot = np.sum(cross * mean, axis=1)
    flat = np.ptp(normals, axis=1).max(axis=1) < 1e-5
    poor = dot < 0.85 * area * np.linalg.norm(mean, axis=1)
    return flat.mean(), area[poor].sum() / area.sum(), area[dot < 0].sum() / area.sum()


class AsteroidUniformity(unittest.TestCase):
    def test_geology(self):
        self.assertCountEqual(
            fields.PRIMARY,
            ["asteroid_" + suffix for group in FAMILIES.values() for suffix in group],
        )
        for family, members in FAMILIES.items():
            colors = []
            for suffix in members:
                name = "asteroid_" + suffix
                spec = library.specification(name)
                self.assertEqual(spec["geology"]["stone"], family)
                folder = library.location(spec, library.BUNDLED)
                for level in ("near", "far"):
                    with self.subTest(name=name, level=level):
                        doc, blob = unpack_glb((folder / (level + ".glb")).read_bytes())
                        flat, poor, reversed_area = normal_metrics(doc, blob)
                        self.assertLess(flat, 0.10)
                        self.assertLess(poor, 0.04)
                        self.assertLess(reversed_area, 1e-6)
                        for mat in doc["materials"]:
                            key = mat["name"]
                            pbr = mat["pbrMetallicRoughness"]
                            mr = pixels(doc, blob, pbr["metallicRoughnessTexture"])
                            self.assertFalse(np.all(mr[:, :, 1:] == 255))
                            self.assertEqual(
                                mr[:, :, 2].max() * pbr.get("metallicFactor", 1), 0
                            )
                            rough = mr[:, :, 1] * (pbr.get("roughnessFactor", 1) / 255)
                            vein = family in {"ice", "beryl", "quartz"} and key in {
                                "Ceramic",
                                "Glass",
                                "Lagoon",
                            }
                            self.assertGreaterEqual(rough.min(), 0.58 if vein else 0.82)
                            self.assertLessEqual(rough.max(), 0.96)
                            if key in {"Stone", "Titanium"}:
                                rgb = pixels(doc, blob, pbr["baseColorTexture"])
                                self.assertEqual(rgb.shape, (1024, 1024, 3))
                                color = (
                                    rgb.mean((0, 1))
                                    * pbr.get("baseColorFactor", [1] * 4)[:3]
                                )
                                target = list(bytes.fromhex(fields.PALETTES[family][0]))
                                np.testing.assert_allclose(color, target, rtol=0.10)
                                colors.append(color)
            with self.subTest(family=family):
                self.assertLess(
                    (np.ptp(colors, axis=0) / np.min(colors, axis=0)).max(), 0.10
                )

    def test_pairs_and_full_map_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for name in fields.PRIMARY:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    self.assertEqual(
                        [lod["min_height_px"] for lod in spec["levels"]], [165, 0]
                    )
                    folder, stats = library.audited(spec, library.BUNDLED)
                    for level, low, high in (
                        ("near", 90000, 120000),
                        ("far", 8000, 9000),
                    ):
                        data = stats[level]
                        self.assertGreaterEqual(data["triangles"], low)
                        self.assertLessEqual(data["triangles"], high)
                        self.assertEqual(
                            [data["minimum"], data["maximum"]], spec["study_bounds_m"]
                        )
                    png = (folder / "review.png").read_bytes()
                    self.assertEqual(scrub.strip_png_text(png), png)
                    with Image.open(BytesIO(png)) as plate:
                        self.assertEqual(plate.size, (3840, 2160))
                        plate.verify()
                    self.assertEqual(registry._reductions(name, stats), ())
                    packet = model.encode(spec, folder, stats, half_size_maps=())
                    self.assertLess(len(packet), 32 * 1024**2)
                    path = root / "rock.pack"
                    path.write_bytes(packet)
                    output = subprocess.check_output(
                        [reader, path], cwd=root, timeout=30
                    )
                    self.assertEqual(
                        list(map(int, output.split())),
                        [
                            len(stats["near"]["textures"]),
                            165,
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )
