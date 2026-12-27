import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.intro import build
from tools.release import installer as cli


@unittest.skipUnless(os.name == "nt", "Windows SDK and Media Foundation required")
class IntroShim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.player = build.compile_player(cls.root)

    def test_x86_gui(self):
        data = self.player.read_bytes()
        pe = struct.unpack_from("<I", data, 60)[0]
        self.assertEqual(data[pe : pe + 6], b"PE\0\0\x4c\x01")
        self.assertEqual(struct.unpack_from("<H", data, pe + 92)[0], 2)

    def test_probe(self):
        source = build.find_movie()
        if not source.is_file():
            self.skipTest("Local intro render unavailable")
        build.stage_movie(self.player, source)
        (self.root / cli.DLL).write_bytes(b"MZ driver")
        self.assertEqual(set(cli.package(self.root)), {cli.DLL, *cli.INTRO})
        metadata = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_name,duration,start_time,channels,nb_frames,width,height,avg_frame_rate",
                "-of",
                "json",
                self.root / cli.MOVIE,
            ],
            timeout=15,
        )
        video, audio = json.loads(metadata)["streams"]
        self.assertEqual(video["codec_name"], "h264")
        size = f"{video['width']}x{video['height']}"
        self.assertIn(
            (size, video["nb_frames"], video["avg_frame_rate"]),
            {
                ("1440x1080", "1872", "30/1"),
                ("2880x2160", "3744", "60/1"),
                ("2880x2160", "936", "15/1"),
                ("2560x1920", "936", "15/1"),
            },
        )
        self.assertEqual((audio["codec_name"], audio["channels"]), ("aac", 2))
        for stream in (video, audio):
            self.assertEqual(float(stream["start_time"]), 0)
            self.assertEqual(float(stream["duration"]), 62.4)
        result = subprocess.check_output(
            [self.player, "--probe", cli.MOVIE], cwd=self.root, timeout=15, text=True
        )
        self.assertEqual(result.strip(), f"OK duration_ms=62400 video={size} audio=1")

    def test_probe_failure(self):
        result = subprocess.run(
            [self.player, "--probe", "missing.mp4"],
            cwd=self.root,
            timeout=15,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ERROR", result.stdout)

    def test_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            player = root / cli.PLAYER
            shutil.copyfile(self.player, player)
            (root / cli.BACKUP).mkdir()
            mock = root / cli.BACKUP / cli.PLAYER
            # Record the raw command tail, including quotes and whitespace.
            src = root / "mock.cpp"
            src.write_text(r"""
#include <windows.h>
#include <cwchar>
int WINAPI wWinMain(HINSTANCE,HINSTANCE,PWSTR args,int) {
    HANDLE file = CreateFileW(L"args", GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, 0, nullptr);
    DWORD count;
    WriteFile(file, args, DWORD(wcslen(args)*sizeof(wchar_t)), &count, nullptr);
    CloseHandle(file);
    return 37;
}
""")
            env = build.compiler_environment()
            subprocess.run(
                [
                    shutil.which("cl", path=env["PATH"]),
                    "/nologo",
                    "/MT",
                    src,
                    "/Fe:" + str(mock),
                    "/link",
                    "/SUBSYSTEM:WINDOWS",
                ],
                cwd=root,
                env=env,
                check=True,
                timeout=60,
            )
            args = '"folder name\\tachyon.bik"  /NOHELP'
            for flag, tail in [
                ("1", args),
                ("0", args),
                ("1", "--original " + args),
                ("1", "another.bik /NOHELP"),
            ]:
                result = subprocess.run(
                    f'"{player}" {tail}',
                    cwd=root,
                    timeout=5,
                    env={**os.environ, "TACHYON_INTRO": flag},
                )
                self.assertEqual(result.returncode, 37)
                self.assertEqual((root / "args").read_text("utf-16le"), tail)
                (root / cli.MOVIE).write_bytes(b"placeholder")


class IntroInstall(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.game = root / "game"
        self.source = root / "release"
        self.game.mkdir()
        self.source.mkdir()
        for name in (cli.DLL, cli.PLAYER, "TACHYON.PFF", "tachyon.bik"):
            (self.game / name).write_bytes(name.encode())
        (self.game / cli.SKIP).write_bytes(b"NO ANIM")
        (self.game / cli.CD).write_bytes(b".")
        baseline = json.loads(cli.BASELINE.read_bytes())
        baseline["archive"]["sha256"] = cli.digest(self.game / "TACHYON.PFF")
        path = root / "baseline.json"
        path.write_text(json.dumps(baseline))
        self.enterContext(patch.object(cli, "BASELINE", path))
        (self.source / cli.DLL).write_bytes(b"MZ driver")
        pe = bytearray(512)
        pe[:2] = b"MZ"
        struct.pack_into("<I4sH", pe, 60, 64, b"PE\0\0", 0x14C)
        struct.pack_into("<HH", pe, 64 + 22, 2, 0x10B)
        struct.pack_into("<H", pe, 64 + 92, 2)
        (self.source / cli.PLAYER).write_bytes(pe)
        (self.source / cli.MOVIE).write_bytes(
            struct.pack(">I4s8s", 16, b"ftyp", b"isom")
        )

    def snapshot(self):
        return {
            p.relative_to(self.game): p.read_bytes() if p.is_file() else None
            for p in self.game.rglob("*")
        }

    def action(self, action, source=None):
        cli.operate(action, self.game, source)
        if action != "uninstall":
            self.assertEqual(cli.operate("verify", self.game), "verified")

    def test_roundtrip(self):
        stock = self.snapshot()
        self.action("install", self.source)
        active = self.snapshot()
        self.assertNotIn(Path(cli.SKIP), active)
        self.assertEqual(active[Path(cli.CD)], b".\0")
        for name in cli.STOCK:
            self.assertEqual(active[Path(cli.BACKUP) / name], stock[Path(name)])
        for name in cli.INTRO | {cli.DLL}:
            self.assertEqual(active[Path(name)], (self.source / name).read_bytes())
        self.action("disable")
        disabled = self.snapshot()
        for name in cli.STOCK:
            self.assertEqual(disabled[Path(name)], stock[Path(name)])
        for name in cli.INTRO | {cli.DLL}:
            self.assertEqual(disabled[Path(cli.OFF) / name], active[Path(name)])
        self.assertNotIn(Path(cli.MOVIE), disabled)
        self.action("enable")
        self.assertEqual(self.snapshot(), active)
        self.action("uninstall")
        self.assertEqual(self.snapshot(), stock)

    def test_upgrade_downgrade(self):
        stock = self.snapshot()
        legacy = self.source.parent / "legacy"
        legacy.mkdir()
        (legacy / cli.DLL).write_bytes(b"MZ legacy")
        self.action("install", legacy)
        before = self.snapshot()
        self.action("disable")
        self.action("install", self.source)
        self.action("disable")
        self.action("install", legacy)
        self.assertEqual(before, self.snapshot())
        self.action("uninstall")
        self.assertEqual(stock, self.snapshot())

    def test_absent_originals(self):
        for name in cli.STOCK:
            (self.game / name).unlink()
        before = self.snapshot()
        self.action("install", self.source)
        self.action("disable")
        self.action("uninstall")
        self.assertEqual(self.snapshot(), before)

    def test_tampering(self):
        self.action("install", self.source)
        for action in ("enable", "disable"):
            self.action(action)
            for name in (
                cli.PLAYER,
                cli.SKIP,
                cli.CD,
                f"{cli.BACKUP}/{cli.PLAYER}",
                cli.MOVIE if action == "enable" else f"{cli.OFF}/{cli.MOVIE}",
            ):
                path = self.game / name
                original = path.read_bytes() if path.exists() else None
                path.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    cli.operate("verify", self.game)
                if original is None:
                    path.unlink()
                else:
                    path.write_bytes(original)

    def test_bad_package(self):
        before = self.snapshot()
        for name in cli.INTRO:
            path = self.source / name
            good = path.read_bytes()
            path.unlink()
            with self.assertRaises(ValueError):
                self.action("install", self.source)
            path.write_bytes(b"MZ" + bytes(100))
            with self.assertRaises(ValueError):
                self.action("install", self.source)
            path.write_bytes(good)
        self.assertEqual(before, self.snapshot())

    def test_rename_failure(self):
        self.action("install", self.source)
        before = self.snapshot()
        replace = os.replace

        def locked(source, dest):
            if dest == self.game / cli.MANIFEST and source.name == cli.MANIFEST:
                raise OSError("locked")
            replace(source, dest)

        with patch.object(cli.os, "replace", side_effect=locked):
            with self.assertRaisesRegex(OSError, "locked"):
                self.action("disable")
        self.assertEqual(before, self.snapshot())
