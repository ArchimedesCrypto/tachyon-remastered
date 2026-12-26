"""Offline checks for the E14 campaign and TNS illustrations."""

from pathlib import Path
from struct import unpack_from
from unittest import TestCase

from tests.test_stills import scanlines
from tools.studio.contract import png_size


ROOT = Path(__file__).resolve().parents[1] / "assets/studies/campaign_stills/r01"
NAMES = {
    "starbase_bora",
    "starbase_galspan",
    "colony_orbital",
    "shipyard_drydock",
    "medical_orbit",
    "singularity_ripstar",
    "pirate_ambush",
    "star_patrol_raid",
    "luxury_escort",
    "tunnel_run",
    "arena_boost",
    "spy_sat_ops",
    "defense_perimeter",
    "baronial_convoy",
    "cassitor_swarm",
    "tns_broadcast",
}


class CampaignStillsTests(TestCase):
    def test_campaign_plates(self):
        self.assertEqual({p.stem for p in ROOT.glob("*.png")}, NAMES)
        for name in sorted(NAMES):
            with self.subTest(name=name):
                data = (ROOT / (name + ".png")).read_bytes()
                self.assertEqual(png_size(data, 768), (768, 576))
                self.assertEqual(data[25], 2, "expected RGB without alpha")

                # Only raster chunks may ship. This also excludes compressed
                # text, EXIF and other metadata that could carry local paths.
                cursor = 8
                while cursor < len(data):
                    length, kind = unpack_from(">I4s", data, cursor)
                    self.assertIn(kind, (b"IHDR", b"IDAT", b"IEND"))
                    cursor += length + 12

                # Require more than stars or a single hot pixel against black.
                dark = bright = 0
                for row in scanlines(data, 768):
                    for r, g, b in zip(row[::3], row[1::3], row[2::3]):
                        luminance = (r + 2 * g + b) // 4
                        dark += luminance < 32
                        bright += luminance > 128
                    if dark >= 4096 and bright >= 1024:
                        break
                self.assertGreaterEqual(dark, 4096)
                self.assertGreaterEqual(bright, 1024)
