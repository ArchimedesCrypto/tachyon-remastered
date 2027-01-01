// SPDX-License-Identifier: LGPL-2.1-or-later
// Station concourses with independently drawn, game-timed instruments.
// The application handles input, choices, navigation, audio and the pilot.
#include <cmath>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "terminal.h"
#include "deck.h"
#include "terminal_keys.h"
#include "job_board.h"
#include "rooms.h"
#include "map_ui.h"
#include "scene.h"

namespace presentation {
extern DWORD aspectStarted;
extern bool aspectNotice, remasterNotice;
}

namespace rooms {
namespace {
using namespace station;
using deck::Region;
deck::Frame frame;
struct Totals {
    unsigned shown=0, complete=0, focused=0, animations=0;
    unsigned panels=0, typeCells=0, rejected=0, cursors=0;
};
struct RoomState {
    Backdrop image;
    Totals totals;
};
RoomState states[sizeof(deck::layouts)/sizeof(*deck::layouts)];
Totals& stats() { return states[frame.room].totals; }
const RoomPalette& theme() {
    switch (frame.room) {
    case deck::GalSpan: return spanRoomPalette;
    case deck::Bora:
    case deck::BoraDispatch: return boraRoomPalette;
    case deck::Vegas: return vegasRoomPalette;
    case deck::GalSpanDispatch: return dispatchRoomPalette;
    case deck::Quarantine: return quarantineRoomPalette;
    default: return greenRoomPalette;
    }
}
bool legend=false, pointer=false;
int focusY=0;
double focusStrength=0;

// Visible glass of every monitor, clockwise from its upper left corner. The
// studio models trace the same corners from the original artwork.
struct Pane { Region id; Point p[4]; };
constexpr Pane alphaPanes[]={
    {deck::Station,{{20,-4},{153,43},{129,88},{-10,53}}},
    {deck::Fuel,{{390,84},{453,71},{468,110},{405,119}}},
    {deck::Link,{{553,51},{629,37},{641,84},{565,96}}},
    {deck::Options,{{13,208},{50,210},{52,248},{13,246}}},
    {deck::News,{{72,207},{106,208},{113,245},{73,244}}},
    {deck::Board,{{489,336},{537,340},{527,381},{479,375}}},
    {deck::File,{{571,345},{629,349},{625,393},{567,389}}},
    {deck::Scope,{{203,299},{233,302},{227,327},{197,324}}},
    {deck::Signal,{{285,299},{326,295},{326,327},{279,335}}},
};
constexpr Pane solPanes[]={
    {deck::News,{{279,29},{306,31},{308,70},{280,67}}},
    {deck::Options,{{402,41},{424,43},{424,75},{402,73}}},
    {deck::Signal,{{344,34.5},{367,36},{366,68.5},{343,66}}},
    {deck::Chart,{{231,223},{300,218},{309,258},{232,271}}},
    {deck::Board,{{375,304},{419,295},{435,343},{373,358}}},
    {deck::File,{{190,347},{250,349},{246,422},{180,418}}},
    {deck::Scope,{{377,168},{393,167},{394,197},{378,199}}},
    {deck::Station,{{548,179},{562,178},{562,200},{548,201}}},
};

// The studio names describe the cabinets. Bind the icons by the original
// control strips: e.g. GalSpan's overhead "Map" shows the news network.
constexpr Pane galspanPanes[]={
    {deck::News,{{411,34},{444,27},{450,72},{413,79}}},
    {deck::File,{{61,303},{105,302},{105,346},{59,346}}},
    {deck::Options,{{146,258},{169,258},{168,283},{145,283}}},
    {deck::Chart,{{456,299},{506,301},{503,343},{453,341}}},
    {deck::Board,{{446,371},{498,382},{485,418},{433,407}}},
};
constexpr Pane boraPanes[]={
    {deck::Options,{{213,13},{245,6},{251,33},{221,40}}},
    {deck::File,{{209,232},{246,233},{243,266},{208,266}}},
    {deck::News,{{401,235},{431,235},{433,268},{404,269}}},
    {deck::Board,{{334,284},{368,281},{386,317},{337,324}}},
};

constexpr Pane vegasPanes[]={
    {deck::News,{{222,291},{260,300},{256,340},{217,331}}},
    {deck::File,{{300,309},{348,320},{343,363},{294,351}}},
    {deck::Board,{{370,328},{423,341},{417,385},{364,372}}},
    {deck::Options,{{562,31},{650,31},{659,73},{571,72}}},
};
constexpr Pane boraDispatchPanes[]={
    {deck::Chart,{{299,247},{354,245},{353,307},{299,309}}},
    {deck::News,{{381,240},{419,239},{418,281},{381,282}}},
    {deck::Options,{{300,174},{329,174},{329,203},{300,203}}},
    {deck::File,{{15,163},{47,162},{47,191},{16,194}}},
    {deck::Board,{{581,184},{632,186},{630,227},{579,221}}},
};
constexpr Pane galSpanDispatchPanes[]={
    {deck::Board,{{148,273},{193,272},{188,336},{149,336}}},
    {deck::File,{{243,305},{281,306},{282,361},{243,360}}},
    {deck::News,{{276,61},{302,59},{306,87},{281,90}}},
    {deck::Options,{{557,309},{581,309},{582,332},{559,333}}},
};
constexpr Pane quarantinePanes[]={
    {deck::Options,{{408,97},{438,90},{445,108.6},{407,117.6}}},
    {deck::Board,{{412,202.4},{454,197.6},{454.6,248},{412,249.6}}},
    {deck::File,{{292,208.6},{314,206.6},{314.4,243.6},{292.6,246}}},
    {deck::Chart,{{150,290},{198,289.4},{212.6,321},{163,324.4}}},
    {deck::News,{{1,362},{67,355.6},{81.4,402},{1,416}}},
};

const Pane* pane(Region id) {
    const auto find=[id](const auto& panes) -> const Pane* {
        for (const auto& p : panes) if (p.id==id) return &p;
        return nullptr;
    };
    switch (frame.room) {
    case deck::GalSpan: return find(galspanPanes);
    case deck::Bora: return find(boraPanes);
    case deck::Vegas: return find(vegasPanes);
    case deck::BoraDispatch: return find(boraDispatchPanes);
    case deck::GalSpanDispatch: return find(galSpanDispatchPanes);
    case deck::Quarantine: return find(quarantinePanes);
    case deck::Europa: return find(solPanes);
    default: return find(alphaPanes);
    }
}

Point lerp(Point a, Point b, double t) { return {a.x+(b.x-a.x)*t,a.y+(b.y-a.y)*t}; }
void vertex(Point p, Paint c, double a) { color(c,a); glVertex2d(p.x,p.y); }

// Draw in flat, centered units and let the matrix lean the artwork with its
// monitor. The transform stays affine, so no vertex can leave the clip volume.
struct Tilt {
    double w, h;
    explicit Tilt(const Pane& q) {
        const Point* p=q.p;
        const double ux=.5*(p[1].x-p[0].x+p[2].x-p[3].x), uy=.5*(p[1].y-p[0].y+p[2].y-p[3].y);
        const double vx=.5*(p[3].x-p[0].x+p[2].x-p[1].x), vy=.5*(p[3].y-p[0].y+p[2].y-p[1].y);
        w=std::sqrt(ux*ux+uy*uy);
        h=std::sqrt(vx*vx+vy*vy);
        const double m[16]={ux/w,uy/w,0,0, vx/h,vy/h,0,0, 0,0,1,0,
                            .25*(p[0].x+p[1].x+p[2].x+p[3].x),.25*(p[0].y+p[1].y+p[2].y+p[3].y),0,1};
        glPushMatrix();
        glMultMatrixd(m);
    }
    ~Tilt() { glPopMatrix(); }
    Tilt(const Tilt&)=delete;
    Tilt& operator=(const Tilt&)=delete;
};

void border(double x, double y, double w, double h, double s) {
    for (int sign : {-1,1}) {
        tile(x-w*.5,y+h*.5*sign-s*.5,w,s);
        tile(x+w*.5*sign-s*.5,y-h*.5,s,h);
    }
}

// Smoked tube glass: a dim phosphor bed, grey light pooled at its foot and
// dark raster lines. Nothing here emits more than the room around it.
void glass(const Pane& q, Paint bed, Paint glow, double haze, double lit=0) {
    const Point* p=q.p;
    const Point mid=lerp(lerp(p[0],p[2],.5),lerp(p[1],p[3],.5),.5);
    glBegin(GL_TRIANGLE_FAN);
    vertex(mid,mix(bed,glow,.17+.2*lit),.9);
    for (int i=0;i<=4;++i) vertex(p[i%4],bed,.93);
    glEnd();
    const double foot=.56;
    glBegin(GL_QUADS);
    vertex(lerp(p[0],p[3],foot),dust,0);
    vertex(lerp(p[1],p[2],foot),dust,0);
    vertex(p[2],dust,.55*haze);
    vertex(p[3],dust,haze);
    glEnd();
}

void raster(const Pane& q, double pitch, double strength) {
    const Point* p=q.p;
    const double side=std::hypot(p[3].x-p[0].x,p[3].y-p[0].y);
    const int rows=int(side/pitch);
    color({0,.012,.008},strength);
    for (int i=0;i<rows;++i) {
        const double t=(i+.5)/rows;
        const auto a=lerp(p[0],p[3],t), b=lerp(p[1],p[2],t);
        line(a.x,a.y,b.x,b.y,.4*pitch);
    }
}

void outline(const Pane& q, Paint tone, double strength, double size) {
    color(tone,strength);
    for (int i=0;i<4;++i) line(q.p[i].x,q.p[i].y,q.p[(i+1)%4].x,q.p[(i+1)%4].y,size);
}

void limb(double x1, double y1, double x2, double y2, double size) {
    line(x1,y1,x2,y2,size);
    disk(x1,y1,.5*size,.5*size);
    disk(x2,y2,.5*size,.5*size);
}

// The four emblems of the original terminals in a circle of radius twenty.
// Strokes grow by `g` for the soft bloom beneath the solid mark.
constexpr double bloom=.055;
void person(double g) {
    arc(0,0,20,20,0,360,1.35+g);
    disk(0,-13.1,3.1+.5*g,3.4+.5*g);
    limb(-3.2,-8.2,-8,-12,2.3+g);
    limb(-8,-12,-3.6,-14.3,2+g);
    limb(3.3,-8.3,6.9,-1.6,2.7+g);
    facet({{-4.4-g/2,-9.6},{4.4+g/2,-9.6},{3.6+g/2,1.5},{-3.7-g/2,1.5}});
    limb(-1.9,.5,-6.4,12.9,3.3+g);
    limb(1.8,.5,2.9,13.4,3.3+g);
}

void dollar(double g) {
    arc(0,-4.35,6.1,4.35,90,338,4+g);
    arc(0,4.35,6.1,4.35,-90,158,4+g);
    tile(-1.25-g/2,-12.4-g/2,2.5+g,24.8+g);
}

void circuit(double g) {
    arc(0,0,20,20,0,360,1.3+g);
    constexpr double rows[]={-10.4,-5.2,0,5.2,10.4};
    for (int i=0;i<5;++i) for (int s : {-1,1}) {
        const double y=rows[i], rim=s*std::sqrt(400-y*y);
        const double node=s*((i+(s>0))%2 ? 11.6 : 14.4);
        arc(node,y,1.75,1.75,0,360,.95+g);
        line(rim,y,node+s*1.7,y,.95+g);
        line(node-s*1.7,y,s*7.2,y,.95+g);
        if (i<4) line(node,y+1.7,s*((i+1+(s>0))%2 ? 11.6 : 14.4),rows[i+1]-1.7,.8+g);
    }
}

void network(double g) {
    constexpr double cy=2.2, r=16.4, node=5;
    constexpr double at[]={-90,30,150,270};
    for (int i=0;i<3;++i) {
        const double a=at[i]*degree, b=at[i+1]*degree;
        const Point m{r*std::cos(a),cy+r*std::sin(a)}, n{r*std::cos(b),cy+r*std::sin(b)};
        const double u=(n.x-m.x)/(r*1.7320508), v=(n.y-m.y)/(r*1.7320508);
        arc(m.x,m.y,node,node,0,360,1.6+g);
        arc(0,cy,r,r,at[i]+17.6,at[i+1]-17.6,1.5+g);
        line(m.x+node*u,m.y+node*v,n.x-node*u,n.y-node*v,1.5+g);
    }
}

void query(double g, Paint ink, Paint hole) {
    color(ink,g ? bloom : 1);
    arc(0,0,20,20,0,360,1.35+g);
    tile(-11.2-g/2,-10.4-g/2,22.4+g,20.8+g);
    for (int s : {-1,1}) for (int i=0;i<4;++i) {
        const double y=-6.6+4.4*i;
        line(s*11.2,y,s*std::sqrt(400-y*y),y,1.75+g);
    }
    if (g) return;
    color(hole);
    arc(0,-3.6,3.7,3.35,-188,62,2.9);
    line(1.4,-1.1,0,3.3,2.9);
    disk(0,6.9,1.75,1.75);
}

void worlds(double g, Paint ink, Paint hole) {
    struct World { double x,y,w,h; };
    constexpr World bodies[]={{-9.6,-6.6,4.7,4.7},{-2.3,-8.6,5.6,5.1},{4.2,-5.6,6.1,4.9},
                              {7,5.4,8,7.4},{-6.2,11.2,3.4,2.9},{-.7,12.7,2.1,1.8}};
    color(ink,g ? bloom : 1);
    arc(0,0,20,20,0,360,1.35+g);
    for (const auto& b : bodies) {
        if (!g) {
            color(hole);
            disk(b.x,b.y,b.w+.65,b.h+.65);
            color(ink);
        }
        disk(b.x,b.y,b.w+.5*g,b.h+.5*g);
    }
    if (g) return;
    disk(-13.7,-3,1,1);
    disk(-10.4,9.3,1.05,1.05);
    glPushMatrix();
    glTranslated(4.2,-5.6,0);
    glRotated(-27,0,0,1);
    color(hole);
    arc(0,0,10.1,2.9,-28,208,1.9);
    color(ink);
    arc(0,0,10.1,2.9,-32,212,.95);
    glPopMatrix();
}

void terminal(Region id, double lit) {
    const Pane* q=pane(id);
    if (!q) return;
    const auto& tube=theme();
    const Paint ink=mix(mix(tube.bed,tube.ink,.72),tube.hot,lit);
    glass(*q,tube.bed,tube.glow,.15,lit);
    {
        const Tilt view(*q);
        const double r=.445*(view.w<view.h ? view.w : view.h);
        shimmer(0,0,.49*view.w,.49*view.h,mix(tube.glow,tube.ink,lit),.13+.25*lit);
        // Wide consoles stretch their emblem in the same way as the originals.
        const double wide=view.w>1.18*view.h ? 1.16 : 1;
        glPushMatrix();
        glScaled(wide*r/20,r/20,1);
        const auto emblem=[&](double g) {
            if (id==deck::Options) return query(g,ink,tube.bed);
            if (id==deck::Chart) return worlds(g,ink,tube.bed);
            color(ink,g ? bloom : 1);
            if (id==deck::File) return person(g);
            if (id==deck::News) return network(g);
            circuit(g);
            if (!g) { color(tube.bed); dollar(2.6); color(ink); }
            dollar(g);
        };
        for (int i=6;i;--i) emblem(i*(.75+.3*lit));
        emblem(0);
        glPopMatrix();
    }
    raster(*q,1.04,.24-.08*lit);
    if (lit) {
        outline(*q,tube.ink,.16*lit,2.2);
        outline(*q,tube.hot,.5*lit,.5);
    }
}

// A soft black pool keeps a label readable without putting a panel on the wall.
void tag(const char* label, double x, double y, Paint tone, double lit) {
    shimmer(x,y,42,11,{0,0,0},.86*lit);
    shimmer(x,y,30,7,{0,0,0},.6*lit);
    color(tone,lit);
    caption(label,x,y,6.1,60,.22);
}

// The fixtures and doors are part of the render. Hovering only wakes their
// indicators, on the lamp, the leaf and the edges of the opening.
void passage(bool hangar, double lit) {
    if (!lit) return;
    struct Door { Point lamp, leaf, label; double w,h; Point edge[4]; };
    constexpr Door alphaDoors[]={
        {{152,182},{172,226},{152,277},36,48,{{146,187},{172,185},{197,252},{158,252}}},
        {{445,199},{446,238},{447,279},34,44,{{425,205.6},{459.2,205},{469,267.8},{424.5,271}}},
    };
    constexpr Door solDoors[]={
        {{83,179},{84,198},{84,230},33,36,{{71,186},{97,186},{94,208},{74,208}}},
        {{227,113},{205,166},{205,190},72,42,{{149,134},{251,133},{258,146},{140,151}}},
    };
    constexpr Door galspanDoors[]={
        {{404,233},{403,264},{401,304},26,36,{{386,241},{421,241},{423,288},{384,288}}},
        {{236,206},{234,264},{235,326},72,58,{{195,221},{274,222},{297,293},{167,295}}},
    };
    constexpr Door boraDoors[]={
        {{21,210},{22,242},{44,280},26,30,{{4,219},{31,218},{38,261},{12,265}}},
        {{605,199},{599,232},{592,278},57,36,{{559,208},{640,205},{640,263},{556,254}}},
    };
    constexpr Door vegasDoors[]={
        {{162,324},{169,351},{165,390},38,31,{{131,326},{174,306},{204,370},{157,396}}},
        {{575,147},{562,181},{563,210},48,34,{{521,146},{612,154},{606,213},{512,209}}},
    };
    constexpr Door outpostDoors[]={
        {{507,147},{507,195},{506,241},35,49,{{481,146},{527,146},{527,245},{481,245}}},
        {{205,135},{193,195},{192,245},64,58,{{151,143},{228,143},{250,248},{132,248}}},
    };
    constexpr Door districtDoors[]={
        {{39,298},{33,342},{40,388},25,42,{{19,307},{56,307},{47,377},{10,377}}},
        {{470,269},{469,335},{468,392},89,51,{{395,295},{528,292},{545,373},{392,375}}},
    };
    constexpr Door dockDoors[]={
        {{620,260},{615,299},{611,342},33,38,{{604,268},{639,265},{639,333},{604,333}}},
        {{123,197},{106,249},{108,319},49,52,{{64,207},{135,209},{141,300},{63,300}}},
    };
    const bool sol=frame.room==deck::Europa;
    const Door* const doors[]={alphaDoors,solDoors,galspanDoors,boraDoors,
                                   vegasDoors,outpostDoors,districtDoors,dockDoors};
    static_assert(sizeof(doors)/sizeof(*doors)==sizeof(deck::layouts)/sizeof(*deck::layouts));
    const Door& d=doors[frame.room][hangar];
    const Paint lamp=hangar ? (sol ? coolLamp : theme().ink) : ember;
    const Paint label=frame.sevenControls() ? theme().hot :
                      hangar ? mix(coolLamp,phosphor,sol ? .1 : .5) : amberLamp;
    glPushAttrib(GL_COLOR_BUFFER_BIT);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    shimmer(d.leaf.x,d.leaf.y,d.w,d.h,lamp,.22*lit);
    shimmer(d.lamp.x,d.lamp.y,hangar && sol ? 46 : 21,hangar && sol ? 9 : 12,lamp,.62*lit);
    shimmer(d.lamp.x,d.lamp.y,hangar && sol ? 28 : 9,4,label,.8*lit);
    color(lamp,.17*lit);
    for (int i=0;i<(sol && hangar ? 1 : 4);++i)
        line(d.edge[i].x,d.edge[i].y,d.edge[(i+1)%4].x,d.edge[(i+1)%4].y,2.8);
    color(label,.5*lit);
    for (int i=0;i<(sol && hangar ? 1 : 4);++i)
        line(d.edge[i].x,d.edge[i].y,d.edge[(i+1)%4].x,d.edge[(i+1)%4].y,.55);
    glPopAttrib();
    tag(hangar ? "HANGAR" : "EXIT GAME",d.label.x,d.label.y,label,lit);
}

// Alpha projects its star chart above the console. The light only adds to the
// room, so the pillar, the lit steps and the bulkhead remain visible within it.
void hologram(double lit) {
    constexpr double x=293, y=216, r=47;
    const Paint ink=mix(phosphor,limeHot,lit), dim=mix(emerald,phosphor,lit);
    const double k=.62+.38*lit;
    glPushAttrib(GL_COLOR_BUFFER_BIT);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    glBegin(GL_TRIANGLES);
    color(dim,.2*k); glVertex2d(x,y+r+3);
    color(dim,0); glVertex2d(x-r*.86,y+6); glVertex2d(x+r*.86,y+6);
    glEnd();
    shimmer(x,y+r,46,6,dim,.36*k);
    // The shell is brightest where the sight line grazes it.
    glBegin(GL_TRIANGLE_STRIP);
    for (int i=0;i<=96;++i) {
        const double u=std::cos(i*3.75*degree), v=std::sin(i*3.75*degree);
        color(dim,.02*k); glVertex2d(x+.55*r*u,y+.57*r*v);
        color(dim,.17*k); glVertex2d(x+r*u,y+1.04*r*v);
    }
    glEnd();
    color(ink,.4*k);
    arc(x,y,r,1.04*r,0,360,1.5);
    color(ink,.72*k);
    arc(x,y,r,1.04*r,0,360,.5);
    arc(x+.6,y,r-3.4,1.03*(r-3.4),108,302,.42);
    // Parallels and meridians of a sphere seen slightly from above.
    for (int i=-2;i<=2;++i) {
        const double a=i*27*degree, w=r*std::cos(a), v=y+1.04*r*std::sin(a)*.97;
        color(ink,.5*k); arc(x,v,w,.09*w,0,180,.5);
        color(dim,.34*k); arc(x,v,w,.09*w,180,360,.4);
    }
    for (int i=0;i<3;++i) {
        color(i ? dim : ink,(i ? .5 : .62)*k);
        arc(x,y,r*std::sin((14+26*i)*degree),1.035*r,0,360,i ? .4 : .52);
    }
    // Charted systems: hatched worlds, ringed stations and their survey ticks.
    color(ink,.82*k);
    for (Point p : {Point{270,186},Point{269,227}}) {
        const double d=p.y<200 ? 5.8 : 4.5;
        for (int i=-3;i<=3;++i) {
            const double v=i*d/3.6, u=std::sqrt(d*d-v*v);
            tile(p.x-u,p.y+v-.42,2*u,.84);
        }
    }
    for (int i=0;i<3;++i) {
        constexpr Point at[]={{286,182},{318,203},{277,237}};
        constexpr double size[]={8.2,9.6,6.6};
        const auto p=at[i];
        const double d=size[i];
        color(ink,.8*k);
        arc(p.x,p.y,d,d,0,360,.55);
        arc(p.x,p.y,.56*d,.56*d,20,330,.4);
        line(p.x-1.45*d,p.y,p.x-.62*d,p.y,.42);
        line(p.x+.62*d,p.y,p.x+1.45*d,p.y,.42);
        color(ink,.95*k);
        disk(p.x,p.y,1.1,1.1);
    }
    color(ink,.58*k);
    line(286,190.2,277,230.6,.38);
    line(294,184.5,308.6,201,.38);
    line(283.4,235.4,310,208.5,.38);
    // Traffic markers follow an inclined orbit around the shell.
    glPushMatrix();
    glTranslated(x,y,0);
    glRotated(-19,0,0,1);
    color(dim,.42*k);
    arc(0,0,r+7,12.5,186,354,.4);
    color(ink,.78*k);
    arc(0,0,r+7,12.5,-6,186,.6);
    for (int i=0;i<25;++i) {
        const double a=(-6+8*i)*degree, u=std::cos(a), v=std::sin(a);
        line((r+7)*u,12.5*v,(r+(i%4 ? 8.6 : 10.4))*u,(i%4 ? 14 : 15.4)*v,.42);
    }
    for (int a : {24,71,133}) {
        const double u=(r+7)*std::cos(a*degree), v=12.5*std::sin(a*degree);
        shimmer(u,v,5,5,ink,.6*k);
        color(ink,k);
        facet({{u,v-1.9},{u+1.9,v},{u,v+1.9},{u-1.9,v}});
    }
    glPopMatrix();
    if (lit) shimmer(x,y,r+13,r+13,phosphor,.13*lit);
    glPopAttrib();
}

void dashes(double x1, double x2, double y, double length, double size) {
    for (double x=x1;x<x2;x+=1.7*length) tile(x,y-.5*size,std::fmin(length,x2-x),size);
}

// Overhead plans are faded slate blueprints. Only a survey bar and one marker
// move with the game's eight phases.
void blueprint(Region id, int phase) {
    const Pane* q=pane(id);
    if (!q) return;
    const bool pipes=id==deck::Link;
    glass(*q,pipes ? Paint{.058,.072,.118} : Paint{.13,.132,.225},slate,.13);
    {
        const Tilt view(*q);
        const double w=view.w*.5-2.5, h=view.h*.5-2.5;
        color(draft,.4);
        border(0,0,2*w,2*h,.32);
        if (id==deck::Station) {
            for (int i=0;i<4;++i) dashes(-w,w,-h+5+i*13.6,i%2 ? 5 : 2.2,.36);
            for (double u : {-42.,8.,31.,49.}) line(u,-h,u,h,u>0 ? .82 : .5);
            // Station plan, docking arms and longitudinal section.
            color(draft,.62);
            arc(-19,1,22,14.5,0,360,.52);
            arc(-19,1,17,10.6,0,360,.34);
            arc(-19,1,5,3.7,0,360,.6);
            for (int i=0;i<6;++i) {
                const double a=(i*60+16)*degree, u=std::cos(a), v=std::sin(a);
                line(-19+5*u,1+3.7*v,-19+17*u,1+10.6*v,.44);
                tile(-19+22*u-1.5,1+14.5*v-1,3,2);
            }
            line(3,1,27,1,.44);
            facet({{12,-5},{23,-3},{27,1},{23,5},{12,7}});
            for (int i=0;i<9;++i) {
                const double d=6.2-std::fabs(i-4.)*1.1;
                line(35+i*1.55,1-d,35+i*1.55,1+d,.58);
            }
            color(draft,.54);
            for (int i=0;i<7;++i) tile(53,-18+4.9*i,5+(i*5)%9,1.15);
            caption("ALPHA STATION",-40,20.5,3.7,36,.2);
            caption("SECTION A-01",13,-20.6,2.9,31,.2);
            color(draft,.28);
            tile(-w+(2*w-3)*phase/7.,-h,3,2*h);
            color(draftHot,.7);
            const double a=(45*phase-90)*degree;
            disk(-19+17*std::cos(a),1+10.6*std::sin(a),1.05,1.05);
        } else if (id==deck::Fuel) {
            for (int i=0;i<9;++i) dashes(-w,w,-h+3.3+i*(2*h-6)/8,i%3 ? 1.7 : 6,.24);
            for (double u : {-26.,-23.6,12.,20.6,22.5}) line(u,-h,u,h,.42);
            color(draft,.62);
            arc(-8,3,10,9,0,360,.5);
            arc(-8,3,6.6,5.9,0,360,.32);
            line(-20,3,5,3,.32);
            line(-8,-8,-8,14,.32);
            for (int i=0;i<8;++i) tile(14,-12.6+3.1*i,1.7+(i*7+phase)%5,1.05);
            caption("BERTH 02",-10,-13,2.9,23,.2);
            color(draftHot,.66);
            arc(-8,3,10,9,45*phase,45*phase+38,.95);
        } else {
            // Conduit plan with paired risers, valves and long service mains.
            color(draft,.74);
            for (double u : {-24.,-21.6,-16.,-13.6}) line(u,-h,u,h,.5);
            for (int i=0;i<15;++i) {
                const double v=-h+1.5+i*2.9;
                line(-24,v,-21.6,v+1.2,.36);
                line(-16,v,-13.6,v+1.2,.36);
            }
            line(14,-h,14,h,1.15);
            line(-w,-11,w,-11,.86);
            line(-w,8.6,w,8.6,.72);
            line(-w,15.2,w,15.2,.72);
            line(-w+.8,-h,-w+.8,h,1.3);
            for (Point p : {Point{-26.5,-14},Point{-5,-13.2},Point{2,13},Point{28,6.6}}) {
                color({.052,.064,.106});
                tile(p.x-1,p.y-1,6.6,6.6);
                color(draft,.86);
                border(p.x+2.3,p.y+2.3,5,5,.72);
                line(p.x,p.y+2.3,p.x+4.6,p.y+2.3,.4);
            }
            color(draftHot,.72);
            disk(-30+8.4*phase,-11,1.15,1.15);
            disk(28-8*phase,15.2,1.15,1.15);
        }
    }
    raster(*q,1.25,.2);
}

// Console repeaters carry dark green and amber traces between their real keys.
void telemetry(Region id, int phase, int steps) {
    const Pane* q=pane(id);
    if (!q) return;
    glass(*q,crtDark,emerald,.12);
    {
        const Tilt view(*q);
        const double w=view.w*.5-1.6, h=view.h*.5-1.6;
        const Paint trace=mix(crtDark,phosphor,.55), faint=mix(crtDark,emerald,.5);
        const double t=double(phase)/steps;
        if (frame.room!=deck::Europa && id==deck::Scope) {
            color(faint,.7);
            arc(0,0,9.6,9,0,360,.36);
            arc(0,0,5,4.7,0,360,.3);
            line(-w,0,w,0,.26); line(0,-h,0,h,.26);
            const double a=t*360*degree;
            glBegin(GL_TRIANGLE_FAN);
            color(trace,.42); glVertex2d(0,0);
            for (int i=0;i<=12;++i) {
                color(trace,.42*i/12);
                const double b=a-(12-i)*5*degree;
                glVertex2d(9.6*std::cos(b),9*std::sin(b));
            }
            glEnd();
            color(trace);
            line(0,0,9.6*std::cos(a),9*std::sin(a),.5);
            disk(5.4,-3,.8,.8); disk(-3.2,4.4,.65,.65);
            color(amberLamp,.75); disk(-6,-2.6,.8,.8);
        } else if (frame.room!=deck::Europa) {
            color(faint,.6);
            for (int i=-2;i<=2;++i) tile(-w,i*5.4-.12,2*w,.24);
            Point last{-w,0};
            color(trace);
            for (int i=1;i<=44;++i) {
                const double u=-w+2*w*i/44, a=i*.52+t*6.2832;
                const Point p{u,-3.2+std::sin(a)*std::cos(i*.17)*6.2};
                line(last.x,last.y,p.x,p.y,.52);
                last=p;
            }
            for (int i=0;i<12;++i) {
                const double v=1.2+((i*5+phase*3)%7)*.86;
                color(i%5==2 ? mix(crtDark,amberLamp,.7) : trace,.86);
                tile(-w+1+i*(2*w-2)/12,h-1-v,1.75,v);
            }
        } else if (id==deck::Signal) {
            // Two columns of clipped comm traffic, dim enough to stay secondary.
            for (int i=0;i<13;++i) {
                const double v=-h+1+i*(2*h-2)/13;
                color(i==(phase*2)%13 ? trace : faint,i%4==3 ? .4 : .85);
                tile(-w+.6,v,3+(i*7+3)%9,.86);
                tile(3,v,2+(i*5+phase)%6,.86);
            }
        } else if (id==deck::Scope) {
            const double v=-h+(2*h-3.4)*t;
            color(faint,.75);
            for (int i=0;i<8;++i) tile(-w,-h+1+i*3.5,2*w,.42);
            color(trace,.72);
            tile(-w,v,2*w,2.2);
            color(faint,.36);
            tile(-w,v-3.4,2*w,3.4);
        } else {
            color(faint,.85);
            arc(0,-3,4.2,4.2,0,360,.42);
            for (int i=0;i<3;++i) tile(-w+.7,4+i*1.9,3+(i*4+phase)%6,.62);
            color(trace,.85);
            arc(0,-3,4.2,4.2,360*t,360*t+80,.8);
        }
    }
    raster(*q,1.02,.26);
}

// Europa's key panels are modeled. A few caps glow through the paint.
void keys(Region id, int phase) {
    const bool pad=id==deck::Fuel;
    constexpr double left[]={350.5,427.5}, top[]={205.5,210}, wide[]={27,33}, high[]={33,44};
    const double x=left[!pad], y=top[!pad], w=wide[!pad], h=high[!pad];
    glPushAttrib(GL_COLOR_BUFFER_BIT);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    for (int i=0;i<4;++i) {
        const int j=(i*5+phase*(pad ? 7 : 5))%12, col=j%3, row=j/3;
        const double u=x+w*((pad ? .515 : .29)+(pad ? .175 : .2)*col);
        const double v=y+h*((pad ? .587 : .567)+(pad ? .105 : .11)*row);
        const Paint tone=i%2 ? amberLamp : phosphor;
        shimmer(u,v,4.2,3.4,tone,.4);
        color(tone,.3);
        tile(u-1.6,v-1,3.2,2);
    }
    glPopAttrib();
}

void overlay(Region id, int phase) {
    // The game drives both directions, including abandoned transitions.
    const double lit=phase/7.0;
    if (id<=deck::Board && lit>focusStrength) {
        focusStrength=lit;
        constexpr int rows[]={398,458,378,438,338,358,318};
        focusY=rows[id-deck::Hangar];
        ++stats().focused;
    }
    if (id==deck::Lamp) return;  // The header light is part of the Cycles render.
    Draw state;
    if (id==deck::Hangar || id==deck::Transit) passage(id==deck::Hangar,lit);
    else if (id==deck::Chart && frame.room==deck::Alpha) hologram(lit);
    else if (id==deck::Chart && frame.room==deck::Bora) {
        // The translucent shell, survey lines and worlds are in the plate.
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        shimmer(324,187,55,62,boraRoomPalette.ink,.17*lit);
        shimmer(324,249,51,14,boraRoomPalette.hot,.45*lit);
        shimmer(324,123,57,12,boraRoomPalette.ink,.31*lit);
    }
    else if (id==deck::Chart && (frame.room==deck::Vegas || frame.room==deck::GalSpanDispatch)) {
        // Both charts are modeled in the plate, including the projected orbits.
        const bool casino=frame.room==deck::Vegas;
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        shimmer(casino ? 536 : 228,casino ? 263 : 198,casino ? 43 : 66,casino ? 43 : 66,
                theme().ink,.32*lit);
    }
    else if (id<=deck::Board) terminal(id,lit);
    else {
        ++stats().animations;
        if (frame.room==deck::Europa && (id==deck::Fuel || id==deck::Link)) keys(id,phase);
        else if (frame.room==deck::Europa) telemetry(id,phase,7);
        else if (id==deck::Scope || id==deck::Signal) telemetry(id,phase,8);
        else blueprint(id,phase);
    }
}

// The menu rests on the room's own shadow. A soft, borderless veil covers part
// of the original 256 by 180 area. All rows, including the shortcut underlines,
// arrive afterward as individual glyphs.
void directory() {
    Draw state;
    const auto& tube=theme();
    glPushMatrix();
    glTranslated(frame.right ? 640 : 0,frame.top ? -300 : 0,0);
    if (frame.right) glScaled(-1,1,1);
    constexpr double across[]={0,60,120,176,232}, shade[]={1,.96,.8,.42,0};
    constexpr double down[]={300,322,392,452,480}, fall[]={0,.86,1,1,.9};
    for (int j=0;j<4;++j) {
        // Fade the veil toward the middle of the room.
        const double a=frame.top && !j ? .9 : fall[j], b=fall[j+1]*(frame.top && j==3 ? 0 : 1);
        glBegin(GL_TRIANGLE_STRIP);
        for (int i=0;i<5;++i) {
            color(tube.bed,.6*shade[i]*a); glVertex2d(across[i],down[j]);
            color(tube.bed,.6*shade[i]*b); glVertex2d(across[i],down[j+1]);
        }
        glEnd();
    }
    if (focusY) {
        glBegin(GL_TRIANGLE_STRIP);
        for (int i=0;i<5;++i) {
            color(tube.glow,.3*focusStrength*shade[i]);
            glVertex2d(across[i],focusY-8.5); glVertex2d(across[i],focusY+8.5);
        }
        glEnd();
        color(tube.hot,.9*focusStrength);
        tile(2.6,focusY-6,1.5,12);
    }
    glPopMatrix();
}

bool menu(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!frame.complete() || key.palette) return false;
    if (!legend && count==2 && key.format==2) {
        instruments::Rect b;
        if (!instruments::rectangle(v,b) || !frame.panel(key,b)) return false;
        directory();
        legend=true;
        ++stats().panels;
        return true;
    }
    if (!legend) return false;
    if (key.format==2 && key.width==128 && key.height==32) {
        const auto context=(frame.room==deck::GalSpan || frame.room==deck::GalSpanDispatch) ? lettering::SpanDeck :
                           (frame.room==deck::Bora || frame.room==deck::BoraDispatch) ? lettering::BoraDeck : lettering::Deck;
        const bool ok=lettering::draw(key,v,c,uv,count,frame.directory(),false,context);
        (ok ? stats().typeCells : stats().rejected)+=unsigned(count/2);
        return ok;
    }
    const bool hot=key.tag==0xf745085d9fee787bULL;
    if (pointer || key.format!=11 || key.width!=32 || key.height!=32 || count!=2 ||
        (!hot && key.tag!=0x89556260e1598118ULL)) return false;
    instruments::Panel p;
    if (!p.read(v,c) || p.box.width!=22 || p.box.height!=22) return false;
    arrow(p.box,hot);
    pointer=true;
    ++stats().cursors;
    return true;
}

// A replacement needs a fully validated panel. Framing only needs to know
// which terminal owns the margins. The top row has no variable padding.
enum class Evidence { None, Sheet, Return, Yard, Loadout, Stack, UnkeyedStack, Physical };
struct Margins {
    const terminal::Tube* tube=nullptr;
    double fade=0;
    Evidence source=Evidence::None;
    bool wall=false;

