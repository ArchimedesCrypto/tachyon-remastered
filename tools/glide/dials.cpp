// SPDX-License-Identifier: LGPL-2.1-or-later
// Original flight instruments in logical screen space. The application still owns all readings.
#include <algorithm>
#include <cmath>
#include <initializer_list>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "instruments.h"
#include "display.h"
#include "keychart.h"
#include "courier_dials.h"
#include "bora_dials.h"
#include "canopy.h"
#include "airframe.h"
#include "dials.h"
#include "lettering.h"

namespace dials {
namespace {
using namespace instruments;
using namespace display;
constexpr Paint ink{.012,.036,.061}, ice{.32,.97,.94}, amber{1,.65,.18};
constexpr Paint edge{.18,.51,.60}, cold{.5,.78,.85};

// Each cockpit keeps the instrument color of its maker: violet tubes in the
// Orion and green phosphor in the Mako. Readings bring their own live color.
struct Theme {
    Paint smoke;  // unlit glass, always translucent over the modeled console
    Paint haze;   // center of a scope
    Paint line;   // frames and scales
    Paint glow;   // brighter ends of a scale
    Paint sight;
};
constexpr Theme violet{{.010,.003,.022},{.075,.012,.135},{.33,.085,.66},{.58,.24,.98},{.80,.07,.82}};
constexpr Theme phosphor{{.002,.012,.004},{.008,.075,.020},{.045,.41,.105},{.10,.74,.18},{.09,1,.17}};
unsigned calls[GaugeCount] = {};
unsigned seen = 0, frames = 0;
Offset offset;
unsigned shifted=0;
keychart::Window help;
unsigned lists=0, cells=0, kept=0;
unsigned confirmations=0, exitCells=0, exitRetained=0;

struct Drawing {
    bool moved;
    explicit Drawing(bool fixed=false):moved(!fixed && offset.moved()) {
        // Captions save their own texture bindings and environment.
        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT |
                     GL_FOG_BIT | GL_LIGHTING_BIT | GL_TRANSFORM_BIT);
        if (moved) {
            glMatrixMode(GL_MODELVIEW);
            glPushMatrix();
            glTranslated(offset.x,offset.y,0);
        }
        glDisable(GL_TEXTURE_2D);
        glDisable(GL_FOG);
        glDisable(GL_LIGHTING);
        glDisable(GL_CULL_FACE);
        glDisable(GL_ALPHA_TEST);
        glDisable(GL_COLOR_SUM);
        glDisable(GL_DEPTH_TEST);
        glDepthMask(GL_FALSE);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        glShadeModel(GL_SMOOTH);
    }
    ~Drawing() {
        if (moved) glPopMatrix();
        glPopAttrib();
    }
};

// The key chart is fixed to the screen even when the console moves. Its
// rows, key assignments, shortcut text and paging still come from the game.
bool commands(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,long count) {
    if (!keychart::sheet(k) || (count!=12 && count!=18)) return false;
    Panel p[9];
    for (long i=0;i<count/2;++i)
        if (!p[i].read(v+2*i,c+2*i)) return false;
    const auto part=help.accept(p,count/2);
    if (part==keychart::Unknown) return false;
    Drawing state(true);
    if (part==keychart::ExitTab) {
        color({.018,.049,.077},.992);
        facet({{200,88},{200,75},{205,70},{300,70},{308,78},{308,88}});
        color(amber);
        tile(205,70,95,.7);
        line(200.5,75,205,70.5,1.1);
        tile(200,75,1,13);
        color(edge);
        line(300,70.3,307.8,78,.7);
        return true;
    }
    if (part==keychart::ExitBody) {
        color({.006,.019,.034},.966);
        facet({{200,88},{434,88},{440,94},{440,164},{434,170},{206,170},{200,164}});
        color(edge);
        tile(200,88,234,.7);
        line(434,88.35,439.65,94,.7);
        tile(439.3,94,.7,70);
        tile(200,89,.7,75);
        tile(206,169.3,228,.7);
        line(200.35,164,206,169.65,.7);
        line(434,169.65,439.65,164,.7);
        color(amber);
        tile(200,88,108,1.1);
        color(cold,.26);
        tile(210,139,220,.6);
        color({.035,.127,.163});
        facet({{296,147},{300,143},{344,143},{344,157},{340,161},{296,161}});
        color(ice);
        tile(296,148,1,13);
        tile(343,143,1,13);
        color(edge,.46);
        tile(210,151,78,.6);
        tile(352,151,78,.6);
        return true;
    }
    if (part==keychart::Tab) {
        color(ink,.98);
        facet({{120,43},{120,25},{125,20},{232,20},{243,31},{243,43}});
        color(edge);
        line(125,20,232,20,.65);
        color(ice);
        tile(120,26,1.6,17);
        line(120.6,25.6,125.5,20.7,1.6);
        return true;
    }
    color({.008,.024,.043},.925);
    facet({{120,43},{525,43},{530,48},{530,441},{524,447},{125,447},{120,442}});
    color({.048,.132,.183});
    facet({{120,43},{525,43},{530,48},{530,64},{120,64}});
    color(edge);
    tile(120,43,405,.5);
    tile(120,63.5,410,.5);
    color(ice);
    tile(120,43,123,.82);
    tile(120,43,1.6,21);
    for (int row=0;row<30;++row) {
        const double y=65.5+row*12;
        if (row%2==0) {
            color({.123,.255,.322},.24);
            tile(121,y,408,12);
        }
        color(row%5==0 ? edge : cold,row%5==0 ? .85 : .19);
        tile(122.5,y+5.35,row%5==0 ? 2.9 : 1.65,1.1);
    }
    color({.025,.068,.106},.95);
    facet({{120,426},{530,426},{530,441},{524,447},{125,447},{120,442}});
    color(edge,.89);
    tile(120,426,410,.6);
    tile(120,64,.55,378);
    tile(529.45,64,.55,377);
    tile(125,446.45,399,.55);
    color(amber);
    line(120.35,441.8,125,446.45,.9);
    line(524,446.45,529.65,440.8,.9);
    return true;
}

// Rounded frames and pills. The fill and rim share one path.
void rounded(double x,double y,double w,double h,double r,Paint fill,double opacity) {
    color(fill,opacity);
    glBegin(GL_TRIANGLE_FAN);
    glVertex2d(x+.5*w,y+.5*h);
    for (int i=0;i<=32;++i) {
        const int corner=(i%32)/8;
        const double a=(180+90*corner+(i%8)*90./7)*degree;
        glVertex2d((corner==1 || corner==2 ? x+w-r : x+r)+r*std::cos(a),
                   (corner>1 ? y+h-r : y+r)+r*std::sin(a));
    }
    glEnd();
}

void rim(double x,double y,double w,double h,double r,Paint p,double opacity=1,double size=.7) {
    color(p,opacity);
    arc(x+r,y+r,r,r,180,270,size);
    arc(x+w-r,y+r,r,r,270,360,size);
    arc(x+w-r,y+h-r,r,r,0,90,size);
    arc(x+r,y+h-r,r,r,90,180,size);
    line(x+r,y,x+w-r,y,size);
    line(x+r,y+h,x+w-r,y+h,size);
    line(x,y+r,x,y+h-r,size);
    line(x+w,y+r,x+w,y+h-r,size);
}

void sight(const Rect& b) {
    const double x = b.left + .5*b.width, y = b.top + .5*b.height;
    for (int pass = 0; pass < 2; ++pass) {
        const double halo = pass ? 0 : 1.1;
        color(pass ? violet.sight : violet.smoke, pass ? 1 : .8);
        arc(x,y,15,15,0,360,.78+halo);
        for (int s : {-1,1}) {
            line(x+9*s,y,x+18.4*s,y,.95+halo);
            line(x,y+9*s,x,y+18.4*s,.95+halo);
            line(x+5.6*s,y+11.2,x+10*s,y+15,.85+halo);
        }
    }
}

double linear(double channel) { return channel > .5 ? 1 : 2*channel; }

// Preserve independent hull, forward and aft colors. Never infer health from the
// last update or substitute a default value when the game changes an indicator.
Paint signal(Paint source) {
    const double r = linear(source.r), g = linear(source.g), b = linear(source.b);
    return {.98*r+.05*g+.01*b, .02*r+.96*g+.08*b, .02*r+.09*g+.98*b};
}

// Retail supplies the hull, fore and aft channels independently, including
// fades. Preserve RGB ratios through shading and the later full-screen gain.
bool instrument(Panel& panel,const TVertexStruct* v,const TColorStruct* c,bool health) {
    return panel.read(v,c,health ? c->aa : 1);
}

struct Vertex { double x,y,z; };
struct Face {
    Point a,b,c;
    double depth,light;
};

// A fixed three-quarter view keeps the bow legible while maneuvering.
// Each convex section has a raised keel and deep side walls. Cull after
// perspective division so even the narrow wingtip faces turn correctly.
struct Hologram {
    double x,y,scale;
    // Three triangles per outline edge, at most 60 edges across both halves.
    Face faces[192];
    int count=0;

