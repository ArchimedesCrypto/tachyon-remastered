"""Exercise first-frame UI dispatch with real pack tables and x86 WGL readback."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tools.glide import shipyard_views, ui_icons


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class ShipyardPolish(unittest.TestCase):
    def test_first_frame_text_and_switches(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, UI)
            (root / "LabIcons.pack").write_bytes(ui_icons.pack())
            (root / "LabShipyard.pack").write_bytes(shipyard_views.pack())
            subprocess.run([exe], cwd=root, check=True, timeout=90)


UI = r"""
#include "lettering.cpp"
#include "terminal_screens.cpp"
#include "job_board.cpp"
bool materials::surveyFrame() { return false; }
static void inspectSwap(HDC) { assert(false); }

static TVertexStruct v[2];
static TColorStruct colors[2];
static TTextureStruct uv[2];
static void quad(float x,float y,float w,float h,float tone=240.f/255,float a=1) {
    v[0]={x,y,0,1,x+w,y,0,1,x,y+h,0,1};
    v[1]={x,y+h,0,1,x+w,y,0,1,x+w,y+h,0,1};
    colors[0]=colors[1]={tone,tone,tone,a,tone,tone,tone,a,tone,tone,tone,a};
}

static bool submit(materials::Key key) {
    return terminal_screens::draw(key,v,colors,uv,2);
}

static void glyph() {
    glClear(GL_COLOR_BUFFER_BIT);
    quad(100,150,9,12,.8f,.6f);
    const float l=11.f/128,r=19.f/128,t=1.f/16,b=13.f/16;
    uv[0]={l,t,0,1,r,t,0,1,l,b,0,1};
    uv[1]={l,b,0,1,r,t,0,1,r,b,0,1};
    const materials::Key key{0xe22ea67202ef14c7ULL,0,128,16,2};
    assert(submit(key));
    unsigned char pixels[64*64];
    glReadPixels(930,1420,64,64,GL_RED,GL_UNSIGNED_BYTE,pixels);
    int lit=0,edge=0;
    for (auto p:pixels) {
        if (p>115) ++lit;
        if (p>5 && p<100) ++edge;
        assert(p<=124);
    }
    assert(lit>20 && edge>10);
    uv[0].as+=.03f;
    assert(!submit(key));
    assert(glGetError()==GL_NO_ERROR);
}

int main() {
    using namespace presentation;
    static_assert(sizeof(void*)==4,"x86 required");
    desktopWidth=3840; desktopHeight=2160;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.DstBlend=GL_ONE_MINUS_SRC_ALPHA;
    HWND child{};
    HDC dc{};
    HGLRC rc{};
    assert(tryContext(nullptr,3840,child,dc,rc));
    printf("Shipyard x86 %s\n",glGetString(GL_RENDERER));
    glViewport(480,0,2880,2160);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    ui_icons::warm();
    assert(ui_icons::shipyard::views.file && ui_icons::cache.file);
    assert(!ui_icons::shipyard::views.recent[0].name && !ui_icons::cache.recent[0].name);
    for (unsigned n:{0u,8u,16u,22u}) {
        terminal_screens::reset();
        const auto& sheet=terminal_screens::sheets[n];
        for (int i=0;i<6;++i) {
            const unsigned width=i%3==2 ? 128 : 256;
            quad(256*(i%3),256*(i/3),width,i<3 ? 256 : 224,
                 n==22 ? 240.f/255 : .65f,n==22 ? 1.f : .5f);
            assert(submit({sheet.tags[i],0,width,256,11})==(n!=22 || i==5));
            if (!i && n!=22) {
                unsigned char rgb[4]{};
                glReadPixels(500,2000,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
                assert(rgb[0] || rgb[1] || rgb[2]);
            }
        }
        if (n==22) {
            quad(83,442,22,22);
            assert(!submit({0xf745085d9fee787bULL,0,32,32,11}) && aspectHover);
            input(false,true,true);
            assert(!active.wide);
            input(false,false,true);
            input(true,false,true);
            assert(active.wide);
        } else glyph();
    }
    for (auto tag:{0x81451cd5be1688fcULL,0xa9a04da4401d4a92ULL,0x5bed6ca051548c76ULL}) {
        terminal_screens::reset();
        quad(0,0,256,256);
        assert(!submit({tag,0,256,256,11}));
        glyph();
    }
    terminal_screens::reset();
    quad(0,0,255,256);
    assert(!submit({terminal_screens::sheets[0].tags[0],0,256,256,11}));
    assert(!terminal_screens::textScreen());
    for (unsigned slot:{1u,2u,3u,4u,5u,16u,1u}) {
        const auto& tile=shipyard_views_keys::entries[slot-1];
        quad(120,34,155,220);
        assert(ui_icons::draw({tile.tag,0,tile.width,tile.height,11},v,2,uv));
        assert(ui_icons::shipyard::views.recent[0].slot==slot);
        const auto& item=ui_icons::catalog.entries[slot];
        quad(36,72,item.width,item.height);
        assert(ui_icons::draw({item.tag,0,item.width,item.height,11},v,2,uv));
        assert(ui_icons::cache.recent[0].slot==slot);
        assert(glGetError()==GL_NO_ERROR);
    }
    ui_icons::release();
    lettering::release();
    target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}
"""
