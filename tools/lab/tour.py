"""Build disposable pilots from the local build 19321 archive. No save input needed.

Use --archive with the installed PFF on Windows or Proton. Generate into an
empty staging directory. Follow QA_TOUR_README.txt for the loose SPX setup.
433303 checks /D and sets 6038B4 via 4A0D40. 435617 then reads raw loose
SPX data first via 4A18E0, falling back to PFF for absent files.
443D60 discovers pilots by filename independently of the 448-byte space.sav.
42EEC0 reads default keys before overlaying any optional per-pilot bindings.
"""

import argparse
from dataclasses import dataclass
from io import BytesIO
import os
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile
from zipfile import ZipFile, ZIP_DEFLATED

from tachyon.archive import FormatError, Region, directory, sector
from tachyon.inventory import locate, manifest_location, steam_libraries


MAIN = "PLAYER_MAIN_VARS"
# 443D60 scans ten individual files. 443E40 zeroes 46 dwords for a new
# entry and writes just these two strings. 444690 derives CFG and slot at
# +30/+40 in memory. Faction, ship and credits live in the SAV.
PILOT = struct.Struct("<32s16s136x")


@dataclass(frozen=True)
class Stop:
    pilot: str
    base: str
    model: str
    quadrant: str
    description: str
    ship: str = "GALSPAN_ORION"


BASES = (
    Stop("QA_EUROPA", "EARTH", "SBASE_E", "EARTH03", "Sol / Europa"),
    Stop("QA_ALPHA", "NEUTRAL", "SBASE_N", "NEUT01", "Neutral / Alpha"),
    Stop("QA_OLYMPUS", "GALSPAN", "SBASE_G", "GALS01", "GalSpan / Olympus, Mega Gate at GALS08"),
    Stop("QA_FREEDOM", "BORA", "SBASE_B", "BORA01", "Bora / Freedom"),
    Stop("QA_VEGAS", "FRONTIER", "SBASE_F", "FRON01", "Frontier / New Vegas, Atlantic Casino (ATLCITY)"),
    Stop("QA_TWILIGHT", "MYSTERY", "SBASE_M", "MYST01", "Mystery / Deep Fringe Array"),
    Stop("QA_LIBERTY", "BDISPUTE", "SBASE_DB", "DISP01", "Bora Disputed / Liberty"),
    Stop("QA_HELLAS", "GDISPUTE", "SBASE_DG", "DISP08", "GalSpan Disputed / Hellas"),
)
STATIONS = Stop(
    "QA_STATIONS", "EARTH", "SBASE_E", "EARTH03", "Europa / carrier, spy probe and mine", "GALSPAN_PEGASUS"
)
GATES = Stop(
    "QA_GATES", "FRONTIER", "SBASE_F", "FRON01", "New Vegas / Relay and Mega Gates", "GALSPAN_PEGASUS"
)


@dataclass(frozen=True)
class Contract:
    stem: str
    symbol: str
    overlay: str
    side: str = "AGT"
    unlocks: tuple[tuple[str, str], ...] = ()


# The last letter selects the job-specific sub-sector in the home SPX.
# Leave the main sector, base, gates, LE and DO entirely retail.
CONTRACTS = {
    "EARTH": Contract("EARTH04", "MISSION_2", "C"),
    "NEUTRAL": Contract("NEUTRA13", "I01", "D"),
    "GALSPAN": Contract("GALSPA01", "G07", "E", "GALSPAN", (("NEUTRAL", "GC01"),)),
    "BORA": Contract("BORA01", "BC04", "A", "BORA", (("FRONTIER", "BC03"),)),
    "FRONTIER": Contract("FRONTI06", "I11", "I", "AGT", (("NEUTRAL", "GC02"),)),
    "MYSTERY": Contract("MYSTER00", "BC041", "A", "BORA", (("BORA", "BC04"),)),
    "BDISPUTE": Contract("DISPUT00", "BC08", "C", "BORA", (("BORA", "BC06"), ("MYSTERY", "BC07"))),
    "GDISPUTE": Contract("DISPUT04", "GC07", "B", "GALSPAN", (("MYSTERY", "GC06"),)),
}

