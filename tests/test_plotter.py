from importlib.util import find_spec
from unittest import TestCase, skipUnless


@skipUnless(find_spec("PIL") and find_spec("numpy"), "Plotter uses NumPy and Pillow")
class PlotTests(TestCase):
    def test_depth_order_clipping_and_degenerate_faces(self):
        import numpy as np

        from tools.studio.plotter import rasterize

        points = np.array(
            [
                [[-2, -2, 1], [120, 0, 1], [0, 120, 1]],
                [[10, 10, 2], [10, 30, 2], [30, 10, 2]],
                [[0, 0, 9], [40, 40, 9], [80, 80, 9]],
                [[5, 7, 20], [240, 8, 20], [230, 7.958, 20]],
            ],
            dtype=np.float32,
        )
        roles = np.array([1, 2, 3, 4], np.int32)
        with np.errstate(all="raise"):
            pixels = rasterize(points, roles, 256)
            np.testing.assert_array_equal(pixels, rasterize(points[::-1], roles[::-1], 256))
        self.assertEqual(pixels[12, 12], 2 * 262144 + 2)
        self.assertEqual(pixels[0, 0], 262144 + 1)
        self.assertEqual(pixels[100, 100], 0)
        self.assertFalse(np.any((pixels & 255) == 3))

    def test_live_labels_have_clearance(self):
        import numpy as np
        from tools.probe import unpack_glb
        from tools.studio import library, plotter

        source = library.location(library.specification("sable"), library.BUNDLED) / "near.glb"
        doc, blob = unpack_glb(source.read_bytes())
        _, _, pins = plotter.orthographic(doc, blob)
        self.assertLess(pins["bow"][1], pins["pilot"][1])
        self.assertLess(pins["muzzle.port"][0], pins["muzzle.starboard"][0])
        alpha = np.asarray(plotter.sheet(doc, blob, 256))[:, :, 3]
        self.assertFalse(alpha[:, 181:].any())
        self.assertFalse(alpha[180:, 160:].any())
        self.assertTrue(alpha[40:215, 75:83].all())
