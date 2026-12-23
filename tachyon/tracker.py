"""Check the Markdown epic list and the CSV registers against one another."""

import csv
from dataclasses import dataclass, field
import json
from pathlib import Path
import re

from .inventory import Inventory, OBSERVED

ROOT = Path(__file__).resolve().parents[1]
FINAL = {"approved", "shared", "preserved", "unused"}
WORK = {"candidate", "mapped", "review", "blocked"} | FINAL
COLUMNS = {
    "objects": "type group epic files bw_dm_files examples status asset evidence",
    "resources": "name location epic status asset evidence",
    "fleet": "id name checkpoint epic exterior cockpit flight revision evidence",
    "coverage": "scope epic status evidence",
}


@dataclass
class Epic:
    title: str
    hours: int
    needs: list[str]
    tasks: dict[str, bool] = field(default_factory=dict)

    @property
    def complete(self):
        return bool(self.tasks) and all(self.tasks.values())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse_epics(text: str) -> dict[str, Epic]:
    epics = {}
    current = None
    for line in text.splitlines():
        if line.startswith("| [E"):
            match = re.fullmatch(r"\| \[(E\d\d)\]\(#(e\d\d)\) \| (.*?) \| ([\d,]+) \| (.+?) \|", line)
            require(match, f"Invalid epic row: {line}")
            key, anchor, title, hours, parents = match.groups()
            require(key not in epics and anchor == key.lower(), f"Bad or duplicate epic {key}")
            require(f'<a id="{anchor}"></a>' in text, f"Missing link target for {key}")
            needs = [] if parents == "—" else parents.split(", ")
            epics[key] = Epic(title, int(hours.replace(",", "")), needs)
        elif line.startswith("## "):
            current = line[3:6] if re.match(r"## E\d\d\. ", line) else None
        elif line.startswith("- ["):
            item = re.fullmatch(r"- \[([ xX])\] ((E\d\d)\.\d+) .+", line)
            require(item, f"Invalid task: {line}")
            done, task, key = item.groups()
            require(key in epics and key == current, f"Misplaced task {task}")
            require(task not in epics[key].tasks, f"Duplicate task {task}")
            epics[key].tasks[task] = done.lower() == "x"

    require(epics, "No epic table")
    resolved = set()

    def visit(key, stack):
        require(key in epics, f"Unknown prerequisite {key}")
        require(key not in stack, f"Circular prerequisite at {key}")
        if key in resolved:
            return
        epic = epics[key]
        require(epic.tasks and epic.hours > 0, f"No tasks or budget for {key}")
        for parent in epic.needs:
            visit(parent, stack | {key})
            require(not epic.complete or epics[parent].complete, f"{key} was closed before {parent}")
        resolved.add(key)

    for key in epics:
        visit(key, set())
    return epics


def register(path: Path) -> dict[str, dict]:
    columns = COLUMNS[path.stem].split()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == columns, f"{path.name}: check the header")
        rows = {}
        for number, row in enumerate(reader, 2):
            require(
                None not in row and None not in row.values(), f"{path.name}:{number} bad column count"
            )
            key = row[columns[0]]
            require(key and key not in rows, f"{path.name}:{number} empty or duplicate ID {key!r}")
            rows[key] = row
    require(rows, f"{path.name} is empty")
    return rows


def allocations(path: Path, epics: dict[str, Epic]) -> dict[int, list[int]]:
    """Group epic slices back into lean, working and high totals by Hours sheet row."""
    totals = {}
    budgets = {key: 0 for key in epics}
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        require(
            reader.fieldnames == "epic hours_row scope lean plan high".split(),
            "Invalid allocation header",
        )
        for number, row in enumerate(reader, 2):
            require(None not in row and all(row.values()), f"Invalid allocation line {number}")
            key, source = row["epic"], int(row["hours_row"])
            require(key in epics, f"Unknown allocation owner {key}")
            require((key, source) not in seen, f"Duplicate {key} allocation for Hours row {source}")
            seen.add((key, source))
            costs = [int(row[field]) for field in ("lean", "plan", "high")]
            require(0 < costs[0] <= costs[1] <= costs[2], f"Invalid scenarios for {key}")
            budgets[key] += costs[1]
            hours = totals.setdefault(source, [0, 0, 0])
            for i, cost in enumerate(costs):
                hours[i] += cost
    require(set(totals) == set(range(5, 22)), "Expected all 17 work items from Hours")
    for key, epic in epics.items():
        require(budgets[key] == epic.hours, f"{key} allocation differs from the epic budget")
    return totals


