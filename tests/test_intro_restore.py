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
        self.assertEqual(restore.OUTPUT_FPS, 60)
        self.assertEqual(restore.FRAMES * restore.FACTOR, 3744)
        self.assertEqual(restore.RIFE, "rife-v4.6")
        args = restore.encoder("source", Path("movie"))
        for flag, value in {
            "-framerate": "60",
            "-crf": "15",
            "-level:v": "5.2",
            "-profile:v": "high",
            "-pix_fmt": "yuv420p",
            "-af": "aresample=48000,atrim=end_sample=2995200",
            "-fps_mode": "passthrough",
            "-b:a": "320k",
            "-movflags": "+faststart",
        }.items():
            self.assertEqual(args[args.index(flag) + 1], value)
        self.assertNotIn("minterpolate", " ".join(map(str, args)))

    def test_preflight(self):
        args = restore.encoder("source", Path("test.mp4"), pilot=True)
        self.assertEqual(args[args.index("-t") + 1], "1.0")
        self.assertEqual(
            args[args.index("-af") + 1], "aresample=48000,atrim=end_sample=48000"
        )
        self.assertEqual(args[args.index("-start_number") + 1], str(37 * 4))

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
        self.assertTrue(np.array_equal(frame[21:], filtered[21:]))
        self.assertFalse(filtered[:4].any())

    def test_temporal_filter(self):
        still = np.full((32, 32, 3), 80, np.uint8)
        noisy = still + 5
        clean = restore.prefilter(noisy, 300, [still, still])
        self.assertTrue(np.all((clean < 85) & (clean >= 80)))
        changed = still + 100
        self.assertTrue(np.array_equal(restore.prefilter(still, 300, [changed]), still))

    def test_edits(self):
        self.assertEqual(restore.EDITS[0][0], 0)
        self.assertEqual(restore.EDITS[-1][1], restore.FRAMES)
        for first, second in zip(restore.EDITS, restore.EDITS[1:]):
            self.assertEqual(first[1], second[0])
        left = np.zeros((120, 160), np.uint8)
        left[:, :80] = 80
        self.assertFalse(restore.hard_cut(left, left + 15))
        self.assertTrue(restore.hard_cut(left, 160 - left))
        self.assertTrue(restore.hard_cut(left, np.zeros_like(left)))
        frames = [np.repeat(f[:, :, None], 3, axis=2) for f in (left, 160 - left)]
        with patch.object(restore, "EDITS", [(0, 2, "scene"), (2, 3, "black")]):
            self.assertEqual(
                list(restore.shots(frames)),
                [(0, 1, False), (1, 2, False), (2, 3, True)],
            )

    def test_interpolation_boundaries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seq = root / "sequence"
            seq.mkdir()

            def simulate(args, **kwargs):
                self.assertEqual(args[args.index("-n") + 1], "8")
                motion = args[args.index("-o") + 1]
                for k in range(8):
                    (motion / f"{k + 1:08}.png").write_bytes(bytes([k]))

            with (
                patch.object(restore, "read_frame", return_value=None),
                patch.object(restore, "polish", side_effect=lambda a, b, i: i),
                patch.object(
                    restore,
                    "write_frame",
                    side_effect=lambda p, i: p.write_bytes(bytes([i])),
                ),
                patch.object(restore.subprocess, "run", side_effect=simulate) as run,
            ):
                restore.interpolate(root / "rife", root, root, seq, 4, 6, False)
                restore.interpolate(root / "rife", root, root, seq, 6, 7, False)
                run.assert_called_once()
            self.assertEqual(
                [p.read_bytes()[0] for p in sorted(seq.iterdir())],
                [0, 1, 2, 3, 5, 5, 5, 5, 6, 6, 6, 6],
            )

    def test_black_hold(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(restore, "SIZE", (8, 6)),
        ):
            root = Path(tmp)
            seq = root / "sequence"
            seq.mkdir()
            restore.interpolate(None, None, None, seq, 501, 503, True)
            self.assertEqual(
                sorted(int(p.stem) for p in seq.iterdir()), list(range(2004, 2012))
            )
            for path in seq.iterdir():
                self.assertFalse(restore.cv2.imread(str(path)).any())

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
                smooth = new.with_name("tachyon_intro_restored_60fps.mp4")
                smooth.touch()
                self.assertEqual(build.find_movie(), smooth)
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
        movie = (
            build.main_root() / ".local/cinematics-v2/tachyon_intro_restored_60fps.mp4"
        )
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
        self.assertEqual([p * num * 60 for p in pts], [i * den for i in range(3744)])
