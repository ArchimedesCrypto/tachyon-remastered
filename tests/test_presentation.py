"""Run the scaled and direct presentation paths against a real x86 WGL context."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.test_renderer import HERE, compile_fixture
from tools.glide import budget, model, sources, ui_widgets
from tools.lab import revisions


class PresentationTests(unittest.TestCase):
    def test_extra_attachment_budget(self):
        sizes = dict.fromkeys(revisions.FILES, 1)
        for width in (2880, 3840):
            if width == 3840:
                sizes.update({f"LabWideRoom{i}.pack": 1 for i in revisions.rooms.WIDE_ROOMS})
            direct = budget.budget(sizes, 1, width)
            scaled = budget.budget(sizes, 1, width, scaled=True)
            extra = width * 2160 * 8
            self.assertEqual(scaled, (direct[0]+extra, direct[1]+extra, direct[2]-extra))

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_presentation(self):
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).exists():
            self.skipTest("OpenGLide cache not populated")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            sources.prepare(root, False)
            exe = root / "presentation.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{root}" /I"{root}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags}):
                compile_fixture(HERE / "renderer/presentation.cpp", exe)
            (root / "LabWidescreen.enabled").touch()
            (root / "LabShape.pack").write_bytes(model.pack("kite")[1])
            (root / ui_widgets.FILENAME).write_bytes(ui_widgets.pack())
            subprocess.run([exe], cwd=root, check=True, timeout=90)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_tiny_stack_host_wgl(self):
        """Legacy hosts like space.exe declare a 64 KiB PE stack reserve; ICD worker threads must not overflow."""
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).exists():
            self.skipTest("OpenGLide cache not populated")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            sources.prepare(root, False)
            exe = root / "presentation_64k.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{root}" /I"{root}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags, "LINK": "/STACK:65536,4096"}):
                compile_fixture(HERE / "renderer/presentation.cpp", exe)
            (root / "LabWidescreen.enabled").touch()
            (root / "LabShape.pack").write_bytes(model.pack("kite")[1])
            (root / ui_widgets.FILENAME).write_bytes(ui_widgets.pack())
            subprocess.run([exe], cwd=root, check=True, timeout=90)

def compile_presentation(root, body):
    """Reuse the real hidden child/context and simulated desktop from the WGL suite."""
    cache = sources.ROOT / "sources" / sources.REVISION
    if not (cache / sources.ARCHIVE.name).is_file():
        raise unittest.SkipTest("OpenGLide cache not populated")
    sources.prepare(root, False)
    setup = (HERE / "renderer/presentation.cpp").read_text("utf8")
    setup, sep, _ = setup.partition("static void inspectSwap(HDC dc) {")
    if not sep:
        raise RuntimeError("Missing WGL swap callback")
    fixture = root / "exercise.cpp"
    fixture.write_text(setup + body, encoding="utf8")
    exe = root / "exercise.exe"
    flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{root}" /I"{root}/platform/windows"'
    with patch.dict(os.environ, {"CL": flags}):
        compile_fixture(fixture, exe)
    return exe
