"""Build disposable pilots from the local build 19321 archive. No save input needed.

Use --archive with the installed PFF on Windows or Proton. Generate into an
empty staging directory, then copy only the desired pairs with the game closed.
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
STATIONS = Stop("QA_STATIONS", "EARTH", "SBASE_E", "EARTH03", "Europa / station run", "GALSPAN_PEGASUS")
GATES = Stop(
    "QA_GATES", "FRONTIER", "SBASE_F", "FRON01", "New Vegas / Relay and Mega Gates", "GALSPAN_PEGASUS"
)

# JOB file, expected JOBS symbol and minimal campaign flags for an eligible offer.
# The Pegasus pilots use the same contracts as their home bases.
CONTRACTS = {
    "EARTH": ("EARTH00.JOB", "MISSION_6", ()),
    "NEUTRAL": ("NEUTRA13.JOB", "I01", ()),
    "GALSPAN": ("GALSPA07.JOB", "R54", (("NEUTRAL_REGION", "GC01_COMPLETE"),)),
    "BORA": ("BORA07.JOB", "R50", (("NEUTRAL_REGION", "BC01_COMPLETE"),)),
    "FRONTIER": ("FRONTI24.JOB", "R52", (("NEUTRAL_REGION", "GC02_COMPLETE"),)),
    "MYSTERY": ("MYSTER08.JOB", "R60", (("BORA_REGION", "BC04_COMPLETE"),)),
    "BDISPUTE": (
        "DISPUT10.JOB",
        "R64",
        (("BORA_REGION", "BC06_COMPLETE"), ("MYSTERY_REGION", "BC07_COMPLETE")),
    ),
    "GDISPUTE": ("DISPUT08.JOB", "R55", (("GALSPAN_REGION", "GC041_COMPLETE"),)),
}


def stops(mode):
    if mode == "isolated":
        return dict(enumerate((*BASES, STATIONS, GATES)))
    if mode == "coexist":
        return dict(enumerate((*BASES, GATES), 1))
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
    status_group: str
    accept: tuple[tuple[str, str, str | int], ...]


@dataclass
class Tour:
    schema: Schema
    locations: dict[str, tuple[str, int]]
    jobs: dict[str, Job]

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
        }.items():
            set_value(MAIN, key, value)
        set_value("EARTH_REGION", "LOAD_INTRO", "FALSE")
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
        filename, expected, prerequisites = CONTRACTS[stop.base]
        job = self.jobs[stop.base]
        for group, key in prerequisites:
            set_value(group, key, "TRUE")
        set_value(MAIN, "JOB_REGION", job.status_group.removesuffix("_REGION"))
        for group, key, value in job.accept:
            set_value(group, key, value)
        current = values[schema.groups[MAIN]][schema.fields[MAIN]["CURRENT_JOB"].index]
        require(current == schema.enums["JOBS"][expected], f"Unexpected CURRENT_JOB for {filename}")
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

                filename, _, _ = CONTRACTS[stop.base]
                rows = cbin(entries[filename])["MAIN"]
                status = [row for row in rows if row[0] == "STATUS_VAR"]
                require(len(status) == 1, f"Expected one STATUS_VAR for {filename}")
                _, status_group, status_key = status[0]
                require(
                    status_group == region + "_REGION" and status_key in schema.fields[status_group],
                    f"Invalid STATUS_VAR for {filename}",
                )
                jobs[stop.base] = Job(
                    status_group, tuple(tuple(args) for tag, *args in rows if tag == "VAR_ACCEPT")
                )
            for destination, kind in (
                ("EARTH02", "MIRA_VISTA_SHIPYARD"),
                ("EARTH04", "GANYMEDE_STATION"),
                ("EARTH05", "MEGA_GATE"),
                ("GALS08", "MEGA_GATE"),
                ("FRON01", "ATLANTIC_CASINO_STATION"),
            ):
                require(
                    kind in sector(entries[destination + ".SPX"])[0], f"Missing {kind} in {destination}"
                )
            tour = Tour(schema, locations, jobs)
            for stop in stops("isolated").values():
                tour.save(stop)
            return tour
        except (KeyError, TypeError, ValueError, struct.error) as exc:
            raise FormatError(f"Unsupported tour archive ({exc})") from exc


def describe(pilots):
    return "\n".join(
        f"{i:02} {stop.pilot:<12} {stop.model:<8} {stop.quadrant}.SPX  {stop.description}"
        for i, stop in pilots.items()
    )


def readme(pilots):
    mode = (
        "Replaces all ten slots. Use a fresh copy."
        if 0 in pilots
        else "Uses slots 01-09 only. Slot 00 stays in place."
    )
    return f"""Tachyon QA tour - disposable pilots

Quit the game and back up your profiles. {mode}
Extract the DAT and SAV pairs beside space.exe in a disposable game copy.
On Proton, check for differently cased filenames before copying. Never merge
over a pilot you want to keep. No space.sav or controls CFG is needed.
The game can rewrite profiles and settings when it runs.

{describe(pilots)}

From Europa jump once to Mira Vista (EARTH02) or Ganymede (EARTH04).
Continue to the Neptune gate (EARTH05). Start the gate tour at New Vegas
in FRON01, near Atlantic Casino. Try the regional Relay and Mega Gates.
All defined gates start open and visited. Mission scripts may change them.

Each pilot starts with a local contract accepted. Choose Play, check the
hangar and 999,999 credits, then launch. Before taking a gate, switch to F2,
target the local starbase and press A for autopilot landing. Check the
contract again after landing.
In flight press Numpad 7, enter im a cheater and press Enter. Repeat with
say ahh for gates. Other cheats to try are ragtag, boom stick and quickening.
""".encode("ascii")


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

    if zip_path is not None:
        if zip_path.suffix.lower() != ".zip" or ":" in zip_path.name:
            raise ValueError("Specify a .zip output file")
        parent = zip_path.parent
        zip_path = target(parent, files_in(parent, allow_game_dir), zip_path.name)
        if zip_path.exists() and not force:
            raise ValueError("Zip exists. Use --force to replace it.")
        if (
            zip_path.resolve() == out.resolve()
            or zip_path.resolve() in out.resolve().parents
            or any(path.resolve() in zip_path.resolve().parents for path in destinations.values())
        ):
            raise ValueError("Zip conflicts with output directory")

    out.mkdir(parents=True, exist_ok=True)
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
    build.add_argument("--mode", choices=("isolated", "coexist"), default="isolated")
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
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
