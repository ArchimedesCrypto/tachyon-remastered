"""Build a standalone x86 proxy with MSVC. No installation or game access."""

import argparse
import hashlib
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(HERE.parents[1]))

from tools.probe import compiler_environment


def exports():
    rows = re.findall(r"^\s*(netsock_\w+) @(\d+)$", (HERE / "netsock.def").read_text(), re.M)
    if [int(n) for _, n in rows] != list(range(1, 31)) or len(set(dict(rows))) != 30:
        raise ValueError("Expected 30 unique Netsock exports in ordinal order")
    return {int(n): name for name, n in rows}


def validate(path, env):
    data = path.read_bytes()
    pe = struct.unpack_from("<I", data, 60)[0]
    if (data[:2] != b"MZ" or data[pe:pe + 6] != b"PE\0\0\x4c\x01"
            or not struct.unpack_from("<H", data, pe + 22)[0] & 0x2000
            or data[pe + 24:pe + 26] != b"\x0b\x01"):
        raise ValueError("Expected a PE32 x86 DLL")
    dump = shutil.which("dumpbin", path=env["PATH"])
    report = subprocess.check_output([dump, "/nologo", "/exports", path], env=env,
                                     text=True, errors="replace")
    rows = re.findall(r"^[ \t]*(\d+)[ \t]+\w+[ \t]+([0-9A-Fa-f]{8})[ \t]+(\w+)", report, re.M)
    table = {int(n): name for n, rva, name in rows if int(rva, 16)}
    if len(rows) != 30 or table != exports() or not re.search(r"\b30 number of functions", report):
        raise ValueError("Unexpected Netsock exports or ordinals")
    return table


def build(directory, env=None):
    env = env or compiler_environment()
    compiler = shutil.which("cl", path=env["PATH"])
    if not compiler:
        raise FileNotFoundError("MSVC x86 compiler required")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / "Netsock.dll"
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for name in ("netsock_proxy.cpp", "netsock.def"):
            shutil.copyfile(HERE / name, stage / name)
        # Generate the jump table and its lookup names from a single manifest.
        (stage / "exports.inc").write_text(
            "".join(f"FORWARD({name}, {ordinal - 1})\n" for ordinal, name in exports().items()),
            encoding="ascii",
        )
        subprocess.run([
            compiler, "/nologo", "/LD", "/Fe:Netsock.dll", "/MT", "/O2", "/W4", "/Brepro", "netsock_proxy.cpp",
            "/link", "/DEF:netsock.def", "/MACHINE:X86", "/Brepro", "ws2_32.lib",
        ], cwd=stage, env=env, check=True, timeout=120)
        validate(stage / target.name, env)
        shutil.copyfile(stage / target.name, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("work/multiplayer"))
    dll = build(parser.parse_args().out)
    print(f"{dll.name} x86, 30 exports, SHA-256 {hashlib.sha256(dll.read_bytes()).hexdigest()}")
