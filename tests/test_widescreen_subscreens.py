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


INCLUDES = r"""
#include "lettering.cpp"
#include "terminal_screens.cpp"
#include "job_board.cpp"
#include "map_ui.cpp"
#include "rooms.cpp"
#include "frontend_screens.cpp"
#include "materials.cpp"
namespace cadence { void present(bool) {} void cancel() {} }
namespace plates { bool requested() { return true; } void present() {} void release() {} }
namespace comm_portraits { void release() {} }
namespace encyclopedia_plates { void release() {} }
namespace media_plates { void release() {} }
namespace dials { void present() {} void release() {} }
"""

GEOMETRY = r"""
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

"""

FIXTURE = INCLUDES + GEOMETRY + r"""
static int expected=-1;
static void inspectSwap(HDC) {
    // Read the scaled or native display before SwapBuffers.
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glReadBuffer(GL_BACK);
    const int edge=desktopWidth/8;
    for (int x:{0,edge/2,edge-1,desktopWidth-edge,desktopWidth-edge/2,desktopWidth-1}) {
        unsigned char p[4];
        glReadPixels(x,desktopHeight/2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
        if (expected<0) assert(!p[0] && !p[1] && !p[2]);
        else assert(p[expected]>p[(expected+1)%3] && p[expected]>p[(expected+2)%3]);
    }
    assert(glGetError()==GL_NO_ERROR);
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
        if (channel>=0)
            themed+=p[channel]>p[(channel+1)%3] && p[channel]>p[(channel+2)%3];
    }
    if (channel<0) { assert(lit>480*2160/2); return; } // Room, chart or static sky
    // The loadout recess now closes beyond the old edge.
    if (lit<480*2160*98/100 || themed<=480*2160*9/10)
        fprintf(stderr,"edge %d channel %d lit %u themed %u\n",x,channel,lit,themed);
    assert(lit>=480*2160*98/100 && themed>480*2160*9/10);
    // Alternating logical scan rows in the middle of the glass.
    const int i=(1080*480+235)*3+channel;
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
                // A single full-width projection rounds tessellated edges
                // differently. Bound both mean error and changed geometry.
                unsigned delta=0,changed=0;
                for (int y=0;y<2160;++y) {
                    // The aspect label intentionally changes between modes.
                    int start=options && y>=99 && y<216 ? 1269 : 0;
                    int i=(2880*y+start)*3;
                    for (;i<(y+1)*2880*3;++i) {
                        const int d=std::abs(int(center[i])-classic[i]);
                        delta+=d;
                        changed+=d>4;
                    }
                }
                assert(delta<2880*2160 && changed<center.size()/100);
            }
        }
    }
}

int main() {
    _set_error_mode(_OUT_TO_STDERR);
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
                assert(handled==(terminal_screens::frame.screen==terminal_screens::Screen::Shipyard ||
                                 terminal_screens::frame.screen==terminal_screens::Screen::Debriefing || i==5));
            });
        },sheet.theme!=navigation::Violet,index==unsigned(terminal_screens::Screen::Options));
    }
    for (const auto& sheet:contracts::sheets) exercise(channel[sheet.theme],[&] {
        tiles(sheet,[](materials::Key k,int i) {
            assert(contracts::draw(k,v,colors,uv,2)==(i==5));
        });
        contracts::present();
    },sheet.theme!=navigation::Violet);
    for (const auto& sheet:navigation::sheets) exercise(-1,[&] {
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
    for (unsigned i=0;i<frontend::count;++i) exercise(i<=4 ? -1 : 1,[&] {
        tiles(frontend::sheets[i],[](materials::Key k,int n) {
            const auto screen=frontend_screens::submit(k,v,colors,2,true);
            assert((screen!=frontend::Screen::Count)==(n==5));
            if (n==5) frontend::render(screen);
        });
        frontend_screens::present();
    });
    exercise(-1,[] {
        for (unsigned i=0;i<deck::Hangar;++i) {
            const auto& r=deck::europa[i];
            quad(r.rect.left+.24f,r.rect.top-.24f,r.rect.width,r.rect.height);
            for (auto& t:v) t.az=t.bz=t.cz=.25f;
            materials::current={r.tag[0],0,r.width,r.height,11};
            materials::batch(v,colors,uv,2,true,GR_DEPTHBUFFER_WBUFFER,true,true);
            assert(rooms::draw(materials::selected(),v,colors,uv,2)==(i==5));
            if (i==5) {
                assert(rooms::frame.active && rooms::frame.layout().slot==3);
                if (presentation::active.wide) assert(rooms::states[deck::Europa].image.wide.texture);
            }
        }
    },false);
    rooms::present();
    for (int x:{0,3360}) for (auto c:read(x,480)) assert(!c);
    rooms::release();
    navigation::release();
    contracts::release();
    lettering::release();
    // Now exercise the actual observation and pre-swap paths with survey off.
    // The previous direct draw tests bypassed both original-art fallthrough
    // and the WorldView state set by the moving hangar.
    presentation::target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
    for (int width:{1920,3840}) {
        desktopWidth=width; desktopHeight=width*9/16;
        assert(presentation::tryContext(nullptr,3840,child,dc,rc));
        assert(bool(presentation::defaultFbo())==(width==1920) && scene::api.load() && !materials::surveyFrame());
        printf("Testing %dx%d target=%u\n",desktopWidth,desktopHeight,presentation::defaultFbo());
        auto submit=[](materials::Key k) {
            materials::current=k;
            for (auto& t:v) t.az=t.bz=t.cz=.25f;
            materials::batch(v,colors,uv,2,true,GR_DEPTHBUFFER_WBUFFER,false,OpenGL.Blend);
        };
        auto finish=[&](int channel,bool redirect=false) {
            // A color clear after submission must not erase the pending frame.
            glDisable(GL_SCISSOR_TEST);
            glClearColor(0,0,0,1);
            glClear(GL_COLOR_BUFFER_BIT);
            glEnable(GL_SCISSOR_TEST);
            glScissor(480,0,2880,2160);
            glClearColor(.3f,.4f,.5f,1);
            glClear(GL_COLOR_BUFFER_BIT);
            glColorMask(GL_FALSE,GL_FALSE,GL_FALSE,GL_FALSE);
            GLuint scratch=0;
            if (redirect) {
                scene::api.genFramebuffers(1,&scratch);
                scene::api.bindFramebuffer(GL_DRAW_FRAMEBUFFER,scratch);
            }
            materials::present();
            if (redirect) {
                GLint draw=0,read=0;
                glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
                glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);
                assert(GLuint(draw)==scratch && GLuint(read)==presentation::defaultFbo());
                scene::api.bindFramebuffer(GL_DRAW_FRAMEBUFFER,presentation::defaultFbo());
                scene::api.deleteFramebuffers(1,&scratch);
            }
            GLboolean mask[4];
            glGetBooleanv(GL_COLOR_WRITEMASK,mask);
            assert(!mask[0] && !mask[1] && !mask[2] && !mask[3]);
            glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
            unsigned char p[4];
            for (int x:{480,3359}) {
                glReadPixels(x,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
                assert(p[0]==76 || p[0]==77);
                assert(p[1]==102 && (p[2]==127 || p[2]==128));
            }
            expected=channel;
            presentation::swap(dc);
        };
        auto page=[&](const navigation::Sheet& sheet) {
            quad(0,0,256,256,0); // Opaque draw, no usable vertex alpha.
            submit({sheet.tags[0],0,256,256,11});
            finish(channel[sheet.theme]);
        };
        for (auto& sheet:terminal_screens::sheets) page(sheet);
        for (auto& sheet:contracts::sheets) page(sheet);
        for (auto& sheet:navigation::sheets) page(sheet);
        quad(514,425,140,29);
        const materials::Key nav{0x8cb709b739d48411ULL,0,256,32,11};
        glViewport(480,0,2880,2160);
        {
            presentation::WorldView preview(false,true);
            assert(preview.expanded && presentation::flight && presentation::widePlate);
        }
        submit(nav);
        assert(!rooms::draw(nav,v,colors,uv,2));
        finish(-1); // No procedural overlay on the cleared Hangar.
        finish(-1); // No state carried into the next frame.
        quad(500,441,139,28);
        submit({123,0,256,32,11});
        finish(1);
        quad(514,425,140,29);
        v[0].az=.125f;
        materials::batch(v,colors,uv,2,true,GR_DEPTHBUFFER_WBUFFER,true,false);
        finish(-1); // Reject a perspective triangle in the same bounding box.
        quad(300,423,208,29);
        submit(nav);
        finish(-1);
        quad(514,425,140,29);
        presentation::active.wide=false;
        submit(nav);
        presentation::active.wide=true;
        finish(-1);
        // An incomplete Europa wall and its directory must never generate glass.
        quad(0,0,256,256);
        const materials::Key wall{deck::europa[deck::Wall1].tag[0],0,256,256,11};
        submit(wall);
        assert(!rooms::draw(wall,v,colors,uv,2));
        finish(-1,true);
        submit({});
        finish(-1); // A generic top-left tile is insufficient.
        submit({});
        quad(384,0,256,180);
        submit({});
        finish(-1);
        submit({});
        finish(-1); // Unkeyed directory alone.
        submit({0xeffbd7744341d725ULL,0,256,256,2});
        finish(-1);
        // The real NAV3 rows end at x638. Loadout adds Launch at y356.
        for (int y:{356,392,428}) {
            quad(498,float(y),140,29);
            submit(nav);
            finish(1);
            materials::select(999); // Cache miss, no survey or replacement.
            assert(!materials::selected().tag);
            materials::batch(v,colors,uv,2,true,GR_DEPTHBUFFER_WBUFFER,true,true);
            finish(1,true);
        }
        quad(498,380,140,29);
        submit({});
        finish(-1);
        quad(498,392,140,29);
        v[0].az=.125f;
        materials::batch(v,colors,uv,2,true,GR_DEPTHBUFFER_WBUFFER,true,true);
        finish(-1);
        for (auto screen:{terminal_screens::Screen::Shipyard,terminal_screens::Screen::Loadout}) {
            const auto& sheet=terminal_screens::sheets[unsigned(screen)];
            quad(256,0,256,256);
            submit({sheet.tags[1],0,256,256,11});
            finish(1); // The leading tile was not identified.
            OpenGL.Blend=true;
            OpenGL.SrcBlend=GL_SRC_ALPHA;
            quad(0,0,256,256,0);
            submit({sheet.tags[0],0,256,256,11});
            finish(-1); // Respect an intentional fade to black.
            OpenGL.Blend=false;
            tiles(sheet,[](materials::Key k,int) {
                materials::current=k;
                materials::batch(v,colors,uv,2,true,GR_DEPTHBUFFER_WBUFFER,true,true);
                terminal_screens::draw(k,v,colors,uv,2);
            });
            assert(presentation::widePlate && !presentation::flight);
            finish(1,true); // A subsequent clear invalidates the early wings.
            finish(-1);
        }
        presentation::target.release();
        assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
        ReleaseDC(child,dc);
        presentation::close();
    }
}
"""
