"""Viewer protocol and control tests. No live display or original game required."""

from io import BytesIO
import unittest
from unittest.mock import Mock, patch

from tools.play import __main__ as play
from tools.play.controls import Input, Viewport
from tools.play.transport import Bridge, receive, HEADER


class ViewerTests(unittest.TestCase):
    def test_correct_aspect_on_high_resolution_and_odd_windows(self):
        v = Viewport.inside(3840, 2160)
        self.assertEqual(v, Viewport(480, 0, 2880, 2160))
        self.assertEqual(v.target((480, 0)), (0, 0))
        self.assertEqual(v.target((1920, 1080)), (320, 240))
        self.assertEqual(v.target((3359, 2159)), (639, 479))
        self.assertIsNone(v.target((479, 100)))
        self.assertIsNone(v.target((3360, 100)))
        self.assertIsNone(v.target((1920, 2160)))
        self.assertEqual(Viewport.inside(641, 641), Viewport(0, 80, 640, 480))
        with self.assertRaises(ValueError):
            Viewport.inside(1, 1)

    def test_held_keys_short_clicks_and_focus_loss(self):
        events = []
        controls = Input(events.append, 0.1)
        controls.press("key", "space", True, now=0)
        controls.press("key", "space", True, now=0.01)
        controls.press("key", "space", False, now=0.02)
        controls.tick(now=0.08)
        self.assertEqual(events, ["key 1 space"])
        controls.tick(now=0.11)
        self.assertEqual(events[-1], "key 0 space")
        controls.press("button", 1, True, now=1)
        controls.press("button", 1, False, now=1.01)
        controls.press("button", 1, True, now=1.02)
        self.assertEqual(events[-3:], ["button 1 1", "button 1 0", "button 1 1"])
        controls.press("button", 1, False, now=1.03)
        controls.reset()
        controls.tick(now=1.25)
        self.assertEqual(events[-1], "reset")
        self.assertFalse(controls.until)
        self.assertFalse(controls.pending)

    def test_point_preserves_the_aim_center_and_steering_sums_subpixels(self):
        v = Viewport.inside(1920, 1080)
        events = []
        controls = Input(events.append)
        self.assertFalse(controls.point(v, (0, 100)))
        self.assertTrue(controls.point(v, (960, 540)))
        self.assertEqual(events, ["move 320 240"])
        for _ in range(3):
            controls.look(v, (-1, 1))
        self.assertEqual(events[-1], "look -1 1")
        controls.look(v, (5000, -6000))
        self.assertEqual(events[-1], "look 319 -240")

    def test_bounded_screen_protocol(self):
        with self.assertRaises(EOFError):
            receive(BytesIO())
        self.assertIsNone(receive(BytesIO(bytes(12))))
        jpeg = b"\xff\xd8test\xff\xd9"
        for w, h in ((640, 480), (2880, 2160)):
            packet = HEADER.pack(len(jpeg), w, h) + jpeg
            image = receive(BytesIO(packet))
            self.assertEqual((image.width, image.height, image.jpeg), (w, h, jpeg))
        for bad in [
            b"a",
            packet[:-1],
            HEADER.pack(40_000_000, 640, 480),
            HEADER.pack(8, 200, 150) + jpeg,
            HEADER.pack(4, 640, 480) + bytes(4),
        ]:
            with self.assertRaises(ValueError):
                receive(BytesIO(bad))

    def test_only_the_local_viewer_image_can_use_the_bridge(self):
        for state in [dict(viewer=False, id="a"), dict(viewer=True, id=None)]:
            with self.assertRaises(ValueError):
                Bridge(Mock(**state))
        link = Bridge(Mock(viewer=True, id="local"), audio=False)
        for bad in ("", "key 1 x\nbutton 1 1", "a" * 80):
            with self.assertRaises(ValueError):
                link.send(bad)

    @patch("tools.play.__main__.call")
    @patch("tools.play.__main__.Desktop")
    def test_open_uses_one_named_pilot_and_preserves_its_size(self, desktop, call):
        d = desktop.return_value
        d.name = "ttf-lab-play"
        d.docker = ["docker"]
        d.viewer = True
        call.return_value = ""
        self.assertEqual(play.open_desktop("play", uhd=True), (d, True))
        d.start.assert_called_once_with(
            None, glide=True, uhd=True, viewer=True, gpu=False, study="enamel", shape="kite"
        )
        d.launch.assert_called_once_with(resume=False, refresh_driver=False, refresh_art=False)
        d.reset_mock()
        call.return_value = d.name
        d.run.side_effect = ["3840 2160", "active"]
        self.assertEqual(play.open_desktop("play"), (d, True))
        d.launch.assert_not_called()
        d.start.assert_not_called()
        d.check_glide.assert_called_once()
        d.run.side_effect = ["640 480", "idle"]
        self.assertEqual(play.open_desktop("play", refresh=True, original=True), (d, False))
        d.artwork.assert_called_once_with("off")
        d.launch.assert_called_once_with(resume=True, refresh_driver=True, refresh_art=False)
        d.reset_mock()
        d.run.side_effect = ["640 480", "idle"]
        self.assertEqual(play.open_desktop("play", refresh_art=True), (d, False))
        d.launch.assert_called_once_with(resume=True, refresh_driver=False, refresh_art=True)
        d.run.side_effect = ["640 480"]
        with self.assertRaisesRegex(ValueError, "new session"):
            play.open_desktop("play", uhd=True)
        d.run.side_effect = ["640 480", "active"]
        with self.assertRaisesRegex(ValueError, "Quit"):
            play.open_desktop("play", refresh=True)
        d.run.side_effect = ["640 480", "active"]
        with self.assertRaisesRegex(ValueError, "Quit"):
            play.open_desktop("play", refresh_art=True)
        d.viewer = False
        with self.assertRaisesRegex(ValueError, "lacks the viewer"):
            play.open_desktop("play")

    @patch("tools.play.__main__.call")
    @patch("tools.play.__main__.Desktop")
    def test_gpu_option_keeps_the_existing_desktop(self, desktop, call):
        d = desktop.return_value
        d.name = "ttf-lab-flight"
        d.docker = ["docker"]
        d.viewer = True
        call.return_value = ""
        self.assertEqual(play.open_desktop("flight", uhd=True, gpu=True), (d, True))
        self.assertTrue(d.start.call_args.kwargs["gpu"])
        d.reset_mock()
        call.return_value = d.name
        d.gpu = False
        with self.assertRaisesRegex(ValueError, "new session name"):
            play.open_desktop("flight", gpu=True)
        d.start.assert_not_called()
        d.launch.assert_not_called()
        d.gpu = True
        d.run.side_effect = ["3840 2160", "active"]
        self.assertEqual(play.open_desktop("flight"), (d, True))
        d.check_glide.assert_called_once()
