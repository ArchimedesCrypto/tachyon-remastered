// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include "frontend_screens.h"

using namespace frontend;

void classify() {
    constexpr Screen expected[]={Screen::Wait,Screen::Splash,Screen::Credits,Screen::Cabinet,
        Screen::Face,Screen::Connect,Screen::Watermark,Screen::Lobby,Screen::List,
        Screen::Login,Screen::Ipx,Screen::Host,Screen::HostAlt,Screen::BaseWar,Screen::Deathmatch};
    static_assert(sizeof(expected)/sizeof(*expected)==count);
    for (unsigned p=0;p<count;++p) {
        Sequence state;
        auto submit=[&](unsigned i,int error=0) {
            const unsigned w=i%3==2 ? 128 : 256;
            materials::Key key{sheets[p].tags[i],0,w,256,11};
            instruments::Rect box{int(i%3)*256,int(i/3)*256,int(w),i<3 ? 256 : 224};
            switch (error) {
            case 1: key.tag=sheets[(p+1)%count].tags[i]; break;
            case 2: ++key.palette; break;
            case 3: --key.width; break;
            case 4: --key.height; break;
            case 5: --key.format; break;
            case 6: ++box.top; break;
            case 7: ++box.left; break;
            case 8: --box.width; break;
            case 9: --box.height; break;
            }
            return state.accept(key,box);
        };
        for (unsigned bad=0;bad<6;++bad) for (int change=1;change<=9;++change) {
            state={};
            for (unsigned i=0;i<6;++i) assert(!submit(i,i==bad ? change : 0));
            assert(state.screen==Screen::Count);
            for (unsigned i=0;i<6;++i) assert(submit(i)==(i==5));
            assert(state.screen==expected[p]);
            for (unsigned i=0;i<6;++i) assert(!submit(i));
        }
    }
}

#ifdef FRONTEND_PREVIEW
#include "layout.h"
namespace presentation { Layout active{}; bool widePlate=false; }
#include <windows.h>
#include <GL/gl.h>
#include <cstdio>
#include <vector>

void preview() {
    constexpr int width=2880,height=2160;
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,width,height,nullptr,nullptr,nullptr,nullptr);
    assert(window);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA;
    fmt.cColorBits=32;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context));
    std::printf("%s\n",glGetString(GL_RENDERER));
    glViewport(0,0,width,height);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    std::vector<unsigned char> pixels(width*height*3);
    for (unsigned i=0;i<count;++i) {
        glClear(GL_COLOR_BUFFER_BIT);
        GLuint texture=0;
        char file[32];
        std::snprintf(file,sizeof(file),"%u.rgb",i);
        if (FILE* input=std::fopen(file,"rb")) {
            assert(std::fread(pixels.data(),1,pixels.size(),input)==pixels.size());
            std::fclose(input);
            glGenTextures(1,&texture);
            glBindTexture(GL_TEXTURE_2D,texture);
            glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
            glTexImage2D(GL_TEXTURE_2D,0,GL_RGB,width,height,0,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
        }
        render(static_cast<Screen>(i),texture);
        glReadPixels(0,0,width,height,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
        assert(glGetError()==GL_NO_ERROR);
        std::snprintf(file,sizeof(file),"%u.raw",i);
        FILE* output=std::fopen(file,"wb");
        assert(output && std::fwrite(pixels.data(),1,pixels.size(),output)==pixels.size());
        std::fclose(output);
        glDeleteTextures(1,&texture);
    }
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
#endif

int main(int argc,char**) {
    classify();
#ifdef FRONTEND_PREVIEW
    if (argc>1) preview();
#else
    (void)argc;
#endif
}