# Separate unmodified sorties. QA_STATIONS also gets the probe mission.
CARRIER = Stop("QA_CARRIER", "GALSPAN", "SBASE_G", "GALS01", "Olympus / GalSpan carrier")
PROBE = Stop("QA_PROBE", "EARTH", "SBASE_E", "EARTH03", "Europa / spy probes", "GALSPAN_PEGASUS")
MINES = Stop("QA_MINES", "EARTH", "SBASE_E", "EARTH03", "Europa / instructor mines")
SCENARIOS = {
    CARRIER: Contract("GALSPA02", "G08", "F", "GALSPAN", (("NEUTRAL", "GC01"),)),
    PROBE: Contract("EARTH05", "MISSION_1", "A"),
    MINES: Contract("EARTH00", "MISSION_6", "F"),
}


def stops(mode):
    if mode == "isolated":
        return dict(enumerate((*BASES, STATIONS, GATES)))
    if mode == "coexist":
        return dict(enumerate((*BASES, GATES), 1))
    if mode == "scenarios":
        return dict(enumerate(SCENARIOS, 1))
    raise ValueError("Unknown tour mode")


def require(condition, message):
    if not condition:
        raise FormatError(message)


def cbin(entry):
    """Read the three consecutive CBIN tables (49A980), normalizing identifiers.

    After the header and label count, pairs of little-endian dwords describe
    all labels (name, row count), then all rows (name, argument count), then
    all arguments (payload, type). String references are one-based.
    """
    magic, offset, size, count, state = entry.fields(0, "4s4I")
    require(
        magic == b"CBIN"
        and 24 <= offset <= entry.size <= 2**20
        and offset + size == entry.size
        and offset % 8 == 0,
        f"Invalid {entry.name} header",
    )
    data = bytearray(entry.read(20, entry.size - 20))
    for i in range(len(data)):
        state = ((state << 7) | (state >> 25)) & 0xFFFFFFFF
        data[i] ^= state & 255
    end = offset - 20
    strings = data[end:].split(b"\0")
    require(len(strings) == count + 1 and not strings[-1], "Invalid CBIN strings")

    def name(index):
        require(1 <= index <= count, "Invalid CBIN reference")
        return strings[index - 1].decode("ascii").upper()

    pos = 4

    def pair():
        nonlocal pos
        require(pos + 8 <= end, "Truncated CBIN table")
        pos += 8
        return struct.unpack_from("<II", data, pos - 8)

    labels = [pair() for _ in range(struct.unpack_from("<I", data)[0])]
    rows = {}
    for index, length in labels:
        key = name(index)
        require(key not in rows, "Duplicate CBIN label")
        rows[key] = [pair() for _ in range(length)]
        if length:
            require(pair() == (0, 0), "Invalid CBIN row terminator")

    result = {}
    for label, headers in rows.items():
        result[label] = []
        for index, length in headers:
            row = [name(index)]
            for _ in range(length):
                value, kind = pair()
                require(kind in (1, 2, 4), "Unknown CBIN value type")
                # Float payloads in unrelated BAS sections stay opaque.
                row.append(name(value) if kind == 4 else value)
            result[label].append(row)
    require(pos == end, "Trailing CBIN data")
    return result


@dataclass(frozen=True)
class Variable:
    index: int
    enum: str | None


