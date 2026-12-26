"""Offline checks for the complete campaign encyclopedia."""

import unittest
from pathlib import Path

from PIL import Image, ImageStat


PLATES = Path(__file__).resolve().parents[1] / "assets/studies/encyclopedia/r01"
SHIPS = """
    kite sable poseidon pegasus phoenix archangel cutlass mace battleaxe claymore warhammer
    bora_frigate bora_destroyer bora_cruiser bora_carrier bora_miner
    galspan_destroyer galspan_cruiser galspan_carrier galspan_miner
    ibis tern haven science_vessel
""".split()


class EncyclopediaTests(unittest.TestCase):
    def test_campaign_pairs(self):
        expected = {f"{prefix}_{ship}.png" for ship in SHIPS for prefix in "ab"}
        self.assertEqual(len(expected), 48)
        self.assertEqual({path.name for path in PLATES.glob("*.png")}, expected)

    def test_plates(self):
        for path in PLATES.glob("*.png"):
            with self.subTest(plate=path.name), Image.open(path) as plate:
                self.assertEqual(plate.format, "PNG")
                self.assertEqual(plate.mode, "RGB")
                self.assertEqual(plate.size, (512, 512))
                plate.load()
                # Pillow reads tEXt, iTXt and zTXt, including chunks after IDAT.
                self.assertFalse(plate.text, "Keep render metadata out of distributed plates")
                self.assertGreater(ImageStat.Stat(plate.convert("L")).stddev[0], 8)
