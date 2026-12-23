import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.lab import optics, session, survey
from tools.lab.__main__ import main


def sample(angle, focal=625):
    """Synthetic rigid triangle on a turntable, viewed through an independent camera."""
    rows = []
    c, s = math.cos(angle), math.sin(angle)
    for tag, (x, y, z) in zip(optics.LANDMARKS, ((2, 1, 4), (0, -1, -3), (-2, 0.5, 1))):
        depth = 30 + c * z - s * x
        cx = 320 + focal * (c * x + s * z) / depth
        cy = 240 - focal * y / depth
        row = dict(
            zip(
                survey.COLUMNS,
                (
                    tag,
                    "4d118319",
                    32,
                    32,
                    5,
                    2,
                    1,
                    0,
                    1,
                    2,
                    cx - 4,
                    cy - 6,
                    cx + 4,
                    cy + 6,
                    1 / depth,
                    1 / depth,
                ),
            )
        )
        rows.append(row)
    return rows


def report(rows):
    lines = ["\t".join(survey.COLUMNS)]
    lines.extend("\t".join(map(str, r.values())) for r in rows)
    return "\n".join(lines) + "\n"


class OpticsTests(unittest.TestCase):
    def test_recovers_focal_and_rigid_lengths_from_a_moving_triangle(self):
        frames = [optics.observation(sample(i * 0.32)) for i in range(9)]
        result = optics.fit(frames + [frames[0], None])
        self.assertEqual(result.count, 9)
        for value in (result.focal, *result.individual):
            self.assertAlmostEqual(value, 625)
        for value, square in zip(result.lengths, (57, 25.25, 22.25)):
            self.assertAlmostEqual(value**2, square)
        self.assertLess(max(result.deviation), 1e-10)

    def test_rejects_duplicate_clipped_incomplete_and_blended_regions(self):
        rows = sample(0.3)
        self.assertIsNone(optics.observation(rows[:-1]))
        self.assertIsNone(optics.observation(rows + rows[:1]))
        self.assertIsNotNone(optics.observation(rows + [dict(rows[0], material="0" * 16)]))
        for key, value in [
            ("left", 1),
            ("right", 639),
            ("top", 0),
            ("bottom", 479),
            ("blend", 1),
            ("depth", 0),
            ("write", 0),
            ("min_z", 0),
            ("batches", 2),
            ("triangles", 1),
            ("max_z", 0.9),
            ("palette", "031d2a4e"),
            ("format", 11),
        ]:
            with self.subTest(key=key):
                self.assertIsNone(optics.observation([dict(rows[0], **{key: value}), *rows[1:]]))

    def test_repeated_and_flat_views_do_not_constrain_projection(self):
        frame = optics.observation(sample(0.6))
        with self.assertRaisesRegex(ValueError, "three"):
            optics.fit([frame] * 50)
        with self.assertRaisesRegex(ValueError, "motion"):
            optics.fit([tuple((x + i, y, z) for x, y, z in frame) for i in range(4)])

    def test_calibrate_validates_reports_and_runs_without_docker(self):
        with tempfile.TemporaryDirectory() as work:
            paths = [Path(work) / f"{i}.tsv" for i in range(4)]
            for i, path in enumerate(paths):
                path.write_text(report(sample(i * 0.49)), "ascii")
            with (
                patch("tools.lab.__main__.Desktop", side_effect=AssertionError),
                patch("builtins.print"),
            ):
                self.assertEqual(main(["calibrate", *map(str, paths)]), 0)
            self.assertAlmostEqual(optics.calibrate(paths).focal, 625)
            for bad in ("wrong schema", "x" * 256001):
                paths[0].write_text(bad, "ascii")
                with self.assertRaises(ValueError):
                    optics.calibrate(paths)

    def test_marker_requires_known_opaque_study(self):
        desk = object.__new__(session.Desktop)
        for study, shape in [(None, "marker"), ("panels", "marker"), ("enamel", "../bad")]:
            with self.assertRaisesRegex(ValueError, "enamel"):
                desk.start(glide=True, study=study, shape=shape)
