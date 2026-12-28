"""Host or join Tachyon multiplayer. With no arguments, open the companion."""

import argparse
from configparser import Error as ConfigError
from pathlib import Path
import sys
import time

from . import app


def port(value):
    number = int(value)
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError("expected port 1..65535")
    return number


def parser():
    root = argparse.ArgumentParser(prog="python -m tools.multiplayer", description=__doc__)
    root.add_argument("--headless", action="store_true", help="print help without opening Tk")
    commands = root.add_subparsers(dest="command")
    host = commands.add_parser("host", help="create a room or host over direct IP")
    host.add_argument("--name", default="Tachyon")
    host.add_argument("--mode", choices=("basewars", "arena"), default="basewars")
    host.add_argument("--max-players", type=int, choices=range(2, 33), metavar="2..32", default=16)
    host.add_argument("--direct", action="store_true", help="host without signaling")
    host.add_argument("--upnp", action="store_true", help="request a router port mapping")
    host.add_argument("--public", action="store_true", help="list the room on NovaWorld")
    join = commands.add_parser("join", help="join by room code")
    join.add_argument("room_code")
    direct = commands.add_parser("direct", help="connect without signaling")
    direct.add_argument("endpoint", metavar="HOST:PORT")
    server = commands.add_parser("server", help="run signaling and UDP relay")
    server.add_argument("--host", default="0.0.0.0")
    server.add_argument("--port", type=port, default=8766)
    server.add_argument("--relay-port", type=port, default=8767)
    status = commands.add_parser("status", help="show local setup and saved mode")
    for sub in (host, join):
        sub.add_argument("--signaling", default=app.SIGNALING)
    for sub in (host, join, direct, status):
        sub.add_argument("--game-dir", type=Path)
    return root


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    try:
        if not args.command:
            if args.headless:
                cli.print_help()
            else:
                app.run_gui()
            return 0
        if args.command == "server":
            app.run_server(args.host, args.port, args.relay_port)
            return 0
        controller = app.MultiplayerController(args.game_dir)
        if args.command == "status":
            if not controller.game_dir:
                raise ValueError("Choose the game folder with --game-dir or TACHYON_DIR")
            print(controller.game_dir)
            print("Saved mode:", app.read_config(controller.game_dir)["mode"])
            print(controller.diagnostics())
            return 0
        try:
            if args.command == "host":
                controller.host(args.name, args.mode, args.max_players, args.signaling,
                                direct=args.direct, upnp=args.upnp, public=args.public)
            elif args.command == "join":
                controller.join(args.room_code, args.signaling)
            else:
                controller.direct(args.endpoint)
            if controller.room_code and not controller.bridge:
                raise RuntimeError(controller.status())
            if controller.room_code:
                print("Room code:", controller.room_code)
            print("Keep this window open while playing. Ctrl+C to stop.")
            previous = None
            while True:
                current = controller.status()
                if current != previous:
                    print(current, flush=True)
                    previous = current
                time.sleep(0.5)
        finally:
            controller.close()
    except KeyboardInterrupt:
        return 0
    except (OSError, RuntimeError, ValueError, ConfigError) as exc:
        print(f"Multiplayer: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
