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


# JOB stem, symbol, retail ID, outbound destination, unlocks, side, sub-sector.
JOBS = {
    "EARTH": ("EARTH04", "MISSION_2", 1001, 1, (), "AGT", "C"),
    "NEUTRAL": ("NEUTRA13", "I01", 4000, 6, (), "AGT", "D"),
    "GALSPAN": ("GALSPA01", "G07", 4006, 5, ("GC01",), "GALSPAN", "E"),
    "BORA": ("BORA01", "BC04", 2005, 2, ("BC03",), "BORA", "A"),
    "FRONTIER": ("FRONTI06", "I11", 4010, 0, ("GC02",), "AGT", "I"),
    "MYSTERY": ("MYSTER00", "BC041", 2006, 7, ("BC04",), "BORA", "A"),
    "BDISPUTE": ("DISPUT00", "BC08", 2010, 2, ("BC06", "BC07"), "BORA", "C"),
    "GDISPUTE": ("DISPUT04", "GC07", 3008, 5, ("GC06",), "GALSPAN", "B"),
    "QA_PROBE": ("EARTH05", "MISSION_1", 1000, 5, (), "AGT", "A"),
    "QA_STATIONS": ("EARTH05", "MISSION_1", 1000, 5, (), "AGT", "A"),
    "QA_CARRIER": ("GALSPA02", "G08", 4007, 5, ("GC01",), "GALSPAN", "F"),
    "QA_MINES": ("EARTH00", "MISSION_6", 1007, 7, (), "AGT", "F"),
}
UNLOCKS = {
    "GC01": ("NEUTRAL_REGION", 0xE28),
    "BC03": ("FRONTIER_REGION", 0x341C),
    "GC02": ("NEUTRAL_REGION", 0xE30),
    "BC04": ("BORA_REGION", 0x2774),
    "BC06": ("BORA_REGION", 0x277C),
    "BC07": ("MYSTERY_REGION", 0x40E4),
    "GC06": ("MYSTERY_REGION", 0x40EC),
}


def contract(stop):
    return JOBS.get(stop.pilot, JOBS[stop.base])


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