    Vertex view(Point p,double h) const {
        const double u=p.x, v=(p.y-20)*1.17;
        const double aft=.96*v-.28*u;
        return {.96*u+.28*v,.64*aft-.768375*h,.768375*aft+.64*h};
    }
    Point project(Vertex v) const {
        const double zoom=scale/(1-v.z/110);
        return {x+zoom*v.x,y+zoom*v.y};
    }
    void triangle(Vertex a,Vertex b,Vertex c) {
        const Point p=project(a),q=project(b),r=project(c);
        if ((q.x-p.x)*(r.y-p.y)-(q.y-p.y)*(r.x-p.x)<=0) return;
        const Vertex u{b.x-a.x,b.y-a.y,b.z-a.z},v{c.x-a.x,c.y-a.y,c.z-a.z};
        const double nx=u.y*v.z-u.z*v.y, ny=u.z*v.x-u.x*v.z, nz=u.x*v.y-u.y*v.x;
        const double sun=(-.53*nx-.65*ny+.54*nz)/std::sqrt(nx*nx+ny*ny+nz*nz);
        if (count==192) return;
        faces[count++]={p,q,r,a.z+b.z+c.z,.22+.77*std::fmax(0.,sun)};
    }
    void section(std::initializer_list<Point> outline,int side,double height) {
        Point center{};
        for (auto p: outline) {
            center.x+=p.x/outline.size();
            center.y+=p.y/outline.size();
        }
        center.x*=side;
        const Vertex ridge=view(center,height);
        Point a=*(outline.end()-1);
        a.x*=side;
        for (auto p: outline) {
            Point b{side*p.x,p.y};
            const bool clockwise=(a.x-center.x)*(b.y-center.y)>(a.y-center.y)*(b.x-center.x);
            const Point l=clockwise ? a : b, r=clockwise ? b : a;
            const Vertex top=view(l,0), tip=view(r,0), bottom=view(l,-3), end=view(r,-3);
            triangle(top,tip,ridge);
            triangle(tip,top,bottom);
            triangle(tip,bottom,end);
            a=b;
        }
    }
    void draw(const Panel& panel) {
        std::sort(faces,faces+count,[](const Face& a,const Face& b){return a.depth<b.depth;});
        const Paint tone=panel.signal;
        for (int i=0;i<count;++i) {
            const auto& f=faces[i];
            glColor4d(tone.r*f.light,tone.g*f.light,tone.b*f.light,.94*panel.alpha);
            facet({f.a,f.b,f.c});
            glColor4d(tone.r,tone.g,tone.b,panel.alpha);
            line(f.a.x,f.a.y,f.b.x,f.b.y,.36);
        }
    }
};

void hull(Hologram& mesh,HullIcon icon,bool mako) {
    if (mako) {
        for (int side : {-1,1}) {
            mesh.section({{4,14},{24,15},{22,24},{15,33},{12,33},{5,23}},side,3);
            mesh.section({{5,9},{10,12},{12,24},{7,29},{4,18}},side,5);
        }
        mesh.section({{-1,0},{1,0},{1,8},{-1,8}},1,2);
        mesh.section({{-3,4},{3,4},{7,17},{8,33},{4,39},{-4,39},{-8,33},{-7,17}},1,9);
        return;
    }
    if (icon==Orion) {
        // Single port scythe and the opposing straight outrigger.
        mesh.section({{4,15},{24,15},{24,23},{4,30}},1,3);
        mesh.section({{24,6},{27,15},{27,25},{24,34},{22,26},{22,16}},1,4);
        mesh.section({{-4,15},{-17,15},{-24,21},{-22,29},{-4,30}},1,4);
        mesh.section({{-24,21},{-24,12},{-18,6},{-13,8},{-17,16}},1,3);
        mesh.section({{-18,6},{-6,0},{-5,4},{-13,9}},1,2);
        mesh.section({{-1,4},{1,4},{6,18},{5,32},{3,37},{-3,37},{-5,32},{-6,18}},1,8);
        return;
    }
    for (int side : {-1,1}) {
        auto panel=[&](std::initializer_list<Point> points) {
            mesh.section(points,side,points.begin()->x==0 ? 7 : 3.5);
        };
        switch (icon) {
        case Poseidon:
            panel({{0,0},{7,10},{14,13},{14,26},{7,32},{0,36}});
            panel({{6,12},{29,18},{29,25},{9,28}});
            panel({{26,20},{28,4},{30,22},{28,33},{26,29}});
            panel({{0,30},{3,32},{0,40}});
            break;
        case Pegasus:
            panel({{0,12},{7,18},{4,30},{0,39}});
            panel({{0,21},{20,17},{23,26},{0,31}});
            panel({{16,15},{20,1},{24,4},{30,18},{26,27},{17,27}});
            panel({{19,24},{23,25},{20,36}});
            break;
        case Phoenix:
            panel({{0,0},{8,5},{10,17},{4,24},{0,33}});
            panel({{5,8},{16,11},{28,18},{30,26},{19,20},{5,20}});
            panel({{13,8},{16,5},{17,19},{15,40}});
            panel({{5,7},{10,2},{12,4},{10,13}});
            break;
        case Archangel:
            panel({{0,4},{7,11},{7,27},{0,38}});
            panel({{4,20},{25,18},{26,28},{5,27}});
            panel({{21,21},{25,0},{28,18},{30,23},{24,34},{17,39}});
            break;
        case Cutlass:
            panel({{0,0},{10,10},{10,23},{0,26}});
            panel({{5,7},{30,12},{29,16},{6,16}});
            panel({{25,13},{30,13},{28,21}});
            panel({{2,19},{10,19},{6,40},{3,40}});
            break;
        case Battleaxe:
            panel({{0,0},{10,4},{16,13},{6,16},{0,40}});
            panel({{0,12},{6,14},{0,40}});
            panel({{6,5},{27,9},{26,16},{4,15}});
            panel({{24,9},{27,3},{29,11},{26,30}});
            break;
        case Mace:
            panel({{0,0},{6,0},{19,6},{19,20},{9,24},{0,24}});
            panel({{13,5},{24,7},{30,12},{12,13}});
            panel({{16,9},{21,11},{19,23},{17,17}});
            panel({{0,20},{8,22},{10,28},{0,32}});
            panel({{0,28},{3,30},{1,40},{0,40}});
            panel({{4,26},{9,27},{6,36}});
            break;
        case Claymore:
            panel({{0,1},{12,0},{18,29},{0,29}});
            panel({{7,9},{23,6},{30,9},{30,15},{7,16}});
            panel({{8,24},{18,25},{15,40},{9,38}});
            panel({{0,27},{5,28},{0,40}});
            break;
        case Warhammer:
            panel({{0,1},{9,3},{13,10},{10,21},{0,25}});
            panel({{6,11},{18,8},{30,11},{29,13},{8,14}});
            panel({{16,10},{20,0},{23,3},{26,11}});
            panel({{5,17},{26,16},{19,21},{4,22}});
            panel({{1,21},{7,21},{3,40}});
            break;
        default: return;
        }
    }
}

// Project a swept band on an ellipsoid. The two side quadrants on each
// half share that half's live value. There are no separate side readings.
void shell(const Panel& panel,double x,double y,double rx,double ry,int direction) {
    const auto point=[&](double angle,double latitude) {
        // Taper both halves into the equator at the lateral seams.
        latitude*=std::sin(angle);
        const double u=std::cos(angle)*std::cos(latitude);
        const double v=direction*std::sin(angle)*std::cos(latitude);
        const double h=std::sin(latitude), zoom=1/(1-.09*v-.06*h);
        return Point{x+rx*u*zoom,y+ry*((.86*v-.53*h)*zoom-.08)};
    };
    const auto tint=[&](double strength) {
        glColor4d(panel.signal.r,panel.signal.g,panel.signal.b,panel.alpha*strength);
    };
    for (int sector=0;sector<6;++sector) {
        const auto sample=[&](int i,double latitude) {
            return point((sector*30+1.5+2.25*i)*degree,direction*latitude);
        };
        glBegin(GL_TRIANGLE_STRIP);
        for (int i=0;i<=12;++i) {
            auto a=sample(i,-.54),b=sample(i,.43);
            tint(.52); glVertex2d(a.x,a.y);
            tint(.025); glVertex2d(b.x,b.y);
        }
        glEnd();
        for (double latitude : {-.54,-.39,.43}) {
            tint(latitude==-.54 ? 1 : .52);
            Point a=sample(0,latitude);
            for (int i=1;i<=12;++i) {
                Point b=sample(i,latitude);
                line(a.x,a.y,b.x,b.y,latitude==-.54 ? .96 : .29);
                a=b;
            }
        }
        tint(.36);
        Point a=sample(0,-.54);
        for (int i=1;i<=10;++i) {
            Point b=sample(0,-.54+.097*i);
            line(a.x,a.y,b.x,b.y,.25);
            a=b;
        }
    }
}

void hologram(const Panel* p,HullIcon icon,double x,double y,double rx,double ry,bool mako=false) {
    shell(p[1],x,y,rx,ry,-1);
    Hologram mesh{x,y-1,rx/49,{}};
    hull(mesh,icon,mako);
    mesh.draw(p[0]);
    // Inset the flight deck into the raised spine, ahead of the wing roots.
    const double bow=icon==Pegasus ? 16 : icon==Archangel || mako ? 10 : 7;
    const Point tip=mesh.project(mesh.view({0,bow},3));
    const Point l=mesh.project(mesh.view({-2.4,bow+6},5));
    const Point r=mesh.project(mesh.view({2.4,bow+6},5));
    const Point base=mesh.project(mesh.view({0,bow+10},6));
    const auto& tone=p[0].signal;
    glColor4d(.08*tone.r,.08*tone.g,.08*tone.b,.9*p[0].alpha);
    facet({tip,l,base,r});
    glColor4d(tone.r,tone.g,tone.b,p[0].alpha);
    line(tip.x,tip.y,l.x,l.y,.35);
    line(l.x,l.y,base.x,base.y,.35);
    line(base.x,base.y,r.x,r.y,.35);
    line(r.x,r.y,tip.x,tip.y,.35);
    shell(p[2],x,y,rx,ry,1);
}

void radar(const Theme& hue,double opacity,double x,double y,double rx,double ry) {
    // The radar contacts still come from the game. Only paint beneath them.
    glBegin(GL_TRIANGLE_FAN);
    color(hue.haze,opacity);
    glVertex2d(x,y);
    color(hue.smoke,opacity);
    for (int i = 0; i <= 120; ++i) {
        const double a = i*3*degree;
        glVertex2d(x+rx*std::cos(a),y+ry*std::sin(a));
    }
    glEnd();
    for (int i = 0; i < 8; ++i) {
        // Bearings run between the two range rings and leave the center clear.
        const double a = 45*i*degree, u = std::cos(a), v = std::sin(a);
        color(hue.line,i%2 ? .95 : .55);
        line(x+rx*u*.5,y+ry*v*.5,x+rx*u,y+ry*v,i%2 ? .7 : .5);
    }
    color(hue.line,.3);
    arc(x,y,rx,ry,0,360,2.1);
    color(hue.line);
    arc(x,y,rx,ry,0,360,.85);
    color(hue.line,.85);
    arc(x,y,rx*.5,ry*.5,0,360,.6);
    color(hue.glow);
    for (int s : {-1,1}) {
        line(x+2.2*s,y-2.1,x+2.2*s,y+2.1,.55);
        for (int k : {-1,1}) line(x+2.2*s,y+2.1*k,x+1.1*s,y+2.1*k,.55);
    }
}

constexpr Theme orangeGlass{{.023,.011,.004},{.145,.059,.009},
                            {170./255,95./255,0},{1,.635,.09},{1,.52,.04}};
bool boraActive=false;

void boraPanel(double x,double y,double w,double h,double r) {
    rounded(x,y,w,h,r,orangeGlass.smoke,.58);
    rim(x,y,w,h,r,orangeGlass.line,.96,.85);
    color(orangeGlass.glow);
    line(x+r,y,x+r+w*.18,y,1.05);
}

void boraShield(const Panel* p,HullIcon icon) {
    hologram(p,icon,576,403,46,30);
}

void boraGauge(Gauge g,const Panel* p,long n,const Profile* ship) {
    const auto& hue=orangeGlass;
    switch (g) {
    case Backing: radar(hue,.86,319,418,59.5,40.5); break;
    case Port:
        boraPanel(4,338,102,135,9);
        boraPanel(111,370,121,86,11);
        color(hue.line);
        line(116,414,227,414,.65);
        line(10,446,100,446,.65);
        color(hue.glow);
        lettering::caption("TARGET",55,354,5.5,48);
        break;
    case Starboard:
        boraPanel(405,367,111,72,9);
        color(hue.glow);
        lettering::caption("POWER",460,361,5.5,46);
        for (int i=0;i<4;++i) {
            color(hue.line);
            tile(410,378+16*i,6,.7);
        }
        break;
    case Rims: boraPanel(405,455,215,18,6); break;
    case Fields:
        for (long i=0;i<n;++i) {
            const auto& b=p[i].box;
            const double r=b.height>10 ? 4 : 1;
            rounded(b.left,b.top,b.width,b.height,r,hue.smoke,i==13 ? .42 : .68);
            rim(b.left,b.top,b.width,b.height,r,hue.line,.67,.53);
        }
        break;
    case Shields: boraShield(p,ship->icon); break;
    case Sight:
        for (int pass=0;pass<2;++pass) {
            color(pass ? hue.sight : hue.smoke);
            double w=pass ? .85 : 2;
            for (int j=0;j<4;++j) arc(319.5,240,15,15,12+j*90,78+j*90,w);
            for (int s : {-1,1}) {
                line(319.5+8*s,240,319.5+22*s,240,w);
                line(319.5,240+9*s,319.5,240+18*s,w);
            }
        }
        break;
    case Meters:
        for (long i=0;i<n;++i) {
            const auto& b=p[i].box;
            const auto tone=signal(p[i].signal);
            if (b.width==19 && (b.left==239 || b.left==381)) {
                color(tone,.22);
                tile(b.left+3,b.top,13,b.height);
                color(tone);
                for (int y=b.top;y<b.bottom();y+=4)
                    tile(b.left+4,y,11,std::fmin(2.8,b.bottom()-y));
                continue;
            }
            color(tone);
            tile(b.left,b.top,b.width,b.height);
            color(hue.smoke,.68);
            if (b.height==7 || b.height==9)
                for (int x=b.left+5;x<b.right();x+=5) tile(x,b.top,.55,b.height);
        }
        break;
    default: break;
    }
}

bool boraDraw(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,long count) {
    if (count>28 || !bora::supported(key)) return false;
    Panel p[14];
    const auto* ship=profile(key);
    const long n=count/2;
    for (long i=0;i<n;++i) if (!instrument(p[i],v+2*i,c+2*i,ship!=nullptr)) return false;
    const Gauge g=bora::identify(key,p,n,offset,boraActive);
    if (!g || (g!=Meters && (seen&(1u<<g)))) return false;
    Drawing state;
    boraGauge(g,p,n,ship);
    boraActive=true;
    if (g==Backing && offset.moved()) ++shifted;
    seen|=1u<<g;
    ++calls[g];
    return true;
}

void shields(const Panel* p,HullIcon icon) {
    hologram(p,icon,463.5,430,38.5,22.5);
}

void cut(double x, double y, double w, double h, double trim) {
    facet({{x+trim,y},{x+w-trim,y},{x+w,y+trim},{x+w,y+h-trim},{x+w-trim,y+h},
           {x+trim,y+h},{x,y+h-trim},{x,y+trim}});
}

void housing(bool left) {
    const Theme& hue=violet;
    if (left) {
        rounded(3.6,348.5,91,117,8,hue.smoke,.42);
        rim(3.6,348.5,91,117,8,hue.line,.9);
        rounded(97,382,123.5,84,5,hue.smoke,.42);
        rim(97,382,123.5,84,5,hue.line,.9);
        rounded(104.5,361,120,15,4,hue.smoke,.62);
        rim(104.5,361,120,15,4,hue.line,.9);
        color(hue.line,.5);
        tile(10,448,78,.47);
        tile(103,424.6,111,.4);
        // The warnings sit in an arch between the two charge ladders.
        rounded(225.4,338.4,191.6,39,11,hue.smoke,.46);
        color(hue.line,.9);
        arc(236.4,349.4,11,11,180,270,.8);
        arc(406,349.4,11,11,270,360,.8);
        line(236.4,338.4,406,338.4,.8);
        line(225.4,349.4,225.4,362,.8);
        line(417,349.4,417,363,.8);
    } else {
        rounded(419,361,120,15,4,hue.smoke,.62);
        rim(419,361,120,15,4,hue.line,.9);
        rounded(420,382,215.6,84,8,hue.smoke,.42);
        rim(420,382,215.6,84,8,hue.line,.9);
        color(hue.line,.42);
        tile(507.7,389,.5,69);
    }
}

// Curved charge ladders have straight, game-controlled fill heights. Preserve
// the exact top and bottom of every clip, including the last partial segment.
double spine(bool left, double y) {
    const double f = (y-(left ? 363 : 364))/60;
    return left ? 230.5 + 14*f*f : 413.5 - 14*f*f;
}

void ribbon(bool left, double start, double end, double width, double aside=0) {
    const int steps = int(std::ceil((end-start)/2));
    if (steps < 1) return;
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= steps; ++i) {
        const double y = start+(end-start)*i/steps;
        const double x = spine(left,y)+aside;
        glVertex2d(x-width*.5,y);
        glVertex2d(x+width*.5,y);
    }
    glEnd();
}

