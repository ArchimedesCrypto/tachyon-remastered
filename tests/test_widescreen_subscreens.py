"""Exercise station and front-end dispatch on a hidden x86 WGL drawable."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tools.glide import rooms


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class WidescreenSubscreens(unittest.TestCase):
    def test_station_and_frontend(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, FIXTURE)
            for slot in (2, 3):
                for wide in (False, True):
                    name = "LabRoomWide" if wide else "LabRoom"
                    (root / f"{name}{slot}.pack").write_bytes(rooms.pack(slot, wide=wide))
            subprocess.run([exe], cwd=root, check=True, timeout=120)


FIXTURE = r"""
#include "lettering.cpp"
#include "terminal_screens.cpp"
#include "job_board.cpp"
#include "map_ui.cpp"
#include "rooms.cpp"
#include "frontend_screens.cpp"
bool materials::surveyFrame() { return false; }
static void inspectSwap(HDC) { assert(false); }

static TVertexStruct v[2];
static TColorStruct colors[2];
static TTextureStruct uv[2];
static void quad(float x,float y,float w,float h,float a=1) {
    v[0]={x,y,0,1,x+w,y,0,1,x,y+h,0,1};
    v[1]={x,y+h,0,1,x+w,y,0,1,x+w,y+h,0,1};
    constexpr float f=240.f/255;
    colors[0]=colors[1]={f,f,f,a,f,f,f,a,f,f,f,a};
}

template<class Submit>
static void tiles(const navigation::Sheet& sheet,Submit submit) {
    for (int i=0;i<6;++i) {
        const unsigned width=i%3==2 ? 128 : 256;
        quad(256*(i%3),256*(i/3),width,i<3 ? 256 : 224);
        submit(materials::Key{sheet.tags[i],0,width,256,11},i);
    }
}

