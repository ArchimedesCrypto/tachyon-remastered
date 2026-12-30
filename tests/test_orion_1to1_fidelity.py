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
                    (-5.34, -1, -6.75, 6.26, 1.329, 11.62),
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
                    zip(*points("Glass")), [(-0.22, 0.22), (0.49, 0.883), (3.63, 5.08)]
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
    def test_canopy_and_scoop_profile(self):
        import numpy as np
        from tools.studio.ocf_probe import glb_triangles

        # Millimetres aft and up. Keep the deck and the open lip discontinuous.
        stations = [
            (-5080, 574), (-4930, 612), (-4670, 691), (-4380, 763), (-4030, 847),
            (-3630, 883), (-3480, 897), (-3000, 934), (-2350, 984), (-1500, 966),
            (-800, 952), (-150, 938), (440, 919), (844, 903), (845, 1329), (860, 1328),
        ]
        aft = np.arange(-5080, 861)
        expected = np.interp(aft, *zip(*stations))
        for level in ("near", "far"):
            faces = glb_triangles(self.folder / f"{level}.glb")
            # Cast vertical rays only against triangles crossing the center plane.
            x = faces[:, :, 0]
            a, b, c = faces[(x.min(1) <= 0) & (x.max(1) >= 0)].transpose(1, 0, 2)
            u, v = b - a, c - a
            det = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]

            def crown(y):
                with np.errstate(divide="ignore", invalid="ignore"):
                    dz = -y / 1000 - a[:, 2]
                    s = (-a[:, 0] * v[:, 2] - dz * v[:, 0]) / det
                    t = (u[:, 0] * dz + a[:, 0] * u[:, 2]) / det
                    hit = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1.000001)
                    return 1000 * (a[:, 1] + s * u[:, 1] + t * v[:, 1])[hit].max()

            with self.subTest(level=level):
                profile = np.array([crown(y) for y in aft])
                np.testing.assert_allclose(profile, expected, atol=15, rtol=0)
                self.assertGreaterEqual(np.diff(profile[aft <= -2350]).min(), -0.01)

    @unittest.skipUnless(find_spec("numpy"), "Requires NumPy")
    def test_studio_envelopes(self):
        import numpy as np
        from tools.studio.ocf_probe import glb_triangles

        # Studio Y aft, centerline low/high, full-width low/high (metres).
        longitudinal = (
            (-10.697, 0.053, 0.493, 0.053, 0.493),
            (-9.041, 0.011, 0.470, 0.011, 0.470),
            (-7.385, 0.072, 0.384, 0.072, 0.384),
            (-5.729, -0.301, 0.616, -0.301, 0.616),
            (-4.073, -0.493, 0.914, -0.493, 0.914),
            (-2.417, -0.626, 0.985, -0.952, 0.985),
            (-0.760, -0.717, 0.968, -0.986, 0.968),
            (0.896, -0.689, 1.330, -0.743, 1.330),
            (2.552, -0.669, 1.259, -0.669, 1.259),
            (4.208, -0.669, 1.121, -0.682, 1.123),
            (5.864, -0.591, 0.911, -0.687, 0.913),
        )
        # Studio X, low/high across the entire chord.
        spanwise = (
            (-4.757, -0.789, 0.047),
            (-3.713, -0.333, 0.195),
            (-2.668, -0.205, 0.404),
            (-1.624, -0.427, 0.711),
            (-0.579, -0.714, 1.330),
            (0.465, -0.717, 1.329),
            (1.509, -0.443, 0.733),
            (2.554, -0.177, 0.648),
            (3.598, -0.291, 0.611),
            (4.643, -0.389, -0.049),
            (5.687, -0.986, 0.115),
        )
        for level in ("near", "far"):
            x, up, forward = glb_triangles(self.folder / f"{level}.glb").reshape(-1, 3).T

            def check_section(section, station, mask, low, high):
                with self.subTest(level=level, section=section, station=station):
                    z = up[mask]
                    self.assertGreater(z.size, 0)
                    self.assertAlmostEqual(z.min(), low, delta=0.10)
                    self.assertAlmostEqual(z.max(), high, delta=0.10)

            # Use half the station spacing on either side of each sample.
            for y, lo, hi, full_lo, full_hi in longitudinal:
                band = abs(-forward - y) <= 0.828
                check_section("center", y, band & (abs(x) <= 0.35), lo, hi)
                check_section("full", y, band, full_lo, full_hi)
            for station, lo, hi in spanwise:
                check_section("span", station, abs(x - station) <= 0.522, lo, hi)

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
                    self.assertGreater(first_hit(x, 1.30), -0.90)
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
