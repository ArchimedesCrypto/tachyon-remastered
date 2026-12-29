"""Local tools for isolated Tachyon flight checks. No host display or input access."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from tools.glide.plates import STUDIES
from .session import Desktop, SHAPES
from . import cadence, pilots
from .optics import calibrate
from .markers import PLATES, stage_plate
from .survey import survey
from .compare import compare, compare_six


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, prog="python -m tools.lab")
    parser.add_argument("--session", default="control", help="Name of this disposable desktop")
    actions = parser.add_subparsers(dest="action", required=True)
    start = actions.add_parser("start", help="Create an offline desktop with a fresh profile")
    start.add_argument("--game", type=Path)
    start.add_argument("--gpu", action="store_true", help="Use the optional Wine 11 WSL D3D12 image")
    start.add_argument(
        "--viewer", action="store_true", help="Use the optional local interactive image with audio"
    )
    start.add_argument(
        "--study", choices=sorted(STUDIES), help="Stage original visual studies for Glide"
    )
    start.add_argument(
        "--survey", action="store_true", help="Allow single-frame material summaries in Glide"
    )
    start.add_argument(
        "--mako-trace", action="store_true", help="Log bounded Mako fit records for offline replay"
    )
    start.add_argument("--shape", choices=SHAPES, help="Opt into the enamel placement test")
    start.add_argument("--station-studies", action="store_true", help="Stage the three shared station kits")
    render = start.add_mutually_exclusive_group()
    render.add_argument("--software", action="store_true", help="Request the built-in software renderer")
    render.add_argument("--glide", action="store_true", help="Use the locally built OpenGLide driver")
    start.add_argument(
        "--uhd", action="store_true", help="Center the 4:3 Glide view on a 3840 x 2160 screen"
    )
    start.add_argument("--widescreen", action="store_true", help="Enable wide rooms and cockpits with --glide --uhd")
    start.add_argument("--resolution", type=int, choices=[0, 1, 2], default=0)
    launch = actions.add_parser("launch", help="Start space.exe in this desktop")
    launch.add_argument(
        "--formats", action="store_true", help="Count Direct3D draw formats in the Wine control"
    )
    actions.add_parser("checkpoint", help="Save the isolated pilot slots locally after a clean quit")
    actions.add_parser("history", help="List locally retained pilot checkpoints for this desktop")
    restore = actions.add_parser(
        "restore", help="Restore a checkpoint to an empty desktop before first launch"
    )
    restore.add_argument("--from-session", help="Use a different local checkpoint history")
    restore.add_argument("--number", type=int, help="Choose a checkpoint number instead of the latest")
    restart = actions.add_parser(
        "relaunch", help="After a normal quit, reopen the same temporary pilot desktop"
    )
    for command in (launch, restart):
        command.add_argument(
            "--station-trace", action="store_true", help="Log station decisions for this Glide flight only"
        )
    for command in (start, restart):
        for study in ("kite", "sable"):
            command.add_argument(
                f"--{study}-revision",
                metavar="TOKEN",
                help=f"Load this checked {study} revision for this lab only (or bundled)",
            )
    refresh = restart.add_mutually_exclusive_group()
    refresh.add_argument(
        "--refresh-driver",
        action="store_true",
        help="Update only the lab's existing OpenGLide driver before restarting",
    )
    refresh.add_argument(
        "--refresh-art",
        action="store_true",
        help="Install the current Kite study and driver before reopening a temporary pilot",
    )
    marker = actions.add_parser("plate", help="Stage one original PCX marker before launch")
    marker.add_argument("slot", choices=sorted(PLATES))
    artwork = actions.add_parser("art", help="Request or inspect the reversible visual study")
    artwork.add_argument("state", choices=("on", "off", "status"))
    front = actions.add_parser("foreground", help="Choose the near hull in a verified two-ship survey")
    front.add_argument("state", choices=("original", "study", "status"))
    review = actions.add_parser("pair", help="Save a private side-by-side review of a paused view")
    review.add_argument("title", help="New short lowercase label for this comparison")
    check = actions.add_parser(
        "compare", help="Count pixel differences for one pair of private captures"
    )
    check.add_argument("study", choices=sorted(STUDIES))
    check.add_argument("before")
    check.add_argument("after")
    series = actions.add_parser("consistency", help="Measure stable pixels from a private six-frame set")
    series.add_argument("label", help="Prefix for -a to -f, with art off, off, on, on, off, on")
    actions.add_parser("info", help="Display windows, graphics module events and test save sizes")
    actions.add_parser("stop", help="Close this disposable desktop and discard its test progress")
    shot = actions.add_parser("snap", help="Save a private PNG of the isolated virtual display")
    shot.add_argument("title")
    sample = actions.add_parser(
        "survey", help="Save a private one-frame table of aggregate material use"
    )
    sample.add_argument("title")
    timing = actions.add_parser("timing", help="Measure live Glide draw intervals on a survey desktop")
    timing.add_argument("title")
    timing.add_argument("--frames", type=int, default=240, help="Number of intervals (30 to 3600)")
    optics = actions.add_parser(
        "calibrate", help="Estimate the 640 x 480 projection from private surveys"
    )
    optics.add_argument("reports", type=Path, nargs="+")
    for command in ("move", "click"):
        command_parser = actions.add_parser(command, help=f"Send a mouse {command} inside this lab only")
        command_parser.add_argument("x", type=int)
        command_parser.add_argument("y", type=int)
    look = actions.add_parser("look", help="Move the centered flight mouse inside the test desktop")
    look.add_argument("dx", type=int)
    look.add_argument("dy", type=int)
    look.add_argument("--steps", type=int, default=1)
    key = actions.add_parser("key", help="Send one key inside this lab only")
    key.add_argument("key")
    key.add_argument("--hold", type=int, default=120, help="Time held in milliseconds (10-3000)")
    args = parser.parse_args(argv)
    try:
        if args.action == "consistency":
            print(json.dumps(compare_six(args.session, args.label)))
            return 0
        if args.action == "calibrate":
            result = calibrate(args.reports)
            print(
                f"{result.count} of {len(args.reports)} views used. Estimated focal length {result.focal:.2f} px."
            )
            for pair, focal, length, error in zip(
                ("01", "02", "12"), result.individual, result.lengths, result.deviation
            ):
                print(
                    f"Pair {pair}  {focal:.2f} px  mean distance {length:.4f}  maximum deviation {error:.2%}"
                )
            return 0
        if args.action == "compare":
            changed, other = compare(args.session, args.before, args.after, args.study)
            print(f"Changed pixels inside study: {changed:,}. Outside: {other:,}.")
            return 0 if changed and not other else 1
        if args.action == "history":
            history = pilots.entries(pilots.session_name(args.session))
            for path in history:
                print(f"{int(path.name[:8])}   {path.name}   {path.stat().st_size:,} bytes")
            if not history:
                print("No checkpoints for this desktop.")
            return 0
        desk = Desktop(args.session)
        if args.action == "start":
            desk.start(
                args.game,
                not args.software,
                args.resolution,
                glide=args.glide,
                uhd=args.uhd,
                widescreen=args.widescreen,
                survey=args.survey,
                mako_trace=args.mako_trace,
                station_studies=args.station_studies,
                study=args.study,
                shape=args.shape,
                kite_revision=args.kite_revision,
                sable_revision=args.sable_revision,
                viewer=args.viewer,
                gpu=args.gpu,
            )
            return 0
        desk.connect()
        if args.action == "launch":
            desk.launch(formats=args.formats, station_trace=args.station_trace)
        elif args.action == "checkpoint":
            path = pilots.checkpoint(desk)
            print(f"Retained {path.name}" if path else "No occupied pilot slot to save.")
        elif args.action == "restore":
            path = pilots.restore(desk, args.from_session, args.number)
            if path is None:
                raise ValueError("No previous pilot checkpoint for this name")
            print(f"Restored {path.name} to the empty desktop.")
        elif args.action == "relaunch":
            desk.launch(
                resume=True,
                station_trace=args.station_trace,
                refresh_driver=args.refresh_driver,
                refresh_art=args.refresh_art,
                kite_revision=args.kite_revision,
                sable_revision=args.sable_revision,
            )
        elif args.action == "plate":
            stage_plate(desk, args.slot)
        elif args.action == "pair":
            from .review import pair

            print(pair(desk, args.title))
        elif args.action == "foreground":
            print(desk.foreground(args.state))
        elif args.action == "art":
            print(desk.artwork(args.state))
        elif args.action == "info":
            print(desk.run("xwininfo", "-root", "-tree").strip())
            print(
                desk.run(
                    "sh",
                    "-c",
                    r"""if test -f /tmp/flight.log; then
                grep -Ei '(loaded|unloaded) .*(space\.exe|hw_d3d|hw_3dfx|d3dim|ddraw|d3dimm|glide2x|opengl32)\b|ChangeDisplaySettings' /tmp/flight.log | tail -20
                grep -E '^(Formats|Module):' /tmp/flight.log | tail -5
            fi
            if test -f OpenGLid.log; then
                grep -E '^(ColorBits|DepthBits|Renderer:|Version:)' OpenGLid.log | tail -4
                grep -E '^(Scene|Model):' OpenGLid.log | tail -5
                grep -E '^Drive: twin emitters active' OpenGLid.log | tail -3
                grep -E '^Drive: frame=' OpenGLid.log | tail -3
                grep -E '^Fallback:' OpenGLid.log | tail -1
                grep -E '^Support:' OpenGLid.log | tail -1
                grep -E '^Depth:' OpenGLid.log | tail -1
                grep -E '^Placement:' OpenGLid.log | tail -1
            fi
            find . -maxdepth 1 -iname '*.sav' -printf 'Private test save (%s bytes)\n'""",
                ).strip()
            )
        elif args.action == "stop":
            desk.stop()
        elif args.action == "snap":
            print(desk.screenshot(args.title))
        elif args.action == "survey":
            path, groups = survey(desk, args.title)
            print(f"{groups} material groups in {path}")
        elif args.action == "timing":
            path, summary = cadence.capture(desk, args.title, args.frames)
            print(json.dumps(summary, sort_keys=True))
            print(path)
        elif args.action in {"click", "move"}:
            desk.mouse(args.x, args.y, args.action == "click")
        elif args.action == "look":
            desk.look(args.dx, args.dy, args.steps)
        elif args.action == "key":
            desk.key(args.key, args.hold)
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Lab failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
