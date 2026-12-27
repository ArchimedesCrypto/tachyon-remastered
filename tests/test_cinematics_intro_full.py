"""Offline checks for the complete opening study, independent of the game install."""

from fractions import Fraction
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools.studio import cinematics_intro_full as intro
from tools.studio.contract import png_size
from tools.studio.scrub import findings


class IntroTests(unittest.TestCase):
    def test_edit_list(self):
        self.assertEqual(
            [a for a, _, _ in intro.EDITS],
            [0, 37, 63, 501, 503, 659, 704, 755, 864, 872, 932],
        )
        self.assertEqual(
            [k for _, _, k in intro.EDITS if k != "black"],
            ["ident", "reveal", "patrol", "attack", "refinery", "impact", "title"],
        )
        frames = []
        for a, b, key in intro.EDITS:
            self.assertLess(a, b)
            frames.extend(range(2 * a, 2 * b))
            heroes = sum(a <= n < b for n in intro.HEROES)
            self.assertEqual(heroes, {"black": 0, "reveal": 2}.get(key, 1))
        self.assertEqual(frames, list(range(1872)))
        self.assertEqual(intro.END, 936)
        self.assertEqual(intro.FPS, 30)
        self.assertEqual(Fraction(2 * intro.END, intro.FPS), Fraction("62.4"))
        for n in range(intro.END + 1):
            self.assertEqual(Fraction(n, 15), Fraction(n * 2, intro.FPS))
            self.assertEqual(Fraction(n * 2 * 22050, intro.FPS), n * 1470)
        self.assertEqual(intro.SAMPLES - intro.END * 1470, 720)

    def test_detects_audio_shift_and_missing_picture(self):
        streams = [
            dict(
                codec_name="h264",
                width=1440,
                height=1080,
                time_base="1/30",
                r_frame_rate="30/1",
            ),
            dict(sample_rate="22050", channels=2, time_base="1/22050"),
        ]
        frames = [dict(media_type="video", pts=i) for i in range(1872)]
        frames.append(dict(media_type="audio", pts=0, nb_samples=intro.SAMPLES))
        with patch.object(
            intro, "probe", return_value=dict(streams=streams, frames=frames)
        ):
            intro.verify(intro.MOVIE)
            frames[-1]["pts"] = 1
            with self.assertRaisesRegex(ValueError, "Audio discontinuity"):
                intro.verify(intro.MOVIE)
            frames[-1]["pts"] = 0
            del frames[936]
            with self.assertRaisesRegex(ValueError, "Picture discontinuity"):
                intro.verify(intro.MOVIE)

    def test_plates(self):
        self.assertEqual(
            {f.name for f in intro.PACK.iterdir()},
            {f"cut_{i:02}.png" for i in range(1, 9)},
        )
        for path in intro.PACK.iterdir():
            with self.subTest(path=path.name):
                data = path.read_bytes()
                self.assertEqual(png_size(data, 3840), (2880, 2160))
                self.assertEqual(data[24:26], bytes((8, 2)))
                offset = 8
                chunks = []
                while offset < len(data):
                    length, kind = struct.unpack_from(">I4s", data, offset)
                    chunks.append(kind)
                    offset += 12 + length
                self.assertEqual(offset, len(data))
                self.assertEqual(
                    chunks, [b"IHDR"] + [b"IDAT"] * (len(chunks) - 2) + [b"IEND"]
                )

    def test_privacy(self):
        for path in (
            Path(__file__).resolve(),
            Path(intro.__file__).resolve(),
            *intro.PACK.iterdir(),
        ):
            with self.subTest(path=path.name):
                self.assertEqual(
                    list(findings(path.relative_to(intro.ROOT), path.read_bytes())), []
                )
