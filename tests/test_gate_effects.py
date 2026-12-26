"""Standalone gate and flight shaders. Optional driver test uses glfw and PyOpenGL."""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

HEADER = Path(__file__).resolve().parents[1] / "tools/glide/gate_effects.h"
UNIFORMS = {"effect": "int", "phase": "float", "innerPhase": "float", "gateColor": "vec3"}


class GateEffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vertex, cls.fragment = re.findall(
            r'R"glsl\((.*?)\)glsl"', HEADER.read_text(encoding="ascii"), re.S
        )

    def test_compatibility_interface(self):
        for shader in (self.vertex, self.fragment):
            self.assertTrue(shader.startswith("#version 120\n"))
            self.assertEqual(shader.count("void main()"), 1)
            self.assertEqual(re.findall(r"varying (\w+ \w+);", shader), ["vec4 tint", "vec2 uv"])
        declarations = re.findall(r"uniform (\w+) (\w+);", self.fragment)
        self.assertEqual({name: kind for kind, name in declarations}, UNIFORMS)
        self.assertIn("gl_ModelViewProjectionMatrix*gl_Vertex", self.vertex)
        self.assertNotIn("gl_FragDepth", self.fragment)

    def test_compile_and_link(self):
        try:
            import glfw
            from OpenGL import GL
            from OpenGL.GL.shaders import compileProgram, compileShader
        except ImportError:
            self.skipTest("requires glfw and PyOpenGL")
        if not glfw.init():
            self.skipTest("no window system")
        self.addCleanup(glfw.terminate)
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 2)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 1)
        window = glfw.create_window(16, 16, "gate effects", None, None)
        if not window:
            self.skipTest("no compatibility context")
        self.addCleanup(glfw.destroy_window, window)
        glfw.make_context_current(window)
        program = compileProgram(
            compileShader(self.vertex, GL.GL_VERTEX_SHADER),
            compileShader(self.fragment, GL.GL_FRAGMENT_SHADER),
        )
        self.addCleanup(GL.glDeleteProgram, program)
        for name in UNIFORMS:
            self.assertGreaterEqual(GL.glGetUniformLocation(program, name), 0, name)
        self.assertEqual(GL.glGetError(), GL.GL_NO_ERROR)

    def test_prepare_is_atomic(self):
        env = None
        if os.name == "nt":
            from tools.probe import compiler_environment

            try:
                env = compiler_environment()
            except FileNotFoundError as exc:
                self.skipTest(str(exc))
            compiler = shutil.which("cl.exe", path=env["PATH"])
            self.assertIsNotNone(compiler)
            command = [compiler, "/nologo", "/EHsc", "/I" + str(HEADER.parent), "check.cpp"]
        elif shutil.which("c++"):
            command = ["c++", "-std=c++11", "-I", str(HEADER.parent), "check.cpp", "-o", "check"]
        else:
            self.skipTest("requires a C++ compiler")
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "check.cpp").write_text(CHECK, encoding="ascii")
            result = subprocess.run(command, cwd=folder, env=env, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            exe = "check.exe" if os.name == "nt" else "check"
            subprocess.run([str(Path(folder, exe))], cwd=folder, check=True)


CHECK = r"""
#include <cassert>
#include <cstring>
#include "gate_effects.h"
using namespace gate_effects;

struct Mock {
    int failure, queries, deleted;
    unsigned program(const char* v,const char* f) {
        assert(v==vertex && f==fragment);
        return failure==-1 ? 0 : 17;
    }
    int uniform(unsigned id,const char* name) {
        assert(id==17);
        ++queries;
        const char* names[]={"effect","phase","innerPhase","gateColor"};
        for (int i=0;i<4;++i)
            if (!std::strcmp(names[i],name)) return failure==i ? -1 : i;
        assert(false);
        return -1;
    }
    void deleteProgram(unsigned id) {
        assert(id==17);
        ++deleted;
    }
};

int main() {
    for (int failure=-1;failure<=4;++failure) {
        Mock api={failure,0,0};
        Locations loc={10,11,12,13};
        unsigned id=prepare(api,loc);
        if (failure==4) {
            assert(id==17 && !api.deleted);
            assert(loc.effect==0 && loc.phase==1 && loc.innerPhase==2 && loc.gateColor==3);
        } else {
            assert(!id && api.deleted==(failure>=0));
            assert(loc.effect==10 && loc.phase==11 && loc.innerPhase==12 && loc.gateColor==13);
            if (failure==-1) assert(!api.queries);
        }
    }
}
"""
