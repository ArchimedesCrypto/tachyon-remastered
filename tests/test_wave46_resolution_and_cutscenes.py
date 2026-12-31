"""Native and overridden fullscreen rasters on an isolated x86 WGL child."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.test_presentation import compile_presentation
from tests.test_renderer import HERE
from tools.glide import cabin, rooms, worlds


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class NativeResolution(unittest.TestCase):
    def test_fullscreen(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            shutil.copyfile(HERE / "renderer/cockpit.h", root / "cockpit.h")
            exe = compile_presentation(root, BODY)
            for name in ("LabCabinWide.pack", "LabPegasusCabinWide.pack", "LabArchangelCabinWide.pack"):
                (root / name).write_bytes(cabin.pack_named(name))
            (root / "LabRoomWide3.pack").write_bytes(rooms.pack(3, wide=True))
            for slot in (1, 9):
                path = worlds.ROOT / (worlds.MAPS[slot][0] + ".png")
                (root / f"LabWorld{slot}.pack").write_bytes(worlds.pack(slot, path))
            subprocess.run([exe], cwd=root, check=True, timeout=120)


BODY = r"""
RenderStruct OGLRender{};
#undef near
#include "cockpit.h"
#include "canopy.cpp"
#include "worlds.cpp"
#include "dials.cpp"
#include "lettering.cpp"
#include <chrono>
namespace placement { void flush() { canopy::flush(); } }
namespace materials { bool surveyFrame() { return false; } }
static void inspectSwap(HDC) {}

static void geometry(int h) {
    using namespace presentation;
    for (bool wide:{false,true}) {
        Layout l{wide,0,h};
        const int x=wide ? 2*h/9 : 0, w=4*h/3;
        auto raster=l.drawable(), safe=l.safe();
        assert(raster.width==w+2*x && raster.height==h && safe.width==w && safe.x==x && safe.height==h);
        for (auto pass:{Pass::Safe,Pass::Wide}) {
            auto v=l.full(pass).viewport;
            assert(v.x==(pass==Pass::Wide ? 0 : x) && v.width==raster.width-2*v.x && v.height==h && !v.y);
        }
        const int pad=int(std::ceil(2.*h/480));
        int clip[]={x+pad,pad,w-2*pad,h-2*pad};
        assert(l.coversSafe(clip));
        --clip[2];
        assert(!l.coversSafe(clip));
        Pixel p{};
        for (int j=0;j<480;++j) for (int i=0;i<640;++i) {
            auto a=l.raster(i,j);
            assert(l.click(raster,a.x,a.y,p) && p.x==i && p.y==j);
        }
        assert(!l.click(raster,x+w,0,p) && !l.click(raster,x,h,p));
        auto d=l.relative(raster,l.scale(),-l.scale());
        assert(d.x==1 && d.y==-1);
    }
}

static unsigned lit(int x,int y,int w,int h) {
    std::vector<unsigned char> pixels(w*h*4);
    glReadPixels(x,y,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
    unsigned count=0;
    for (size_t i=0;i<pixels.size();i+=4)
        if (pixels[i]>2 || pixels[i+1]>2 || pixels[i+2]>2) ++count;
    return count;
}

static void filters(GLuint texture) {
    glPushAttrib(GL_TEXTURE_BIT);
    glBindTexture(GL_TEXTURE_2D,texture);
    GLint minify=0,magnify=0,mip=-1;
    glGetTexParameteriv(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,&minify);
    glGetTexParameteriv(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,&magnify);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&mip);
    assert(minify==GL_LINEAR && magnify==GL_LINEAR && !mip);
    glPopAttrib();
}

// Same decoded bytes and fresh objects on both paths. Exclude IO and CRC.
static void benchmark(GLuint image,bool rgba) {
    glPushAttrib(GL_TEXTURE_BIT);
    glBindTexture(GL_TEXTURE_2D,image);
    GLenum format=rgba ? GL_RGBA : GL_RGB;
    std::vector<unsigned char> pixels(3840*2160*(rgba ? 4 : 3));
    glGetTexImage(GL_TEXTURE_2D,0,format,GL_UNSIGNED_BYTE,pixels.data());
    for (bool legacy:{true,false}) {
        GLuint id=0;
        glGenTextures(1,&id);
        glBindTexture(GL_TEXTURE_2D,id);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
        if (legacy) glTexParameteri(GL_TEXTURE_2D,GL_GENERATE_MIPMAP,GL_TRUE);
        glFinish();
        using Clock=std::chrono::steady_clock;
        auto start=Clock::now();
        glTexImage2D(GL_TEXTURE_2D,0,rgba ? GL_RGBA8 : GL_RGB8,3840,2160,0,format,GL_UNSIGNED_BYTE,pixels.data());
        glFinish();
        double ms=std::chrono::duration<double,std::milli>(Clock::now()-start).count();
        printf("%s %s %.3f ms\n",rgba ? "Archangel CAB4" : "RoomWide3",legacy ? "legacy" : "linear",ms);
        glDeleteTextures(1,&id);
    }
    glPopAttrib();
}

