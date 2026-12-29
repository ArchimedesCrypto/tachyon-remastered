// SPDX-License-Identifier: LGPL-2.1-or-later
// Appended to hull_context.h by test_sol_launch_bay_live.py.
namespace bolts { void release() {} }

static void dispatch(const materials::Key& material, RenderStruct& OGLRender) {
    const auto cabin=canopy::Original;
    const bool use_two_tex=false;
    // DRIVER
}

int main() {
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,640,480,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt); fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA; fmt.cColorBits=32; fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context));
    Glide.WindowWidth=OpenGL.WindowWidth=640;
    Glide.WindowHeight=OpenGL.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    glViewport(0,0,640,480);
    glMatrixMode(GL_PROJECTION); glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW); glEnable(GL_DEPTH_TEST);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);

    TVertexStruct v{1,244,.018f,1,639,244,.018f,1,320,236,.007f,1};
    TTextureStruct uv{0,0,0,1,1,0,0,1,.2f,.4f,0,.4f};
    TColorStruct c{1,1,1,1,1,1,1,1,1,1,1,1};
    RenderStruct r{};
    r.TVertex=&v; r.TTexture=&uv; r.TColor=&c;
    const materials::Key deck{0x95f1bfc945f77a0cULL,0x1ca01373,128,128,5};
    auto send=[&](materials::Key k) {
        r.NumberOfTriangles=1;
        dispatch(k,r);
        return r.NumberOfTriangles==0;
    };
    assert(!airframe::available() && !scene::api.setMatrix);
    assert(send(deck));
    assert(scene::backBuffer() && !placement::scenery.triangles);
    placement::present();
    unsigned char pixel[4]={};
    glReadPixels(320,240,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
    assert(pixel[0] && pixel[1] && pixel[2]);
    glReadPixels(320,220,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
    assert(!pixel[0] && !pixel[1] && !pixel[2]);

    v={1,419,.04f,1,639,419,.04f,1,320,255,.006f,1};
    for (unsigned i=0;i<12;++i) {
        assert(send({0x10b02f42144dcc7fULL,123,128,64,5}));
        assert(send({0xb2d792e829ce15eeULL,123,128,128,5}));
        assert(send({0x7a62be18b74052e8ULL,123,128,128,5}));
        assert(!placement::scenery.triangles && scene::backBuffer());
        placement::present();
    }
    assert(!placement::worldStats.groups && !placement::replaced);
    OpenGL.Blend=true;
    assert(!send(deck));
    OpenGL.Blend=false;
    art=false;
    assert(!send(deck));
    art=true;
    v.az=v.bz=v.cz=.0006f;
    assert(!send(deck) && placement::scenery.triangles==1);
    placement::end(); placement::present();
    canopy::inCockpit=true;
    v={1,419,.04f,1,145,419,.04f,1,80,345,.006f,1};
    assert(!send(deck) && placement::scenery.miniature);
    placement::end(); placement::present();
    placement::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr); wglDeleteContext(context);
    ReleaseDC(window,dc); DestroyWindow(window);
}
