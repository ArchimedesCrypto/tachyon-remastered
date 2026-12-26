"""Exercise pure renderer math on a synthetic fixture, without any game or graphics context."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tools.probe import compiler_environment


HERE = Path(__file__).resolve().parent
INCLUDE = HERE.parent / "tools" / "glide"


def compile_fixture(source, output):
    if os.name == "nt":
        try:
            env = compiler_environment()
        except FileNotFoundError as exc:
            raise unittest.SkipTest(str(exc)) from exc
        compiler = shutil.which("cl.exe", path=env["PATH"])
        flags = ["/nologo", "/W4", "/EHsc", "/std:c++17", f"/I{INCLUDE}", f"/Fe{output}"]
    else:
        env = os.environ.copy()
        compiler = shutil.which("c++")
        flags = ["-Wall", "-Wextra", "-std=c++17", "-I", str(INCLUDE), "-o", str(output)]
    if not compiler:
        raise unittest.SkipTest("No C++ compiler")
    result = subprocess.run(
        [compiler, *flags, str(source)], cwd=output.parent, env=env, capture_output=True, timeout=60
    )
    if result.returncode:
        raise AssertionError((result.stdout + result.stderr).decode(errors="replace"))


class RendererTests(unittest.TestCase):
    def test_full_cabin_motion_and_flight_instruments(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / ("flight.exe" if os.name == "nt" else "flight")
            compile_fixture(HERE / "renderer" / "flight.cpp", exe)
            subprocess.run([str(exe)], check=True, timeout=10, cwd=work)

    def test_headquarters_wall_signatures(self):
        # Independent of the synthetic fixture, which feeds the tables back
        # into Frame. These identify the six zero-padded ARGB1555 uploads.
        source = (INCLUDE / "deck.h").read_text("utf8")
        for room, expected in {
            "galspan": (
                "501e5213876ed3b5 c896f6c69fbbda2d 8072c4d9463d53f1 "
                "54e8d1262cf744ce 48006f4f786e9eb6 3891ac537dceeb69"
            ),
            "bora": (
                "14924e5b4aa3d647 70dbbefefbb0bee8 0328cd4a469af254 "
                "4585bac90d0df7df f969480f62cebde7 1362f0ce7440167c"
            ),
        }.items():
            with self.subTest(room=room):
                table = source.split(f"constexpr RegionKey {room}[]", 1)[1].split("// Hangar", 1)[0]
                self.assertEqual(re.findall(r"0x([0-9a-f]+)ULL", table), expected.split())

    def test_registration_rejects_ambiguous_and_incomplete_groups(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / ("registration.exe" if os.name == "nt" else "registration")
            compile_fixture(HERE / "renderer" / "registration.cpp", exe)
            subprocess.run([str(exe)], check=True, timeout=10, cwd=work)
