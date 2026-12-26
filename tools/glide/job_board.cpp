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
    const navigation::Sheet* sheet=nullptr;
    const Tube& tube() const { return terminal::tube(sheet->theme); }
    bool pointer=false, screenDrawn=false;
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
    gradient(38,15,294,176,{.004,.008,.024},{.03,.07,.17});
    shimmer(166,78,120,62,blue,.32);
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
    const Tube& tube=frame.tube();
    const bool green=frame.sheet->theme==navigation::Green;
    const Paint tint=face==Union ? amber : face==Corporation ? blue : tube.line;
    gradient(38,15,294,176,{0,0,0},green ? (face ? plate : Paint{.003,.012,.005}) : tube.edge);
    if (!face) return;
    shimmer(166,92,123,77,tint,.24);
    const Paint glow=green ? pale : tube.hot;
    color(glow,.08);
    for (int i=-7;i<=7;++i) line(166+16*i,17,166+16*i,174,.28);
    for (int i=-4;i<=4;++i) line(39,95+16*i,293,95+16*i,.28);
    color(mix(tint,glow,.4),.34);
    for (int i=0;i<4;++i) {
        const double a=i*90;
        arc(166,91,56,56,a+3,a+87,.38);
        arc(166,91,41,41,a+5,a+85,.3);
    }
    for (int i=0;i<72;++i) {
        const double a=degree*(i*5),d=(i%9 ? 59 : 62);
        line(166+57*std::cos(a),91+57*std::sin(a),166+d*std::cos(a),91+d*std::sin(a),.5);
    }
    color(tint,.84);
    brackets(44,21,288,170,7,.85);
    for (int i=0;i<11;++i) {
        const int y=41+i*10;
        const double d=i%5==0 ? 6 : 2;
        tile(49,y,d,.61);
        tile(283-d,y,d,.61);
    }
    if (face==Union || face==Corporation) {
        color(green ? ink : tube.edge,.925);
        tile(72,153,188,17);
        color(tint);
        line(72,153,260,153,.54);
        color(white);
        caption(face==Union ? "BORA MINING GUILD" : "GALSPAN CORPORATION",166,161.4,8.2,175,.21);
    }
}

// Faint engineering drawings behind the glass: three coupled docking rings
// in perspective, a range circle, conduit runs and columns of listings.
void watermark() {
    const Paint p=frame.tube().line;
    const Paint sheen=frame.sheet->theme==navigation::Green ? Paint{.02,.6,.24} : frame.tube().key;
    const struct { double x,y,w,h; } rings[]={{205,255,37,21},{366,186,40,13},{300,293,108,29},{382,290,46,24}};
    glPushMatrix();
    glTranslated(300,245,0);
    glRotated(-7,0,0,1);
    glTranslated(-300,-245,0);
    for (const auto& q:rings) {
        for (int i=0;i<4;++i) {
            color(sheen,.05);
            arc(q.x,q.y,q.w,q.h,0,360,17-4*i);
        }
        color({0,0,0},.34);
        arc(q.x,q.y,q.w,q.h,0,360,4.4);
        color(sheen,.3);
        arc(q.x,q.y,q.w+3,q.h+3,0,360,.6);
        arc(q.x,q.y,q.w-3,q.h-3,0,360,.6);
    }
    const Point spokes[][2]={{{236,243},{330,190}},{{238,263},{338,280}},{{372,200},{379,266}}};
    for (const auto& q:spokes) {
        color(sheen,.075);
        line(q[0].x,q[0].y,q[1].x,q[1].y,11);
        color({0,0,0},.28);
        line(q[0].x,q[0].y,q[1].x,q[1].y,4);
    }
    glPopMatrix();
    color(p,.13);
    arc(565,438,98,98,0,360,.6);
    arc(565,438,93,93,200,310,.35);
    const Point runs[][2]={
        {{464,222},{534,222}},{{534,222},{534,345}},{{30,237},{30,263}},{{30,263},{166,263}},{{235,320},{235,408}},
        {{92,408},{235,408}},{{383,396},{539,396}},{{539,396},{539,480}},{{383,396},{383,426}},{{383,426},{470,426}},
        {{75,366},{75,480}},{{79,382},{79,480}},{{85,390},{85,480}},{{0,366},{75,366}},{{372,50},{372,172}},
        {{475,50},{475,90}},{{475,90},{603,90}},{{441,404},{441,480}}
    };
    for (const auto& q:runs) line(q[0].x,q[0].y,q[1].x,q[1].y,.5);
    listing(38,98,11,11,56,p,.25);
    listing(592,63,11,31,42,p,.17,3);
    listing(300,345,11,12,66,p,.15,7);
}