class Schema:
    def __init__(self, definitions, defaults):
        self.enums = {}
        for tag, key in definitions["EQUATE_CATEGORIES"]:
            require(tag == "CATEGORY" and key not in self.enums, "Invalid enum category")
            table = self.enums[key] = {}
            for tag, name, value in definitions[key]:
                require(tag == "DEFINE" and name not in table and isinstance(value, int), "Invalid enum")
                table[name] = value
        self.groups = {}
        self.fields = {}
        self.defaults = []
        # 48F750 sizes by highest index + 1, including holes and aliases.
        # Two legacy CATEGORY entries have no matching section at all.
        total = 0
        for tag, group, number in definitions["VAR_CATEGORIES"]:
            require(
                tag == "CATEGORY" and number == len(self.groups) and group not in self.groups,
                "Invalid category order",
            )
            self.groups[group] = number
            fields = self.fields[group] = {}
            for tag, key, index, *enum in definitions.get(group, []):
                require(
                    tag == "VAR"
                    and key not in fields
                    and isinstance(index, int)
                    and index < 65536
                    and (not enum or len(enum) == 1 and enum[0] in self.enums),
                    "Invalid variable",
                )
                fields[key] = Variable(index, enum[0] if enum else None)
            length = max((v.index + 1 for v in fields.values()), default=0)
            total += length
            require(total <= 262144, "Excessive save size")
            self.defaults.append([0] * length)
        # 48FE20 applies defaults in file order, including repeated assignments.
        for tag, group, key, value in defaults["DEFAULTS"]:
            require(tag == "VAR", "Invalid default")
            # 48FC40 returns without writing for two stale gate names in 19321.
            if key in self.fields[group]:
                self.set(self.defaults, group, key, value)

    def set(self, values, group, key, value):
        field = self.fields[group][key]
        if isinstance(value, str):
            value = self.enums[field.enum][value]
        values[self.groups[group]][field.index] = value


def save_bytes(values):
    """48FA20 allocates and 48FF40 walks these byte strides, including empty groups."""
    body = bytearray()
    for group in values:
        body.extend(struct.pack(f"<II{len(group)}I", len(group), 8 + 4 * len(group), *group))
    return struct.pack("<II", 8 + len(body), len(values)) + body


@dataclass(frozen=True)
class Job:
    contract: Contract
    status_group: str
    accept: tuple[tuple[str, str, str | int], ...]


@dataclass
class Tour:
    schema: Schema
    locations: dict[str, tuple[str, int]]
    jobs: dict[Stop, Job]

    def save(self, stop):
        schema = self.schema
        values = [group.copy() for group in schema.defaults]
        region, number = self.locations[stop.base]

        def set_value(group, key, value):
            schema.set(values, group, key, value)

        for key, value in {
            "STARBASE": stop.base,
            "CURRENT_REGION": region,
            "CURRENT_SECTOR": number,
            "DESTINATION_REGION": region,
            "DESTINATION_SECTOR": number,
            "CURRENT_SHIP": stop.ship,
            "CREDITS": 999999,
            "INTRO_HAS_PLAYED": "TRUE",
            "CURRENT_JOB": "NO_JOB",
            "JOB_COMPLETED": "NO_JOB",
        }.items():
            set_value(MAIN, key, value)
        set_value("EARTH_REGION", "LOAD_INTRO", "FALSE")
        # GALS01 tests group 14, field 600 before playing GAL_INT1.
        # Liberty and Hellas have distinct flags in the same save group.
        for base, (area, _) in self.locations.items():
            set_value(area + "_REGION", base + "_SB_INTRO", "TRUE")
        set_value("PLAYER_SHIPS", stop.ship, "HAS")
        ship = f"SHIP_{schema.enums['SHIP_TYPE'][stop.ship]:02d}_DATA"
        set_value(ship, "STARBASE", stop.base)
        laser = "GALSPAN_LIGHT_LASER"
        set_value(ship, "MOUNT_1", laser)
        set_value("PLAYER_WEAPONS", laser, 1)
        set_value("PLAYER_MOUNTED_WEAPONS", laser, "HAS")
        for slot, card in [(1, "TARGET_LEAD_PIP"), (2, "SHIELD_INCREASE"), (9, "AFTERBURNER")]:
            set_value(ship, f"SLOT_{slot}", card)
            set_value(ship, f"SLOT_{slot}_STATE", "MOUNTED")
            set_value("PLAYER_HARDWARE", card, 1)
            set_value("PLAYER_MOUNTED_HARDWARE", card, "HAS")
        for group, fields in schema.fields.items():
            for key, field in fields.items():
                if field.enum == "GATE_STATE":
                    set_value(group, key, "GATE_OPEN")
                elif field.enum == "GATE_VISIT_STATE":
                    set_value(group, key, "TRUE")

        # 479440 derives JOB_REGION from STATUS_VAR before applying VAR_ACCEPT.
        job = self.jobs[stop]
        contract = job.contract
        set_value(MAIN, "PLAYER_SIDE", contract.side)
        for area, symbol in contract.unlocks:
            set_value(area + "_REGION", symbol + "_COMPLETE", "TRUE")
        set_value(MAIN, "JOB_REGION", job.status_group.removesuffix("_REGION"))
        for group, key, value in job.accept:
            # 48FC40 ignores this stale FRONTI06 row. All real gates are set above.
            if (group, key) == ("FRONTIER_REGION", "GATE_00A_VISITED"):
                continue
            set_value(group, key, value)
        current = values[schema.groups[MAIN]][schema.fields[MAIN]["CURRENT_JOB"].index]
        require(
            current == schema.enums["JOBS"][contract.symbol],
            f"Unexpected CURRENT_JOB for {contract.stem}.JOB",
        )
        if stop not in SCENARIOS:
            set_value(MAIN, "DESTINATION_REGION", region)
            set_value(MAIN, "DESTINATION_SECTOR", number)
        return save_bytes(values)


