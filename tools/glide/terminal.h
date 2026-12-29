// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "station.h"
#include "map_keys.h"

namespace terminal {
using namespace station;
constexpr Paint ink{.004,.012,.007}, plate{.012,.05,.02};
constexpr Paint pale{.72,.95,.74}, amber{1,.56,.16};

// One monochrome tube per terminal. The dimmest tone carries the watermark.
struct Tube { Paint line, key, hot, field, edge; };
constexpr Tube greenTube{phosphor,{.075,.62,.17},limeHot,{.03,.215,.062},{.007,.04,.014}};
constexpr Tube amberTube{{241./255,142./255,3./255},{.74,.39,.02},{1,.82,.32},
                         {26./255,13./255,0},{8./255,4./255,0}};
constexpr Tube violetTube{{.6,.09,1},{.37,.1,1},{.9,.62,1},{.15,.065,.42},{.03,.012,.085}};

inline const Tube& tube(navigation::Theme theme) {
    return theme==navigation::Amber ? amberTube : theme==navigation::Violet ? violetTube : greenTube;
}

inline void pointer(const instruments::Rect& b,bool hot,navigation::Theme theme) {
    if (theme==navigation::Green) arrow(b,hot);
    else arrow(b,hot,tube(theme).line,tube(theme).hot);
}

inline void gradient(double l,double t,double r,double b,Paint top,Paint low,double a=1) {
    glBegin(GL_QUADS);
    color(top,a); glVertex2d(l,t); glVertex2d(r,t);
    color(low,a); glVertex2d(r,b); glVertex2d(l,b);
    glEnd();
}

// Shade a strip from one side to the other, as at the edge of curved glass.
inline void falloff(double l,double t,double r,double b,Paint p,double left,double right) {
    glBegin(GL_QUADS);
    color(p,left); glVertex2d(l,b); glVertex2d(l,t);
    color(p,right); glVertex2d(r,t); glVertex2d(r,b);
    glEnd();
}

// Raster lines follow the logical rows, so their pitch is even at every size.
inline void raster(double l,double t,double r,double b,double strength) {
    glBegin(GL_QUADS);
    color({0,0,0},strength);
    for (double y=std::ceil(t*.5)*2;y<b;y+=2) {
        const double low=std::fmin(y+1,b);
        glVertex2d(l,y); glVertex2d(r,y); glVertex2d(r,low); glVertex2d(l,low);
    }
    glEnd();
}

struct Corners { double nw,ne,se,sw; };
constexpr Corners rounded{8,8,8,8};

// Visit a rounded frame clockwise from its lower left. An open frame has no
// floor: tabs stand on the panel below them.
template<class Visit>
void walk(double l,double t,double r,double b,const Corners& c,bool open,Visit visit) {
    if (open) visit(l,b,-1.,0.);
    const Point center[]={{l+c.nw,t+c.nw},{r-c.ne,t+c.ne},{r-c.se,b-c.se},{l+c.sw,b-c.sw}};
    const double radius[]={c.nw,c.ne,c.se,c.sw};
    for (int i=0;i<(open ? 2 : 4);++i) for (int j=0;j<=10;++j) {
        const double a=(180+90*i+9*j)*degree, u=std::cos(a), v=std::sin(a);
        visit(center[i].x+radius[i]*u,center[i].y+radius[i]*v,u,v);
    }
    if (open) visit(r,b,1.,0.);
    else visit(l,t+c.nw,-1.,0.);
}

inline void band(double l,double t,double r,double b,const Corners& c,bool open,
                 double inner,double outer,Paint p,double in,double out) {
    glBegin(GL_TRIANGLE_STRIP);
    walk(l,t,r,b,c,open,[&](double x,double y,double u,double v) {
        color(p,in); glVertex2d(x+u*inner,y+v*inner);
        color(p,out); glVertex2d(x+u*outer,y+v*outer);
    });
    glEnd();
}

// A crisp phosphor line with a hot center and a halo on both sides.
inline void glowFrame(double l,double t,double r,double b,Paint p,double width=1.3,
                 const Corners& c=rounded,bool open=false,double halo=.3) {
    const double w=.5*width;
    band(l,t,r,b,c,open,w,w+4.2,p,halo,0);
    band(l,t,r,b,c,open,-w-4.2,-w,p,0,halo);
    band(l,t,r,b,c,open,-w,w,p,1,1);
    band(l,t,r,b,c,open,-.3*w,.3*w,mix(p,white,.55),.6,.6);
}

inline void glowLine(double x,double y,double u,double v,Paint p,double width=1.05) {
    const bool flat=y==v;
    for (int side=-1;side<=1;side+=2) {
        const double d=side*(.5*width+2.6);
        glBegin(GL_QUADS);
        color(p,.22); glVertex2d(x,y); glVertex2d(u,v);
        color(p,0); glVertex2d(flat ? u : u+d,flat ? v+d : v); glVertex2d(flat ? x : x+d,flat ? y+d : y);
        glEnd();
    }
    color(p);
    line(x,y,u,v,width);
}

// Only the glass beside the original screen uses the expanded projection.
// Scissor each reflection independently, including halos at the inner seam.
inline void wings(Paint edge,Paint field,Paint lamp,double scan=.36,double fade=0) {
    if (!presentation::active.wide) return;
    const auto pass=presentation::active.full(presentation::Pass::Wide);
    const auto safe=presentation::active.safe();
    const auto& o=pass.ortho;
    const double width=-o.left;
    Draw state;
    glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glViewport(0,0,pass.viewport.width,pass.viewport.height);
    glEnable(GL_SCISSOR_TEST);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(o.left,o.right,o.bottom,o.top,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    for (bool right : {false,true}) {
        glScissor(right ? safe.x+safe.width : 0,0,safe.x,safe.height);
        glLoadIdentity();
        glTranslated(right ? o.right : o.left,0,0);
        if (right) glScaled(-1,1,1);

        gradient(0,0,width,230,edge,field);
        gradient(0,230,width,480,field,edge);
        falloff(0,0,width,480,edge,.76,0);
        color(lamp,.05);
        for (int x=12;x<width;x+=8) tile(x,0,.35,480);
        // Etched traces and a recessed scale, without labels or live controls.
        color(lamp,.21);
        for (int i=0;i<4;++i) {
            const int x=32+6*i,y=110+14*i;
            line(x,10,x,y,.6);
            line(x,y,width,y+50,.6);
            line(x,470,x,480-y,.6);
            line(x,480-y,width,430-y,.6);
        }
        for (int i=-24;i<=24;++i) {
            const bool major=i%6==0;
            color(lamp,major ? .52 : .23);
            tile(15,240+6*i,major ? 11 : 5,.85);
        }
        raster(0,0,width,480,scan);
        const Paint rim=mix(edge,lamp,.57);
        glowFrame(8,8,width+12,472,rim,.85);
        falloff(width-8,0,width,480,edge,0,.84);
        if (fade>.001) {
            color({0,0,0},fade);
            tile(0,0,width,480);
        }
    }
    glPopMatrix();
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    presentation::widePlate=true;
}

inline void slab(double l,double t,double r,double b,const Corners& c,Paint top,Paint low,double a) {
    glBegin(GL_TRIANGLE_FAN);
    color(mix(top,low,.5),a);
    glVertex2d(.5*(l+r),.5*(t+b));
    walk(l,t,r,b,c,false,[&](double x,double y,double,double) {
        color(mix(top,low,(y-t)/(b-t)),a);
        glVertex2d(x,y);
    });
    glEnd();
}

// Columns of diagnostic text beneath the glass. They carry no live values.
inline void listing(double x,double y,double pitch,int rows,double width,Paint p,double strength,int first=0) {
    static const char* const words[]={
        "7F:02 SYNC / LINE 4","rx 0091.4 ok","c1 4410 3e","ld a7,(e2)","9d 02 77","lane 3 hold",
        "ck 81e4 f0","0c 0c 1a","mov d1,b4","tx 2204.9","e8 40 19 b","park 06","5a:11 IDLE"
    };
    color(p,strength);
    for (int i=0;i<rows;++i) {
        const int n=(first+i*5)%13;
        caption(words[n],x,y+i*pitch,4.5,width*(n%4==0 ? 1 : .72),.12);
    }
}

inline void rim(double l,double t,double r,double b,double width) {
    tile(l,t,r-l,width);
    tile(l,b-width,r-l,width);
    tile(l,t+width,width,b-t-2*width);
    tile(r-width,t+width,width,b-t-2*width);
}

inline void brackets(double l,double t,double r,double b,double span,double width) {
    for (int i=0;i<4;++i) {
        const double x=(i&1) ? r : l, y=(i&2) ? b : t;
        const double u=(i&1) ? -1 : 1, v=(i&2) ? -1 : 1;
        line(x-u*.5*width,y,x+span*u,y,width);
        line(x,y,x,y+span*v,width);
    }
}

// A rounded key. The application's own label and shortcut are drawn later.
inline void key(const instruments::Rect& b,navigation::Button kind,const Tube& tube) {
    const bool down=kind==navigation::ResetDown || kind==navigation::BackDown;
    const bool hot=down || kind==navigation::ResetFocus || kind==navigation::BackFocus;
    // The return key continues past the right edge of the screen.
    const double l=b.left+.8,t=b.top+.8,s=b.bottom()-.8,r=navigation::resetButton(kind) ? b.right()-.8 : 660;
    const double h=.5*(s-t);
    const Corners round{h,h,h,h};
    const Paint p=hot ? tube.hot : tube.key;
    Draw state;
    glPushMatrix();
    if (down) glTranslated(0,.7,0);
    slab(l,t,r,s,round,{0,0,0},{0,0,0},.72);
    if (hot) slab(l,t,r,s,round,mix(tube.edge,tube.line,down ? .2 : .6),mix(tube.edge,tube.line,down ? .55 : .22),.8);
    else slab(l,t,r,s,round,tube.edge,tube.field,.55);
    glowFrame(l,t,r,s,p,1.35,round,false,hot ? .5 : .24);
    if (hot) band(l,t,r,s,round,false,-3.4,-3,p,.3,.3);
    glPopMatrix();
}

inline void rocker(const instruments::Rect& b,const Tube& tube,bool down,bool hot=false,bool pressed=false) {
    const double x=b.left+.5*b.width,y=b.top+.5*b.height+(pressed ? 1. : 0.),d=down ? 1 : -1;
    const Paint p=pressed ? white : hot ? tube.hot : tube.line;
    if (hot) shimmer(x,y,9,9,p,.34);
    color(p);
    facet({{x,y+d*5.4},{x-4.3,y+d*.2},{x+4.3,y+d*.2}});
    color(p,.88);
    tile(x-2.2,down ? y-4.6 : y-.2,4.4,4.8);
}
} // namespace terminal