void fittings() {
    const Theme& hue=violet;
    color(hue.line,.8);
    tile(3.3,313,.68,35);
    for (int i = 0; i < 5; ++i) tile(4,313+i*7,i ? 1.8 : 4,.55);
    for (bool left : {true,false}) {
        const int x = left ? 183 : 419, y = left ? 363 : 364;
        rounded(x,362,41,13,3,hue.haze,.55);
        color(hue.line,.8);
        tile(left ? x : x+40.4,364,.6,9);
        color(hue.smoke,.8);
        ribbon(left,y-1,y+61,9.2);
        color(hue.line,.9);
        for (int s : {-1,1}) ribbon(left,y-1,y+61,.7,4.6*s);
        for (int i = 0; i < 5; ++i) {
            const double h = y+i*15;
            color(hue.glow,.75);
            tile(spine(left,h)+(left ? -6.6 : 4.8),h,1.8,.6);
        }
    }
}

void labels(const Panel* panels) {
    const Theme& hue=violet;
    for (int i = 0; i < 10; ++i) {
        const Rect& b = panels[i].box;
        if (i < 4) {
            color(hue.smoke,.8);
            tile(b.left,b.top,b.width,b.height);
            rim(b.left,b.top,b.width,b.height,1,hue.line,.75,.5);
        } else if (i < 6) {
            rounded(b.left,b.top,b.width,14.4,2,hue.smoke,.55);
            rim(b.left,b.top,b.width,14.4,2,hue.line,.55,.5);
            color(hue.smoke,.8);
            tile(b.left+1,b.top+16,b.width-2,8);
            rim(b.left,b.top+15.6,b.width,9,1,hue.line,.6,.5);
        } else if (i < 8) {
            // One pill holds the pair of warnings on each row.
            const double wide=panels[i+2].box.right()-b.left;
            rounded(b.left,b.top,wide,b.height,6,hue.smoke,.62);
            rim(b.left,b.top,wide,b.height,6,hue.line,.85,.6);
            color(hue.line,.7);
            tile(b.right()+.3,b.top,.5,b.height);
        }
    }
}

