"""Replay Mako material order and camera changes in a local x86 WGL context."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, HERE
from tests.test_shading_and_orion_pitch import compile_wgl
from tools.glide import fleet_packs, sources


@unittest.skipUnless(os.name == "nt" and (CACHE / sources.ARCHIVE.name).exists(), "Needs WGL and cached headers")
class MakoContinuity(unittest.TestCase):
    def test_split_brace_and_repeat_f2(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            sources.prepare(work, False)
            (work / "LabShape.kite").touch()
            (work / "LabSable.pack").write_bytes(fleet_packs.pack("sable"))
            source = (HERE / "renderer/mako_continuity.cpp").read_text()
            exe = compile_wgl(work, source, "drive.cpp")
            subprocess.run([exe], cwd=work, check=True, timeout=30)
