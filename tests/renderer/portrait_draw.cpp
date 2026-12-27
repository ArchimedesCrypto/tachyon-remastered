// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <iterator>
#include <vector>
#include "comm_portraits.cpp"
#pragma comment(lib, "opengl32.lib")
#pragma comment(lib, "user32.lib")
#pragma comment(lib, "gdi32.lib")

GlideStruct Glide = {};
bool active = true;
bool plates::enabled() { return active; }

int main() {
    static_assert(sizeof(void*)==4, "exercise the x86 driver");
    constexpr int w=3840, h=2160;
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,w,h,nullptr,nullptr,nullptr,nullptr);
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
    printf("PRT1 x86 WGL: %s / %s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION));
    Glide.WindowWidth=640;
    glViewport(0,0,w,h);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,960,540,0,-1,1); // Exactly four raster samples per logical unit.
    glMatrixMode(GL_MODELVIEW);
    glClearColor(0,0,1,1);
    glClear(GL_COLOR_BUFFER_BIT);
    GLuint stock=0;
    glGenTextures(1,&stock);
    glBindTexture(GL_TEXTURE_2D,stock);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,1024);
    glEnable(GL_ALPHA_TEST);
    glAlphaFunc(GL_NEVER,1);
    glEnable(GL_DEPTH_TEST);
    glDisable(GL_BLEND);
    glBlendFunc(GL_ONE,GL_ZERO);
    const TVertexStruct v[]={{32,40,0,1,160,40,0,1,32,168,0,1},
                             {32,168,0,1,160,40,0,1,160,168,0,1}};
    using namespace comm_portraits;
    auto submit=[&](unsigned index, bool expected) {
        materials::Key key{portrait_keys::keys[index].tag,0,128,128,11};
        assert(draw(key,v,2)==expected);
        GLint value=0;
        glGetIntegerv(GL_TEXTURE_BINDING_2D,&value);
        assert(GLuint(value)==stock);
        glGetIntegerv(GL_UNPACK_ROW_LENGTH,&value);
        assert(value==1024);
        glGetIntegerv(GL_BLEND_SRC,&value);
        assert(value==GL_ONE && !glIsEnabled(GL_BLEND));
        assert(glIsEnabled(GL_DEPTH_TEST) && glIsEnabled(GL_ALPHA_TEST));
        assert(!glIsEnabled(GL_TEXTURE_2D) && glGetError()==GL_NO_ERROR);
    };
    submit(0,false); // No pack.
    for (const char* file : {"short.pack","table.pack","pixel.pack","sparse.pack"}) {
        release();
        assert(MoveFileExA(file,"LabPortraits.pack",MOVEFILE_REPLACE_EXISTING));
        if (!strcmp(file,"sparse.pack")) break;
        submit(0,false);
        submit(1,!strcmp(file,"pixel.pack")); // Only the damaged image falls back.
    }
    active=false;
    submit(0,false);
    active=true;
    submit(4,false); // Unpacked quartet.
    release();
    assert(MoveFileExA("valid.pack","LabPortraits.pack",MOVEFILE_REPLACE_EXISTING));
    materials::Key key{portrait_keys::keys[0].tag,0,128,128,11};
    assert(!draw(key,v,1));
    key.width=64;
    assert(!draw(key,v,2));
    GLuint first=0;
    unsigned i=0;
    for (unsigned index=0; index<portrait_keys::slots; ++index) {
        glClear(GL_COLOR_BUFFER_BIT);
        submit(index,true);
        if (!i) first=cache.recent[0].name;
        if (i==5) {
            submit(125,true); // FAGTSPK promotes the first slot.
            assert(cache.recent[0].name==first);
            glClear(GL_COLOR_BUFFER_BIT);
            submit(index,true);
        }
        if (i==6) assert(glIsTexture(first));
        if (i==10) assert(!glIsTexture(first)); // Promoted before re-drawing 5, then six loads.
        std::vector<unsigned char> rgb(512*512*3);
        glReadPixels(128,h-672,512,512,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
        char filename[24];
        snprintf(filename,sizeof(filename),"%u.rgb",i++);
        FILE* out=fopen(filename,"wb");
        assert(out && fwrite(rgb.data(),rgb.size(),1,out)==1 && !fclose(out));
        unsigned char edge[4];
        glReadPixels(127,h-400,1,1,GL_RGBA,GL_UNSIGNED_BYTE,edge);
        assert(!edge[0] && !edge[1] && edge[2]==255);
    }
    for (unsigned index=portrait_keys::slots; index<std::size(portrait_keys::keys); ++index) {
        submit(index,true);
        assert(cache.recent[0].slot==portrait_keys::keys[index].slot);
    }
    std::vector<GLuint> live;
    for (auto item : cache.recent) {
        assert(glIsTexture(item.name));
        live.push_back(item.name);
    }
    release();
    release();
    for (auto name : live) assert(!glIsTexture(name));
    assert(glIsTexture(stock) && glGetError()==GL_NO_ERROR);
    assert(DeleteFileA("LabPortraits.pack"));
    submit(0,false);
    release();
    glDeleteTextures(1,&stock);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
