"""Check the object review tables offline, optionally against the installed base PFF."""

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

from tachyon.archive import Region, directory, label, package, sector
from tools.glide.registry import GROUPS as STUDY_GROUPS, REGISTRY
from tools.studio.library import ROOT


DOCUMENT = ROOT / "docs/npc-structure-triage.md"
PILOTS = "Pilot hull or variant"
# Register group -> expected labels, epic, allowed registry categories.
GROUPS = {
    PILOTS: (13, ("E06", "E07", "E08"), ("flyable",)),
    "Small ships and drones": (50, ("E09",), ("craft",)),
    "Large hulls and transports": (28, ("E09",), ("craft",)),
    "Structures and gates": (67, ("E10",), ("structure",)),
    "Space scenery and debris": (29, ("E11",), ("scenery",)),
    "Props, pickups and other": (52, ("E11",), ("prop", "ordnance", "pickup")),
}
# Deployed mine packages have no individual sector labels.
UNASSIGNED = {
    # Runtime packages without one corresponding sector comparison.
    *STUDY_GROUPS["debris"],
    "asteroid_field_a", "asteroid_field_b", "asteroid_field_e", "asteroid_field_f",
    "asteroid_field_h", "asteroid_field_i", "asteroid_field_n", "asteroid_belt_cluster",
    "asteroid_crystal_7", "asteroid_crystal_8", "asteroid_mover",
    "bora_miner", "galspan_miner", "space_torpedo", "starbase_tower",
    "inertial_mine", "power_mine", "remote_mine", "shield_mine",
    "sistine_barge", "independent_piranha",
}
POOLS = {
    "Roid pool": ["ROID" + suffix for suffix in "ABCDEFHIJ"],
    "Cargo pool": ["SPCARGO" + str(i) for i in range(1, 9)],
    "-": [],
}


@dataclass(frozen=True)
class Row:
    group: str
    name: str
    sample: str
    reach: str
    entities: int
    review: str
    study: str
    des: str
    ocf: str
    pak: str
    check: str

    def resources(self):
        for ext, cell in (("DES", self.des), ("OCF", self.ocf), ("PAK", self.pak)):
            for stem in POOLS.get(cell, cell.split(", ")):
                parts = None
                if ext == "PAK" and cell not in POOLS:
                    match = re.fullmatch(r"(\w+)\((\d+|\?)\)", stem)
                    if not match:
                        raise ValueError(f"{self.name}: invalid PAK {stem}")
                    stem, parts = match.groups()
                yield f"{stem}.{ext}", parts


def read_rows(path=DOCUMENT):
    group = None
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### "):
            group = line[4:]
        elif line.startswith("| `"):
            name, sample, reach, entities, *fields = line.strip("|").strip().split(" | ")
            yield Row(group, name.strip("`"), sample, reach, int(entities), *fields)


