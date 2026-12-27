"""Run with SKY_PREVIEW=1 on the RTX lab host to save the private 4K composite."""

import hashlib
import io
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.glide import sources

from tachyon.archive import Region, directory
from tachyon.inventory import locate
from tests.test_renderer import INCLUDE, compile_fixture

ROOT = INCLUDE.parents[1]
PREVIEW = ROOT / ".local/sky-shaders/preview.png"
ROWS = re.findall(r"0x([0-9a-f]{16})ULL, (\w+)}, // (\w+)", (INCLUDE / "sky_keys.h").read_text())


def retail(entries, name):
    from PIL import Image

    entry = entries[name + ".PCX"]
    return Image.open(io.BytesIO(entry.read(0, entry.size))).convert("RGB")


def upload(image):
    import numpy as np

    r, g, b = np.asarray(image, dtype="<u2").transpose(2, 0, 1) >> 3
    return (0x8000 | (r << 10) | (g << 5) | b).astype("<u2").tobytes()


def fnv(data):
    tag = 14695981039346656037
    for byte in data:
        tag = ((tag ^ byte) * 1099511628211) & 0xffffffffffffffff
    return f"{tag:016x}"


CONTRACT = r"""
#include <cassert>
#include "sky_shader.h"

struct Mock {
    unsigned id=0, deleted=0;
    int missing=-1;
    unsigned program(const char*,const char*) { return id; }
    void deleteProgram(unsigned p) { deleted=p; }
    int uniform(unsigned,const char* name) {
        int index=name[0]=='s' ? 0 : 1;
        return index==missing ? -1 : index;
    }
};
void contract() {
    Mock api;
    sky::Locations u;
    assert(!sky::prepare(api,u) && !api.deleted);
    api.id=17;
    for (int i=0;i<2;++i) {
        api.missing=i;
        api.deleted=0;
        assert(!sky::prepare(api,u) && api.deleted==17 && u.role==-1 && u.sourceMap==-1);
    }
    api.missing=-1;
    assert(sky::prepare(api,u)==17 && u.sourceMap==0 && u.role==1);
    for (auto e : sky::entries) {
        unsigned size=e.kind==sky::FogFrame ? 64 : 256;
        materials::Key k{e.tag,0,size,size,11};
        assert(sky::select(k,17,true)==e.kind);
        assert(!sky::select(k,0,true) && !sky::select(k,17,false));
        assert(!sky::identify({e.tag,1,size,size,11}));
        assert(!sky::identify({e.tag,0,size,size,5}));
        assert(!sky::identify({e.tag,0,size,128,11}));
        assert(!sky::identify({e.tag,0,128,128,11}));
        assert(!sky::identify({0,0,size,size,11}));
    }
}
"""

