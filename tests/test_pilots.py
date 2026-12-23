"""Disposable profiles only. No licensed game files or desktop required."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from tools.lab import pilots
from tools.play import __main__ as play


def transfer(items):
    return b"".join(f"{k} {len(v)}\n".encode() + v for k, v in items)


class Checkpoints(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        path = Path(root.name).resolve()
        store = patch.object(pilots, "STORE", path / "private" / "pilots")
        store.start()
        self.addCleanup(store.stop)
        self.desk = Mock()
        self.desk.name = "ttf-lab-pilot"
        self.items = [
            ("space.sav", b"index\x00\xff\n"),
            ("player00.sav", bytes(range(256))),
            ("player09.sav", b"campaign"),
            ("tachyon0.dat", b"profile"),
            ("tachyon2.dat", b"not flown"),
            ("tachyon9.dat", b"last slot"),
        ]
        self.desk.run.return_value = transfer(self.items)

    def test_round_trip_history_and_source_desktop(self):
        path = pilots.checkpoint(self.desk)
        self.assertEqual(pilots.checkpoint(self.desk), path)
        self.assertEqual(pilots.entries(self.desk.name), [path])
        self.assertEqual(pilots.load(self.desk.name), (path, dict(self.items)))
        self.assertEqual(self.desk.run.call_args.args[-len(pilots.NAMES) :], pilots.NAMES)
        self.assertTrue(self.desk.run.call_args.kwargs["binary"])
        self.desk.run.return_value = transfer(self.items[:-1] + [("tachyon9.dat", b"new")])
        next_path = pilots.checkpoint(self.desk)
        self.assertNotEqual(next_path, path)
        self.assertEqual(pilots.entries(self.desk.name), [path, next_path])
        copy = Mock()
        copy.name = "ttf-lab-other"
        self.assertIsNone(pilots.restore(copy))
        copy.run.assert_not_called()
        self.assertEqual(pilots.restore(copy, "pilot", 1), path)
        self.assertEqual(copy.run.call_args.kwargs["input_data"], b"".join(x for _, x in self.items))
        self.assertEqual(copy.run.call_args.args[5::3], tuple(dict(self.items)))
        self.assertEqual(pilots.restore(copy, "pilot"), next_path)
        self.assertTrue(copy.run.call_args.kwargs["input_data"].endswith(b"new"))
        with self.assertRaises(ValueError):
            pilots.restore(copy, "pilot", 3)

    def test_non_destructive_empty_and_fresh_slots(self):
        self.desk.run.return_value = b""
        self.assertIsNone(pilots.checkpoint(self.desk))
        self.desk.run.return_value = transfer(self.items[:1])
        self.assertIsNone(pilots.checkpoint(self.desk))
        self.desk.run.return_value = transfer([self.items[0], self.items[4]])
        path = pilots.checkpoint(self.desk)
        self.desk.run.return_value = transfer(self.items[:3])
        with self.assertRaisesRegex(ValueError, "matching pilot"):
            pilots.checkpoint(self.desk)
        self.assertEqual(pilots.entries(self.desk.name), [path])

    def test_no_unknown_names_truncation_or_ambiguous_records(self):
        for raw in (
            b"../space.sav 1\nx",
            b"space.sav 0\n",
            b"space.sav 2\nx",
            b"space.sav 2097153\n",
            b"space.sav -1\n",
            b"space.sav 1\nxplayer10.sav 1\nz",
            b"space.sav 1\naTachyon.cfg 2\nab",
            b"space.sav 1\nzspace.sav 1\nx",
            b"tachyon1.dat 1\nx",
            b"player00.sav 1\nxspace.sav 1\nz",
            b"space.sav 1\na\x00",
            b"/" * 100,
        ):
            with self.subTest(prefix=raw[:26]), self.assertRaises(ValueError):
                pilots.records(raw)
        for name in ("../other", "play", "ttf-lab-..", "ttf-lab-play/other"):
            with self.assertRaises(ValueError):
                pilots.entries(name)

    def test_damage_and_occupied_destination_stop_restore(self):
        path = pilots.checkpoint(self.desk)
        self.desk.run.side_effect = RuntimeError("A pilot already exists here")
        with self.assertRaisesRegex(RuntimeError, "already exists"):
            pilots.restore(self.desk)
        path.write_bytes(path.read_bytes()[:-1] + b"!")
        self.desk.reset_mock()
        with self.assertRaisesRegex(ValueError, "failed verification"):
            pilots.restore(self.desk)
        self.desk.run.assert_not_called()

    @patch("tools.lab.pilots.os.link", side_effect=OSError("write failed"))
    def test_failed_publication_leaves_no_partial_checkpoint(self, _link):
        with self.assertRaises(OSError):
            pilots.checkpoint(self.desk)
        self.assertEqual(list(pilots.folder(self.desk.name).iterdir()), [])

    @patch("tools.play.__main__.call")
    @patch("tools.play.__main__.Desktop")
    def test_viewer_creates_restores_and_skips_active_client(self, desktop, call):
        first = pilots.checkpoint(self.desk)
        d = desktop.return_value
        d.name, d.docker, d.viewer = self.desk.name, ["docker"], True
        call.return_value = ""
        d.run.return_value = ""
        with redirect_stdout(StringIO()):
            play.open_desktop("pilot", uhd=True, campaign=True, refresh_art=True)
        self.assertEqual(d.run.call_args.args[3], "restore")
        d.launch.assert_called_once_with(resume=False, refresh_driver=False, refresh_art=False)
        d.reset_mock()
        call.return_value = d.name
        d.run.side_effect = ["3840 2160", "active", "active"]
        play.open_desktop("pilot", campaign=True)
        with redirect_stdout(StringIO()):
            play.save_idle(d)
        d.launch.assert_not_called()
        self.assertEqual(d.run.call_count, 3)
        d.run.side_effect = ["", transfer(self.items)]
        with redirect_stdout(StringIO()):
            play.save_idle(d)
        self.assertEqual(pilots.entries(d.name), [first])

    @patch("tools.play.__main__.call", return_value="")
    @patch("tools.play.__main__.Desktop")
    def test_temporary_desktop_does_not_restore(self, desktop, _call):
        pilots.checkpoint(self.desk)
        d = desktop.return_value
        d.name, d.docker = self.desk.name, ["docker"]
        play.open_desktop("pilot", campaign=False)
        d.run.assert_not_called()
