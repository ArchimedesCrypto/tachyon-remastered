"""Campaign checks run without retail data or a live pilot."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
import unittest

from tools.lab import checkpoints as cp


class PilotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.save = self.root / "SPACE.SAV"
        self.save.write_bytes(b"abc")

    def test_snapshot_is_read_only_and_uses_lab_names(self):
        (self.root / "notes.txt").write_text("ignored")
        (self.root / "player09.sav").write_bytes(b"\0\xff")
        (self.root / "tachyon0.dat").write_bytes(b"\0")
        result = cp.snapshot(cp.profile(self.root))
        self.assertEqual(set(result), {"space.sav", "player09.sav", "tachyon0.dat"})
        self.assertEqual(result["space.sav"], {
            "bytes": 3,
            "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        })
        self.assertEqual(self.save.read_bytes(), b"abc")
        self.assertEqual(len(list(self.root.iterdir())), 4)

    def test_compare_reports_membership_and_first_different_byte(self):
        before = cp.profile(self.root)
        self.save.write_bytes(b"a\0c")
        after = cp.profile(self.root)
        self.assertEqual(cp.compare(before, after)["space.sav"]["first_difference"], 1)
        self.assertEqual(cp.compare(before, before), {})
        self.assertEqual(cp.compare(before, {"player00.sav": b"x"}),
                         {"space.sav": "removed", "player00.sav": "added"})

    def test_reload_and_toggle_cli(self):
        child = self.root / "child"
        child.mkdir()
        save = child / "space.sav"
        for data, status in [(b"abc", 0), (b"ab", 1), (b"abc\0", 1)]:
            save.write_bytes(data)
            with redirect_stdout(StringIO()) as out:
                self.assertEqual(cp.main(["compare", str(self.root), str(child)]), status)
            result = json.loads(out.getvalue())
            if status:
                self.assertEqual(result["space.sav"]["first_difference"], min(3, len(data)))
            else:
                self.assertEqual(result, {})

    def test_reject_empty_unknown_and_oversized_inputs(self):
        self.save.unlink()
        with self.assertRaises(ValueError):
            cp.profile(self.root)
        for data in (b"", b"x" * (cp.LIMIT + 1)):
            self.save.write_bytes(data)
            with self.assertRaisesRegex(ValueError, "size"):
                cp.profile(self.root)
        self.save.write_bytes(b"abc")
        (self.root / "other.sav").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError, "unknown"):
            cp.profile(self.root)


class CampaignTests(unittest.TestCase):
    def test_registers(self):
        self.assertEqual(cp.reconcile(), {
            "jobs": 93, "fleet": 11, "passes": 18, "arena": 10, "scenes": 112,
            "archive_checked": False,
        })

    def test_wrong_build_stops_before_parsing(self):
        with self.assertRaisesRegex(ValueError, "archive differs"):
            cp.reconcile(archive=Path(__file__))

    def test_inventory_drift(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("data/baseline.json", "plan/fleet.csv", "plan/resources.csv",
                         "docs/campaign-checkpoints.md", "docs/cinematics-inventory.md",
                         "docs/portraits-news-inventory.md", "docs/skybox-inventory.md"):
                (root / name).parent.mkdir(exist_ok=True)
                copyfile(cp.ROOT / name, root / name)
            guide = "docs/campaign-checkpoints.md"
            for file, old, new, message in [
                ("data/baseline.json", '"JOB": 93', '"JOB": 92', "JOB count"),
                ("plan/fleet.csv", "Poseidon,GalSpan", "Poseidon,Bora", "fleet"),
                (guide, "| EARTH01 |", "| EARTH00 |", "duplicate"),
                (guide, "| EARTH01 |", "| EARTH03 |", "JOB register"),
                (guide, "JPICSAT", "FAKE", "PCX"),
                (guide, "EARTH06/EARTH06", "EARTH06/EARTH01", "sector"),
                (guide, "| EARTH06A |", "| WRONG |", "SEN"),
                (guide, "SBGA02LE", "ABSENT", "missing SEN"),
                (guide, "| GE |", "| XX |", "checkpoint"),
                (guide, "| BC10 |", "| GC10 |", "route"),
            ]:
                with self.subTest(change=old):
                    path = root / file
                    original = path.read_text(encoding="utf8")
                    path.write_text(original.replace(old, new, 1), encoding="utf8")
                    with self.assertRaisesRegex(ValueError, message):
                        cp.reconcile(root)
                    path.write_text(original, encoding="utf8")
