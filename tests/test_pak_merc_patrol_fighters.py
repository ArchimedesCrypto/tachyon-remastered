"""Offline study contract and optional read-only retail measurements."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile
import unittest

from PIL import Image

from tachyon.inventory import locate
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.probe import unpack_glb
from tools.studio import library, ocf_probe, pak_merc_patrol_fighters as fighters, scrub

EXPECTED = {
    "manta_fighter": "MANTA",
    "merc_piranha": "PIRANHA",
    "merc_dart": "DART",
    "merc_corvus": "CORVUS",
    "star_patrol_enforcer": "SOLPATRL",
    "hajod_fighter": "HAJOD1",
    "bora_dagger": "TERMITE",
}


def directory(name):
    return library.ROOT / "assets" / "studies" / name / "r01"


@lru_cache(maxsize=7)
def validated(name):
    return library.audited(library.specification(name), library.BUNDLED)


class MercPatrolFighters(unittest.TestCase):
    def test_specs_and_pbr(self):
        self.assertEqual(fighters.FIGHTERS, EXPECTED)
        for name, stem in EXPECTED.items():
            with self.subTest(study=name):
                spec = library.specification(name)
                self.assertEqual(spec["reference"], stem + ".PAK")
                self.assertEqual(spec["revision"], "r01")
                folder, stats = validated(name)
                for level in stats.values():
                    for key in ("Ceramic", "Titanium", "Lagoon"):
                        atlas = level["textures"][key + " panels"]
                        self.assertEqual(
                            (atlas["width"], atlas["height"]), (1024, 1024)
                        )
                    self.assertEqual(level["batches"], len(spec["required_materials"]))
                    self.assertGreaterEqual(min(level["minimum"]), -32)
                    self.assertLessEqual(max(level["maximum"]), 32)
                doc, blob = unpack_glb((folder / "near.glb").read_bytes())
                surfaces = [
                    img for img in doc["images"] if img["name"].endswith(" surface")
                ]
                self.assertEqual(
                    len(surfaces), 3 + ("Vermilion" in spec["required_materials"])
                )
                for image in surfaces:
                    view = doc["bufferViews"][image["bufferView"]]
                    offset = view.get("byteOffset", 0)
                    with Image.open(
                        BytesIO(blob[offset : offset + view["byteLength"]])
                    ) as pixels:
                        self.assertEqual(pixels.size, (512, 512))
                        for lo, hi in pixels.getextrema()[1:3]:
                            self.assertLess(lo, hi, image["name"])

    def test_cpp_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader = Path(tmp) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            path = Path(tmp) / "fighter.shp"
            for name in EXPECTED:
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
                    maps, threshold, near, far = map(
                        int, subprocess.check_output([reader, path], timeout=30).split()
                    )
                    self.assertEqual(maps, len(stats["near"]["textures"]))
                    self.assertEqual(threshold, spec["levels"][0]["min_height_px"])
                    self.assertEqual(
                        (near, far),
                        (stats["near"]["triangles"], stats["far"]["triangles"]),
                    )

    def test_reviews_and_privacy(self):
        sources = []
        for name in EXPECTED:
            folder = directory(name)
            sources.append(folder / "source.blend")
            with self.subTest(study=name):
                with Image.open(folder / "review.png", formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(image.size, (3840, 2160))
                    self.assertEqual(image.mode, "RGB")
                    self.assertFalse(image.info)
                paths = [
                    folder / file
                    for file in ("near.glb", "far.glb", "review.png", "source.blend")
                ]
                for path in paths + [library.ROOT / "art" / (name + ".json")]:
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

    def test_retail_views(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with ocf_probe.retail() as entries:
            for name, stem in EXPECTED.items():
                ref = ocf_probe.triangles(fighters.reference(entries, stem))
                for lod in ("near", "far"):
                    with self.subTest(study=name, lod=lod):
                        candidate = ocf_probe.glb_triangles(
                            directory(name) / (lod + ".glb")
                        )
                        scores = ocf_probe.scores(ref, candidate, width=2048)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(min(scores.values()), 0.90, scores)
