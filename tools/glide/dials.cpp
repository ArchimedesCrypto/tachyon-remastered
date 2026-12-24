// SPDX-License-Identifier: LGPL-2.1-or-later
// Original flight instruments in logical screen space. The application still owns all readings.
#include <cmath>
#include <initializer_list>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "instruments.h"
#include "display.h"
#include "keychart.h"
#include "courier_dials.h"
#include "canopy.h"
#include "airframe.h"
#include "dials.h"
#include "lettering.h"

namespace dials {
namespace {
using namespace instruments;
using namespace display;
constexpr Paint ink{.012,.036,.061}, pearl{.93,1,.97}, ice{.32,.97,.94}, amber{1,.65,.18};
constexpr Paint deep{.018,.06,.093}, edge{.18,.51,.60}, cold{.5,.78,.85};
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
        glPushAttrib(GL_ALL_ATTRIB_BITS);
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

void sight(const Rect& b) {
    const double x = b.left + .5*b.width, y = b.top + .5*b.height;
    for (int pass = 0; pass < 2; ++pass) {
        const double halo = pass ? 0 : 1.1;
        color(pass ? ice : ink, pass ? 1 : .9);
        for (int a : {0,90,180,270}) arc(x,y,13.8,13.8,a+13,a+56,.82+halo);
        color(pass ? pearl : ink);
        for (int s : {-1,1}) {
            line(x+8*s,y,x+18*s,y,1.08+halo);
            line(x,y+10*s,x,y+16*s,.95+halo);
        }
        line(x-1,y,x+1,y,1.25+halo);
    }
    color(amber);
    facet({{x-2.5,y-18},{x+2.5,y-18},{x,y-15}});
    for (int s : {-1,1}) {
        color(ice);
        line(x+4.0*s,y+13,x+1.1*s,y+10,.85);
    }
}

double linear(double channel) { return channel > .5 ? 1 : 2*channel; }

// Preserve independent hull, forward and aft colors. Never infer health from the
// last update or substitute a default value when the game changes an indicator.
Paint signal(Paint source) {
    const double r = linear(source.r), g = linear(source.g), b = linear(source.b);
    return {.96*r+.09*g+.01*b, .055*r+.9*g+.08*b, .025*r+.54*g+.98*b};
}

void shields(const Panel* p) {
    const double x = 463.5, y = 430;
    const Paint body = signal(p[0].signal);
    for (int i : {1,2}) {
        const Paint ring = signal(p[i].signal);
        const double offset = i == 1 ? 180 : 0;
        color(ink,.88);
        arc(x,y,38.5,22.5,offset+3,offset+177,5);
        color(ring,.28);
        arc(x,y,38.5,22.5,offset+4,offset+176,4.1);
        for (int j = 0; j < 5; ++j) {
            color(ring);
            arc(x,y,38.5,22.5,offset+5+j*34,offset+37+j*34,1.6);
        }
        color(ring,.7);
        arc(x,y,34.6,19.5,offset+45,offset+135,.48);
    }
    // Planform of Kite 07 with a long central canopy and two recessed engines.
    for (int s : {-1,1}) {
        auto point = [&](double u,double v) { return Point{x+s*u,y+v}; };
        color(body,.92);
        facet({point(3,-6), point(8,-3), point(23,7), point(20,8), point(3,5)});
        color(ink);
        facet({point(7,-1),point(17,5.9),point(7,3.0)});
        color(body);
        facet({point(8.5,-6),point(10,-3.4),point(11.7,10.5),point(6.8,10.5),point(7,-1)});
        color(ink,.85);
        facet({point(8.3,-1),point(9,0),point(10,9),point(8,9)});
        color(body);
        line(x+s*7,y+12,x+s*11.5,y+12,1.15);
        line(x+s*18.5,y+3,x+s*19,y-1,.8);
        color(body,.58);
        line(x+s*14,y-2,x+s*23,y+3.9,.6);
    }
    color(body);
    facet({{x-1.2,y-15},{x+1.2,y-15},{x+4.4,y-3},{x+3.5,y+8.5},
           {x,y+11},{x-3.5,y+8.5},{x-4.4,y-3}});
    color(ink);
    facet({{x,y-11},{x+2.15,y-3},{x+1.7,y-.5},{x-1.7,y-.5},{x-2.15,y-3}});
    line(x,y+1,x,y+8,.9);
}

void cut(double x, double y, double w, double h, double trim) {
    facet({{x+trim,y},{x+w-trim,y},{x+w,y+trim},{x+w,y+h-trim},{x+w-trim,y+h},
           {x+trim,y+h},{x,y+h-trim},{x,y+trim}});
}

void glass(double x, double y, double w, double h, double trim) {
    color(ink,.94);
    cut(x,y,w,h,trim);
    color(edge,.78);
    glBegin(GL_LINE_LOOP);
    glVertex2d(x+trim,y); glVertex2d(x+w-trim,y); glVertex2d(x+w,y+trim);
    glVertex2d(x+w,y+h-trim); glVertex2d(x+w-trim,y+h); glVertex2d(x+trim,y+h);
    glVertex2d(x,y+h-trim); glVertex2d(x,y+trim);
    glEnd();
    color(edge,.67);
    tile(x+trim,y,w-2*trim,.68);
    color(ice);
    tile(x+trim,y,12,.93);
    color(edge,.4);
    tile(x+trim,y+h-.7,w-2*trim,.7);
}

void radar(double x=321.5, double y=422.5, double rx=64, double ry=43) {
    // The radar contacts still come from the game. Only paint beneath them.
    glBegin(GL_TRIANGLE_FAN);
    color({.038,.134,.17});
    glVertex2d(x,y);
    color(ink);
    for (int i = 0; i <= 120; ++i) {
        const double a = i*3*degree;
        glVertex2d(x+rx*std::cos(a),y+ry*std::sin(a));
    }
    glEnd();
    for (int i = 0; i < 48; ++i) {
        const double a = 7.5*i*degree, u = std::cos(a), v = std::sin(a);
        const double f = i%6 == 0 ? .91 : .964;
        color(i%6 ? edge : cold, .82);
        line(x+rx*u*f,y+ry*v*f,x+rx*u*.99,y+ry*v*.99, i%6 ? .44 : .8);
        if (i%6) continue;
        color(edge,.46);
        line(x+rx*u*.1,y+ry*v*.1,x+rx*u*.91,y+ry*v*.91,.4);
    }
    for (int i = 0; i < 4; ++i) {
        color(edge,.76);
        arc(x,y,rx,ry,i*90+2,i*90+88,.83);
        color(edge,.61);
        arc(x,y,rx*.5,ry*.5,i*90+3,i*90+87,.42);
        color(ice,.72);
        arc(x,y,rx,ry,i*90+3,i*90+15,1.05);
    }
    color(amber);
    facet({{x-2.3,y-ry+.1},{x+2.3,y-ry+.1},{x,y-ry+3.45}});
    color(pearl,.94);
    for (int s : {-1,1}) line(x,y-2,x+s*2.3,y+1.7,.77);
}

void housing(bool left) {
    if (left) {
        glass(3.6,348.5,91,117,7);
        glass(97,382,123.5,84,5);
        glass(104.5,361,120,15,3);
        for (double y : {384.,425.}) {
            color(deep,.94);
            cut(101,y+1,116,13,2);
            color(edge,.8);
            tile(101,y+14,116,.48);
            for (int k = 0; k < 3; ++k) {
                color(k ? edge : amber);
                line(106+k*3,y+5,104+k*3,y+9,.9);
            }
        }
        color(cold,.5);
        tile(10,448,78,.47);
        glass(240.8,340,161.7,37,5);
    } else {
        glass(419,361,120,15,3);
        glass(420,382,215.6,84,6);
        color(deep,.88);
        cut(423,385,82,16,2);
        cut(509.5,385,122,26,2);
        color(edge,.75);
        tile(507.7,389,.56,69);
        tile(424,401,80,.48);
        tile(510,411,121,.48);
        for (int i = 0; i < 4; ++i) {
            color(i == 3 ? amber : cold,.8);
            tile(622+i*2.3,393,1,4);
        }
    }
}

// Curved charge ladders have straight, game-controlled fill heights. Preserve
// the exact top and bottom of every clip, including the last partial segment.
double spine(bool left, double y) {
    const double f = (y-(left ? 363 : 364))/60;
    return left ? 230.5 + 14*f*f : 413.5 - 14*f*f;
}

void ribbon(bool left, double start, double end, double width) {
    const int steps = int(std::ceil((end-start)/2));
    if (steps < 1) return;
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= steps; ++i) {
        const double y = start+(end-start)*i/steps;
        const double x = spine(left,y);
        glVertex2d(x-width*.5,y);
        glVertex2d(x+width*.5,y);
    }
    glEnd();
}

void fittings() {
    color(edge,.85);
    tile(3.7,313,.68,41);
    for (int i = 0; i < 5; ++i) tile(4.4,313+i*8,i ? 1.8 : 4,.55);
    for (bool left : {true,false}) {
        const int x = left ? 183 : 419, y = left ? 363 : 364;
        color(deep);
        cut(x,362,41,13,2);
        color(edge,.75);
        tile(left ? x : x+40,364,.66,9);
        color(ink,.97);
        ribbon(left,y-1,y+61,8.3);
        color(edge,.45);
        ribbon(left,y,y+60,5.8);
        for (int i = 0; i < 5; ++i) {
            double h = y+i*15;
            color(cold,.8);
            tile(spine(left,h)+(left ? -5.8 : 3.4),h,2.4,.68);
        }
    }
}

void labels(const Panel* panels) {
    for (int i = 0; i < 10; ++i) {
        const Rect& b = panels[i].box;
        if (i < 4) {
            color({.061,.17,.21});
            cut(b.left,b.top,b.width,b.height,1.2);
            color(ink,.83);
            tile(b.left+1,b.top+1,b.width-2,b.height-2);
            for (int j = -2; j <= 2; ++j) {
                color(edge,.67);
                tile(577+j*24.5,b.top+.8,.47,b.height-1.6);
            }
        } else if (i < 6) {
            color(ink,.9);
            cut(b.left,b.top,b.width,b.height,1);
            color(deep);
            tile(b.left+1,b.top+15,b.width-2,8);
        } else {
            color({.064,.063,.087},.96);
            cut(b.left+.8,b.top,b.width-1.6,b.height,2);
            color({.36,.26,.18},.64);
            tile(b.left+2,b.bottom()-.45,b.width-4,.45);
        }
    }
}

void targetPane() {
    color(ink,.96);
    cut(5,355,89,91,3);
    color(edge,.28);
    for (int i = 1; i < 6; ++i) {
        tile(7+14*i,369,.28,75);
        tile(7,369+12.5*i,85,.28);
    }
    for (double x : {7.,92.}) for (double y : {369.,444.}) {
        color(cold,.86);
        tile(x < 50 ? x : x-5,y,5,.75);
        tile(x,y < 400 ? y : y-5,.75,5);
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
            color(ink,.84);
            tile(x-.31,b.top,.62,b.height);
        }
    }
}

