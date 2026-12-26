"""Front-end contracts. On Windows run python -m tests.test_frontend_screens --preview for WGL proofs."""

from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from tests.test_renderer import HERE, INCLUDE, compile_fixture
from tools.probe import compiler_environment

NAMES = (
    "PLWAIT SPLASH CREDITS SLOT_BKG SLT_BKGD M_CNNCT MULTI1 MULTI2 MULTI3A "
    "MP_LOG MP_IPX MP_HOST MP_HOST2 MP_BW MP_DM"
).split()
PLATES = HERE.parent / "assets/studies/frontend/r01"
ART = {1: "title_splash", 2: "credits_bg", 3: "casino_slots"}


def build(work):
    source = HERE / "renderer/frontend.cpp"
    if os.name != "nt":
        compile_fixture(source, work / "frontend")
        return work / "frontend"
    try:
        env = compiler_environment()
    except FileNotFoundError as exc:
        raise unittest.SkipTest(str(exc)) from exc
    # Supply just the OpenGL declarations normally provided by the wrapper SDK.
    (work / "GlOgl.h").write_text(
        "#pragma once\n#define NOMINMAX\n#include <windows.h>\n#include <GL/gl.h>\n"
        "static const struct { double ZNear, ZFar; } OpenGL = {-1, 1};\n"
        "void GlideMsg(const char*,...);\n",
        encoding="ascii",
    )
    (work / "GL").mkdir()
    (work / "GL/glext.h").write_text(
        "#pragma once\n#define GL_COLOR_SUM 0x8458\n#define GL_GENERATE_MIPMAP 0x8191\n"
        "#define GL_CLAMP_TO_EDGE 0x812F\n",
        encoding="ascii",
    )
    exe = work / "frontend.exe"
    subprocess.run(
        [
            shutil.which("cl.exe", path=env["PATH"]),
            "/nologo",
            "/std:c++17",
            "/EHsc",
            "/DFRONTEND_PREVIEW",
            "/D_CRT_SECURE_NO_WARNINGS",
            f"/I{work}",
            f"/I{INCLUDE}",
            str(source),
            str(INCLUDE / "frontend_screens.cpp"),
            f"/Fe{exe}",
            "opengl32.lib",
            "gdi32.lib",
            "user32.lib",
        ],
        env=env,
        cwd=work,
        check=True,
        timeout=90,
    )
    return exe


def previews():
    if os.name != "nt":
        raise RuntimeError("WGL previews require Windows")
    destination = HERE.parent / ".local/frontend-previews"
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for i, name in ART.items():
            with Image.open(PLATES / (name + ".png")) as plate:
                (work / f"{i}.rgb").write_bytes(plate.tobytes())
        subprocess.run([build(work), "--preview"], cwd=work, check=True, timeout=90)
        for i, name in enumerate(NAMES):
            raw = (work / f"{i}.raw").read_bytes()
            image = Image.frombytes("RGB", (2880, 2160), raw, "raw", "RGB", 0, -1)
            assert image.getbbox()
            image.save(destination / (name + ".png"))


class FrontendTests(unittest.TestCase):
    def test_uploads(self):
        source = (INCLUDE / "frontend_keys.h").read_text("utf8")
        rows = re.findall(r"// (\w+)\.PCX\s+([^}]+)", source)
        self.assertEqual([name for name, _ in rows], NAMES)
        tags = []
        for name, row in rows:
            values = re.findall(r"0x[0-9a-f]{16}ULL", row)
            self.assertEqual(len(values), 6, name)
            tags.extend(values)
        self.assertEqual(len(tags), 90)
        self.assertEqual(len(set(tags)), 88)
        for i in (1, 4):
            self.assertEqual(tags[7 * 6 + i], tags[10 * 6 + i])
        self.assertEqual(len(set(tags[::6])), 15)
        # Ordered digest from the read-only Steam PFF scan, including both identical pairs.
        self.assertEqual(
            sha256("".join(tags).encode("ascii")).hexdigest(),
            "251620d61d9c789190ec55bc86ac544a22718e5c96688ea62f424a32f14d028f",
        )
        for header in ("terminal_keys.h", "map_keys.h", "deck.h"):
            other = re.findall(r"0x([0-9a-fA-F]{1,16})(?:ULL)?\b", (INCLUDE / header).read_text("utf8"))
            self.assertTrue(other)
            self.assertFalse({int(t[2:-3], 16) for t in tags} & {int(t, 16) for t in other}, header)

    def test_sequence(self):
        with tempfile.TemporaryDirectory() as directory:
            subprocess.run([build(Path(directory))], cwd=directory, check=True, timeout=10)

    def test_plates(self):
        for name in ART.values():
            with self.subTest(name=name), Image.open(PLATES / (name + ".png")) as image:
                self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGB", (2880, 2160)))
                image.verify()


if __name__ == "__main__":
    if sys.argv[1:] == ["--preview"]:
        previews()
    else:
        unittest.main()
