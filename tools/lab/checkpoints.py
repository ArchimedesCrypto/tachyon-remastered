"""Read-only E16 pilot comparisons and campaign inventory checks."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import re

from tachyon.archive import Region, directory, label, sector
from .pilots import LIMIT, NAMES

ROOT = Path(__file__).resolve().parents[2]


def profile(folder: Path) -> dict[str, bytes]:
    """Read only lab pilot files after game exit. Keep bytes in memory."""
    files = {}
    for path in folder.iterdir():
        name = path.name.lower()
        if name not in NAMES:
            if name.endswith((".sav", ".dat")):
                raise ValueError(f"unknown pilot file: {name}")
            continue
        if name in files or path.is_symlink() or not path.is_file():
            raise ValueError(f"ambiguous or unsafe pilot file: {name}")
        with path.open("rb") as stream:
            data = stream.read(LIMIT + 1)
        if not data or len(data) > LIMIT:
            raise ValueError(f"invalid pilot file size: {name}")
        files[name] = data
    if not files:
        raise ValueError("no lab pilot files")
    return files


def snapshot(files):
    return {name: {"bytes": len(data), "sha256": sha256(data).hexdigest()}
            for name, data in files.items()}


def compare(before, after):
    """Compare exact bytes, including trailing data. Never report contents."""
    changes = {}
    for name in sorted(before.keys() | after.keys()):
        if name not in before:
            changes[name] = "added"
        elif name not in after:
            changes[name] = "removed"
        elif before[name] != after[name]:
            a, b = before[name], after[name]
            offset = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            changes[name] = {"first_difference": offset, "before": len(a), "after": len(b)}
    return changes


def table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify_archive(path, baseline, rows):
    """Only interpret the measured build's RTXT and SPX layouts."""
    with path.open("rb") as stream:
        digest = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        if digest.hexdigest() != baseline["sha256"]:
            raise ValueError("archive differs from baseline")
        _, entries = directory(Region(stream, path.name, 0, stream.tell()))
        if {k[:-4] for k in entries if k.endswith(".JOB")} != rows.keys():
            raise ValueError("archive JOB set differs")
        # RTXT has 16-byte offset records followed by values and a key table.
        text = entries["JOBS.BIN"]
        magic, start, size, count = text.fields(0, "4sIII")
        if magic != b"RTXT":
            raise ValueError("missing JOBS text table")
        keys = text.read(start, size).split(b"\0")
        first = keys.index(b"JOB_ACCEPT")
        values = text.read(16 + 16 * count, start - 16 - 16 * count)
        for key, row in rows.items():
            job = entries[key + ".JOB"]
            magic, first_size, second_size = job.fields(0, "4sII")
            if magic != b"CBIN" or first_size + second_size != job.size:
                raise ValueError(f"{key}: invalid CBIN")
            index = keys.index(f"JOB_{key}".encode()) - first
            offset, = text.fields(16 + index * 16, "I")
            title = values[offset:].split(b"\0", 1)[0].strip()
            if title.decode("cp1252") != row[1]:
                raise ValueError(f"{key}: title differs")
            for pair in row[4].split():
                spx, bdf = pair.split("/")
                entry = entries[spx + ".SPX"]
                sector(entry)
                if label(entry.read(120, 16)) != bdf + ".BDF":
                    raise ValueError(f"{key}: backdrop differs")