// Sable uses a taller, right-hand tracking screen and a single-drive silhouette.
// The grid sits beneath the live target, weapon names and warning text.
void sableInserts(const Panel* panels) {
    glass(537,346,96,120,6);
    color(ink);
    cut(539,348,92,116,5);
    for (int i=1;i<6;++i) {
        color(edge,.28);
        tile(540+15*i,364,.33,83);
        tile(540,363+14*i,90,.33);
    }
    for (double x : {541.,629.}) for (double y : {364.,447.}) {
        color(cold,.9);
        tile(x<585 ? x : x-6,y,6,.72);
        tile(x,y<400 ? y : y-6,.72,6);
    }
    for (int i=1;i<=12;++i) {
        const Rect& b=panels[i].box;
        color(ink);
        cut(b.left,b.top,b.width,b.height,2.);
        if (i<3) {
            color(edge,.73);
            tile(b.left+1,b.bottom()-.5,b.width-2,.5);
            color(amber);
            tile(b.left+1,b.top+2,.86,b.height-4);
        } else if (i<7) {
            color(edge,.58);
            tile(b.left,b.bottom()-.57,b.width,.57);
            for (int j=0;j<=10;++j)
                tile(b.left+j*10.25,b.top,.5,j%5 ? 1.4 : 2.9);
        } else if (i<9) {
            color(deep);
            cut(b.left+1,b.top+14,b.width-2,8,1.);
            color(edge,.87);
            tile(b.left,b.top+1,.8,20);
            tile(b.left,b.bottom()-3,b.width,3);
        } else {
            color({.082,.063,.070});
            cut(b.left+.55,b.top+.5,b.width-1.1,b.height-1,2);
            color({.59,.33,.16},.78);
            tile(b.left+2,b.bottom()-.55,b.width-4,.55);
            for (int s : {1,-1}) {
                double x=s<0 ? b.right()-4 : b.left+4;
                line(x+s,b.top+4,x,b.top+8,.64);
            }
        }
    }
}

