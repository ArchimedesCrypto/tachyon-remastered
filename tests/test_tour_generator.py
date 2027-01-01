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


# JOB stem, symbol, retail ID, destination override and required completions.
JOBS = {
    "EARTH": ("EARTH00", "MISSION_6", 1007, 7, ()),
    "NEUTRAL": ("NEUTRA13", "I01", 4000, 6, ()),
    "GALSPAN": ("GALSPA07", "R54", 4053, None, ("GC01",)),
    "BORA": ("BORA07", "R50", 4049, None, ("BC01",)),
    "FRONTIER": ("FRONTI24", "R52", 4051, None, ("GC02",)),
    "MYSTERY": ("MYSTER08", "R60", 4059, None, ("BC04",)),
    "BDISPUTE": ("DISPUT10", "R64", 4063, None, ("BC06", "BC07")),
    "GDISPUTE": ("DISPUT08", "R55", 4054, None, ("GC041",)),
}
UNLOCKS = {
    "GC01": ("NEUTRAL_REGION", 0xE28),
    "BC01": ("NEUTRAL_REGION", 0xE18),
    "GC02": ("NEUTRAL_REGION", 0xE30),
    "BC04": ("BORA_REGION", 0x2774),
    "BC06": ("BORA_REGION", 0x277C),
    "BC07": ("MYSTERY_REGION", 0x40E4),
    "GC041": ("GALSPAN_REGION", 0x1AC8),
}


def region_for(base):
    return "DISPUTED" if base in ("BDISPUTE", "GDISPUTE") else base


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


def fixture(path, earth_job="MISSION_6"):
    # Deliberately change category positions, enum values and field offsets.
    enums = {
        "STARBASES": [stop.base for stop in tour.BASES],
        "REGION_NAMES": ["DISPUTED", "EARTH", "NEUTRAL", "GALSPAN", "BORA", "FRONTIER", "MYSTERY"],
        "SHIP_TYPE": ["GALSPAN_ORION", "GALSPAN_PEGASUS"],
        "BOOL": ["FALSE", "TRUE"],
        "OWNED": ["NONE", "HAS"],
        "JOBS": ["NO_JOB", *(job[1] for job in JOBS.values())],
        "PLAYER_SIDE": ["AGT", "BORA"],
        "GATE_STATE": ["CLOSED", "GATE_OPEN"],
        "GATE_VISIT_STATE": ["FALSE", "TRUE"],
        "CARD": ["TARGET_LEAD_PIP", "SHIELD_INCREASE", "AFTERBURNER"],
        "STATE": ["MOUNTED"],
        "WEAPON": ["GALSPAN_LIGHT_LASER"],
    }
    main = {
        "CURRENT_JOB": "JOBS",
        "CURRENT_SECTOR": None,
        "CURRENT_REGION": "REGION_NAMES",
        "DESTINATION_REGION": "REGION_NAMES",
        "DESTINATION_SECTOR": None,
        "INTRO_HAS_PLAYED": "BOOL",
        "CREDITS": None,
        "CURRENT_SHIP": "SHIP_TYPE",
        "STARBASE": "STARBASES",
        "JOB_REGION": "REGION_NAMES",
        "CAMPAIGN_MISSION": "BOOL",
        "PLAYER_SIDE": "PLAYER_SIDE",
        "JOB_COMPLETED": "JOBS",
        "CURRENT_EMPLOYER": None,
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
        **{region + "_REGION": {} for region in enums["REGION_NAMES"]},
    }
    groups["EARTH_REGION"]["LOAD_INTRO"] = "BOOL"
    for i in range(1, 177):
        groups["NEUTRAL_REGION"][f"GATE_{i:02}A_STATUS"] = "GATE_STATE"
        groups["NEUTRAL_REGION"][f"GATE_{i:02}A_VISITED"] = "GATE_VISIT_STATE"
    for key, (group, _) in UNLOCKS.items():
        groups[group][key + "_COMPLETE"] = "BOOL"
    for base, (_, symbol, _, _, _) in JOBS.items():
        group = groups[region_for(base) + "_REGION"]
        group[symbol + "_STATUS"] = None
        group[symbol + "_COMPLETE"] = "BOOL"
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
                    ("VAR", tour.MAIN, "campaign_mission", "true"),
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
        region = region_for(stop.base)
        group = region + "_REGION"
        stem, symbol, _, destination, _ = JOBS[stop.base]
        rows = [
            ("STATUS_VAR", group, symbol + "_STATUS"),
            ("VAR_ACCEPT", tour.MAIN, "CURRENT_JOB", earth_job if region == "EARTH" else symbol),
            ("VAR_ACCEPT", tour.MAIN, "CAMPAIGN_MISSION", "FALSE"),
            ("VAR_COMPLETE", group, symbol + "_COMPLETE", "TRUE"),
            ("VAR_RESET", tour.MAIN, "CURRENT_JOB", "NO_JOB"),
            ("VAR_RETURN", group, symbol + "_STATUS", 1),
        ]
        if destination is not None:
            rows.extend(
                [
                    ("VAR_ACCEPT", tour.MAIN, "DESTINATION_REGION", region),
                    ("VAR_ACCEPT", tour.MAIN, "DESTINATION_SECTOR", destination),
                ]
            )
        if region == "NEUTRAL":
            rows.append(("VAR_ACCEPT", group, "GATE_06A_VISITED", "TRUE"))
        entries[stem + ".JOB"] = config({"MAIN": rows})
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


