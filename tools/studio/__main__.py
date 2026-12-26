"""Build, check, select and render local study revisions."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from . import framing
from .contract import check, png_size
from .library import BUNDLED, ROOT, audited, blender, build, select, selection, specification, stamp


def show(spec, token, folder, stats):
    print(f"{spec['label']} {spec['revision']} / {token}")
    for key, row in stats.items():
        print(
            f"  {key:<5} {row['triangles']:>7,} triangles  {row['batches']} batches  {len(row['textures'])} maps"
        )
    print(folder)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, prog="python -m tools.studio")
    actions = parser.add_subparsers(dest="action", required=True)
    from tools.glide.briefings import PICTURES

    records = {spec[0]: (slot, spec) for slot, spec in PICTURES.items()}
    cards = actions.add_parser(
        "briefings", help="Render editable station illustrations in a fresh folder"
    )
    cards.add_argument("names", nargs="+", choices=(*records, "all"))
    cards.add_argument("--blender", type=Path)
    cards.add_argument("--samples", type=int, choices=(8, 16, 32, 64, 128, 192, 256), default=64)
    cards.add_argument("--device", choices=("CPU", "CUDA", "OPTIX"), default="CPU")
    room = actions.add_parser("room", help="Build an editable station set and a Cycles plate")
    room.add_argument(
        "name",
        choices=(
            "alpha",
            "europa",
            "galspan",
            "bora",
            "vegas",
            "bora_dispatch",
            "galspan_dispatch",
            "quarantine",
        ),
    )
    room.add_argument("--blender", type=Path)
    room.add_argument("--device", choices=("CPU", "CUDA", "OPTIX"), default="CPU")
    room.add_argument("--aspect", choices=framing.SPANS, default="4:3")
    room.add_argument("--width", type=int, choices=(960, 1280, 1920, 2880, 3840))
    room.add_argument("--samples", type=int, choices=(8, 16, 32, 64, 96, 128, 192, 256), default=192)
    surfaces = actions.add_parser(
        "finishes", help="Rebuild a flight-study paint set from scratch in Blender"
    )
    surfaces.add_argument("revision", choices=("r01", "r02"))
    surfaces.add_argument("--blender", type=Path)
    for operation, help_text in [
        ("check", "Check the two bundled GLBs"),
        ("coverage", "Measure screen detail in verified GLBs (requires NumPy)"),
        ("build", "Create a new validated candidate without changing the selected revision"),
        ("current", "Show the selected local revision or a working fallback"),
        ("select", "Choose a checked local revision for review"),
        ("render", "Render a fresh PNG of a verified exported model"),
    ]:
        sub = actions.add_parser(operation, help=help_text)
        sub.add_argument(
            "study", help="Name of an art specification, e.g. kite, relay, bora_carrier or galspan_carrier"
        )
        if operation == "coverage":
            sub.add_argument("--token", default=BUNDLED, help="A checked revision or bundled")
            sub.add_argument("--display", type=int, choices=(480, 1080, 1440, 2160), default=2160)
            sub.add_argument("--json", action="store_true", help="Include all views and export hashes")
        if operation == "select":
            sub.add_argument("token", help="Revision printed by build, or bundled")
        if operation in ("build", "render"):
            sub.add_argument("--blender", type=Path)
        if operation == "build":
            sub.add_argument(
                "--repeat",
                action="append",
                metavar="FINISH=RATE",
                default=[],
                help="Tiles per metre for a procedural finish. May be repeated.",
            )
            sub.add_argument(
                "--source",
                type=Path,
                help="Manually revised .blend. The default rebuilds the original recipe.",
            )
        if operation == "render":
            sub.add_argument("--token", help="Override selection for this render only")
            sub.add_argument(
                "--view",
                choices=(
                    "front",
                    "broadside",
                    "low",
                    "bow",
                    "quarter",
                    "top",
                    "side",
                    "belly",
                    "rear",
                    "chase",
                    "relay",
                    "loadout",
                    "catalog",
                ),
            )
            sub.add_argument(
                "--width", type=int, choices=(960, 1280, 1920, 3840), help="Landscape review size"
            )
            sub.add_argument("--samples", type=int, choices=(8, 16, 32, 48, 64, 128), default=32)
            sub.add_argument("--level", choices=("near", "far"), default="near")
            sub.add_argument("--device", choices=("CPU", "CUDA", "OPTIX"), default="CPU")
    args = parser.parse_args(argv)
    try:
        if args.action == "briefings":
            from tools.glide.rgb import encode

            names = tuple(records) if args.names == ["all"] else args.names
            check("all" not in names and len(set(names)) == len(names), "Choose unique names or all")
            out = ROOT / ".local" / "studio" / "briefings" / stamp()
            out.mkdir(exist_ok=False, parents=True)
            for name in names:
                slot, spec = records[name]
                dest = out / (name + ".png")
                blender(
                    "briefing.py",
                    [name, dest, spec[1], spec[2], args.samples, args.device],
                    dest.with_suffix(".log"),
                    path=args.blender,
                    timeout=3600,
                )
                check(dest.with_suffix(".blend").is_file(), "Missing editable scene for " + name)
                encode(b"ART1", slot, spec, dest)
                print(dest, flush=True)
            return 0
        if args.action == "room":
            width, height = framing.dimensions(args.width, args.aspect)
            out = ROOT / ".local" / "studio" / "station" / args.name / stamp()
            out.mkdir(parents=True, exist_ok=False)
            dest = out / (args.name + ".png")
            blender(
                "stage.py",
                [dest, width, args.samples, args.device, args.name, "--aspect", args.aspect],
                out / "render.log",
                path=args.blender,
                timeout=4600,
            )
            check(dest.with_suffix(".blend").is_file(), "Missing editable room")
            check(
                png_size(dest.read_bytes(), 4096) == (width, height),
                "Unexpected room plate size",
            )
            print(dest)
            return 0
        if args.action == "finishes":
            from tools.glide.plates import FINISHES

            out = ROOT / ".local" / "studio" / "surfaces" / args.revision / stamp()
            out.mkdir(parents=True, exist_ok=False)
            old = args.revision == "r01"
            blender("surfaces.py" if old else "enamel.py", [out], out / "render.log", path=args.blender)
            names = ("ceramic", "lagoon", "copper") if old else FINISHES
            for name in names:
                check(
                    png_size((out / (name + ".png")).read_bytes(), 1024) == FINISHES[name],
                    name + " size changed",
                )
            print(out)
            return 0
        spec = specification(args.study)
        if args.action == "check":
            show(spec, BUNDLED, *audited(spec, BUNDLED))
        elif args.action == "coverage":
            try:
                from .coverage import describe, study
            except ModuleNotFoundError as exc:
                if exc.name != "numpy":
                    raise
                raise ValueError("Texture coverage requires NumPy in this Python environment") from exc
            result = study(spec, args.token, args.display)
            print(
                json.dumps(result, indent=2, allow_nan=False)
                if args.json
                else "\n".join(describe(result))
            )
        elif args.action == "current":
            show(spec, *selection(spec))
        elif args.action == "select":
            print(select(spec, args.token))
        elif args.action == "build":
            show(spec, *build(spec, source=args.source, path=args.blender, repeats=args.repeat))
        elif args.action == "render":
            if args.token:
                token = args.token
                directory, _ = audited(spec, token)
            else:
                token, directory, _ = selection(spec)
            view = args.view or ("relay" if spec["type"] == "navigation-study" else "front")
            if view in ("loadout", "catalog") and args.width:
                parser.error("The study fixes the dimensions of its interface plates")
            width, height = (
                spec.get("loadout_px", (780, 1195))
                if view == "loadout"
                else (args.width or 1920, (args.width or 1920) * 9 // 16)
            )
            if view == "catalog":
                width, height = 490, 375
            out = ROOT / ".local" / "studio" / "renders" / spec["id"] / token / stamp()
            out.mkdir(parents=True, exist_ok=False)
            dest = out / (view + "-" + args.level + ".png")
            blender(
                "picture.py",
                [
                    directory / (args.level + ".glb"),
                    dest,
                    view,
                    width,
                    args.samples,
                    args.device,
                    height,
                ],
                out / "render.log",
                path=args.blender,
                timeout=3600,
            )
            check(
                png_size(dest.read_bytes(), 4096) == (width, height),
                "unexpected render size",
            )
            print(dest)
        return 0
    except (OSError, ValueError, KeyError, TypeError, ImportError, subprocess.SubprocessError) as exc:
        print(f"Studio failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
