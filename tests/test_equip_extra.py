"""Offline asset checks and an independent retail PCX -> draw key oracle."""
import hashlib
from pathlib import Path
import re
import struct
import unittest

from PIL import Image

from tachyon.archive import Region, directory
from tachyon.inventory import locate
from tools.studio import equip_extra as extra, equipment_icons, scrub


ROW = re.compile(r'    \{"([A-Z0-9]+)", (32|64), (32), 0x([0-9a-f]{16})ULL\},')


def retail_key(raw):
    # Decode single-plane PCX RLE independently of Pillow and the generator.
    left, top, right, bottom = struct.unpack_from("<4H", raw, 4)
    w, h = right-left+1, bottom-top+1
    stride, = struct.unpack_from("<H", raw, 66)
    if raw[2:4] != bytes((1, 8)) or raw[65] != 1 or raw[-769] != 12 or stride < w:
        raise ValueError("Expected indexed PCX with trailing VGA palette")
    encoded = iter(raw[128:-769])
    indices = bytearray()
    while len(indices) < stride*h:
        code = next(encoded)
        if code >= 192:
            indices.extend([next(encoded)] * (code & 63))
        else:
            indices.append(code)
    if len(indices) != stride*h:
        raise ValueError("Invalid PCX run length")

    colors = list(struct.iter_unpack("BBB", raw[-768:]))
    pixels = bytearray()
    for y in range(h):
        for index in indices[y*stride:y*stride+w]:
            r, g, b = colors[index]
            # Palette slot zero alone is transparent, including on green-key cards.
            word = 32768 + (r//8)*1024 + (g//8)*32 + b//8 if index else 0
            pixels.extend(struct.pack("<H", word))
    value = 0xcbf29ce484222325
    for byte in pixels:
        value = ((value ^ byte) * 0x100000001b3) % (1 << 64)
    return w, h, f"{value:016x}"


class ExtraEquipmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        header = extra.HEADER.read_text("ascii")
        cls.lines = [line for line in header.splitlines() if line.strip().startswith("{")]
        cls.rows = {n: (int(w), int(h), key) for n, w, h, key in ROW.findall(header)}
        primary = extra.HEADER.with_name("icon_keys.h").read_text("ascii")
        cls.primary = dict(re.findall(r'\{"(\w+)", Category::\w+, \d+, 32, 0x([0-9a-f]{16})ULL', primary))

    def test_header(self):
        self.assertEqual(len(self.lines), 50)
        for line in self.lines:
            self.assertIsNotNone(ROW.fullmatch(line), line)
        self.assertEqual(len(self.rows), 50)
        self.assertEqual({n: row[:2] for n, row in self.rows.items()}, extra.SIZES)
        # Preserve the stem-to-key association even on machines without the game.
        digest = hashlib.sha256("".join(line.strip() for line in self.lines).encode())
        self.assertEqual(digest.hexdigest(),
                         "5ec1b94abe893b6bc7131fbe1c7b013a9a9639a1e16798aefd2d28c4d30c688a")

    def test_aliases(self):
        self.assertEqual(extra.ALIASES, {"CORONAM": "CORONA", "EMPMENU": "EMPBURST"})
        tags = [row[2] for row in self.rows.values()]
        self.assertEqual(len(set(tags)), 49)
        self.assertEqual(set(tags).intersection(self.primary.values()), {self.primary["EMPBURST"]})
        self.assertEqual(self.rows["CORONA"], self.rows["CORONAM"])
        self.assertEqual(self.rows["EMPMENU"][2], self.primary["EMPBURST"])
        for alias, canonical in extra.ALIASES.items():
            folder = extra.OUTPUT if canonical in self.rows else equipment_icons.OUTPUT
            with Image.open(extra.OUTPUT / f"{alias}.png") as a, Image.open(folder / f"{canonical}.png") as b:
                self.assertEqual(a.tobytes(), b.tobytes(), alias)

    def test_pngs(self):
        self.assertEqual({p.stem for p in extra.OUTPUT.glob("*.png")}, set(self.rows))
        unique = set()
        for name, (w, h, _) in self.rows.items():
            path = extra.OUTPUT / f"{name}.png"
            with self.subTest(name=name), Image.open(path) as image:
                self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGBA", (4*w, 4*h)))
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
                self.assertFalse(image.info)
                self.assertFalse(image.text)
                data = path.read_bytes()
                self.assertEqual(scrub.strip_png_text(data), data)
                unique.add(hashlib.sha256(image.tobytes()).digest())
        self.assertEqual(len(unique), 49)

    def test_privacy(self):
        paths = [Path(extra.__file__), extra.HEADER, Path(__file__), *extra.OUTPUT.glob("*.png")]
        for path in paths:
            self.assertEqual(list(scrub.findings(path.relative_to(extra.ROOT), path.read_bytes())), [], path.name)

    def test_retail(self):
        try:
            path = locate() / "TACHYON.PFF"
        except FileNotFoundError:
            self.skipTest("Retail archive unavailable")
        if not path.is_file():
            self.skipTest("Retail archive unavailable")
        with path.open("rb") as stream:
            entries = directory(Region(stream, path.name, 0, path.stat().st_size))[1]
            expected = {**self.rows, "EMPBURST": (64, 32, self.primary["EMPBURST"])}
            for name, row in expected.items():
                with self.subTest(name=name):
                    entry = entries[name + ".PCX"]
                    self.assertEqual(retail_key(entry.read(0, entry.size)), row)