WGL = r"""
#define NOMINMAX
#include <windows.h>
#include <GL/gl.h>
#include <cstdio>
#include <vector>
#include <io.h>
#include <fcntl.h>
#pragma comment(lib,"opengl32.lib")
#pragma comment(lib,"user32.lib")
#pragma comment(lib,"gdi32.lib")

template<class T> T proc(const char* name) {
    auto p=wglGetProcAddress(name);
    assert(p);
    return reinterpret_cast<T>(p);
}
#define GLPROC(ret,name,...) auto name=proc<ret (APIENTRY*)(__VA_ARGS__)>(#name)

int main() {
    contract();
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,1,1,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL;
    fmt.cColorBits=32;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context));
    fprintf(stderr,"%s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));

    GLPROC(GLuint,glCreateProgram);
    GLPROC(GLuint,glCreateShader,GLenum);
    GLPROC(void,glShaderSource,GLuint,GLsizei,const char**,const GLint*);
    GLPROC(void,glCompileShader,GLuint);
    GLPROC(void,glAttachShader,GLuint,GLuint);
    GLPROC(void,glLinkProgram,GLuint);
    GLPROC(void,glGetShaderiv,GLuint,GLenum,GLint*);
    GLPROC(void,glGetProgramiv,GLuint,GLenum,GLint*);
    GLPROC(void,glGetShaderInfoLog,GLuint,GLsizei,GLsizei*,char*);
    GLPROC(void,glGetProgramInfoLog,GLuint,GLsizei,GLsizei*,char*);
    GLPROC(void,glUseProgram,GLuint);
    GLPROC(GLint,glGetUniformLocation,GLuint,const char*);
    GLPROC(void,glUniform1i,GLint,GLint);
    GLPROC(void,glGenFramebuffers,GLsizei,GLuint*);
    GLPROC(void,glBindFramebuffer,GLenum,GLuint);
    GLPROC(void,glFramebufferTexture2D,GLenum,GLenum,GLenum,GLuint,GLint);
    GLPROC(GLenum,glCheckFramebufferStatus,GLenum);

    GLuint program=glCreateProgram();
    char log[4096]={};
    GLint ok=0;
    for (auto src : {sky::vertex,sky::fragment}) {
        GLuint shader=glCreateShader(src==sky::vertex ? 0x8B31 : 0x8B30);
        glShaderSource(shader,1,&src,nullptr);
        glCompileShader(shader);
        glGetShaderiv(shader,0x8B81,&ok);
        glGetShaderInfoLog(shader,sizeof(log),nullptr,log);
        fprintf(stderr,"%s",log);
        assert(ok);
        glAttachShader(program,shader);
    }
    glLinkProgram(program);
    glGetProgramiv(program,0x8B82,&ok);
    glGetProgramInfoLog(program,sizeof(log),nullptr,log);
    fprintf(stderr,"%s",log);
    assert(ok);
    glUseProgram(program);
    GLint role=glGetUniformLocation(program,"role"), map=glGetUniformLocation(program,"sourceMap");
    assert(role>=0 && map>=0);
    glUniform1i(map,0);

    constexpr int W=3840,H=2160;
    GLuint tex[2],fbo;
    glGenTextures(2,tex);
    glBindTexture(GL_TEXTURE_2D,tex[0]);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,W,H,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
    glGenFramebuffers(1,&fbo);
    glBindFramebuffer(0x8D40,fbo);
    glFramebufferTexture2D(0x8D40,0x8CE0,GL_TEXTURE_2D,tex[0],0);
    assert(glCheckFramebufferStatus(0x8D40)==0x8CD5);
    glBindTexture(GL_TEXTURE_2D,tex[1]);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,0x812F);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,0x812F);
    glDisable(GL_DITHER);
    auto quad=[&](int kind,float x,float y,float w,float h) {
        glUniform1i(role,kind);
        glBegin(GL_QUADS);
        glTexCoord2f(0,0); glVertex2f(x,y);
        glTexCoord2f(1,0); glVertex2f(x+w,y);
        glTexCoord2f(1,1); glVertex2f(x+w,y+h);
        glTexCoord2f(0,1); glVertex2f(x,y+h);
        glEnd();
    };
    glViewport(0,0,256,256);
    unsigned char ramp[1024],base[1024],result[1024];
    for (int i=0;i<256;++i) {
        ramp[i*4]=ramp[i*4+1]=ramp[i*4+2]=128;
        ramp[i*4+3]=i;
    }
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,256,1,0,GL_RGBA,GL_UNSIGNED_BYTE,ramp);
    glColor4f(.25f,.5f,1.f,.63f);
    for (int kind : {0,2,3}) {
        quad(kind,-1,-1,2,2);
        glReadPixels(0,0,256,1,GL_RGBA,GL_UNSIGNED_BYTE,result);
        if (!kind) memcpy(base,result,sizeof(base));
        else assert(memcmp(base,result,sizeof(base))!=0);
        for (int i=0;i<1024;i+=4) {
            assert(result[i+3]==base[i+3] && abs(int(result[i+3])-(i/4)*.63f)<1.f);
            assert(abs(result[i]*4-result[i+2])<=2 && abs(result[i+1]*2-result[i+2])<=1);
        }
    }
    assert(glGetError()==GL_NO_ERROR);
    if (!getenv("SKY_PREVIEW")) return 0;

    _setmode(_fileno(stdin),_O_BINARY);
    _setmode(_fileno(stdout),_O_BINARY);
    auto load=[](int size) {
        std::vector<unsigned short> data(size*size);
        assert(fread(data.data(),2,data.size(),stdin)==data.size());
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,size,size,0,0x80E1,0x8366,data.data());
    };
    glViewport(0,0,W,H);
    glOrtho(0,W,0,H,-1,1);
    glClearColor(.009f,.014f,.031f,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    load(256);
    glColor4f(1,1,1,.67f);
    quad(sky::Nebula,-470,-790,3700,3700);
    load(64);
    glColor4f(.21f,.38f,.73f,.083f);
    quad(sky::FogFrame,0,0,W,H);
    glUseProgram(0);
    glBegin(GL_POINTS);
    unsigned seed=42;
    auto random=[&]() { seed=1664525*seed+1013904223; return (seed>>8)/16777216.f; };
    for (int i=0;i<7200;++i) {
        float b=random();
        glColor4f(.76f,.86f,1.f,.08f+.79f*b*b*b*b);
        glVertex2f(random()*W,random()*H);
    }
    glEnd();
    glUseProgram(program);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    glColor4f(1,1,1,1);
    quad(sky::Planet,2590,-160,1740,1740);
    std::vector<unsigned char> pixels(W*H*3);
    glReadPixels(0,0,W,H,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    assert(glGetError()==GL_NO_ERROR);
    assert(fwrite(pixels.data(),1,pixels.size(),stdout)==pixels.size());
}
"""