void directory() {
    Draw state;
    const Tube& tube=frame.tube();
    const Paint black{0,0,0};
    gradient(0,0,640,205,tube.edge,tube.field);
    gradient(0,205,640,310,tube.field,tube.field);
    gradient(0,310,640,480,tube.field,tube.edge);
    color(tube.line,.03);
    for (int x=8;x<640;x+=8) line(x,0,x,480,.4);
    watermark();

    // Darken the reading areas, headers and scroll tracks under the raster.
    gradient(24,236,298,382,black,black,.34);
    slab(24,213,313.5,236,{8,8,0,0},black,black,.66);
    slab(24,382,313.5,420,{0,0,8,8},black,black,.3);
    slab(369,27,618,50,{8,8,0,0},black,black,.66);
    gradient(330,51,603,420,black,black,.3);
    gradient(298,236,313.5,309,black,black,.75);
    gradient(298,309,313.5,382,black,black,.75);
    slab(603.5,50,618,420,{0,0,8,0},black,black,.75);
    raster(0,0,640,480,.36);

    // The display runs off the top of the screen, with curved glass each side.
    color(black);
    tile(35,-1,264,181);
    falloff(24,-1,35,180,black,.15,1);
    falloff(299,-1,310.5,180,black,1,.15);
    gradient(35,180,299,199,black,black);
    falloff(24,180,35,199,black,.15,1);
    falloff(299,180,310.5,199,black,1,.15);
    standby();
    glowFrame(24,-20,310.5,200.5,tube.line);

    glowFrame(369,27,618,50,tube.line,1.3,{8,8,0,0},true);
    glowFrame(329,50,618,420,tube.line,1.3,{8,0,8,8});
    glowLine(603.5,50.5,603.5,419.5,tube.line,.8);
    for (int i=0;i<2;++i) glowLine(339,172+124*i,596,172+124*i,tube.line,.85);

    // Detail pane. No predicted job status, fee or selected row.
    glowFrame(24,213,313.5,420,tube.line);
    glowLine(24.5,236,313,236,tube.line);
    glowLine(24.5,382,313,382,tube.line);
    glowLine(298,236.5,298,381.5,tube.line,.8);
    glowLine(306,213,329,213,tube.line);
}

void item(Border kind,const Rect& box) {
    const bool selected=kind==Choice || kind==Hover;
    const Tube& tube=frame.tube();
    const Paint dim=frame.sheet->theme==navigation::Green ? emerald : tube.key;
    const Paint p=kind==Hover ? tube.hot : selected ? tube.line : dim;
    const double x=box.left,y=box.top,r=box.right(),b=box.bottom();
    if (selected) {
        // Tint the reading side only. The picture keeps its own colors.
        falloff(468,y-10,603,y+110,p,0,.14);
        color(p,.9);
        tile(331,y-9,1.55,118);
        line(592,y+6,596,y+10,1.16);
        line(596,y+10,592,y+14,1.16);
    }
    color(p,.95);
    rim(x,y,r,b,1);
    if (selected) brackets(x-.86,y-.86,r+.86,b+.86,9.65,.95);
}

