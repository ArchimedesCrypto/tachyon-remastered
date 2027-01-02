"""Wave 55 roster, radio and completion plate registration and in-flight readback."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from tests import test_faithful_hud_shields as shields
from tools.glide import media_pack, portraits, sources, ui_icons
from tools.studio.scrub import strip_png_text


class Plates(unittest.TestCase):
    def test_recruitment(self):
        for slot, name in ((68, "wing02"), (79, "wing13"), (123, "cl1b")):
            path, _, size = ui_icons.SLOTS[slot - 1]
            self.assertEqual(path.stem, name)
            with Image.open(ui_icons.ROOT / path) as image:
                self.assertEqual(image.size, size)

    def test_radio_quartets(self):
        for start, speaker in (
            (25, "CELSPEK"),
            (33, "DORSPK"),
            (53, "KCSPEK"),
            (65, "MISHSPK"),
            (69, "NOLTSPK"),
            (81, "PIXISPK"),
            (105, "SUSPK"),
            (109, "TARASPK"),
            (113, "TORASPK"),
            (117, "WING1SP"),
            (121, "WING2SP"),
        ):
            frames = set()
            for index, suffix in enumerate("ABCD" if start == 121 else "1234"):
                name = speaker + suffix
                self.assertEqual(portraits.SLOTS[start - 1 + index], name)
                path = portraits.ROOT / (name.lower() + ".png")
                data = path.read_bytes()
                self.assertEqual(strip_png_text(data), data)
                with Image.open(path) as image:
                    self.assertEqual(image.size, (512, 512))
                    frames.add(image.resize((64, 64)).tobytes())
            self.assertEqual(len(frames), 4, speaker)

    def test_completion_apertures(self):
        for slot, name in (
            (45, "NWS_SOL"),
            (52, "NWS_TWI"),
            (56, "NWS_SHUT"),
            (108, "NWS_OPEN"),
            (127, "NWS_023"),
            (152, "NWS_ONRL"),
            (153, "NWS_RRY1"),
            (157, "NWS_SIS2"),
            (183, "NWS_ATKN"),
            (184, "NWS_CASS"),
            (185, "NWS_HAJD"),
            (187, "NWS_MALK"),
            (248, "JOBGC01B"),
            (270, "JOBSING3"),
            (271, "JOBWING"),
        ):
            path, _, size = media_pack.SLOTS[slot - 1]
            self.assertEqual(path.stem.upper(), name)
            with Image.open(media_pack.ROOT / path) as image:
                news = name.startswith("NWS_")
                self.assertEqual(image.size, (1024, 1024) if news else (1280, 805))
                self.assertEqual(size, media_pack.NEWS if news else media_pack.LARGE)
                if news:
                    self.assertIsNotNone(image.crop((0, 660, 1024, 1024)).getcolors(1))


# Measure 8x coverage before filtering. Only project-generated data leaves the
# driver. The installed reference is compared in memory and never written out.
COVERAGE = """
        std::vector<dials::Enamel> image(1024*512);
        dials::illustrate(static_cast<HullIcon>(i),boxes[0],1024,image.data());
        FILE* mask=std::fopen("coverage.raw",i ? "ab" : "wb");
        assert(mask);
        assert(std::fwrite(image.data(),sizeof(image[0]),image.size(),mask)==image.size());
        std::fclose(mask);
"""


@unittest.skipUnless(os.name == "nt", "Requires x86 WGL")
class ShieldReadback(unittest.TestCase):
    def test_2160_line_cockpit(self):
        from tachyon.inventory import locate
        from tools.studio.ocf_probe import config, retail

        cache = Path(os.environ.get("GLIDE_SOURCES", sources.ROOT / "sources"))
        if not (cache / sources.REVISION / "GL/glext.h").exists():
            self.skipTest("Missing OpenGL headers")
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        # 112 x 72 logical units at 2160 / 480. Keep the fixture readback
        # buffer unchanged so the other tests can reuse its RGB decoder.
        gauges = shields.GAUGES.replace(
            "glViewport(0,0,560,360);", "glViewport(0,0,504,324);"
        )
        self.assertIn("glViewport(0,0,504,324);", gauges)
        gauges = gauges.replace("flight::Mesh mesh;", COVERAGE + "flight::Mesh mesh;")
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(shields, "GAUGES", gauges),
        ):
            rows = shields.render(Path(tmp), cache)
            images = np.fromfile(Path(tmp) / "coverage.raw", np.uint8).reshape(
                -1, 512, 1024, 2
            )
        with retail() as entries:
            for (name, hud, sprite), image, row in zip(
                shields.SHIPS, images, rows, strict=True
            ):
                layers = dict(config(entries[hud + ".HUD"])["SHIELDS"])
                x, y, _, _, w, h = layers["HULL"][:6]
                left, top = layers["FRONT"][:2]
                x, y = x - left + 6, y - top + 3
                original = np.array(next(shields.references(entries, hud, sprite)))[
                    y : y + h, x : x + w
                ]
                light, alpha = image[: h * 8, : w * 8].transpose(2, 0, 1)
                actual = alpha.reshape(h, 8, w, 8).mean(axis=(1, 3)) >= 127.5
                expected = original > 0
                score = (actual & expected).sum() / (actual | expected).sum()
                print(name, round(score, 5), round(light[alpha > 0].mean(), 2))
                with self.subTest(ship=name):
                    # Retain the measured baseline for the two pre-existing exceptions.
                    floor = {"Battleaxe": 0.9666, "Claymore": 0.9692}.get(name, 0.97)
                    self.assertGreaterEqual(score, floor)
                    self.assertLess(
                        abs(light[alpha > 0].mean() - original[expected].mean()), 5
                    )
                    self.assertIsNone(row[3].getchannel("R").getbbox())
                    if name in ("Poseidon", "Pegasus", "Phoenix"):
                        peak = 106 if name == "Phoenix" else 105
                        for arc in row[1:3]:
                            self.assertAlmostEqual(
                                arc.getchannel("G").getextrema()[1], peak, delta=3
                            )
                    for part, factors in enumerate(((1, 0.5), (1, 1), (0.6, 0))):
                        level = np.asarray(row[part])[:, :, 1].astype(float)
                        solo = level > 40
                        for other in range(3):
                            if other != part:
                                solo &= np.asarray(row[other])[:, :, 1] == 0
                        self.assertGreater(solo.sum(), 100)
                        for channel, factor in enumerate(factors):
                            signal = np.asarray(row[4])[:, :, channel]
                            self.assertLessEqual(
                                abs(signal[solo] - level[solo] * factor).max(), 4
                            )
