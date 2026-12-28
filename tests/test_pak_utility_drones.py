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
from tools.studio import library, ocf_probe, pak_utility_drones as drones, scrub

EXPECTED = {
    "tns_inquirer": "INQUIRER",
    "bora_miner": "DRONE",
    "worker_drone": "BOTA",
    "cassitor_drone": "BOTB",
    "spy_probe": "SAT1",
    "comms_satellite": "SENSORBX",
}


def directory(name):
    return library.ROOT / "assets" / "studies" / name / "r01"


@lru_cache(maxsize=6)
def validated(name):
    return library.audited(library.specification(name), library.BUNDLED)


class UtilityDrones(unittest.TestCase):
    def test_specs_and_pbr(self):
        self.assertEqual(drones.CRAFT, EXPECTED)
        for name, stem in EXPECTED.items():
            with self.subTest(study=name):
                spec = library.specification(name)
                self.assertEqual(spec["reference"], stem + ".PAK")
                self.assertEqual(spec["revision"], "r01")
                self.assertEqual(spec["ocf_units_per_m"], 1)
                folder, stats = validated(name)
                for level in stats.values():
                    self.assertEqual(level["batches"], 9)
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

    def test_drone_finishes(self):
        for name in ("worker_drone", "cassitor_drone", "bora_miner"):
            for lod in ("near", "far"):
                with self.subTest(study=name, lod=lod):
                    doc, blob = unpack_glb(
                        (directory(name) / f"{lod}.glb").read_bytes()
                    )
                    mats = {m["name"]: m for m in doc["materials"]}
                    self.assertEqual(
                        {k for k, m in mats.items() if "emissiveTexture" in m},
                        {"Drive", "Signal"},
                    )

                    def pixels(slot):
                        image = doc["images"][doc["textures"][slot["index"]]["source"]]
                        view = doc["bufferViews"][image["bufferView"]]
                        start = view.get("byteOffset", 0)
                        with Image.open(
                            BytesIO(blob[start : start + view["byteLength"]])
                        ) as im:
                            return np.asarray(im.convert("RGB"))

                    for key in ("Titanium", "Ceramic", "Brass", "Ochre"):
                        pbr = mats[key]["pbrMetallicRoughness"]
                        surface = pixels(pbr["metallicRoughnessTexture"])
                        for channel in (1, 2):
                            self.assertGreater(np.ptp(surface[:, :, channel]), 0, key)

                    # The warning paint should alternate in both directions.
                    paint = pixels(
                        mats["Ochre"]["pbrMetallicRoughness"]["baseColorTexture"]
                    )
                    for scan in (paint[0], paint[:, 0]):
                        r, g, b = scan.T
                        self.assertGreater(
                            ((r > 140) & (g > 110) & (b < 90)).mean(), 0.33
                        )
                        self.assertGreater((scan.max(axis=1) < 65).mean(), 0.33)

    def test_cpp_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader = Path(tmp) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            path = Path(tmp) / "utility.shp"
            for name in EXPECTED:
                with self.subTest(study=name):
                    spec = library.specification(name)
                    folder, stats = validated(name)
                    packet = model.encode(spec, folder, stats)
                    self.assertLessEqual(len(packet), 32 * 1024**2)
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
                spec = library.specification(name)
                parts = drones.assembly(entries, stem + ".PAK")
                ref = ocf_probe.triangles(parts)
                measurements = list(drones.measure(parts))
                for lod in ("near", "far"):
                    with self.subTest(study=name, lod=lod):
                        kit = drones.build(
                            measurements, lod == "near", spec["ocf_units_per_m"]
                        )
                        triangles = sum(
                            len(face) - 2
                            for body in kit.bodies.values()
                            for face in body.faces
                        )
                        self.assertEqual(
                            triangles, validated(name)[1][lod]["triangles"]
                        )
                        candidate = (
                            ocf_probe.glb_triangles(directory(name) / (lod + ".glb"))
                            * spec["ocf_units_per_m"]
                        )
                        scores = ocf_probe.scores(ref, candidate, width=2048)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(min(scores.values()), 0.90, scores)