void targetPane() {
    rounded(5,355,89,91,4,violet.smoke,.86);
    for (double x : {7.,92.}) for (double y : {369.,444.}) {
        color(violet.line,.95);
        tile(x < 50 ? x : x-5,y,5,.7);
        tile(x,y < 400 ? y : y-5,.7,5);
    }
}

void reading(const Panel& p) {
    const Rect& b = p.box;
    const int slot = meter(b);
    const Paint tone = signal(p.signal);
    if (slot < 2) {
        const bool left = slot == 1;
        color(tone,.4);
        ribbon(left,b.top,b.bottom(),5.6);
        for (int i = 0; i < 20; ++i) {
            const double end = b.bottom()-3*i;
            if (end <= b.top) break;
            color(tone);
            ribbon(left,end-2.43 < b.top ? b.top : end-2.43,end,4.25);
        }
    } else {
        color(tone,.32);
        tile(b.left,b.top,b.width,b.height);
        color(tone,.94);
        tile(b.left,b.top+.8,b.width,b.height-1.6);
        for (int k = -8; k <= 8; ++k) {
            const double x = 577+6.125*k;
            if (x <= b.left || x >= b.right()) continue;
            color(violet.smoke,.84);
            tile(x-.31,b.top,.62,b.height);
        }
    }
}

