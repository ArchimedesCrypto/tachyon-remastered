"""Opt-in UHD presentation, room transport and viewer coordinates."""

from importlib.util import find_spec
from io import BytesIO
import os
from pathlib import Path
import subprocess
from tarfile import TarFile
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
from zlib import crc32

from tools.glide import rgb, rooms
from tools.lab import __main__ as lab, revisions, session
from tools.play import transport
from tools.play.controls import Input, Viewport
from tools.play.viewer import Window
from tests.test_renderer import compile_fixture


class WideRooms(TestCase):
    @skipUnless(find_spec("PIL"), "Install Pillow for production room plates")
    def test_all_wide_slots(self):
        names = (
            "alpha", "chart", "europa", "galspan", "bora", "vegas",
            "bora_dispatch", "galspan_dispatch", "quarantine",
        )
        self.assertEqual(rooms.WIDE_ROOMS, {i: (n, 3840, 2160) for i, n in enumerate(names, 1)})
        for slot, packet in rooms.available(wide=True):
            payload = memoryview(packet)[rgb.HEADER.size:]
            self.assertEqual(len(payload), 3840 * 2160 * 3)
            self.assertEqual(rgb.HEADER.unpack_from(packet), (b"BAY2", slot, 3840, 2160, crc32(payload)))

    def test_native_packet_validation(self):
        with TemporaryDirectory() as work:
            root = Path(work)
            source = root / "packet.cpp"
            source.write_text(r"""
#include "rgb_packet.h"
int main() {
    std::vector<uint8_t> pixels;
    FILE* f=std::fopen("room.pack","rb");
    if (!f) return 2;
    bool ok=surface::readPacket(f,2,"BAY2",3840,2160,pixels);
    std::fclose(f);
    return ok ? 0 : 1;
}
""", encoding="ascii")
            exe = root / ("packet.exe" if os.name == "nt" else "packet")
            compile_fixture(source, exe)
            payload = bytes(3840 * 2160 * 3)
            header = rgb.HEADER.pack(b"BAY2", 2, 3840, 2160, crc32(payload))
            path = root / "room.pack"

            def check(expected):
                result = subprocess.run([str(exe)], cwd=root, timeout=20)
                self.assertEqual(result.returncode, expected)

            path.write_bytes(header + payload)
            check(0)
            with path.open("ab") as f:
                f.write(b"x")
            check(1)
            path.write_bytes(header + payload[:-1])
            check(1)
            path.write_bytes(header + payload[:-1] + b"x")
            check(1)
            path.write_bytes(header + payload)
            for byte in (0, 4, 8, 12, 16):
                with self.subTest(header_byte=byte):
                    damaged = bytearray(header)
                    damaged[byte] ^= 1
                    with path.open("r+b") as f:
                        f.write(damaged)
                    check(1)

    def test_staging_keeps_centered_fallback_for_missing_or_invalid_wide_plate(self):
        desk = Mock()

        def pack(slot, *, wide=False):
            if wide and slot == 2:
                raise ValueError("invalid image")
            if wide and slot == 4:
                raise FileNotFoundError()
            return bytes([slot, wide])

        with patch.object(rooms, "pack", pack), patch("builtins.print"):
            session.Desktop.stage_rooms(desk)
            self.assertEqual(desk.run.call_count, 9)
            self.assertNotIn("Wide", str(desk.run.call_args_list))
            desk.reset_mock()
            session.Desktop.stage_rooms(desk, True)
        staged = {call.args[-1].split()[-1] for call in desk.run.call_args_list}
        self.assertEqual(staged, {
            *revisions.ROOM_FILES.values(), "LabWidescreen.enabled",
            *(f"LabRoomWide{i}.pack" for i in rooms.ROOMS if i not in (2, 4)),
        })

    def test_refresh_is_opt_in(self):
        records = [(name, b"center") for name in revisions.FILES]
        with patch.object(rooms, "pack", return_value=b"wide") as pack:
            revisions.bundle(records)
            pack.assert_not_called()
            data, _ = revisions.bundle(records, widescreen=True)
        with TarFile(fileobj=BytesIO(data)) as archive:
            self.assertEqual(tuple(archive.getnames()), revisions.files(True))
            for slot in range(1, 10):
                pack.assert_any_call(slot, wide=True)
                self.assertEqual(archive.extractfile(f"LabRoomWide{slot}.pack").read(), b"wide")


