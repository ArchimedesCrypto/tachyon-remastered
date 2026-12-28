"""Build both ABI-checked multiplayer proxies into a flat package directory."""

import argparse
from pathlib import Path

from tools.probe import compiler_environment
from . import build_ibrowse, build_netsock


def stage(directory):
    directory = Path(directory)
    if (directory / "TACHYON.PFF").exists():
        raise ValueError("Stage in a package directory outside the game")
    env = compiler_environment()
    # Each builder checks the x86 DLL and named ordinals before copying.
    return build_netsock.build(directory, env), build_ibrowse.build(directory, env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    netsock, ibrowse = stage(parser.parse_args().directory)
    print(f"{netsock.name} x86 30/30 exports, {ibrowse.name} x86 29/29 exports")


if __name__ == "__main__":
    main()
