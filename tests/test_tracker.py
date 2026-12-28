import io
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from tachyon.__main__ import main
from tachyon.inventory import Inventory
from tachyon.tracker import (
    ROOT,
    allocations,
    check_installation,
    check_plan,
    parse_epics,
    progress,
    register,
)


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "plan/epics.md").read_text(encoding="utf-8")

    def test_backlog_and_cached_workbook_agree(self):
        epics, tables, _ = check_plan()
        self.assertEqual(list(epics), [f"E{i:02}" for i in range(1, 19)])
        self.assertIn("Orion", next(progress(epics, tables)))
        # Check the saved workbook and actual formulas without installing Excel.
        with zipfile.ZipFile(ROOT / "Tachyon-4K-estimate.xlsx") as book:
            ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            strings = ["".join(si.itertext()) for si in ET.fromstring(book.read("xl/sharedStrings.xml"))]

            def cells(sheet):
                root = ET.fromstring(book.read(f"xl/worksheets/sheet{sheet}.xml"))
                return {c.get("r"): c for c in root.iter(ns + "c")}

            def text(cell):
                val = cell.findtext(ns + "v")
                return strings[int(val)] if cell.get("t") == "s" else val

            overview, hours, fleet, pilot = cells(1), cells(2), cells(3), cells(4)
            rows = allocations(ROOT / "plan/allocations.csv", epics)
            for row, values in rows.items():
                self.assertEqual(values, [int(text(hours[f"{column}{row}"])) for column in "GHI"])
            scenarios = [sum(values) for values in zip(*rows.values())]
            self.assertEqual(scenarios, [int(text(overview[f"{column}12"])) for column in "BCD"])
            self.assertEqual(int(text(overview["C12"])), sum(e.hours for e in epics.values()))
            self.assertEqual(int(text(overview["C22"])), 540)
            self.assertEqual([text(fleet[f"A{i}"]) for i in (6, 7)], ["Orion", "Mako"])
            self.assertEqual(
                {text(fleet[f"A{i}"]) for i in range(6, 17)},
                {r["name"] for r in tables["fleet"].values()},
            )
            self.assertIn("Orion", text(pilot["A6"]))
            self.assertIn("Mako", text(pilot["B14"]))
            for a, b in zip("BCD", "IJK"):
                self.assertEqual(pilot[a + "6"].findtext(ns + "f"), "Fleet!" + b + "6")

            reach = cells(6)
            names = set()
            for number in range(6, 6 + len(tables["objects"])):
                name, group, files, other, multiplayer, examples = (
                    text(reach[f"{col}{number}"]) for col in "ABCDEF"
                )
                self.assertNotIn(name, names)
                names.add(name)
                row = tables["objects"][name]
                self.assertEqual((group, examples), (row["group"], row["examples"]))
                self.assertEqual((files, multiplayer), (row["files"], row["bw_dm_files"]))
                self.assertEqual(int(other) + int(multiplayer), int(files))
            self.assertEqual(names, set(tables["objects"]))

    def test_github_links_cover_the_roadmap_epics_and_reviews(self):
        guide = (ROOT / "plan/issues.md").read_text(encoding="utf-8")
        links = re.findall(
            r"https://github\.com/ArchimedesCrypto/tachyon-remastered/issues/(\d+)", guide
        )
        self.assertEqual(set(map(int, links)), set(range(1, 32)))
        epics, tables, _ = check_plan()
        lines = guide.splitlines()
        for key, details in epics.items():
            (row,) = (line for line in lines if line.startswith(f"| [{key} ·"))
            self.assertIn(f"{details.hours:,}", row)
            issue_numbers = re.findall(r"\[#(\d+)\]", row)
            self.assertEqual(
                list(map(int, issue_numbers)), [int(n[1:]) + 1 for n in [key, *details.needs]]
            )
        for record in tables["fleet"].values():
            (row,) = (line for line in lines if line.startswith(f"| {record['name']} |"))
            self.assertIn(f"[#{int(record['epic'][1:]) + 1}]", row)

    def test_budget_change_needs_matching_allocation(self):
        epics = parse_epics(self.text)
        epics["E03"].hours += 100
        with self.assertRaisesRegex(ValueError, "E03 allocation"):
            allocations(ROOT / "plan/allocations.csv", epics)

    def test_project_links_and_readme_task_count(self):
        readmes = [ROOT / "README.md", ROOT / "README_DEV.md"]
        guides = [*readmes, *(ROOT / "docs").glob("*.md"), *(ROOT / "plan").glob("*.md")]
        for source in guides:
            content = source.read_text(encoding="utf-8")
            links = re.findall(r"\]\(([^)]+)\)", content)
            links.extend(re.findall(r'<img\s+[^>]*src="([^"]+)"', content))
            for link in links:
                if "://" in link:
                    continue
                relative, _, fragment = link.partition("#")
                target = source.parent / relative if relative else source
                self.assertTrue(target.exists(), f"{source.name}: missing target {link}")
                if re.fullmatch("e[0-9]{2}", fragment):
                    self.assertIn(f'id="{fragment}"', target.read_text(encoding="utf-8"))
        epics = parse_epics(self.text)
        tasks = sum(len(e.tasks) for e in epics.values())
        for source in readmes:
            self.assertIn(f"{len(epics)} epics and {tasks} tasks", source.read_text(encoding="utf-8"))

    def test_cycle_and_missing_parent(self):
        for replacement in ("E02", "E97"):
            with (
                self.subTest(parent=replacement),
                self.assertRaisesRegex(ValueError, "Circular|Unknown"),
            ):
                parse_epics(self.text.replace("| 30 | — |", f"| 30 | {replacement} |", 1))

    def test_duplicate_task(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            parse_epics(self.text.replace("E01.2 ", "E01.1 ", 1))

    def test_missing_anchor(self):
        with self.assertRaisesRegex(ValueError, "link target"):
            parse_epics(self.text.replace('<a id="e03"></a>', ""))

    def test_deleted_task_id(self):
        with self.assertRaisesRegex(ValueError, "Invalid task"):
            parse_epics(self.text.replace("E01.1 ", "", 1))

    def test_closing_before_prerequisite(self):
        text = self.text.replace("[x] E01.", "[ ] E01.").replace("[ ] E02.", "[x] E02.")
        with self.assertRaisesRegex(ValueError, "closed before"):
            parse_epics(text)

    def test_duplicate_resource_key(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "resources.csv"
            path.write_text(
                "name,location,epic,status,asset,evidence\n" + "a,base,E01,candidate,,\n" * 2
            )
            with self.assertRaisesRegex(ValueError, "duplicate"):
                register(path)

    def test_approval_requires_evidence(self):
        original = register

        def modified(path):
            rows = original(path)
            if path.stem == "fleet":
                rows["ship.orion"]["exterior"] = "approved"
                rows["ship.orion"]["evidence"] = ""
            return rows

        with patch("tachyon.tracker.register", side_effect=modified):
            with self.assertRaisesRegex(ValueError, "evidence"):
                check_plan()

    def test_check_detects_new_release_and_location_drift(self):
        sample = Inventory({"build": "1"}, {"ROCK": ["BW01.SPX"]}, {"X.PAK": {"base_bytes": 15}})
        tables = {
            "objects": {"ROCK": {"examples": "BW01", "files": "1", "bw_dm_files": "1"}},
            "resources": {"X.PAK": {"location": "base"}},
        }
        check_installation(sample, tables, sample.summary)
        with self.assertRaisesRegex(ValueError, "build"):
            check_installation(sample, tables, {"build": "2"})
        sample.catalog["X.PAK"]["loose_bytes"] = 2
        with self.assertRaisesRegex(ValueError, "location"):
            check_installation(sample, tables, sample.summary)
        sample.references["ROCK"].append("BW02.SPX")
        with self.assertRaisesRegex(ValueError, "sector references"):
            check_installation(sample, tables, sample.summary)

    def test_cli_no_installation_is_required_for_status(self):
        with (
            patch("tachyon.__main__.locate", side_effect=AssertionError),
            patch("sys.stdout", io.StringIO()),
        ):
            self.assertEqual(main(["status"]), 0)

    def test_cli_bad_path_does_not_use_installed_copy(self):
        with tempfile.TemporaryDirectory() as tmp, patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(main(["scan", "--game", tmp, "--check"]), 1)
            self.assertIn("Tachyon.pff", err.getvalue())

    def test_offline_find_by_epic_includes_nonliteral_candidates(self):
        with (
            patch("tachyon.__main__.locate", side_effect=AssertionError),
            patch("sys.stdout", io.StringIO()) as out,
        ):
            self.assertEqual(main(["find", "e06"]), 0)
        result = out.getvalue()
        self.assertIn("ship.orion", result)
        self.assertIn("ORN_VC.PAK", result)
        self.assertIn("AGT_ORION", result)
        self.assertNotIn("MAKO", result)
        self.assertTrue(all(line.startswith("E06 ") for line in result.splitlines()))

    def test_find_text_and_no_results(self):
        with patch("sys.stdout", io.StringIO()) as out, patch("sys.stderr", io.StringIO()):
            self.assertEqual(main(["find", "OrIoN"]), 0)
            self.assertIn("ORION.DES", out.getvalue())
            self.assertEqual(main(["find", "E99"]), 1)
            self.assertEqual(main(["find", "  "]), 1)
