"""Prepare or check the local Glide renderer. This never installs software in the game directory."""

import argparse
from subprocess import SubprocessError
import sys
from tarfile import TarError

from .build import DRIVER, build, digest, load_build, promote, steam


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m tools.glide", description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    compile_cmd = actions.add_parser("build", help="Compile from verified local sources with x86 MSVC")
    compile_cmd.add_argument(
        "--fetch", action="store_true", help="Allow download of missing pinned sources"
    )
    compile_cmd.add_argument("--steam", action="store_true", help="Stage the complete local Steam package")
    actions.add_parser("check", help="Verify local files against the selected build record")
    actions.add_parser("promote", help="Pin the verified build for the interactive viewer")
    args = parser.parse_args(argv)
    try:
        if args.action == "build":
            print("Local build", build(args.fetch))
            if args.steam:
                print("Steam package", steam())
        if args.action == "promote":
            print("Playback build", promote())
        print(
            "Verified x86 OpenGLide SHA-256",
            digest(load_build(playback=args.action == "promote")[DRIVER]),
        )
        return 0
    except (OSError, ValueError, RuntimeError, TarError, SubprocessError) as exc:
        print(f"Glide failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
