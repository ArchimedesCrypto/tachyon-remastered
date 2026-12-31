"""Exercise the production canopy, staging and shield gauges in an x86 WGL context."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.test_wide_cockpit_runtime import GLOGL, GLRENDER, HERE, INCLUDE
from tools.glide import cabin, sources, typeface
from tools.probe import compiler_environment

PREVIEW = HERE.parent / ".local/icons-preview/wave28a_3d_shields_preview.png"

DRIVER = r"""
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <algorithm>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "cockpit.h"
#include "canopy.cpp"
#include "dials.cpp"

OpenGLState OpenGL;
GlideStruct Glide;
RenderStruct OGLRender;
void GlideMsg(const char* format,...) {
    va_list args;
    va_start(args,format);
    std::vfprintf(stderr,format,args);
    va_end(args);
}
namespace presentation { Layout active{}; bool widePlate=false; }
namespace plates { bool enabled() { return true; } }
namespace airframe { bool available() { return true; } }
namespace placement { void flush() { canopy::flush(); } }
namespace materials { bool surveyFrame() { return false; } }

static_assert(sizeof(void*)==4,"Test the retail ABI");

void nextFrame() {
    using namespace canopy;
    flush();
    assert(last.drawn && last.plate.wide && wideShown && !restored && !unsupported);
    assert(glGetError()==GL_NO_ERROR);
    present();
    presentation::widePlate=false;
}

void exterior() {
    using namespace canopy;
    const unsigned before=completed;
    assert(flight::layer(42,123,64,64,3,100,80,155,162,false)==Original);
    // Menu batch and an untextured end-of-frame wash.
    flight::Mesh menu;
    flight::quad(menu,20,20,620,460);
    assert(submit({3,0,256,256,2},menu.data(),2,true)==Original);
    assert(flight::finish(1)==Original);
    present();
    assert(!last.plate && !kiteView() && !courierView() && completed==before);
}

