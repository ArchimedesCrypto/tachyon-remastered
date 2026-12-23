"""Play the installed game in a local, offline lab with removable visual studies."""

import argparse
from pathlib import Path
import subprocess
import sys

from tools.lab.session import Desktop, UHD, call, require
from .viewer import sdl, view


def open_desktop(name, *, game=None, uhd=False, original=None, refresh=False, refresh_art=False):
    desk = Desktop(name)
    exists = call(
        [*desk.docker, "ps", "--all", "--filter", f"name=^/{desk.name}$", "--format", "{{.Names}}"]
    ).strip()
    if not exists:
        require(not (refresh or refresh_art), "A refresh needs an existing pilot desktop")
        desk.start(game, glide=True, uhd=uhd, viewer=True, study="enamel", shape="kite")
        state = "new"
    else:
        require(exists == desk.name, "Unexpected desktop selection")
        require(game is None, "An existing desktop already has its read-only game files")
        desk.connect()
        require(desk.viewer, "Choose a different session name. This desktop lacks the viewer.")
        resolution = desk.run("xdotool", "getdisplaygeometry").strip()
        require(resolution in {"640 480", "3840 2160"}, "Unsupported desktop size")
        scaled = resolution == " ".join(map(str, UHD))
        require(not uhd or scaled, "Use a new session name for 2160p")
        uhd = scaled
        state = desk.run(
            "sh",
            "-ec",
            """
            test -f LabShape.kite && test -f LabArt.enabled || { echo 'Start a Kite study' >&2; exit 1; }
            test ! -d /tmp/flight-view || { echo 'A viewer is already attached' >&2; exit 1; }
            if test -d /tmp/flight-active; then echo active
            elif test -d /tmp/flight-started; then echo idle
            else echo new; fi
        """,
        ).strip()
    require(state in {"idle", "active", "new"}, "Unknown pilot state")
    require(
        not (refresh or refresh_art) or state == "idle", "Quit from the title screen before a refresh"
    )
    if original is not None:
        desk.artwork("off" if original else "on")
    if state != "active":
        desk.launch(resume=state == "idle", refresh_driver=refresh, refresh_art=refresh_art)
    else:
        desk.check_glide()
    return desk, uhd


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tools.play", description=__doc__)
    parser.add_argument("--session", default="play", help="Temporary desktop to start or resume")
    parser.add_argument("--game", type=Path, help="Installed game folder on first start")
    parser.add_argument(
        "--uhd", action="store_true", help="Use a 2880 × 2160 view on a 3840 × 2160 desktop"
    )
    upgrade = parser.add_mutually_exclusive_group()
    upgrade.add_argument(
        "--refresh-driver", action="store_true", help="Use the current lab driver on a clean restart"
    )
    upgrade.add_argument(
        "--refresh-art",
        action="store_true",
        help="Update the Kite artwork and driver on a clean restart",
    )
    parser.add_argument("--volume", type=int, default=35, help="Viewer volume from 0 (silent) to 100")
    start = parser.add_mutually_exclusive_group()
    start.add_argument(
        "--original", dest="original", action="store_true", help="Disable the visual study"
    )
    start.add_argument("--kite", dest="original", action="store_false", help="Enable the visual study")
    parser.set_defaults(original=None)
    parser.add_argument(
        "--probe",
        type=int,
        default=0,
        metavar="SECONDS",
        help="Test playback with virtual SDL devices for 1 to 60 seconds",
    )
    args = parser.parse_args(argv)
    try:
        require(0 <= args.volume <= 100, "Volume must be between 0 and 100")
        require(0 <= args.probe <= 60, "Invalid playback check duration")
        sdl()
        desk, uhd = open_desktop(
            args.session,
            game=args.game,
            uhd=args.uhd,
            original=args.original,
            refresh=args.refresh_driver,
            refresh_art=args.refresh_art,
        )
        print("Ctrl+M switches flight steering. Ctrl+R toggles art. Ctrl+Enter switches window size.")
        print(f"Pilot is temporary in {desk.name}. Closing the viewer leaves the desktop running.")
        view(desk, uhd, args.volume, probe=args.probe)
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f"Flight viewer failed ({exc})", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
