// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cstdarg>
#define TEST_PLACEMENT_LOG
#include "hull_context.h"
namespace bolts { void release() {} }

enum Case { Rear, Ramp, RampBoundary, MultipleObjects, MissingDrive, BadBrace, Boundary, OtherHull, ChangedDepth,
            EndFrame, Turn, Quarter, NoCockpit, NoSky, BadEnvelope, Broadside, Port };

// Use the fitted live hull, actual effect dispatch and shader. The fixture's
// WorldView is a stub, so install the flight ortho on a scaled 16:9 viewport.
static void sidePlume(bool left) {
    const float edge=left ? 1.f : 639.f;
    const materials::Key lamp{0x54a4f32953fa5df2ULL,sable::flight,32,32,5};
    const materials::Key jet{0xe79f86553aef16c8ULL,sable::flight,32,32,5};
    const Vec p=drive::reference(placement::live);
    const float q=float(-1/p.z), x=float(centerX+focal*p.x*q), y=float(centerY-focal*p.y*q);
    Glide.State.DepthBufferWritting=false;
    OpenGL.Blend=true;
    OpenGL.SrcBlend=GL_SRC_ALPHA;
    OpenGL.DstBlend=GL_ONE;
    auto submit=[&](materials::Key key,int n,float tip,float power) {
        const TVertexStruct t{x,y-18,q,1,x,y+18,q,1,tip,y,q,1};
        const TColorStruct c{power,power,power,1,power,power,power,1,power,power,power,1};
        std::vector<TVertexStruct> v(n,t);
        std::vector<TColorStruct> colors(n,c);
        return placement::effect(key,v.data(),colors.data(),n);
    };
    assert(placement::sableExterior());
    placement::bars=true;
    assert(!placement::sableExterior());
    placement::bars=false;
    canopy::inCockpit=true;
    assert(!placement::sableExterior());
    canopy::inCockpit=false;
    presentation::active.wide=true;
    glViewport(0,0,640,360);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    auto wide=[] {
        glLoadIdentity();
        glOrtho(presentation::Layout::L,presentation::Layout::R,480,0,-1,1);
    };
    wide();
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    assert(!submit(lamp,4,edge,1) && !submit(jet,18,edge,1));
    assert(!submit(lamp,13,edge,1) && !submit(jet,18,edge,1));
    assert(submit(lamp,4,x+18,1));
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    assert(!submit(jet,18,left ? 2.f : 638.f,1) && !submit(jet,18,edge,0));
    OpenGL.DstBlend=GL_ONE_MINUS_SRC_ALPHA;
    assert(!submit(jet,18,edge,1));
    OpenGL.DstBlend=GL_ONE;
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,1);
    assert(!submit(jet,18,edge,1));
    wide();
    assert(submit(jet,18,edge,1) && !submit(jet,18,edge,1));
    // Old boundaries are at raster x=81 and x=559. Nothing but the jet was drawn.
    unsigned char rgb[24*64*3];
    glReadPixels(left ? 48 : 568,148,24,64,GL_RGB,GL_UNSIGNED_BYTE,rgb);
    unsigned lit=0;
    for (unsigned i=0;i<sizeof(rgb);i+=3) if (rgb[i]>8) ++lit;
    assert(lit>20 && glGetError()==GL_NO_ERROR);
    // Compare adjacent columns through the former clip, including rounding
    // on both sides. A tail alone cannot rule out a double-bright center.
    unsigned char strip[64][8][3];
    glReadPixels(left ? 76 : 556,148,8,64,GL_RGB,GL_UNSIGNED_BYTE,strip);
    int previous=0;
    for (int col=0;col<8;++col) {
        int energy=0;
        for (const auto& row:strip) energy+=row[col][0];
        assert(energy>100 && (!col || 5*std::abs(energy-previous)<previous));
        previous=energy;
    }
    glPopMatrix();
    glMatrixMode(GL_MODELVIEW);
    glViewport(0,0,640,480);
    presentation::active.wide=false;
    OpenGL.Blend=false;
    Glide.State.DepthBufferWritting=true;
}

static void run(Case test) {
    const bool ramp=test==Ramp || test==RampBoundary;
    const bool turn=test>=Turn;
    const bool quarter=test==Quarter;
    const bool side=test==Broadside || test==Port;
    const bool accept=side || test==Ramp || test==Rear || test==MultipleObjects || test==Turn || quarter;
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    const unsigned before=placement::replaced;
    const unsigned held=placement::worldStats.held;
    placement::departure.advance(true,turn && test!=NoCockpit,false,false);
    if (ramp) placement::bars=true;
    else if (test!=NoSky) {
        placement::sky.sample(320,1,0);
        placement::sky.sample(320,479,0);
    }
    // Synthetic centers and hull bounds. The two moving views disagree
    // with the fixed vertical and horizontal departure offsets respectively.
    const Vec o=ramp ? Vec{-2,.2,-57} : side ? Vec{0,.15,-10} : !turn ? Vec{0,.17,-9.43} :
        quarter ? Vec{-.27,.85,-40.5} : Vec{-.75,.88,-53.6};
    auto unit=[](Vec v){ return v*(1/v.length()); };
    const Vec f=ramp ? unit({-.52,0,-.85}) : unit(side ? Vec{test==Port ? 1. : -1.,0,0} : !turn ? Vec{0,.19,-.982} :
        quarter ? Vec{-.58,.47,-.66} : Vec{-.82,.44,-.36});
    const Vec u=ramp ? Vec{0,1,0} : side ? unit({0,1,.2}) : unit({0,-f.z,f.y});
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
            if (ramp) t={228,214,1.f/63,1,329,264,1.f/52,1,300,240,1.f/57,1};
            else if (!turn) t={151,167,1.f/14.65f,1,487,408,1.f/5.25f,1,300,340,.10f,1};
            else if (side) t={64,129,1.f/13,1,576,351,1.f/7,1,320,240,.1f,1};
            else if (quarter) t={271,194,.0224f,1,365,275,.02684f,1,320,240,.025f,1};
            else t={261,203,.0177f,1,358,267,.01943f,1,320,240,.018f,1};
            if (test==BadEnvelope) t.bx+=55;
        }
        const int count=i==1 ? (turn || ramp ? 310 : 263) : ramp && i==0 ? 5 : 2;
        send({p.tag,sable::flight,p.w,p.h,5},t,count,i==0);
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
        if (test==Boundary || test==RampBoundary) placement::flush();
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
        assert(pose.support==(side || ramp ? 0u : turn ? Handoff : Chase));
        if (side) sidePlume(test==Port);
        assert(drive::cluster(pose).count==3);
    }
    if (test!=EndFrame) placement::present();
    assert(!placement::sableExterior());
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
    for (auto test:{Ramp,RampBoundary,Rear,MissingDrive,MultipleObjects,BadBrace,Boundary,OtherHull,ChangedDepth,EndFrame,
                    Rear,NoCockpit,NoSky,BadEnvelope,Turn,Quarter,Broadside,Port}) run(test);
    placement::release();
    wglMakeCurrent(nullptr,nullptr); wglDeleteContext(context);
    ReleaseDC(window,dc); DestroyWindow(window);
}