void sableLegend() {
    // Leave a clear strip beside the scope for each live charge arc.
    for (int i=0;i<2;++i) {
        double y=348+60*i;
        color(deep);
        cut(392,y,122,13,3);
        color(edge);
        tile(396,y+12.4,114,.46);
        for (int j=0;j<3;++j) {
            color(j ? edge : amber);
            line(397+j*3,y+9,399+j*3,y+4,.93);
        }
    }
    color(cold,.66);
    tile(24,380.5,103,.47);
    tile(24,438,103,.47);
    for (int i=0;i<9;++i) {
        color(i==0 || i==8 ? amber : edge,.9);
        tile(24+i*12.85,438,.71,i%4 ? 1.7 : 3.1);
    }
    color(edge,.53);
    tile(392,395,122,.44);
    for (int i=0;i<4;++i) {
        color(i==3 ? amber : cold,.76);
        tile(502+i*2.5,341,1.12,4.6);
    }
}

void sableHealth(const Panel* p) {
    constexpr double x=334.8,y=402;
    for (int i : {1,2}) {
        double start=i==1 ? 180 : 0;
        Paint tone=signal(p[i].signal);
        color(ink,.95);
        arc(x,y,46,25,start+3,start+177,5.5);
        color(tone,.23);
        arc(x,y,46,25,start+3,start+177,4.8);
        for (int j=0;j<6;++j) {
            color(tone,.97);
            arc(x,y,46,25,start+4+29*j,start+30+29*j,1.95);
        }
        color(tone,.72);
        arc(x,y,41,21.6,start+42,start+138,.5);
    }
    Paint body=signal(p->signal);
    for (int s : {-1,1}) {
        auto pt=[&](double u,double v) { return Point{x+s*u,y+v}; };
        color(body,.92);
        facet({pt(3,-7),pt(9,-4),pt(25,2),pt(22,8),pt(5,8)});
        color(ink);
        facet({pt(7,-2),pt(22,4),pt(8,5)});
        color(body);
        facet({pt(12,-9),pt(16,-6),pt(18,6),pt(15,10),pt(11,8),pt(10,-4)});
        color(ink,.8);
        facet({pt(12,-5),pt(14,-3),pt(15,6),pt(12,5)});
        color(body);
        line(x+s*22,y-4,x+s*23,y+5,1.36);
        line(x+s*20,y+9,x+s*24,y+8,.76);
    }
    color(body);
    facet({{x-2,y-16},{x+2,y-16},{x+7,y-4},{x+6,y+8},
           {x+4,y+12},{x-4,y+12},{x-6,y+8},{x-7,y-4}});
    color(ink);
    facet({{x,y-13},{x+3.8,y-4.5},{x+2.6,y-1},{x-2.6,y-1},{x-3.8,y-4.5}});
    tile(x-3,y+2,6,7);
    color(body);
    tile(x-4,y+13.5,8,1.48);
}

