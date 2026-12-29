"""Retail-keyed station batches and aspect transitions on a real x86 WGL drawable."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tests.test_widescreen_subscreens import FIXTURE
from tools.glide import rgb, rooms


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class WideRoomsHangarCtrlW(unittest.TestCase):
    def test_rooms_hangar_and_toggle(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = compile_presentation(root, FIXTURE.split("int main()")[0] + BODY)
            for slot in range(1, 10):
                for wide in (False, True):
                    packet = rooms.pack(slot, wide=wide)
                    name, magic, width = ("RoomWide", b"BAY2", 3840) if wide else ("Room", b"BAY1", 2880)
                    self.assertEqual(rgb.HEADER.unpack_from(packet)[:4], (magic, slot, width, 2160))
                    (root / f"Lab{name}{slot}.pack").write_bytes(packet)
            subprocess.run([exe], cwd=root, check=True, timeout=150)


BODY = r"""
static void plane() {
    for (auto& t:v) t.az=t.bz=t.cz=.25f;
}

static void stationFrames() {
    using namespace presentation;
    for (bool wide:{false,true}) {
        active.wide=wide;
        glViewport(offset(),0,2880,2160);
        glMatrixMode(GL_PROJECTION);
        glLoadIdentity();
        glOrtho(0,640,480,0,-1,1);
        glMatrixMode(GL_MODELVIEW);
        for (const auto& layout:deck::layouts) {
            glClear(GL_COLOR_BUFFER_BIT);
            OpenGL.Blend=!wide;
            for (unsigned i=0;i<deck::Hangar;++i) {
                const auto& r=layout.regions[i];
                quad(r.rect.left-.22f,r.rect.top+.22f,r.rect.width,r.rect.height,wide ? 0 : 1);
                plane();
                const auto opaque=deck::opaqueWalls[&layout-deck::layouts][i];
                materials::Key k{wide && opaque ? opaque : r.tag[0],0,r.width,r.height,11};
                if (!i) {
                    v[1].cz=.5f;
                    assert(!rooms::draw(k,v,colors,uv,2) && !rooms::frame.next);
                    plane();
                }
                rooms::observe(k,v,colors,2);
                assert(rooms::draw(k,v,colors,uv,2)==(i==5));
                assert(v[1].cz==.25f);
            }
            assert(rooms::frame.active && rooms::frame.layout().slot==layout.slot && widePlate==wide);
            const auto& image=rooms::states[rooms::frame.room].image;
            assert(wide ? image.wide.texture : image.centered.texture);
            rooms::present();
            if (wide) { checkWing(0,-1); checkWing(3360,-1); }
            assert(glGetError()==GL_NO_ERROR);
        }
        // Slot 2 is the interactive chart. Seven clouds complete the sheet.
        OpenGL.Blend=false;
        tiles(navigation::sheets[0],[](materials::Key k,int) {
            plane();
            for (auto& c:colors) c.aa=c.ba=c.ca=0;
            assert(!rooms::chart(k,v,colors,uv,2,false));
        });
        OpenGL.Blend=true;
        for (const auto& cloud:navigation::clouds) {
            const auto b=cloud.box;
            quad(b.left,b.top,b.width,b.height,128.f/255);
            plane();
            assert(rooms::chart({cloud.key,0,256,cloud.height,11},v,colors,uv,2,false)
                   ==(&cloud==&navigation::clouds[6]));
        }
        assert(wide ? navigation::picture.wide.texture : navigation::picture.centered.texture);
        navigation::present();
        rooms::present();
    }
    navigation::release();
    rooms::release();
}

static void berth(HDC dc) {
    using namespace presentation;
    OpenGL.Blend=false;
    OpenGL.Texture=true;
    Glide.State.DepthBufferWritting=true;
    glViewport(480,0,2880,2160);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glClear(GL_COLOR_BUFFER_BIT);
    quad(1,1,638,478);
    plane();
    v[0].bz=v[1].bz=v[1].cz=.5f;
    bool sky=false;
    const materials::Key pad{0x12eedd36de9508e1ULL,0x8d1717b3,256,256,5};
    const bool spatial=worldBatch(pad,v,2,false,false,sky);
    {
        WorldView world(sky,spatial);
        assert(world.expanded && hangarFrame && flight && widePlate);
        GLdouble m[16];
        glGetDoublev(GL_PROJECTION_MATRIX,m);
        assert(std::abs(m[0]*3840+m[5]*2160)<.001);
        glColor3f(1,0,0);
        glBegin(GL_TRIANGLES);
        for (auto& t:v) {
            glVertex3f(t.ax,t.ay,t.az);
            glVertex3f(t.bx,t.by,t.bz);
            glVertex3f(t.cx,t.cy,t.cz);
        }
        glEnd();
    }
    quad(514,425,140,29);
    plane();
    const materials::Key nav{0x8cb709b739d48411ULL,0,256,32,11};
    rooms::observe(nav,v,colors,2);
    assert(!worldBatch(nav,v,2,false,false,sky));
    {
        WorldView button;
        assert(!button.expanded);
        GLint vp[4];
        glGetIntegerv(GL_VIEWPORT,vp);
        assert(vp[0]==480 && vp[2]==2880);
    }
    rooms::present();
    for (int x:{0,3360}) {
        auto pixels=read(x,480);
        for (size_t i=0;i<pixels.size();i+=3)
            assert(pixels[i]==255 && !pixels[i+1] && !pixels[i+2]);
    }
    expected=0;
    swap(dc);
    assert(glGetError()==GL_NO_ERROR);
}

static void chord() {
    using namespace presentation;
    input(true,false,true,true,1000);
    assert(!active.wide && preference==0 && aspectNotice);
    const DWORD start=aspectStarted;
    for (DWORD i=1010;i<1100;i+=10) input(true,false,true,true,i);
    input(false,false,true,false,1100);
    input(true,false,true,true,1120); // switch bounce
    input(false,false,true,true,1400); // Ctrl released, W still down
    input(true,false,true,true,1700);
    assert(!active.wide && aspectStarted==start);
    glClear(GL_COLOR_BUFFER_BIT);
    rooms::aspectIndicator(start+500);
    auto pixels=read(1200,480);
    unsigned ink=0;
    for (int y=2000;y<2060;++y) for (int x=0;x<480;++x)
        ink+=pixels[(y*480+x)*3]>180;
    assert(ink>200);
    rooms::aspectIndicator(start+1500);
    assert(!aspectNotice);
    input(false,false,true,false,1800);
    input(true,false,true,true,1900);
    assert(active.wide && preference==1 && aspectNotice && glGetError()==GL_NO_ERROR);
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.ZNear=-1; OpenGL.ZFar=1;
    OpenGL.DstBlend=GL_ONE_MINUS_SRC_ALPHA;
    OpenGL.SrcBlend=GL_SRC_ALPHA;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    for (int width:{3840,2560,1920}) {
        desktopWidth=width; desktopHeight=width*9/16;
        HWND child{}; HDC dc{}; HGLRC rc{};
        assert(presentation::tryContext(nullptr,3840,child,dc,rc) && scene::api.load());
        printf("Hangar %s %dx%d\n",glGetString(GL_RENDERER),desktopWidth,desktopHeight);
        if (width==3840) stationFrames();
        berth(dc);
        chord();
        lettering::release();
        presentation::target.release();
        assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
        ReleaseDC(child,dc);
        presentation::close();
    }
}
"""
