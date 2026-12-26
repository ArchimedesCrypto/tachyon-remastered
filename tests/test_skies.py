"""Offline approval checks for the six E11 compositions and the base PFF index."""

import csv
from importlib.util import find_spec
from pathlib import Path
import re
import unittest

from tools.studio.skies import VIEWS


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/skies/r01"
NAMES = {"sol", "hub", "bora", "galspan", "frontier", "twilight"}


class SkyTests(unittest.TestCase):
    def test_definition_index_matches_register(self):
        with (ROOT / "plan/resources.csv").open(encoding="utf-8", newline="") as stream:
            expected = {r["name"] for r in csv.DictReader(stream) if r["name"].endswith(".BDF")}
        text = (ROOT / "docs/skybox-inventory.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `([\w]+\.BDF)` \|", text, re.MULTILINE)
        self.assertEqual(len(expected), 88)
        self.assertCountEqual(rows, expected)

    def test_plate_set(self):
        self.assertEqual(set(VIEWS), NAMES)
        self.assertEqual({path.stem for path in PLATES.glob("*.png")}, NAMES)

    @unittest.skipUnless(find_spec("PIL"), "Install Pillow to check plate pixels")
    def test_dynamic_range_and_sight_line(self):
        from PIL import Image, ImageChops, ImageFilter

        # Measure the opaque inner edge of a small, centered Orion. This avoids
        # counting transparent padding or bright engines deep inside the hull.
        with Image.open(ROOT / "assets/studies/kite/r01/loadout.png") as source:
            ship = source.resize((180, 276), Image.Resampling.LANCZOS)
        opaque = ship.getchannel("A").point(lambda alpha: 255 if alpha >= 224 else 0)
        edge = ImageChops.subtract(opaque, opaque.filter(ImageFilter.MinFilter(7)))
        hull = ship.convert("L")

        histograms = set()
        for name in sorted(NAMES):
            with self.subTest(name=name), Image.open(PLATES / (name + ".png")) as image:
                self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGB", (3840, 2160)))
                luma = image.convert("L")
                hist = luma.histogram()
                total = sum(hist)
                # Retain deep shadow, resolved dust and sparse luminous points.
                self.assertGreater(sum(hist[:12]), 0.10 * total)
                self.assertGreater(sum(hist[:40]), 0.75 * total)
                self.assertGreater(sum(hist[24:128]), 0.08 * total)
                self.assertGreater(sum(hist[200:]), 100)
                self.assertLess(sum(hist[180:]), 0.01 * total)
                # Keep the central quarter of each axis clear for foreground craft.
                sight = luma.crop((1440, 810, 2400, 1350)).histogram()
                self.assertGreater(sum(sight[:80]), 0.85 * sum(sight))
                sky = luma.crop((1830, 942, 2010, 1218))
                delta = ImageChops.difference(sky, hull).histogram(edge)
                self.assertGreater(sum(delta[20:]), 0.70 * sum(delta))
                self.assertNotIn(tuple(hist), histograms)
                histograms.add(tuple(hist))