def fixture(path, earth_job="MISSION_2", bad_selector=False):
    # Deliberately change category positions, enum values and field offsets.
    enums = {
        "STARBASES": [stop.base for stop in tour.BASES],
        "REGION_NAMES": ["DISPUTED", "EARTH", "NEUTRAL", "GALSPAN", "BORA", "FRONTIER", "MYSTERY"],
        "SHIP_TYPE": ["GALSPAN_ORION", "GALSPAN_PEGASUS"],
        "BOOL": ["FALSE", "TRUE"],
        "OWNED": ["NONE", "HAS"],
        "JOBS": ["NO_JOB", *dict.fromkeys(job[1] for job in JOBS.values())],
        "PLAYER_SIDE": ["AGT", "BORA", "GALSPAN"],
        "MISSION_STATUS": ["NOT_ATTEMPTED", "SUCCESS", "FAILED"],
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
    pilots = (*tour.BASES, tour.STATIONS, tour.CARRIER, tour.MINES)
    for stop in pilots:
        symbol = contract(stop)[1]
        group = groups[region_for(stop.base) + "_REGION"]
        group[stop.base + "_SB_INTRO"] = "BOOL"
        group[symbol + "_STATUS"] = "MISSION_STATUS"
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
    entries["ARI2.SCR"] = config(
        {"EARTH_000": [("SHOW_IMAGE", 1), ("WAV", "ARI2001.WAV")], "IMAGES": [("IMAGE", "FRAME.PCX")]}
    )
    entries["FRAME.PCX"] = entries["ARI2001.WAV"] = b"test"
    sectors = {
        "GALS01F": ["GALSPAN_CARRIER"],
        "EARTH06A": ["SPY_PROBE"],
        "EARTH08A": ["TRAINING_MINE"],
        "EARTH02": ["MIRA_VISTA_SHIPYARD"],
        "EARTH04": ["GANYMEDE_STATION"],
        "EARTH05": ["MEGA_GATE"],
        "GALS08": ["MEGA_GATE"],
        "FRON01": ["ATLANTIC_CASINO_STATION"],
    }
    selectors = {}
    for stop in pilots:
        region = region_for(stop.base)
        group = region + "_REGION"
        stem, symbol, _, destination, _, side, suffix = contract(stop)
        overlay = stop.quadrant + suffix + ".SPX"
        selectors.setdefault(stop.quadrant, []).append(
            struct.pack(
                "<16s7i",
                overlay.lower().encode(),
                2,
                int(bad_selector),
                enums["JOBS"].index(symbol),
                0,
                -1,
                0,
                0,
            )
        )
        entries[overlay] = b"test"
        rows = [
            ("STATUS_VAR", group, symbol + "_STATUS"),
            ("VAR_ACCEPT", tour.MAIN, "CURRENT_JOB", earth_job if stem == "EARTH04" else symbol),
            (
                "VAR_ACCEPT",
                tour.MAIN,
                "CAMPAIGN_MISSION",
                "TRUE" if symbol.startswith(("BC", "GC")) else "FALSE",
            ),
            ("VAR_COMPLETE", tour.MAIN, "CURRENT_JOB", symbol),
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
            {
                "main": [
                    ("object_name", stop.model),
                    ("starbase", stop.base),
                    ("DOCK_SCENE", "TESTDO.SEN"),
                    ("UNDOCK_SCENE", "TESTLE.SEN"),
                ]
            }
        )
        entries["TESTDO.SEN"] = entries["TESTLE.SEN"] = b"test"
        sectors.setdefault(stop.quadrant, []).append(stop.model)
    for name, types in sectors.items():
        rows = selectors.get(name, [])
        entries[name + ".SPX"] = (
            struct.pack(
                "<I4s4I16x3I", 52, b"SPD\1", 36, len(types), 52 + 44 * len(rows), 0, 44, len(rows), 52
            )
            + b"".join(rows)
        ) + b"".join(struct.pack("<32sI", kind.encode(), 0) for kind in types)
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

    _, symbol, _, destination, prerequisites, side, _ = contract(stop)
    region = region_for(stop.base)
    sector = int(stop.quadrant[-2:]) - 1
    for key in ("JOB_REGION", "CURRENT_REGION", "DESTINATION_REGION"):
        case.assertEqual(value(tour.MAIN, key), schema.enums["REGION_NAMES"][region])
    case.assertEqual(value(tour.MAIN, "CURRENT_SECTOR"), sector)
    case.assertEqual(
        value(tour.MAIN, "DESTINATION_SECTOR"), destination if stop in tour.SCENARIOS else sector
    )
    case.assertEqual(value(tour.MAIN, "CURRENT_JOB"), schema.enums["JOBS"][symbol])
    for home in tour.BASES:
        case.assertEqual(value(region_for(home.base) + "_REGION", home.base + "_SB_INTRO"), 1)
    case.assertEqual(value(tour.MAIN, "INTRO_HAS_PLAYED"), 1)
    case.assertEqual(value("EARTH_REGION", "LOAD_INTRO"), 0)
    case.assertEqual(value(tour.MAIN, "PLAYER_SIDE"), schema.enums["PLAYER_SIDE"][side])
    case.assertEqual(value(tour.MAIN, "CAMPAIGN_MISSION"), int(symbol.startswith(("GC", "BC"))))
    for key in ("JOB_COMPLETED", "CURRENT_EMPLOYER"):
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


def check_trigger(case, pack, stop, data):
    schema = pack.schema
    region, sector = pack.locations[stop.base]
    h = struct.unpack_from("<105I", data)
    case.assertEqual(data[4:8], b"SPD\1")
    targets = 3 if stop == tour.STATIONS else 0
    case.assertEqual(
        (h[0], h[3], h[5], h[6], h[7], h[8]), (420, targets, targets, len(data) - 164 * targets, 20, 1)
    )
    if targets:
        for i, name in enumerate((b"GALSPAN_CARRIER", b"SPY_PROBE", b"TRAINING_MINE")):
            label = struct.unpack_from("<32s", data, h[4] + i * 36)[0]
            case.assertEqual(label.rstrip(b"\0").upper(), name)
            case.assertEqual(struct.unpack_from("<HHI", data, h[6] + 164 * i), (3, 164, i))
            case.assertEqual(struct.unpack_from("<II", data, h[6] + 164 * i + 32), (950 + i, 4))
    case.assertEqual(h[63:65], (schema.enums["REGION_NAMES"][region], sector))
    count, actions, flags, start, offset = struct.unpack_from("<5I", data, h[9])
    case.assertEqual((count, flags, start, offset), (1, 0, h[9] + 20, h[9] + 60))
    case.assertEqual(struct.unpack_from("<10I", data, start), (0, 0, 9, 0, 0, 0, 0, 0, 0, 0))
    group = region + "_REGION"
    symbol = contract(stop)[1]

    def variable(suffix):
        return schema.groups[group] * 65536 + schema.fields[group][symbol + suffix].index

    expected = [
        (1, variable("_COMPLETE"), 0, 1),
        (1, variable("_STATUS"), 0, schema.enums["MISSION_STATUS"]["SUCCESS"]),
        (8, 0, 8, 0),
    ]
    if stop.base == "EARTH":
        case.assertEqual(data[h[23] : h[9]].rstrip(b"\0"), b"ARI2.SCR")
        expected.append((2, 0, 0, 0))
    case.assertEqual(actions, len(expected))
    case.assertEqual(list(struct.iter_unpack("<4I", data[offset : h[6]])), expected)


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
        with self.assertRaisesRegex(ValueError, "Unexpected CURRENT_JOB for EARTH04"):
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
        if mode != "scenarios":
            for stop in (*tour.BASES, tour.STATIONS) if mode == "isolated" else tour.BASES:
                name = "QA_FLIGHT/" + stop.quadrant + contract(stop)[6] + ".SPX"
                expected.add(name)
                check_trigger(self, self.tour, stop, (self.out / name).read_bytes())
        with ZipFile(self.zip) as archive:
            self.assertEqual(set(archive.namelist()), expected)
            for name in expected:
                self.assertEqual(archive.read(name), (self.out / name).read_bytes())
        self.assertEqual(len(expected), {"isolated": 30, "coexist": 27, "scenarios": 7}[mode])

    def test_scenarios(self):
        self.check_pack("scenarios")
        self.assertFalse((self.out / "QA_FLIGHT").exists())
        self.assertEqual(
            [s.pilot for s in tour.stops("scenarios").values()], ["QA_CARRIER", "QA_PROBE", "QA_MINES"]
        )

    def test_wrong_selector(self):
        fixture(self.archive, bad_selector=True)
        with self.assertRaisesRegex(ValueError, "Wrong job selector"):
            tour.load(self.archive)

    def test_isolated(self):
        self.check_pack("isolated")
        self.assertEqual(len(list(self.out.iterdir())), 22)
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

    def test_loose_overrides_stay_separate(self):
        original = self.out / "EARTH03C.SPX"
        original.write_bytes(b"retail")
        folder = self.out / "QA_FLIGHT"
        folder.mkdir()
        collision = folder / "earth03c.spx"
        collision.write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "Conflicting QA script"):
            tour.generate(self.tour, self.out)
        self.assertFalse((self.out / "player00.sav").exists())
        tour.generate(self.tour, self.out, force=True)
        self.assertEqual(original.read_bytes(), b"retail")
        self.assertEqual(collision.read_bytes(), tour.landing_script(self.tour, tour.BASES[0]))

    def test_zip_conflict_before_output(self):
        with self.assertRaises(ValueError):
            tour.generate(self.tour, self.out, zip_path=self.out / "player03.sav" / "pack.zip")
        self.assertFalse(list(self.out.iterdir()))