def load(path):
    with path.open("rb") as stream:
        _, entries = directory(Region(stream, "archive", 0, path.stat().st_size))
        try:
            schema = Schema(cbin(entries["VARS.CFG"]), cbin(entries["DEF_VARS.CFG"]))
            for enum in ("GATE_STATE", "GATE_VISIT_STATE"):
                require(
                    any(v.enum == enum for group in schema.fields.values() for v in group.values()),
                    f"Missing variables for {enum}",
                )
            locations = {}
            jobs = {}
            for stop in BASES:
                # 435D10 resolves the enum to a BAS. Disputed bases share one region.
                game = dict(cbin(entries[stop.base + ".BAS"])["INGAME"])
                spx = game["BASE_QUADRANT"]
                region = game["REGION"]
                require(spx == stop.quadrant + ".SPX", f"Unexpected quadrant for {stop.base}")
                types, _ = sector(entries[spx])
                model = cbin(entries[stop.model + ".DES"])["MAIN"]
                require(
                    ["STARBASE", stop.base] in model and any(["OBJECT_NAME", t] in model for t in types),
                    f"Wrong starbase in {spx}",
                )
                # 46F290 uses the zero-based QUAD_nn label index in the region BIN.
                table = entries[region + ".BIN"]
                magic, start, size = table.fields(0, "4sII")
                require(
                    magic == b"RTXT" and start + size <= table.size and 12 <= size <= 65536,
                    "Invalid quadrant names",
                )
                offset, count = table.fields(start + 4, "II")
                names = table.read(start + 4 + offset, size - 4 - offset).split(b"\0")[:count]
                label = b"QUAD_" + stop.quadrant[-2:].encode("ascii")
                require(len(names) == count and names.count(label) == 1, f"Invalid quadrant for {spx}")
                locations[stop.base] = region, names.index(label)

                for tag in ("UNDOCK_SCENE", "DOCK_SCENE"):
                    (scene,) = [name for key, name, *rest in model if key == tag]
                    require(scene in entries, f"Missing {scene}")

            for stop in (*BASES, STATIONS, GATES, *SCENARIOS):
                contract = (
                    SCENARIOS[PROBE] if stop == STATIONS else SCENARIOS.get(stop, CONTRACTS[stop.base])
                )
                filename = contract.stem + ".JOB"
                region, _ = locations[stop.base]
                rows = cbin(entries[filename])["MAIN"]
                group = region + "_REGION"
                symbol = contract.symbol
                require(
                    ["STATUS_VAR", group, symbol + "_STATUS"] in rows
                    and symbol + "_STATUS" in schema.fields[group]
                    and ["VAR_COMPLETE", group, symbol + "_COMPLETE", "TRUE"] in rows
                    and ["VAR_COMPLETE", MAIN, "CURRENT_JOB", symbol] in rows,
                    f"Invalid completion predicates for {filename}",
                )
                # A save alone cannot add an objective. Verify that this JOB
                # actually selects the SPX we intend to use, including side.
                spx = entries[stop.quadrant + ".SPX"]
                width, count, offset = spx.fields(40, "III")
                name = stop.quadrant + contract.overlay + ".SPX"
                require(width == 44 and count <= 100 and name in entries, f"Missing overlay {name}")
                selectors = [spx.fields(offset + i * width, "16s7i") for i in range(count)]
                require(
                    any(
                        raw.rstrip(b"\0").decode("ascii").upper() == name
                        and args
                        == [
                            schema.groups[MAIN],
                            schema.fields[MAIN]["CURRENT_JOB"].index,
                            schema.enums["JOBS"][symbol],
                            0,
                            -1,
                            0,
                            0,
                        ]
                        for raw, *args in selectors
                    ),
                    f"Wrong job selector for {name}",
                )
                jobs[stop] = Job(
                    contract, group, tuple(tuple(args) for tag, *args in rows if tag == "VAR_ACCEPT")
                )
            for destination, kind in (
                ("GALS01F", "GALSPAN_CARRIER"),
                ("EARTH06A", "SPY_PROBE"),
                ("EARTH08A", "TRAINING_MINE"),
                ("EARTH02", "MIRA_VISTA_SHIPYARD"),
                ("EARTH04", "GANYMEDE_STATION"),
                ("EARTH05", "MEGA_GATE"),
                ("GALS08", "MEGA_GATE"),
                ("FRON01", "ATLANTIC_CASINO_STATION"),
            ):
                require(
                    kind in sector(entries[destination + ".SPX"])[0], f"Missing {kind} in {destination}"
                )
            voice = cbin(entries["ARI2.SCR"])
            require(
                ["SHOW_IMAGE", 1] in voice["EARTH_000"]
                and ["WAV", "ARI2001.WAV"] in voice["EARTH_000"]
                and "ARI2001.WAV" in entries
                and voice["IMAGES"]
                and all(row[1] in entries for row in voice["IMAGES"]),
                "Missing ARI2 speaking portrait or audio",
            )
            tour = Tour(schema, locations, jobs)
            for stop in jobs:
                tour.save(stop)
            return tour
        except (KeyError, TypeError, ValueError, struct.error) as exc:
            raise FormatError(f"Unsupported tour archive ({exc})") from exc


