"""Check bundled blast fragments independently of the flight registry."""

from importlib.util import find_spec
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tools.glide import model, registry
from tools.studio import library, scrub

NAMES = {
    f"debris_{family}_{i}": f"{prefix}{i}.PAK"
    for family, prefix, count in (
        ("hull", "DEBRIS", 3),
        ("shard", "DBSHARD", 4),
        ("small", "SDEBRIS", 2),
        ("rock", "RDEBRIS", 2),
    )
    for i in range(1, count + 1)
}


class ExplosionDebris(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.specs = {key: library.specification(key) for key in NAMES}
        cls.assets = {
            key: library.audited(spec, library.BUNDLED)
            for key, spec in cls.specs.items()
        }

    def test_all_packages_and_both_lods(self):
        for key, pak in NAMES.items():
            with self.subTest(study=key):
                spec = self.specs[key]
                folder, stats = self.assets[key]
                self.assertEqual(spec["reference"], pak)
                self.assertEqual(spec["ocf_units_per_m"], 1)
                self.assertEqual(spec["revision"], "r01")
                self.assertEqual(
                    {p.name for p in folder.iterdir()},
                    {"source.blend", "near.glb", "far.glb", "review.png"},
                )
                self.assertGreater(
                    stats["near"]["triangles"], 4 * stats["far"]["triangles"]
                )
                maps = stats["near"]["textures"].values()
                self.assertEqual(
                    sum(m["width"] == m["height"] == 1024 for m in maps), 4
                )

    @unittest.skipUnless(find_spec("cv2"), "Silhouette comparisons require OpenCV")
    def test_exported_silhouettes(self):
        from tools.studio import explosion_debris as debris, ocf_probe as probe

        try:
            probe.locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        self.assertEqual(debris.STUDIES, NAMES)
        for key, (folder, _) in self.assets.items():
            reference = probe.triangles(debris.reference(key))
            for level in ("near", "far"):
                tris = probe.glb_triangles(folder / f"{level}.glb")
                scores = probe.scores(reference, tris, width=2048)
                self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                for view, score in scores.items():
                    with self.subTest(study=key, level=level, view=view):
                        self.assertGreaterEqual(score, 0.90)

    @unittest.skipUnless(find_spec("PIL"), "SHP1 encoding requires Pillow")
    def test_full_resolution_cpp_reader(self):
        from tests.test_renderer import HERE, compile_fixture

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for key, (folder, stats) in self.assets.items():
                with self.subTest(study=key):
                    spec = self.specs[key]
                    self.assertEqual(registry._reductions(key, stats), ())
                    packet = model.encode(spec, folder, stats)
                    self.assertLess(len(packet), 32 * 1024**2)
                    (root / "study.pack").write_bytes(packet)
                    run = subprocess.run(
                        [reader, "study.pack"],
                        cwd=root,
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    expected = [
                        len(stats["near"]["textures"]),
                        spec["levels"][0]["min_height_px"],
                        stats["near"]["triangles"],
                        stats["far"]["triangles"],
                    ]
                    self.assertEqual(list(map(int, run.stdout.split())), expected)

    @unittest.skipUnless(find_spec("PIL"), "Review plates require Pillow")
    def test_clean_reviews(self):
        from PIL import Image

        for key, (folder, _) in self.assets.items():
            with self.subTest(study=key):
                path = folder / "review.png"
                with Image.open(path) as image:
                    self.assertEqual(
                        (image.format, image.mode, image.size),
                        ("PNG", "RGB", (3840, 2160)),
                    )
                    self.assertFalse(image.info)
                    image.verify()
                data = path.read_bytes()
                self.assertEqual(data, scrub.strip_png_text(data))

    @unittest.skipUnless(find_spec("zstandard"), "Source inspection requires zstandard")
    def test_private_paths_and_packed_sources(self):
        from tools.probe import blender_path

        sources = []
        for key, (folder, _) in self.assets.items():
            sources.append(folder / "source.blend")
            for path in [library.ROOT / "art" / f"{key}.json", *folder.iterdir()]:
                with self.subTest(study=key, file=path.name):
                    self.assertEqual(
                        list(
                            scrub.findings(
                                path.relative_to(library.ROOT), scrub.contents(path)
                            )
                        ),
                        [],
                    )
        try:
            blender_path()
        except (OSError, ValueError, RuntimeError) as exc:
            self.skipTest(str(exc))
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])