class WideSession(TestCase):
    @patch.object(lab, "Desktop")
    def test_start_default_and_opt_in(self, desktop):
        for options in ([], ["--widescreen"]):
            self.assertEqual(lab.main(["start", "--glide", "--uhd", *options]), 0)
            self.assertIs(desktop.return_value.start.call_args.kwargs["widescreen"], bool(options))
        for glide, uhd in ((False, False), (True, False), (False, True)):
            with self.assertRaisesRegex(ValueError, "--glide --uhd"):
                session.Desktop.start(Mock(), widescreen=True, glide=glide, uhd=uhd)

    @patch.object(session, "local_docker", return_value=["docker"])
    def test_verified_mode_survives_reconnect_and_centered_retry(self, _docker):
        desk = session.Desktop("wide")
        owner = "X=0\nY=0\nWIDTH=640\nHEIGHT=480\n"
        backdrop = "X=0\nY=0\nWIDTH=3840\nHEIGHT=2160\n"
        for mode in ("wide", ""):
            with patch.object(desk, "run", side_effect=["3840 2160", "ready", owner, backdrop, mode]):
                desk.check_glide()
            self.assertEqual(desk.wide_active, bool(mode))

    def test_transport_sizes(self):
        for width in (2880, 3840, 3839):
            wire = BytesIO(transport.HEADER.pack(4, width, 2160) + b"\xff\xd8\xff\xd9")
            if width == 3839:
                with self.assertRaises(ValueError):
                    transport.receive(wire)
            else:
                self.assertEqual(transport.receive(wire).width, width)


class WideInput(TestCase):
    def test_outer_and_safe_boundaries(self):
        wide = Viewport.inside(3840, 2160, wide=True)
        self.assertEqual(wide.safe, Viewport.inside(3840, 2160))
        for x, expected in [(479, None), (480, 0), (1920, 320), (3359, 639), (3360, None)]:
            self.assertEqual(wide.target((x, 1080)), None if expected is None else (expected, 240))
        self.assertEqual(wide.target((480, 0)), (0, 0))
        self.assertEqual(wide.target((3359, 2159)), (639, 479))
        for y in (-1, 2160):
            self.assertIsNone(wide.target((1920, y)))

    def test_scaled_letterbox_and_relative_accumulation(self):
        v = Viewport.inside(1930, 1200, wide=True)
        self.assertEqual(v.safe, Viewport(245, 60, 1440, 1080))
        self.assertEqual(v.target((965, 600)), (320, 240))
        self.assertIsNone(v.target((244, 60)))
        self.assertIsNone(v.target((1685, 60)))
        sent = []
        controls = Input(sent.append)
        controls.look(v, (1, -1))
        self.assertFalse(sent)
        controls.look(v, (8, -8))
        controls.look(v, (9000, -9000))
        self.assertEqual(sent, ["look 4 -4", "look 319 -240"])
        controls.reset()
        self.assertEqual(controls.delta, [0, 0])

    def test_reject_side_presses_and_release_drag_outside(self):
        window = Window.__new__(Window)
        window.pg = Mock(MOUSEBUTTONDOWN=1, MOUSEBUTTONUP=2)
        window.focus, window.aim = True, False
        window.viewport = Viewport.inside(3840, 2160, wide=True)
        sent = []
        window.controls = Input(sent.append, hold=0)
        for kind, x in ((1, 479), (1, 3360), (1, 480), (2, 3360)):
            window.event(Mock(type=kind, button=1, pos=(x, 0)))
        self.assertEqual(sent, ["move 0 0", "button 1 1", "button 1 0"])
