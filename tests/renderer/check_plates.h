// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <vector>
#include <initializer_list>
#pragma comment(lib, "opengl32.lib")
#pragma comment(lib, "user32.lib")
#pragma comment(lib, "gdi32.lib")

GlideStruct Glide = {};
bool active = true;
bool plates::enabled() { return active; }

struct Plate {
    materials::Key key;
    unsigned width, height;
};

template<class Cache, class Lookup, class Draw, class Release>
int checkPlates(const char* pack, unsigned slots, std::initializer_list<unsigned> families,
                Cache& cache, Lookup lookup, Draw draw, Release release, unsigned aliasSlot=0, uint64_t aliasTag=0) {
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
    printf("%s x86 WGL: %s / %s\n", pack, glGetString(GL_RENDERER), glGetString(GL_VERSION));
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
    static_assert(sizeof(cache.recent)/sizeof(cache.recent[0])==8, "eight-texture LRU");
    auto submit=[&](unsigned slot, bool expected, bool capture=false, uint64_t alias=0) {
        auto plate=lookup(slot);
        if (alias) plate.key.tag=alias;
        const unsigned width=plate.width, height=plate.height;
        const float x=32+width/4.f, y=40+height/4.f;
        const TVertexStruct v[]={{32,40,0,1,x,40,0,1,32,y,0,1},
                                 {32,y,0,1,x,40,0,1,x,y,0,1}};
        glClear(GL_COLOR_BUFFER_BIT);
        assert(draw(plate.key,v,2)==expected);
        GLint value=0;
        glGetIntegerv(GL_TEXTURE_BINDING_2D,&value);
        assert(GLuint(value)==stock);
        glGetIntegerv(GL_UNPACK_ROW_LENGTH,&value);
        assert(value==1024);
        glGetIntegerv(GL_BLEND_SRC,&value);
        assert(value==GL_ONE && !glIsEnabled(GL_BLEND));
        assert(glIsEnabled(GL_DEPTH_TEST) && glIsEnabled(GL_ALPHA_TEST));
        assert(!glIsEnabled(GL_TEXTURE_2D) && glGetError()==GL_NO_ERROR);
        if (!expected) {
            unsigned char bg[4];
            glReadPixels(256,h-256,1,1,GL_RGBA,GL_UNSIGNED_BYTE,bg);
            assert(!capture && !bg[0] && !bg[1] && bg[2]==255);
            return;
        }
        assert(cache.recent[0].slot==slot && glIsTexture(cache.recent[0].name));
        if (!capture) return;
        std::vector<unsigned char> rgb(width*height*3);
        glReadPixels(128,h-160-height,width,height,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
        char filename[24];
        snprintf(filename,sizeof(filename),"%u.rgb",slot);
        FILE* out=fopen(filename,"wb");
        assert(out && fwrite(rgb.data(),rgb.size(),1,out)==1 && !fclose(out));
        unsigned char edge[4];
        glReadPixels(127,h-180,1,1,GL_RGBA,GL_UNSIGNED_BYTE,edge);
        assert(!edge[0] && !edge[1] && edge[2]==255);
    };

    // The sparse pack has one damaged plate per family and one good neighbor.
    for (auto slot : families) submit(slot,false);
    for (const char* file : {"short.pack","table.pack","stale.pack","pixel.pack","valid.pack"}) {
        release();
        assert(MoveFileExA(file,pack,MOVEFILE_REPLACE_EXISTING));
        if (!strcmp(file,"valid.pack")) break;
        for (auto slot : families) submit(slot,false);
        const bool goodNeighbor=!strcmp(file,"pixel.pack");
        submit(2,goodNeighbor);
        if (goodNeighbor) {
            unsigned char pixel[4];
            glReadPixels(256,h-256,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            assert(abs(int(pixel[0])-128)<=1 && !pixel[1] && abs(int(pixel[2])-127)<=1);
        }
        submit(3,false); // Absent slot.
    }
    active=false;
    for (auto slot : families) submit(slot,false);
    active=true;
    assert(!cache.tried);
    const TVertexStruct v[]={{32,40,0,1,160,40,0,1,32,168,0,1},
                             {32,168,0,1,160,40,0,1,160,168,0,1}};
    auto key=lookup(1).key;
    assert(!draw(key,v,1) && !draw(key,nullptr,2));
    key.width=64;
    assert(!draw(key,v,2));
    key.width=key.height;
    key.height=64;
    assert(!draw(key,v,2));
    for (auto slot : families) {
        key=lookup(slot).key;
        key.width=key.height=key.width==128 ? 256 : 128;
        assert(!draw(key,v,2));
    }
    key=lookup(1).key;
    key.palette=1;
    assert(!draw(key,v,2));
    key.palette=0;
    key.format=2;
    assert(!draw(key,v,2));
    key.format=11;
    key.tag=0;
    assert(!draw(key,v,2) && !cache.tried);

    for (unsigned i=1; i<=8; ++i) submit(i,true,true);
    GLuint first=cache.recent[7].name, second=cache.recent[6].name;
    submit(1,true);
    assert(cache.recent[0].name==first);
    submit(9,true,true);
    assert(glIsTexture(first) && !glIsTexture(second));
    for (unsigned i=10; i<=slots; ++i) submit(i,true,true);
    if (aliasSlot) {
        submit(aliasSlot,true);
        const GLuint last=cache.recent[0].name;
        submit(aliasSlot,true,false,aliasTag);
        assert(cache.recent[0].name==last);
    }
    submit(1,true); // Reload after eviction.
    std::vector<GLuint> live;
    for (auto item : cache.recent) {
        assert(glIsTexture(item.name));
        live.push_back(item.name);
    }
    release();
    release();
    for (auto name : live) assert(!glIsTexture(name));
    assert(glIsTexture(stock) && glGetError()==GL_NO_ERROR);
    assert(DeleteFileA(pack));
    submit(1,false);
    release();
    glDeleteTextures(1,&stock);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
    return 0;
}
