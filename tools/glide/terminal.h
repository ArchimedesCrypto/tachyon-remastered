// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "station.h"
#include "scene.h"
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

constexpr Tube cyanTube{{.21,.8,1},{.12,.56,.93},{.7,.97,1},{.026,.13,.25},{.007,.018,.052}};

inline const Tube& tube(navigation::Theme theme) {
    if (presentation::active.wide && theme==navigation::Violet) return cyanTube;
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

// The expanded projection has the same logical origin and pixel pitch as
// the inset. Scope it to the backdrop so subsequent game draws stay clipped.
struct Canvas {
    const bool wide=presentation::active.wide;
    const double left=wide ? presentation::Layout::L : 0;
    const double right=wide ? presentation::Layout::R : 640;

    explicit Canvas(bool complete=true) {
        if (!wide) return;
        const auto v=presentation::active.drawable();
        glPushAttrib(GL_TRANSFORM_BIT|GL_VIEWPORT_BIT|GL_SCISSOR_BIT|GL_COLOR_BUFFER_BIT);
        glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
        glViewport(0,0,v.width,v.height);
        glDisable(GL_SCISSOR_TEST);
        glMatrixMode(GL_PROJECTION);
        glPushMatrix();
        glLoadIdentity();
        glOrtho(left,right,480,0,-1,1);
        glMatrixMode(GL_MODELVIEW);
        glPushMatrix();
        glLoadIdentity();
        if (complete) presentation::widePlate=true;
    }
    ~Canvas() {
        if (!wide) return;
        glMatrixMode(GL_MODELVIEW);
        glPopMatrix();
        glMatrixMode(GL_PROJECTION);
        glPopMatrix();
        glPopAttrib();
    }
};

// Fixed sky coordinates keep stars stationary during menu transitions.
inline void stars(double l,double t,double r,double b,Paint tint) {
    unsigned seed=0x7856aa31;
    auto sample=[&]() {
        seed=1664525u*seed+1013904223u;
        return (seed>>8)/16777216.;
    };
    for (int i=0;i<1600;++i) {
        const double x=presentation::Layout::L+sample()*presentation::Layout::W;
        const double y=sample()*480, s=sample();
        if (x<l || x>=r || y<t || y>=b) continue;
        color(mix(tint,white,s),.14+.63*s*s);
        tile(x,y,.24+.45*s,.24+.45*s);
        if (s>.965) shimmer(x+.34,y+.34,2,2,tint,.32);
    }
}

// Buffer selectors belong to their framebuffer. Save the presentation
// selectors after binding it, and restore them before returning to the caller.
struct EdgeTarget {
    PFNGLBINDFRAMEBUFFERPROC bind=nullptr;
    GLint read=0,draw=0,source=0,destination=0;
    bool ready=false;
    EdgeTarget() {
        const GLuint target=presentation::defaultFbo();
        if (scene::entry(bind,"glBindFramebuffer")) {
            glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);
            glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
            bind(GL_READ_FRAMEBUFFER,target);
            bind(GL_DRAW_FRAMEBUFFER,target);
        } else if (target) return;
        glGetIntegerv(GL_READ_BUFFER,&source);
        glGetIntegerv(GL_DRAW_BUFFER,&destination);
        glReadBuffer(target ? GL_COLOR_ATTACHMENT0 : GL_BACK);
        glDrawBuffer(target ? GL_COLOR_ATTACHMENT0 : GL_BACK);
        ready=true;
    }
    ~EdgeTarget() {
        if (!ready) return;
        glReadBuffer(source);
        glDrawBuffer(destination);
        if (bind) {
            bind(GL_READ_FRAMEBUFFER,read);
            bind(GL_DRAW_FRAMEBUFFER,draw);
        }
    }
};

inline bool& loadingPlate() {
    static bool complete=false;
    return complete;
}

