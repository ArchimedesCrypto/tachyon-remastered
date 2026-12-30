"""Live comparison on a hidden x86 WGL surface, using synthetic Glide batches."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests import test_engine_bridge as bridge
from tests.test_renderer import HERE, INCLUDE
from tools.glide import build, cabin, extension, sources
from tools.probe import compiler_environment


BRIDGE = r"""
        const auto suppressed=totals.suppressed;
        const auto hooks=installed;
        presentation::remastered()=false;
        Registers q{};
        q.event=Queue;
        q.stack[5]=77;
        CHECK(!observe(q));
        invoke(caller);
        CHECK(calls==old+15 && !count && !drawn && !replaced());
        CHECK(totals.suppressed==suppressed && installed==hooks && !active());
        // A pending entry cannot draw in retail, even if injected directly.
        CHECK(admit(sample,MainWorld));
        onFlush();
        CHECK(!drawn);
        onSwap();
        CHECK(!count && !claimed && !mfdScope());
        presentation::remastered()=true;
        CHECK(active() && installed==hooks);
        current.context=MainWorld;
        current.instance=sample;
        strcpy_s(current.name,"ORION.PAK");
        current.ready=true;
        current.descriptor=77;
        old=calls;
"""

DRIVER = r"""
#include <cassert>
#include "courier.h"
#include "placement.cpp"
#include "driver_effects.cpp"
#include "plates.cpp"
#include "canopy.cpp"
#include "cockpit.h"
#include "lettering.cpp"
#include "rooms.cpp"
RenderStruct OGLRender{};
OpenGLStruct OpenGL{};
GlideStruct Glide{};
void RenderDrawTriangles() {}
ConfigStruct UserConfig{};
void GlideMsg(const char*,...) {}
#define GetSystemMetrics(id) ((id)==SM_CXSCREEN ? 1920 : 1080)
#define ShowWindow(hwnd,cmd) ((void)0)
#include "presentation.h"
#undef ShowWindow
#undef GetSystemMetrics

static void key(DWORD now,bool down,bool ctrl=true,bool focused=true) {
    using namespace presentation;
    const bool on=remastered();
    input(false,false,focused,false,now,down && ctrl,down);
    if (on && !remastered()) placement::resetContinuity();
}

static void batches(bool on) {
    using namespace presentation;
    glViewport(offset(),0,2880,2160);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    OpenGL.Texture=true;
    OpenGL.Blend=false;
    Glide.State.DepthBufferWritting=true;
    const materials::Key hull{0x0e5d12471648bf95ULL,1,128,256,5};
    assert(plates::mapped(hull)==on);
    ::flight::Mesh mesh;
    ::flight::quad(mesh,120,40,520,440,.25);
    placement::batch(hull,mesh.data(),2,true);
    assert(placement::staged==on);
    placement::end();
    placement::flush();
    assert(!placement::staged);
    const TTextureStruct uv[]={{0,0,0,1,1,0,0,1,0,1,0,1},{0,1,0,1,1,0,0,1,1,1,0,1}};
    const TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1}, colors[]={white,white};
    for (auto& t:mesh) t.az=t.bz=t.cz=0;
    assert(driver_effects::begin({sky::entries[0].tag,0,256,256,11},mesh.data(),colors,uv,2)==on);
    if (on) driver_effects::end();
    const auto& r=deck::layouts[0].regions[0];
    mesh.clear();
    ::flight::quad(mesh,r.rect.left,r.rect.top,r.rect.left+r.rect.width,r.rect.top+r.rect.height,.25);
    rooms::draw({r.tag[0],0,r.width,r.height,11},mesh.data(),colors,uv,2);
    assert(bool(rooms::frame.next)==on);
    const TTextureStruct glyph[]={{.015625f,.0625f,0,1,.125f,.0625f,0,1,.015625f,.8125f,0,1},
                                  {.015625f,.8125f,0,1,.125f,.0625f,0,1,.125f,.8125f,0,1}};
    mesh.clear();
    ::flight::quad(mesh,100,100,107,112);
    assert(lettering::draw({0x12bcb5f457169746ULL,0,64,16,2},mesh.data(),colors,glyph,2,{},false)==on);
    assert(::flight::orion()==(on ? canopy::Displayed : canopy::Original));
    placement::present();
    rooms::present();
    assert(glGetError()==GL_NO_ERROR);
}

