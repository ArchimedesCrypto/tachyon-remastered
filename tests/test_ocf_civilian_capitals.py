"""Civilian capital contract, compiled transport, privacy and optional retail checks."""

from pathlib import Path
import os
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model, registry
from tools.studio import contract, ocf_civilian_capitals as fleet, ocf_probe, scrub

UNITS = {
    "haven": 16,
    "science_vessel": 8,
    "luxury_liner": 16,
    "light_freighter": 2,
    "heavy_freighter": 4,
    "tycho_brahe": 8,
    "deliverance": 16,
}


class CivilianCapitals(unittest.TestCase):
    def test_designs_and_levels(self):
        self.assertEqual(
            set(fleet.FLEET),
            {
                "haven",
                "science_vessel",
                "luxury_liner",
                "light_freighter",
                "heavy_freighter",
                "tycho_brahe",
                "deliverance",
            },
        )
        for key in fleet.FLEET:
            with self.subTest(ship=key):
                spec = contract.read_design(fleet.ROOT / "art" / (key + ".json"))
                self.assertEqual((spec["id"], spec["revision"]), (key, "r01"))
                stats = contract.verify_pair(fleet.folder(key), spec)
                self.assertLessEqual(stats["near"]["triangles"], 120000)
                for level in stats.values():
                    self.assertEqual(level["batches"], 11 if key == "haven" else 9)
                    extent = np.subtract(level["maximum"], level["minimum"])
                    np.testing.assert_allclose(extent, spec["bounds_m"], atol=0.004, rtol=0)

    def test_reader(self):
        # Metre-scale hulls need the registry's common binary scale, but every map
        # has to survive at its authored size.
        with tempfile.TemporaryDirectory() as work:
            reader = Path(work) / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            path = Path(work) / "fleet.shp"
            for key in fleet.FLEET:
                with self.subTest(ship=key):
                    directory = fleet.folder(key)
                    spec = contract.read_design(fleet.ROOT / "art" / (key + ".json"))
                    stats = contract.verify_pair(directory, spec)
                    packet, unit = fleet.pack(spec, directory, stats)
                    self.assertEqual(unit, UNITS[key])
                    self.assertFalse(registry._reductions(key, stats))
                    self.assertLess(len(packet), model.MAX_PAYLOAD)
                    path.write_bytes(packet)
                    result = subprocess.check_output([reader, path], timeout=30)
                    self.assertEqual(
                        tuple(map(int, result.split())),
                        (
                            len(stats["near"]["textures"]),
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ),
                    )

    def test_clean_studies(self):
        sources = []
        for key in fleet.FLEET:
            with self.subTest(ship=key):
                directory = fleet.folder(key)
                sources.append(directory / "source.blend")
                with Image.open(directory / "review.png", formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(image.size, (3840, 2160))
                    self.assertEqual(image.mode, "RGB")
                    self.assertEqual(image.info, {})
                paths = [fleet.ROOT / "art" / (key + ".json")]
                paths.extend(
                    directory / name for name in ("source.blend", "near.glb", "far.glb", "review.png")
                )
                for path in paths:
                    self.assertEqual(
                        list(scrub.findings(path.relative_to(fleet.ROOT), scrub.contents(path))),
                        [],
                        path,
                    )
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])

    def test_retail_dimensions_and_silhouettes(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with ocf_probe.retail() as entries:
            for key in fleet.FLEET:
                ref = ocf_probe.triangles(fleet.reference(entries, key))
                spec = contract.read_design(fleet.ROOT / "art" / (key + ".json"))
                np.testing.assert_allclose(
                    spec["bounds_m"], np.ptp(ref, axis=(0, 1)), atol=0.001, rtol=0
                )
                for level in ("near", "far"):
                    with self.subTest(ship=key, level=level):
                        tris = ocf_probe.glb_triangles(fleet.folder(key) / (level + ".glb"))
                        scores = ocf_probe.scores(ref, tris)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(min(scores.values()), 0.90, scores)
                        self.assertGreaterEqual(sum(scores.values()) / 4, 0.90, scores)