// Continue the original tiled art's boundary colours
// into a new sky or CRT field, without scaling any part of the composition.
inline void extend(Paint edge,Paint field,Paint lamp,double scan,double fade,bool sky,bool match=true,
                   Paint tint={1,1,1},bool loading=false) {
    if (!presentation::active.wide) return;
    EdgeTarget target;
    if (!target.ready) return;
    Draw state;
    Canvas canvas(false);
    const auto safe=presentation::active.safe();
    glEnable(GL_SCISSOR_TEST);
    GLuint strip=0;
    if (match) glGenTextures(1,&strip);
    if (strip) {
        glBindTexture(GL_TEXTURE_2D,strip);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
        glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    }
    for (bool right : {false,true}) {
        const int x=right ? safe.x+safe.width : 0;
        glScissor(x,0,safe.x,safe.height);
        const double l=right ? 640 : canvas.left,r=right ? canvas.right : 0;
        gradient(l,0,r,220,edge,field);
        gradient(l,220,r,480,field,edge);
        if (sky) {
            shimmer(right ? 713 : -59,right ? 165 : 345,128,113,lamp,.035);
        } else {
            color(lamp,.032);
            for (int i=-100;i<canvas.right;i+=8) tile(i,0,.32,480);
            raster(l,0,r,480,scan);
        }
        if (fade>.001) {
            color({0,0,0},fade);
            tile(l,0,r-l,480);
        }
    }
    // Both full-height gradients are now present, even without a texture.
    presentation::widePlate=true;
    if (!strip) return;
    glEnable(GL_TEXTURE_2D);
    for (bool right : {false,true}) {
        const int x=right ? safe.x+safe.width : 0;
        glScissor(x,0,safe.x,safe.height);
        const double l=right ? 640 : canvas.left,r=right ? canvas.right : 0;
        constexpr int columns=11;
        const int source=right ? x-21 : safe.x+10;
        if (loading) {
            // Only probe a short line. Keep the full strip on the GPU and
            // fall back to this side's gradient if its border is clipped.
            GLubyte probe[columns][4]{};
            glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
            glPixelStorei(GL_PACK_ALIGNMENT,1);
            glPixelStorei(GL_PACK_ROW_LENGTH,0);
            glPixelStorei(GL_PACK_SKIP_PIXELS,0);
            glPixelStorei(GL_PACK_SKIP_ROWS,0);
            glReadPixels(source,safe.height/2,columns,1,GL_RGBA,GL_UNSIGNED_BYTE,probe);
            glPopClientAttrib();
            int lit=0;
            for (const auto& pixel:probe) lit+=pixel[0]+pixel[1]+pixel[2]>9;
            if (lit<columns/2+1) continue;
        }
        glCopyTexImage2D(GL_TEXTURE_2D,0,GL_RGB,source,0,columns,safe.height,0);
        GLint width=0;
        glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
        if (width!=columns) continue;
        // Broaden the vertical sampling footprint with distance. A single
        // repeated row would drag stars and bright lettering into streaks.
        // Successive source-over weights average the taps at each station.
        constexpr int taps=columns;
        const double span=r-l;
        for (int i=1;i<=taps;++i) {
            glBegin(GL_QUAD_STRIP);
            for (double d:{0.,2.,6.,13.,24.,40.,66.,span}) {
                const double u=d/span;
                const double weight=sky ? .97*std::exp(-d/16) :
                                    loading ? .94*std::exp(-d/19) : .97-.65*u*u;
                const double offset=(i-6)*d*(sky ? .22 : .044);
                const double x=right ? l+d : r-d;
                color(tint,weight/(taps*(1-weight)+i*weight));
                glTexCoord2d((i-.5)/taps,1+offset/480); glVertex2d(x,0);
                glTexCoord2d((i-.5)/taps,offset/480); glVertex2d(x,480);
            }
            glEnd();
        }
        if (sky) {
            glDisable(GL_TEXTURE_2D);
            stars(l,0,r,480,lamp);
            glEnable(GL_TEXTURE_2D);
        }
    }
    glDeleteTextures(1,&strip);
}

// A 3D preview can clear the backdrop after the terminal was drawn.
// The pre-swap room hook can replay the same canvas outside the inset.
using PreviewBackdrop = void (*)(const Canvas&,double);
inline PreviewBackdrop& previewBackdrop() {
    static PreviewBackdrop fn=nullptr;
    return fn;
}

// Compatibility path for partial sheets and late room preview clears.
inline void wings(Paint edge,Paint field,Paint lamp,double scan=.36,double fade=0) {
    if (presentation::widePlate && loadingPlate()) return;
    if (presentation::active.wide && presentation::widePlate && previewBackdrop()) {
        Draw state;
        Canvas canvas;
        const auto safe=presentation::active.safe();
        glEnable(GL_SCISSOR_TEST);
        for (int x:{0,safe.x+safe.width}) {
            glScissor(x,0,safe.x,safe.height);
            previewBackdrop()(canvas,fade);
        }
        previewBackdrop()=nullptr;
        return;
    }
    // Late preview clears can replace the boundary with an unrelated flat
    // colour. Keep the sampled detail in the active terminal's phosphor.
    const auto tint=mix({1,1,1},lamp,.75);
    extend(edge,field,lamp,scan,fade,false,true,mix(tint,{0,0,0},fade));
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