static void cabinAndHud(int ship) {
    const auto& l=presentation::active;
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    const auto result=ship ? flight::pillared(canopy::pillars[ship-2]) : flight::orion();
    assert(result==canopy::Displayed && canopy::last.plate.wide);
    GLuint texture=canopy::last.plate.image->texture;
    filters(texture);
    if (ship==7 && l.height==2160) benchmark(texture,true);
    unsigned left=lit(0,0,l.safeX(),l.height), right=lit(l.safeX()+l.safeWidth(),0,l.safeX(),l.height);
    printf("h=%d ship=%d lit wings %u %u\n",l.height,ship,left,right);
    assert(left>1000 && right>1000);
    GLint box[4];
    glGetIntegerv(GL_VIEWPORT,box);
    assert(box[0]==l.safeX() && box[2]==l.safeWidth() && box[3]==l.height);
    glClear(GL_COLOR_BUFFER_BIT);
    flight::Mesh mesh;
    flight::quad(mesh,257,379,386,466);
    const TColorStruct dark{0,0,0,1,0,0,0,1,0,0,0,1}, black[]={dark,dark};
    assert(dials::draw({0x82d210cf8fb2e953ULL,0,256,256,2},mesh.data(),black,nullptr,2));
    assert(lit(int(l.raster(257,0).x),0,int(129*l.scale()),int(105*l.scale()))>100);
    mesh.clear();
    flight::quad(mesh,100,100,107,112);
    const TColorStruct bright{1,1,1,1,1,1,1,1,1,1,1,1}, white[]={bright,bright};
    const TTextureStruct glyph[]={{.015625f,.0625f,0,1,.125f,.0625f,0,1,.015625f,.8125f,0,1},
                                  {.015625f,.8125f,0,1,.125f,.0625f,0,1,.125f,.8125f,0,1}};
    assert(lettering::draw({0x12bcb5f457169746ULL,0,64,16,2},mesh.data(),white,glyph,2,{},false));
    assert(lit(int(l.raster(100,0).x),int(368*l.scale()),int(7*l.scale()),int(12*l.scale()))>5);
    dials::present();
    canopy::present();
    canopy::leaveView();
    presentation::widePlate=false;
}

static void render(int w,int h,int expected,const char* overrideHeight=nullptr) {
    using namespace presentation;
    desktopWidth=w; desktopHeight=h;
    SetEnvironmentVariableA("TACHYON_RENDER_HEIGHT",overrideHeight);
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(tryContext(nullptr,3840,child,dc,rc) && scene::api.load());
    assert(active.height==expected && OpenGL.WindowWidth==active.safeWidth() && OpenGL.WindowHeight==expected);
    const auto area=presentation::display;
    printf("%s %dx%d+%d+%d internal=%dx%d FBO=%u\n",glGetString(GL_RENDERER),area.width,area.height,
           area.x,area.y,active.wideWidth(),active.height,defaultFbo());
    assert(bool(defaultFbo())==(area.height!=expected || area.width!=active.wideWidth()));
    if (w==2160) assert(area.y==112 && area.height==1215 && !defaultFbo());
    glViewport(offset(),0,active.safeWidth(),active.height);
    glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrtho(0,640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    if (!defaultFbo()) {
        station::Backdrop room;
        assert(station::backdrop(room,3));
        filters(room.wide.texture);
        assert(lit(0,0,offset(),expected)>1000 && lit(w-offset(),0,offset(),expected)>1000);
        if (expected==2160) benchmark(room.wide.texture,false);
        room.release();
        if (expected==2160) {
            glPushAttrib(GL_TEXTURE_BIT);
            for (unsigned slot:{1u,9u}) {
                const GLuint id=worlds::texture(slot);
                assert(id);
                glBindTexture(GL_TEXTURE_2D,id);
                GLint filter=0,last=0;
                glGetTexParameteriv(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,&filter);
                glGetTexLevelParameteriv(GL_TEXTURE_2D,slot==1 ? 12 : 11,GL_TEXTURE_WIDTH,&last);
                assert(filter==GL_LINEAR_MIPMAP_LINEAR && last==1);
            }
            glPopAttrib();
            worlds::release();
        }
        widePlate=false;
        for (int ship:{0,6,7}) cabinAndHud(ship);
        assert(toggle() && !active.wide && active.height==expected);
        assert(toggle() && active.wide && !defaultFbo());
    }
    dials::release(); canopy::release(); lettering::release(); scene::release();
    releaseTargets();
    assert(glGetError()==GL_NO_ERROR);
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc); presentation::close();
}

int main() {
    _set_error_mode(_OUT_TO_STDERR);
    UserConfig.InitFullScreen=true;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.ZNear=-1; OpenGL.ZFar=0;
    for (int h:{1080,1215,1440,2160}) geometry(h);
    SetEnvironmentVariableA("TACHYON_RENDER_HEIGHT","auto");
    assert(presentation::renderHeight(4320)==2160 && presentation::renderHeight(480)==720);
    assert(presentation::renderHeight(1219)==1215 && presentation::renderHeight(1220)==1224);
    SetEnvironmentVariableA("TACHYON_RENDER_HEIGHT","1080x");
    assert(presentation::renderHeight(1440)==1440);
    render(1920,1080,1080);
    render(2160,1440,1215,"auto");
    render(2560,1440,1440);
    render(3840,2160,2160);
    render(1920,1080,2160,"2160");
    render(3840,2160,1080,"1079");
}
"""
