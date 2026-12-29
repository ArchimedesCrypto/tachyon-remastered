// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cstdarg>
#define TEST_PLACEMENT_LOG
#include "hull_context.h"
namespace bolts { void release() {} }

enum Case { Rear, MultipleObjects, MissingDrive, BadBrace, Boundary, OtherHull, ChangedDepth,
            EndFrame, Turn, Quarter, NoCockpit, NoSky, BadEnvelope };

static void run(Case test) {
    const bool turn=test>=Turn;
    const bool quarter=test==Quarter;
    const bool accept=test==Rear || test==MultipleObjects || test==Turn || quarter;
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    const unsigned before=placement::replaced;
    const unsigned held=placement::worldStats.held;
    placement::departure.advance(true,turn && test!=NoCockpit,false,false);
    if (test!=NoSky) {
        placement::sky.sample(320,1,0);
        placement::sky.sample(320,479,0);
    }
    // Synthetic centers and hull bounds. The two moving views disagree
    // with the fixed vertical and horizontal departure offsets respectively.
    const Vec o=!turn ? Vec{0,.17,-9.43} :
        quarter ? Vec{-.27,.85,-40.5} : Vec{-.75,.88,-53.6};
    auto unit=[](Vec v){ return v*(1/v.length()); };
    const Vec f=unit(!turn ? Vec{0,.19,-.982} :
        quarter ? Vec{-.58,.47,-.66} : Vec{-.82,.44,-.36});
    const Vec u=unit({0,-f.z,f.y});
    const Vec b=o-f*(sable::size*sable::nozzle-.08)+u*(sable::size*sable::height+.081);
    const Vec a=b+f*6.28;
    const Vec pod=b+f*(turn ? 4.15 : 4.10)-u*(turn ? 1.56 : 1.42);
    auto marker=[](Vec v){
        float q=float(-1/v.z), x=float(320+focal*v.x*q), y=float(240-focal*v.y*q);
        return TVertexStruct{x-1,y-1,q,1,x+1,y+1,q,1,x+1,y-1,q,1};
    };
    auto send=[](materials::Key key,TVertexStruct t,unsigned n,int witness){
        std::vector<TVertexStruct> buffer(n,t);
        placement::batch(key,buffer.data(),n,true);
        if (witness) {
            glColor3ub(witness==1 ? 255 : 0,witness==2 ? 255 : 0,witness==3 ? 255 : 0);
            glRecti(20*witness,10,20*witness+10,20);
        }
        placement::end();
    };
    for (unsigned i=0;i<13;++i) {
        if (test==MissingDrive && i==10) continue;
        const auto& p=sable::patches[i];
        auto t=marker(i==0 ? a+f*(test==BadBrace ? 1.1 : .2) : i==2 ? pod :
                      i==6 ? b+u*.22 : i==8 ? a : b);
        if (i==1) {
            if (!turn) t={151,167,1.f/14.65f,1,487,408,1.f/5.25f,1,300,340,.10f,1};
            else if (quarter) t={271,194,.0224f,1,365,275,.02684f,1,320,240,.025f,1};
            else t={261,203,.0177f,1,358,267,.01943f,1,320,240,.018f,1};
            if (test==BadEnvelope) t.bx+=55;
        }
        send({p.tag,sable::flight,p.w,p.h,5},t,i==1 ? (turn ? 310 : 263) : 2,i==0);
        if (i || turn) continue;
        // A real world key forces the shared scratch layer to change users.
        const materials::Key world{0x4c0e7fc8c2e6fd37ULL,0x5f9810d2,128,32,5};
        assert(world_hulls::identify(world));
        send(world,marker({0,0,-1800}),2,2);
        if (test==MultipleObjects) {
            const materials::Key other{0x006635d65eaadb25ULL,1,16,16,5};
            assert(world_hulls::identify(other));
            send(other,marker({30,0,-800}),2,3);
            send(world,marker({10,0,-1800}),2,0);
        }
        if (test==Boundary) placement::flush();
        if (test==EndFrame) break;
        if (test==OtherHull) send({0x7e477c88ce53bda3ULL,0x4d118319,16,32,5},marker(a),2,0);
        if (test==ChangedDepth) glDepthFunc(GL_LEQUAL);
    }
    if (test==EndFrame) placement::present();
    else placement::flush();
    glDepthFunc(GL_LESS);
    unsigned char stock[4]{},world[4]{};
    glReadPixels(25,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,stock);
    glReadPixels(45,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,world);
    printf("case=%d replaced=%u stock=%u world=%u\n",test,placement::replaced-before,stock[0],world[1]);
    assert(placement::replaced==before+accept && placement::worldStats.held==held);
    assert(stock[0]==(accept ? 0 : 255) && world[1]==(turn ? 0 : 255));
    if (test==MultipleObjects) {
        glReadPixels(65,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,world);
        assert(world[2]==255);
    }
    if (accept) {
        const auto& pose=placement::live;
        assert(pose.hull==Hull::Sable && (pose.origin-o).length()<.001);
        assert(pose.support==(turn ? Handoff : Chase));
        assert(drive::cluster(pose).count==3);
    }
    if (test!=EndFrame) placement::present();
    assert(glGetError()==GL_NO_ERROR);
}

int main() {
    static_assert(sizeof(void*)==4,"x86 only");
    setbuf(stdout,nullptr);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,640,480,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt); fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA; fmt.cColorBits=32; fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context) && scene::api.load());
    printf("x86 WGL %s\n",glGetString(GL_RENDERER));
    Glide.WindowWidth=OpenGL.WindowWidth=640; Glide.WindowHeight=OpenGL.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    glViewport(0,0,640,480);
    glMatrixMode(GL_PROJECTION); glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW); glEnable(GL_DEPTH_TEST);
    for (auto test:{Rear,MissingDrive,MultipleObjects,BadBrace,Boundary,OtherHull,ChangedDepth,EndFrame,
                    Rear,NoCockpit,NoSky,BadEnvelope,Turn,Quarter}) run(test);
    placement::release();
    wglMakeCurrent(nullptr,nullptr); wglDeleteContext(context);
    ReleaseDC(window,dc); DestroyWindow(window);
}
