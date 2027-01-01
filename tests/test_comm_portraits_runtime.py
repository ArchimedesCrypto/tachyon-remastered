"""PRT1 transport, retail identity and a native x86 compatibility-context draw."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zlib import crc32

from PIL import Image, ImageChops

from tachyon import inventory
from tests.test_renderer import INCLUDE, compile_fixture
from tools.glide import extension, portraits, sources

KEYS = (INCLUDE / "portrait_keys.h").read_text("ascii")
PILOTS = "agtspk1 agtspk2 agtspk3 agtspk4 cathspk1 galgen1 piraspk1 solcom1 jakeface".split()


def pilots(root):
    # Keep the sparse fixture stable as additional quartets land.
    for name in PILOTS:
        path = portraits.ROOT / (name + ".png")
        shutil.copyfile(path, root / path.name)
    return portraits.pack(root)


class PortraitTests(unittest.TestCase):
    def test_ledger_and_disjoint_keys(self):
        ledger = (INCLUDE.parents[1] / "docs/portraits-news-inventory.md").read_text("utf8")
        names = [name for row in ledger.splitlines() if row.startswith("| E14 comm ")
                 for name in row.split("`")[1].split()]
        self.assertEqual(len(names), 151)
        self.assertEqual(len(portraits.SLOTS), 125)
        self.assertCountEqual(names, [*portraits.SLOTS, *portraits.STILLS])
        rows = re.findall(r"0x([0-9a-f]{16})ULL, (\d+)}, // (\w+)", KEYS)
        tags = {int(tag, 16) for tag, _, _ in rows}
        self.assertEqual((len(rows), len(tags)), (150, 150))
        self.assertCountEqual([name for _, _, name in rows] + ["FJAKEFAC"], names)
        self.assertIn("// JAKEFACE / FJAKEFAC", KEYS)
        for _, slot, name in rows:
            target = name[1:] + "1" if name.startswith("F") else name
            self.assertEqual(portraits.SLOTS[int(slot) - 1], target)
        # The still study header documents aliases of existing PRT1 slots.
        stills = (INCLUDE / "comm_stills_keys.h").read_text("ascii")
        aliases = {int(tag, 16) for tag in re.findall(r"0x([0-9a-f]+)ULL", stills)}
        expected = {int(tag, 16) for tag, _, name in rows if name.startswith("F") or name == "JAKEFACE"}
        self.assertEqual(aliases, expected)
        self.assertEqual(len(aliases), 26)
        existing = set()
        for path in INCLUDE.iterdir():
            if path.suffix in (".h", ".cpp") and path.name not in ("portrait_keys.h", "comm_stills_keys.h"):
                existing.update(int(tag, 16) for tag in re.findall(
                    r"0x([0-9a-f]+)ULL\b", path.read_text("utf8"), re.I))
        self.assertGreaterEqual(len(existing), 1044)
        self.assertFalse(tags & existing)
        for name in ("comm_portraits.cpp", "comm_portraits.h", "portrait_keys.h"):
            self.assertEqual(extension.SOURCES.count(name), 1)

    def test_all_retail_uploads(self):
        try:
            archive = inventory.locate() / "Tachyon.pff"
        except FileNotFoundError:
            self.skipTest("Retail PFF unavailable")
        self.assertEqual(portraits.key_header(archive), KEYS)

    def test_sparse_round_trip(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            self.assertEqual(portraits.pack(root), portraits.HEADER.pack(b"PRT1", 0, 0))
            packet = pilots(root)
            magic, count, checksum = portraits.HEADER.unpack_from(packet)
            self.assertEqual((magic, count), (b"PRT1", len(PILOTS)))
            pos = portraits.HEADER.size + count * portraits.ENTRY.size
            table = packet[portraits.HEADER.size:pos]
            self.assertEqual(crc32(table), checksum)
            for name, (slot, crc) in zip(PILOTS, portraits.ENTRY.iter_unpack(table), strict=True):
                self.assertEqual(portraits.SLOTS[slot - 1].lower(), name)
                with Image.open(root / (name + ".png")) as image:
                    pixels = image.tobytes()
                self.assertEqual(packet[pos:pos+len(pixels)], pixels)
                self.assertEqual(crc32(pixels), crc)
                pos += len(pixels)
            self.assertEqual(pos, len(packet))
            for mode, size in (("RGBA", 128), ("RGB", 512)):
                Image.new(mode, (size, size)).save(root / "agtspk1.png")
                with self.assertRaises(ValueError):
                    portraits.pack(root)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_gl_draw_and_fallback(self):
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).exists():
            self.skipTest("OpenGLide cache not populated")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            stage = root / "driver"
            sources.unpack(sources.ARCHIVE.read(cache, False), stage)
            extension.integrate(stage)
            bridge = (stage / "GLRender.cpp").read_text("latin1")
            self.assertLess(bridge.index("comm_portraits::draw("), bridge.index("glDrawArrays("))
            self.assertIn("comm_portraits::release();", (stage / "materials.cpp").read_text("utf8"))
            for header in sources.HEADERS:
                path = stage / header.name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(header.read(cache, False))
            exe = root / "test.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{stage}" /I"{stage}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags}):
                fixture = (Path(__file__).parent / "renderer/portrait_draw.cpp").read_text()
                loader = (INCLUDE / "scene.cpp").read_text().split("namespace scene {", 1)[1].split("namespace {", 1)[0]
                source = root / "portrait.cpp"
                source.write_text(fixture + "\n#define GlideMsg printf\nnamespace scene {" + loader + "}")
                compile_fixture(source, exe)
            packet = pilots(root)
            (root / "valid.pack").write_bytes(portraits.pack())
            (root / "sparse.pack").write_bytes(packet)
            for name, offset in (("table", 12), ("pixel", 12 + len(PILOTS) * 8)):
                bad = bytearray(packet)
                bad[offset] ^= 1
                (root / (name + ".pack")).write_bytes(bad)
            (root / "short.pack").write_bytes(packet[:-1])
            output = subprocess.check_output([exe], cwd=root, timeout=45)
            print(output.decode().strip())
            for i, name in enumerate(portraits.SLOTS):
                with Image.open(portraits.ROOT / (name.lower() + ".png")) as image:
                    bg = Image.new("RGBA", image.size, (0, 0, 255, 255))
                    expected = Image.alpha_composite(bg, image).convert("RGB")
                actual = Image.frombytes("RGB", expected.size, (root / f"{i}.rgb").read_bytes(),
                                         "raw", "RGB", 0, -1)
                for _, error in ImageChops.difference(expected, actual).getextrema():
                    self.assertLessEqual(error, 1, name)
