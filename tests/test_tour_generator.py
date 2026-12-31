"""Synthetic PFF fixtures work on clean checkouts. Also exercise the installed build when present."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools.lab import tour


def config(sections):
    strings = {}

    def ref(value):
        return strings.setdefault(value, len(strings) + 1)

    labels, elements, args = [], [], []
    for section, rows in sections.items():
        labels.extend((ref(section), len(rows)))
        for name, *values in rows:
            elements.extend((ref(name), len(values)))
            for value in values:
                args.extend((ref(value), 4) if isinstance(value, str) else (value, 1))
        if rows:
            elements.extend((0, 0))
    words = [len(sections), *labels, *elements, *args]
    tables = struct.pack(f"<{len(words)}I", *words)
    names = b"".join(text.encode() + b"\0" for text in strings)
    seed = 0x12345678
    header = struct.pack("<4s4I", b"CBIN", len(tables) + 20, len(names), len(strings), seed)
    body = bytearray(tables + names)
    for i in range(len(body)):
        shift = 7 * (i + 1) % 32
        body[i] ^= (seed >> (32 - shift) | seed << shift) & 255
    return header + body


def fixture(path):
    # Deliberately change category positions, enum values and field offsets.
    enums = {
        "STARBASES": [stop.base for stop in tour.BASES],
        "REGION_NAMES": ["EARTH", "DISPUTED"],
        "SHIP_TYPE": ["GALSPAN_ORION", "GALSPAN_PEGASUS"],
        "BOOL": ["FALSE", "TRUE"],
        "OWNED": ["HAS"],
        "JOB": ["NO_JOB"],
        "GATE_STATE": ["CLOSED", "GATE_OPEN"],
        "GATE_VISIT_STATE": ["TRUE"],
        "CARD": ["TARGET_LEAD_PIP", "SHIELD_INCREASE", "AFTERBURNER"],
        "STATE": ["MOUNTED"],
        "WEAPON": ["GALSPAN_LIGHT_LASER"],
    }
    main = {
        "CURRENT_JOB": "JOB",
        "CURRENT_SECTOR": None,
        "CURRENT_REGION": "REGION_NAMES",
        "DESTINATION_REGION": "REGION_NAMES",
        "DESTINATION_SECTOR": None,
        "INTRO_HAS_PLAYED": "BOOL",
        "CREDITS": None,
        "CURRENT_SHIP": "SHIP_TYPE",
        "STARBASE": "STARBASES",
    }
    ship = {"STARBASE": "STARBASES", "MOUNT_1": "WEAPON"}
    for i in (1, 2, 9):
        ship[f"SLOT_{i}"] = "CARD"
        ship[f"SLOT_{i}_STATE"] = "STATE"
    groups = {
        "PLAYER_ITEMS": {},
        "SHIP_01_DATA": ship,
        tour.MAIN: main,
        "SHIP_00_DATA": ship,
        "PLAYER_SHIPS": dict.fromkeys(enums["SHIP_TYPE"], "OWNED"),
        "PLAYER_WEAPONS": dict.fromkeys(enums["WEAPON"]),
        "PLAYER_MOUNTED_WEAPONS": dict.fromkeys(enums["WEAPON"], "OWNED"),
        "PLAYER_HARDWARE": dict.fromkeys(enums["CARD"]),
        "PLAYER_MOUNTED_HARDWARE": dict.fromkeys(enums["CARD"], "OWNED"),
        "EARTH_REGION": {"LOAD_INTRO": "BOOL", "STATUS": "GATE_STATE", "SEEN": "GATE_VISIT_STATE"},
    }
    definitions = {
        "equate_categories": [("CATEGORY", name) for name in enums],
        "var_categories": [("CATEGORY", name, i) for i, name in enumerate(groups)],
    }
    for name, names in enums.items():
        definitions[name] = [("DEFINE", key, i) for i, key in enumerate(names)]
    for name, fields in groups.items():
        if fields:
            definitions[name] = [
                ("VAR", key, i * 2, kind) if kind else ("VAR", key, i * 2)
                for i, (key, kind) in enumerate(fields.items())
            ]
    entries = {
        "VARS.CFG": config(definitions),
        "DEF_VARS.CFG": config(
            {
                "defaults": [
                    ("VAR", tour.MAIN, "credits", 111),
                    ("VAR", tour.MAIN, "credits", 222),
                    ("VAR", tour.MAIN, "current_ship", "galspan_pegasus"),
                    ("VAR", "earth_region", "obsolete", "closed"),
                ]
            }
        ),
    }
    for region in enums["REGION_NAMES"]:
        labels = b"".join(f"QUAD_{i:02}".encode() + b"\0" for i in range(1, 9))
        entries[region + ".BIN"] = struct.pack("<4s6I", b"RTXT", 16, len(labels) + 12, 8, 1, 8, 8) + labels
    sectors = {
        "EARTH02": ["MIRA_VISTA_SHIPYARD"],
        "EARTH04": ["GANYMEDE_STATION"],
        "EARTH05": ["MEGA_GATE"],
        "GALS08": ["MEGA_GATE"],
        "FRON01": ["ATLANTIC_CASINO_STATION"],
    }
    for stop in tour.BASES:
        region = "DISPUTED" if stop.quadrant.startswith("DISP") else "EARTH"
        entries[stop.base + ".BAS"] = config(
            {"ingame": [("region", region), ("base_quadrant", stop.quadrant + ".spx")]}
        )
        entries[stop.model + ".DES"] = config(
            {"main": [("object_name", stop.model), ("starbase", stop.base)]}
        )
        sectors.setdefault(stop.quadrant, []).append(stop.model)
    for name, types in sectors.items():
        entries[name + ".SPX"] = struct.pack("<I4s4I", 0, b"SPD\1", 36, len(types), 24, 0) + b"".join(
            struct.pack("<32sI", kind.encode(), 0) for kind in types
        )
    data, table = bytearray(20), bytearray()
    for name, body in entries.items():
        table.extend(struct.pack("<4I16s", 0, len(data), len(body), 0, name.encode()))
        data.extend(body)
    struct.pack_into("<I4sIII", data, 0, 0, b"PFF3", len(entries), 32, len(data))
    path.write_bytes(data + table)


def unpack_save(case, data, schema):
    case.assertEqual(struct.unpack_from("<II", data), (len(data), len(schema.groups)))
    pos = 8
    groups = []
    for default in schema.defaults:
        count, stride = struct.unpack_from("<II", data, pos)
        case.assertEqual((count, stride), (len(default), 8 + 4 * len(default)))
        groups.append(struct.unpack_from(f"<{count}I", data, pos + 8))
        pos += stride
    case.assertEqual(pos, len(data))
    return groups


class TourTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.archive = self.root / "test.pff"
        self.out = self.root / "profiles"
        self.out.mkdir()
        self.zip = self.root / "pack.zip"
        fixture(self.archive)
        self.tour = tour.load(self.archive)

    def test_inspect_and_defaults(self):
        stdout = StringIO()
        with redirect_stdout(stdout):
            tour.main(["inspect", "--archive", str(self.archive)])
        for key in (
            "STARBASES",
            "CURRENT_REGION",
            "CREDITS",
            *(s.pilot for s in tour.stops("isolated").values()),
        ):
            self.assertIn(key, stdout.getvalue())
        schema = self.tour.schema
        self.assertEqual(schema.groups[tour.MAIN], 2)
        self.assertEqual(schema.defaults[0], [])
        self.assertEqual(schema.defaults[2][12:15], [222, 0, 1])
        self.assertEqual(self.tour.locations["GDISPUTE"], ("DISPUTED", 7))
        self.assertEqual(schema.enums["STARBASES"]["BDISPUTE"], 6)

    def test_directory_override_ignores_archive_case(self):
        archive = self.archive.rename(self.root / "TACHYON.PFF")
        with patch.dict("os.environ", TACHYON_DIR=str(self.root)):
            self.assertEqual(tour.archive_path(), archive)

    def test_corrupt_cbin(self):
        data = bytearray(self.archive.read_bytes())
        for offset in (20, 24, 32, 40, 44):
            damaged = data.copy()
            damaged[offset] ^= 128
            self.archive.write_bytes(damaged)
            with self.assertRaises(ValueError):
                tour.load(self.archive)

    def check_pack(self, mode):
        with redirect_stdout(StringIO()):
            tour.main(
                [
                    "generate",
                    "--archive",
                    str(self.archive),
                    "--mode",
                    mode,
                    "--out",
                    str(self.out),
                    "--zip",
                    str(self.zip),
                ]
            )
        schema = self.tour.schema
        expected = {"QA_TOUR_README.txt"}
        for i, stop in tour.stops(mode).items():
            dat, sav = f"tachyon{i}.dat", f"player{i:02}.sav"
            expected.update((dat, sav))
            record = (self.out / dat).read_bytes()
            self.assertEqual(len(record), 184)
            self.assertEqual(record, stop.pilot.encode().ljust(32, b"\0") + sav.encode().ljust(152, b"\0"))
            groups = unpack_save(self, (self.out / sav).read_bytes(), schema)
            self.assertEqual(groups[2][12], 999999)
            self.assertEqual(groups[2][16], schema.enums["STARBASES"][stop.base])
            self.assertEqual(groups[2][10], 1)
            self.assertEqual(groups[2][14], int(stop.ship.endswith("PEGASUS")))
            self.assertEqual(groups[-1][2], 1)
        with ZipFile(self.zip) as archive:
            self.assertEqual(set(archive.namelist()), expected)
            for name in expected:
                self.assertEqual(archive.read(name), (self.out / name).read_bytes())
        self.assertEqual(len(expected), 21 if mode == "isolated" else 19)

    def test_isolated(self):
        self.check_pack("isolated")
        self.assertEqual(len(list(self.out.iterdir())), 21)
        tour.generate(self.tour, self.out)
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.out, zip_path=self.zip)

    def test_coexist(self):
        untouched = ["tachyon0.dat", "player00.sav", "player00.cfg", "space.sav", "Tachyon.cfg"]
        for name in untouched:
            (self.out / name).write_bytes(b"unchanged")
        self.check_pack("coexist")
        tour.generate(self.tour, self.out, mode="coexist", force=True)
        for name in untouched:
            self.assertEqual((self.out / name).read_bytes(), b"unchanged")
        self.assertTrue((self.out / "tachyon1.dat").read_bytes().startswith(b"QA_EUROPA"))
        self.assertTrue((self.out / "tachyon9.dat").read_bytes().startswith(b"QA_GATES"))

    def test_preflight_and_force(self):
        dat = self.out / "TACHYON9.DAT"
        sav = self.out / "player09.sav"
        sav.write_bytes(b"orphan")
        for record in (None, bytes(184), b"QA_"):
            if record is not None:
                dat.write_bytes(record)
            with self.assertRaises(ValueError):
                tour.generate(self.tour, self.out, zip_path=self.zip)
            self.assertFalse((self.out / "tachyon0.dat").exists())
            self.assertFalse(self.zip.exists())
            self.assertEqual(sav.read_bytes(), b"orphan")
        tour.generate(self.tour, self.out, force=True)
        self.assertTrue(dat.read_bytes().startswith(b"QA_GATES"))

    def test_game_and_zip_protection(self):
        (self.out / "SPACE.EXE").touch()
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.out, force=True)
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.root / "other", zip_path=self.out / "game.zip")
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.out, "coexist", self.out / "space.sav", True, True)
        tour.generate(self.tour, self.out, allow_game_dir=True)

    def test_link_protection(self):
        outside = self.root / "outside"
        outside.write_bytes(b"unchanged")
        (self.out / "player01.sav").hardlink_to(outside)
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.out, force=True)
        self.assertEqual(outside.read_bytes(), b"unchanged")

    def test_zip_conflict_before_output(self):
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.out, zip_path=self.out / "player03.sav" / "pack.zip")
        self.assertFalse(list(self.out.iterdir()))


class RetailTests(unittest.TestCase):
    def test_build_19321(self):
        try:
            path = tour.archive_path()
        except FileNotFoundError:
            self.skipTest("Set TACHYON_DIR to test the local PFF")
        pack = tour.load(path)
        schema = pack.schema
        self.assertEqual(len(schema.groups), 39)
        self.assertEqual(len(tour.save_bytes(schema.defaults)), 24092)
        self.assertEqual(schema.defaults[0][:5], [0, 2, 6000, 0, 0])
        self.assertEqual(
            [
                schema.fields[tour.MAIN][k].index
                for k in (
                    "CURRENT_SHIP",
                    "CREDITS",
                    "STARBASE",
                    "INTRO_HAS_PLAYED",
                    "CURRENT_REGION",
                    "CURRENT_SECTOR",
                )
            ],
            [1, 2, 3, 8, 12, 13],
        )
        for stop, base, region, sector in zip(
            tour.stops("isolated").values(),
            (0, 1, 2, 3, 4, 5, 8, 7, 0, 4),
            (0, 1, 2, 3, 4, 5, 6, 6, 0, 4),
            (2, 0, 0, 0, 0, 0, 0, 7, 2, 0),
        ):
            groups = unpack_save(self, pack.save(stop), schema)
            main = groups[0]
            self.assertEqual(main[1:5], (schema.enums["SHIP_TYPE"][stop.ship], 999999, base, 0))
            self.assertEqual(main[8], 1)
            self.assertEqual(main[10:14], (region, sector, region, sector))
            self.assertEqual(groups[22][schema.fields["PLAYER_SHIPS"][stop.ship].index], 1)
            self.assertEqual(groups[2][1], 1)
            self.assertEqual((groups[4][1], groups[4][3], groups[4][19]), (1, 1, 1))
            self.assertEqual(groups[9][1:4], (65536, 65536, 65536))
            ship = groups[23 + main[1]]
            self.assertEqual((ship[0], ship[2]), (base, 1))
            self.assertEqual(ship[18:22], (1, 1, 19, 1))
            self.assertEqual(ship[34:36], (3, 1))
            for enum, state in (("GATE_STATE", 0), ("GATE_VISIT_STATE", 1)):
                gates = [
                    groups[schema.groups[g]][f.index]
                    for g, fields in schema.fields.items()
                    for f in fields.values()
                    if f.enum == enum
                ]
                self.assertEqual(gates, [state] * 176)
