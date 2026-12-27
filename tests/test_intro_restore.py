import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from tools.intro import build, restore_intro as restore


class IntroRestore(unittest.TestCase):
    def test_config(self):
        self.assertEqual((restore.FRAMES, restore.FPS), (936, 15))
        self.assertEqual(restore.FRAMES / restore.FPS, 62.4)
        self.assertEqual(restore.SIZE, (2880, 2160))
        self.assertEqual(restore.MODELS[0], "realesrgan-x4plus")
        self.assertTrue({55, 205, 275, 533, 731, 834, 915} <= restore.DETAILS.keys())
        self.assertEqual(len(restore.SHOTS), 8)
        self.assertTrue(restore.SHOTS.keys() <= restore.DETAILS.keys())
        args = restore.encoder("source", "movie")
        for flag, value in {
            "-framerate": "15",
            "-crf": "14",
            "-fps_mode": "passthrough",
            "-b:a": "320k",
            "-movflags": "+faststart",
        }.items():
            self.assertEqual(args[args.index(flag) + 1], value)
        self.assertNotIn("minterpolate", " ".join(args))

    def test_title_ranges(self):
        self.assertEqual(
            [i for i in range(936) if restore.title_card(i)],
            [*range(37, 64), *range(872, 933)],
        )

    def test_block_filter(self):
        frame = np.zeros((32, 32, 3), dtype=np.uint8)
        frame[7, 8] = 255
        frame[16:] = 4
        self.assertTrue(np.array_equal(restore.prefilter(frame, 55), frame))
        filtered = restore.prefilter(frame, 533)
        self.assertTrue((filtered[7, 8] == 255).all())
        self.assertLess(int(filtered[16, 23, 0]), 4)
        self.assertTrue(np.array_equal(frame[17:23], filtered[17:23]))

    def test_discovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkout = root / "branch"
            main = root / "main"
            for directory in (checkout, main):
                (directory / ".local/cinematics-v2").mkdir(parents=True)
            old = checkout / ".local/cinematics-v2/tachyon_intro_remaster.mp4"
            new = main / ".local/cinematics-v2/tachyon_intro_restored.mp4"
            old.touch()
            with (
                patch.object(build, "HERE", checkout / "tools/intro"),
                patch.object(build, "main_root", return_value=main),
                patch.dict(os.environ, TACHYON_INTRO_MP4=""),
            ):
                self.assertEqual(build.find_movie(), old)
                new.touch()
                self.assertEqual(build.find_movie(), new)
                os.environ["TACHYON_INTRO_MP4"] = str(old)
                self.assertEqual(build.find_movie(), old)
                with (
                    patch("sys.argv", ["build", tmp, "--source", str(new)]),
                    patch.object(build, "compile_player", return_value="player"),
                    patch.object(build, "stage_movie", return_value="") as stage,
                ):
                    build.main()
                    stage.assert_called_once_with("player", new)

    def test_local_movie(self):
        movie = build.main_root() / ".local/cinematics-v2/tachyon_intro_restored.mp4"
        if not movie.is_file():
            self.skipTest("Local restoration unavailable")
        with tempfile.TemporaryDirectory() as tmp:
            player = build.compile_player(Path(tmp))
            self.assertEqual(
                restore.verify(movie, player),
                "OK duration_ms=62400 video=2880x2160 audio=1",
            )
        # Check each presentation timestamp, since an average can conceal a
        # dropped frame followed by a longer hold.
        info = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=time_base:packet=pts",
                    "-of",
                    "json",
                    movie,
                ],
                timeout=30,
            )
        )
        num, den = map(int, info["streams"][0]["time_base"].split("/"))
        pts = sorted(packet["pts"] for packet in info["packets"])
        self.assertEqual([p * num * 15 for p in pts], [i * den for i in range(936)])
