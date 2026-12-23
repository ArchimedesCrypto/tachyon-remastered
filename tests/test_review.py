from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from tools.lab import review


def frame(on, width=640, height=480):
    def chunk(name, data):
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))

    bitmap = (b"\0" + (b"\x14\x35\x50" if on else b"\0\0\0") * width) * height
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(bitmap))
        + chunk(b"IEND", b"")
    )


class Trial:
    name = "ttf-lab-pair"
    locked = False
    change = False
    blank = False
    driver = "a" * 64
    signature = driver + "  Glide2x.dll\n" + "b" * 64 + "  LabArt.pack\n"

    def __init__(self, state):
        self.state = state
        self.swaps = []
        self.shots = []

    def artwork(self, state):
        if state != "status":
            self.state = state
        return f"Requested {self.state}\nArt: 10 plate(s) ready"

    def run(self, *args, **kwargs):
        if args[0] in ("mkdir", "rmdir"):
            take = args[0] == "mkdir"
            if take == self.locked:
                raise RuntimeError("Another reader")
            self.locked = take
            return ""
        if args[0] == "timeout":
            if args[-1] != self.state or "Art ready:" not in args[-3]:
                raise RuntimeError("Wrong frame")
            self.swaps.append(self.state)
            return ""
        if "sha256sum" in args[2]:
            assert args[4:] == review.FILES
            return self.signature
        if "scrot" in args[2]:
            assert kwargs.get("binary") and self.swaps[-1] == self.state
            self.shots.append(self.state)
            if self.change:
                self.state = "off"
            return frame(self.state == "on" and not self.blank)
        raise AssertionError(args)


class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        captures = patch.object(review, "CAPTURES", root)
        captures.start()
        self.addCleanup(captures.stop)
        self.out = root / Trial.name / "reviews"

    def test_pair_from_both_settings_retains_exact_frames_and_dependencies(self):
        for entry in ("on", "off"):
            unit = Trial(entry)
            page = review.pair(unit, "pilot-" + entry)
            self.assertEqual(unit.state, entry)
            self.assertEqual(unit.shots, ["off", "on"] if entry == "on" else ["on", "off"])
            self.assertEqual(unit.swaps, [entry] + unit.shots)
            self.assertFalse(unit.locked)
            meta = json.loads(page.with_name("record.json").read_text(encoding="utf-8"))
            self.assertEqual(meta["size"], [640, 480])
            self.assertEqual(meta["components"]["Glide2x.dll"], unit.driver)
            viewer = page.read_text(encoding="utf-8")
            self.assertIn("640 × 480", viewer)
            self.assertNotIn("http:", viewer)
            self.assertNotIn("https:", viewer)
            self.assertNotIn(str(self.out), viewer)
            for state in ("on", "off"):
                name = state + ".png"
                self.assertIn('src="' + name + '"', viewer)
                data = page.with_name(name).read_bytes()
                self.assertEqual(data, frame(state == "on"))
                self.assertEqual(meta["frames"][state], sha256(data).hexdigest())
            with self.assertRaisesRegex(ValueError, "new name"):
                review.pair(unit, "pilot-" + entry)
            self.assertEqual(len(unit.shots), 2)

    def test_invalid_input_or_another_capture_never_changes_the_display(self):
        unit = Trial("off")
        for title in ("", "../../pilot", "<script>", "a/b", "z" * 49):
            with self.assertRaisesRegex(ValueError, "short name"):
                review.pair(unit, title)
        unit.locked = True
        with self.assertRaisesRegex(RuntimeError, "Another reader"):
            review.pair(unit, "held")
        self.assertTrue(unit.locked)
        self.assertEqual(unit.state, "off")
        self.assertFalse(unit.swaps)

    def test_restores_entry_state_even_if_the_first_capture_fails_or_is_cancelled(self):
        for error in (OSError("capture"), KeyboardInterrupt()):
            unit = Trial("on")
            with patch.object(review, "display", side_effect=error):
                with self.assertRaises(type(error)):
                    review.pair(unit, "failed")
            self.assertEqual(unit.state, "on")
            self.assertFalse(unit.locked)
            self.assertEqual(list(self.out.iterdir()), [])

    def test_no_partial_review_on_external_toggle_or_component_change(self):
        unit = Trial("off")
        unit.change = True
        with self.assertRaisesRegex(ValueError, "art setting changed"):
            review.pair(unit, "changed")
        self.assertEqual(unit.state, "off")
        self.assertFalse(unit.locked)
        unit.change = False
        with patch.object(review, "components", side_effect=[{"a": "first"}, {"a": "second"}]):
            with self.assertRaisesRegex(ValueError, "Study changed"):
                review.pair(unit, "swapped")
        self.assertEqual(list(self.out.iterdir()), [])
        self.assertEqual(unit.state, "off")

    def test_rejects_unexpected_components_and_sizes(self):
        unit = Trial("on")
        for signature in (
            unit.signature + "a" * 64 + "  PLAYER.CFG\n",
            unit.signature * 2,
            "",
            unit.signature[4:],
        ):
            with patch.object(unit, "signature", signature):
                with self.assertRaises(ValueError):
                    review.pair(unit, "bad")
        with patch.object(review, "display", side_effect=[((640, 480), b"a"), ((3840, 2160), b"b")]):
            with self.assertRaisesRegex(ValueError, "changed size"):
                review.pair(unit, "bad")
        with patch.object(unit, "run", return_value=frame(True, 512)):
            with self.assertRaisesRegex(ValueError, "desktop size"):
                review.display(unit)
        self.assertEqual(unit.state, "on")
        self.assertFalse(list(self.out.iterdir()))

    def test_identical_images_do_not_claim_a_replacement(self):
        unit = Trial("off")
        unit.blank = True
        page = review.pair(unit, "unchanged")
        self.assertIn("identical", page.read_text(encoding="utf-8"))