// Sable uses a taller, right-hand tracking screen and a single-drive silhouette.
// Its glass sits beneath the live target, weapon names and warning text.
void sableInserts(const Panel* panels) {
    const Theme& hue=phosphor;
    rounded(537,346,96,120,8,hue.smoke,.9);
    rim(537,346,96,120,8,hue.line,.35,2.4);
    rim(537,346,96,120,8,hue.line,1,1.1);
    for (double x : {541.,629.}) for (double y : {364.,447.}) {
        color(hue.line,.8);
        tile(x<585 ? x : x-6,y,6,.6);
        tile(x,y<400 ? y : y-6,.6,6);
    }
    for (int i=1;i<=12;++i) {
        const Rect& b=panels[i].box;
        if (i<3) {
            rounded(b.left,b.top,b.width,b.height,2.5,hue.smoke,.74);
            rim(b.left,b.top,b.width,b.height,2.5,hue.line,.85,.6);
        } else if (i<7) {
            color(hue.smoke,.7);
            tile(b.left,b.top,b.width,b.height);
            color(hue.line,.85);
            tile(b.left,b.top,b.width,.5);
            for (int j=0;j<=10;++j)
                tile(b.left+j*10.25,b.top,.5,j%5 ? 1.9 : 3.6);
        } else if (i<9) {
            rounded(b.left,b.top,b.width,13,2,hue.smoke,.66);
            rim(b.left,b.top,b.width,13,2,hue.line,.8,.55);
            color(hue.smoke,.74);
            tile(b.left,b.top+15,b.width,b.height-15);
            rim(b.left,b.top+15,b.width,b.height-15,1.2,hue.line,.7,.5);
            color(hue.line,.7);
            for (int j=1;j<6;++j) tile(b.left+j*20,b.top+15,.45,3);
        } else {
            rounded(b.left,b.top,b.width,b.height,3.5,hue.smoke,.68);
            rim(b.left,b.top,b.width,b.height,3.5,hue.line,.85,.6);
        }
    }
}

