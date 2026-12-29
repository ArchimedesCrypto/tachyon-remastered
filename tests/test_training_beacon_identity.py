"""Combat Training descriptor, generated world owners and fitted silhouettes."""

from pathlib import Path
import re
import unittest

from tests.test_world_hulls_runtime import archive_path
from tools.glide import world_packs as world


MODEL = "training_beacon"
PAK = "EBEACON.PAK"
STUDY = Path(__file__).resolve().parents[1] / "assets/studies" / MODEL / "r01"


@unittest.skipUnless(archive_path(), "Local retail archive required")
class TrainingBeaconIdentity(unittest.TestCase):
    def test_mission_descriptor(self):
        from tools.studio import ocf_probe as probe

        with probe.retail() as entries:
            for mission, descriptor, model in (
                ("EARTH08A.SPX", "BOUY.DES", "nav_buoy"),
                ("EARTH08B.SPX", "EBEACON.DES", MODEL),
            ):
                main = dict(probe.config(entries[descriptor])["MAIN"])
                script = entries[mission]
                self.assertIn(main["OBJECT_NAME"][0].encode(), script.read(0, script.size))
                pak, palette = map(str.upper, main["EXTERIOR_PAK"])
                self.assertEqual(world.SOURCES[model], pak)
                if model == MODEL:
                    self.assertEqual(pak, PAK)
                    self.assertEqual(palette, world.TRAINING[pak])

    def test_all_lods_and_lantern_frames_have_one_owner(self):
        from tools.studio import ocf_probe as probe

        header = (world.HERE / "world_keys.h").read_text()
        index = list(world.HULL_FILES).index(MODEL)
        rows = re.findall(r"\{0x([0-9a-f]+)ULL,(\d+),(\d+),\{([^}]+)\}", header)
        # identify() searches by tag before checking dimensions. A second
        # row with the same tag could hide the intended entry.
        owners = {}
        for tag, width, height, words in rows:
            mask = sum(int(word, 16) << (64 * i)
                       for i, word in enumerate(re.findall(r"0x([0-9a-f]+)ULL", words)))
            owners.setdefault(int(tag, 16), []).append((int(width), int(height), mask))

        with probe.retail() as entries:
            for palette in (None, entries[world.TRAINING[PAK]]):
                keys = set(world.textures(entries[PAK], palette))
                self.assertEqual(len(keys), 61)
                self.assertEqual(len({name for name, _ in keys}), 21)
                for name, (tag, width, height) in keys:
                    self.assertEqual(owners.get(tag), [(width, height, 1 << index)], (name, hex(tag)))

    def test_fitted_silhouettes(self):
        import numpy as np
        from tools.studio import ocf_probe as probe

        with probe.retail() as entries:
            reference = world.reference(entries, PAK)
        self.assertEqual(len(reference), 194)  # Includes both animated lens shells.
        reference -= (reference.min((0, 1)) + reference.max((0, 1))) / 2
        unit, span = world.dimensions(MODEL)
        index = list(world.HULL_FILES).index(MODEL)
        self.assertIn(f'"{MODEL}","{world.HULL_FILES[MODEL]}",{unit},{index},{span:.10g}',
                      (world.HERE / "world_keys.h").read_text())
        # airframe.cpp uses the same profile diagonal for both levels.
        scale = np.linalg.norm(np.ptp(reference, axis=(0, 1))) / span
        for level in ("near", "far"):
            triangles = probe.glb_triangles(STUDY / (level + ".glb"))
            for view, score in probe.scores(reference, triangles * scale, 1536).items():
                with self.subTest(level=level, view=view):
                    self.assertGreaterEqual(score, 0.90)
