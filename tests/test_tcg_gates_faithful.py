"""Contract, C++ transport, privacy and local silhouette checks for the TCG studies."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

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

    def test_closed_reference_assembles_all_three_bases(self):
        # Synthetic PAK with coincident houses and zero child deltas. Only
        # frame 00 should be needed to spread the bases around the transit axis.
        class Entry:
            def fields(self, at, fmt):
                if fmt == "I":
                    return {56: (100,), 104: (200,), 208: (12,)}[at]
                if fmt == "I28xII":
                    return 1000 + (at - 212) // 44 * 200, 0, 44
                if fmt == "I20xI":
                    return (3 if at == 1060 else 0), 100
                if fmt == "3i":
                    return 0, 0, 0
                raise AssertionError(fmt)

        angles = (0, 120, -120)
        config = {
            "DEFINES": [("PART_DEFINE", (str(j), j)) for j in (1, 2, 3)],
            "GATE_OPEN_FRAME_00": [
                ("PART_DEST", (str(j), 0, 0, angle)) for j, angle in enumerate(angles, 1)
            ],
        }
        points = np.array([[-40., 0, 0], [-39., 1, 0], [-39., -1, 0]])
        faces = np.array([[0, 1, 2]])
        meshes = [(points, None, faces[:0], None, None)] + [(points, None, faces, None, None)] * 3
        with patch.object(ocf_probe, "model", return_value=(meshes,)), patch.object(
            ocf_probe, "config", return_value=config
        ), patch.object(ocf_probe, "visible", return_value=slice(None)):
            for stem in gates.GATES.values():
                entries = {stem + ".PAK": Entry(), stem + ".ANM": None}
                ref = gates.assembled_closed_reference(entries, stem + ".PAK")
                self.assertEqual(ref.shape, (9, 3))
                np.testing.assert_allclose(ref.mean(0), 0, atol=1e-12)
                np.testing.assert_allclose(ref[::3, 0], [-40, 20, 20])

    def test_joint_ranges_match_evaluated_blender_objects(self):
        for key in gates.GATES:
            subprocess.run(
                [scrub.blender_path(), "-b", "--factory-startup", "--disable-autoexec",
                 gates.folder(key) / "source.blend", "--python-exit-code", "1",
                 "--python", gates.__file__, "--", "verify-ranges", key],
                check=True, timeout=180, stdout=subprocess.DEVNULL,
            )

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
                self.assertEqual(row.reduced, ())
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
                ref = gates.assembled_closed_reference(entries, gates.GATES[key] + ".PAK")
                bounds = (-40.87, 27.79) if key == "relay" else (-103.05, 75.86)
                np.testing.assert_allclose([ref[:, 0].min(), ref[:, 0].max()], bounds, atol=.02)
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