void sableLegend() {
    const Theme& hue=phosphor;
    // Smoked glass keeps the captions clear of the plated coaming.
    rounded(18,350,116,95,6,hue.smoke,.46);
    for (int i=0;i<2;++i) rounded(388,(i ? 405.5 : 340),130,i ? 45 : 52,5,hue.smoke,.42);
    // Empty housings of the two curved gauges around the scope.
    color(hue.line,.9);
    for (int k=0;k<2;++k) {
        const double shift=9.4*k;
        for (int i=0;i<12;++i) {
            const double a=i*7.5*degree, b=(i+1)*7.5*degree;
            line(197.8-50.4*std::cos(a),366.8+shift-25.5*std::sin(a),
                 197.8-50.4*std::cos(b),366.8+shift-25.5*std::sin(b),.6);
        }
        line(197.8,341.3+shift,234.5,341.3+shift,.6);
        for (int i=0;i<16;++i) {
            auto y=[](double x) { const double t=x>212 ? (x-212)/64 : 0; return 462-22.5*t*t; };
            const double x=188+5.5*i, edge=k ? 1.1 : -8.1;
            line(x,y(x)+edge,x+5.5,y(x+5.5)+edge,.6);
        }
    }
    line(147.4,366.8,147.4,376.2,.6);
    line(234.5,341.3,234.5,350.7,.6);
    line(188,453.9,188,463.1,.6);
    line(276,431.4,276,440.6,.6);
    // Reserve scale at the foot of the power rows.
    color(hue.line,.7);
    tile(24,466,104,.45);
    for (int i=0;i<=20;++i) tile(47+4.05*i,465.8-1.6-.36*i,.55,1.6+.36*i);
}

