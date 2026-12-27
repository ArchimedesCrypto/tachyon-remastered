"""Wide Job Board batch B. Only the archive parity check needs a local install."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import unittest

from PIL import Image, ImageStat

from tachyon.archive import Region, directory
from tachyon.inventory import locate
from tools.studio import scrub
from tools.studio.tns_news_plates import draw_key


ROOT = Path(__file__).resolve().parents[1]
PLATES = ROOT / "assets/studies/briefings_large_b/r01"
GLIDE = ROOT / "tools/glide"
HEADER = GLIDE / "briefing_large_b_keys.h"
EXPECTED = {
    "JOBFRN27": 0x572742AC01F4321F,
    "JOBG16": 0x363BB52AA5B66385,
    "JOBGAL07": 0xE9AE50CBAB101349,
    "JOBGAL08": 0x2790BCF5B3C78A52,
    "JOBGAL09": 0xFDFC5900D4CC8F22,
    "JOBGC01B": 0x479E769D6999DB4E,
    "JOBGC06": 0x969C5A8E302EDC22,
    "JOBGC51": 0x7CF7701AA329388A,
    "JOBI11": 0xB40DBD03EC2342BE,
    "JOBI34A": 0xC59EAD93A950681D,
    "JOBI34B": 0x1F0140F9CA929FA9,
    "JOBI35A": 0xB128DA0A8465A76D,
    "JOBI35B": 0x5683E0B29F25C5B1,
    "JOBI36": 0xE0331179BAA6E873,
    "JOBI37": 0x48A6586968420C8D,
    "JOBI38": 0x614DEE321D701ECE,
    "JOBI39": 0xB6FFABEAD90FED5D,
}


def menu_indices(data):
    """Reproduce space.exe's 8-bit PCX path, including the three-plane exception.

    Menu calls at 439943 and 439D65 use 4A2EB0. 4A3430 sizes the buffer by
    stride times height, ignoring plane count. 4A35D0/4A34C0 expand only
    that many RLE bytes. 4A36E0 reads the last 768 bytes as RGB triples
    even without a palette marker. Glide hashes the resulting upload.
    """
    stream = iter(data[128:-768])
    indices = bytearray()
    while len(indices) < 256 * 256:
        value = next(stream)
        if value >= 192:
            indices.extend([next(stream)] * (value & 63))
        else:
            indices.append(value)
    image = Image.frombytes("P", (256, 256), bytes(indices[:65536]))
    image.putpalette(data[-768:])
    return image


class LargeBriefingsB(unittest.TestCase):
    def test_plates(self):
        paths = sorted(PLATES.glob("*.png"))
        self.assertEqual(
            {p.name for p in paths}, {stem.lower() + ".png" for stem in EXPECTED}
        )
        pixels = set()
        for path in paths:
            with self.subTest(plate=path.name), Image.open(path, formats=["PNG"]) as im:
                self.assertEqual(im.size, (1280, 805))
                self.assertEqual(im.mode, "RGB")
                self.assertFalse(im.is_animated)
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(sha256(im.tobytes()).digest())
        self.assertEqual(len(pixels), 17)

    def test_draw_keys(self):
        header = HEADER.read_text(encoding="utf-8")
        rows = re.findall(r"0x([0-9a-fA-F]{16})ULL,\s*// (\w+)", header)
        self.assertEqual(
            [(name, int(tag, 16)) for tag, name in rows], list(EXPECTED.items())
        )
        tags = [int(v, 16) for v in re.findall(r"0[xX][0-9a-fA-F]+", header)]
        self.assertEqual(len(tags), 17)
        self.assertEqual(len(set(tags)), 17)
        self.assertNotIn(0, tags)
        for path in [GLIDE / "job_board.h", *GLIDE.glob("briefing*keys.h")]:
            if path != HEADER:
                with self.subTest(header=path.name):
                    existing = {
                        int(v, 16)
                        for v in re.findall(
                            r"0[xX][0-9a-fA-F]+", path.read_text(encoding="utf-8")
                        )
                    }
                    self.assertFalse(existing.intersection(tags))

    def test_retail_parity(self):
        try:
            archive = locate() / "TACHYON.PFF"
            stream = archive.open("rb")
        except FileNotFoundError:
            self.skipTest("Retail installation unavailable")
        with stream:
            entries = directory(
                Region(stream, archive.name, 0, archive.stat().st_size)
            )[1]
            for name, tag in EXPECTED.items():
                with self.subTest(stem=name):
                    entry = entries[name + ".PCX"]
                    data = entry.read(0, entry.size)
                    self.assertEqual(data[:4], bytes([10, 5, 1, 8]))
                    self.assertEqual(
                        data[65:68], bytes([3 if name == "JOBG16" else 1, 0, 1])
                    )
                    indices = menu_indices(data)
                    with Image.open(BytesIO(data), formats=["PCX"]) as im:
                        self.assertEqual(im.size, (256, 256))
                        if name == "JOBG16":
                            self.assertEqual(im.mode, "RGB")
                            planes = im.split()
                            rows = b"".join(
                                channel.crop((0, y, 256, y + 1)).tobytes()
                                for y in range(86)
                                for channel in planes
                            )
                            self.assertEqual(indices.tobytes(), rows[:65536])
                        else:
                            self.assertEqual(im.mode, "P")
                            self.assertEqual(indices.tobytes(), im.tobytes())
                            self.assertEqual(indices.getpalette(), im.getpalette())
                    self.assertEqual(draw_key(indices), tag)
            # The shared thumbnail keys do not extend to the large route cards.
            for galspan, other in (("JOBGAL09", "JOBBOR09"), ("JOBGAL08", "JOBMYS09")):
                entry = entries[other + ".PCX"]
                self.assertNotEqual(
                    draw_key(menu_indices(entry.read(0, entry.size))), EXPECTED[galspan]
                )

    def test_clean_files(self):
        for path in [
            ROOT / "tools/studio/briefings_large_b.py",
            HEADER,
            Path(__file__).resolve(),
            *PLATES.glob("*.png"),
        ]:
            with self.subTest(file=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertTrue(
                        scrub.strip_png_text(data) == data, "PNG text metadata"
                    )