    bool repaint() const {
        return tube && !frame.active && !presentation::flight && source!=Evidence::Physical &&
               (!presentation::widePlate || source==Evidence::Yard || source==Evidence::Loadout ||
                source==Evidence::Stack || source==Evidence::UnkeyedStack);
    }

    template<unsigned N>
    bool sheet(uint64_t tag,const navigation::Sheet (&pages)[N],unsigned column=0) {
        for (const auto& page:pages) if (page.tags[column]==tag) {
            tube=&terminal::tube(page.theme);
            source=Evidence::Sheet;
            if (pages==terminal_screens::sheets) {
                const auto screen=terminal_screens::Screen((&page-pages)%terminal_screens::count);
                if (screen==terminal_screens::Screen::Shipyard) source=Evidence::Yard;
                if (screen==terminal_screens::Screen::Loadout) source=Evidence::Loadout;
            }
            return true;
        }
        return false;
    }
} margins;

bool flatBox(const TVertexStruct* v,instruments::Rect& b) {
    TVertexStruct pair[2];
    return instruments::stationPair(v,pair) && instruments::rectangle(pair,b,655);
}

bool returnKey(const instruments::Rect& b) {
    return b.top>=370 &&
           std::abs(b.height-29)<=1 &&
           (std::abs(b.left-500)<=1 || std::abs(b.left-514)<=1) &&
           (std::abs(b.width-140)<=1 || std::abs(b.right()-640)<=1);
}

// Europa's shipyard and configuration screens use a different NAV3 stack
// from the board and map. The last two rows are shared, even during hover.
bool fittingKey(const instruments::Rect& b) {
    return std::abs(b.left-498)<=1 && std::abs(b.width-140)<=1 && std::abs(b.height-29)<=1 &&
           (std::abs(b.top-356)<=1 || std::abs(b.top-392)<=1 || std::abs(b.top-428)<=1);
}

void paintMargins() {
    const auto& p=*margins.tube;
    terminal::wings(p.edge,mix(p.edge,p.field,.65),p.line,.36,margins.fade);
}

void reportMargins(bool paint) {
    // No survey required. Log transitions only, including unidentified
    // tiled pages, to distinguish a signature miss from a presentation gate.
    static Evidence last=Evidence::None;
    static unsigned reports=0;
    if (reports>=32 || (!margins.tube && !margins.wall) || (reports && last==margins.source)) return;
    ++reports;
    last=margins.source;
    const char* names[]={"unknown","sheet","return","yard","loadout","nav498","nav498-unkeyed","physical"};
    GLint draw=0;
    if (presentation::defaultFbo() || scene::api.bindFramebuffer) glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
    GlideMsg("Menu margins: %s paint=%d draw=%d target=%u widePlate=%d flight=%d fade=%.3f\n",
             names[unsigned(last)],int(paint),draw,presentation::defaultFbo(),
             int(presentation::widePlate),int(presentation::flight),margins.fade);
}
} // namespace