void sableSight(const Rect& b) {
    // The Mako's optical center is 1.5 logical pixels above the center
    // of its clip. Keep the inner area clear for the game's lead cue.
    const double x=b.left+b.width*.5, y=b.top+b.height*.5-1.5;
    for (int pass=0;pass<2;++pass) {
        color(pass ? ice : ink,pass ? 1. : .94);
        double width=pass ? .92 : 2.07;
        for (int s : {-1,1}) {
            line(x+13*s,y,x+22*s,y,width);
            line(x+16*s,y-3.7,x+16*s,y+3.7,width);
            line(x+6*s,y-13,x+10*s,y-9,width);
            line(x+s*3,y+12.4,x+s*10,y+7.5,width);
        }
        line(x,y+13.5,x,y+18.5,width);
        color(pass ? pearl : ink);
        line(x-1.15,y,x+1.15,y,width+.28);
    }
    color(amber);
    facet({{x-2.3,y-17},{x+2.3,y-17},{x,y-13.9}});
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
    color(ink,.71);
    for (double x=b.left+5.;x+.52<=b.right();x+=5.15) tile(x,b.top,.52,b.height);
}

void sableCharge(const Panel* p, bool connector) {
    for (int i : {0,1}) {
        const auto& b=p[i].box;
        color(signal(p[i].signal),.99);
        tile(b.left,b.top,b.width,b.height);
        color(ink,.82);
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
        if (p[i].read(v+2*i,c+2*i)) continue;
        if (key.tag!=courier::display || i==0 || n>7 ||
            !offset.local(p[0].box).at(296,218,51,48) ||
            !courier::emptyBar(v+2*i,offset,p[i])) return false;
    }
    const Gauge g=courier::identify(key,p,n,offset,seen);
    if (!g || (seen&(1u<<g))) return false;
    Drawing state;
    switch (g) {
    case Backing: radar(214.5,404.5,63,41.5); break;
    case Port: sableLegend(); break;
    case Sight:
        sableSight(p->box);
        for (long i=1;i<n;++i) sablePower(p[i]);
        break;
    case Fields: sableInserts(p); break;
    case Rims: break; // The new scope has integral trim.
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
    if (!plates::enabled() || !airframe::available() || !v || !c ||
        Glide.WindowWidth != 640 || Glide.WindowHeight != 480 ||
        Glide.State.OriginInformation != GR_ORIGIN_UPPER_LEFT ||
        count < 2 || count % 2) return false;
    if (key.height==64 && keychart::sheet(key)) return commands(key,v,c,count);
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
        return lettering::draw(key,v,c,uv,count,offset,canopy::courierView());
    if (canopy::courierView()) return courierDraw(key,v,c,count);
    if (count > 20) return false;
    const Sheet id = sheet(key);
    if (id == None) return false;
    Panel p[10];
    for (long i = 0; i < count/2; ++i)
        if (!p[i].read(v+2*i,c+2*i)) return false;
    const Gauge g = offset.normalize(id,p,count/2,(seen & (1u << Backing))!=0);
    if (!g || (seen & (1u << g)) || (g != Backing && !(seen & (1u << Backing)))) return false;
    constexpr unsigned housingParts = (1u << Port) | (1u << Starboard);
    if (g == Starboard && !(seen & (1u << Port))) return false;
    if (g >= Rims && (seen & housingParts) != housingParts) return false;
    if (g == Meters && !(seen & (1u << Fields))) return false;
    seen |= 1u << g;
    ++calls[g];
    if (g==Backing && offset.moved()) ++shifted;
    Drawing state;
    switch (g) {
    case Backing: radar(); break;
    case Sight: sight(p->box); break;
    case Shields: shields(p); break;
    case Port: housing(true); break;
    case Starboard: housing(false); break;
    case Rims: fittings(); break;
    case Fields: labels(p); break;
    case Bay: targetPane(); break;
    case Tint: break; // Glass is integrated with the two new housings.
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
    offset={};
}

void release() {
    help={};
    lists=cells=kept=0;
    confirmations=exitCells=exitRetained=0;
    lettering::release();
    frames = seen = shifted = 0;
    offset={};
    for (auto& n : calls) n = 0;
}
} // namespace dials
