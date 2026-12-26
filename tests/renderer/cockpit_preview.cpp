// SPDX-License-Identifier: LGPL-2.1-or-later
// Private 4K composites from the production canopy, staging, dials and lettering
// units on a real WGL context. All panels are synthetic. No game data is read.
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <string>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "layout.h"
#include "scene.h"
#include "airframe.h"
#include "courier_dials.h"
#include "dials.h"
#include "glyphs.h"
#include "placement.h"
#include "cockpit.h"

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

using instruments::Paint;
struct Field { double x,y,w,h; Paint tone; };

TColorStruct flat(Paint p) {
    const float r=float(p.r), g=float(p.g), b=float(p.b);
    return {r,g,b,1,r,g,b,1,r,g,b,1};
}

void panel(uint64_t tag,unsigned size,std::initializer_list<Field> fields) {
    flight::Mesh mesh;
    std::vector<TColorStruct> colors;
    for (const auto& f : fields) {
        flight::quad(mesh,f.x,f.y,f.x+f.w,f.y+f.h);
        colors.insert(colors.end(),2,flat(f.tone));
    }
    std::vector<TTextureStruct> uv(mesh.size());
    if (!dials::draw({tag,0,size,size,2},mesh.data(),colors.data(),uv.data(),long(mesh.size()))) {
        std::fprintf(stderr,"Retained panel %016llx\n",tag);
        std::exit(3);
    }
}

void text(const char* words,double x,double y,double pitch,double width,double height,lettering::Style style,Paint tone) {
    for (;*words;++words,x+=pitch) {
        if (*words==' ') continue;
        const lettering::Page* page=nullptr;
        for (const auto& p : lettering::pages)
            if (p.style==style && std::strchr(p.chars,*words)) { page=&p; break; }
        assert(page);
        const double column=page->columns[std::strchr(page->chars,*words)-page->chars];
        flight::Mesh mesh;
        flight::quad(mesh,x,y,x+width,y+height);
        TColorStruct colors[]={flat(tone),flat(tone)};
        const float l=float(column/page->width), r=float((column+6)/page->width);
        const float t=1/16.f, b=(style==lettering::Weapon ? 9 : 14)/16.f;
        TTextureStruct uv[2]{};
        uv[0]={l,t,0,1,r,t,0,1,l,b,0,1};
        uv[1]={l,b,0,1,r,t,0,1,r,b,0,1};
        if (!dials::draw({page->tag,0,page->width,16,2},mesh.data(),colors,uv,2)) {
            std::fprintf(stderr,"Retained letter %c\n",*words);
            std::exit(3);
        }
    }
}

constexpr Paint black{0,0,0}, green{0,.5,0}, red{.5,0,0}, orange{.5,.25,0};

void orionHud() {
    constexpr uint64_t dial=0x82d210cf8fb2e953ULL, corners=0x43f45f8b53b8e995ULL,
                       marks=0x8827dd41eea72d28ULL, fill=0x059e5035861cba45ULL;
    constexpr Paint base{.23,.01,.5}, caption{.235,0,.314};
    panel(dial,256,{{257,379,129,87,black}});
    panel(corners,256,{{3,348,93,119,base},{96,338,256,128,base}});
    panel(dial,256,{{352,338,256,128,base},{608,381,29,84,base}});
    panel(corners,256,{{3,313,7,45,base},{183,361,41,15,black},{419,361,41,15,black}});
    panel(marks,256,{{526,413,102,8,black},{526,427,102,8,black},{526,441,102,8,black},{526,455,102,8,black},
        {99,399,119,26,black},{99,439,119,26,black},{242,346,79,13,black},{242,362,79,13,black},
        {322,346,79,13,black},{322,362,79,13,black}});
    panel(corners,256,{{5,355,89,91,black}});
    panel(fill,256,{{96,383,147,78,black},{401,383,208,78,black},{608,383,27,78,black}});
    panel(0xab5fbcbbfff3ed7aULL,128,{{438,412,56,33,green},{421,404,82,29,green},{421,425,85,33,green}});
    panel(corners,256,{{301,223,37,37,{.5,0,.5}}});
    panel(marks,256,{{396,364,21,60,green},{227,373,21,50,red},{565,414,24,6,green},{553,428,48,6,green},
        {565,442,24,6,green},{528,456,98,6,green}});
    text("VELOCITY",117,363,7,7,12,lettering::Label,caption);
    text("THRUST",477,363,7,7,12,lettering::Label,caption);
    text("540",203,362,7,6,14,lettering::Speed,green);
    text("100",422,362,7,6,14,lettering::Speed,orange);
    text("GRAVITY",338,346,7,6,12,lettering::Label,red);
    text("RADIATION",251,362,7,6,12,lettering::Label,red);
}

