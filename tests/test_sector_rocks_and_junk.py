"""Exported sector studies, including optional read-only local silhouette checks."""

from functools import lru_cache
from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image

from tachyon.inventory import locate
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.probe import unpack_glb
from tools.studio import library, ocf_probe, scrub, sector_rocks_and_junk as sector


@lru_cache(maxsize=14)
def validated(name):
    return library.audited(library.specification(name), library.BUNDLED)


class SectorStudies(unittest.TestCase):
    def test_studies(self):
        expected = {
            "asteroid_belt_cluster": "ROIDBELT.PAK",
            "asteroid_city_tunnel": "BGROID.OCF",
            "asteroid_crystal_7": "CROID7.PAK",
            "asteroid_crystal_8": "CROID8.PAK",
            **{f"asteroid_gravity_{j}": f"MPGROID{j}.PAK" for j in (1, 2, 3)},
            **{f"space_junk_{j:02}": f"JNK{j:02}.PAK" for j in (3, 4, 5, 7, 8, 9, 10)},
        }
        self.assertEqual(sector.TARGETS, expected)
        for name, reference in expected.items():
            with self.subTest(study=name):
                spec = library.specification(name)
                self.assertEqual(spec["reference"], reference)
                self.assertEqual(spec["revision"], "r01")
                folder, stats = validated(name)
                self.assertGreater(
                    stats["near"]["triangles"], stats["far"]["triangles"]
                )
                for level in stats:
                    doc, _ = unpack_glb((folder / (level + ".glb")).read_bytes())
                    for material in doc["materials"]:
                        if material["name"] in ("Drive", "Signal"):
                            self.assertIn("emissiveTexture", material)
                        else:
                            pbr = material["pbrMetallicRoughness"]
                            self.assertIn("baseColorTexture", pbr)
                            self.assertIn("metallicRoughnessTexture", pbr)

    def test_cpp_reader_and_full_maps(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader = Path(tmp) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            path = Path(tmp) / "sector.shp"
            for name in sector.TARGETS:
                with self.subTest(study=name):
                    spec = library.specification(name)
                    folder, stats = validated(name)
                    packet = model.encode(spec, folder, stats)
                    self.assertLess(len(packet), 32 * 1024**2)
                    offset = model.HEADER.size + model.META.size
                    doc, _ = unpack_glb((folder / "near.glb").read_bytes())
                    for image in doc["images"]:
                        dims = stats["near"]["textures"][image["name"]]
                        w, h = model.IMAGE.unpack_from(packet, offset)
                        self.assertEqual((w, h), (dims["width"], dims["height"]))
                        offset += model.IMAGE.size + 4 * w * h
                    path.write_bytes(packet)
                    result = subprocess.check_output([reader, path], timeout=30)
                    self.assertEqual(
                        list(map(int, result.split())),
                        [
                            len(doc["images"]),
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_source_and_reviews(self):
        sources = []
        for name in sector.TARGETS:
            with self.subTest(study=name):
                folder, _ = validated(name)
                sources.append(folder / "source.blend")
                with Image.open(folder / "review.png", formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(image.size, (3840, 2160))
                    self.assertEqual(image.mode, "RGB")
                    self.assertFalse(image.info)
                for path in [
                    library.ROOT / "art" / (name + ".json"),
                    *folder.iterdir(),
                ]:
                    self.assertEqual(
                        list(
                            scrub.findings(
                                path.relative_to(library.ROOT), scrub.contents(path)
                            )
                        ),
                        [],
                        path.name,
                    )
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])

    def test_exported_silhouettes(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with ocf_probe.retail() as entries:
            for name in sector.TARGETS:
                parts = sector.reference(entries, name)
                self.assertEqual(len(parts), 5 if name == sector.CITY else 1)
                ref = ocf_probe.triangles(parts)
                folder, _ = validated(name)
                for level in ("near", "far"):
                    with self.subTest(study=name, level=level):
                        candidate = ocf_probe.glb_triangles(folder / (level + ".glb"))
                        candidate *= library.specification(name)["ocf_units_per_m"]
                        scores = ocf_probe.scores(ref, candidate, width=2048)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(min(scores.values()), 0.90, scores)
