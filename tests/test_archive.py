import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from tachyon.archive import FormatError, Region, directory, image_size, package, sector
from tachyon.inventory import MANIFEST, locate, manifest_location, module, movie, scan, steam_libraries


def region(data):
    return Region(io.BytesIO(data), "example", 0, len(data))


def pff(entries, stride=36):
    payload = bytearray()
    table = bytearray()
    for name, data in entries:
        table.extend(struct.pack("<IIII16s", 0, 20 + len(payload), len(data), 0, name))
        table.extend(bytes(stride - 32))
        payload.extend(data)
    return struct.pack("<I4sIII", 20, b"PFF3", len(entries), stride, 20 + len(payload)) + payload + table


def spx(*types):
    return struct.pack("<I4sIIII", 24, b"SPD\x01", 36, len(types), 24, 7) + b"".join(
        struct.pack("<32sI", t, 0) for t in types
    )


def model():
    # Only headers, one detail block, a tiny simulated texture and palette.
    data = bytearray(252 + 4 + 28 + 4 + 768)
    struct.pack_into("<4sI32xII8xIII", data, 0, b"3DPK", 0x2003, 2, 1, 96, 252, len(data))
    struct.pack_into("<II", data, 96, 100, 104)
    struct.pack_into("<III", data, 104, 65536, 1, 12)
    struct.pack_into("<I16xI", data, 116, 160, 44)
    struct.pack_into("<4sI", data, 160, b"3DO1", 0x101)
    struct.pack_into("<5I", data, 208, 15, 5, 6, 1, 2)
    struct.pack_into("<I12sHHIII", data, 252, 1, b"TILE", 256, 0, 2, 2, 4)
    return data


class DirectoryTests(unittest.TestCase):
    def test_both_widths_and_relative_offsets(self):
        for width in (32, 36):
            with self.subTest(width=width):
                data = pff([(b"alpha.pcx", b"abcdef"), (b"B.HUD", b"xyz")], width)
                prefix = b"dummy"
                view = Region(io.BytesIO(prefix + data), "test", len(prefix), len(data))
                stride, members = directory(view)
                self.assertEqual(stride, width)
                self.assertEqual(members["ALPHA.PCX"].read(0, 6), b"abcdef")
                self.assertEqual(members["B.HUD"].read(1, 2), b"yz")
                with self.assertRaises(FormatError):
                    members["ALPHA.PCX"].read(3, 4)

    def test_duplicate_names(self):
        with self.assertRaisesRegex(FormatError, "duplicate"):
            directory(region(pff([(b"file", b"a"), (b"FILE", b"b")])))

    def test_bogus_directory_and_record(self):
        valid = pff([(b"DATA", b"abc")])
        for data in (
            valid[:19],
            valid[:-1],
            valid.replace(b"PFF3", b"ABCD"),
            pff([(b"M", b"a")], 40),
            valid[:27] + struct.pack("<I", 21) + valid[31:],
        ):
            with self.subTest(length=len(data)), self.assertRaises(FormatError):
                directory(region(data))

    def test_deleted_entry(self):
        data = bytearray(pff([(b"a", b"1"), (b"b", b"2")]))
        struct.pack_into("<I", data, 22, 1)
        self.assertEqual(list(directory(region(data))[1]), ["B"])

    def test_empty_directory(self):
        with self.assertRaises(FormatError):
            directory(region(pff([])))

    def test_negative_and_short_read(self):
        with self.assertRaises(FormatError):
            region(b"abc").read(-1, 1)
        with self.assertRaises(FormatError):
            Region(io.BytesIO(b"a"), "test", 0, 5).read(0, 3)