def check_plan(root=ROOT):
    folder = root / "plan"
    epics = parse_epics((folder / "epics.md").read_text(encoding="utf-8"))
    allocations(folder / "allocations.csv", epics)
    baseline = json.loads((root / "data/baseline.json").read_text(encoding="utf-8"))
    tables = {key: register(folder / f"{key}.csv") for key in COLUMNS}
    for name, table in tables.items():
        for key, row in table.items():
            owner = row["epic"]
            require(owner in epics, f"{key}: unknown epic {owner}")
            closed = epics[owner].complete
            if name == "fleet":
                states = {row[x] for x in ("exterior", "cockpit", "flight")}
                require(
                    states <= {"pending", "research", "building", "review", "approved", "blocked"},
                    f"{key}: unknown flight roster state",
                )
                if "approved" in states:
                    require(row["revision"] and row["evidence"], f"{key}: missing revision or evidence")
                require(not closed or states == {"approved"}, f"{key}: approval incomplete")
            elif name == "coverage":
                require(
                    row["status"] in {"pending", "passed", "failed", "blocked"},
                    f"{key}: unknown test state",
                )
                require(row["status"] == "pending" or row["evidence"], f"{key}: missing test evidence")
                require(not closed or row["status"] == "passed", f"{key}: incomplete test")
            else:
                status = row["status"]
                require(status in WORK, f"{key}: unknown status {status}")
                if status in FINAL:
                    require(row["evidence"], f"{key}: missing evidence")
                if status in {"approved", "shared", "mapped", "review"}:
                    require(row["asset"], f"{key}: missing asset ID")
                if epics["E16"].complete:
                    require(status in FINAL, f"E16: unreviewed {key}")

    fleet = list(tables["fleet"])
    require(
        len(fleet) == 11 and fleet[:2] == ["ship.orion", "ship.mako"],
        "Expected the opening Orion, post-exile Mako and nine other craft",
    )
    sectors = baseline["sectors"]
    objects = tables["objects"]
    require(len(objects) == sectors["type_names"], "Object register size differs from baseline")
    require(
        sum(int(r["files"]) for r in objects.values()) == sectors["file_type_pairs"],
        "Sector reference totals differ from baseline",
    )
    for key, row in objects.items():
        require(0 <= int(row["bw_dm_files"]) <= int(row["files"]), f"{key}: bad file counts")
    expected = {k: v for k, v in baseline["archive"]["by_extension"].items() if k in OBSERVED}
    expected.update(BIK=int(bool(baseline["loose_movie"])), SBF=len(baseline["banks"]))
    actual = {}
    for name, row in tables["resources"].items():
        ext = name.rsplit(".", 1)[-1]
        actual[ext] = actual.get(ext, 0) + 1
        require(row["location"] in {"both", "base", "loose"}, f"{name}: unknown location")
    require(actual == expected, "Resource counts differ from the baseline")
    return epics, tables, baseline


def check_installation(inventory: Inventory, tables, baseline):
    summary = inventory.summary
    changes = [
        key for key in sorted(summary.keys() | baseline.keys()) if summary.get(key) != baseline.get(key)
    ]
    require(
        not changes,
        f"Different installation or inventory data in {', '.join(changes)}. Review scan --json.",
    )
    objects = tables["objects"]
    require(
        inventory.references.keys() == objects.keys(), "Sector labels differ from the object register"
    )
    for name, refs in inventory.references.items():
        row = objects[name]
        examples = {ex + ".SPX" for ex in row["examples"].split(", ") if ex}
        require(
            examples <= set(refs) and len(refs) == int(row["files"]),
            f"{name}: sector references changed",
        )
        require(
            sum(x.startswith(("BW", "DM")) for x in refs) == int(row["bw_dm_files"]),
            f"{name}: multiplayer prefix counts changed",
        )
    resources = tables["resources"]
    require(resources.keys() == inventory.catalog.keys(), "Resource names differ from the register")
    for key, item in inventory.catalog.items():
        location = "base"
        if "loose_bytes" in item:
            location = "both" if "base_bytes" in item else "loose"
        require(resources[key]["location"] == location, f"{key}: file location changed")


def progress(epics, tables):
    for key, epic in epics.items():
        blocked = [p for p in epic.needs if not epics[p].complete]
        done = sum(epic.tasks.values())
        state = "done" if epic.complete else "active" if done else "waiting" if blocked else "ready"
        suffix = f"  (needs {', '.join(blocked)})" if blocked else ""
        yield f"{key}  {state:7} {done}/{len(epic.tasks)}  {epic.title}{suffix}"
    yield f"{len(epics)} epics, {sum(e.hours for e in epics.values()):,} planned person-hours"
    yield (
        f"{len(tables['objects']):,} object labels | {len(tables['resources']):,} resources | "
        f"{len(tables['fleet'])} flyable ships | {len(tables['coverage'])} test cases"
    )


def find(tables, term):
    """Search literal text in the four registers, or filter by an exact epic ID."""
    term = term.strip().casefold()
    require(term, "Enter a name or epic ID")
    by_epic = bool(re.fullmatch(r"e\d\d", term))
    for table in ("fleet", "objects", "coverage", "resources"):
        for key, row in tables[table].items():
            if by_epic:
                if row["epic"].casefold() != term:
                    continue
            elif not any(term in value.casefold() for value in row.values()):
                continue
            if table == "fleet":
                info = f"{row['checkpoint']} | hull {row['exterior']}, cockpit {row['cockpit']}, flight {row['flight']}"
            elif table == "objects":
                info = f"{row['files']} sector files | {row['status']}"
            elif table == "resources":
                info = f"{row['location']} | {row['status']}"
            else:
                info = row["status"]
            asset = f" | {row['asset']}" if row.get("asset") else ""
            yield f"{row['epic']}  {table:9}  {key} | {info}{asset}"
