"""Replay Sol departure material IDs with synthetic clipped triangles only."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.test_renderer import HERE, INCLUDE, compile_fixture
from tools.glide import build, extension, sources
from tools.probe import compiler_environment


def trim_world_keys(root):
    # Keep full ownership masks and geometry, skip unrelated surface hashes.
    yard = (INCLUDE / "yard.h").read_text(encoding="ascii")
    keys = (INCLUDE / "world_keys.h").read_text(encoding="ascii")
    (root / "world_keys.h").write_text(
        "".join(line for line in keys.splitlines(keepends=True)
                if "ULL" not in line or line.split("ULL")[0].split("{")[-1] in yard),
        encoding="ascii",
    )


# Portable cold-start replay with a recording GL driver.
REPLAY = r"""
#include <cassert>
#include <cstring>
unsigned GetEnvironmentVariableA(const char*,char*,unsigned) { return 0; }
#include "world_hulls.h"
using GLubyte=unsigned char;
using GLuint=unsigned;
using GLint=int;
using GLboolean=bool;
enum { GL_FALSE, GL_DEPTH_FUNC, GL_DEPTH_WRITEMASK, GL_DEPTH_TEST, GL_LESS, GL_LEQUAL,
       GL_STENCIL_TEST, GL_CURRENT_PROGRAM, GL_ALL_ATTRIB_BITS, GL_FOG,
       GL_LIGHTING, GL_COLOR_SUM, GL_ALPHA_TEST, GL_TEXTURE0, GL_TEXTURE_2D,
       GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_TRIANGLES,
       GL_ACTIVE_TEXTURE, GL_CLIENT_PIXEL_STORE_BIT, GL_COLOR_BUFFER_BIT, GL_CURRENT_BIT,
       GL_DEPTH_BUFFER_BIT, GL_ENABLE_BIT, GL_LINEAR, GL_REPEAT, GL_RGBA, GL_RGBA8,
       GL_TEXTURE_BINDING_2D, GL_TEXTURE_MAG_FILTER, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_WRAP_S,
       GL_TEXTURE_WRAP_T, GL_UNPACK_ROW_LENGTH, GL_UNPACK_SKIP_PIXELS, GL_UNPACK_SKIP_ROWS,
       GL_UNSIGNED_BYTE, GR_ORIGIN_UPPER_LEFT };
void glGenTextures(int,GLuint* name) { *name=1; }
void glDeleteTextures(int,const GLuint*) {}
void glPushClientAttrib(int) {} void glPopClientAttrib() {}
void glPixelStorei(int,int) {} void glTexParameteri(int,int,int) {}
void glTexImage2D(int,int,int,int,int,int,int,int,const GLubyte*) {}
struct { int WindowWidth=640,WindowHeight=480;
         struct { int OriginInformation=GR_ORIGIN_UPPER_LEFT; } State; } Glide;
