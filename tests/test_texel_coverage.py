"""Independent checks of the optional projected texture report."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

try:
    import numpy as np
except ModuleNotFoundError:
    np = None
else:
    from tools.studio import coverage as c


@unittest.skipIf(np is None, "NumPy is optional for the studio")
class Footprints(unittest.TestCase):
    def setUp(self):
        self.tri = np.array([[[0.0, 0.0, 0.0], [2.0, 0.0, 0.0], [0.0, 1.0, 0.0]]])
        self.uv = np.array([[[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]])

    def test_directional_sampling(self):
        area, density = c.density(self.tri, self.uv, 10, 100, (16, 40))
        self.assertAlmostEqual(area[0], 100)
        self.assertAlmostEqual(density[0], 0.8)
        # A reflection changes UV orientation, never its spacing.
        _, mirror = c.density(self.tri, -self.uv, 10, 100, (16, 40))
        np.testing.assert_allclose(mirror, density)
        # Area alone would hide the stretch.
        details = c.summarize(area, density)
        self.assertEqual(details["below_one_pct"], 100)
        self.assertEqual(details["collapsed_pct"], 0)
        _, crushed = c.density(self.tri, self.uv * 0, 10, 100, (16, 40))
        self.assertEqual(c.summarize(area, crushed)["collapsed_pct"], 100)
        self.assertIsNone(c.summarize(*c.density(self.tri[:, ::-1], self.uv, 10, 100, (16, 40))))

    def test_skewed_foreshortened_face(self):
        tri = self.tri.copy()
        tri[0, 2] = (0.45, 0.84, -3)
        uv = self.uv.copy()
        uv[0, 1, 1] = -0.38
        uv[0, 2, 0] = 0.82
        _, value = c.density(tri, uv, 11, 333, (256, 512))

        def plane(x, y):
            b = np.array([1.0 - x - y, x, y])
            p = b @ tri[0]
            return 333 * p[:2] / (11 - p[2]), (b @ uv[0]) * [256, 512]

        step = 1.0e-6
        u = 1 / 3
        image, tex = plane(u, u)
        edges = [plane(u + step, u), plane(u, u + step)]
        change = np.linalg.solve([v - image for v, _ in edges], [t - tex for _, t in edges])
        expected = np.linalg.svd(change, compute_uv=False)[-1]
        self.assertAlmostEqual(value[0], expected, places=5)
        self.assertRaises(ValueError, c.density, tri, uv, 0.0, 333, (128, 128))

    def test_weights_and_box(self):
        details = c.summarize(np.array([91, 5, 4]), np.array([1.5, 0.7, 0.3]))
        self.assertEqual(details["p05_texels_px"], 0.7)
        self.assertEqual(details["median_texels_px"], 1.5)
        self.assertEqual(details["below_one_pct"], 9)
        self.assertRaises(ValueError, c.camera, [0, 0, 0])
        for direction in c.VIEWS.values():
            cam = c.camera(direction)
            np.testing.assert_allclose(cam.T @ cam, np.eye(3), atol=1e-10)
            self.assertAlmostEqual(np.linalg.det(cam), 1)
        box = np.array([[-1, -1, 0], [1, 1, 0]], dtype=float)
        self.assertAlmostEqual(c.frame(box, 20, 100), 10)
        self.assertRaises(ValueError, c.frame, box, 0, 100)
        self.assertRaises(ValueError, c.study, {}, display=0)

    def test_changed_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "test.glb"
            path.write_bytes(b"test")
            with self.assertRaisesRegex(ValueError, "changed"):
                list(c.export_surfaces(path, {"bytes": 4, "sha256": "0" * 64}))

    def test_real_pair(self):
        report = c.study(c.library.specification("relay"))
        self.assertEqual(set(report["exports"]), {"near", "far"})
        self.assertEqual(len(report["samples"]), 90)
        self.assertTrue(any("Ceramic base" in row for row in c.describe(report)))
        for row in report["samples"]:
            if row["framing"] == "switch":
                self.assertEqual(row["height_px"], 140)
            else:
                self.assertEqual(row["level"], "near")
                self.assertLessEqual(row["width_px"], 2592)
                self.assertLessEqual(row["height_px"], 1728)
