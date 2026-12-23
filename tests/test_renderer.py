"""Exercise pure renderer math on a synthetic fixture, without any game or graphics context."""

import os
from pathlib import Path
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
    def test_registration_rejects_ambiguous_and_incomplete_groups(self):
        with tempfile.TemporaryDirectory() as work:
            exe = Path(work) / ("registration.exe" if os.name == "nt" else "registration")
            compile_fixture(HERE / "renderer" / "registration.cpp", exe)
            subprocess.run([str(exe)], check=True, timeout=10, cwd=work)
