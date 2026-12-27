// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <vector>
#include "scene.cpp"
#include "driver_effects.cpp"
#pragma comment(lib,"opengl32.lib")
#pragma comment(lib,"user32.lib")
#pragma comment(lib,"gdi32.lib")

OpenGLStruct OpenGL{};
GlideStruct Glide{};
void GlideMsg(const char*,...) {}
namespace presentation { Layout active{}; bool widePlate=false; }
namespace drive { bool boostCard(const light::Bounds&,float&) { return false; } }
namespace bolts { bool projectileCard(const light::Bounds&,bool,float&) { return false; } }

int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    constexpr int W=3840,H=2160;
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,W,H,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.cColorBits=32;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context));
    printf("Sky x86 WGL %s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    Glide.WindowWidth=640;
    Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    glViewport(0,0,W,H);
    glOrtho(0,640,480,0,-1,1);
    glEnable(GL_TEXTURE_2D);
    glDisable(GL_DITHER);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    const TTextureStruct uv[]={{0,0,0,1,1,0,0,1,0,1,0,1},{0,1,0,1,1,0,0,1,1,1,0,1}};
    const TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1}, colors[]={white,white};
    using namespace driver_effects;
    for (unsigned index : {0,7,16,48}) {
        const auto& e=sky::entries[index];
        unsigned size=e.kind==sky::FogFrame ? 64 : 256;
        materials::Key key{e.tag,0,size,size,11};
        std::vector<unsigned char> source(size*size*3,128);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,size,size,0,GL_RGB,GL_UNSIGNED_BYTE,source.data());
        auto start=[&](float side) {
            float x=120+side,y=40+side;
            TVertexStruct v[]={{120,40,0,1,x,40,0,1,120,y,0,1},
                               {120,y,0,1,x,40,0,1,x,y,0,1}};
            return begin(key,v,colors,uv,2);
        };
        auto render=[&](bool expected) {
            glClear(GL_COLOR_BUFFER_BIT);
            bool active=start(400);
            assert(active==expected);
            glBegin(GL_QUADS);
            glTexCoord2f(0,0); glVertex2i(120,40);
            glTexCoord2f(1,0); glVertex2i(520,40);
            glTexCoord2f(1,1); glVertex2i(520,440);
            glTexCoord2f(0,1); glVertex2i(120,440);
            glEnd();
            if (active) end();
            std::vector<unsigned char> line(2400*3);
            glReadPixels(720,H/2,2400,1,GL_RGB,GL_UNSIGNED_BYTE,line.data());
            assert(scene::backBuffer() && glGetError()==GL_NO_ERROR);
            return line;
        };
        assert(SetEnvironmentVariableA("TACHYON_SKY","0"));
        auto stock=render(false);
        assert(!ctx.skyProgram && stock==std::vector<unsigned char>(stock.size(),128));
        release();
        assert(SetEnvironmentVariableA("TACHYON_SKY",nullptr));
        auto enhanced=render(e.kind!=sky::Planet);
        assert(ctx.skyProgram && (stock!=enhanced)==(e.kind!=sky::Planet));
        glEnable(GL_FOG);
        assert(!start(400));
        glDisable(GL_FOG);
        glDrawBuffer(GL_FRONT);
        assert(!start(400));
        glDrawBuffer(GL_BACK);
        if (e.kind==sky::Nebula) assert(!start(240));
        release();
        assert(glGetError()==GL_NO_ERROR);
        printf("role %u default vs SKY=0 changed=%d\n",unsigned(e.kind),stock!=enhanced);
    }
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
