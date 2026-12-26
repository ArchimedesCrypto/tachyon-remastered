"""Read the authored cabin and check pilot visibility on synthetic images."""

import importlib.util
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from zlib import crc32

from tools.glide import cabin


@skipUnless(importlib.util.find_spec("PIL"), "Install Pillow to check the cabin render")
class CabinTests(TestCase):
    def test_flight_packs_match_driver_and_keep_cab1_bytes(self):
        from tools.lab import revisions

        legacy = {
            "LabCabin.pack": (cabin.SOURCE, "2f01b1ea220696b7ce2755e43d419198b3a81b9bbf62a6a47b82d593b5a894af"),
            "LabSableCabin.pack": (cabin.SABLE, "bb149ef33bf8c8d2c29fb371e08f5614ae561a6fe83823effb4c5003f7571a27"),
        }
        for path, digest in legacy.values():
            self.assertEqual(sha256(cabin.pack(path)).hexdigest(), digest)
        expected = {f"Lab{path.parts[-4].title()}Cabin.pack": path for path in cabin.WINDOWS}
        self.assertEqual(cabin.FULL_PACKS, expected)
        header = Path(cabin.__file__).with_name("pillars.h").read_text("utf8")
        self.assertCountEqual(re.findall(r'"(Lab\w+Cabin\.pack)"', header), expected)
        packs = [name for name in revisions.FILES if name.endswith("Cabin.pack")]
        self.assertCountEqual(packs, [*legacy, *expected])
        self.assertEqual(len(packs), 11)
        self.assertEqual(revisions.FULL_CABINS, 9 * (24 + 4 * 2880 * 2160))
        self.assertGreaterEqual(revisions.MAX_ARCHIVE, revisions.FULL_CABINS + 4 * revisions.MAX_COMPONENT)

    def test_forward_render_has_two_clear_bands_and_correct_length(self):
        packet = cabin.pack()
        magic, w, h, above, below, check = cabin.HEADER.unpack_from(packet)
        self.assertEqual((magic, w, h, above, below), (b"CAB1", 2880, 2160, 216, 1404))
        self.assertEqual(len(packet), 24 + 4 * 2880 * 972)
        self.assertEqual(crc32(packet[24:]), check)
        self.assertTrue((cabin.SOURCE.parent / "source.blend").is_file())

    def test_courier_console_is_distinct_and_keeps_the_same_clear_window(self):
        packet = cabin.pack(cabin.SABLE)
        self.assertTrue((cabin.SABLE.parent / "source.blend").is_file())
        self.assertEqual(len(packet), 24 + 4 * 2880 * 972)
        self.assertEqual(crc32(packet[24:]), cabin.HEADER.unpack_from(packet)[-1])
        self.assertNotEqual(packet, cabin.pack())

    def test_pillared_cockpits_match_the_original_openings(self):
        images = {path: cabin.inspect(path) for path in cabin.WINDOWS}
        expected = {
            cabin.PHOENIX, cabin.MACE, cabin.WARHAMMER,
            cabin.CUTLASS, cabin.BATTLEAXE, cabin.CLAYMORE,
            cabin.POSEIDON, cabin.PEGASUS, cabin.ARCHANGEL,
        }
        self.assertEqual(set(images), expected)
        self.assertEqual(len({image.tobytes() for image in images.values()}), len(expected))
        for path in images:
            self.assertTrue((path.parent / "source.blend").is_file())
        # These original frame members cross the band that the Orion keeps clear.
        for path, points in {
            cabin.CUTLASS: ((134, 200), (510, 200), (320, 62), (320, 400)),
            cabin.BATTLEAXE: ((115, 200), (521, 200), (320, 333), (320, 451)),
            cabin.CLAYMORE: ((114, 200), (541, 200), (320, 365)),
            cabin.PHOENIX: ((316, 365), (222, 412), (410, 412)),
            cabin.MACE: ((168, 200), (475, 200), (320, 440)),
            cabin.WARHAMMER: ((70, 200), (580, 200), (320, 420)),
            cabin.POSEIDON: ((233, 35), (329, 38), (424, 35), (324, 365), (225, 470), (425, 470)),
            cabin.PEGASUS: ((20, 100), (225, 40), (430, 40), (625, 100), (324, 344), (145, 455), (505, 455), (324, 440)),
            cabin.ARCHANGEL: ((314, 35), (15, 130), (620, 130), (75, 410), (560, 410), (318, 350), (318, 470)),
        }.items():
            for x, y in points:
                self.assertEqual(images[path].getpixel((round(x * 4.5), round(y * 4.5)))[3], 255, (path, x, y))
            # The sight stays clear in every cockpit.
            self.assertEqual(images[path].getpixel((1440, 1080))[3], 0)

    def test_bora_side_windows_and_secondary_openings_are_clear(self):
        for path, points in {
            cabin.CUTLASS: ((320, 7), (52, 260), (590, 260)),
            cabin.BATTLEAXE: ((20, 20), (61, 260), (590, 260), (320, 380)),
            cabin.CLAYMORE: ((22, 320), (609, 320)),
        }.items():
            with self.subTest(path.parts[-4]):
                image = cabin.inspect(path)
                for x, y in points:
                    self.assertEqual(image.getpixel((round(x * 4.5), round(y * 4.5)))[3], 0)

    def test_galspan_cockpits_overlap_the_original_frames(self):
        from PIL import Image, ImageChops, ImageDraw

        for path in (cabin.POSEIDON, cabin.PEGASUS, cabin.ARCHANGEL):
            with self.subTest(path.parts[-4]):
                frame = Image.new("L", (cabin.WIDTH, cabin.HEIGHT), 255)
                for opening in cabin.WINDOWS[path]:
                    ImageDraw.Draw(frame).polygon([(x * 4.5, y * 4.5) for x, y in opening], fill=0)
                alpha = cabin.inspect(path).getchannel("A").point(lambda value: 255 * (value > 127))
                shared, joined = (
                    mix(alpha, frame).histogram()[255] for mix in (ImageChops.multiply, ImageChops.lighter)
                )
                self.assertGreater(shared / joined, 0.96)

    def test_full_frame_packets_preserve_pillars_and_fit_revision_limit(self):
        from tools.lab.revisions import MAX_COMPONENT
        from tools.release.installer import check_pack

        for name, path in cabin.FULL_PACKS.items():
            with self.subTest(path=path):
                packet = cabin.pack_full(path)
                check_pack(name, memoryview(packet))
                with self.assertRaisesRegex(ValueError, "cabin header"):
                    check_pack("LabCabin.pack", memoryview(packet))
                self.assertLess(len(packet), MAX_COMPONENT)
                pixels = memoryview(packet)[cabin.HEADER.size:]
                self.assertEqual(cabin.HEADER.unpack_from(packet),
                                 (b"CAB2", 2880, 2160, 0, 2160, crc32(pixels)))
                self.assertEqual(pixels, cabin.inspect(path).tobytes())
        with self.assertRaisesRegex(ValueError, "cabin header"):
            check_pack("LabPoseidonCabin.pack", cabin.pack(cabin.POSEIDON))

    def test_two_band_packet_refuses_pillared_cockpits(self):
        # Nothing crosses the middle of the Poseidon, so its art fits the packet.
        self.assertEqual(len(cabin.pack(cabin.POSEIDON)), 24 + 4 * 2880 * 972)
        for path in set(cabin.WINDOWS) - {cabin.POSEIDON}:
            with self.subTest(path.parts[-4]), self.assertRaisesRegex(ValueError, "window"):
                cabin.pack(path)

    def test_opening_check_finds_stray_pixels_and_gaps(self):
        from PIL import Image

        with TemporaryDirectory() as directory:
            path = Path(directory) / "study.png"
            Image.new("RGBA", (640, 480)).save(path)
            with self.assertRaisesRegex(ValueError, "RGBA"):
                cabin.pack_full(path, cabin.MACE)
            for point, color, error in (
                ((1440, 1080), (255, 0, 0, 1), "open window"),
                ((1440, 1980), (90, 80, 70, 254), "gap"),
            ):
                plate = cabin.inspect(cabin.MACE)
                plate.putpixel(point, color)
                plate.save(path, compress_level=1)
                with self.assertRaisesRegex(ValueError, error):
                    cabin.pack_full(path, cabin.MACE)

    def test_invalid_study_never_occupies_the_flight_window(self):
        from PIL import Image

        with TemporaryDirectory() as directory:
            path = Path(directory) / "study.png"
            Image.new("RGBA", (640, 480)).save(path)
            with self.assertRaisesRegex(ValueError, "RGBA"):
                cabin.pack(path)
            plate = Image.new("RGBA", (2880, 2160))
            plate.putpixel((1440, 1080), (255, 0, 0, 1))
            plate.save(path)
            with self.assertRaisesRegex(ValueError, "window"):
                cabin.pack(path)
            plate.putpixel((1440, 1080), (255, 0, 0, 0))
            plate.save(path)
            with self.assertRaisesRegex(ValueError, "band"):
                cabin.pack(path)
