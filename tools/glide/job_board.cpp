// SPDX-License-Identifier: LGPL-2.1-or-later
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "terminal.h"
#include "job_board.h"

namespace contracts {
namespace {
using namespace terminal;
constexpr double full=240./255;
struct Frame {
    navigation::TileSequence tiles;
    bool active=false, pointer=false, screenDrawn=false;
    unsigned covered=0;
    unsigned bezel=0, buttons=0, scroll=0, rows=0, focus=0, hover=0;
} frame;
struct Stats {
    unsigned shown=0, complete=0, cursors=0, choices=0, hover=0, letters=0, retained=0;
    unsigned stripes=0, pictures=0, missing=0, monitors=0, slots=0;
} stats;

surface::Map images[fileCount]={};

bool illustrate(const materials::Key& key,const Rect& box) {
    const unsigned still=stillIndex(key,box);
    const unsigned index=still ? still : cardIndex(key), bit=still ? 8 : position(box);
    if (!index || !bit || (frame.covered&bit) || (still && frame.screenDrawn)) return false;
    auto& image=images[index-1];
    image.width=still ? 1280 : 768;
    image.height=still ? 805 : 576;
    const GLuint source=surface::texture(image,"Brief","ART1",index);
    if (!station::picture(source,box.left,box.top,box.right(),box.bottom())) {
        ++stats.missing;
        return false;
    }
    if (still) frame.screenDrawn=true;
    ++stats.pictures;
    stats.slots|=1u<<(index-1);
    frame.covered|=bit;
    return true;
}

// An independent sun and orbital ephemeris for the flat Sol title card.
// The game controls when it gives way to a model on a separate background.
void solar() {
    gradient(38,15,294,176,ink,{.035,.116,.178});
    shimmer(166,78,120,62,blue,.39);
    for (int j=0;j<86;++j) {
        const double x=46+(j*131)%239, y=20+(j*j*47+j*83)%111;
        const double r=j%17 ? .39 : .84;
        color(white,.29+.45*(j%6)/6.);
        disk(x,y,r,r);
    }
    color(amber,.84);
    brackets(44,21,288,170,7,.85);
    color(ice,.7);
    arc(166,77,46,46,-157,-25,.65);
    arc(166,77,46,46,23,155,.65);
    for (int i=0;i<24;++i) {
        const double a=(15*i)*degree, d=i%3==0 ? 38 : 31;
        color(amber,i%3==0 ? 1 : .74);
        line(166+24*std::cos(a),77+24*std::sin(a),166+d*std::cos(a),77+d*std::sin(a),
             i%3==0 ? 1.95 : .88);
    }
    color(amber);
    disk(166,77,19.2,19.2);
    color(white);
    disk(166,77,15.4,15.4);
    glPushMatrix();
    glTranslated(166,77,0);
    glRotated(-17,0,0,1);
    color(ink);
    arc(0,0,72,12,4,176,4.4);
    color(ice);
    arc(0,0,72,12,0,180,1.6);
    arc(0,0,72,12,180,225,.72);
    arc(0,0,72,12,315,360,.72);
    color(white);
    disk(62.35,6,3.95,3.95);
    glPopMatrix();
    color(white);
    caption("SOL GOVERNMENT",166,146,11.3,184,.29);
    color(amber);
    line(89,158,243,158,.84);
}

// This empty preview is covered naturally when the application submits
// a briefing, an animation, or a still at the measured picture aperture.
void standby(Screen face=UnknownScreen) {
    if (face==SolGovernment) return solar();
    const Paint tint=face==Union ? amber : face==Corporation ? blue : sea;
    gradient(38,15,294,176,ink,plate);
    shimmer(166,92,123,77,tint,face ? .288 : .126);
    color(pale,.098);
    for (int i=-7;i<=7;++i) line(166+16*i,17,166+16*i,174,.28);
    for (int i=-4;i<=4;++i) line(39,95+16*i,293,95+16*i,.28);
    color(pale,.31);
    for (int i=0;i<4;++i) {
        const double a=i*90;
        arc(166,91,56,56,a+3,a+87,.38);
        arc(166,91,41,41,a+5,a+85,.3);
    }
    for (int i=0;i<72;++i) {
        const double a=degree*(i*5),d=(i%9 ? 59 : 62);
        line(166+57*std::cos(a),91+57*std::sin(a),166+d*std::cos(a),91+d*std::sin(a),.5);
    }
    if (face) {
        color(tint,.84);
        brackets(44,21,288,170,7,.85);
        for (int i=0;i<11;++i) {
            const int y=41+i*10;
            const double d=i%5==0 ? 6 : 2;
            tile(49,y,d,.61);
            tile(283-d,y,d,.61);
        }
        if (face==Union || face==Corporation) {
            color(ink,.925);
            tile(72,153,188,17);
            color(tint);
            line(72,153,260,153,.54);
            color(white);
            caption(face==Union ? "BORA MINING GUILD" : "GALSPAN CORPORATION",166,161.4,8.2,175,.21);
        }
        return;
    }
    color(sea,.88);
    arc(166,91,24,24,-44,103,.8);
    arc(166,91,24,24,111,302,.8);
    disk(183,74,2.1,2.1);
    color(ice);
    facet({{153,89},{176,81},{170.5,91.5},{163,93}});
    facet({{161,94.5},{170,93.1},{163.9,102.5}});
    color(pale);
    caption("PREVIEW",166,162,5.9,70,.32);
    brackets(44,21,288,170,5,.75);
}

void directory() {
    Draw state;
    gradient(0,0,640,480,{.028,.087,.13},ink);
    shimmer(605,0,505,350,blue,.094);
    color(steel,.61);
    tile(320,19,.55,400);
    tile(23,429,594,.42);
    tile(23,19,.56,165);
    tile(309,19,.56,165);
    for (int y : {56,83,110,137,164}) {
        tile(23,y,6,.53);
        tile(304,y,6,.53);
    }
    // A small, warm status mark on the display housing.
    color(ink);
    tile(34,11,264,169);
    standby();
    color(steel);
    rim(36.5,13.5,295.5,177.5,.54);
    color(ice,.79);
    brackets(35,12,297,179,11,.93);
    color(sea);
    tile(38,188,20,1.26);
    color(pale);
    caption("BRIEFING",93,189,5.34,57,.26);
    color(steel);
    line(131,188.7,275,188.7,.42);
    color(amber);
    for (int j=0;j<3;++j) line(282+4*j,191,285+4*j,186,.93);

    // Detail pane. No predicted job status, fee or selected row.
    gradient(23,210,314,380,plate,ink);
    color(blueSlate,.94);
    tile(23,210,291,25);
    color(steel);
    rim(23,210,314,380,.49);
    for (double x : {25,252}) line(x,225,x+58,225,.46);
    line(296.5,237,296.5,378,.51);
    color(ice);
    tile(23,210,31,.98);
    tile(57,210,6,.98);
    color(steel,.84);
    tile(305,257,.6,105);
    tile(610,70,.6,323);
    for (int i=0;i<4;++i) {
        color(i ? steel : sea);
        tile(333+4*i,33,1.65,10);
    }
    color(steel);
    line(355,38,422,38,.57);
    line(550,38,615,38,.57);
    for (double y:{55,180,304}) {
        color(ink,.54);
        tile(333,y,267,116);
        color(blueSlate,.6);
        line(474,y+22,590,y+22,.38);
    }
    color(steel,.83);
    for (int i=0;i<4;++i) line(331,51+124*i,617,51+124*i,.5);

    // Footer carries only the screen name. Its return label comes from the game.
    color(ice);
    for (int i=-1;i<=1;++i) {
        disk(30,455+i*5,1.25,1.25);
        tile(34,454.42+i*5,12-i*2,1.16);
    }
    color(white);
    caption("JOB BOARD",96,455.2,8.15,80,.245);
    color(steel);
    line(149,455,475,455,.51);
    for (int i=0;i<5;++i) tile(23+3*i,473,1.52,1.03);
}

void item(Border kind,const Rect& box) {
    const bool selected=kind==Choice || kind==Hover;
    const Paint p=kind==Hover ? amber : selected ? ice : steel;
    const double x=box.left,y=box.top,r=box.right(),b=box.bottom();
    if (selected) {
        color(p,.066);
        tile(333,y-6,267,116);
        color(p,.85);
        tile(333,y-6,1.55,116);
        line(592,y+6,596,y+10,1.16);
        line(596,y+10,592,y+14,1.16);
    }
    color(p,.89);
    rim(x,y,r,b,1);
    if (selected) brackets(x-.86,y-.86,r+.86,b+.86,9.65,.95);
}

bool frameParts(const materials::Key& k, const TVertexStruct* v, const TColorStruct* c,
                long count) {
    if (count>6) return false;
    const Border edge=border(k);
    const Arrow arrow=rockerFace(k);
    if (!edge && !arrow) return false;
    Rect boxes[3];
    int ids[3];
    unsigned mask=0;
    unsigned& used=edge ? frame.rows : frame.scroll;
    for (int i=0;i<count/2;++i) {
        instruments::Panel p;
        if (!p.read(v+2*i,c+2*i) || !p.signal.same(full,full,full)) return false;
        boxes[i]=p.box;
        const int id=ids[i]=edge ? row(p.box) : scroll(k,p.box);
        if (id<0 || ((mask|used)&(1u<<id))) return false;
        mask|=1u<<id;
    }
    Draw state;
    for (int i=0;i<count/2;++i) {
        if (edge) item(edge,boxes[i]);
        else rocker(boxes[i],ids[i]%2!=0,arrow>=UpFocus,arrow>=UpHeld);
    }
    used|=mask;
    if (edge==Choice) frame.focus|=mask;
    if (edge==Hover) frame.hover|=mask;
    return true;
}
} // namespace

bool draw(const materials::Key& k, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!v || !c || !uv || count<2 || count%2 || k.palette ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT || !plates::enabled()) return false;
    const bool standard=OpenGL.DstBlend==GL_ONE_MINUS_SRC_ALPHA;
    instruments::Panel p;
    if (!frame.active) {
        if (!standard || count!=2 || k.format!=11 || k.height!=256) return false;
        if (!p.read(v,c) || !p.signal.same(full,full,full)) {
            frame.tiles.next=0;
            return false;
        }
        if (!frame.tiles.accept(k,p.box,sheet)) return false;
        directory();
        frame.active=true;
        return true;
    }
    if (!standard) {
        if (frame.pointer || !sprite(k,32,32) || count!=2 || !p.read(v,c) ||
            p.box.width!=22 || p.box.height!=22) return false;
        const bool hot=k.tag==0xf745085d9fee787bULL;
        if (!hot && k.tag!=0x89556260e1598118ULL) return false;
        arrow(p.box,hot);
        frame.pointer=true;
        return true;
    }
    if (k.format==2 && k.height==16) {
        const bool ok=lettering::draw(k,v,c,uv,count,{},false,lettering::Offers);
        (ok ? stats.letters : stats.retained)+=unsigned(count/2);
        return ok;
    }
    if (k.format!=11) return false;
    if (k.height==128 && count==2 && cardIndex(k) && p.read(v,c) && p.signal.same(full,full,full))
        return illustrate(k,p.box);
    if (k.height==16 || k.height==128) return frameParts(k,v,c,count);
    if (count!=2) return false;
    if (k.height==32 && p.read(v,c,150./255) && p.signal.same(full,full,full)) {
        const auto kind=action(k,p.box);
        if (!kind) return false;
        const unsigned bit=navigation::resetButton(kind) ? 1 : 2;
        if (frame.buttons&bit) return false;
        terminal::key(p.box,kind);
        frame.buttons|=bit;
        return true;
    }
    if (k.height==256 && p.read(v,c) && p.signal.same(full,full,full)) {
        if (stillIndex(k,p.box)) return illustrate(k,p.box);
        const auto face=screen(k,p.box);
        if (face && !frame.screenDrawn) {
            Draw state;
            standby(face);
            frame.screenDrawn=true;
            ++stats.monitors;
            return true;
        }
        const unsigned bit=bezel(k,p.box);
        if (!bit || (frame.bezel&bit)) return false;
        frame.bezel|=bit;
        return true;
    }
    return false;
}

