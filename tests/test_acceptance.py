import contextlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import call, patch

from tools.lab import acceptance as runner
from tools.studio import scrub


def run(*args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = runner.main(list(args))
    return code, output.getvalue()


def audit_result(count):
    data = f"private detail\n1100 tracked files, 85 Blender files, {count} findings\r\n"
    return subprocess.CompletedProcess([], int(count > 0), data.encode())


class OfflineTests(unittest.TestCase):
    def setUp(self):
        # Keep actual repository gates and real installer operations. Only the
        # expensive whole-tree scans vary with local tools and art cleanup.
        self.audit = self.enterContext(
            patch.object(subprocess, "run", return_value=audit_result(0))
        )
        self.build = self.enterContext(
            patch.object(runner.manifest, "build", return_value={"count": 912})
        )

    def test_default_and_explicit_offline_match(self):
        code, text = run()
        self.assertEqual(code, 0, text)
        self.assertEqual(run("--offline"), (code, text))
        for expected in (
            "13,536 hours",
            "142/142",
            "11/11",
            "9/9",
            "54 screens",
            "0 collisions",
            "239/239",
            "93/93",
            "byte-identical",
            "Live verification required",
        ):
            self.assertIn(expected, text)

    def test_json_schema_and_counts(self):
        code, text = run("--offline", "--json")
        self.assertEqual(code, 0)
        report = json.loads(text)
        self.assertEqual(report["mode"], "offline")
        self.assertEqual(report["blocked"], 0)
        self.assertTrue(report["live_required"])
        gates = report["gates"]
        self.assertEqual(
            list(gates),
            [
                "plan",
                "studies",
                "plates",
                "ui",
                "register",
                "campaign",
                "roundtrip",
                "privacy",
                "runtime_manifest",
                "source_manifest",
            ],
        )
        for gate in gates.values():
            self.assertEqual(set(gate), {"status", "summary", "metrics"})
            self.assertEqual(gate["status"], "pass")
            self.assertIsInstance(gate["metrics"], dict)
        self.assertEqual(
            gates["plan"]["metrics"],
            dict(epics=18, hours=13536, fleet=11, objects=239, resources=4825, checks=105),
        )
        self.assertGreaterEqual(gates["ui"]["metrics"]["min_contrast"], 7)
        self.assertEqual(gates["ui"]["metrics"]["shared"], 2)
        self.build.assert_has_calls(
            [call(include_blend=False), call(include_blend=True)], any_order=True
        )

    def test_unmerged_cleanup_and_independent_manifests(self):
        self.audit.return_value = audit_result(104)

        def build(*, include_blend):
            if include_blend:
                raise ValueError(
                    "Blocked 1000 candidates (123 bytes), 101 findings\nprivate detail"
                )
            return {"count": 915}

        self.build.side_effect = build
        code, text = run("--json")
        self.assertEqual(code, 1)
        self.assertNotIn("private detail", text)
        report = json.loads(text)
        self.assertEqual(report["blocked"], 2)
        gates = report["gates"]
        self.assertEqual(gates["privacy"]["metrics"]["findings"], 104)
        self.assertEqual(gates["source_manifest"]["metrics"]["findings"], 101)
        self.assertEqual(gates["runtime_manifest"]["status"], "pass")
        self.assertEqual(gates["roundtrip"]["status"], "pass")

    def test_incomplete_scans_never_pass_or_leak_paths(self):
        self.audit.return_value = subprocess.CompletedProcess([], 1, b"private detail")
        self.build.side_effect = ImportError("private detail")
        code, text = run("--json")
        self.assertEqual(code, 1)
        self.assertNotIn("private detail", text)
        report = json.loads(text)
        self.assertEqual(report["blocked"], 3)
        self.assertIsNone(report["gates"]["privacy"]["metrics"]["findings"])

    def test_ui_threshold_and_collision(self):
        palettes = runner.ui_audit.palettes(runner.ui_audit.sources())
        with patch.object(runner.ui_audit, "palettes", return_value=palettes):
            for ratio, expected in ((7, "pass"), (6.999, "blocked")):
                palettes["Violet terminal"] = (12, ratio)
                self.assertEqual(runner.ui()["status"], expected)
        with patch.object(runner.ui_audit, "signatures", side_effect=ValueError("Tile collision")):
            self.assertEqual(runner.evaluate(runner.ui)["status"], "blocked")

    def test_study_spec_and_coverage_drift_block(self):
        with patch.object(runner.library, "specification", side_effect=FileNotFoundError):
            self.assertEqual(runner.evaluate(runner.studies)["status"], "blocked")
        data = runner.tracker.check_plan()
        data[1]["coverage"].popitem()
        with patch.object(runner.tracker, "check_plan", return_value=data):
            self.assertEqual(runner.plan()["status"], "blocked")

    def test_missing_or_wrong_wide_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            plate = Path(tmp) / "forward.png"
            plate.write_bytes(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", 2880, 2160))
            self.assertFalse(runner.plate_pair(plate))
            (plate.parent / "wide").mkdir()
            (plate.parent / "wide" / plate.name).write_bytes(plate.read_bytes())
            self.assertFalse(runner.plate_pair(plate))


class InstallerTests(unittest.TestCase):
    def test_real_roundtrip_and_fixture_cleanup(self):
        baseline = runner.installer.BASELINE
        original = baseline.read_bytes()
        with patch.object(runner.installer, "operate", wraps=runner.installer.operate) as operate:
            gate = runner.roundtrip()
        self.assertEqual(gate["status"], "pass")
        self.assertEqual(gate["metrics"], {"files": 5, "byte_identical": True})
        self.assertEqual(
            [c.args[0] for c in operate.call_args_list],
            [
                "status",
                "install",
                "verify",
                "install",
                "verify",
                "disable",
                "verify",
                "install",
                "verify",
                "uninstall",
                "status",
            ],
        )
        self.assertFalse(operate.call_args.args[1].exists())
        self.assertEqual(runner.installer.BASELINE, baseline)
        self.assertEqual(baseline.read_bytes(), original)

    def test_save_corruption_after_uninstall_blocks(self):
        operate = runner.installer.operate

        def damage(action, game, source=None):
            state = operate(action, game, source)
            if action == "uninstall":
                (game / "pilot.sav").write_bytes(b"corrupt")
            return state

        with patch.object(runner.installer, "operate", side_effect=damage):
            gate = runner.roundtrip()
        self.assertEqual(gate["status"], "blocked")
        self.assertFalse(gate["metrics"]["byte_identical"])


class LiveTests(unittest.TestCase):
    def test_live_plan_prints_only(self):
        with patch.object(runner, "offline") as offline, patch.object(subprocess, "run") as process:
            code, text = run("--live-plan")
            json_code, raw = run("--live-plan", "--json")
            offline.assert_not_called()
            process.assert_not_called()
        self.assertEqual((code, json_code), (0, 0))
        report = json.loads(raw)
        self.assertEqual(report["mode"], "live-plan")
        commands = [cmd for step in report["steps"] for cmd in step["commands"]]
        self.assertEqual(commands, [line for line in text.splitlines() if not line.startswith("#")])
        for token in (
            "RTX 3090",
            "verify-sol",
            "verify-alpha",
            "exile",
            "--widescreen",
            "--survey",
            "--gpu",
            "restore --from-session verify-sol",
            "checkpoints audit",
            "checkpoints snapshot",
            "checkpoints compare",
        ):
            self.assertIn(token, text)
        self.assertEqual(
            re.findall(r"timing berth-\d-(\w+) --frames 360", text), ["on", "off", "off", "on"]
        )

    def test_guide_relative_links_and_privacy(self):
        root = runner.tracker.ROOT
        guide = root / "docs/acceptance-guide.md"
        text = guide.read_text(encoding="utf-8")
        self.assertNotIn("file:", text.lower())
        links = re.findall(r"\]\(([^)]+)\)", text)
        self.assertTrue(links)
        for link in links:
            self.assertNotRegex(link, r"^(?:[a-zA-Z]+:|[/\\])")
            target = (guide.parent / link.split("#")[0]).resolve()
            self.assertTrue(target.is_relative_to(root) and target.exists(), link)
        for path in (guide, Path(runner.__file__), Path(__file__)):
            self.assertEqual(list(scrub.findings(path.relative_to(root), path.read_bytes())), [])


if __name__ == "__main__":
    unittest.main()
