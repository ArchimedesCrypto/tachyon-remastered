// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <vector>
#include "airframe.cpp"
#include "scene.cpp"
#include "driver_effects.cpp"
#include "ui_icons.cpp"
#pragma comment(lib,"opengl32.lib")
#pragma comment(lib,"user32.lib")
#pragma comment(lib,"gdi32.lib")

OpenGLStruct OpenGL{};
GlideStruct Glide{};
ConfigStruct UserConfig{};
void GlideMsg(const char*,...) {}
bool plates::enabled() { return true; }
namespace drive { bool boostCard(const light::Bounds&,float&) { return false; } }
namespace bolts { bool projectileCard(const light::Bounds&,bool,float&) { return false; } }

static int desktopWidth,desktopHeight;
static bool limited=false;
static void query(GLenum key,GLint* out) {
    glGetIntegerv(key,out);
    if (limited && key==GL_MAX_RENDERBUFFER_SIZE) *out=2048;
}
static void inspectSwap(HDC);
// Use real child windows and contexts without changing the desktop or taking focus.
#define GetSystemMetrics(id) ((id)==SM_CXSCREEN ? desktopWidth : desktopHeight)
#define ShowWindow(hwnd,cmd) ((void)0)
#define glGetIntegerv query
#define SwapBuffers inspectSwap
#include "presentation.h"
#undef SwapBuffers
#undef glGetIntegerv
#undef ShowWindow
#undef GetSystemMetrics

static void inspectSwap(HDC dc) {
    using namespace presentation;
    const auto area=presentation::display;
    GLint fbo=-1;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&fbo);
    assert(!fbo);
    scene::api.bindFramebuffer(GL_READ_FRAMEBUFFER,0);
    glReadBuffer(GL_BACK);
    std::vector<unsigned char> rgb(area.width*area.height*3);
    glPixelStorei(GL_PACK_ALIGNMENT,1);
    glReadPixels(0,0,area.width,area.height,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
    unsigned lit=0;
    for (auto channel:rgb) if (channel) ++lit;
    printf(" %u",lit);
    fflush(stdout);
    assert(lit>100 && glGetError()==GL_NO_ERROR);
    assert(SwapBuffers(dc));
}

static void present(HDC dc) {
    glEnable(GL_SCISSOR_TEST);
    glScissor(0,0,1,1);
    presentation::swap(dc);
    GLint read=-1;
    glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);
    assert(GLuint(read)==presentation::defaultFbo() && scene::backBuffer());
    assert(glIsEnabled(GL_SCISSOR_TEST) && glGetError()==GL_NO_ERROR);
    glDisable(GL_SCISSOR_TEST);
}

static void exercise(int w,int h,bool wide,presentation::Rect expected) {
    using namespace presentation;
    desktopWidth=w;
    desktopHeight=h;
    OpenGL.WindowWidth=2880;
    OpenGL.WindowHeight=2160;
    HWND child{};
    HGLRC rc{};
    HDC dc{};
    if (wide) assert(tryWide(nullptr,child,dc,rc));
    else assert(tryContext(nullptr,2880,child,dc,rc));
    const auto area=presentation::display;
    assert(active.wide==wide && area.x==expected.x && area.y==expected.y &&
           area.width==expected.width && area.height==expected.height);
    const auto raster=active.drawable();
    assert(bool(defaultFbo())==(area.width!=raster.width || area.height!=raster.height));
    assert(OpenGL.WindowWidth==2880 && OpenGL.WindowHeight==2160);
    assert(scene::api.load() && scene::backBuffer());
    printf("\nx86 %s %dx%d -> %dx%d+%d+%d FBO=%u lit RGB channels (sky WGT1 SHP1)",
           glGetString(GL_RENDERER),w,h,area.width,area.height,area.x,area.y,defaultFbo());
    glViewport(offset(),0,2880,2160);
    glOrtho(0,640,480,0,-1,1);
    glEnable(GL_TEXTURE_2D);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    std::vector<unsigned char> source(256*256*3,128);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,256,256,0,GL_RGB,GL_UNSIGNED_BYTE,source.data());
    const TTextureStruct uv[]={{0,0,0,1,1,0,0,1,0,1,0,1},{0,1,0,1,1,0,0,1,1,1,0,1}};
    const TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1}, colors[]={white,white};
    TVertexStruct v[]={{120,40,0,1,520,40,0,1,120,440,0,1},
                       {120,440,0,1,520,40,0,1,520,440,0,1}};
    glClear(GL_COLOR_BUFFER_BIT);
    assert(driver_effects::begin({sky::entries[0].tag,0,256,256,11},v,colors,uv,2));
    glBegin(GL_QUADS);
    glTexCoord2f(0,0); glVertex2i(120,40);
    glTexCoord2f(1,0); glVertex2i(520,40);
    glTexCoord2f(1,1); glVertex2i(520,440);
    glTexCoord2f(0,1); glVertex2i(120,440);
    glEnd();
    driver_effects::end();
    present(dc);

    glClear(GL_COLOR_BUFFER_BIT);
    const auto& tile=ui_widgets_keys::entries[0];
    TVertexStruct quad[]={{32,40,0,1,288,40,0,1,32,296,0,1},
                          {32,296,0,1,288,40,0,1,288,296,0,1}};
    assert(ui_icons::draw({tile.tag,0,256,256,11},quad,2,uv));
    present(dc);

    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    glEnable(GL_DEPTH_TEST);
    assert(scene::begin(true) && !scene::backBuffer());
    static registration::DepthGrid empty;
    registration::Frame pose{{0,0,-60},{1,0,0},{0,1,0},{0,0,1},1,0,0};
    assert(airframe::draw(pose,empty));
    scene::end();
    assert(scene::opaqueDepth());
    scene::restore(false);
    present(dc);
    ui_icons::release();
    driver_effects::release();
    airframe::release();
    scene::release();
    target.release();
    assert(!defaultFbo() && glGetError()==GL_NO_ERROR);
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    SetEnvironmentVariableA("TACHYON_SKY",nullptr);
    Glide.WindowWidth=640;
    Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    exercise(2560,1440,false,{320,0,1920,1440});
    exercise(2560,1440,true,{0,0,2560,1440});
    exercise(1920,1080,false,{240,0,1440,1080});
    exercise(1920,1080,true,{0,0,1920,1080});
    exercise(3840,2160,false,{480,0,2880,2160});
    exercise(3840,2160,true,{0,0,3840,2160});
    exercise(3440,1440,true,{440,0,2560,1440});
    exercise(1707,960,false,{213,0,1280,960});
    exercise(640,480,true,{0,60,640,360});
    puts("");
    // Simulate a driver with no UHD renderbuffer support. The wide candidate
    // must tear down fully before the safe child falls back to native size.
    desktopWidth=2560;
    desktopHeight=1440;
    limited=true;
    HWND child{};
    HGLRC rc{};
    HDC dc{};
    assert(!presentation::tryWide(nullptr,child,dc,rc));
    assert(!wglGetCurrentContext() && !presentation::active.wide);
    assert(presentation::tryContext(nullptr,2880,child,dc,rc));
    assert(OpenGL.WindowWidth==1920 && OpenGL.WindowHeight==1440);
    assert(!presentation::defaultFbo() && scene::backBuffer() && glGetError()==GL_NO_ERROR);
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc);
    presentation::close();
}
