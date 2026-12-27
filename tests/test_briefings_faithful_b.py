"""Offline checks for the restaged Job Board illustrations in slots 7 through 11."""

from importlib.util import find_spec
from pathlib import Path
from unittest import TestCase, main, skipUnless

from tools.glide import briefings
from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
PLATES = {
    "europa": (768, 576),
    "combat": (768, 576),
    "mines": (768, 576),
    "convoy": (1280, 805),
    "rescue": (1280, 805),
}


def chunks(data):
    offset = 8
    while offset < len(data):
        size = int.from_bytes(data[offset : offset + 4], "big")
        yield data[offset + 4 : offset + 8]
        offset += 12 + size


class FaithfulPlates(TestCase):
    def test_slots(self):
        slots = {briefings.PICTURES[i][0]: briefings.PICTURES[i][1:] for i in range(7, 12)}
        self.assertEqual(slots, PLATES)

    @skipUnless(find_spec("PIL"), "Install Pillow to check the plates")
    def test_mode_size_and_content(self):
        from PIL import Image, ImageStat

        pixels = set()
        for name, size in PLATES.items():
            with self.subTest(plate=name), Image.open(briefings.ROOT / (name + ".png"), formats=["PNG"]) as im:
                self.assertEqual((im.mode, im.size), ("RGB", size))
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pixels.add(im.tobytes())
        self.assertEqual(len(pixels), len(PLATES))

    def test_no_text_chunks(self):
        for name in PLATES:
            with self.subTest(plate=name):
                data = (briefings.ROOT / (name + ".png")).read_bytes()
                self.assertFalse({b"tEXt", b"zTXt", b"iTXt", b"eXIf"} & set(chunks(data)))
                self.assertTrue(scrub.strip_png_text(data) == data)

    def test_privacy(self):
        for path in (
            *(briefings.ROOT / (name + ".png") for name in PLATES),
            ROOT / "tools/studio/briefings_faithful_b.py",
            Path(__file__).resolve(),
        ):
            with self.subTest(file=path.name):
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), path.read_bytes())), [])


if __name__ == "__main__":
    main()