void sableHealth(const Panel* p) {
    hologram(p,Orion,334.8,402,46,25,true);
}

void sableSight(const Rect& b) {
    // The Mako's optical center is 1.5 logical pixels above the center
    // of its clip. Keep the inner area clear for the game's lead cue.
    const double x=b.left+b.width*.5, y=b.top+b.height*.5-1.5;
    for (int pass=0;pass<2;++pass) {
        color(pass ? phosphor.sight : phosphor.smoke,pass ? 1. : .8);
        const double width=pass ? .85 : 1.95;
        arc(x,y,15,15,0,180,width);
        for (int s : {-1,1}) {
            line(x+15*s,y,x+25*s,y,width);
            line(x+10*s,y-13.6,x+11.6*s,y-15.2,width);
        }
        line(x,y+15,x,y+25,width);
        line(x,y-23,x,y-19.6,width);
    }
}

void sablePower(const Panel& p) {
    const Rect& b=p.box;
    if (!b.width) return;
    const auto tone=signal(p.signal);
    if (courier::slot(b)==1) {
        for (double x=b.left; x<b.right(); x+=2) {
            double t=(x-212)/64;
            if (t<0) t=0;
            const double y=462-22.5*t*t;
            const double width=x+2>b.right() ? b.right()-x : 2.;
            color(tone,.32);
            tile(x,y-7,width,7);
            color(tone);
            tile(x,y-6.4,.64*width,5.9);
        }
        return;
    }
    color(tone,.94);
    tile(b.left,b.top,b.width,b.height);
    color(phosphor.smoke,.71);
    for (double x=b.left+5.;x+.52<=b.right();x+=5.15) tile(x,b.top,.52,b.height);
}

void sableCharge(const Panel* p, bool connector) {
    for (int i : {0,1}) {
        const auto& b=p[i].box;
        color(signal(p[i].signal),.99);
        tile(b.left,b.top,b.width,b.height);
        color(phosphor.smoke,.82);
        for (double x=b.left+6.;x+.65<=b.right();x+=6.) tile(x,b.top,.65,b.height);
    }
    if (!connector) return;
    color(signal(p[2].signal));
    line(521,368,521,393,.85);
    line(521,404,521,429,.85);
    line(518.5,396,523.5,401,1.12);
    line(518.5,401,523.5,396,1.12);
    line(519,368,521.4,368,.9);
    line(519,429,521.4,429,.9);
}

void sableLights(const Panel* p) {
    for (int i : {0,1}) {
        const auto& b=p[i].box;
        color(signal(p[i].signal),.34);
        cut(b.left-.7,b.top-.7,6.4,6.4,1.4);
        color(signal(p[i].signal));
        cut(b.left+.5,b.top+.5,4,4,.78);
    }
}