void observe(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,long count) {
    if (!presentation::remastered()) return;
    if (Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return;
    if (k.width==256 && k.height==256 && k.format==11) {
        instruments::Rect b;
        const bool second=!margins.tube && flatBox(v,b) && b.at(256,0,256,256);
        if (margins.sheet(k.tag,terminal_screens::sheets,second ? 1 : 0) ||
            margins.sheet(k.tag,contracts::sheets) || margins.sheet(k.tag,navigation::sheets)) {
            // Opaque Glide draws need not populate vertex alpha.
            const double alpha=OpenGL.Blend && OpenGL.SrcBlend==GL_SRC_ALPHA && c &&
                               c->aa>=0 && c->aa<=1 ? c->aa : 1;
            const double tone=c && c->ar>=0 ? std::fmin(1.,c->ar*255./240) : 1;
            margins.fade=1-alpha*tone;
            return;
        }
    }
    if (margins.source==Evidence::Physical || margins.tube || (k.tag && (k.width!=256 || (k.height!=32 && k.height!=256)))) return;
    // Known 256-square wall/directory uploads are single quads. Avoid
    // walking large batches of unrelated world triangles.
    if (k.height==256 && count!=2) return;
    for (long i=0;i+1<count;i+=2) {
        instruments::Rect b;
        if (!flatBox(v+i,b)) continue;
        // A room directory is never evidence for terminal glass.
        if (b.at(0,0,256,256)) {
            margins.wall=true;
            for (unsigned room=0;room<sizeof(deck::layouts)/sizeof(*deck::layouts);++room)
                if (deck::wallMatches(room,deck::Wall1,k,b)) margins.source=Evidence::Physical;
            return;
        } else if (b.at(384,0,256,180) && (margins.wall || k.tag==0xeffbd7744341d725ULL)) {
            margins.source=Evidence::Physical;
            return;
        } else if (fittingKey(b)) {
            margins.source=k.tag ? Evidence::Stack : Evidence::UnkeyedStack;
        } else if ((!k.tag || (k.height==32 && k.format==11)) && returnKey(b)) {
            margins.source=Evidence::Return;
        } else continue;
        margins.tube=&terminal::greenTube;
        for (auto theme:{navigation::Green,navigation::Amber,navigation::Violet})
            if (navigation::buttonFace(k,false,theme)) margins.tube=&terminal::tube(theme);
        return;
    }
}

// GNAVBTN7 and GNAVBTN3 end at the original screen edge. Their
// labels arrive later on separate type pages. Keep retail input untouched.
static bool hangarButton(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
                         const TTextureStruct* uv,long count) {
    if (key.format==2 && key.height==16)
        return lettering::draw(key,v,c,uv,count,{},false,lettering::Terminal);
    if (count!=2 || key.format!=11 || key.palette || key.width!=256 ||
        (key.height!=32 && key.height!=128)) return false;
    const bool left=key.tag==0xede7ad582c42d171ULL || key.tag==0xc153d2391fff4fa9ULL;
    if (!left && key.tag!=0x8cb709b739d48411ULL && key.tag!=0x2f318a33cf75f4c1ULL) return false;
    instruments::Panel panel;
    if (!panel.read(v,c,c->aa,654) || !panel.box.at(left ? 0 : 514,425,140,29)) return false;
    const double x=left ? 70 : 570, y=439.5;
    const bool hot=c->aa>.65f || c->ar>.96f;
    const bool pressed=hot && (GetAsyncKeyState(VK_LBUTTON)&0x8000);
    const double fade=std::fmin(1.,c->aa*255./150.);
    Draw state;
    const auto pill=[&](double radius,Paint ink) {
        color(ink,fade);
        glBegin(GL_TRIANGLE_FAN);
        glVertex2d(x,y);
        for (int side:{1,-1}) for (int i=0;i<=40;++i) {
            const double angle=(i-20)*3.141592653589793/40;
            glVertex2d(x+side*(55.5+radius*std::cos(angle)),y+side*radius*std::sin(angle));
        }
        glVertex2d(x+55.5,y-radius);
        glEnd();
    };
    pill(14.5,hot ? Paint{.52,1,.54} : Paint{.14,.75,.32});
    pill(13.4,pressed ? Paint{.06,.22,.09} : hot ? Paint{.05,.34,.14} : Paint{.009,.09,.04});
    color(hot ? Paint{1,1,.8} : Paint{.77,1,.82},fade);
    caption(left ? "Configure Ship" : "Control Room",x,y+(pressed ? .65 : 0),10,118,.065);
    presentation::camera().buttons|=left ? 1u : 2u;
    return true;
}

// With blending disabled Glide need not populate alpha. Never modify the
// submitted colors, since the game still draws the first five tiles.
static const TColorStruct* wallColors(const TColorStruct* c,TColorStruct (&opaque)[2]) {
    if (OpenGL.Blend || !c) return c;
    for (int i=0;i<2;++i) {
        opaque[i]=c[i];
        opaque[i].aa=opaque[i].ba=opaque[i].ca=1;
    }
    return opaque;
}

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!presentation::remastered()) return false;
    if (!v || !c || !uv || count<2 || count%2 ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    TVertexStruct pair[2];
    if (count==2 && instruments::stationPair(v,pair)) v=pair;
    if (presentation::camera().hangar && !frame.active)
        return hangarButton(key,v,c,uv,count);
    if (frame.active && (key.format==2 || (key.width==32 && key.height==32)))
        return menu(key,v,c,uv,count);
    const unsigned minWidth=!frame.active || frame.room==deck::Alpha ? 64u : frame.sevenControls() ? 16u : 32u;
    if (key.format!=11 || key.palette || key.width<minWidth || count!=2 ||
        (OpenGL.Blend && OpenGL.DstBlend!=GL_ONE_MINUS_SRC_ALPHA)) return false;
    instruments::Panel panel;
    // Accept either retail white level on walls. Preserve fades and gradients.
    constexpr double full=240.0/255;
    const bool lamp=frame.active && frame.room==deck::Alpha && key.tag==deck::alpha[deck::Lamp].tag[0];
    TColorStruct opaque[2];
    if (!frame.active) c=wallColors(c,opaque);
    if (!panel.read(v,c,lamp ? 200.0/255 : 1) ||
        (!panel.signal.same(full,full,full) && (frame.active || !panel.signal.same(1,1,1)))) {
        frame.next=0;
        return false;
    }
    if (!frame.active) {
        if (!frame.background(key,panel.box)) return false;
        frame.active=backdrop(states[frame.room].image,frame.layout().slot);
        return frame.active;
    }
    int phase=-1;
    const Region id=frame.identify(key,panel.box,phase);
    if (id==deck::Count) {
        const int index=frame.light(key,panel.box,phase);
        if (index<0) return false;
        // Keep the modeled switches and reflect the game's animation timing.
        ++stats().animations;
        Draw state;
        glBlendFunc(GL_SRC_ALPHA,GL_ONE);
        const auto& b=panel.box;
        shimmer(b.left+.5*b.width,b.top+.5*b.height,.48*b.width,.48*b.height,
                theme().ink,.12*phase/(frame.layout().lights[index].phases-1));
        return true;
    }
    overlay(id,phase);
    return true;
}

