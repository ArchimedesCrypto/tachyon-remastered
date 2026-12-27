"""ICN1 integrity, complete key coverage and native x86 draw/readback."""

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

from tests.test_renderer import INCLUDE, compile_fixture
from tools.glide import extension, shipyard_views, sources, ui_icons, ui_widgets
from tools.glide.ui_icons import HEADER, ENTRY, ROOT, SLOTS


class IconRuntimeTests(unittest.TestCase):
    def test_disjoint_keys(self):
        headers = {"icon_keys.h", "wire_keys.h", "wingmen_keys.h", "cargo_keys.h",
                   "equip_extra_keys.h", "misc_2d_keys.h"}
        for name in (*headers, "ui_icons.h", "ui_icons.cpp", "streamed_plates.h"):
            self.assertEqual(extension.SOURCES.count(name), 1)
        tags = {tag for _, tag, _ in SLOTS}
        self.assertEqual((len(SLOTS), len(tags)), (171, 171))
        self.assertEqual(SLOTS[122][0].stem, "cl1b")
        self.assertEqual({p.stem for p in (ROOT / "equip_extra/r01").glob("*.png")} -
                         {p.stem for p, _, _ in SLOTS[123:]}, {"CORONAM", "EMPMENU"})
        existing = set()
        for path in INCLUDE.iterdir():
            if path.suffix in (".h", ".cpp") and path.name not in headers:
                existing.update(int(tag, 16) for tag in re.findall(
                    r"0x([0-9a-f]+)ULL\b", path.read_text("utf8"), re.I))
        self.assertGreaterEqual(len(existing), 1195)
        self.assertFalse(tags & existing)

    def test_full_round_trip(self):
        packet = ui_icons.pack()
        self.assertEqual(len(packet), ui_icons.MAX_BYTES)
        magic, count, checksum = HEADER.unpack_from(packet)
        self.assertEqual((magic, count), (b"ICN1", 171))
        pos = HEADER.size + count * ENTRY.size
        table = packet[HEADER.size:pos]
        self.assertEqual(crc32(table), checksum)
        for i, (tag, slot, crc) in enumerate(ENTRY.iter_unpack(table), 1):
            path, expected, size = SLOTS[i - 1]
            self.assertEqual((slot, tag), (i, expected))
            with Image.open(ROOT / path) as image:
                self.assertEqual(image.size, size)
                pixels = image.tobytes()
            self.assertEqual(crc32(pixels), crc)
            self.assertEqual(packet[pos:pos+len(pixels)], pixels)
            pos += len(pixels)
        self.assertEqual(pos, len(packet))

    def test_sparse_and_invalid_art(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            self.assertEqual(ui_icons.pack(root), HEADER.pack(b"ICN1", 0, 0))
            path, tag, size = SLOTS[-1]
            (root / path).parent.mkdir(parents=True)
            shutil.copyfile(ROOT / path, root / path)
            packet = ui_icons.pack(root)
            self.assertEqual(ENTRY.unpack_from(packet, HEADER.size)[:2], (tag, 171))
            for mode, dims in (("RGB", size), ("RGBA", (128, 128))):
                Image.new(mode, dims).save(root / path)
                with self.assertRaises(ValueError):
                    ui_icons.pack(root)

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
            self.assertLess(bridge.index("ui_icons::draw("), bridge.index("glDrawArrays("))
            self.assertIn("ui_icons::release();", (stage / "materials.cpp").read_text("utf8"))
            for header in sources.HEADERS:
                path = stage / header.name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(header.read(cache, False))
            exe = root / "test.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{stage}" /I"{stage}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags}):
                compile_fixture(Path(__file__).parent / "renderer/ui_icons_draw.cpp", exe)
            (root / "valid.pack").write_bytes(ui_icons.pack())
            slots = (1, 2, 55, 66, 88, 123, 124, 171)
            for slot in slots:
                path = SLOTS[slot - 1][0]
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, root / path)
            packet = ui_icons.pack(root)
            (root / "short.pack").write_bytes(packet[:-1])
            bad = bytearray(packet)
            bad[HEADER.size] ^= 1
            (root / "table.pack").write_bytes(bad)
            pos = HEADER.size + ENTRY.size * len(slots)
            HEADER.pack_into(bad, 0, b"ICN1", len(slots), crc32(bad[HEADER.size:pos]))
            (root / "stale.pack").write_bytes(bad)
            bad = bytearray(packet)
            for slot in slots:
                if slot != 2:
                    bad[pos] ^= 1
                width, height = SLOTS[slot - 1][2]
                pos += width * height * 4
            (root / "pixel.pack").write_bytes(bad)
            views = bytearray(shipyard_views.pack())
            (root / "views.pack").write_bytes(views)
            offset = HEADER.size + ENTRY.size * len(shipyard_views.SLOTS)
            views[offset] ^= 1
            (root / "broken.pack").write_bytes(views)
            views[offset] ^= 1
            widgets = bytearray(ui_widgets.pack())
            (root / "widgets.pack").write_bytes(widgets)
            widgets[HEADER.size + ENTRY.size * len(ui_widgets.SLOTS)] ^= 1
            (root / "bad-widget.pack").write_bytes(widgets)
            del widgets
            print(subprocess.check_output([exe], cwd=root, timeout=60).decode().strip())
            with (root / "widgets.bin").open("rb") as capture:
                for tile in ui_widgets.SLOTS:
                    w, h, top, rows = (v * 4 for v in (tile.width, tile.height, tile.top, tile.rows))
                    with Image.open(ui_widgets.ROOT / (tile.stem.lower() + ".png")) as sheet:
                        image = ui_widgets.tile(sheet, w, h, top, rows)
                    self.assertTrue(capture.read(w*h*4) == image.tobytes(), tile)
                    bg = Image.new("RGBA", (w, rows), (0, 0, 255, 255))
                    expected = Image.alpha_composite(bg, image.crop((0, 0, w, rows))).convert("RGB")
                    actual = Image.frombytes("RGB", (w, rows), capture.read(w*rows*3), "raw", "RGB", 0, -1)
                    for _, error in ImageChops.difference(expected, actual).getextrema():
                        self.assertLessEqual(error, 1, tile)
                self.assertFalse(capture.read(1))
            for slot, (path, _, (w, h)) in enumerate(shipyard_views.SLOTS, 1):
                size = w, 1024
                image = Image.frombytes("RGBA", size, bytes(views[offset:offset+w*1024*4]))
                offset += w*h*4
                bg = Image.new("RGBA", size, (0, 0, 255, 255))
                expected = Image.alpha_composite(bg, image).convert("RGB")
                actual = Image.frombytes("RGB", size, (root / f"view{slot}.rgb").read_bytes(),
                                         "raw", "RGB", 0, -1)
                for _, error in ImageChops.difference(expected, actual).getextrema():
                    self.assertLessEqual(error, 1, path)
            for slot, (path, _, size) in enumerate(SLOTS, 1):
                with Image.open(ROOT / path) as image:
                    bg = Image.new("RGBA", size, (0, 0, 255, 255))
                    expected = Image.alpha_composite(bg, image).convert("RGB")
                actual = Image.frombytes("RGB", size, (root / f"{slot}.rgb").read_bytes(),
                                         "raw", "RGB", 0, -1)
                for _, error in ImageChops.difference(expected, actual).getextrema():
                    self.assertLessEqual(error, 1, path)
