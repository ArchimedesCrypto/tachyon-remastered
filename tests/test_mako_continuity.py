"""Replay Mako material order and camera changes in a local x86 WGL context."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, HERE
from tests.test_renderer import compile_fixture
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
            baseline = subprocess.check_output([exe], cwd=work, timeout=30)
            self.assertNotIn(b"Mako1 ", baseline)
            (work / "LabMako.trace").touch()
            trace = subprocess.check_output([exe], cwd=work, timeout=30)
            self.assertEqual(trace.count(b"Mako1 "), 18)
            self.assertNotIn(b"Mako light:", baseline)
            self.assertEqual(trace.count(b"result=side"), 2)
            self.assertRegex(trace, rb"Mako light: .*pass=halo n=13 .*edges=13/13 .*result=stock")
            self.assertRegex(trace, rb"Mako light: .*pass=jet n=18 used=15 .*result=stock")
            for output in (baseline, trace):
                self.assertIn(b"Drive: Sable side jets=2", output)
            self.assertIn(b"Mako1 present stock", trace)
            self.assertIn(b"Mako1 flush drawn", trace)
            replay = work / "replay.exe"
            compile_fixture(HERE.parent / "tools/lab/mako_replay.cpp", replay)
            result = subprocess.run([replay], input=trace, cwd=work, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))
            self.assertIn(b"split=1", result.stdout)
            self.assertIn(b"next=7e477c88ce53bda3", result.stdout)