struct { int SrcBlend=0,DstBlend=0; } OpenGL;
struct TVertexStruct { float ax,ay,az,bx,by,bz,cx,cy,cz; };
struct TTextureStruct { float as,at,aoow,bs,bt,boow,cs,ct,coow; };
struct TColorStruct { float ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
enum Buffer { Main, Layer, Foreign } buffer=Main;
int program=0,vertices=0,role=0;
bool write=true;
void glGetIntegerv(int k,int* v) { *v=k==GL_DEPTH_FUNC ? GL_LESS : program; }
void glGetBooleanv(int,bool* v) { *v=write; }
bool glIsEnabled(int k) { return k==GL_DEPTH_TEST; }
void glVertex3f(float,float,float) {
    assert(buffer==Main && program && write);
    ++vertices;
}
void glBegin(int) {} void glEnd() {} void glPushAttrib(int) {} void glPopAttrib() {}
void glDisable(int) {} void glEnable(int) {} void glDepthMask(bool) {}
void glBindTexture(int,int) {} void glBlendFunc(int,int) {}
void glColor4f(float,float,float,float) {} void glTexCoord4f(float,float,float,float) {}
void GlideMsg(const char*,...) {}
namespace scene {
    struct {
        bool setMatrix=false;
        bool load() { return setMatrix=true; }
        unsigned program(const char*,const char* src) {
            const char* launch=std::strstr(src,"#define LAUNCH_ROLE ");
            return !setMatrix ? 0 : launch ? unsigned(launch[20]-'0') : 1;
        }
        int uniform(unsigned,const char*) { return 0; }
        void use(int id) { ::program=id; if (id) role=id; }
        void setInt(int,int r) { if (r) role=r; }
        void activeTexture(int) {} void deleteProgram(int) {}
    } api;
    bool backBuffer() { return buffer==Main && !program; }
}
namespace airframe { bool available() { return false; } unsigned footprint(bool) { return 0; } }
namespace plates { bool enabled() { return true; } }
#include "architecture.cpp"

int main() {
    constexpr unsigned sol=0x1ca01373;
    const materials::Key deck{0x86dedb16bd144140ULL,sol,128,128,5};
    const materials::Key wall{0x7a62be18b74052e8ULL,sol,128,128,5};
    const materials::Key runway{0x95f1bfc945f77a0cULL,sol,128,128,5};
    const materials::Key door{0x8f753f01719953e1ULL,sol,128,256,5};
    const materials::Key rail{0xfc9aed9ac7d12a16ULL,sol,128,64,5};
    // Opening slit, then a floor receding toward the exit. Perspective
    // coordinates include the repeated part of the runway chart.
    TVertexStruct v{1,244,.018f,639,244,.018f,320,236,.007f};
    TColorStruct c{1,1,1,1,1,1,1,1,1,1,1,1};
    TTextureStruct uv{0,.2f,.018f,.018f,.2f,.018f,.0035f,.096f,.007f};
    auto draw=[&](materials::Key k) {
        auto launch=architecture::launchBay(k,&v,1);
        return architecture::draw(k,&v,&c,&uv,1,launch);
    };
    auto replay=[&](materials::Key k,yard::Finish expected) {
        world_hulls::Group group;
        auto s=world_hulls::identify(k);
        assert(s && group.add(*s,&v,1));
        assert(group.resolve()>=0 && !std::strcmp(world_hulls::profiles[group.resolve()].label,"sol_starbase"));
        registration::Frame pose{};
        assert(!group.fit(pose));
        assert(architecture::launchBay(k,&v,1)==expected);
        int before=vertices;
        assert(draw(k) && role==expected && vertices==before+3);
        assert(buffer==Main && !program);
    };
    replay(deck,yard::Deck);
    v={1,419,.04f,639,419,.04f,320,255,.006f};
    replay(runway,yard::Deck);
    uv={0,0,1,1,0,1,.5f,1,1};
    replay(wall,yard::Bay);
    replay(door,yard::Lock);
    replay(rail,yard::Bridge);
    for (auto& key:yard::solVariants)
        replay({key.tag,0x12345678,key.width,key.height,5},key.finish);
    auto relit=runway;
    relit.palette=0x12345678;
    replay(relit,yard::Deck);
    buffer=Foreign;
    assert(!draw(deck) && buffer==Foreign);
    buffer=Main;
    auto wrong=deck;
    wrong.palette=0;
    assert(!draw(wrong));
    wrong=deck; ++wrong.width;
    assert(!draw(wrong));
    wrong=deck; ++wrong.format;
    assert(!draw(wrong));
    wrong=deck; ++wrong.tag;
    assert(!draw(wrong));
    uv.aoow=0;
    assert(!draw(deck));
    uv.aoow=1;
    write=false;
    assert(!draw(deck) && buffer==Main);
    write=true;
    buffer=Layer;
    v.az=v.bz=v.cz=.0006f;
    assert(!architecture::launchBay(deck,&v,1));
    assert(!draw(deck) && buffer==Layer);
}
"""


class SolLaunchBay(unittest.TestCase):
    def test_launch_without_resident_models(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            for header in ("GLRender.h", "scene.h"):
                (root / header).touch()
            shutil.copyfile(INCLUDE / "architecture.cpp", root / "architecture.cpp")
            shutil.copyfile(INCLUDE / "world_hulls.h", root / "world_hulls.h")
            trim_world_keys(root)
            source = root / "launch.cpp"
            source.write_text(REPLAY, encoding="ascii")
            exe = root / ("launch.exe" if os.name == "nt" else "launch")
            compile_fixture(source, exe)
            subprocess.run([str(exe)], cwd=root, check=True, timeout=10)

    @unittest.skipUnless(os.name == "nt", "Requires WGL")
    def test_driver_launch_routing(self):
        if not (sources.ROOT / "sources" / sources.REVISION / sources.ARCHIVE.name).exists():
            self.skipTest("Requires cached Glide headers")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            sources.prepare(work, False)
            extension.integrate(work)
            trim_world_keys(work)
            # Execute the injected dispatch with real placement, scene and shader code.
            driver = (work / "GLRender.cpp").read_text("latin1")
            start = driver.index("    const bool opaqueWorld")
            end = driver.index("    // Preserve placement", start)
            paint = driver.index("    if (art && opaqueWorld", end)
            done = driver.index("    }", paint) + 5
            context = (HERE / "renderer/hull_context.h").read_text()
            context = context.replace("namespace architecture { void release() {} }", "namespace canopy { void leaveView() {} }")
            fixture = (HERE / "renderer/launch_bay.cpp").read_text()
            (work / "launch.cpp").write_text(context + fixture.replace(
                "// DRIVER", "const bool place=true;\n" + driver[start:end] + driver[paint:done]))
            env = compiler_environment()
            exe = work / "launch.exe"
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
                "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
                "/Iplatform/windows", "launch.cpp", "architecture.cpp", "drive.cpp", "scene.cpp",
                f"/Fe:{exe}", "/link", *build.LIBRARIES,
            ], cwd=work, env=env, check=True, timeout=180)
            (work / "LabShape.kite").touch()
            subprocess.run([exe], cwd=work, check=True, timeout=30)

    def test_uhd_runway_to_open_space(self):
        try:
            import glfw
            import numpy as np
            from OpenGL import GL as gl
            from OpenGL.GL import shaders
        except ImportError:
            self.skipTest("Requires GLFW, PyOpenGL and NumPy")
        if not glfw.init():
            self.skipTest("No OpenGL display")
        self.addCleanup(glfw.terminate)
        glfw.window_hint(glfw.VISIBLE, False)
        window = glfw.create_window(32, 32, "Sol", None, None)
        if not window:
            self.skipTest("No compatibility context")
        self.addCleanup(glfw.destroy_window, window)
        glfw.make_context_current(window)

        def shader(header, kind):
            text = (INCLUDE / header).read_text(encoding="utf8")
            name = "vertex" if kind == gl.GL_VERTEX_SHADER else "fragment"
            source = text.split(name + '=R"glsl(')[1].split(')glsl"')[0]
            return shaders.compileShader(source, kind)

        width, height = 3840, 2160
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, gl.glGenFramebuffers(1))
        color = gl.glGenRenderbuffers(1)
        gl.glBindRenderbuffer(gl.GL_RENDERBUFFER, color)
        gl.glRenderbufferStorage(gl.GL_RENDERBUFFER, gl.GL_RGBA8, width, height)
        gl.glFramebufferRenderbuffer(gl.GL_FRAMEBUFFER, gl.GL_COLOR_ATTACHMENT0, gl.GL_RENDERBUFFER, color)
        self.assertEqual(gl.glCheckFramebufferStatus(gl.GL_FRAMEBUFFER), gl.GL_FRAMEBUFFER_COMPLETE)
        gl.glViewport(0, 0, width, height)
        gl.glOrtho(0, 640, 480, 0, -1, 1)
        gl.glClearColor(0, 0, 0, 0)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT)
        program = shaders.compileProgram(shader("foundry.h", gl.GL_VERTEX_SHADER),
                                         shader("yard_shader.h", gl.GL_FRAGMENT_SHADER))
        gl.glUseProgram(program)
        gl.glUniform1i(gl.glGetUniformLocation(program, "role"), 7)  # yard::Deck
        gl.glColor3f(.75, .75, .75)
        gl.glBegin(gl.GL_TRIANGLE_STRIP)
        for y, half, q, v in [(419, 319, .04, 11.2), (255, 48, .006, 13.7)]:
            for u in (0, 1):
                gl.glTexCoord4f(u*q, v*q, 0, q)
                gl.glVertex3f(320 + (2*u-1)*half, y, q)
        gl.glEnd()
        data = gl.glReadPixels(0, 0, width, height, gl.GL_RGBA, gl.GL_UNSIGNED_BYTE)
        pixels = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 4)
        self.assertFalse(pixels[height//2:, :, 3].any())  # opening remains clear
        for row in (350, 950):
            lit = pixels[row, :, 3] > 0
            self.assertGreater(lit.sum(), 500)
            self.assertGreater(np.ptp(pixels[row, lit, 0]), 20)
        self.assertGreater(pixels[350, :, 3].sum(), pixels[950, :, 3].sum())

        # The bridge has six recessed light wells across one UV repeat.
        gl.glUniform1i(gl.glGetUniformLocation(program, "role"), 6)
        gl.glBegin(gl.GL_TRIANGLE_STRIP)
        for v in (0, 1):
            for u in (0, 1):
                gl.glTexCoord4f(u, v, 0, 1)
                gl.glVertex3f(640*u, 480*v, .01)
        gl.glEnd()
        data = gl.glReadPixels(0, height//2, width, 1, gl.GL_RGBA, gl.GL_UNSIGNED_BYTE)
        red = np.frombuffer(data, dtype=np.uint8)[::4].reshape(6, -1)
        for well in red:
            self.assertGreater(int(well[320]), int(well[0]) + 35)