def register(name):
    with (ROOT / "plan" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def check_studies():
    if len(REGISTRY) != 146:
        raise ValueError("Expected 146 registered studies")
    for key in REGISTRY:
        folder = ROOT / "assets/studies" / key / "r01"
        for level in ("near", "far"):
            with (folder / f"{level}.glb").open("rb") as stream:
                if stream.read(4) != b"glTF":
                    raise ValueError(f"{key}: invalid {level} GLB")
        with (folder / "review.png").open("rb") as stream:
            header = stream.read(24)
            if not header.startswith(b"\x89PNG\r\n\x1a\n") or header[16:] != struct.pack(">II", 3840, 2160):
                raise ValueError(f"{key}: expected 4K review frame")


def validate(rows):
    rows = list(rows)
    objects = register("objects.csv")
    expected = {obj["type"]: obj for obj in objects}
    if len(expected) != len(objects):
        raise ValueError("Duplicate register label")
    counts = Counter(row.name for row in rows)
    duplicates = sorted(k for k, n in counts.items() if n > 1)
    if duplicates or counts.keys() != expected.keys():
        raise ValueError(f"Duplicates {duplicates}, missing {sorted(expected.keys() - counts.keys())}, "
                         f"extra {sorted(counts.keys() - expected.keys())}")
    if Counter(row.group for row in rows) != {k: v[0] for k, v in GROUPS.items()}:
        raise ValueError("Epic group counts differ")

    fleet = register("fleet.csv")
    pilots = {ship["name"].upper(): ship for ship in fleet}
    resources = {r["name"] for r in register("resources.csv")}
    if len(fleet) != 11 or len(pilots) != 11:
        raise ValueError("Expected eleven unique flyables")
    for row in rows:
        obj = expected[row.name]
        _, epics, categories = GROUPS[row.group]
        if obj["group"] != row.group or obj["epic"] not in epics:
            raise ValueError(f"{row.name}: wrong group or epic")
        n, mp = int(obj["files"]), int(obj["bw_dm_files"])
        reach = "MP" if n == mp else "mixed" if mp else "other"
        if row.reach != reach or row.entities < n or row.sample + ".SPX" not in resources:
            raise ValueError(f"{row.name}: invalid sector evidence")
        if row.review not in {"Design", "Compare", "Retain"} or not row.check:
            raise ValueError(f"{row.name}: invalid review")
        if row.review == "Retain":
            if row.study != "-":
                raise ValueError(f"{row.name}: unexpected target")
        elif REGISTRY.get(row.study) not in categories:
            raise ValueError(f"{row.name}: invalid study {row.study}")
        if row.group == PILOTS:
            ship = pilots[row.name.split("_")[-1]]
            if ship["revision"] != row.study + "-r01" or ship["epic"] != obj["epic"]:
                raise ValueError(f"{row.name}: fleet revision or epic differs")
        for key, _ in row.resources():
            if key not in resources:
                raise ValueError(f"{row.name}: unknown resource {key}")
    if REGISTRY.keys() - {row.study for row in rows} != UNASSIGNED:
        raise ValueError("Unassigned study list differs")
    check_studies()


def placements(entry):
    """Walk the variable-width entity records in a build 19321 SPX."""
    types, count = sector(entry)
    type_count, start, _, offset = entry.fields(12, "4I")
    labels = [label(entry.read(start + i * 36, 32)) for i in range(type_count)]
    hits = Counter()
    for _ in range(count):
        kind, width, index = entry.fields(offset, "HHI")
        if width < 8:
            raise ValueError(f"{entry.name}: short entity record")
        entry.require(offset, width)
        offset += width
        if kind == 0 and index == 0xFFFFFFFF:
            continue
        if index >= len(labels):
            raise ValueError(f"{entry.name}: invalid type index")
        hits[labels[index]] += 1
    if hits.keys() != types:
        raise ValueError(f"{entry.name}: entity and type sets differ")
    return hits


def check_ship_def(entry, rows):
    """Only SHIP.DEF's literal multiplayer names establish these DES links."""
    definitions = {}
    for line in entry.read(0, entry.size).decode("ascii").splitlines():
        if line.startswith("SHIP="):
            filename, name, _ = line[5:].split(",", 2)
            definitions[name] = filename.upper()
    expected = {row.name: row.des + ".DES" for row in rows if row.group == PILOTS
                and row.name.startswith(("GALSPAN_", "BORA_"))}
    expected.update(MAKO="WASPF.DES", DEMO_AGT_WASP="WASPF.DES")
    if definitions != expected:
        raise ValueError("SHIP.DEF associations differ")


STATION_LINKS = {
    "CHAMPION_SHIPYARD", "RETRIBUTION_SHIPYARD", "INDEPENDENT_SHIPYARD",
    "GANYMEDE_STATION", "MIRA_VISTA_SHIPYARD", "ATLANTIC_CASINO_STATION",
}


def check_station_link(row, definition, assembly):
    """Check object identity before accepting even a shared module as evidence."""
    main = dict(definition["MAIN"])
    if main["OBJECT_NAME"][0].upper() != row.name or main["DESC_TYPE"] != ["STARBASE"]:
        raise ValueError(f"{row.name}: station definition differs")
    if main["OCF_FILE"][0].upper() != row.ocf + ".OCF":
        raise ValueError(f"{row.name}: station assembly differs")
    modules = {values[1].upper() for _, values in assembly["PAKS"]}
    for key, _ in row.resources():
        if key.endswith(".PAK") and key not in modules:
            raise ValueError(f"{row.name}: assembly does not list {key}")


def verify_archive(path, rows):
    from tools.studio.ocf_probe import config

    baseline = json.loads((ROOT / "data/baseline.json").read_text(encoding="utf-8"))
    with path.open("rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        if digest.hexdigest() != baseline["archive"]["sha256"]:
            raise ValueError("Archive differs from build 19321 baseline")
        _, entries = directory(Region(stream, path.name, 0, stream.tell()))
        check_ship_def(entries["SHIP.DEF"], rows)
        hits = Counter()
        files = defaultdict(set)
        for key, entry in entries.items():
            if key.endswith(".SPX"):
                counts = placements(entry)
                hits.update(counts)
                for name in counts:
                    files[name].add(key[:-4])
            elif key.endswith((".DES", ".OCF")):
                magic, first, second = entry.fields(0, "4sII")
                if magic != b"CBIN" or first + second != entry.size:
                    raise ValueError(f"{key}: invalid CBIN header")

        objects = {obj["type"]: obj for obj in register("objects.csv")}
        if hits != Counter({row.name: row.entities for row in rows}):
            raise ValueError("Entity counts differ")
        for row in rows:
            obj = objects[row.name]
            if row.name in STATION_LINKS:
                check_station_link(row, config(entries[row.des + ".DES"]), config(entries[row.ocf + ".OCF"]))
            sectors = files[row.name]
            mp = sum(s.startswith(("BW", "DM")) for s in sectors)
            if (row.sample not in sectors or len(sectors) != int(obj["files"])
                    or mp != int(obj["bw_dm_files"])):
                raise ValueError(f"{row.name}: sector references differ")
            for key, parts in row.resources():
                entry = entries[key]
                if parts:
                    stats, _ = package(entry, detail=True)
                    actual = str(stats["detail"][0]["parts"]) if "detail" in stats else "?"
                    if actual != parts:
                        raise ValueError(f"{key}: part count differs")

        for a, b in (("BTURRET", "PTURRET"), ("ITURRET", "XTURRET"), ("IUMBIL", "XUMBIL"),
                     ("BJOINT45", "PJOINT45"), ("ROCK01", "ROIDK"), ("POWRMINE", "REMMINE")):
            left, right = entries[a + ".PAK"], entries[b + ".PAK"]
            if left.read(0, left.size) != right.read(0, right.size):
                raise ValueError(f"{a} and {b} differ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Optional local build 19321 PFF")
    args = parser.parse_args()
    rows = list(read_rows())
    validate(rows)
    if args.archive:
        verify_archive(args.archive, rows)
        print("Base archive evidence checked")
    print(f"{len(rows)} unique labels, {len(REGISTRY)} studies checked")
    for group in GROUPS:
        print(group, sum(row.group == group for row in rows))


if __name__ == "__main__":
    main()
