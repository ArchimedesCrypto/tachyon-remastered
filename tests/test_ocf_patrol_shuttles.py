"""Patrol, Bora and shuttle study contract, compiled transport, privacy and optional retail checks."""

from pathlib import Path
import os
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.probe import unpack_glb
from tools.studio import contract, ocf_patrol_shuttles as fleet, ocf_probe, scrub


def map_sizes(directory):
    doc, binary = unpack_glb((directory / "near.glb").read_bytes())
    for image in doc["images"]:
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        yield contract.png_size(binary[start : start + view["byteLength"]], 1024)


class PatrolShuttles(unittest.TestCase):
    def test_designs_and_levels(self):
        self.assertEqual(
            set(fleet.FLEET),
            {
                "star_patrol_capital",
                "valiant_fighter",
                "armon_patroli",
                "bora_leviathan",
                "shuttle_medium",
                "baronial_shuttle",
                "shuttle_small",
            },
        )
        for key in fleet.FLEET:
            with self.subTest(ship=key):
                spec = contract.read_design(fleet.ROOT / "art" / (key + ".json"))
                self.assertEqual((spec["id"], spec["revision"]), (key, "r01"))
                stats = contract.verify_pair(fleet.folder(key), spec)
                for level in stats.values():
                    self.assertEqual(level["batches"], len(spec["required_materials"]))
                    extent = np.subtract(level["maximum"], level["minimum"])
                    np.testing.assert_allclose(extent, spec["bounds_m"], atol=0.0015, rtol=0)

    def test_reader(self):
        # Capital hulls exceed the +/-32 frame, so both levels share one binary scale.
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
                    units = {"star_patrol_capital": 32, "valiant_fighter": 16, "armon_patroli": 8}
                    self.assertEqual(unit, units.get(key, 1))
                    # Every map ships at its authored size, without reduction.
                    self.assertEqual(max(max(size) for size in map_sizes(directory)), 1024)
                    self.assertLessEqual(len(packet), model.MAX_PAYLOAD)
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