bool frameParts(const materials::Key& k, const TVertexStruct* v, const TColorStruct* c,
                long count) {
    if (count>6) return false;
    const auto theme=frame.sheet->theme;
    const Border edge=border(k,theme);
    const Arrow arrow=rockerFace(k,theme);
    if (!edge && !arrow) return false;
    Rect boxes[3];
    int ids[3];
    unsigned mask=0;
    unsigned& used=edge ? frame.rows : frame.scroll;
    for (int i=0;i<count/2;++i) {
        instruments::Panel p;
        if (!p.read(v+2*i,c+2*i) || !p.signal.same(full,full,full)) return false;
        boxes[i]=p.box;
        const int id=ids[i]=edge ? row(p.box) : scroll(k,p.box,theme);
        if (id<0 || ((mask|used)&(1u<<id))) return false;
        mask|=1u<<id;
    }
    Draw state;
    for (int i=0;i<count/2;++i) {
        if (edge) item(edge,boxes[i]);
        else rocker(boxes[i],frame.tube(),ids[i]%2!=0,arrow>=UpFocus,arrow>=UpHeld);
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
    if (!frame.sheet) {
        if (!standard || count!=2 || k.format!=11 || k.height!=256) return false;
        if (!p.read(v,c) || !p.signal.same(full,full,full)) {
            frame.tiles.next=0;
            return false;
        }
        frame.sheet=frame.tiles.accept(k,p.box,sheets);
        if (!frame.sheet) return false;
        directory();
        return true;
    }
    if (!standard) {
        if (frame.pointer || !sprite(k,32,32) || count!=2 || !p.read(v,c) ||
            p.box.width!=22 || p.box.height!=22) return false;
        const auto& cursor=navigation::cursors[frame.sheet->theme];
        const bool hot=k.tag==cursor.hot;
        if (!hot && k.tag!=cursor.normal) return false;
        pointer(p.box,hot,frame.sheet->theme);
        frame.pointer=true;
        return true;
    }
    if (k.format==2 && k.height==16) {
        const bool ok=lettering::draw(k,v,c,uv,count,{},false,lettering::Offers,frame.sheet->theme);
        (ok ? stats.letters : stats.retained)+=unsigned(count/2);
        return ok;
    }
    if (k.format!=11) return false;
    if (k.height==128 && count==2 && cardIndex(k) && p.read(v,c) && p.signal.same(full,full,full))
        return illustrate(k,p.box);
    if (k.height==16 || k.height==128) return frameParts(k,v,c,count);
    if (count!=2) return false;
    if (k.height==32 && p.read(v,c,150./255) && p.signal.same(full,full,full)) {
        const auto kind=action(k,p.box,frame.sheet->theme);
        if (!kind) return false;
        const unsigned bit=navigation::resetButton(kind) ? 1 : 2;
        if (frame.buttons&bit) return false;
        terminal::key(p.box,kind,frame.tube());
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
        const unsigned bit=bezel(k,p.box,frame.sheet->theme);
        if (!bit || (frame.bezel&bit)) return false;
        frame.bezel|=bit;
        return true;
    }
    return false;
}

bool indicator(const TVertexStruct& v, const TColorStruct& c) {
    if (!frame.sheet) return false;
    const int i=railColumn(v,c);
    if (i<0) return false;
    Draw state;
    const Tube& tube=frame.tube();
    const Paint dim=frame.sheet->theme==navigation::Green ? emerald : tube.key;
    color(i%2 ? dim : i==4 ? tube.hot : tube.line,i==4 ? .8 : i%2 ? .6 : .72);
    tile(v.ax,v.ay,1,v.by-v.ay);
    if (i>0 && i<8 && v.by-v.ay>14) {
        const double cy=.5*(v.ay+v.by);
        color(ink,.8);
        for (double delta:{-3.,0.,3.}) tile(v.ax,cy+delta,1,.61);
    }
    ++stats.stripes;
    return true;
}

void present() {
    if (frame.sheet) {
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