class SkyTests(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(len(ROWS), 50)
        self.assertEqual(len({tag for tag, _, _ in ROWS}), 50)
        self.assertEqual([kind for _, kind, _ in ROWS],
                         ["Nebula"] * 7 + ["FogField"] * 9 + ["FogFrame"] * 32 + ["Planet"] * 2)
        manifest = "".join(name + tag for tag, _, name in ROWS)
        self.assertEqual(hashlib.sha256(manifest.encode()).hexdigest(),
                         "bc8a2fc5d043f573ae9294fa1d802c9c6afdf910039bba5d8fc41692ef0e1aa2")

    def test_retail(self):
        try:
            archive = locate() / "Tachyon.pff"
        except FileNotFoundError:
            self.skipTest("local Steam archive required")
        with archive.open("rb") as stream:
            _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
            for tag, kind, name in ROWS:
                with self.subTest(name=name):
                    image = retail(entries, name)
                    size = 64 if kind == "FogFrame" else 256
                    self.assertEqual(image.size, (size, size))
                    self.assertEqual(fnv(upload(image)), tag)

    @unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
    def test_driver_default_and_opt_out(self):
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).exists():
            self.skipTest("OpenGLide cache not populated")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            sources.prepare(root, False)
            exe = root / "sky.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{root}" /I"{root}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags}):
                compile_fixture(Path(__file__).parent / "renderer/sky_dispatch.cpp", exe)
            subprocess.run([exe], check=True, cwd=root, timeout=45)

    def test_program(self):
        preview = os.environ.get("SKY_PREVIEW") == "1"
        data = b""
        if preview:
            self.assertEqual(os.name, "nt")
            archive = locate() / "Tachyon.pff"
            with archive.open("rb") as stream:
                _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
                data = b"".join(upload(retail(entries, name)) for name in ("NEB_5", "FOG1_16"))
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "sky.cpp"
            exe = source.with_suffix(".exe")
            source.write_text(CONTRACT + (WGL if os.name == "nt" else "int main(){contract();}"))
            compile_fixture(source, exe)
            env = os.environ.copy()
            if not preview:
                env.pop("SKY_PREVIEW", None)
            run = subprocess.run([str(exe)], input=data, capture_output=True, cwd=work, env=env, timeout=45)
            log = run.stderr.decode(errors="replace")
            self.assertEqual(run.returncode, 0, log)
        if preview:
            from PIL import Image

            print(log)
            self.assertRegex(log, r"RTX 3090.* / 4\.6")
            self.assertEqual(len(run.stdout), 3840 * 2160 * 3)
            image = Image.frombytes("RGB", (3840, 2160), run.stdout)
            luma = image.convert("L")
            hist = luma.histogram()
            self.assertGreater(sum(hist[:40]), .75 * sum(hist))
            self.assertLess(sum(hist[180:]), .01 * sum(hist))
            sight = luma.crop((1440, 810, 2400, 1350)).histogram()
            self.assertGreater(sum(sight[:80]), .85 * sum(sight))
            PREVIEW.parent.mkdir(parents=True, exist_ok=True)
            image.save(PREVIEW)
