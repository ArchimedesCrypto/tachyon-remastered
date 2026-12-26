import csv
from importlib.util import find_spec
import unittest

from tools.glide import fleet_packs, model, plates
from tools.studio import library


class FleetTests(unittest.TestCase):
    def test_studies_cover_roster(self):
        with (library.ROOT / "plan/fleet.csv").open(encoding="utf-8", newline="") as stream:
            aliases = {"ship.orion": "kite", "ship.mako": "sable"}
            expected = [aliases.get(row["id"], row["id"].removeprefix("ship."))
                        for row in csv.DictReader(stream)]
        self.assertCountEqual(library.FLYABLE, expected)
        with self.assertRaisesRegex(ValueError, "Unknown flyable"):
            fleet_packs.pack("relay")

    @unittest.skipUnless(find_spec("PIL"), "Fleet plates and embedded maps need Pillow")
    def test_bundled_plates(self):
        from PIL import Image

        catalog, plan = plates.SHIPYARD
        for study in library.FLYABLE:
            spec = library.specification(study)
            folder = library.location(spec, library.BUNDLED)
            for name, size in (
                ("review", (3840, 2160)),
                ("loadout", tuple(spec.get("loadout_px", plates.KITE.size))),
                ("catalog", catalog.size),
                ("plan", plan.size),
            ):
                with self.subTest(study=study, plate=name), Image.open(
                    folder / f"{name}.png", formats=["PNG"]
                ) as image:
                    self.assertEqual(image.size, size)
                    self.assertEqual(image.mode, "RGB" if name == "review" else "RGBA")
                    image.load()
                    if name == "review":
                        self.assertTrue(all(low < high for low, high in image.getextrema()))
                    else:
                        alpha = image.getchannel("A")
                        self.assertEqual(alpha.getextrema(), (0, 255))
                        left, top, right, bottom = alpha.getbbox()
                        self.assertTrue(0 < left < right < image.width)
                        self.assertTrue(0 < top < bottom < image.height)
                        if name == "plan":
                            self.assertLessEqual(right, 181 * 5)

    @unittest.skipUnless(find_spec("PIL"), "Embedded maps need Pillow")
    def test_bundled_ship_packets(self):
        for study in library.FLYABLE:
            with self.subTest(study=study):
                packet = fleet_packs.pack(study)
                self.assertEqual(packet[:4], b"SHP1")
                self.assertLessEqual(len(packet), model.HEADER.size + model.MAX_PAYLOAD)

    def test_reject_damaged_packet_before_reading_maps(self):
        packet = model.HEADER.pack(b"SHP1", 3, 0) + b"bad"
        with self.assertRaisesRegex(ValueError, "checksum"):
            fleet_packs.verify(packet, {}, {})