def reconcile(root=ROOT, archive=None):
    baseline = json.loads((root / "data/baseline.json").read_text(encoding="utf8"))["archive"]
    resources = [r["name"] for r in table(root / "plan/resources.csv")]
    counts = Counter(name.rsplit(".", 1)[-1] for name in resources)
    for ext in ("JOB", "SEN", "SPX", "BDF", "PCX"):
        if counts[ext] != baseline["by_extension"][ext]:
            raise ValueError(f"{ext} count differs from baseline")
    names = set(resources)
    fleet = table(root / "plan/fleet.csv")
    docs = root / "docs"
    guide = (docs / "campaign-checkpoints.md").read_text(encoding="utf8")
    if len({r["id"] for r in fleet}) != 11 or len(fleet) != 11:
        raise ValueError("expected eleven distinct fleet IDs")
    matrix = guide.partition("## Disposable-profile matrix")[2].partition("## E16.2")[0]
    checkpoints = {row.split("|")[1].strip(): row for row in matrix.splitlines()
                   if row.startswith("| ")}
    if not {"S", "X", "H", "F", "B", "G", "I", "A", "BE", "GE"} <= checkpoints.keys():
        raise ValueError("missing campaign checkpoint")
    for ship in fleet:
        name = ship["name"]
        route = ship["checkpoint"]
        point = {"Bora": "B", "GalSpan": "G"}.get(route)
        if route.startswith("Sol opening"):
            point = "S"
        elif route.startswith("After exile"):
            point = "X"
        if ship["id"] != "ship." + name.lower() or name not in checkpoints.get(point, ""):
            raise ValueError(f"fleet mismatch: {name}")
    if [r["name"] for r in fleet[:2]] != ["Orion", "Mako"]:
        raise ValueError("opening and exile hulls differ")

    def inventory(file):
        return set(re.findall(r"\b[A-Z0-9_]+\b", (docs / file).read_text(encoding="utf8")))

    art = inventory("portraits-news-inventory.md")
    scenes = inventory("cinematics-inventory.md")
    skies = (docs / "skybox-inventory.md").read_text(encoding="utf8")
    rows = {}
    for line in guide.partition("## JOB ledger\n")[2].splitlines():
        if not line.startswith("| ") or line.startswith(("| ID ", "| ---")):
            continue
        row = [cell.strip() for cell in line.strip("|").split("|")]
        if len(row) != 7 or not all(row) or row[0] in rows or row[-1] not in ("open", "slot"):
            raise ValueError(f"invalid or duplicate row: {line}")
        key, _, _, pictures, locations, clips, _ = row
        rows[key] = row
        for field, ext, register in ((pictures, "PCX", art), (clips, "SEN", scenes)):
            if field != "-":
                for stem in field.split():
                    if stem + "." + ext not in names or stem not in register:
                        raise ValueError(f"{key}: unknown {ext} {stem}")
        for pair in locations.split():
            spx, bdf = pair.split("/")
            if (spx + ".SPX" not in names or bdf + ".BDF" not in names
                    or not re.search(rf"\b{bdf}\.BDF\x60 \| [^|\n]*\b{spx}\b", skies)):
                raise ValueError(f"{key}: unknown sector/backdrop {pair}")
    if rows.keys() != {name[:-4] for name in names if name.endswith(".JOB")}:
        raise ValueError("ledger differs from JOB register")
    shared = guide.partition("## Shared scene probes")[2].partition("## Disposable-profile")[0]
    covered = set(shared.split())
    for row in rows.values():
        covered.update(row[5].split())
    missing = {name[:-4] for name in names if name.endswith(".SEN")} - covered
    if missing:
        raise ValueError(f"missing SEN probes: {sorted(missing)}")
    routes = Counter(row[2] for row in rows.values())
    story = {"NEUTRA00": "BC01", "NEUTRA02": "GC01", "DISPUT02": "BC10", "DISPUT05": "GC10"}
    if routes["Pass"] != 18 or routes["Arena"] != 10 or any(
        rows[key][2] != code or routes[code] != 1 for key, code in story.items()
    ):
        raise ValueError("incomplete route coverage")
    if archive is not None:
        verify_archive(archive, baseline, rows)
    return {"jobs": len(rows), "fleet": len(fleet), "passes": routes["Pass"], "scenes": counts["SEN"],
            "arena": routes["Arena"], "archive_checked": archive is not None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("audit").add_argument("--archive", type=Path)
    commands.add_parser("snapshot").add_argument("folder", type=Path)
    diff = commands.add_parser("compare")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "audit":
            result = reconcile(archive=args.archive)
        elif args.action == "snapshot":
            result = snapshot(profile(args.folder))
        else:
            result = compare(profile(args.before), profile(args.after))
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(args.action == "compare" and bool(result))


if __name__ == "__main__":
    raise SystemExit(main())
