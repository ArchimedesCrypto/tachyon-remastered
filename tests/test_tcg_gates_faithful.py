"""Contract, C++ transport, privacy and local silhouette checks for the TCG studies."""

from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tools.glide import model, registry
from tools.studio import contract, ocf_probe, scrub, tcg_gates_faithful as gates


class GateStudies(unittest.TestCase):
    def test_three_houses_six_arms(self):
        for key, house, tip in (("relay", "Bow", "Blade"), ("mega_gate", "Nacelle", "Iris")):
            for fine in (True, False):
                with self.subTest(key=key, fine=fine):
                    closed = gates.build(key, fine)
                    groups = {group for group, _, _ in closed.bodies}
                    self.assertEqual(sum(group.endswith(house) for group in groups), 3)
                    self.assertEqual(sum(group.endswith(tip) for group in groups), 6)
                    opened = gates.build(key, fine, True)
                    self.assertEqual(opened.bodies.keys(), closed.bodies.keys())
                    for name, body in closed.bodies.items():
                        moved = opened.bodies[name].points != body.points
                        self.assertEqual(moved, not name[0].endswith(house))
                    tris = gates.triangles(opened)
                    radius = 25 if key == "relay" else 50
                    self.assertGreater(np.linalg.norm(tris[:, :, :2], axis=2).min(), radius)

    def test_reader(self):
        # Exercise the production packing path including its common power-of-two
        # position scale for both LODs and the compiled shape.cpp fixture.
        results = registry.verify_all(tuple(gates.GATES))
        self.assertEqual([r.name for r in results], list(gates.GATES))
        for row in results:
            with self.subTest(key=row.name):
                spec = contract.read_design(gates.ROOT / "art" / (row.name + ".json"))
                self.assertEqual(spec["id"], row.name)
                stats = contract.verify_pair(gates.folder(row.name), spec)
                self.assertEqual(
                    (row.near, row.far), (stats["near"]["triangles"], stats["far"]["triangles"])
                )
                self.assertLess(row.size, model.MAX_PAYLOAD)
                self.assertEqual(row.metres_per_unit, 2 if row.name == "relay" else 4)
                for level in stats.values():
                    self.assertEqual(level["batches"], row.batches)
                    self.assertLessEqual(level["batches"], 12)

    def test_clean_reviews_and_sources(self):
        sources = []
        for key in gates.GATES:
            directory = gates.folder(key)
            sources.append(directory / "source.blend")
            with Image.open(directory / "review.png") as im:
                im.load()
                self.assertEqual(im.size, (3840, 2160))
                self.assertEqual(im.mode, "RGB")
                self.assertEqual(im.info, {})
            for name in ("review.png", "source.blend", "near.glb", "far.glb"):
                path = directory / name
                self.assertEqual(
                    list(scrub.findings(path.relative_to(gates.ROOT), scrub.contents(path))), []
                )
        self.assertEqual(scrub.blender(sources), [[], []])

    def test_both_poses(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with tempfile.TemporaryDirectory() as tmp, ocf_probe.retail() as entries:
            for key in gates.GATES:
                path = Path(tmp) / (key + ".glb")
                gates.export_open(key, path)
                for opened, glb in [(False, gates.folder(key) / "near.glb"), (True, path)]:
                    with self.subTest(key=key, opened=opened):
                        ref = gates.reference(entries, key, opened)
                        candidate = ocf_probe.glb_triangles(glb)
                        scores = ocf_probe.scores(ref, candidate)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(sum(scores.values()) / 4, 0.90, scores)
                        for axis in ("front", "side", "top"):
                            self.assertGreaterEqual(scores[axis], 0.90, scores)
                        # Measure the bore in the transit plane with the same camera
                        # for both poses. No geometry may span the open aperture.
                        radius = 25 if key == "relay" else 50
                        camera = (np.eye(3), np.zeros(3), radius * 4)
                        mask = ocf_probe.mask(candidate, camera, 1024)
                        y, x = np.ogrid[-288:288, -512:512]
                        self.assertEqual(bool(mask[x * x + y * y < 250**2].any()), not opened)
