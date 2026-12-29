// SPDX-License-Identifier: LGPL-2.1-or-later
// Render an optional instrument over the game's navigation display. Neither
// the chart nor the location markers carry a route, a destination or a name.
#include <cmath>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "terminal.h"
#include "map_ui.h"

namespace navigation {
namespace {
using namespace station;
constexpr Paint green{.1,1,.16}, yellow{1,.93,.1}, lilac{.72,.42,1}, azure{.12,.52,.9};
constexpr Paint clamp{.87,.6,.34}, silver{.8,.8,.86};
constexpr double full=240./255;
station::Backdrop picture;
struct Frame {
    TileSequence tiles;
    const Sheet* sheet=nullptr;
    const terminal::Tube& tube() const { return terminal::tube(sheet->theme); }
    bool active=false, pointer=false;
    unsigned clouds=0, corners=0, buttons=0, markers=0, rings=0;
    unsigned links=0, highlight=0;
} frame;
unsigned pages=0, complete=0, dots=0, circles=0, pointers=0, letters=0, retained=0;

// The game lays a small mask over each corner after the clouds and paths.
// Renew the frame there, so a path never crosses it.
void bracket(int i) {
    const int x=i%2 ? 611 : 28, y=i>1 ? 404 : 41;
    const double a=i==0 ? 180 : i==1 ? 270 : i==2 ? 90 : 0;
    Draw state;
    color(frame.tube().line);
    arc(x,y,8.5,8.5,a,a+90,1.5);
    color(mix(frame.tube().line,white,.55),.6);
    arc(x,y,8.5,8.5,a,a+90,.45);
}

void console() {
    using namespace terminal;
    const Tube& tube=frame.tube();
    const Paint black{0,0,0};
    Draw state;
    Canvas canvas;
    const double l=canvas.wide ? canvas.left : 19.5;
    const double r=canvas.wide ? canvas.right : 620;
    // Shade only the surround. The chart is a separate, finished picture.
    const auto surround=[&](double t,double b,Paint top,Paint low) {
        gradient(0,t,19.5,b,top,low);
        gradient(620,t,640,b,top,low);
    };
    gradient(canvas.left,0,canvas.right,32.5,tube.edge,mix(tube.edge,tube.field,.3));
    if (canvas.wide) {
        // The packed chart has a mechanical bezel outside its nebulae.
        // Retain the registered clouds and continue the dark sky beyond them.
        for (bool right : {false,true}) {
            const double a=right ? 619.5 : l,b=right ? r : 19.5;
            const Paint space{.006,.008,.022};
            gradient(a,32.5,b,412.5,space,space);
            shimmer(right ? 730 : -75,right ? 118 : 330,120,138,azure,.07);
            stars(a,33,b,412,azure);
        }
    } else {
        surround(32.5,215,mix(tube.edge,tube.field,.3),tube.field);
        surround(215,330,tube.field,tube.field);
        surround(330,412.5,tube.field,mix(tube.edge,tube.field,.62));
    }
    gradient(canvas.left,412.5,canvas.right,480,mix(tube.edge,tube.field,.62),tube.edge);
    color(tube.line,.34);
    for (int i=0;i<11;++i) for (int j=0;j<3;++j) tile(6+4.4*j,97+11*i,1.4+(i*5+j*3)%7*.35,2.6);
    listing(317,420,11,6,64,tube.line,.12,7);
    listing(596,418,11,6,44,tube.line,.12,3);
    color(tube.line,.17);
    for (int x:{75,79,85,383,441,539}) line(x,413,x,480,.5);
    line(383,426,470,426,.5);
    line(0,366,19,366,.5);
    line(620,357,640,374,.5);
    slab(47,9,254.5,32.5,{8,8,0,0},black,black,.62);
    raster(canvas.left,0,canvas.right,32.5,.34);
    if (!canvas.wide) {
        raster(0,32.5,19.5,412.5,.34);
        raster(620,32.5,640,412.5,.34);
    }
    raster(canvas.left,412.5,canvas.right,480,.34);

    // Eight by six coordinate squares, dim enough to read through the clouds.
    color({.17,.11,.72},.5);
    for (int x=canvas.wide ? -44 : 84;x<r;x+=64) line(x,33,x,412,.42);
    for (int y=99;y<412;y+=64) line(canvas.wide ? l : 20,y,canvas.wide ? r : 619,y,.42);
    color({.42,.28,1},.55);
    for (int x=canvas.wide ? -44 : 84;x<r;x+=64) for (int y=99;y<412;y+=64) {
        line(x-1.7,y,x+1.7,y,.42);
        line(x,y-1.7,x,y+1.7,.42);
    }
    glowFrame(47,9,254.5,32.5,tube.line,1.5,rounded,true);
    if (canvas.wide) {
        glowLine(l,32.5,r,32.5,tube.line,1.5);
        glowLine(l,412.5,r,412.5,tube.line,1.5);
    } else glowFrame(19.5,32.5,619.5,412.5,tube.line,1.5);
}

void beacon(Mark mark, double x, double y) {
    const bool hot=mark==Active || mark==ActiveBase;
    const bool station=mark==Base || mark==ActiveBase;
    const Paint ring=hot ? yellow : station ? lilac : azure;
    shimmer(x,y,9.11,9.11,ring,hot ? .8 : .3);
    color(midnight,.99);
    disk(x,y,6,6);
    color(ring,.97);
    arc(x,y,5.55,5.55,0,360,.95);
    // Three docking clamps, as on the station marks of the original chart.
    for (int i=0;i<3;++i) {
        const double a=(120*i-90)*degree,u=std::cos(a),v=std::sin(a);
        const auto at=[&](double r,double w) { return Point{x+u*r-v*w,y+v*r+u*w}; };
        color(station ? silver : clamp);
        facet({at(4.5,1.35),at(4.5,-1.35),at(6.1,-2.1),at(7.4,-1.7),at(7.4,1.7),at(6.1,2.1)});
        color(midnight,.5);
        facet({at(5.3,.75),at(5.3,-.75),at(6.5,-.95),at(6.5,.95)});
    }
    color(station ? Paint{.8,.4,1} : Paint{.2,.72,1});
    disk(x,y,2.5,2.5);
    color(white,.97);
    disk(x,y,1.5,1.5);
}

void orbit(Mark kind, const Ring& ring) {
    const bool here=kind==Location;
    const Paint tint=here ? green : yellow;
    const double size=here ? 9.6 : 12.1;
    const double x=ring.x,y=ring.y;
    color(midnight,.83);
    arc(x,y,size,size,0,360,2.3);
    color(tint,.2);
    arc(x,y,size,size,0,360,4.4);
    color(tint);
    arc(x,y,size,size,0,360,1.25);
    for (int i=0;i<4;++i) {
        const double a=ring.angle/degree+90*i;
        const double u=std::cos(a*degree),v=std::sin(a*degree);
        const double r=size+1.4;
        facet({{x+u*r,y+v*r},
               {x+u*(r+2.9)-v*1.9,y+v*(r+2.9)+u*1.9},{x+u*(r+2.9)+v*1.9,y+v*(r+2.9)-u*1.9}});
    }
}

bool region(const materials::Key& key, const TVertexStruct* v, long count) {
    if (key.tag!=0x2d22ec93d214f0ffULL || key.width!=256 || key.height!=256 || count>4)
        return false;
    Ring group[2];
    for (long i=0;i<count/2;++i) if (!group[i].read(v+2*i,256)) return false;
    Draw state;
    for (long i=0;i<count/2;++i) {
        const auto& r=group[i];
        // Clip in chart coordinates so both supported viewports keep clean margins.
        for (int j=0;j<360;++j) {
            const int phase=j%90;
            if (phase<4 || phase>84) continue;
            const double a=r.angle+degree*j, b=a+degree*1.04;
            const double m=109, n=(phase%5==0 ? (phase%15==0 ? 115 : 111.75) : m);
            const double x=r.x+std::cos(a)*m,y=r.y+std::sin(a)*m;
            const double u=r.x+std::cos(b)*m,w=r.y+std::sin(b)*m;
            if (x<26 || x>613 || y<39 || y>406) continue;
            color(lilac,.62);
            line(x,y,u,w,.44);
            if (n!=m) line(x,y,r.x+std::cos(a)*n,r.y+std::sin(a)*n,.42);
            if (phase>=30 && phase<=60) {
                color({.42,.36,.86},.66);
                line(r.x+std::cos(a)*105,r.y+std::sin(a)*105,
                     r.x+std::cos(b)*105,r.y+std::sin(b)*105,1.09);
            }
        }
    }
    return true;
}

bool marks(Mark kind, const TVertexStruct* v, const TColorStruct* c, long n) {
    if (!kind || n>128) return false;
    if (kind==Location || kind==Destination) {
        Ring r;
        if (n!=1 || !r.read(v)) return false;
        Draw state;
        orbit(kind,r);
        ++frame.rings;
        return true;
    }
    Rect boxes[128];
    for (long i=0;i<n;++i) {
        instruments::Panel p;
        if (!p.read(v+2*i,c+2*i,128./255) || !p.signal.same(full,full,full)) return false;
        const auto& b=p.box;
        if (b.width!=16 || b.height!=16 || b.left<11 || b.right()>628 ||
            b.top<24 || b.bottom()>421) return false;
        boxes[i]=b;
    }
    Draw state;
    for (long i=0;i<n;++i) beacon(kind,boxes[i].left+8,boxes[i].top+8);
    frame.markers+=unsigned(n);
    return true;
}

bool cursor(const materials::Key& k, const Rect& b) {
    if (k.width!=32 || k.height!=32 || frame.pointer || OpenGL.DstBlend!=GL_ONE) return false;
    const auto& keys=cursors[frame.sheet->theme];
    const bool hot=k.tag==keys.hot;
    if ((hot || k.tag==keys.normal) && b.width==22 && b.height==22)
        terminal::pointer(b,hot,frame.sheet->theme);
    else if (k.tag==keys.zoom && b.width==32 && b.height==32) {
        // The cursor's active point is the sprite origin, also on blank space.
        terminal::pointer(b,false,frame.sheet->theme);
    } else return false;
    frame.pointer=true;
    return true;
}
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count, bool write) {
    if (!v || !c || !uv || count<2 || count%2 || key.palette ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    const bool standard=OpenGL.DstBlend==GL_ONE_MINUS_SRC_ALPHA;
    if (frame.active && standard && write && key.format==2 && key.height==16) {
        const bool ok=lettering::draw(key,v,c,uv,count,{},false,lettering::Chart,frame.sheet->theme);
        (ok ? letters : retained)+=unsigned(count/2);
        return ok;
    }
    if (key.format!=11) return false;
    instruments::Panel p;
    if (!frame.sheet) {
        if (!write || !standard || count!=2 || key.height!=256) return false;
        if (!p.read(v,c) || !p.signal.same(full,full,full)) {
            frame.tiles.next=0;
            return false;
        }
        frame.sheet=frame.tiles.accept(key,p.box,sheets);
        return false;
    }
    // Preserve the application's transition. Cover the original sheet only
    // after the six background pieces and all seven clouds are at rest.
    if (!frame.active) {
        if (!write || !standard || count!=2 || key.width!=256 || key.height<128 ||
            !p.read(v,c,128./255) || !p.signal.same(full,full,full)) return false;
        const int id=cloud(key,p.box);
        if (id<0 || (frame.clouds&(1u<<id))) return false;
        frame.clouds|=1u<<id;
        if (frame.clouds!=127) return false;
        // OpenGLide implements clipping with both an orthographic projection
        // and a viewport. Restore the inset before any game-supplied route.
        glPushAttrib(GL_SCISSOR_BIT|GL_TRANSFORM_BIT|GL_VIEWPORT_BIT);
        glDisable(GL_SCISSOR_TEST);
        glMatrixMode(GL_PROJECTION);
        glPushMatrix();
        glLoadIdentity();
        glOrtho(0,640,480,0,OpenGL.ZNear,OpenGL.ZFar);
        glViewport(presentation::offset(),0,OpenGL.WindowWidth,OpenGL.WindowHeight);
        glMatrixMode(GL_MODELVIEW);
        const bool replaced=backdrop(picture,2);
        frame.active=replaced || presentation::active.wide;
        if (frame.active) console();
        glMatrixMode(GL_PROJECTION);
        glPopMatrix();
        glPopAttrib();
        return replaced; // Let the final original cloud land if no chart was installed.
    }
    if (!write) return standard && (marks(mark(key),v,c,count/2) || region(key,v,count));
    if (count!=2) return false;
    if (!standard) return p.read(v,c) && cursor(key,p.box);
    if (key.width==256 && key.height==32 && p.read(v,c,150./255,654) &&
        p.signal.same(full,full,full)) {
        const auto kind=button(key,p.box,frame.sheet->theme);
        if (kind==None) return false;
        const unsigned bit=resetButton(kind) ? 1 : 2;
        if (frame.buttons&bit) return false;
        terminal::key(p.box,kind,frame.tube());
        frame.buttons|=bit;
        return true;
    }
    if (key.width==16 && p.read(v,c) && p.signal.same(full,full,full)) {
        const int id=corner(key,p.box,frame.sheet->theme);
        if (id<0 || (frame.corners&(1u<<id))) return false;
        if (!presentation::active.wide) bracket(id);
        frame.corners|=1u<<id;
        return true;
    }
    return false;
}

bool connection(const TVertexStruct& v, const TColorStruct& c) {
    if (!frame.active || frame.markers) return false;
    const auto id=track(v,c);
    if (!id) return false;
    const bool selected=id==Selected;
    const Paint tone=selected ? yellow : id==Path ? green : Paint{1,.2,.14};
    Draw state;
    color(midnight,.85);
    line(v.ax,v.ay,v.bx,v.by,selected ? 2.61 : 1.35);
    color(tone,selected ? .39 : .126);
    line(v.ax,v.ay,v.bx,v.by,selected ? 2.28 : 1.24);
    color(tone,selected ? 1 : .85);
    line(v.ax,v.ay,v.bx,v.by,selected ? .94 : .45);
    if (selected) {
        color(white,.82);
        line(v.ax,v.ay,v.bx,v.by,.25);
    }
    ++frame.links;
    frame.highlight+=selected;
    return true;
}

void present() {
    if (frame.active) {
        if (frame.buttons==3 && frame.corners==15 && frame.clouds==127) ++complete;
        dots+=frame.markers;
        circles+=frame.rings;
        pointers+=frame.pointer;
        if (++pages==1 || pages%240==0) {
            GlideMsg("Navigation: letters=%u retained=%u edges=%u selected=%u\n",
                     letters,retained,frame.links,frame.highlight);
            GlideMsg("Chart: frames=%u complete=%u systems=%u rings=%u cursors=%u last=%u/%u/%u/%u/%u\n",
                     pages,complete,dots,circles,pointers,frame.clouds,frame.corners,frame.buttons,
                     frame.markers,frame.rings);
        }
    }
    frame={};
}
void release() {
    frame={};
    picture.release();
    pages=complete=dots=circles=pointers=letters=retained=0;
}
} // namespace navigation
