// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cstdio>
#include <io.h>
#include <fcntl.h>
#include "airframe.cpp"
#undef near
#undef far
#include "placement.cpp"
#include "layout.h"

OpenGLStruct OpenGL{};
GlideStruct Glide{};
void GlideMsg(const char*,...) {}
namespace presentation { Layout active{}; bool widePlate=false; }
bool art=true;
namespace plates {
bool enabled() { return art; }
bool mapped(const materials::Key&) { return false; }
}
namespace canopy {
void flush() {}
void present() {}
bool courierView() { return false; }
bool kiteView() { return false; }
}
namespace bolts { void release() {} }
namespace worlds { void release() {} }
namespace architecture { void release() {} }
namespace drive { void release() {} }
namespace canopy { void release() {} }
namespace aperture {
void release() {}
bool hold(const materials::Key&,const TVertexStruct*,const TColorStruct*,const TTextureStruct*,long,unsigned) { return false; }
bool paintedTunnel() { return false; }
bool hasTunnel() { return false; }
void finish(unsigned) {}
void endFrame() {}
}
namespace drive { bool draw(const Frame&,Pass,double) { return false; } }

using namespace registration;
using namespace airframe;

static void checkDraw(unsigned i,double depth) {
    Frame pose{{0,0,-depth},{1,0,0},{0,1,0},{0,0,1},::fleet::profiles[i].scale,
               0,0,{},::fleet::profiles[i].hull};
    static DepthGrid empty;
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    assert(draw(pose,empty));
    assert(residents<=3 && recent[0]==&airframe::fleet[i]);
    assert(glIsTexture(recent[0]->asset.maps[1]));
    assert(glGetError()==GL_NO_ERROR);
    std::vector<float> z(512*512);
    glReadPixels(1184,824,512,512,GL_DEPTH_COMPONENT,GL_FLOAT,z.data());
    unsigned covered=0;
    for (float d:z) if (d<1) ++covered;
    assert(covered>20);
}

struct Batch {
    materials::Key key{};
    std::vector<TVertexStruct> triangles;
};

static void replay(unsigned i) {
    unsigned n=0;
    assert(fread(&n,4,1,stdin)==1 && n && n<=32);
    std::vector<Batch> batches(n);
    for (auto& b:batches) {
        unsigned count=0;
        assert(fread(&b.key.tag,8,1,stdin)==1 && fread(&b.key.width,4,1,stdin)==1 &&
               fread(&b.key.height,4,1,stdin)==1 && fread(&count,4,1,stdin)==1 && count<=1000);
        b.key.palette=0x4d118319;
        b.key.format=5;
        b.triangles.resize(count);
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),count,stdin)==count);
    }
    auto run=[&](bool expected) {
        const unsigned before=placement::replaced;
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        for (auto& b:batches) {
            placement::batch(b.key,b.triangles.data(),long(b.triangles.size()),true);
            // Solid stock sentinel on whichever target the driver chose.
            glColor3ub(255,0,0);
            glRecti(0,0,640,480);
            placement::end();
        }
        Frame pose{};
        if (expected) {
            auto& group=placement::exterior;
            printf("Hull %u: %u materials / %u landmarks / %u points\n",
                   i,group.distinct,group.count,group.envelope.points);
            fflush(stdout);
            assert(group.fit(pose) && pose.hull==::fleet::profiles[i].hull);
            assert((pose.origin-Vec{0,0,-60}).length()<.05 && pose.up.y>.99 && pose.forward.x>.59);
        }
        placement::flush();
        assert(placement::replaced==before+unsigned(expected));
        unsigned char pixel[4];
        glReadPixels(30,30,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        assert(pixel[0]==(expected ? 0 : 255) && !pixel[1] && !pixel[2]);
        assert(glGetError()==GL_NO_ERROR);
        placement::present();
    };
    // Mixing in a different fighter must restore the whole staged layer.
    const auto saved=batches.back().key;
    for (const auto& s : ::fleet::surfaces) {
        if (s.owners & (1u<<i)) continue;
        batches.back().key={s.tag,saved.palette,s.width,s.height,5};
        break;
    }
    run(false);
    batches.back().key=saved;
    assert(!available());
    art=false;
    run(false);
    art=true;
    for (int test=0; test<2; ++test) {
        const char* path=airframe::fleet[i].path;
        assert(!rename(path,"held.pack"));
        if (test) {
            FILE* bad=fopen(path,"wb");
            assert(bad && fwrite("SHP1\004\0\0\0\0\0\0\0oops",16,1,bad)==1 && !fclose(bad));
        }
        run(false);
        assert(airframe::fleet[i].tried && !available());
        if (test) assert(!remove(path));
        assert(!rename("held.pack",path));
        airframe::release();
    }
    run(true);
    assert(airframe::fleet[i].ready);
    airframe::release();
}

int main(int argc,char**) {
    static_assert(sizeof(void*)==4 && sizeof(TVertexStruct)==48,"x86 Glide");
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,2880,2160,nullptr,nullptr,nullptr,nullptr);
    assert(window);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA;
    fmt.cColorBits=32;
    fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context) && scene::api.load());
    printf("x86 WGL %s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    Glide.WindowWidth=640;
    Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    OpenGL.WindowWidth=2880;
    OpenGL.WindowHeight=2160;
    glViewport(0,0,2880,2160);
    glEnable(GL_DEPTH_TEST);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    assert(!available());
    if (argc>1) {
        _setmode(_fileno(stdin),_O_BINARY);
        for (unsigned i=0;i<9;++i) replay(i);
    }
    for (unsigned i=0;i<9;++i) {
        auto& study=airframe::fleet[i];
        assert(!study.tried);
        checkDraw(i,40);
        checkDraw(i,500);
        assert(study.samples[0] && study.samples[1]);
        if (i==2) checkDraw(0,40);
        if (i==3) assert(airframe::fleet[0].ready && !airframe::fleet[1].tried);
    }
    assert(residents==3);
    checkDraw(1,40);
    static DepthGrid empty;
    Frame pose{{0,0,-60},{1,0,0},{0,1,0},{0,0,1},1,0,0};
    assert(draw(pose,empty) && kite.ready && residents==2);
    pose.hull=Hull::Sable;
    assert(draw(pose,empty) && airframe::sable.ready && residents==1);
    const GLuint first=kite.asset.maps[1], second=airframe::sable.asset.maps[1];
    for (unsigned i=0;i<9;++i) {
        checkDraw(i,40);
        assert(residents==1 && kite.asset.maps[1]==first && airframe::sable.asset.maps[1]==second);
    }
    GLuint id=recent[0]->asset.maps[1];
    airframe::release();
    assert(!glIsTexture(first) && !glIsTexture(second) && !glIsTexture(id) && !available() && !residents);
    for (auto& study:airframe::fleet) assert(!study.tried && !study.ready);
    placement::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
