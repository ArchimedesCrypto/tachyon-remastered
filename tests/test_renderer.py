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

    def test_station_wall_signatures(self):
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
            "vegas": (
                "3ea9f66ad5d8e539 bb66aa5470d71f40 488a8ceefa24e9ee "
                "48ab4861f73e1362 ed0b47c6199d7983 abf103264c603018"
            ),
            "bora_dispatch": (
                "211c0285015d5687 f468c3110f42aab4 d1de18449d90a4ea "
                "0f8bc2073841c521 2ba41614f9e6baa0 9f63712febdd9a73"
            ),
            "galspan_dispatch": (
                "ff1890c3085d58fb a256e4a8d45726c0 b21f39ff7234d26c "
                "191d2861d1568c4b b376100d354ab257 9f0a11d92528a0c9"
            ),
            "quarantine": (
                "0c89fe950adcf736 1e020b951e8c4bb7 38aaa32ef9fccc73 "
                "5fa4b981733e1ffd 676ca1910dba0065 588addcddc33a46e"
            ),
        }.items():
            with self.subTest(room=room):
                table = source.split(f"constexpr RegionKey {room}[]", 1)[1].split("// Hangar", 1)[0]
                self.assertEqual(re.findall(r"0x([0-9a-f]+)ULL", table), expected.split())

    def test_mako_trace_replays_geometry_and_depth(self):
        with tempfile.TemporaryDirectory() as work:
            fixture = Path(work) / ("fixture.exe" if os.name == "nt" else "fixture")
            replay = Path(work) / ("replay.exe" if os.name == "nt" else "replay")
            compile_fixture(HERE / "renderer" / "sable_trace.cpp", fixture)
            compile_fixture(INCLUDE.parent / "lab" / "mako_replay.cpp", replay)
            log = subprocess.check_output([fixture], cwd=work, timeout=10)

            def run(data):
                return subprocess.run([replay], input=data, capture_output=True, cwd=work, timeout=10)

            result = run(b"Placement: unrelated\n" + log)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(b"candidates=7 failed=6 changed=0", result.stderr)
            self.assertIn(b"next=54a4f32953fa5df2", result.stdout)
            self.assertIn(b"outcome=held", result.stdout)
            self.assertEqual(run(log.replace(b"untracked", b"other")).returncode, 1)
            self.assertEqual(run(log[:-20]).returncode, 2)
            self.assertEqual(run(b"").returncode, 2)

    def test_registration_rejects_ambiguous_and_incomplete_groups(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / ("registration.exe" if os.name == "nt" else "registration")
            compile_fixture(HERE / "renderer" / "registration.cpp", exe)
            subprocess.run([str(exe)], check=True, timeout=10, cwd=work)