// Chart tiles and clouds share the retail screen plane. Keep all other
// navigation batches on their original depth, blend and geometry checks.
bool chart(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
           const TTextureStruct* uv,long count,bool write) {
    if (!presentation::remastered()) return false;
    TVertexStruct pair[2];
    if (count==2 && key.format==11 && key.height>=128 && instruments::stationPair(v,pair)) {
        instruments::Rect box;
        if (instruments::rectangle(pair,box)) {
            if (OpenGL.Blend && navigation::cloud(key,box)>=0)
                return navigation::draw(key,pair,c,uv,count,true);
            for (const auto& sheet:navigation::sheets)
                for (auto tag:sheet.tags) if (key.tag==tag) {
                    TColorStruct opaque[2];
                    return navigation::draw(key,pair,wallColors(c,opaque),uv,count,true);
                }
        }
    }
    return OpenGL.Blend && navigation::draw(key,v,c,uv,count,write);
}

static void aspectIndicator(DWORD now) {
    using namespace presentation;
    if (!aspectNotice) return;
    const DWORD age=now-aspectStarted;
    if (age>=1500) { remasterNotice=aspectNotice=false; return; }
    const double opacity=age<1300 ? 1 : (1500-age)/200.;
    Draw state;
    glDisable(GL_SCISSOR_TEST);
    glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
    glViewport(offset(),0,active.safeWidth(),active.height);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    color(midnight,.94*opacity);
    const double width=remasterNotice ? 216 : 132;
    tile(320-width/2,16,width,23);
    color(ice,opacity);
    tile(320-width/2,16,width,.75);
    color(white,opacity);
    const char* label=remasterNotice
        ? (remastered() ? (active.height==2160 ? "REMASTER: ON (4K)" : "REMASTER: ON") : "REMASTER: OFF (1999 RETAIL)")
        : (active.wide ? "16:9 WIDESCREEN" : "4:3 CLASSIC");
    caption(label,320,27.5,8,width-16);
    glPopMatrix();
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
}

