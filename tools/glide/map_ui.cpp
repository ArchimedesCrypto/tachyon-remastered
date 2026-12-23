// SPDX-License-Identifier: LGPL-2.1-or-later
// Render an optional instrument over the game's navigation display. Neither
// the chart nor the location markers carry a route, a destination or a name.
#include <cmath>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "station.h"
#include "map_keys.h"
#include "map_ui.h"

namespace navigation {
namespace {
using namespace station;
constexpr Paint mint{.198,1,.675}, lilac{.803,.654,1};
constexpr double full=240./255;
surface::Map picture{2880,2160};
struct Frame {
    TileSequence tiles;
    bool tiled=false, active=false, pointer=false;
    unsigned clouds=0, corners=0, buttons=0, markers=0, rings=0;
    unsigned links=0, highlight=0;
} frame;
unsigned pages=0, complete=0, dots=0, circles=0, pointers=0, letters=0, retained=0;

void bracket(int i) {
    const int x=i%2 ? 620 : 19, y=i>1 ? 413 : 32;
    const int u=i%2 ? -1 : 1, v=i>1 ? -1 : 1;
    Draw state;
    color(ice,.96);
    line(x,y+v*14,x,y,.91);
    line(x-u*.46,y,x+u*14,y,.91);
    color(blue,.89);
    line(x,y+v*18,x,y+v*23,.76);
    line(x+u*18,y,x+u*23,y,.76);
}

void console() {
    Draw state;
    color(steel);
    for (int y : {32,413}) line(19,y,620,y,.53);
    for (int x : {19,620}) line(x,32,x,413,.53);
    for (int i=1;i<60;++i) {
        const int x=20+10*i;
        const bool major=i%5==0;
        if (major) {
            color(ice,.061);
            line(x,33,x,412,.23);
        }
        color(sea,major ? .93 : .54);
        for (int y : {32,413})
            line(x,y,x,y+(y==32 ? 1 : -1)*(major ? 3.5 : 1.42),major ? .55 : .28);
    }
    for (int i=1;i<38;++i) {
        const int y=32+10*i;
        const bool major=i%5==0;
        if (major) {
            color(ice,.061);
            line(20,y,619,y,.23);
        }
        color(sea,major ? .93 : .54);
        for (int x : {19,620})
            line(x,y,x+(x==19 ? 1 : -1)*(major ? 3.5 : 1.42),y,major ? .55 : .28);
    }
    // Leave the application title and all four operational rows clear.
    color(steel,.65);
    facet({{19,10},{72,10},{79,17},{79,25},{19,25}});
    color(ice);
    caption("NAV",49,17.5,7,32,.22);
    color(sea);
    for (int i=0;i<3;++i) line(23+i*2.6,21,26+i*2.6,14,.98);
    color(steel);
    line(219,17.6,430,17.6,.5);
    for (int i=0;i<2;++i) {
        const double x=i ? 535 : 450;
        color(i ? sand : mint);
        arc(x,17.6,4,4,0,360,.85);
        disk(x,17.6,1.54,1.54);
        color(white,.89);
        caption(i ? "DESTINATION" : "LOCATION",i ? 582 : 488,17.7,6.33,i ? 74 : 56,.14);
    }
    color(steel,.9);
    line(19,473,620,473,.44);
    for (int i=0;i<4;++i) {
        color(i==0 ? mint : (i==1 ? sand : sea),.96);
        tile(19,423.5+12*i,1.82,5.3);
    }
    color(steel,.8);
    for (int i=0;i<12;++i) line(584+3*i,467.6,586+3*i,463,.61);
}

void control(Button kind) {
    const bool reset=resetButton(kind);
    const bool pressed=kind==ResetDown || kind==BackDown;
    const bool hot=pressed || kind==ResetFocus || kind==BackFocus;
    const double l=reset ? 300 : 514, r=reset ? 508 : 638;
    const Paint p=hot ? sand : sea;
    Draw state;
    color(mix(midnight,p,pressed ? .36 : hot ? .2 : .12));
    facet({{l,429},{l+6,423},{r,423},{r,446},{r-6,452},{l,452}});
    color(p,hot ? 1 : .67);
    line(l,429,l+6,423,.65);
    line(l+6,423,r,423,.65);
    line(r,423,r,446,.65);
    line(r,446,r-6,452,.65);
    line(r-6,452,l,452,.65);
    line(l,452,l,429,.65);
    tile(l+3,431,1.8,13);
    if (pressed) {
        color(midnight,.76);
        tile(l+6,424,r-l-7,2.5);
        color(white,.94);
        line(l+2,450.7,r-6,450.7,.72);
    }
    if (reset) {
        color(hot ? sand : ice);
        arc(l+24,437.5,5,5,-132,172,1.12);
        facet({{l+17.7,437},{l+18,431.6},{l+23.1,435.7}});
    }
}

void beacon(Mark mark, double x, double y) {
    const bool hot=mark==Active || mark==ActiveBase;
    const bool station=mark==Base || mark==ActiveBase;
    const Paint p=hot ? sand : (station ? lilac : ice);
    shimmer(x,y,9.11,9.11,p,hot ? .94 : .38);
    color(midnight,.99);
    disk(x,y,5.07,5.07);
    color(p,.97);
    if (station) {
        for (int i=0;i<4;++i) {
            const double a=90*i;
            arc(x,y,5.1,5.1,a+12,a+78,1.24);
        }
        facet({{x,y-2.9},{x+2.9,y},{x,y+2.9},{x-2.9,y}});
    } else {
        arc(x,y,4.77,4.77,0,360,.67);
        disk(x,y,2.32,2.32);
    }
    color(white,.97);
    disk(x,y,.99,.99);
    if (hot) {
        color(white);
        for (int i=0;i<4;++i) arc(x,y,6.48,6.48,90*i+34,90*i+56,.84);
    }
}

void orbit(Mark kind, const Ring& ring) {
    const bool here=kind==Location;
    const Paint tint=here ? mint : sand;
    const double size=here ? 9.15 : 12.1;
    const double x=ring.x,y=ring.y;
    color(midnight,.83);
    arc(x,y,size,size,0,360,2.1);
    for (int i=0;i<4;++i) {
        const double a=ring.angle/degree+90*i;
        color(tint);
        arc(x,y,size,size,a+5,a+85,1.25);
        color(white,.94);
        const double u=std::cos(a*degree),v=std::sin(a*degree);
        const double r=size+1.5;
        facet({{x+u*(r+2),y+v*(r+2)},
               {x+u*r-v*1.56,y+v*r+u*1.56},{x+u*r+v*1.56,y+v*r-u*1.56}});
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
            color(ice,.58);
            line(x,y,u,w,.44);
            if (n!=m) line(x,y,r.x+std::cos(a)*n,r.y+std::sin(a)*n,.42);
            if (phase>=30 && phase<=60) {
                color(blue,.62);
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
    const bool hot=k.tag==0xf745085d9fee787bULL;
    if ((hot || k.tag==0x89556260e1598118ULL) && b.width==22 && b.height==22)
        arrow(b,hot);
    else if (k.tag==0xaf1f71f56945b221ULL && b.width==32 && b.height==32) {
        // The cursor's active point is the sprite origin, also on blank space.
        arrow(b,false);
    } else return false;
    frame.pointer=true;
    return true;
}
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count, bool write) {
    if (!v || !c || !uv || count<2 || count%2 || key.palette ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT || !plates::enabled()) return false;
    const bool standard=OpenGL.DstBlend==GL_ONE_MINUS_SRC_ALPHA;
    if (frame.active && standard && write && key.format==2 && key.height==16) {
        const bool ok=lettering::draw(key,v,c,uv,count,{},false,lettering::Chart);
        (ok ? letters : retained)+=unsigned(count/2);
        return ok;
    }
    if (key.format!=11) return false;
    instruments::Panel p;
    if (!frame.tiled) {
        if (!write || !standard || count!=2 || key.height!=256) return false;
        if (!p.read(v,c) || !p.signal.same(full,full,full)) {
            frame.tiles.next=0;
            return false;
        }
        frame.tiled=frame.tiles.accept(key,p.box,base);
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
        glViewport(0,0,OpenGL.WindowWidth,OpenGL.WindowHeight);
        glMatrixMode(GL_MODELVIEW);
        frame.active=backdrop(picture,2);
        if (frame.active) console();
        glMatrixMode(GL_PROJECTION);
        glPopMatrix();
        glPopAttrib();
        return frame.active;
    }
    if (!write) return standard && (marks(mark(key),v,c,count/2) || region(key,v,count));
    if (count!=2) return false;
    if (!standard) return p.read(v,c) && cursor(key,p.box);
    if (key.width==256 && key.height==32 && p.read(v,c,150./255,654) &&
        p.signal.same(full,full,full)) {
        const auto kind=button(key,p.box);
        if (kind==None) return false;
        const unsigned bit=resetButton(kind) ? 1 : 2;
        if (frame.buttons&bit) return false;
        control(kind);
        frame.buttons|=bit;
        return true;
    }
    if (key.width==16 && p.read(v,c) && p.signal.same(full,full,full)) {
        const int id=corner(key,p.box);
        if (id<0 || (frame.corners&(1u<<id))) return false;
        bracket(id);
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
    const Paint tone=selected ? sand : id==Path ? mint : Paint{1,.307,.209};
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
    surface::release(picture);
    pages=complete=dots=circles=pointers=letters=retained=0;
}
} // namespace navigation
