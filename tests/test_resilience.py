"""Build the renderer against a deterministic GL context, using only project art."""

import os
from pathlib import Path
import re
from struct import pack_into, unpack_from
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.test_glide import library
from tests.test_renderer import HERE, INCLUDE, compile_fixture
from tools.glide import budget, build, rooms
from tools.lab import revisions


def source(name):
    return (INCLUDE / name).read_text("utf8")


def section(name, start, stop):
    data = source(name)
    return data[data.index(start) : data.index(stop, data.index(start))]


def mock_headers(work):
    # Include scene.cpp and rgb.h intact. Isolate file readers from unrelated
    # triangle submission, Windows file attributes and mesh GPU submission.
    readers = (
        """
namespace hull {
struct Asset {};
void discard(Asset&) {}
"""
        + section("airframe.cpp", "struct Study", "struct Bindings")
        + """
bool upload(Study&, const shape::Model&) { return true; }
"""
        + section("airframe.cpp", "bool load(Study", "// Valid only inside")
        + """
}
#include "courier.h"
#include "pillars.h"
namespace canopy {
"""
        + section("canopy.cpp", "constexpr unsigned width", "void band(")
        + section("canopy.cpp", "void release()", "} // namespace canopy")
        + """
}
namespace lettering {
const unsigned char alpha[1024*512] = {};
"""
        + section("lettering.cpp", "GLuint face", "using instruments")
        + """
unsigned missedPages = 0;
"""
        + section("lettering.cpp", "bool available()", "Paint light")
        + section("lettering.cpp", "void release()", "} // namespace lettering")
        + """
}
namespace plates {
struct TTextureStruct {};
constexpr int INVALID_FILE_ATTRIBUTES = -1;
int GetFileAttributesA(const char* path) {
    return std::strcmp(path, "LabArt.enabled") == 0 ? 0 : INVALID_FILE_ATTRIBUTES;
}
void end() {}
"""
        + section("plates.cpp", "#pragma pack(push", "// Both triangles")
        + section("plates.cpp", "bool enabled()", "static Plate* lookup")
        + "}"
    )
    (work / "readers.h").write_text(readers)
    (work / "GlOgl.h").touch()
    (work / "GL").mkdir()
    (work / "GL/glext.h").touch()
    units = readers + source("scene.cpp") + source("scene.h") + source("rgb.h")
    tokens = sorted(set(re.findall(r"\bGL_[A-Z0-9_]+", units)))
    (work / "tokens.h").write_text("enum { Dummy, " + ", ".join(tokens) + " };")
    functions = {
        "glGenFramebuffers": "generate",
        "glBindFramebuffer": "bind",
        "glDeleteFramebuffers": "glDeleteTextures",
        "glCheckFramebufferStatus": "check",
        "glCreateShader": "shader",
        "glGetShaderiv": "status",
        "glDeleteShader": "destroy",
        "glCreateProgram": "create",
        "glGetProgramiv": "status",
        "glDeleteProgram": "destroy",
        "glUseProgram": "use",
        "glGetUniformLocation": "uniform",
    }
    dispatch = ["void GlideMsg(...) {}"]
    lookup = [
        "PROC wglGetProcAddress(const char* name) {",
        'if (fault == NoShader && !std::strcmp(name, "glCreateShader")) return nullptr;',
    ]
    for name in re.findall(r'entry\(\w+, "(gl\w+)"\)', source("scene.cpp")):
        implementation = functions.get(name, "noop")
        dispatch.append(f"using PFN{name.upper()}PROC = decltype(&{implementation});")
        lookup.append(
            f'if (!std::strcmp(name, "{name}")) return reinterpret_cast<PROC>(&{implementation});'
        )
    for name in set(re.findall(r"\bgl[A-Z]\w+\(", units)):
        if name not in {
            "glGetIntegerv(",
            "glGetBooleanv(",
            "glIsEnabled(",
            "glScissor(",
            "glTexImage2D(",
            "glGetTexLevelParameteriv(",
            "glGenTextures(",
            "glDeleteTextures(",
            "glIsTexture(",
        }:
            dispatch.append(f"void {name}...) {{}}")
    (work / "dispatch.h").write_text(
        "\n".join(dispatch + lookup + ["return nullptr; }"])
    )


def packets():
    # No private build needed for offline tests. Keep the real artwork generator.
    with patch.object(build, "load_build", return_value={build.DRIVER: b""}):
        records = revisions.artwork(False)
        if next(records) != ("Glide2x.dll", b""):
            raise AssertionError("Expected driver first")
        yield from records
    yield from budget.wide_rooms()


