from collections import Counter
from dataclasses import replace
from io import BytesIO
import struct
import unittest

from tachyon.archive import Region
from tools.glide.registry import REGISTRY
from tools.studio import triage


class TriageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(triage.read_rows())

    def test_register_and_exports(self):
        triage.validate(self.rows)
        labels = [row.name for row in self.rows]
        self.assertEqual(len(labels), 239)
        self.assertEqual(len(set(labels)), 239)
        self.assertCountEqual(labels, [r["type"] for r in triage.register("objects.csv")])
        studies = {r.study for r in self.rows if r.study != "-"}
        self.assertEqual(len(studies), 114)
        self.assertEqual(studies | triage.UNASSIGNED, set(REGISTRY))
        self.assertEqual(len(REGISTRY), 146)
        pilots = [r.study for r in self.rows if r.group == triage.PILOTS]
        self.assertCountEqual(pilots, [s["revision"].removesuffix("-r01")
                                       for s in triage.register("fleet.csv")] + ["kite", "sable"])

    def test_report_totals_by_scope(self):
        plan = (triage.ROOT / "plan/epics.md").read_text(encoding="utf-8")
        for task, numbers in {
            "E08.3": ["11"], "E09.1": ["50", "28"], "E10.2": ["67"], "E11.3": ["29", "52"]
        }.items():
            line, = [line for line in plan.splitlines() if f"] {task} " in line]
            self.assertEqual([word for word in line.split() if word.isdigit()], numbers)
        for group, totals in {
            "Small ships and drones": (50, 1029, 15, 20, 15, 0),
            "Large hulls and transports": (28, 225, 13, 14, 1, 0),
            "Structures and gates": (67, 836, 7, 56, 4, 4),
            "Space scenery and debris": (29, 10007, 0, 26, 3, 6),
            "Props, pickups and other": (52, 1106, 7, 43, 2, 20),
            "Pilot hull or variant": (13, 638, 13, 0, 0, 0),
        }.items():
            with self.subTest(group=group):
                rows = [r for r in self.rows if r.group == group]
                counts = Counter(r.review for r in rows)
                self.assertEqual((len(rows), sum(r.entities for r in rows), counts["Design"],
                                  counts["Compare"], counts["Retain"],
                                  sum(r.reach == "MP" for r in rows)), totals)
        self.assertEqual(Counter(r.reach for r in self.rows), {"MP": 30, "mixed": 32, "other": 177})
        composites = {key for r in self.rows for key, _ in r.resources() if key.endswith(".OCF")}
        self.assertEqual(len(composites), 82)

    def test_missing_and_duplicate_labels(self):
        with self.assertRaisesRegex(ValueError, "missing"):
            triage.validate(self.rows[1:])
        with self.assertRaisesRegex(ValueError, "Duplicates"):
            triage.validate(self.rows + [self.rows[0]])

    def test_invalid_assignments(self):
        for change, error in [
            ({"study": "unknown"}, "invalid study"),
            ({"study": "mega_gate"}, "invalid study"),
            ({"review": "Retain"}, "unexpected target"),
            ({"review": "Unused"}, "invalid review"),
            ({"pak": "ABSENT(1)"}, "unknown resource"),
            ({"entities": 0}, "sector evidence"),
        ]:
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, error):
                triage.validate([replace(self.rows[0], **change), *self.rows[1:]])
        with self.assertRaisesRegex(ValueError, "fleet revision"):
            triage.validate([replace(r, study="sable") if r.name == "AGT_ORION" else r
                             for r in self.rows])

    def test_numbered_yards_require_identity_and_module_evidence(self):
        self.assertEqual({row.name for row in self.rows} & triage.STATION_LINKS, triage.STATION_LINKS)
        yard = next(row for row in self.rows if row.name == "INDEPENDENT_SHIPYARD")
        definition = {"MAIN": [("DESC_TYPE", ["STARBASE"]), ("OBJECT_NAME", ["Independent_Shipyard"]),
                               ("OCF_FILE", ["SHIPYRD3.ocf"])]}
        assembly = {"PAKS": [("PAK", ["deck", "ideck.pak"]), ("PAK", ["hab", "iHabMain.pak"])]}
        triage.check_station_link(yard, definition, assembly)
        for changes, message in (({"name": "CHAMPION_SHIPYARD"}, "definition differs"),
                                 ({"ocf": "SHIPYRD1"}, "assembly differs"),
                                 ({"pak": "BDECK(1)"}, "does not list")):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, message):
                triage.check_station_link(replace(yard, **changes), definition, assembly)

    def test_variable_entity_widths_and_untyped_record(self):
        header = struct.pack("<I4s5I", 28, b"SPD\x01", 36, 2, 28, 4, 100)
        types = struct.pack("<32s4x32s4x", b"GATE", b"HULL")
        records = (struct.pack("<HHI4x", 1, 12, 0) + struct.pack("<HHI", 0, 8, 0xffffffff)
                   + struct.pack("<HHI", 3, 8, 1) * 2)
        data = header + types + records
        self.assertEqual(triage.placements(Region(BytesIO(data), "test", 0, len(data))),
                         {"GATE": 1, "HULL": 2})
        bad = data[:-4] + struct.pack("<I", 2)
        with self.assertRaisesRegex(ValueError, "invalid type index"):
            triage.placements(Region(BytesIO(bad), "test", 0, len(bad)))
