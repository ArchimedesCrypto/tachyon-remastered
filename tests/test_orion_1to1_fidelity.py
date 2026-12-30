"""Native geometry and LOD consistency checks for the bundled procedural Kite."""

from importlib.util import find_spec
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.probe import accessor, unpack_glb
from tools.studio import library


class KiteGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = library.specification("kite")
        cls.folder, cls.stats = library.audited(cls.spec, library.BUNDLED)

    def test_exported_sections(self):
        anchors = self.spec["anchors"]
        exhaust = {k: v for k, v in anchors.items() if k.startswith("exhaust.")}
        self.assertEqual(len(exhaust), 4)
        for level, limit in (("near", 120000), ("far", 9000)):
            with self.subTest(level=level):
                stats = self.stats[level]
                self.assertLessEqual(stats["triangles"], limit)
                for actual, expected in zip(
                    stats["minimum"] + stats["maximum"],
                    (-5.34, -1, -6.75, 6.26, 1.31, 11.62),
                ):
                    self.assertAlmostEqual(actual, expected, delta=0.01)
                doc, blob = unpack_glb((self.folder / f"{level}.glb").read_bytes())

                def points(finish):
                    mesh = next(m for m in doc["meshes"] if m["name"] == f"{level}.{finish}")
                    index = mesh["primitives"][0]["attributes"]["POSITION"]
                    return list(accessor(doc, blob, index, "VEC3"))

                steel = points("Titanium")
                self.assertTrue(any(x < -2 and z > 6 for x, y, z in steel))
                self.assertFalse(any(x > 2 and z > 6 for x, y, z in steel))
                self.assertTrue(any(x > 5.6 and z > 4 for x, y, z in steel))
                for axis, limits in zip(
                    zip(*points("Glass")), [(-0.2, 0.2), (0.49, 0.808), (4.16, 5.08)]
                ):
                    self.assertAlmostEqual(min(axis), limits[0], delta=0.002)
                    self.assertAlmostEqual(max(axis), limits[1], delta=0.002)
                ink = points("Ink")
                for side in ("port", "starboard"):
                    cx, end, cy = anchors[f"muzzle.{side}"]
                    rim = [
                        (x, y)
                        for x, y, z in ink
                        if abs(z + end) < 0.0001 and abs(x - cx) < 0.25 and abs(y - cy) < 0.06
                    ]
                    self.assertGreaterEqual(len(rim), 8)
                    for axis, center in zip(zip(*rim), (cx, cy)):
                        self.assertAlmostEqual((min(axis) + max(axis)) / 2, center, delta=0.001)
                self.assertTrue(all(z > -6 for x, y, z in points("Signal")))
                for name, (cx, end, cy) in exhaust.items():
                    lower = name.endswith(".lower")
                    self.assertEqual(end, 6.25 if lower else 6.75)
                    self.assertEqual(cx < 0, ".port" in name)
                    rim = [
                        (x, y)
                        for x, y, z in ink
                        if abs(z + end) < 0.0001 and x * cx > 0 and (not lower or y < -0.15)
                    ]
                    self.assertGreaterEqual(len(rim), 24)
                    for axis, center in zip(zip(*rim), (cx, cy)):
                        self.assertAlmostEqual((min(axis) + max(axis)) / 2, center, delta=0.002)
                        self.assertAlmostEqual(
                            (max(axis) - min(axis)) / 2,
                            0.17 if lower else 0.325,
                            delta=0.01,
                        )

    @unittest.skipUnless(find_spec("numpy"), "Requires NumPy")
    def test_open_intake(self):
        import numpy as np
        from tools.studio.ocf_probe import glb_triangles

        for level in ("near", "far"):
            faces = glb_triangles(self.folder / f"{level}.glb")
            a, b, c = faces.transpose(1, 0, 2)
            u, v = b - a, c - a
            det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
            valid = abs(det) > 1e-10

            def first_hit(x, height):
                # Cast from the bow along native -Z. Skip edge-on triangles.
                dx, dy = x - a[:, 0], height - a[:, 1]
                s = np.divide(dx * v[:, 1] - dy * v[:, 0], det, where=valid, out=np.zeros_like(det))
                t = np.divide(dy * u[:, 0] - dx * u[:, 1], det, where=valid, out=np.zeros_like(det))
                hit = valid & (s >= 0) & (t >= 0) & (s + t <= 1)
                return (a[:, 2] + s * u[:, 2] + t * v[:, 2])[hit].max()

            with self.subTest(level=level):
                for x in (-0.31, -0.10, 0.10, 0.31):
                    self.assertLess(first_hit(x, 1.075), -1.0)
                    self.assertGreater(first_hit(x, 1.25), -0.90)
                for x in (-0.21, 0, 0.21):
                    self.assertGreater(first_hit(x, 1.075), -0.90)

    @unittest.skipUnless(find_spec("cv2") and find_spec("numpy"), "Requires OpenCV and NumPy")
    def test_lod_silhouettes(self):
        from tools.studio import ocf_probe

        near, far = (
            ocf_probe.glb_triangles(self.folder / f"{level}.glb") for level in ("near", "far")
        )
        for view, direction in dict(ocf_probe.VIEWS, rear=(0, 0, -1)).items():
            with self.subTest(view=view):
                camera = ocf_probe.frame(near, direction)
                a, b = (ocf_probe.mask(mesh, camera, 2048) for mesh in (near, far))
                self.assertGreaterEqual((a & b).sum() / (a | b).sum(), 0.98)

    def test_full_resolution_driver_packet(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            path = Path(work) / "kite.shp"
            path.write_bytes(model.pack("kite", library.BUNDLED)[1])
            result = subprocess.check_output([exe, path], timeout=30)
            self.assertEqual(
                list(map(int, result.split())),
                [
                    6,
                    180,
                    self.stats["near"]["triangles"],
                    self.stats["far"]["triangles"],
                ],
            )
