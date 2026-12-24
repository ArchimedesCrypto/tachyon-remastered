"""Renderer-independent validation of the offline draw timing report."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from tools.lab import cadence


def report(states=None):
    states = states or [1] * 30
    return (
        "cadence-1\t30\t1000\n"
        "start\t1048576\t2097152\t0\t1073741824\t2147483648\n"
        "end\t2097152\t3145728\t0\t536870912\t2147483648\n"
        + "".join(f"{n}\t{n if n < 30 else 120}\t{a}\n" for n, a in enumerate(states, 1))
    )


class CadenceTests(unittest.TestCase):
    def test_nearest_rank_and_average_rate_from_clock(self):
        stats = cadence.parse(report(), 30).summary()
        self.assertEqual(stats["frames"], 30)
        self.assertEqual(stats["median_ms"], 15.5)
        self.assertEqual(stats["p95_ms"], 29)
        self.assertEqual(stats["p99_ms"], 120)
        self.assertEqual(stats["over_100_ms"], 1)
        self.assertEqual(stats["seconds"], 0.555)
        self.assertEqual(stats["fps"], 54.05)
        self.assertEqual(stats["art"], "on")
        self.assertEqual(stats["working_mib"], 2)
        self.assertEqual(stats["available_mib"], 512)
        self.assertIsNone(stats["committed_mib"])
        self.assertEqual(cadence.parse(report([0] * 30), 30).summary()["art"], "off")
        self.assertEqual(cadence.parse(report([0, 1] * 15), 30).summary()["art"], "mixed")

    def test_swap_cost_is_matched_to_the_measured_interval(self):
        lines = report().replace("cadence-1", "cadence-2").splitlines()
        data = "\n".join(lines[:3] + [line + "\t1" for line in lines[3:]])
        sample = cadence.parse(data, 30)
        self.assertEqual(len(sample.swaps), 30)
        stats = sample.summary()
        self.assertEqual(stats["swap_median_ms"], 1)
        self.assertEqual(stats["other_median_ms"], 14.5)
        self.assertEqual(stats["swap_percent"], 5.41)
        self.assertNotIn("swap_percent", cadence.parse(report(), 30).summary())
        with self.assertRaises(ValueError):
            cadence.parse(data.replace("\n1\t1\t1\t1", "\n1\t1\t1\t2"), 30)
        with self.assertRaises(ValueError):
            cadence.parse(data + "\t0", 30)

    def test_truncated_reordered_or_invalid_measurements_do_not_count(self):
        good = report()
        for bad in (
            "",
            good[:-7],
            good + "extra\n",
            good.replace("cadence-1", "cadence-2"),
            good.replace("30\t1000", "30\t0"),
            good.replace("30\t1000", "31\t1000"),
            good.replace("30\t120", "29\t120"),
            good.replace("30\t120", "30\t0"),
            good.replace("30\t120", "30\t-1"),
            good.replace("30\t120", "30\tinf"),
            good.replace("30\t120", "30\t818200"),
            good.replace("1048576", "4294967297"),
            good.replace("1073741824", "2147483649"),
            good.replace("start", "end"),
            good.replace("start", "start\x00"),
            report([2] * 30),
            "failed\tclock\n",
            "failed\treset\n",
        ):
            with self.subTest(bad=bad[:22]), self.assertRaises(ValueError):
                cadence.parse(bad, 30)

    def test_single_request_private_report_and_no_overwrite(self):
        desk = Mock()
        desk.name = "ttf-lab-test"
        desk.run.return_value = report()
        with TemporaryDirectory() as tmp, patch.object(cadence, "CAPTURES", Path(tmp)):
            for name, count in (("../test", 120), ("test", 29), ("t", 3601), ("x", 30.0)):
                with self.assertRaises(ValueError):
                    cadence.capture(desk, name, count)
            desk.run.assert_not_called()
            path, summary = cadence.capture(desk, "test", 30)
            data = json.loads(path.read_text(encoding="ascii"))
            self.assertEqual(path.parent, Path(tmp) / desk.name)
            self.assertEqual(data["intervals"][-1], [120, 1])
            self.assertEqual(data["summary"], summary)
            self.assertIn("LabSurvey.enabled", desk.run.call_args.args[4])
            self.assertRegex(desk.run.call_args.args[-2], r"^[a-f0-9]{16}$")
            with self.assertRaises(ValueError):
                cadence.capture(desk, "test", 30)
            desk.run.assert_called_once()
            desk.run.return_value = "broken"
            with self.assertRaises(ValueError):
                cadence.capture(desk, "missing", 30)
            self.assertEqual(list(path.parent.iterdir()), [path])
