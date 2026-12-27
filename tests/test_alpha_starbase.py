from importlib.util import find_spec
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tools.glide import model, registry
from tools.studio import library, scrub

NAME = "alpha_starbase"
FILES = ("near.glb", "far.glb", "source.blend", "review.png")
HAS_PIL = find_spec("PIL")
HAS_NUMPY = find_spec("numpy")


class AlphaStarbase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = library.specification(NAME)
        cls.folder, cls.stats = library.audited(cls.spec, library.BUNDLED)

    def triangles(self, level):
        """Exported triangles in retail units."""
        from tools.studio import ocf_probe

        return ocf_probe.glb_triangles(self.folder / (level + ".glb")) / self.spec["retail"]["m_per_unit"]

    def test_spec_records_the_whole_retail_assembly(self):
        retail = self.spec["retail"]
        self.assertEqual((retail["object"], retail["sector"], retail["assembly"]), ("HUB_STARBASE", "NEUT01", "SBASE_N"))
        self.assertEqual(retail["m_per_unit"], 0.006)
        modules = self.spec["modules"]
        self.assertEqual(sum(len(row["at"]) for row in modules.values()), retail["modules"])
        self.assertEqual(len({row["package"] for row in modules.values()}), retail["packages"])
        self.assertEqual((retail["modules"], retail["packages"]), (409, 31))
        self.assertEqual(sum(key.startswith("pad.") for key in self.spec["anchors"]), 18)
        for key in ("dock.approach", "dock.mouth", "dock.throat", "dock.bay"):
            self.assertIn(key, self.spec["anchors"])

    def test_exports_meet_the_study_contract(self):
        self.assertEqual(self.spec["revision"], "r01")
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), sorted(FILES))
        near, far = self.stats["near"], self.stats["far"]
        self.assertGreater(near["triangles"], 8 * far["triangles"])
        self.assertLessEqual(near["triangles"], 120000)
        self.assertLessEqual(far["triangles"], 9000)
        self.assertLessEqual(near["batches"], 12)
        self.assertEqual(near["batches"], far["batches"])

    def test_both_levels_keep_retail_scale_and_origin(self):
        retail = self.spec["retail"]
        for level, stats in self.stats.items():
            for side in ("minimum", "maximum"):
                for got, want in zip(stats[side], retail["bounds_units"][side]):
                    with self.subTest(level=level, side=side):
                        self.assertAlmostEqual(got / retail["m_per_unit"], want, delta=5)

    @unittest.skipUnless(HAS_NUMPY, "Geometry checks need NumPy")
    def test_dock_01_throat_is_clear(self):
        import numpy as np

        dock = self.spec["docking"]
        outline = np.array(dock["throat"], float)[:, :2]
        edge = np.roll(outline, -1, 0) - outline
        inward = np.stack((-edge[:, 1], edge[:, 0]), 1) / np.linalg.norm(edge, axis=1)[:, None]
        back, front = dock["inner"][0][2], dock["mouth"][0][2]
        for level in ("near", "far"):
            tris = self.triangles(level)
            low, high = tris.min(1), tris.max(1)
            close = (high[:, :2] > outline.min(0)).all(1) & (low[:, :2] < outline.max(0)).all(1)
            close &= (high[:, 2] > back) & (low[:, 2] < front)
            self.assertGreater(close.sum(), 0)
            deepest = -np.inf
            for a, b, c in tris[close]:
                reach = max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b))
                n = min(400, max(1, int(np.ceil(reach / 1.5))))
                i, j = np.mgrid[0 : n + 1, 0 : n + 1]
                keep = i + j <= n
                p = a + (i[keep] / n)[:, None] * (b - a) + (j[keep] / n)[:, None] * (c - a)
                p = p[(p[:, 2] > back) & (p[:, 2] < front)]
                if len(p):
                    depth = ((p[:, None, :2] - outline) * inward).sum(2).min(1)
                    deepest = max(deepest, depth.max())
            with self.subTest(level=level):
                # Touching the outline is allowed. Crossing it is not.
                self.assertLess(deepest, 0.05)

    @unittest.skipUnless(HAS_NUMPY and find_spec("cv2"), "Silhouettes need NumPy and OpenCV")
    def test_silhouettes_match_the_installed_game(self):
        from tachyon.inventory import locate
        from tools.studio import ocf_probe

        try:
            locate()
        except FileNotFoundError:
            self.skipTest("Retail archive not installed")
        with ocf_probe.retail() as entries:
            parts = ocf_probe.assemble(entries)
        reference = ocf_probe.triangles(parts)
        self.assertEqual(len(parts), self.spec["retail"]["modules"])
        for level in ("near", "far"):
            result = ocf_probe.scores(reference, self.triangles(level))
            self.assertEqual(set(result), {"hero", "front", "side", "top"})
            for view, value in result.items():
                with self.subTest(level=level, view=view):
                    self.assertGreaterEqual(value, 0.96)

    @unittest.skipUnless(HAS_PIL, "Embedded maps need Pillow")
    def test_shp1_packet_loads_in_the_cpp_reader(self):
        from tests.test_renderer import HERE, compile_fixture

        self.assertEqual(registry._reductions(NAME, self.stats), ())
        packet, _ = registry._fit_positions(model.encode(self.spec, self.folder, self.stats), self.stats)
        self.assertLess(len(packet), 32 * 1024 * 1024)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            (root / "study.pack").write_bytes(packet)
            run = subprocess.run([str(reader), "study.pack"], cwd=root, check=True,
                                 capture_output=True, text=True, timeout=30)
        near, far = self.stats["near"], self.stats["far"]
        expected = (len(near["textures"]), self.spec["levels"][0]["min_height_px"], near["triangles"], far["triangles"])
        self.assertEqual(tuple(map(int, run.stdout.split())), expected)

    @unittest.skipUnless(HAS_PIL, "The review plate needs Pillow")
    def test_review_is_a_clean_4k_plate(self):
        from PIL import Image

        path = self.folder / "review.png"
        with Image.open(path) as image:
            self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGB", (3840, 2160)))
            self.assertFalse(image.info)
            image.load()
            self.assertGreater(max(high - low for low, high in image.getextrema()), 200)
        data = path.read_bytes()
        self.assertEqual(scrub.strip_png_text(data), data)

    def test_guide_uses_relative_links_that_resolve(self):
        guide = library.ROOT / "docs" / "starbase-workflow.md"
        links = re.findall(r"\]\(([^)]+)\)", guide.read_text(encoding="utf-8"))
        self.assertTrue(links)
        for link in links:
            with self.subTest(link=link):
                self.assertNotRegex(link, r"^(?:[a-z]+:|/|\\)")
                self.assertTrue((guide.parent / link).is_file())

    @unittest.skipUnless(find_spec("zstandard"), "Blender sources need zstandard")
    def test_products_are_free_of_private_and_retail_paths(self):
        for path in (library.ROOT / "art" / (NAME + ".json"), *(self.folder / f for f in FILES)):
            with self.subTest(path=path.name):
                self.assertEqual(list(scrub.findings(path.relative_to(library.ROOT), scrub.contents(path))), [])
        try:
            from tools.probe import blender_path

            blender_path()
        except (OSError, ValueError, RuntimeError) as exc:
            self.skipTest(f"Blender unavailable: {exc}")
        self.assertEqual(scrub.blender([self.folder / "source.blend"]), [[]])


if __name__ == "__main__":
    unittest.main()