void present() {
    // Resolve physical scenes intact. Only flat terminals can repaint glass.
    const bool room=presentation::remastered() && presentation::roomSubmitted();
    const bool paint=!room && presentation::remastered() && margins.repaint();
    if (frame.active || paint || margins.source==Evidence::Physical) presentation::camera()={};
    reportMargins(paint);
    const bool clear=!room && presentation::active.wide && (!presentation::remastered() ||
        (!presentation::widePlate && !presentation::flight)) && !paint;
    if (paint || clear || presentation::aspectNotice) {
        // Resolve reads the presentation attachment, irrespective of the draw
        // target left by the last preview. Leave the read binding alone.
        auto bind=scene::api.bindFramebuffer;
        if (!bind) scene::entry(bind,"glBindFramebuffer");
        GLint previous=0;
        const GLuint target=presentation::defaultFbo();
        if (bind) glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&previous);
        const bool redirect=bind && GLuint(previous)!=target;
        if (redirect) bind(GL_DRAW_FRAMEBUFFER,target);
        glPushAttrib(GL_COLOR_BUFFER_BIT);
        glDrawBuffer(target ? GL_COLOR_ATTACHMENT0 : GL_BACK);
        if (paint) paintMargins();
        if (clear) {
            const auto safe=presentation::active.safe();
            glPushAttrib(GL_SCISSOR_BIT);
            glEnable(GL_SCISSOR_TEST);
            glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
            glClearColor(0,0,0,1);
            for (int x : {0,safe.x+safe.width}) {
                glScissor(x,0,safe.x,safe.height);
                glClear(GL_COLOR_BUFFER_BIT);
            }
            glPopAttrib();
        }
        aspectIndicator(GetTickCount());
        glPopAttrib();
        if (redirect) bind(GL_DRAW_FRAMEBUFFER,previous);
    }
    margins={};
    presentation::widePlate=false;
    if (frame.active) {
        auto& r=stats();
        if (frame.complete()) ++r.complete;
        if (++r.shown==1 || r.shown%240==0) {
            GlideMsg("Deck: %s=%u complete=%u focus=%u screens=%u mask=%08x\n",
                     frame.layout().name,r.shown,r.complete,r.focused,r.animations,frame.seen);
            GlideMsg("Concourse: panels=%u letters=%u retained=%u pointers=%u\n",
                     r.panels,r.typeCells,r.rejected,r.cursors);
        }
    }
    legend=pointer=false;
    focusY=0;
    focusStrength=0;
    frame={};
}

void release() {
    margins={};
    frame={};
    for (auto& state : states) {
        state.image.release();
        state.totals={};
    }
    legend=pointer=false;
    focusY=0;
    focusStrength=0;
}
} // namespace rooms