def range_objects():
    """Standalone type-3 records, away from Europa and its departure path.

    Use neutral ungrouped objects (no AI, name or path table references).
    Coordinates are 16.16. EARTH03 has IDs through 920. The three types
    also occur in GALS01F, EARTH06A and EARTH08A respectively.
    """
    targets = (
        (b"GalSpan_Carrier", 1200, 350, 800),
        (b"Spy_Probe", 350, 100, 300),
        (b"Training_Mine", -350, 100, 300),
    )
    types = bytearray()
    objects = bytearray()
    for index, (name, x, y, z) in enumerate(targets):
        types.extend(struct.pack("<32sI", name, 0))
        record = bytearray(164)
        struct.pack_into("<HHI3i", record, 0, 3, 164, index, x << 16, y << 16, z << 16)
        struct.pack_into("<II", record, 32, 950 + index, 4)
        struct.pack_into("<11i", record, 60, 65535, 0, -1, -1, -1, 0, -1, 0, -1, -1, -1)
        objects.extend(record)
    return bytes(types), bytes(objects)


def landing_script(tour, stop):
    """Build a QA SPD v1 sub-sector with one player-undocked trigger.

    455090 -> 454FD0 queries the selected object before fallback navigation.
    40BA98 requires both the local base and 58F488. 450870 resets that bit,
    and 416800 -> 450990 sets it on adding objective type 8 (450A22).
    No SAV field sets it. Use the same action as EARTH06A on success.
    4696A0 evaluates VAR_COMPLETE back in port, copies CURRENT_JOB into
    JOB_COMPLETED and clears CURRENT_JOB. 479940 requires a matching job
    and nonzero STATUS_VAR. Setting completion in the hangar risks clearing
    the launch contract, so write both result fields only after takeoff.
    """
    schema = tour.schema
    job = tour.jobs[stop]
    region, number = tour.locations[stop.base]
    area = schema.enums["REGION_NAMES"][region]

    def result(suffix, value):
        field = schema.fields[job.status_group][job.contract.symbol + suffix]
        variable = schema.groups[job.status_group] << 16 | field.index
        return (1, variable, 0, schema.enums[field.enum][value])

    actions = [
        result("_COMPLETE", "TRUE"),
        result("_STATUS", "SUCCESS"),
        (8, 0, 8, 0),
    ]
    actors = b""
    if stop.base == "EARTH":
        # ARI2 EARTH_000 has SHOW_IMAGE=1, unlike instructor dialogue.
        actors = struct.pack("<16s", b"ARI2.SCR")
        actions.append((2, 0, 0, 0))

    # 435617 reads a 420-byte header. Empty tables point to the next
    # table. Offsets are absolute, including condition and action arrays.
    types, objects = range_objects() if stop == STATIONS else (b"", b"")
    count = len(types) // 36
    actor_start = 420 + len(types)
    trigger = actor_start + len(actors)
    object_start = trigger + 20 + 40 + len(actions) * 16
    end = object_start + len(objects)
    header = bytearray(420)
    struct.pack_into(
        "<I4s11I",
        header,
        0,
        420,
        b"SPD\1",
        36,
        count,
        420,
        count,
        object_start,
        20,
        1,
        trigger,
        44,
        0,
        actor_start,
    )
    struct.pack_into("<32s", header, 52, ("QUAD_" + stop.quadrant[-2:]).encode("ascii"))
    struct.pack_into("<9I", header, 84, 16, len(actors) // 16, actor_start, 16, 0, trigger, 32, 0, trigger)
    struct.pack_into("<I", header, 144, end)
    struct.pack_into("<I", header, 164, count)
    struct.pack_into("<9Ii", header, 236, end, 32, 0, end, area, number, 32, 0, end, -1)
    return (
        bytes(header)
        + types
        + actors
        + struct.pack("<5I", 1, len(actions), 0, trigger + 20, trigger + 60)
        + struct.pack("<10I", 0, 0, 9, 0, 0, 0, 0, 0, 0, 0)
        + b"".join(struct.pack("<4I", *action) for action in actions)
        + objects
    )


def describe(pilots):
    return "\n".join(
        f"{i:02} {stop.pilot:<12} {stop.model:<8} {stop.quadrant}.SPX  {stop.description}"
        for i, stop in pilots.items()
    )


def readme(pilots):
    intro = """Tachyon QA tour - disposable pilots only

Close the game and back up profiles. Never install in Steam or over a pilot
you want to keep. Use a clean disposable copy for each pack. Copy the DAT
and SAV pairs beside space.exe. No space.sav or controls CFG is needed.
"""
    if CARRIER in pilots.values():
        instructions = """Slots 01-03 only. Launch normally WITHOUT /D for retail missions.
QA_CARRIER - launch at Olympus. Target the GalSpan carrier in GALS01F
before taking a gate. Cycle its subsystems and inspect with F3.
QA_PROBE - wait four seconds for the radio, then follow the mission
route to EARTH06A. Inspect SPY_PROBE (SAT2) and the minelayer.
QA_MINES - follow Instructor Training to EARTH08A for TRAINING_MINE.
These routes intentionally keep their outbound objectives.
"""
    else:
        slots = "Replaces all ten slots." if 0 in pilots else "Slots 01-09 only. Slot 00 stays in place."
        instructions = (
            slots
            + """
For immediate landing, also copy all SPX files FROM QA_FLIGHT
directly beside space.exe in the disposable copy. Use a copy without
loose retail PFF members (including SZDD installer files). Keep the PFF,
runtime, drivers, banks and remaster files. Start space.exe /D (uppercase)
from that directory. /D enables loose files first. Never run real pilots
in this setup. Discard the copy after the test.

Choose Play, check the hangar and 999,999 credits. Launch once. Watch LE
through cockpit handoff. On Europa check the ARI2 speaking portrait.
Look for Return to Base, select the home station with F4, press A and
record DO, then check the debrief. If the objective is missing, check /D
and the SPX location. DAT/SAV alone cannot grant docking permission.
The QA sub-sectors mark the job successful after undocking. Restore the
original QA pair before repeating. QA_GATES can explore New Vegas instead.
All defined gates start open and visited.
"""
        )
        if STATIONS in pilots.values():
            instructions += "QA_STATIONS adds a nearby carrier, spy probe and training mine at Europa.\n"
        instructions += "Use the separate scenarios pack for carrier, probe and training mine runs.\n"
    return (intro + "\n" + describe(pilots) + "\n\n" + instructions).encode("ascii")


def files_in(folder, allow_game_dir):
    files = {}
    if folder.exists():
        for path in folder.iterdir():
            key = path.name.casefold()
            if key in files:
                # Only ambiguous targets matter on case-sensitive filesystems.
                files[key] = None
            else:
                files[key] = path
    if "space.exe" in files and not allow_game_dir:
        raise ValueError("Game directory detected. Use --allow-game-dir only for a disposable copy.")
    return files


def target(folder, existing, name):
    path = existing.get(name.casefold(), folder / name)
    if (
        path is None
        or path.is_symlink()
        or (path.exists() and (not path.is_file() or path.stat().st_nlink != 1))
    ):
        raise ValueError(f"Unsafe or ambiguous output file {name}")
    return path


def publish(path, data):
    # Never truncate through a link, even if a target changed after preflight.
    tmp = NamedTemporaryFile(dir=path.parent, delete=False)
    temp = Path(tmp.name)
    try:
        with tmp:
            tmp.write(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def generate(tour, out, mode="isolated", zip_path=None, force=False, allow_game_dir=False):
    pilots = stops(mode)
    existing = files_in(out, allow_game_dir)
    payload = {}
    destinations = {}
    for i, stop in pilots.items():
        dat, sav = f"tachyon{i}.dat", f"player{i:02}.sav"
        record = target(out, existing, dat)
        save = target(out, existing, sav)
        if not force and (record.exists() or save.exists() or f"player{i:02}.cfg" in existing):
            qa = False
            if record.exists() and record.stat().st_size == PILOT.size:
                with record.open("rb") as stream:
                    qa = stream.read(3) == b"QA_"
            if not qa:
                raise ValueError(f"Slot {i:02} is not a QA pilot. Back up before using --force.")
        payload[dat] = PILOT.pack(stop.pilot.encode("ascii"), sav.encode("ascii"))
        payload[sav] = tour.save(stop)
        destinations.update({dat: record, sav: save})
    help_name = "QA_TOUR_README.txt"
    payload[help_name] = readme(pilots)
    destinations[help_name] = target(out, existing, help_name)

    # Keep overrides separate even with --allow-game-dir. Never write over
    # a loose retail mission or follow a pre-existing directory link.
    flight = None
    if mode != "scenarios":
        flight = existing.get("qa_flight", out / "QA_FLIGHT")
        if flight is None or flight.is_symlink() or flight.resolve() != out.resolve() / "QA_FLIGHT":
            raise ValueError("Unsafe QA_FLIGHT directory")
        scripts = files_in(flight, False)
        for stop in pilots.values():
            if stop == GATES:
                continue  # Shares the New Vegas script.
            name = stop.quadrant + tour.jobs[stop].contract.overlay + ".SPX"
            path = target(flight, scripts, name)
            key = "QA_FLIGHT/" + name
            payload[key] = landing_script(tour, stop)
            if path.exists() and path.read_bytes() != payload[key] and not force:
                raise ValueError(f"Conflicting QA script {name}")
            destinations[key] = path

    if zip_path is not None:
        if zip_path.suffix.lower() != ".zip" or ":" in zip_path.name:
            raise ValueError("Specify a .zip output file")
        parent = zip_path.parent
        zip_path = target(parent, files_in(parent, allow_game_dir), zip_path.name)
        if zip_path.exists() and not force:
            raise ValueError("Zip exists. Use --force to replace it.")
        if (
            zip_path.resolve() == out.resolve()
            or (flight is not None and zip_path.resolve() == flight.resolve())
            or zip_path.resolve() in out.resolve().parents
            or any(path.resolve() in zip_path.resolve().parents for path in destinations.values())
        ):
            raise ValueError("Zip conflicts with output directory")

    out.mkdir(parents=True, exist_ok=True)
    if flight is not None:
        flight.mkdir(exist_ok=True)
    for name, path in destinations.items():
        publish(path, payload[name])
    if zip_path is not None:
        buffer = BytesIO()
        with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
            for name, data in payload.items():
                archive.writestr(name, data)
        zip_path.parent.mkdir(parents=True, exist_ok=True)
        publish(zip_path, buffer.getvalue())


def archive_path():
    roots = []
    if "TACHYON_DIR" in os.environ:
        roots.append(Path(os.environ["TACHYON_DIR"]).expanduser())
    elif os.name == "nt":
        roots.append(locate())
    else:
        for steam in (Path.home() / ".steam" / "steam", Path.home() / ".local" / "share" / "Steam"):
            for apps in steam_libraries(steam):
                found = manifest_location(apps)
                if found:
                    roots.append(found[0])
    for root in roots:
        if not root.is_dir():
            continue
        for path in root.iterdir():
            if path.name.lower() == "tachyon.pff" and path.is_file():
                return path
    raise FileNotFoundError("Supply --archive or set TACHYON_DIR to the game directory")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Check the installed schema and launch sectors")
    inspect.add_argument("--archive", type=Path, required=True)
    build = commands.add_parser("generate", help="Create disposable DAT/SAV pairs")
    build.add_argument("--archive", type=Path, help="Local PFF (defaults to TACHYON_DIR or Steam)")
    build.add_argument("--out", type=Path, required=True)
    build.add_argument("--mode", choices=("isolated", "coexist", "scenarios"), default="isolated")
    build.add_argument("--zip", type=Path)
    build.add_argument("--force", action="store_true", help="Replace occupied slots and zip")
    build.add_argument(
        "--allow-game-dir", action="store_true", help="Allow output beside a disposable space.exe"
    )
    args = parser.parse_args(argv)
    try:
        tour = load(args.archive or archive_path())
        if args.command == "inspect":
            print("STARBASES", tour.schema.enums["STARBASES"])
            print(MAIN, "group", tour.schema.groups[MAIN])
            for key, field in tour.schema.fields[MAIN].items():
                print(f"  {field.index:2} {key} {field.enum or 'integer'}")
            print(describe(stops("isolated")))
        else:
            generate(tour, args.out, args.mode, args.zip, args.force, args.allow_game_dir)
            print(describe(stops(args.mode)))
            if args.mode != "scenarios":
                print("Landing requires QA_FLIGHT scripts and /D. See QA_TOUR_README.txt.")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
