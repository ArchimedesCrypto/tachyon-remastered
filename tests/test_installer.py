import hashlib
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zlib

from tools.release import installer as cli


def shape(body):
    return struct.pack("<4sII", b"SHP1", len(body), zlib.crc32(body)) + body


class Installation(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.game = root / "game"
        self.source = root / "build"
        self.game.mkdir()
        self.source.mkdir()
        for name in ("TACHYON.PFF", "Space.exe", "pilot.sav", "game.cfg", cli.DLL):
            (self.game / name).write_bytes(name.encode())
        baseline = json.loads(cli.BASELINE.read_bytes())
        baseline["archive"]["sha256"] = cli.digest(self.game / "TACHYON.PFF")
        path = root / "baseline.json"
        path.write_text(json.dumps(baseline))
        self.enterContext(patch.object(cli, "BASELINE", path))
        (self.source / cli.DLL).write_bytes(b"MZ driver")
        (self.source / "LabShape.pack").write_bytes(shape(b"mesh"))

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.game.iterdir()}

    def run_action(self, action, source=None):
        return cli.operate(action, self.game, source)

    def test_roundtrip(self):
        original = self.snapshot()
        self.assertEqual(self.run_action("status"), "absent")
        self.assertEqual(self.run_action("install", self.source), "enabled")
        self.assertEqual(self.run_action("verify"), "verified")
        active = self.snapshot()
        state = json.loads(active[cli.MANIFEST])
        self.assertEqual(state["backup"], hashlib.sha256(original[cli.DLL]).hexdigest())
        self.assertEqual(active[cli.BACKUP], original[cli.DLL])
        self.assertEqual(self.run_action("disable"), "disabled")
        self.assertEqual(self.snapshot()[cli.DLL], original[cli.DLL])
        self.assertEqual(self.snapshot()["LabShape.pack"], active["LabShape.pack"])
        self.assertEqual(self.run_action("verify"), "verified")
        self.run_action("install")
        self.assertEqual(self.snapshot(), active)
        (self.source / "LabShape.pack").unlink()
        (self.source / cli.DLL).write_bytes(b"MZ new driver")
        self.run_action("install", self.source)
        self.assertNotIn("LabShape.pack", self.snapshot())
        self.assertEqual(self.snapshot()[cli.DLL], b"MZ new driver")
        self.run_action("uninstall")
        self.assertEqual(self.snapshot(), original)

    def test_world_packet_limit_includes_header(self):
        packet = shape(b"world")
        with patch.object(cli.model, "MAX_PAYLOAD", len(packet)):
            with self.assertRaisesRegex(ValueError, "Bad shape header"):
                cli.check_pack("Lab_debris_small_1.pack", packet)

    def test_world_flags_and_stream_rollback(self):
        original = self.snapshot()
        for name in cli.FLAGS:
            (self.source/name).write_bytes(b"enabled\n")
        packet = shape(b"world")
        target = self.source/cli.world_packs.HULL_FILES["relay"]
        target.write_bytes(packet)
        for name, (module, magic) in cli.STREAMS.items():
            if magic == b"PRT1":
                pixels = bytes(module.SIZE**2*4)
                entry = module.ENTRY.pack(1, zlib.crc32(pixels))
            elif magic == b"WGT1":
                tile = module.SLOTS[0]
                pixels = bytes(tile.width * tile.height * module.SCALE**2 * 4)
                entry = module.ENTRY.pack(tile.tag, 1, zlib.crc32(pixels))
            else:
                _, tag, (w, h) = module.SLOTS[0]
                pixels = bytes(w*h*4)
                entry = module.ENTRY.pack(tag, 1, zlib.crc32(pixels))
            data = module.HEADER.pack(magic, 1, zlib.crc32(entry)) + entry + pixels
            (self.source/name).write_bytes(data)
            with self.assertRaises(ValueError):
                cli.check_pack(name, memoryview(data[:-1]+b"x"))
        self.run_action("install", self.source)
        self.assertEqual(self.run_action("verify"), "verified")
        installed = self.snapshot()
        target.write_bytes(packet[:-1]+b"x")
        with self.assertRaises(ValueError):
            self.run_action("install", self.source)
        self.assertEqual(self.snapshot(), installed)
        self.run_action("uninstall")
        self.assertEqual(original, self.snapshot())

    def test_no_previous_driver(self):
        (self.game / cli.DLL).unlink()
        original = self.snapshot()
        self.run_action("install", self.source)
        self.run_action("disable")
        self.assertNotIn(cli.DLL, self.snapshot())
        self.run_action("uninstall")
        self.assertEqual(original, self.snapshot())

    def test_reject_invalid_package(self):
        original = self.snapshot()
        for name, data in (
            ("Space.exe", b"no"),
            ("LabOther.pack", b"unknown"),
            (cli.MANIFEST, b'{"files":{}}'),
            ("LabShape.pack", shape(b"ab")[:-1] + b"c"),
        ):
            with self.subTest(name=name):
                (self.source / name).write_bytes(data)
                with self.assertRaises(ValueError):
                    self.run_action("install", self.source)
                self.assertEqual(original, self.snapshot())
                (self.source / name).unlink()

    def test_conflicts_and_unsupported_archive(self):
        for name in ("LabShape.pack", cli.OFF, cli.BACKUP, "TACHYON.PFF"):
            path = self.game / name
            path.write_bytes(b"foreign")
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.run_action("install", self.source)
            self.assertEqual(before, self.snapshot())
            path.unlink()

    def test_verify_tampering(self):
        self.run_action("install", self.source)
        for name in ("Space.exe", "LabShape.pack", cli.DLL, cli.BACKUP, "TACHYON.PFF"):
            path = self.game / name
            data = path.read_bytes()
            path.write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                self.run_action("verify")
            path.write_bytes(data)
        state = json.loads((self.game / cli.MANIFEST).read_bytes())
        state["files"]["../Space.exe"] = "0" * 64
        (self.game / cli.MANIFEST).write_text(json.dumps(state))
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.run_action("uninstall")
        self.assertEqual(before, self.snapshot())

    def test_cli_package_manifest_and_lock(self):
        files = {path.name: cli.digest(path) for path in self.source.iterdir()}
        (self.source / cli.MANIFEST).write_text(json.dumps({"files": files}))
        lock = self.game / ".tachyon-remastered.lock"
        lock.mkdir()
        with self.assertRaises(FileExistsError):
            self.run_action("install", self.source)
        lock.rmdir()
        with patch("builtins.print") as log:
            cli.main(
                ["install", "--game-dir", str(self.game), "--source", str(self.source)]
            )
            log.assert_called_once_with("Steam 19321", "enabled")
        self.assertEqual(self.run_action("verify"), "verified")

    def test_partial_rename_failure(self):
        replace = os.replace
        for action, source in [
            ("install", self.source),
            ("install", self.source),
            ("disable", None),
            ("install", None),
            ("uninstall", None),
        ]:
            before = self.snapshot()

            def fail_once(src, dest):
                if mocked.call_count == 3:
                    raise OSError("simulated lock")
                replace(src, dest)

            with patch.object(cli.os, "replace", side_effect=fail_once) as mocked:
                with self.assertRaisesRegex(OSError, "simulated lock"):
                    self.run_action(action, source)
            self.assertEqual(before, self.snapshot())
            self.run_action(action, source)
