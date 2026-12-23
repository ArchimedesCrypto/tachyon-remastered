import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools.lab import survey

SAMPLE = [
    "0123456789abcdef",
    "0123abcd",
    "64",
    "32",
    "5",
    "2",
    "1",
    "0",
    "1",
    "19",
    "32",
    "45",
    "120",
    "123",
    "0.01",
    "0.02",
]


def report(row, count=1):
    return "\t".join(survey.COLUMNS) + "\n" + ("\t".join(row) + "\n") * count


class SurveyTests(unittest.TestCase):
    def test_range_and_count(self):
        (row,) = survey.parse(report(SAMPLE))
        self.assertEqual(row["triangles"], 19)
        self.assertEqual(row["material"], SAMPLE[0])
        self.assertAlmostEqual(row["max_z"], 0.02)
        self.assertEqual(len(survey.parse(report(SAMPLE, 768))), 768)
        for data in [
            "",
            "other",
            report(SAMPLE, 0),
            report(SAMPLE, 769),
            report(SAMPLE) + "truncated\n",
            report(SAMPLE + ["extra"]),
        ]:
            with self.assertRaises(ValueError):
                survey.parse(data)

    def test_reject_malformed_materials(self):
        for index, value in [
            (0, "?"),
            (1, "xyz"),
            (3, "-1"),
            (4, "16"),
            (2, "257"),
            (6, "2"),
            (7, "-1"),
            (8, "0"),
            (8, "20"),
            (9, "1.5"),
            (12, "2"),
            (13, "inf"),
            (14, "nan"),
            (15, "-100"),
        ]:
            values = list(SAMPLE)
            values[index] = value
            with self.assertRaises(ValueError):
                survey.parse(report(values))

    def test_only_validated_aggregate_fields_are_persisted(self):
        desk = Mock()
        desk.name = "ttf-lab-sample"
        desk.run.return_value = report(SAMPLE)
        with tempfile.TemporaryDirectory() as work, patch.object(survey, "CAPTURES", Path(work)):
            path, count = survey.survey(desk, "one")
            self.assertEqual(count, 1)
            self.assertEqual(survey.parse(path.read_text()), survey.parse(report(SAMPLE)))
            for name in ["one", "../outside"]:
                with self.assertRaises(ValueError):
                    survey.survey(desk, name)
            self.assertEqual(desk.run.call_count, 1)
            desk.run.return_value = report(["invalid"])
            with self.assertRaises(ValueError):
                survey.survey(desk, "two")
            self.assertFalse((path.parent / "two.tsv").exists())
