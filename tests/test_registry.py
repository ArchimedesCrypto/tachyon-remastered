from importlib.util import find_spec
import re
import unittest

from tools.glide import fleet_packs, model, registry
from tools.studio import library


class RegistryTests(unittest.TestCase):
    def test_coverage_table_matches_inventory(self):
        text = (library.ROOT / "docs/model-coverage.md").read_text(encoding="utf-8")
        rows = re.findall(r"\(\.\./art/(\w+)\.json\)", text)
        self.assertCountEqual(rows, registry.REGISTRY.keys())

    def test_registry_covers_every_spec_and_both_exports(self):
        names = list(registry.REGISTRY)
        self.assertEqual(len(names), 146)
        self.assertCountEqual(names, [n for group in registry.GROUPS.values() for n in group])
        self.assertCountEqual(registry.BUNDLED_STUDIES.keys() - registry.ROOMS.keys(), [p.stem for p in (library.ROOT / "art").glob("*.json")])
        self.assertCountEqual(registry.GROUPS["flyable"], library.FLYABLE)
        for level in ("near", "far"):
            files = (library.ROOT / "assets/studies").glob(f"*/r01/{level}.glb")
            self.assertCountEqual(registry.BUNDLED_STUDIES, [p.parents[1].name for p in files])
        for name in names:
            self.assertEqual(library.specification(name)["revision"], "r01")
        with self.assertRaisesRegex(ValueError, "Unknown bundled"):
            registry.pack_study("../kite")

    @unittest.skipUnless(find_spec("PIL"), "Embedded maps need Pillow")
    def test_original_flight_packets_are_identical(self):
        for name in ("kite", "sable"):
            with self.subTest(name=name):
                self.assertTrue(registry.pack_study(name) == fleet_packs.pack(name))

    @unittest.skipUnless(find_spec("PIL"), "Embedded maps need Pillow")
    def test_cpp_reader_across_categories(self):
        names = ("kite", "galspan_carrier", "bora_station", "mega_gate",
                 "tunnel_asteroid", "space_torpedo", "cargo_crate", "powerup_core", "debris_small_1")
        rows = registry.verify_all(names)
        coverage = (library.ROOT / "docs/model-coverage.md").read_text(encoding="utf-8")
        self.assertEqual([row.name for row in rows], list(names))
        self.assertEqual({registry.REGISTRY[n] for n in names}, set(registry.GROUPS))
        for row in rows:
            with self.subTest(name=row.name):
                self.assertLess(row.size, model.MAX_PAYLOAD)
                self.assertGreater(row.near, row.far)
                self.assertGreater(row.batches, 0)
                line = next(line for line in coverage.splitlines() if f"../art/{row.name}.json" in line)
                values = [row.near, row.far, row.batches, row.size, row.metres_per_unit, len(row.reduced)]
                self.assertTrue(line.endswith(" | ".join(f"{n:,}" for n in values) + " |"), line)
        carrier = rows[1]
        self.assertEqual(carrier.metres_per_unit, 32)
        self.assertFalse(carrier.reduced)
        self.assertEqual(rows[0].metres_per_unit, 1)
        self.assertFalse(rows[0].reduced)