class ResilienceTests(unittest.TestCase):
    def test_streamed_texture_budgets(self):
        for name, module in (("media_plates", revisions.media_pack), ("ui_icons", revisions.ui_icons),
                             ("comm_portraits", revisions.portraits)):
            capacity = int(re.search(r"Cache<Record,[^,]+,(\d+)>", source(name + ".cpp"))[1])
            largest = (module.SIZE**2 if module is revisions.portraits else
                       max(w*h for _, _, (w, h) in module.SLOTS))
            # The incoming texture and the outgoing LRU coexist during upload.
            self.assertLessEqual((capacity + 1) * largest * 4, 16 * 1024**2, name)

    def test_driver_mapping(self):
        driver = bytearray(library())
        pack_into("<I", driver, 128 + 80, 2162688)
        self.assertEqual(budget.image_size(driver), 2162688)
        for invalid in (b"", library(), driver[1:]):
            with self.assertRaises(ValueError):
                budget.image_size(invalid)

    def test_address_space(self):
        # Validated selected x86 build recorded in device-coverage.md.
        sizes = {"Glide2x.dll": 1496064}
        mapped = 2162688
        for name, data in packets():
            self.assertNotIn(name, sizes)
            sizes[name] = len(data)
        centered = {k: v for k, v in sizes.items() if k in revisions.FILES}
        self.assertEqual(
            budget.budget(centered, mapped, 2880), (99532800, 805197244, 1342286404)
        )
        self.assertEqual(
            budget.budget(sizes, mapped, 3840), (132710400, 1062323824, 1085159824)
        )
        with self.assertRaises(ValueError):
            budget.budget(centered, mapped, 3840)
        with self.assertRaises(ValueError):
            budget.budget(sizes, budget.LIMIT - budget.RESERVE, 3840)

    def test_contexts_and_independent_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            mock_headers(work)
            exe = work / ("resilience.exe" if os.name == "nt" else "resilience")
            with patch.dict(
                os.environ, {"CL": f'/I"{work}" /O2', "CPLUS_INCLUDE_PATH": tmp}
            ):
                compile_fixture(HERE / "renderer/resilience.cpp", exe)
            subprocess.run([exe], cwd=work, check=True, timeout=10)
            rgb = {
                "Room": ("BAY1", rooms.ROOMS),
                "WideRoom": ("BAY2", rooms.WIDE_ROOMS),
                "World": ("SKY1", revisions.worlds.MAPS),
                "Brief": ("ART1", revisions.briefings.PICTURES),
            }
            for name, data in packets():
                with self.subTest(name=name):
                    group, slot, w, h = "-", 0, 0, 0
                    if match := re.fullmatch(r"Lab(\w+?)(\d+)\.pack", name):
                        group, slot = match[1], int(match[2])
                        magic, registry = rgb[group]
                        _, w, h = registry[slot]
                    elif name == "LabArt.pack":
                        magic = data[:4].decode()
                    elif "Cabin" in name:
                        magic = "CAB2" if name in revisions.cabin.FULL_PACKS else "CAB1"
                    else:
                        magic = "SHP1"
                    path = work / name
                    args = [exe, name, magic, group, str(slot), str(w), str(h)]

                    def check(case, expected=0):
                        subprocess.run(
                            [*args, str(expected), case],
                            cwd=work,
                            check=True,
                            timeout=30,
                        )

                    check("missing")
                    path.write_bytes(data)
                    count = (
                        unpack_from("<I", data, 4)[0] if name == "LabArt.pack" else 1
                    )
                    if name in ("LabRoom1.pack", "LabCabin.pack", "LabArt.pack"):
                        check("storage")
                    # Each plate has its own CRC. A bad first plate preserves the others.
                    offset = 48 if name == "LabArt.pack" else 24
                    with path.open("r+b") as stream:
                        stream.seek(offset)
                        stream.write(bytes([data[offset] ^ 1]))
                    check("checksum", count - 1)
                    with path.open("r+b") as stream:
                        stream.seek(offset)
                        stream.write(data[offset : offset + 1])
                        stream.seek(0)
                        stream.write(b"?")
                    check("magic")
                    with path.open("r+b") as stream:
                        stream.write(data[:1])
                        stream.truncate(len(data) - 1)
                    check("truncated")
                    with path.open("ab") as stream:
                        stream.write(data[-1:])
                    check("restored", count)
                    path.unlink()