class RetailTests(unittest.TestCase):
    def setUp(self):
        try:
            self.path = tour.archive_path()
        except FileNotFoundError:
            self.skipTest("Set TACHYON_DIR to test the local PFF")

    def test_job_and_scene_links(self):
        pack = tour.load(self.path)
        with self.path.open("rb") as stream:
            _, entries = tour.directory(tour.Region(stream, "archive", 0, self.path.stat().st_size))
            jobs = {
                name: tour.cbin(entry)["MAIN"] for name, entry in entries.items() if name.endswith(".JOB")
            }
            self.assertEqual(len(jobs), 93)
            passes = {
                name
                for name, rows in jobs.items()
                for row in rows
                if row[:3] == ["VAR_ACCEPT", tour.MAIN, "CURRENT_JOB"] and row[3].startswith("R")
            }
            self.assertEqual(len(passes), 18)
            for stop, job in pack.jobs.items():
                with self.subTest(pilot=stop.pilot):
                    name = job.contract.stem + ".JOB"
                    self.assertNotIn(name, passes)
                    rows = jobs[name]
                    self.assertIn(["VAR_ACCEPT", tour.MAIN, "CURRENT_JOB", job.contract.symbol], rows)
                    groups = unpack_save(self, pack.save(stop), pack.schema)
                    # At least one full eligibility branch must already hold.
                    branches = [True]
                    for row in rows:
                        if row[0] != "VAR_CHECK":
                            continue
                        _, area, key, value, *join = row
                        field = pack.schema.fields[area][key]
                        expected = pack.schema.enums[field.enum][value] if isinstance(value, str) else value
                        branches[-1] &= groups[pack.schema.groups[area]][field.index] == expected
                        if join:
                            self.assertEqual(join, ["BLOCK_OR"])
                            branches.append(True)
                    self.assertTrue(any(branches))
            for stop, code in zip(
                tour.BASES, ("EA", "NE", "GA", "BO", "FR", "MY", "DB", "DG"), strict=True
            ):
                model = tour.cbin(entries[stop.model + ".DES"])["MAIN"]
                for tag, suffix in (("UNDOCK_SCENE", "LE"), ("DOCK_SCENE", "DO")):
                    name = f"SB{code}01{suffix}.SEN"
                    self.assertIn([tag, name], model)
                    self.assertEqual(entries[name].read(0, 4), b"CBIN")
            carrier = tour.cbin(entries["GALCARRI.OCF"])
            self.assertTrue(
                {"FRGTRT.PAK", "WGENTR.PAK", "SGENTR.PAK", "GENRTR.PAK"}
                <= {row[2] for row in carrier["PAKS"]}
            )
            self.assertIn("SAT2.PAK", entries)

            # The Olympus intro, transfer condition and return objective must
            # correspond to the events used by the stock retail sectors.
            def events(name):
                spx = entries[name + ".SPX"]
                count, start = spx.fields(32, "II")
                for i in range(count):
                    nc, na, _, cond, act = spx.fields(start + 20 * i, "5I")
                    yield (
                        [spx.fields(cond + 40 * k, "10I") for k in range(nc)],
                        [spx.fields(act + 16 * k, "4I") for k in range(na)],
                    )

            self.assertTrue(any((1, (14 << 16) | 600, 0, 1) in actions for _, actions in events("GALS01")))
            self.assertTrue(any((8, 0, 8, 0) in actions for _, actions in events("EARTH06A")))
            for name in ("GALS01H", "BORA01D", "FRON01M", "MYST01D", "DISP01E", "DISP08E"):
                conditions, actions = next(events(name))
                self.assertEqual(conditions, [(0, 0, 9, 0, 0, 0, 0, 0, 0, 0)])
                self.assertIn((1, 4, 0, 0), actions)

    def test_build_19321(self):
        pack = tour.load(self.path)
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
            ("scenarios", (None, 2, 0, 0)),
        ):
            for slot, stop in tour.stops(mode).items():
                with self.subTest(mode=mode, slot=slot, pilot=stop.pilot):
                    if stop in tour.BASES or stop == tour.STATIONS:
                        check_trigger(self, pack, stop, tour.landing_script(pack, stop))
                    data = pack.save(stop)
                    groups = unpack_save(self, data, schema)
                    check_pilot(self, schema, groups, stop)
                    main = groups[0]
                    base = bases[slot]
                    self.assertEqual(main[1:4], (schema.enums["SHIP_TYPE"][stop.ship], 999999, base))
                    _, _, job_id, destination, prerequisites, _, _ = contract(stop)
                    region = min(base, 6)
                    sector = 2 if base == 0 else 7 if base == 7 else 0
                    self.assertEqual(main[4:7], (job_id, 0, region))
                    self.assertEqual(main[8:10], (1, 0))
                    self.assertEqual(
                        main[10:14],
                        (region, destination if stop in tour.SCENARIOS else sector, region, sector),
                    )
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
