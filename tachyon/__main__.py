"""Local commands. No network, external packages or game writes."""

import argparse
import json
from pathlib import Path
import sys

from .inventory import locate, scan
from .tracker import check_installation, check_plan, find, progress


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tachyon", description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("status", help="Check the plan and show unblocked epics without the game")
    lookup = actions.add_parser("find", help="Search the local registers by name or epic ID")
    lookup.add_argument("term", help="For example Orion, E06, or HYPER_GATE")
    inspect = actions.add_parser(
        "scan", help="Measure archive and binary metadata without launching the game"
    )
    inspect.add_argument(
        "--game", type=Path, help="Game directory (default TACHYON_DIR or Steam discovery)"
    )
    inspect.add_argument(
        "--check", action="store_true", help="Verify the tracked baseline and both registers"
    )
    output = inspect.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="Print comparable measurements")
    output.add_argument(
        "--catalog", action="store_true", help="Print all local resource metadata and sector links"
    )
    options = parser.parse_args(argv)
    try:
        if options.action in {"status", "find"}:
            epics, tables, _ = check_plan()
            if options.action == "status":
                print(*progress(epics, tables), sep="\n")
            else:
                rows = list(find(tables, options.term))
                if not rows:
                    print("No matching records.", file=sys.stderr)
                    return 1
                print(*rows, sep="\n")
            return 0

        result = scan(locate(options.game))
        if options.check:
            _, tables, baseline = check_plan()
            check_installation(result, tables, baseline)
        summary = result.summary
        if options.json:
            print(json.dumps(summary, indent=2, sort_keys=True))
        elif options.catalog:
            print(
                json.dumps(
                    {"resources": result.catalog, "sectors": result.references}, indent=2, sort_keys=True
                )
            )
        else:
            archive = summary["archive"]
            print(
                f"Steam build {summary['steam_build'] or 'unknown'} | {archive['entries']:,} archive entries"
            )
            print(
                f"{len(result.catalog):,} tracked resources | {len(result.references)} sector type names"
            )
            hull = summary["orion_candidates"].get("ORION.PAK", {})
            for index, level in enumerate(hull.get("detail", [])):
                print(
                    f"Orion LOD {index}: {level['parts']} parts, {level['triangles']} triangles, "
                    f"{level['hardpoints']} hardpoint records"
                )
            if options.check:
                print("PASS: baseline, resource locations and sector references match.")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