bool courierDraw(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,long count) {
    if (count>28 || !courier::supported(key)) return false;
    Panel p[14];
    long n=count/2;
    for (long i=0;i<n;++i) {
        if (instrument(p[i],v+2*i,c+2*i,key.tag==courier::profile)) continue;
        if (key.tag!=courier::display || i==0 || n>7 ||
            !offset.local(p[0].box).at(296,218,51,48) ||
            !courier::emptyBar(v+2*i,offset,p[i])) return false;
    }
    const Gauge g=courier::identify(key,p,n,offset,seen);
    if (!g || (seen&(1u<<g))) return false;
    // Integral trim has no primitives, but still consumes this gauge.
    if (g==Rims) {
        seen|=1u<<g;
        ++calls[g];
        return true;
    }
    Drawing state;
    switch (g) {
    case Backing: radar(phosphor,.66,214.5,404.5,63,41.5); break;
    case Port: sableLegend(); break;
    case Sight:
        sableSight(p->box);
        for (long i=1;i<n;++i) sablePower(p[i]);
        break;
    case Fields: sableInserts(p); break;
    case Shields: sableHealth(p); break;
    case Meters: sableCharge(p,n==3); break;
    case Starboard: sableLights(p); break;
    default: return false;
    }
    seen|=1u<<g;
    ++calls[g];
    if (g==Backing && offset.moved()) ++shifted;
    return true;
}
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    using namespace instruments;
    if (!plates::enabled() || !v || !c ||
        Glide.WindowWidth != 640 || Glide.WindowHeight != 480 ||
        Glide.State.OriginInformation != GR_ORIGIN_UPPER_LEFT ||
        count < 2 || count % 2) return false;
    if (key.height==64 && keychart::sheet(key) && airframe::available()) return commands(key,v,c,count);
    if (help.stage!=keychart::Unknown && key.height==16 && key.format==2) {
        if (help.confirmation()) {
            const bool ok=lettering::draw(key,v,c,uv,count,{},false,lettering::ExitPrompt);
            (ok ? exitCells : exitRetained)+=unsigned(count/2);
            return ok;
        }
        const bool ok=lettering::draw(key,v,c,uv,count,{},false,lettering::Bindings);
        (ok ? cells : kept)+=unsigned(count/2);
        return ok;
    }
    if (key.height == 16 && (seen & (1u << Backing)))
        return lettering::draw(key,v,c,uv,count,offset,canopy::courierView(),
                               boraActive ? lettering::BoraFlight : lettering::Flight);
    if (canopy::courierView()) return courierDraw(key,v,c,count);
    if (boraActive || (!seen && key.tag==bora::wipe)) return boraDraw(key,v,c,count);
    if (count > 20) return false;
    const auto* ship=profile(key);
    const Sheet id = ship && ship->icon<Cutlass ? Ship : sheet(key);
    if (id == None) return false;
    Panel p[10];
    for (long i = 0; i < count/2; ++i)
        if (!instrument(p[i],v+2*i,c+2*i,ship!=nullptr)) return false;
    const Gauge g = offset.normalize(id,p,count/2,(seen & (1u << Backing))!=0);
    if (!g || (seen & (1u << g)) || (g != Backing && !(seen & (1u << Backing)))) return false;
    constexpr unsigned housingParts = (1u << Port) | (1u << Starboard);
    if (g == Starboard && !(seen & (1u << Port))) return false;
    if (g >= Rims && (seen & housingParts) != housingParts) return false;
    if (g == Meters && !(seen & (1u << Fields))) return false;
    seen |= 1u << g;
    ++calls[g];
    if (g==Backing && offset.moved()) ++shifted;
    if (g==Tint) return true; // Glass is integrated with the two housings.
    Drawing state;
    switch (g) {
    case Backing: radar(violet,.93,321.5,422.5,64,43); break;
    case Sight: sight(p->box); break;
    case Shields: shields(p,ship->icon); break;
    case Port: housing(true); break;
    case Starboard: housing(false); break;
    case Rims: fittings(); break;
    case Fields: labels(p); break;
    case Bay: targetPane(); break;
    case Meters:
        for (long i = 0; i < count/2; ++i) reading(p[i]);
        break;
    default: return false;
    }
    return true;
}

void present() {
    if (help.stage==keychart::ExitBody && (++confirmations==1 || confirmations%120==0))
        GlideMsg("Exit prompt: displays=%u drawn=%u retained=%u\n",confirmations,exitCells,exitRetained);
    if (help.stage==keychart::Body && (++lists==1 || lists%120==0))
        GlideMsg("Bindings: displays=%u drawn=%u retained=%u\n",lists,cells,kept);
    help={};
    lettering::present();
    using namespace instruments;
    if (seen && (++frames == 1 || frames % 240 == 0))
        GlideMsg("Dials: displays=%u sight=%u shields=%u frames=%u/%u rims=%u inserts=%u pane=%u tint=%u meters=%u shifted=%u\n",
                 frames, calls[Sight],calls[Shields],calls[Port],calls[Starboard],calls[Rims],
                 calls[Fields],calls[Bay],calls[Tint],calls[Meters],shifted);
    seen = 0;
    boraActive=false;
    offset={};
}

void release() {
    help={};
    lists=cells=kept=0;
    confirmations=exitCells=exitRetained=0;
    lettering::release();
    frames = seen = shifted = 0;
    boraActive=false;
    offset={};
    for (auto& n : calls) n = 0;
}
} // namespace dials