bool indicator(const TVertexStruct& v, const TColorStruct& c) {
    if (!frame.active) return false;
    const int i=railColumn(v,c);
    if (i<0) return false;
    Draw state;
    color(i==4 ? ice : i>=3 && i<=5 ? sea : steel,i==4 ? .89 : .75);
    tile(v.ax,v.ay,1,v.by-v.ay);
    if (i>0 && i<8 && v.by-v.ay>14) {
        const double cy=.5*(v.ay+v.by);
        color(pale);
        for (double delta:{-3.,0.,3.}) tile(v.ax,cy+delta,1,.61);
    }
    ++stats.stripes;
    return true;
}

void present() {
    if (frame.active) {
        stats.complete+=(frame.bezel==3 && frame.buttons==3 && frame.scroll==15);
        stats.cursors+=frame.pointer;
        stats.choices+=frame.focus!=0;
        stats.hover+=frame.hover!=0;
        if (++stats.shown==1 || stats.shown%240==0) {
            GlideMsg("Contracts: frames=%u controls=%u cursors=%u selected=%u hover=%u letters=%u "
                     "retained=%u rail=%u last=%x/%x/%x/%x/%x/%x\n",stats.shown,stats.complete,stats.cursors,
                     stats.choices,stats.hover,stats.letters,stats.retained,stats.stripes,
                     frame.bezel,frame.buttons,frame.scroll,frame.rows,frame.focus,frame.hover);
            GlideMsg("Illustrations: frames=%u shown=%u missing=%u monitors=%u slots=%x rows=%x\n",
                     stats.shown,stats.pictures,stats.missing,stats.monitors,stats.slots,frame.covered);
        }
    }
    frame={};
}

void release() {
    for (auto& image:images) surface::release(image);
    frame={};
    stats={};
}
} // namespace contracts
