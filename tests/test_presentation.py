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