def check_pilot(case, schema, groups, stop):
    def value(group, key):
        return groups[schema.groups[group]][schema.fields[group][key].index]

    _, symbol, _, destination, prerequisites = JOBS[stop.base]
    region = region_for(stop.base)
    sector = int(stop.quadrant[-2:]) - 1
    for key in ("JOB_REGION", "CURRENT_REGION", "DESTINATION_REGION"):
        case.assertEqual(value(tour.MAIN, key), schema.enums["REGION_NAMES"][region])
    case.assertEqual(value(tour.MAIN, "CURRENT_SECTOR"), sector)
    case.assertEqual(value(tour.MAIN, "DESTINATION_SECTOR"), sector if destination is None else destination)
    case.assertEqual(value(tour.MAIN, "CURRENT_JOB"), schema.enums["JOBS"][symbol])
    for key in ("PLAYER_SIDE", "JOB_COMPLETED", "CURRENT_EMPLOYER", "CAMPAIGN_MISSION"):
        case.assertEqual(value(tour.MAIN, key), 0, key)
    for suffix in ("_STATUS", "_COMPLETE"):
        case.assertEqual(value(region + "_REGION", symbol + suffix), 0)
    for key, (group, _) in UNLOCKS.items():
        case.assertEqual(value(group, key + "_COMPLETE"), int(key in prerequisites), key)
    ship = schema.enums["SHIP_TYPE"][stop.ship]
    case.assertEqual(value("PLAYER_SHIPS", stop.ship), 1)
    case.assertEqual(value(f"SHIP_{ship:02}_DATA", "STARBASE"), schema.enums["STARBASES"][stop.base])
    for enum, state in (("GATE_STATE", "GATE_OPEN"), ("GATE_VISIT_STATE", "TRUE")):
        gates = [
            value(group, key)
            for group, fields in schema.fields.items()
            for key, field in fields.items()
            if field.enum == enum
        ]
        case.assertEqual(gates, [schema.enums[enum][state]] * 176)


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

    def test_wrong_accepted_job(self):
        fixture(self.archive, earth_job="I01")
        with self.assertRaisesRegex(ValueError, "Unexpected CURRENT_JOB for EARTH00"):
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
            check_pilot(self, schema, groups, stop)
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
        for mode, bases in (
            ("isolated", (0, 1, 2, 3, 4, 5, 8, 7, 0, 4)),
            ("coexist", (None, 0, 1, 2, 3, 4, 5, 8, 7, 4)),
        ):
            for slot, stop in tour.stops(mode).items():
                with self.subTest(mode=mode, slot=slot, pilot=stop.pilot):
                    data = pack.save(stop)
                    groups = unpack_save(self, data, schema)
                    check_pilot(self, schema, groups, stop)
                    main = groups[0]
                    base = bases[slot]
                    self.assertEqual(main[1:4], (schema.enums["SHIP_TYPE"][stop.ship], 999999, base))
                    _, _, job_id, destination, prerequisites = JOBS[stop.base]
                    region = min(base, 6)
                    sector = 2 if base == 0 else 7 if base == 7 else 0
                    self.assertEqual(main[4:7], (job_id, 0, region))
                    self.assertEqual(main[8:10], (1, 0))
                    self.assertEqual(main[10:14], (region, destination or sector, region, sector))
                    for key, (_, offset) in UNLOCKS.items():
                        self.assertEqual(
                            struct.unpack_from("<I", data, offset)[0], int(key in prerequisites)
                        )
                    self.assertEqual(groups[2][1], 1)
                    self.assertEqual((groups[4][1], groups[4][3], groups[4][19]), (1, 1, 1))
                    self.assertEqual(groups[9][1:4], (65536, 65536, 65536))
                    ship = groups[23 + main[1]]
                    self.assertEqual((ship[0], ship[2]), (base, 1))
                    self.assertEqual(ship[18:22], (1, 1, 19, 1))
                    self.assertEqual(ship[34:36], (3, 1))
