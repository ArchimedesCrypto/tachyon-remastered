import hashlib
from io import BytesIO
from pathlib import Path
import re
import unittest

import numpy as np
from PIL import Image, ImageStat

from tachyon.archive import Region, directory
from tachyon.inventory import locate
from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/studies/misc_2d/r01"
HEADER = ROOT / "tools/glide/misc_2d_keys.h"
MAPS = {"MP_PRV" + s for s in "1A 1B 2A 2B 3A 3B 4A 4B 5A 6A".split()}
CARDS = {"DISPSTN", "DISPUTE", "VENUSTER", "MARSRENA"}
STEMS = MAPS | CARDS | {"CL1B", "MEGAGATE"}


def entries():
    return re.findall(r'\{"(\w+)", 0x([0-9a-f]{16})ULL\}', HEADER.read_text("ascii"))


class Misc2D(unittest.TestCase):
    def test_images(self):
        self.assertEqual(
            {p.name for p in OUTPUT.glob("*.png")}, {n.lower() + ".png" for n in STEMS}
        )
        pictures = set()
        for n in sorted(STEMS):
            with self.subTest(stem=n), Image.open(OUTPUT / (n.lower() + ".png")) as im:
                size = (
                    (636, 448)
                    if n in MAPS
                    else (1024, 1024)
                    if n in CARDS
                    else (512, 512)
                )
                self.assertEqual(
                    (im.format, im.size, im.mode),
                    ("PNG", size, "RGBA" if n == "CL1B" else "RGB"),
                )
                if n == "CL1B":
                    self.assertEqual(im.getchannel("A").getextrema(), (255, 255))
                if n in CARDS or n == "MEGAGATE":
                    edge = 376 if n == "MEGAGATE" else 644
                    color = (0, 255, 0) if n in {"MEGAGATE", "DISPUTE"} else (255, 0, 0)
                    self.assertEqual(
                        im.crop((0, edge, im.width, im.height)).getcolors(1),
                        [(im.width * (im.height - edge), color)],
                    )
                    width = 504 if n == "MEGAGATE" else 1024
                    if width == 504:
                        self.assertEqual(
                            im.crop((504, 0, 512, 376)).getcolors(1), [(8 * 376, color)]
                        )
                    im = im.crop((0, 0, width, edge))
                    self.assertNotEqual(
                        im.crop((0, edge - 1, width, edge)).getcolors(1),
                        [(width, color)],
                    )
                self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 5)
                pictures.add(hashlib.sha256(im.tobytes()).digest())
        self.assertEqual(len(pictures), 16)

    def test_pinned_keys(self):
        pairs = entries()
        self.assertEqual(len(pairs), 16)
        self.assertEqual(set(dict(pairs)), STEMS)
        self.assertEqual(len(set(dict(pairs).values())), 16)
        mapping = "\n".join(sorted(f"{n}={key}" for n, key in pairs))
        self.assertEqual(
            hashlib.sha256(mapping.encode("ascii")).hexdigest(),
            "c0c8e727c8bb522c963df5d866acf2f626038a74930ec490374cf53c5e62fe82",
        )

    def test_retail_parity(self):
        try:
            path = locate() / "TACHYON.PFF"
        except FileNotFoundError:
            self.skipTest("Requires a local retail installation")
        keys = dict(entries())
        with path.open("rb") as stream:
            files = directory(Region(stream, path.name, 0, path.stat().st_size))[1]
            for n in sorted(STEMS):
                with self.subTest(stem=n):
                    entry = files[n + ".PCX"]
                    with (
                        Image.open(BytesIO(entry.read(0, entry.size))) as pcx,
                        Image.open(OUTPUT / (n.lower() + ".png")) as im,
                    ):
                        self.assertEqual(im.size, tuple(d * 4 for d in pcx.size))
                        self.assertEqual(pcx.mode, "P")
                        if n in CARDS or n == "MEGAGATE":
                            self.assertEqual(
                                pcx.getbbox(),
                                (0, 0, 126, 94)
                                if n == "MEGAGATE"
                                else (0, 0, 256, 161),
                            )
                            self.assertEqual(
                                pcx.convert("RGB").getpixel((0, pcx.height - 1)),
                                im.getpixel((0, im.height - 1)),
                            )
                        # Independently encode the top mip from the PCX palette.
                        r, g, b = (
                            np.array(pcx.getpalette(), dtype=np.uint16).reshape(-1, 3)
                            >> 3
                        ).T
                        palette = 0x8000 | (r << 10) | (g << 5) | b
                        palette[0] = 0
                        words = np.zeros(
                            (128, 256) if n in MAPS else (pcx.height, pcx.width),
                            dtype="<u2",
                        )
                        words[: pcx.height, : pcx.width] = palette[np.asarray(pcx)]
                        tag = 14695981039346656037
                        for byte in words.tobytes():
                            tag = ((tag ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
                        self.assertEqual(f"{tag:016x}", keys[n])

    def test_privacy(self):
        for path in [
            Path(__file__).resolve(),
            HEADER,
            ROOT / "tools/studio/misc_2d.py",
            *OUTPUT.glob("*.png"),
        ]:
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(list(scrub.findings(path.relative_to(ROOT), data)), [])
                if path.suffix == ".png":
                    self.assertEqual(scrub.strip_png_text(data), data)
