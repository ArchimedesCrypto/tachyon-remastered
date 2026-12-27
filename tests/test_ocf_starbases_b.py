"""Offline study contract and optional read-only retail measurements."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.probe import unpack_glb
from tools.studio import library, ocf_probe, ocf_starbases_b as stations, scrub

EXPECTED = {
    "colony_station": "COLONY1",
    "frontier_starbase": "SBASE_F",
    "mystery_starbase": "SBASE_M",
    "singularity_array": "CASARRAY",
}


def directory(name):
    return library.ROOT / "assets" / "studies" / name / "r01"


@lru_cache(maxsize=4)
def validated(name):
    return library.audited(library.specification(name), library.BUNDLED)


def clearance(tris, point, axis):
    """Nearest walls bounding a point along a transverse or vertical line."""
    for i in range(3):
        if i != axis:
            row = tris[:, :, i]
            tris = tris[(row.min(1) <= point[i]) & (row.max(1) >= point[i])]
    a, b, c = tris.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    valid = np.abs(normal[:, axis]) > 1e-7
    t = ((a - point) * normal).sum(1)[valid] / normal[valid, axis]
    hit = np.array(point) + t[:, None] * np.eye(3)[axis]
    for u, v in ((a, b), (b, c), (c, a)):
        edge = np.cross((v - u)[valid], hit - u[valid])
        inside = (edge * normal[valid]).sum(1) >= -1e-6
        t[~inside] = np.nan
    return t[t < 0].max(), t[t > 0].min()


class Starbases(unittest.TestCase):
    def test_specs_and_pbr(self):
        self.assertEqual(stations.STATIONS, EXPECTED)
        for name, stem in EXPECTED.items():
            with self.subTest(study=name):
                spec = library.specification(name)
                self.assertEqual(spec["reference"], stem + ".OCF")
                self.assertEqual(spec["revision"], "r01")
                self.assertEqual(spec["ocf_units_per_m"], stations.SCALE)
                folder, stats = validated(name)
                for level in stats.values():
                    self.assertLessEqual(level["batches"], 12)
                    self.assertGreaterEqual(min(level["minimum"]), -32)
                    self.assertLessEqual(max(level["maximum"]), 32)
                doc, blob = unpack_glb((folder / "near.glb").read_bytes())
                surfaces = [
                    img for img in doc["images"] if img["name"].endswith(" surface")
                ]
                self.assertEqual(len(surfaces), 3)
                for image in surfaces:
                    view = doc["bufferViews"][image["bufferView"]]
                    offset = view.get("byteOffset", 0)
                    with Image.open(
                        BytesIO(blob[offset : offset + view["byteLength"]])
                    ) as pixels:
                        for lo, hi in pixels.getextrema()[1:3]:
                            self.assertLess(lo, hi, image["name"])

    def test_cpp_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader = Path(tmp) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            path = Path(tmp) / "station.shp"
            for name in EXPECTED:
                with self.subTest(study=name):
                    spec = library.specification(name)
                    folder, stats = validated(name)
                    packet = model.encode(spec, folder, stats)
                    self.assertLess(len(packet), 32 * 1024**2)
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

    def test_retail_views_and_docks(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with ocf_probe.retail() as entries:
            for name, stem in EXPECTED.items():
                spec = library.specification(name)
                self.assertEqual(ocf_probe.summary(entries, stem)[1], spec["reference"])
                parts = ocf_probe.assemble(entries, spec["reference"])
                ref = ocf_probe.triangles(parts)
                docks = [p for p in parts.values() if "DOCK" in p["fields"]]
                self.assertEqual(len(docks), int(stem in ("SBASE_F", "SBASE_M")))
                scale = spec["ocf_units_per_m"]
                if docks:
                    pos = np.array(spec["anchors"]["dock.approach"])[[0, 2, 1]] * [
                        1,
                        1,
                        -1,
                    ]
                    np.testing.assert_allclose(
                        pos * scale, docks[0]["sockets"][1], atol=1e-4
                    )
                for lod in ("near", "far"):
                    with self.subTest(study=name, lod=lod):
                        candidate = (
                            ocf_probe.glb_triangles(directory(name) / (lod + ".glb"))
                            * scale
                        )
                        scores = ocf_probe.scores(ref, candidate)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        minimum = {"SBASE_F": 0.94, "SBASE_M": 0.93}.get(stem, 0.90)
                        self.assertGreaterEqual(min(scores.values()), minimum, scores)
                        if docks:
                            # Check the guide lights, flared entrance, then the
                            # enclosed extension on the Outworlds station.
                            depths = [420, 505, 540, 575, 610, 622]
                            if stem == "SBASE_M":
                                depths.extend([700, 800, 900])
                            for z in depths:
                                for y, axis in ((234, 0), (254, 0), (275, 0), (254, 1)):
                                    point = [1.84, y, z]
                                    actual = clearance(candidate, point, axis)
                                    retail = clearance(ref, point, axis)
                                    np.testing.assert_allclose(actual, retail, atol=0.5)
                                    # A small outward allowance is fine on either wall.
                                    self.assertLessEqual(actual[0], retail[0])
                                    self.assertGreaterEqual(actual[1], retail[1])
