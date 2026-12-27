"""E13 widget plates, draw keys and pack. Run python -m unittest tests.test_ui_widgets."""
import re
from struct import iter_unpack
import unittest
from zlib import crc32

import numpy as np
from PIL import Image

from tools.glide import ui_widgets as kit
from tools.studio import ui_widgets as art


def plate(name):
    with Image.open(kit.ROOT / (name.lower() + ".png")) as image:
        return image.copy()


class WidgetTests(unittest.TestCase):
    def test_plates(self):
        self.assertEqual(len(kit.SIZES), 26)
        self.assertEqual({p.name for p in kit.ROOT.iterdir()}, {n.lower() + ".png" for n in kit.SIZES})
        self.assertEqual({n: (s.width, s.height) for n, s in art.SHEETS.items()}, kit.SIZES)
        for name, (width, height) in kit.SIZES.items():
            with self.subTest(name=name):
                path = kit.ROOT / (name.lower() + ".png")
                data = path.read_bytes()
                chunks, at = [], 8
                while at < len(data):
                    chunks.append(data[at + 4:at + 8])
                    at += 12 + int.from_bytes(data[at:at + 4], "big")
                self.assertEqual(set(chunks), {b"IHDR", b"IDAT", b"IEND"})
                with Image.open(path) as image:
                    self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGBA", (width * 4, height * 4)))
                    alpha = image.getchannel("A")
                    self.assertEqual(alpha.getextrema()[1], 255)
                    # Nothing may stray below the last animation frame.
                    sheet = art.SHEETS[name]
                    self.assertLessEqual(alpha.getbbox()[3], sheet.step * sheet.frames * 4)

    def test_generator(self):
        for name in ("GLD_SPR2", "SCR6_SPR", "SLT_SPR3", "LGT5_SPR"):
            self.assertEqual(art.render(name).tobytes(), plate(name).tobytes(), name)

    def test_animation(self):
        for name, sheet in art.SHEETS.items():
            if sheet.frames == 1:
                continue
            image, step = plate(name), sheet.step * 4
            frames = [image.crop((0, i * step, image.width, (i + 1) * step)) for i in range(sheet.frames)]
            unique = len({f.tobytes() for f in frames})
            if name.startswith("GLD_SPR") and name != "GLD_SPR7":
                self.assertEqual(unique, 2, name)
                self.assertEqual(frames[0].tobytes(), frames[2].tobytes())
            elif name.endswith("SPR7"):
                # Idle and disabled states are blank.
                self.assertEqual([f.getbbox() is None for f in frames], [True, False, False, True])
            else:
                self.assertEqual(unique, sheet.frames, name)

    def test_keys(self):
        slots = kit.SLOTS
        self.assertEqual(sum(s.frame < 0 for s in slots), 31)
        self.assertEqual(sum(s.frame >= 0 for s in slots), 68)
        for s in slots:
            self.assertTrue(all(n & (n - 1) == 0 and n <= 256 for n in (s.width, s.height)))
            self.assertLessEqual(max(s.width, s.height), 8 * min(s.width, s.height))
        ours = {s.tag for s in slots}
        self.assertEqual(len(ours), len(slots))
        others = 0
        for path in sorted(kit.HERE.iterdir()):
            if path == kit.KEYS or path.suffix not in (".h", ".cpp", ".py"):
                continue
            tags = {int(t, 16) for t in re.findall(r"0x([0-9a-fA-F]{12,16})(?![0-9a-fA-F])", path.read_text("utf-8"))}
            others += len(tags)
            self.assertFalse(tags & ours, path.name)
        self.assertGreater(others, 12000)
        table = (kit.HERE.parents[1] / "art/surface-bindings.csv").read_text("ascii")
        self.assertFalse({int(t, 16) for t in re.findall(r"\b[0-9a-f]{16}\b", table)} & ours)

    def test_retail(self):
        try:
            images = kit.retail()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        shared = []
        rows = tuple(kit.slots(images, shared))
        self.assertEqual(rows, kit.SLOTS)
        self.assertEqual(kit.KEYS.read_text("ascii"), kit.header(rows))
        owners = {s.tag: s for s in rows}
        plates = {name: plate(name) for name in images}
        for name, region, tag in shared:
            # One key can only show one picture, so the shared art must agree.
            mine, theirs = (kit.tile(plates[n], *(v * 4 for v in r[:4])).tobytes()
                            for n, r in ((name, region), (owners[tag].stem, owners[tag][2:])))
            self.assertEqual(mine, theirs, name)
        for name, image in images.items():
            sheet = art.SHEETS[name]
            old = np.asarray(image) != 0
            old = old[:sheet.step * sheet.frames]  # BSC1 has stray matte rows at its foot.
            alpha = np.asarray(plates[name].getchannel("A"), float)
            new = alpha.reshape(image.height, 4, image.width, 4).mean((1, 3))[:len(old)] > 127
            overlap = (old & new).sum() / (old | new).sum()
            self.assertGreater(overlap, .95 if name.startswith("SCR") else .99, name)

    def test_pack(self):
        data = kit.pack()
        self.assertEqual(len(data), kit.MAX_BYTES)
        magic, count, checksum = kit.HEADER.unpack_from(data)
        self.assertEqual((magic, count, kit.FILENAME), (b"WGT1", len(kit.SLOTS), "LabWidgets.pack"))
        at = kit.HEADER.size + kit.ENTRY.size * count
        table = data[kit.HEADER.size:at]
        self.assertEqual(crc32(table), checksum)
        for number, ((tag, slot, checksum), s) in enumerate(zip(iter_unpack(kit.ENTRY.format, table), kit.SLOTS), 1):
            size = s.width * 4, s.height * 4
            pixels = data[at:at + size[0] * size[1] * 4]
            at += len(pixels)
            self.assertEqual((tag, slot, crc32(pixels)), (s.tag, number, checksum))
            used = min(size[0], kit.SIZES[s.stem][0] * 4), s.rows * 4
            view = Image.frombytes("RGBA", size, pixels)
            self.assertIsNone(view.crop((0, used[1], *size)).getbbox() if used[1] < size[1] else None)
            source = plate(s.stem).crop((0, s.top * 4, used[0], s.top * 4 + used[1]))
            self.assertEqual(view.crop((0, 0, *used)).tobytes(), source.tobytes())
        self.assertEqual(at, len(data))


if __name__ == "__main__":
    unittest.main()