using Bytes=std::vector<unsigned char>;
static Bytes read(int x,int w) {
    Bytes pixels(w*2160*3);
    glReadPixels(x,0,w,2160,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    assert(glGetError()==GL_NO_ERROR);
    return pixels;
}

static void checkWing(int x,int channel) {
    const auto pixels=read(x,480);
    unsigned lit=0, themed=0;
    for (size_t i=0;i<pixels.size();i+=3) {
        const auto* p=&pixels[i];
        lit+=p[0] || p[1] || p[2];
        if (channel==3) themed+=p[2]>=p[1] && p[1]>p[0]; // Ice
        else if (channel>=0)
            themed+=p[channel]>p[(channel+1)%3] && p[channel]>p[(channel+2)%3];
    }
    if (channel<0) { assert(lit>480*2160/2); return; } // Europa artwork
    assert(lit==480*2160 && themed>480*2160*9/10);
    // Alternating logical scan rows in the middle of the glass.
    const int i=(1080*480+235)*3+(channel==3 ? 2 : channel);
    assert(pixels[i]>pixels[i+5*480*3]);
}

template<class Render>
static void exercise(int channel,Render render,bool compare=true,bool options=false) {
    using namespace presentation;
    Bytes classic;
    for (bool wide : {false,true}) {
        active.wide=wide;
        const auto s=active.safe();
        glDisable(GL_SCISSOR_TEST);
        glClear(GL_COLOR_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        glScissor(s.x,0,s.width,s.height);
        glViewport(s.x,0,s.width,s.height);
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        glOrtho(0,640,480,0,-1,1);
        glMatrixMode(GL_MODELVIEW);
        GLdouble before[16],after[16];
        glGetDoublev(GL_PROJECTION_MATRIX,before);
        assert(!widePlate);
        render();
        assert(widePlate==wide);
        GLint mode,box[4];
        glGetIntegerv(GL_MATRIX_MODE,&mode);
        assert(mode==GL_MODELVIEW && glIsEnabled(GL_SCISSOR_TEST));
        glGetDoublev(GL_PROJECTION_MATRIX,after);
        assert(!memcmp(before,after,sizeof(before)));
        for (auto token : {GL_VIEWPORT,GL_SCISSOR_BOX}) {
            glGetIntegerv(token,box);
            assert(box[0]==s.x && !box[1] && box[2]==2880 && box[3]==2160);
        }
        rooms::present();
        assert(!widePlate && glGetError()==GL_NO_ERROR);
        if (!wide) {
            // Extra storage on this drawable acts as a guard beyond classic.
            for (auto c:read(2880,960)) assert(!c);
            if (compare) {
                // Moving the viewport can change subpixel rounding. Replay
                // classic at the same physical origin for a byte-exact check.
                glDisable(GL_SCISSOR_TEST);
                glClear(GL_COLOR_BUFFER_BIT);
                glEnable(GL_SCISSOR_TEST);
                glScissor(480,0,2880,2160);
                glViewport(480,0,2880,2160);
                render();
                assert(!widePlate);
                rooms::present();
                classic=read(480,2880);
            }
        } else {
            checkWing(0,channel);
            checkWing(3360,channel);
            if (compare) {
                const auto center=read(480,2880);
                for (int y=0;y<2160;++y) {
                    // The aspect label intentionally changes between modes.
                    int start=options && y>=99 && y<216 ? 1269 : 0;
                    int i=(2880*y+start)*3;
                    assert(!memcmp(&center[i],&classic[i],(2880-start)*3));
                }
            }
        }
    }
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    desktopWidth=3840;
    desktopHeight=2160;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=1;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.DstBlend=GL_ONE_MINUS_SRC_ALPHA;
    HWND child{};
    HDC dc{};
    HGLRC rc{};
    assert(presentation::tryContext(nullptr,3840,child,dc,rc));
    printf("Subscreens x86 %s\n",glGetString(GL_RENDERER));
    fflush(stdout);
    constexpr int channel[]={1,0,2};
    for (const auto& sheet:terminal_screens::sheets) {
        const auto index=(&sheet-terminal_screens::sheets)%terminal_screens::count;
        exercise(channel[sheet.theme],[&] {
            terminal_screens::reset();
            tiles(sheet,[](materials::Key k,int i) {
                bool handled=terminal_screens::draw(k,v,colors,uv,2);
                assert(handled==(terminal_screens::frame.screen==terminal_screens::Screen::Shipyard || i==5));
            });
        },true,index==unsigned(terminal_screens::Screen::Options));
    }
    for (const auto& sheet:contracts::sheets) exercise(channel[sheet.theme],[&] {
        tiles(sheet,[](materials::Key k,int i) {
            assert(contracts::draw(k,v,colors,uv,2)==(i==5));
        });
        contracts::present();
    });
    for (const auto& sheet:navigation::sheets) exercise(channel[sheet.theme],[&] {
        tiles(sheet,[](materials::Key k,int) {
            assert(!navigation::draw(k,v,colors,uv,2,true));
        });
        for (const auto& cloud:navigation::clouds) {
            auto b=cloud.box;
            quad(b.left,b.top,b.width,b.height,128.f/255);
            assert(navigation::draw({cloud.key,0,256,cloud.height,11},v,colors,uv,2,true)
                   ==(&cloud==&navigation::clouds[6]));
        }
        navigation::present();
    },false);
    for (unsigned i=0;i<frontend::count;++i) exercise(i==0 ? 3 : i<=4 ? 2 : 1,[&] {
        tiles(frontend::sheets[i],[](materials::Key k,int n) {
            const auto screen=frontend_screens::submit(k,v,colors,2,true);
            assert((screen!=frontend::Screen::Count)==(n==5));
            if (n==5) frontend::render(screen);
        });
        frontend_screens::present();
    });
    // The rotating berth and the static Europa room follow separate paths.
    exercise(1,[] {
        const materials::Key nav{0x8cb709b739d48411ULL,0,256,32,11};
        quad(514,423,140,29);
        assert(!rooms::draw(nav,v,colors,uv,2) && !presentation::widePlate);
        quad(514,425,140,29);
        assert(!rooms::draw(nav,v,colors,uv,2));
    });
    exercise(-1,[] {
        for (unsigned i=0;i<deck::Hangar;++i) {
            const auto& r=deck::europa[i];
            quad(r.rect.left,r.rect.top,r.rect.width,r.rect.height);
            assert(rooms::draw({r.tag[0],0,r.width,r.height,11},v,colors,uv,2)==(i==5));
        }
    },false);
    rooms::present();
    for (int x:{0,3360}) for (auto c:read(x,480)) assert(!c);
    rooms::release();
    navigation::release();
    contracts::release();
    lettering::release();
    presentation::target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}
"""