class MetadataTests(unittest.TestCase):
    def test_sector_names_count_once_per_file(self):
        self.assertEqual(
            sector(region(spx(b"Example", b"EXAMPLE", b"Other", b""))), ({"EXAMPLE", "OTHER"}, 7)
        )

    def test_sector_rejects_bad_size_or_magic(self):
        good = spx(b"example")
        for bad in (good[:-1], good.replace(b"SPD", b"BAD"), good[:8] + b"\0" * 4 + good[12:]):
            with self.assertRaises(FormatError):
                sector(region(bad))

    def test_image_dimensions_and_exceptions(self):
        self.assertEqual(
            image_size(region(struct.pack("<4s4H", b"\x0a\x05\x01\x08", 5, 2, 644, 481))), (640, 480)
        )
        self.assertIsNone(image_size(region(b"PACK")))
        with self.assertRaises(FormatError):
            image_size(region(struct.pack("<4s4H", b"\x0a\x05\x01\x08", 5, 2, 4, 3)))

    def test_model_metadata(self):
        info, sizes = package(region(model()), detail=True)
        self.assertEqual(info["detail"], [{"parts": 1, "vertices": 15, "triangles": 5, "hardpoints": 2}])
        self.assertFalse(info["collision"])
        self.assertEqual(sizes, {2: 1})

    def test_legacy_layout_is_counted_without_guessing(self):
        m = model()
        struct.pack_into("<I", m, 4, 0x2002)
        self.assertEqual(package(region(m), detail=True), ({"version": "0x2002", "levels": 1}, {}))

    def test_malformed_model_metadata(self):
        for offset, value in [
            (4, 0x2222),
            (40, 1),
            (44, 0),
            (44, 7),
            (56, 8),
            (60, 999999),
            (64, 0),
            (100, 999999),
            (108, 9000),
            (116, 999999),
            (136, 13),
            (160, 0),
            (252, 999999),
            (268, 2),
            (272, 0),
            (280, 999999),
        ]:
            with self.subTest(offset=offset), self.assertRaises(FormatError):
                m = model()
                struct.pack_into("<I", m, offset, value)
                package(region(m), detail=True)


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.apps = self.root / "steamapps"
        self.game = self.apps / "common" / "Test Game"
        self.game.mkdir(parents=True)
        (self.apps / MANIFEST).write_text('"appid" "32760" "installdir" "Test Game" "buildid" "123"')
        (self.game / "Tachyon.pff").write_bytes(
            pff([(b"A.SPX", spx(b"TEST")), (b"B.SPX", spx(b"TEST", b"NEW")), (b"BOX.PAK", model())])
        )
        (self.game / "box.pak").write_bytes(b"not loaded")
        (self.game / "pilot.sav").write_bytes(b"private")

    def test_no_writes_no_saves_and_only_metadata(self):
        before = {p.name: p.read_bytes() for p in self.game.iterdir()}
        inventory = scan(self.game)
        self.assertEqual(inventory.references["TEST"], ["A.SPX", "B.SPX"])
        self.assertEqual(inventory.summary["possible_overrides_by_extension"], {"PAK": 1})
        self.assertEqual(inventory.summary["steam_build"], "123")
        self.assertEqual(inventory.catalog["BOX.PAK"]["loose_bytes"], 10)
        self.assertNotIn("pilot", json.dumps(inventory.catalog).lower())
        self.assertNotIn(str(self.root), json.dumps(inventory.summary))
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.game.iterdir()})

    def test_install_path_priority(self):
        with patch.dict("os.environ", {"TACHYON_DIR": str(self.game)}):
            self.assertEqual(locate(), self.game.resolve())
            with self.assertRaises(FileNotFoundError):
                locate(self.apps)

    def test_same_size_loose_changes_are_detected_and_personal_files_ignored(self):
        def fingerprint():
            return scan(self.game).summary["tracked_loose_sha256"]

        reference = fingerprint()
        (self.game / "pilot.sav").write_bytes(b"a different save")
        (self.game / "unlisted.pak").write_bytes(b"no base entry")
        self.assertEqual(fingerprint(), reference)
        (self.game / "box.pak").write_bytes(b"new design")
        self.assertNotEqual(fingerprint(), reference)

    def test_steam_libraries_and_manifest(self):
        other = str(self.root / "second path")
        (self.apps / "libraryfolders.vdf").write_text('"path" "' + other.replace("\\", "\\\\") + '"')
        self.assertEqual(list(steam_libraries(self.root)), [self.apps, Path(other) / "steamapps"])
        self.assertEqual(manifest_location(self.apps), (self.game, "123"))
        for entry in ('"appid" "12" "installdir" "Test Game"', '"appid" "32760" "installdir" ".."'):
            (self.apps / MANIFEST).write_text(entry)
            self.assertIsNone(manifest_location(self.apps))

    def test_video_and_module_headers(self):
        path = self.root / "media"
        path.write_bytes(struct.pack("<4s4xI8x4I4xI", b"BIKf", 30, 100, 80, 15, 1, 1))
        self.assertEqual(movie(path)["seconds"], 2)
        with self.assertRaises(FormatError):
            module(path)
        data = bytearray(88)
        struct.pack_into("<2s58xI4sH16xH", data, 0, b"MZ", 64, b"PE\0\0", 0x14C, 0x20)
        path.write_bytes(data)
        self.assertEqual(module(path)["machine"], "x86")
        self.assertTrue(module(path)["large_address_aware"])
        with self.assertRaises(FormatError):
            movie(path)

    def test_truncated_bank(self):
        (self.game / "Gameanim.sbf").write_bytes(struct.pack("<4s12xII", b"SBF0", 24, 2))
        with self.assertRaises(FormatError):
            scan(self.game)