int main() {
    using namespace presentation;
    static_assert(sizeof(void*)==4,"x86");
    _set_error_mode(_OUT_TO_STDERR);
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=0;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(tryContext(nullptr,3840,child,dc,rc) && scene::api.load());
    printf("Ctrl+Q x86 %s\n",glGetString(GL_RENDERER));
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    plates::active=true;
    plates::size=1;
    plates::items[0].spec={1,0x0e5d12471648bf95ULL,1,128,256,5,2,1};
    key(100,true,true,false);
    key(300,true);
    assert(remastered() && !aspectNotice);
    key(400,false);
    DWORD now=GetTickCount()-10000;
    for (bool wide:{true,false}) {
        if (!wide) {
            input(true,false,true,true,800);
            input(false,false,true,false,801);
        }
        assert(wideView()==wide);
        batches(true);
        const auto fbo=defaultFbo();
        const auto tex=wide ? canopy::wideFront.texture : canopy::front.texture;
        assert(tex && glIsTexture(tex));
        for (DWORD i=0;i<3;++i) {
            key(now,true);
            assert(!remastered() && !wideView() && !canopy::wideCockpit());
            assert(!canopy::last.plate && remasterNotice && aspectNotice);
            key(now+1,true,false);
            key(now+200,true);
            key(now+201,false);
            input(true,false,true,true,now+202);
            input(false,false,true,false,now+203);
            assert(!remastered() && active.wide==wide && defaultFbo()==fbo);
            WorldView world(true,true);
            assert(!world.expanded);
            glClearColor(1,0,0,1);
            glClear(GL_COLOR_BUFFER_BIT);
            widePlate=true;
            rooms::aspectIndicator(now+500);
            std::vector<unsigned char> toast(900*54*3);
            glReadPixels(offset()+990,2000,900,54,GL_RGB,GL_UNSIGNED_BYTE,toast.data());
            unsigned ink=0;
            for (size_t j=1;j<toast.size();j+=3) ink+=toast[j]>180;
            assert(ink>200);
            rooms::aspectIndicator(now+1499);
            assert(aspectNotice);
            rooms::aspectIndicator(now+1500);
            assert(!aspectNotice && !remasterNotice);
            rooms::present();
            assert(!widePlate);
            unsigned char pixel[4];
            for (int x:{0,offset(),offset()+2879,active.drawable().width-1}) {
                glReadPixels(x,100,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
                assert(pixel[0]==((x>=offset() && x<offset()+2880) ? 255 : 0));
            }
            glClearColor(0,0,0,1);
            batches(false);
            key(now+300,true);
            assert(remastered() && wideView()==wide && remasterNotice);
            key(now+301,false);
            key(now+479,true);
            assert(remastered());
            key(now+480,false);
            batches(true);
            assert(glIsTexture(tex) && (wide ? canopy::wideFront.texture : canopy::front.texture)==tex);
            assert(defaultFbo()==fbo && glGetError()==GL_NO_ERROR);
            now+=480;
        }
    }
    placement::release();
    materials::release();
    target.release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(rc);
    ReleaseDC(child,dc);
    presentation::close();
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class CtrlQTests(unittest.TestCase):
    def test_bridge(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "bridge.exe"
            fixture = bridge.FIXTURE.replace("        int old=calls;", "        int old=calls;" + BRIDGE)
            fixture = fixture.replace("CHECK(calls==45);", "CHECK(calls==75);")
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            bridge.compile_bridge(root, fixture, exe)
            subprocess.run([exe], cwd=root, check=True, timeout=45)

    def test_live_frames(self):
        env = compiler_environment()
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            sources.prepare(root, False)
            (root / "exercise.cpp").write_text(DRIVER)
            units = [str(INCLUDE / name) for name in extension.SOURCES
                     if name.endswith(".cpp") and f'#include "{name}"' not in DRIVER]
            flags = [flag for flag in build.FLAGS if flag not in ("/LD", "/DNDEBUG")]
            subprocess.run([shutil.which("cl.exe", path=env["PATH"]), *flags, "/std:c++14", "/wd4005",
                            f"/I{INCLUDE}", f"/I{HERE / 'renderer'}", "exercise.cpp", *units,
                            *build.LIBRARIES], cwd=root, env=env, check=True, timeout=180)
            (root / "LabShape.kite").touch()
            (root / "LabCabinWide.pack").write_bytes(cabin.pack_wide())
            (root / "LabCabin.pack").write_bytes(cabin.pack())
            subprocess.run([root / "exercise.exe"], cwd=root, check=True, timeout=60)
