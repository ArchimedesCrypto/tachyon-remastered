// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <vector>
#include "ui_icons.cpp"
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
    printf("ICN1 x86 WGL: %s / %s\n", glGetString(GL_RENDERER), glGetString(GL_VERSION));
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
    using namespace ui_icons;
    constexpr unsigned capacity=length(cache.recent);
    static_assert(slots==171 && capacity==15, "ICN1 inventory and LRU");
    auto submit=[&](unsigned slot, bool expected, bool capture=false) {
        const auto& source=catalog.entries[slot];
        materials::Key key{source.tag,0,source.width,source.height,11};
        const unsigned scale=source.width==256 ? 2 : 4;
        const unsigned width=source.width*scale, height=source.height*scale;
        const float x=32+width/4.f, y=40+height/4.f;
        const TVertexStruct v[]={{32,40,0,1,x,40,0,1,32,y,0,1},
                                 {32,y,0,1,x,40,0,1,x,y,0,1}};
        glClear(GL_COLOR_BUFFER_BIT);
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
        if (!expected) {
            assert(!capture);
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
    const unsigned families[]={1,55,66,88,123,124,171};
    for (auto slot : families) submit(slot,false);
    for (const char* file : {"short.pack","table.pack","stale.pack","pixel.pack","valid.pack"}) {
        release();
        assert(MoveFileExA(file,"LabIcons.pack",MOVEFILE_REPLACE_EXISTING));
        if (!strcmp(file,"valid.pack")) break;
        for (auto slot : families) submit(slot,false);
        submit(2,!strcmp(file,"pixel.pack"));
        submit(3,false); // Absent slot.
    }
    active=false;
    for (auto slot : families) submit(slot,false);
    active=true;
    assert(!cache.tried);
    const TVertexStruct v[]={{32,40,0,1,96,40,0,1,32,72,0,1},
                             {32,72,0,1,96,40,0,1,96,72,0,1}};
    materials::Key key{icon_keys::icons[0].tag,0,64,32,11};
    assert(!draw(key,v,1) && !draw(key,nullptr,2));
    key.width=32;
    assert(!draw(key,v,2));
    key.width=64;
    key.palette=1;
    assert(!draw(key,v,2));
    key.palette=0;
    key.format=2;
    assert(!draw(key,v,2));
    key.format=11;
    key.tag=0;
    assert(!draw(key,v,2) && !cache.tried);

    for (unsigned i=1; i<=capacity; ++i) submit(i,true,true);
    GLuint first=cache.recent[capacity-1].name, second=cache.recent[capacity-2].name;
    submit(1,true);
    assert(cache.recent[0].name==first);
    submit(capacity+1,true,true);
    assert(glIsTexture(first) && !glIsTexture(second));
    for (unsigned i=capacity+2; i<=slots; ++i) submit(i,true,true);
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
    assert(DeleteFileA("LabIcons.pack"));
    submit(1,false);
    release();
    auto preview=[&](unsigned slot,bool expected,bool capture=false) {
        const auto& tile=shipyard::entries[slot-1];
        materials::Key k{tile.tag,0,tile.width,tile.height,11};
        float x=32.f+(slot==7 ? 156 : slot==6 ? 122 : tile.width);
        float y=40.f+(slot==7 ? 239 : slot==6 ? 240 : tile.height);
        TVertexStruct quad[]={{32,40,0,1,x,40,0,1,32,y,0,1},
                              {32,y,0,1,x,40,0,1,x,y,0,1}};
        glClear(GL_COLOR_BUFFER_BIT);
        assert(draw(k,quad,2)==expected);
        assert(glGetError()==GL_NO_ERROR);
        if (!capture) return;
        const unsigned width=tile.width*4,height=tile.height*4;
        std::vector<unsigned char> rgb(width*height*3);
        glReadPixels(128,h-160-height,width,height,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
        char path[32];
        snprintf(path,sizeof(path),"view%u.rgb",slot);
        FILE* out=fopen(path,"wb");
        assert(out && fwrite(rgb.data(),rgb.size(),1,out)==1 && !fclose(out));
    };
    preview(1,false);
    release();
    assert(MoveFileA("broken.pack","LabShipyard.pack"));
    preview(1,false);
    preview(2,true);
    release();
    assert(MoveFileExA("views.pack","LabShipyard.pack",MOVEFILE_REPLACE_EXISTING));
    for (unsigned i=1;i<=4;++i) preview(i,true,true);
    auto& recent=shipyard::views.recent;
    first=recent[3].name;
    second=recent[2].name;
    preview(1,true);
    preview(5,true,true);
    assert(glIsTexture(first) && !glIsTexture(second));
    for (unsigned i=6;i<=16;++i) preview(i,true,true);
    preview(1,true);
    release();
    assert(glGetError()==GL_NO_ERROR);
    // A red stock texture marks the ordinary draw after a declined override.
    const unsigned char red[]={255,0,0,255};
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,1,1,0,GL_RGBA,GL_UNSIGNED_BYTE,red);
    auto& widgetLRU=widgets::cache.recent;
    static_assert(length(widgetLRU)==2,"WGT1 peak resident textures");
    auto widget=[&](unsigned slot,bool expected,FILE* capture=nullptr) {
        const auto& tile=widgets::entries[slot-1];
        materials::Key k{tile.tag,0,tile.width,tile.height,11};
        const float x=32.f+tile.width,y=40.f+tile.rows,t=float(tile.rows)/tile.height;
        const TVertexStruct quad[]={{32,40,0,1,x,40,0,1,32,y,0,1},
                                    {32,y,0,1,x,40,0,1,x,y,0,1}};
        const TTextureStruct uv[]={{0,0,0,1,1,0,0,1,0,t,0,1},{0,t,0,1,1,0,0,1,1,t,0,1}};
        glClear(GL_COLOR_BUFFER_BIT);
        bool replaced=draw(k,quad,2,uv);
        assert(replaced==expected);
        GLint bound=0;
        glGetIntegerv(GL_TEXTURE_BINDING_2D,&bound);
        assert(GLuint(bound)==stock && !glIsEnabled(GL_BLEND) && glGetError()==GL_NO_ERROR);
        if (!replaced) {
            glPushAttrib(GL_ALL_ATTRIB_BITS);
            glDisable(GL_ALPHA_TEST);
            glDisable(GL_DEPTH_TEST);
            glEnable(GL_TEXTURE_2D);
            glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_REPLACE);
            glRectf(32,40,x,y);
            glPopAttrib();
            unsigned char pixel[4];
            glReadPixels(130,h-162,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            assert(pixel[0]==255 && !pixel[1] && !pixel[2] && glGetError()==GL_NO_ERROR);
            return;
        }
        assert(widgetLRU[0].slot==slot && glIsTexture(widgetLRU[0].name));
        if (!capture) return;
        const unsigned width=tile.width*4,height=tile.rows*4;
        std::vector<unsigned char> pixels(width*tile.height*4*4);
        glBindTexture(GL_TEXTURE_2D,widgetLRU[0].name);
        glGetTexImage(GL_TEXTURE_2D,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        glBindTexture(GL_TEXTURE_2D,stock);
        assert(fwrite(pixels.data(),pixels.size(),1,capture)==1);
        glReadPixels(128,h-160-height,width,height,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
        assert(fwrite(pixels.data(),width*height*3,1,capture)==1);
        assert(glGetError()==GL_NO_ERROR);
    };
    widget(1,false);
    release();
    assert(MoveFileA("bad-widget.pack","LabWidgets.pack"));
    widget(1,false);
    widget(2,true);
    release();
    assert(MoveFileExA("widgets.pack","LabWidgets.pack",MOVEFILE_REPLACE_EXISTING));
    widget(1,true);
    first=widgetLRU[0].name;
    widget(2,true);
    second=widgetLRU[0].name;
    widget(1,true);
    widget(3,true);
    assert(glIsTexture(first) && !glIsTexture(second));
    FILE* capture=fopen("widgets.bin","wb");
    assert(capture);
    for (unsigned i=1;i<=length(widgets::entries);++i) widget(i,true,capture);
    assert(!fclose(capture));
    widget(1,true);
    first=widgetLRU[0].name;
    release();
    assert(!glIsTexture(first) && glGetError()==GL_NO_ERROR);
    printf("WGT1: 99 RGBA uploads and cropped draws, LRU reload and fallback verified\n");
    glDeleteTextures(1,&stock);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
