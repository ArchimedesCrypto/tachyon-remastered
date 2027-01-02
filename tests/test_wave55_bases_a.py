"""Wave 55 industrial/Hera offline acceptance. No registry or game writes."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.probe import accessor, unpack_glb
from tools.studio import library, ocf_probe as probe, ocf_wave55_bases_a as bases

PADS = {
    "pirate_landing_platform": ((0, 0, 0), (36, 228, 24)),
    "independent_construction": ((497.044189, 529.361053, -121.316727), (248, 180, 20)),
}


def study(name):
    return library.location(bases.specification(name), library.BUNDLED)


def batch(doc, blob, finish):
    mesh = next(m for m in doc["meshes"] if m["name"].endswith("." + finish))
    (p,) = mesh["primitives"]
    points = np.array(accessor(doc, blob, p["attributes"]["POSITION"], "VEC3"))
    indices = np.array(accessor(doc, blob, p["indices"], "SCALAR"))
    return points[indices.reshape(-1, 3)] * bases.SCALE


def rgba(doc, blob, slot):
    image = doc["images"][doc["textures"][slot["index"]]["source"]]
    return np.frombuffer(
        model.pixels(doc, blob, image), np.uint8, offset=model.IMAGE.size
    ).reshape(-1, 4)


class Wave55BasesA(unittest.TestCase):
    def test_deliverables_and_surfaces(self):
        for name in bases.STATIONS:
            out = study(name)
            with self.subTest(name=name):
                self.assertTrue((out / "source.blend").is_file())
                for plate in ("review", "plan", "turnaround", "sheet"):
                    with Image.open(out / (plate + ".png")) as im:
                        self.assertEqual(im.size, (3840, 2160))
                        self.assertFalse(im.text)
                        im.load()
            for level in ("near", "far"):
                with self.subTest(name=name, level=level):
                    doc, blob = unpack_glb((out / (level + ".glb")).read_bytes())
                    self.assertLessEqual(len(doc["images"]), 16)
                    self.assertLessEqual(len(doc["meshes"]), 32)
                    surfaces = 0
                    for mat in doc["materials"]:
                        pbr = mat["pbrMetallicRoughness"]
                        if "metallicRoughnessTexture" in pbr:
                            mr = rgba(doc, blob, pbr["metallicRoughnessTexture"])
                            self.assertTrue(
                                (np.ptp(mr[:, 1:3], axis=0) > 20).all(), mat["name"]
                            )
                            surfaces += 1
                        if mat["name"] == "Glass" and name == "galspan_space_station":
                            r, g, b, _ = pbr["baseColorFactor"]
                            self.assertTrue(0.2 < r < g < b and b > 0.75)
                            self.assertGreater(mat["emissiveFactor"][2], 0.25)
                    self.assertGreaterEqual(surfaces, 3)

    def test_docking_lights(self):
        for name, (origin, color) in PADS.items():
            for level in ("near", "far"):
                with self.subTest(name=name, level=level):
                    doc, blob = unpack_glb(
                        (study(name) / (level + ".glb")).read_bytes()
                    )
                    signal = next(m for m in doc["materials"] if m["name"] == "Signal")
                    self.assertEqual(
                        tuple(rgba(doc, blob, signal["emissiveTexture"])[0, :3]), color
                    )
                    tris = batch(doc, blob, "Signal") - origin
                    deck = tris[
                        (np.abs(tris[:, :, 1] - 31.867462) < 0.0002).all(axis=1)
                    ]
                    # Every measured bend, both arms, and the empty inside quadrant.
                    for x, z, u, v in [
                        (-23.30144, -48.07741, 1, 1),
                        (23.21288, -48.07741, -1, 1),
                        (-23.30144, 47.73254, 1, -1),
                        (23.21288, 47.73254, -1, -1),
                        (-48.32485, -1.24181, 1, -1),
                        (48.14122, -1.24181, -1, -1),
                        (-48.32485, 1.23291, 1, 1),
                        (48.14122, 1.23291, -1, 1),
                    ]:
                        for dx, dz, lit in [
                            (0, 0, True),
                            (11, 0, True),
                            (0, 10, True),
                            (10, 10, False),
                        ]:
                            delta = deck[:, :, [0, 2]] - [x + u * dx, z + v * dz]
                            a, b = delta.transpose(2, 0, 1)
                            cross = a * np.roll(b, 1, axis=1) - b * np.roll(
                                a, 1, axis=1
                            )
                            self.assertEqual(
                                bool(((cross >= 0).all(1) | (cross <= 0).all(1)).any()),
                                lit,
                            )
        for level in ("near", "far"):
            doc, blob = unpack_glb(
                (study("galspan_space_station") / (level + ".glb")).read_bytes()
            )
            lamps = batch(doc, blob, "Drive")
            faces = lamps[(abs(lamps[:, :, 1] - 334.2059) < 0.0002).all(1)]
            self.assertEqual(len(faces), 24 * 2)

    def test_silhouettes(self):
        try:
            with probe.retail():
                pass
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        for name in bases.STATIONS:
            parts = bases.survey(name)
            ref = probe.triangles(parts)
            for level in ("near", "far"):
                with self.subTest(name=name, level=level):
                    tris = (
                        probe.glb_triangles(study(name) / (level + ".glb"))
                        * bases.SCALE
                    )
                    scores = probe.scores(ref, tris)
                    print(name, level, scores)
                    self.assertGreaterEqual(min(scores.values()), 0.90)
                    for f in (np.min, np.max):
                        np.testing.assert_allclose(
                            f(tris, (0, 1)), f(ref, (0, 1)), atol=0.01
                        )

    def test_packet_reader(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader = Path(tmp) / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            packet = Path(tmp) / "study.pack"
            for name in bases.STATIONS:
                with self.subTest(name=name):
                    spec = bases.specification(name)
                    # Supply just the design lookup before the shared catalog lands.
                    with patch.object(library, "specification", return_value=spec):
                        _, data = model.pack(name, library.BUNDLED)
                    self.assertLess(len(data), 32 * 1024**2)
                    packet.write_bytes(data)
                    run = subprocess.run(
                        [reader, packet.name],
                        cwd=tmp,
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    maps, threshold, near, far = map(int, run.stdout.split())
                    self.assertEqual(threshold, spec["levels"][0]["min_height_px"])
                    self.assertLessEqual(maps, 16)
                    self.assertLessEqual(near, 120000)
                    self.assertLessEqual(far, 9000)
                    print(name, near, far, len(data), maps)