void stress() {
    using namespace canopy;
    // Both of these normally clamp to one. Exercise their secondary
    // registration checks with the same depth policy as the main gate.
    hintPlayerShip("ORN_VC.PAK");
    assert(flight::orion(.9)==Displayed);
    nextFrame();
    clearPlayerHint();
    exterior();
    hintPlayerShip("WASPCPIT.PAK");
    assert(flight::mako(.9)==Displayed);
    nextFrame();
    clearPlayerHint();
    exterior();
    for (int s : {-1,1}) {
        double x=31*s,y=16*s;
        auto draw=[&](int i,int n,double l,double t,double r,double b) {
            auto p=parts[i];
            return flight::layer(p.tag,37+i,p.width,p.height,n,l,t,r,b,i==3);
        };
        for (int j=0;j<8;++j) {
            assert(draw(0,9,169+x-2.05*y,-2,459+x+2.05*y,32+y)==Staging);
            assert(draw(1,8,-2,412+y*.7,642,480)==Staging);
            assert(draw(2,12,180+x*.32,353+y,453+x*.32,481)==Staging);
            if (j%2) assert(draw(4,4,207,473,425,480)==Staging);
            assert(draw(3,16,-1,-2,641,462+y)==Displayed);
            assert(kiteView() && std::fabs(last.motion.roll)>10);
            nextFrame();
        }
        for (int j=0;j<2;++j) {
            assert(draw(0,8,169,1,459,32)==Staging);
            if (j==0) assert(draw(3,15,1,1,639,462)==Displayed);
            nextFrame();
            assert(last.age==unsigned(j+1) && std::fabs(last.motion.x-x)<.2);
        }
        exterior();
        assert(draw(3,15,1,1,639,462)==Original);
        // Strong afterburner impulse translates the whole deck.
        assert(draw(0,8,181,0,471,43)==Staging);
        assert(draw(1,4,0,423,640,480)==Staging);
        assert(draw(2,13,192,364,465,480)==Staging);
        assert(draw(3,15,1,1,639,473)==Displayed);
        assert(last.motion.kick && std::fabs(last.motion.consoleX()-11.75)<.01);
        nextFrame();
        presentation::widePlate=true;
        glClearColor(.25f,.5f,.75f,1);
        glClear(GL_COLOR_BUFFER_BIT);
        assert(flight::orion()==Displayed);
        unsigned char pixel[4]={};
        glReadPixels(60,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        assert(pixel[1]>=126 && pixel[2]>=190);
        nextFrame();
        exterior();
        for (int j=0;j<8;++j) {
            assert(flight::layer(Courier::first,1,64,64,26,66+x,371+y,578+x,481,false)==Staging);
            assert(flight::layer(0x1e27f185a142e0c0ULL,2,32,32,43,-2,0,640,453+y,false)==Staging);
            assert(flight::layer(0x89d3b9aa64951a51ULL,3,64,32,47,-1,1,642,480,false)==Staging);
            assert(flight::layer(0xc6e6683b63ddb32eULL,4,64,64,29,0,1,641,440+y,true)==Displayed);
            assert(flight::layer(0x603610d7db382b87ULL,5,64,128,13,257+x,370+y,381+x,480,false)==Displayed);
            assert(courierView());
            nextFrame();
        }
        assert(flight::layer(Courier::first,1,64,64,27,66,371,578,479,false)==Staging);
        nextFrame();
        assert(last.age==1);
        exterior();
    }
    for (const auto& p:pillars) {
        auto submitPair=[&](Pair a,bool pane,int s) {
            const auto t=flight::triangle(std::clamp(a.left+24*s,0.,640.),
                std::clamp(a.top+16*s-13,0.,480.),std::clamp(a.right+24*s,0.,640.),
                std::clamp(a.bottom+16*s+13,0.,480.),320,240,1);
            OpenGL.Blend=pane;
            Glide.State.DepthBufferWritting=!pane;
            const auto* part=surface(unsigned(&p-pillars)+2,pane ? Glazing : Frame);
            auto result=submit({part->tag,pane ? 55u : 44u,
                                pane ? p.gw : p.w,pane ? p.gh : p.h,5},&t,1,true);
            end();
            return result;
        };
        for (int s : {-1,1}) {
            assert(submitPair(p.frame,false,s)==Staging);
            assert(submitPair(p.glass,true,s)==Displayed);
            assert(last.pillar==&p && !last.age);
            nextFrame();
        }
        assert(submitPair(p.frame,false,1)==Staging);
        assert(submitPair({310,130,320,140},true,1)==Displayed);
        nextFrame();
        assert(last.age==1);
        assert(submitPair({310,130,320,140},false,1)==Staging);
        assert(submitPair(p.glass,true,1)==Displayed);
        nextFrame();
        assert(last.age==2);
        for (unsigned age=3;age<=8;++age) {
            assert(submitPair(p.glass,true,1)==Displayed);
            nextFrame();
            assert(last.age==age);
        }
        // Recovery expired. Glass alone cannot display the old pose, but
        // a fresh opaque measurement can complete this frame in reverse.
        assert(submitPair(p.glass,true,1)==Staging);
        assert(!cockpitDrawn() && earlyGlassCaptured);
        assert(submitPair(p.frame,false,1)==Displayed);
        assert(last.pillar==&p && !last.age);
        nextFrame();
        exterior();
    }
    std::fprintf(stderr,"stress displayed=%u restored=%u\n",completed,restored);
}

void gauges() {
    using namespace instruments;
    constexpr Paint green{0,.5,0},orange{.5,.25,0},red{.5,0,0};
    glDisable(GL_BLEND);
    glClearColor(.008f,.016f,.032f,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glViewport(0,0,2400,1200);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,480,240,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_TEXTURE_2D);
    for (int i=0;i<12;++i) {
        const int x=60+120*(i%4), y=40+80*(i/4);
        Panel p[]={{{},green},{{},orange},{{},red}};
        if (i%3==1) { p[0].signal=orange; p[1].signal=green; p[2].signal={.5,.5,0}; }
        if (i%3==2) { p[0].signal=red; p[1].signal={0,0,0}; p[2].signal=green; }
        if (i==11) { p[1].alpha=0; p[2].alpha=.4; }
        glPushMatrix();
        // Supply the live rectangles and the prerequisite gauge mask.
        // Exercise the same color parsing and dispatch as the Glide hook.
        const bool mako=i>=10, amber=i>=5 && !mako;
        canopy::showingCourier=mako;
        dials::boraActive=amber;
        dials::seen=(1u<<Backing)|(1u<<Port)|(1u<<Starboard)|(1u<<Fields);
        const unsigned size=i<5 ? 128 : 256;
        const uint64_t tag=mako ? courier::profile : profiles[i].tag;
        p[0].box=mako ? Rect{313,379,46,36} : profiles[i].hull;
        if (mako) {
            glTranslated(x-334.8,y-402,0);
            p[1].box={286,373,84,26};
            p[2].box={290,394,96,38};
        } else if (amber) {
            glTranslated(x-576,y-403,0);
            p[1].box={529,371,79,42};
            p[2].box={541,386,84,51};
        } else {
            glTranslated(x-463.5,y-430,0);
            p[1].box={421,404,82,29};
            p[2].box={421,425,85,33};
        }
        flight::Mesh mesh;
        std::vector<TColorStruct> colors;
        for (auto& part:p) {
            const auto& r=part.box;
            flight::quad(mesh,r.left,r.top,r.right(),r.bottom());
            const float r0=float(part.signal.r),g=float(part.signal.g),b=float(part.signal.b),a=float(part.alpha);
            const TColorStruct c{r0,g,b,a,r0,g,b,a,r0,g,b,a};
            colors.insert(colors.end(),2,c);
        }
        assert(dials::draw({tag,0,size,size,2},mesh.data(),colors.data(),nullptr,6));
        assert(dials::seen&(1u<<Shields));
        dials::present();
        glPopMatrix();
        assert(glIsEnabled(GL_TEXTURE_2D) && glIsEnabled(GL_DEPTH_TEST) && !glIsEnabled(GL_BLEND));
        assert(glGetError()==GL_NO_ERROR);
    }
    glDisable(GL_TEXTURE_2D);
    glDisable(GL_DEPTH_TEST);
    glEnable(GL_BLEND);
    glBlendFunc(GL_DST_COLOR,GL_ONE);
    glColor3d(1,1,1);
    glRectd(0,0,480,240);
    std::vector<unsigned char> pixels(2400*1200*3);
    glReadPixels(0,0,2400,1200,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    FILE* output=std::fopen("gauges.raw","wb");
    assert(output && std::fwrite(pixels.data(),1,pixels.size(),output)==pixels.size());
    std::fclose(output);
}

int main() {
    _set_error_mode(_OUT_TO_STDERR);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,3840,2160,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.cColorBits=32;
    fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context));
    std::fprintf(stderr,"%s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    presentation::active.wide=true;
    OpenGL.WindowWidth=2880;
    OpenGL.WindowHeight=2160;
    glViewport(480,0,2880,2160);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    stress();
    gauges();
    dials::release();
    canopy::release();
    scene::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
"""


@unittest.skipUnless(os.name == "nt", "Windows WGL integration")
class CockpitAndShields(unittest.TestCase):
    def test_moving_cockpits_and_holograms(self):
        from PIL import Image

        cache = Path(os.environ.get("GLIDE_SOURCES", sources.ROOT / "sources"))
        if not (cache / sources.REVISION / "GL/glext.h").exists():
            self.skipTest("Requires cached OpenGL headers and typeface")
        env = compiler_environment()
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            for header in sources.HEADERS:
                path = work / header.name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(header.read(cache / sources.REVISION, False))
            (work / "GlOgl.h").write_text(GLOGL, encoding="ascii")
            (work / "GLRender.h").write_text(GLRENDER, encoding="ascii")
            (work / "driver.cpp").write_text(DRIVER, encoding="ascii")
            with patch.object(typeface, "CACHE", cache / "type"):
                typeface.embed(work)
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/std:c++17", "/EHsc", "/O2", "/W2",
                "/D_CRT_SECURE_NO_WARNINGS", f"/I{work}", f"/I{INCLUDE}", f"/I{HERE / 'renderer'}",
                "driver.cpp", str(INCLUDE / "scene.cpp"), str(INCLUDE / "lettering.cpp"),
                "opengl32.lib", "gdi32.lib", "user32.lib",
            ], env=env, cwd=work, check=True, timeout=120)
            for name in (*cabin.WIDE_PACKS, *cabin.WIDE_FULL_PACKS):
                (work / name).write_bytes(cabin.pack_named(name))
            subprocess.run([str(work / "driver.exe")], cwd=work, check=True, timeout=90)
            image = Image.frombytes("RGB", (2400, 1200), (work / "gauges.raw").read_bytes(), "raw", "RGB", 0, -1)
            PREVIEW.parent.mkdir(parents=True, exist_ok=True)
            image.save(PREVIEW)
            for i in range(12):
                x, y = 300 + 600 * (i % 4), 200 + 400 * (i // 4)
                body = image.crop((x-55, y-35, x+55, y+35))
                self.assertGreater(len(set(body.getdata())), 8)
            # The continuous GalSpan bevel peaks at half the live signal.
            fore = image.crop((220, 75, 380, 112))
            aft = image.crop((220, 288, 380, 325))
            self.assertTrue(any(120 <= r <= 130 and 58 <= g <= 66 for r, g, b in fore.getdata()))
            self.assertTrue(any(120 <= r <= 130 and g < 10 for r, g, b in aft.getdata()))
            # Last Mako has a zero-alpha fore reading and 40% green aft.
            self.assertLess(max(image.crop((2020, 860, 2180, 898)).getchannel("G").getdata()), 20)
            # Mako's aft plate reflects 59-64% of the signal, over the dark backing.
            edge = image.crop((2122, 1105, 2123, 1145)).getchannel("G")
            samples = [g for g in edge.getdata() if g > 20]
            self.assertTrue(samples)
            self.assertIn(samples[-1], range(63, 73))