void makoHud() {
    using namespace instruments::courier;
    constexpr Paint bezel{0,.498,.035}, caption{0,.36,.005};
    panel(display,256,{{150,361,129,87,black}});
    panel(legend,256,{{25,338,256,128,bezel},{281,338,256,128,bezel}});
    panel(display,256,{{537,346,96,120,bezel},{240,340,41,12,black},{143,452,41,12,black},
        {25,382,103,7,black},{25,396,103,7,black},{25,410,103,7,black},{25,424,103,7,black},
        {392,362,121,26,black},{392,422,121,26,black},{288,340,83,13,black},{288,356,83,13,black},
        {288,437,83,13,black},{288,453,83,13,black},{539,348,92,116,black}});
    panel(display,256,{{296,218,51,48,bezel},{190,431,70,32,green},{25,386,48,3,green},{25,400,80,3,green},
        {25,414,60,3,green},{25,428,103,3,green},{47,462,64,3,orange}});
    panel(corners,256,{{266,357,15,15,{.039,.039,.039}},{143,432,15,15,{.039,.039,.039}}});
    panel(profile,256,{{313,379,46,36,green},{286,373,84,26,green},{290,394,96,38,green}});
    panel(display,256,{{392,385,121,3,green},{392,445,90,3,orange},{519,368,5,61,{.498,0,0}}});
    panel(lamps,256,{{498,362,5,5,green},{498,422,5,5,red}});
    text("540",243,340,7,6,14,lettering::Speed,green);
    text("100",146,452,7,6,14,lettering::Speed,green);
    text("GLINT",396,366,7,7,7,lettering::Weapon,caption);
}

int main(int argc,char** argv) {
    // name, ship 0 or 1, wide mode, instruments
    assert(argc==5);
    constexpr int width=3840, height=2160;
    const bool sable=std::atoi(argv[2])!=0, instruments=std::atoi(argv[4])!=0;
    presentation::active.wide=std::atoi(argv[3])!=0;
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,width,height,nullptr,nullptr,nullptr,nullptr);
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
    OpenGL.WindowWidth=2880;
    OpenGL.WindowHeight=height;

    // Both strips begin with an obvious stale color, like a room kept by the back buffer.
    glClearColor(1,0,1,1);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    const int left=presentation::offset();
    glEnable(GL_SCISSOR_TEST);
    glScissor(left,0,2880,height);
    glClearColor(.004f,.006f,.014f,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glDisable(GL_SCISSOR_TEST);
    glViewport(left,0,2880,height);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glPointSize(2);
    glBegin(GL_POINTS);
    unsigned seed=42;
    const auto random=[&]() { seed=1664525*seed+1013904223; return (seed>>8)/16777216.; };
    for (int i=0;i<2400;++i) {
        const double b=random(), glow=.03+.42*b*b*b*b;
        glColor3d(.8*glow,.9*glow,glow);
        const double x=640*random();
        glVertex2d(x,480*random());
    }
    glEnd();

    assert((sable ? flight::mako() : flight::orion())==canopy::Displayed);
    GLint view[4], scissor=glIsEnabled(GL_SCISSOR_TEST);
    glGetIntegerv(GL_VIEWPORT,view);
    assert(view[0]==left && view[2]==2880 && !scissor);
    if (instruments) sable ? makoHud() : orionHud();
    // The closing pass doubles the picture in place.
    glEnable(GL_BLEND);
    glDisable(GL_TEXTURE_2D);
    glBlendFunc(GL_DST_COLOR,GL_ONE);
    if (flight::finish(1)==canopy::Original) {
        assert(!presentation::active.wide);
        glDisable(GL_DEPTH_TEST);
        glColor3d(1,1,1);
        glRectd(0,0,639,479);
    }
    glFinish();
    std::vector<unsigned char> pixels(width*height*3);
    glReadPixels(0,0,width,height,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    assert(glGetError()==GL_NO_ERROR);
    FILE* output=std::fopen((std::string(argv[1])+".raw").c_str(),"wb");
    assert(output && std::fwrite(pixels.data(),1,pixels.size(),output)==pixels.size());
    std::fclose(output);
    canopy::present();
    dials::release();
    canopy::release();
    scene::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
