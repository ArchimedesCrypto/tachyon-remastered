"""Offline checks for the E14 equipment and E05 HUD studies."""
from collections import Counter
import hashlib
import re
import unittest

from PIL import Image

from tools.studio.equipment_icons import ICONS, OUTPUT, ROOT


class IconTests(unittest.TestCase):
    def test_draw_keys(self):
        header = (ROOT / "tools/glide/icon_keys.h").read_text(encoding="ascii")
        rows = re.findall(
            r'\{"(\w+)", Category::(\w+), (32|64), 32, 0x([0-9a-f]{16})ULL\}', header)
        self.assertEqual(len(rows), 54)
        self.assertEqual({n: (c, int(w)) for n, c, w, _ in rows}, ICONS)
        self.assertEqual(Counter((c == "HUDGlyph", w) for _, c, w, _ in rows),
                         {(False, "32"): 19, (False, "64"): 28, (True, "64"): 7})
        tags = {tag for _, _, _, tag in rows}
        self.assertEqual(len(tags), 54)
        # Pin the verified archive keys without requiring a retail installation.
        self.assertEqual(hashlib.sha256("".join(sorted(tags)).encode()).hexdigest(),
                         "e5d42e49219be963b1d90a6e059201072ae530778dc0c47e851bbb4629a16ac5")

    def test_studies(self):
        self.assertEqual({p.stem for p in OUTPUT.glob("*.png")}, set(ICONS))
        seen = set()
        for name, (_, width) in ICONS.items():
            with self.subTest(name=name), Image.open(OUTPUT / (name + ".png")) as icon:
                self.assertEqual(icon.format, "PNG")
                self.assertEqual(icon.size, (width*4, 128))
                self.assertEqual(icon.mode, "RGBA")
                self.assertEqual(icon.getchannel("A").getextrema(), (0, 255))
                self.assertFalse(icon.text)
                digest = hashlib.sha256(icon.tobytes()).digest()
                self.assertNotIn(digest, seen)
                seen.add(digest)
