"""Offline staging checks plus an independent archive pass when installed."""
import re
import unittest
from zlib import crc32

from PIL import Image

from tools.glide import media_pack, plates, portraits, tagged_plates, ui_icons
from tools.glide import shipyard_views as views
from tools.studio import scrub

GROUPS = (("shipyard_views", views.SIZES, views.pack, b"SYV1"),
          ("comm_stills", views.STILLS, views.still_pack, b"CST1"))


def source(name):
    return (views.HERE / (name + ".h")).read_text("ascii")


def reference_key(image):
    # Scalar palette conversion independent of the vectorized header generator.
    palette = image.getpalette()
    words = [0]
    for i in range(3, 768, 3):
        r, g, b = palette[i:i + 3]
        words.append(32768 + (r // 8) * 1024 + (g // 8) * 32 + b // 8)
    value = 0xcbf29ce484222325
    for index in image.tobytes():
        for byte in words[index].to_bytes(2, "little"):
            value = (value ^ byte) * 0x100000001b3 % (1 << 64)
    return value


class ShipyardAndStills(unittest.TestCase):
    def test_keys(self):
        ships, stills = [
            {path.stem.upper(): tag for path, tag, _ in views.slots(folder, sizes)}
            for folder, sizes, _, _ in GROUPS
        ]
        self.assertEqual((len(ships), len(stills)), (16, 26))
        self.assertEqual(len({hull for hull, _ in views.VIEWS.values()}), 11)
        self.assertEqual((ships["ORION"], ships["MAKO"]), (plates.KITE.tag, plates.SABLE.tag))
        tags = set(ships.values()) | set(stills.values())
        self.assertEqual(len(tags), 42)
        world = {int(t, 16) for t in re.findall(r"\{0x(\w+)ULL,\d+,\d+,", source("world_keys"))}
        self.assertEqual(len(world), 23974)
        self.assertFalse(tags & world)
        existing = {tag for _, tag, _ in (*ui_icons.SLOTS, *media_pack.SLOTS)} | {media_pack.FINA_CLEAR}
        for table in ("deck", "map_keys", "terminal_keys", "frontend_keys", "sky_keys",
                      "encyclopedia_keys"):
            existing.update(int(t, 16) for t in re.findall(r"0x([\da-f]+)ULL", source(table), re.I))
        self.assertFalse(tags & existing)
        aliases = re.findall(r"0x(\w+)ULL, (\d+)\}, // (.+)", source("portrait_keys"))
        all_keys = {int(t, 16) for t in re.findall(r"0x([0-9a-f]+)ULL", source("portrait_keys"))}
        self.assertEqual(len(existing | all_keys), 1822)
        for name, tag in stills.items():
            slot = portraits.SLOTS.index(portraits.STILLS[name]) + 1
            label = "JAKEFACE / FJAKEFAC" if name == "FJAKEFAC" else name
            self.assertIn((f"{tag:016x}", str(slot), label), aliases)
        self.assertEqual(tags & {int(t, 16) for t, _, _ in aliases}, set(stills.values()))

    def test_archive(self):
        from tachyon.inventory import locate

        try:
            locate()
        except FileNotFoundError:
            self.skipTest("No retail installation")
        for folder, sizes, _, _ in GROUPS:
            images = views.retail(sizes)
            self.assertEqual(views.header(folder, images), source(folder + "_keys"))
            for path, tag, _ in views.slots(folder, sizes):
                name = path.stem.upper()
                im = images[name]
                if name in views.VIEWS:
                    im = im.crop((0, 0, 128 if name == "MAKO" else 256, 256))
                else:
                    with Image.open(views.ROOT / path) as plate:
                        mask = plate.getchannel("A").resize(im.size)
                        self.assertEqual(bytes(v >= 128 for v in mask.tobytes()),
                                         bytes(v != 0 for v in im.tobytes()), name)
                self.assertEqual(reference_key(im), tag, name)

    def test_assets_and_roundtrip(self):
        for folder, sizes, build, magic in GROUPS:
            slots = views.slots(folder, sizes)
            data = memoryview(build())
            start = tagged_plates.HEADER.size
            offset = start + len(slots) * tagged_plates.ENTRY.size
            self.assertEqual(tagged_plates.HEADER.unpack_from(data),
                             (magic, len(slots), crc32(data[start:offset])))
            for i, (path, tag, size) in enumerate(slots, 1):
                file = views.ROOT / path
                self.assertEqual(list(scrub.findings(file.relative_to(views.ROOT.parents[1]),
                                                     file.read_bytes())), [])
                name = path.stem.upper()
                with Image.open(file) as im:
                    im.load()
                    self.assertEqual((im.mode, im.info, im.n_frames), ("RGBA", {}, 1))
                    if name in views.VIEWS:
                        scale = 8 if name in views.TALL else 16
                        self.assertEqual(im.size, (256 * scale, 4096))
                        bounds = tuple(round(c / scale) for c in im.getbbox())
                        self.assertEqual(bounds, views.VIEWS[name][1], name)
                        if name == "MAKO":
                            im = im.crop((0, 0, 2048, 4096))
                        pixels = im.resize(size, Image.Resampling.LANCZOS).tobytes()
                    else:
                        self.assertEqual(im.size, (512, 512))
                        pixels = im.tobytes()
                self.assertEqual(tagged_plates.ENTRY.unpack_from(data, start), (tag, i, crc32(pixels)))
                self.assertTrue(data[offset:offset + len(pixels)] == pixels, name)
                start += tagged_plates.ENTRY.size
                offset += len(pixels)
            self.assertEqual(offset, len(data))
