"""Build the x86 Ibrowse proxy without requiring a retail installation."""

import argparse
import hashlib
from pathlib import Path
import re
import shutil
from struct import unpack_from
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
if __name__ == "__main__" and not __package__:
    sys.path.insert(0, str(HERE.parents[1]))

from tools.probe import compiler_environment

DEFINITION = HERE / "ibrowse.def"


def exports(path):
    """Read the PE32 export directory, rejecting holes and unnamed exports."""
    data = Path(path).read_bytes()

    def read(fmt, offset):
        return unpack_from("<" + fmt, data, offset)

    pe, = read("I", 60)
    signature, machine, sections, size, magic = read("4sHH12xH2xH", pe)
    if data[:2] != b"MZ" or (signature, machine, magic) != (b"PE\0\0", 0x14C, 0x10B):
        raise ValueError("Expected an x86 PE32 image")
    if not read("H", pe + 22)[0] & 0x2000:
        raise ValueError("Expected a DLL")
    table = [read("III", pe + 24 + size + i * 40 + 12) for i in range(sections)]

    def offset(rva):
        for start, length, raw in table:
            if start <= rva < start + length:
                return raw + rva - start
        raise ValueError("Unmapped PE address")

    directory, = read("I", pe + 24 + 96)
    base, count, names, addresses, strings, indices = read("6I", offset(directory) + 16)
    if (base, count, names) != (1, 29, 29) or not all(read("29I", offset(addresses))):
        raise ValueError("Expected 29 named exports at ordinals 1..29")
    result = {}
    for index, address in zip(read("29H", offset(indices)), read("29I", offset(strings))):
        start = offset(address)
        result[base + index] = data[start:data.index(b"\0", start)].decode("ascii")
    return result


def validate(path):
    expected = {
        int(number): name for name, number in
        re.findall(r"(ibrowse_\w+)\s+@(\d+)", DEFINITION.read_text(encoding="ascii"))
    }
    actual = exports(path)
    if set(expected) != set(range(1, 30)) or actual != expected:
        raise ValueError("Ibrowse ABI mismatch")
    return actual


def build(directory, env=None):
    env = env or compiler_environment()
    compiler = shutil.which("cl", path=env["PATH"])
    if not compiler:
        raise FileNotFoundError("Install MSVC x86 and the Windows SDK")
    target = Path(directory).resolve() / "Ibrowse.dll"
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        subprocess.run([
            compiler, "/nologo", "/std:c++17", "/O2", "/MT", "/LD", "/Brepro",
            str(HERE / "ibrowse_proxy.cpp"), "/Fe:Ibrowse.dll", "/link",
            "/MACHINE:X86", "/Brepro", "/DEF:" + str(DEFINITION),
        ], cwd=work, env=env, check=True, timeout=120)
        dll = Path(work) / target.name
        validate(dll)
        shutil.copyfile(dll, target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE.parents[1] / "build/multiplayer")
    dll = build(parser.parse_args().out)
    print(f"{dll.name} x86, 29 exports, SHA-256 {hashlib.sha256(dll.read_bytes()).hexdigest()}")
