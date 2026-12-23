// SPDX-License-Identifier: LGPL-2.1-or-later
// Alpha and Europa concourses with independently drawn, game-timed instruments.
// The application handles input, choices, navigation, audio and the pilot.
#include <cmath>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "station.h"
#include "deck.h"
#include "rooms.h"

namespace rooms {
namespace {
using namespace station;
using deck::Region;
surface::Map alpha{2880,2160}, europa{2880,2160};
deck::Frame frame;
struct Totals {
    unsigned shown=0, complete=0, focused=0, animations=0;
    unsigned panels=0, typeCells=0, rejected=0, cursors=0;
};
Totals alphaStats, europaStats;
Totals& stats() { return frame.sol ? europaStats : alphaStats; }
bool legend=false, pointer=false;
int focusY=0;
double focusStrength=0;

void ticks(double x, double y, double w, double h, int n, double start, double end) {
    for (int i=0;i<n;++i) {
        const double a=(start+(end-start)*i/n)*degree;
        const double u=std::cos(a), v=std::sin(a);
        const double d=i%5 ? .93 : .84;
        line(x+d*w*u,y+d*h*v,x+w*u,y+h*v,i%5 ? .34 : .68);
    }
}

void border(double x, double y, double w, double h, double s) {
    for (int sign : {-1,1}) {
        tile(x-w*.5,y+h*.5*sign-s*.5,w,s);
        tile(x+w*.5*sign-s*.5,y-h*.5,s,h);
    }
}

void glass(double x, double y, double w, double h, double lit=0) {
    const Paint light=mix(sea,sand,lit);
    color(midnight,.924);
    tile(x-w/2,y-h/2,w,h);
    shimmer(x,y+.245*h,.59*w,.58*h,light,.136+.434*lit);
    color(light,.66+.34*lit);
    border(x,y,w-1.8,h-1.8,.42+.78*lit);
    for (int s : {-1,1}) {
        color(light,.71);
        tile(x+s*(w*.5-1.15)-.52,y-h*.21,1.04,.42*h);
        if (lit) {
            shimmer(x+s*w*.5,y,12,h*.78,sand,.45*lit);
        }
    }
}

void terminal(Region id, double lit) {
    const bool pilot=id==deck::File, jobs=id==deck::Board;
    const bool news=id==deck::News;
    struct Face { double x,y,w,h; };
    // Inset the artwork just inside the modeled bezel.
    constexpr Face alphaFaces[]={{598,369,71,58},{32,228,43,37},{91,226,36,37},{508,358,69,55}};
    constexpr Face solFaces[]={{218,384,81,74},{410,58,38,37},{292,51,46,47},{398,327,74,63}};
    const auto& face=(frame.sol ? solFaces : alphaFaces)[jobs ? 3 : id-deck::File];
    const double x=face.x, y=face.y, w=face.w, h=face.h;
    const double cy=y-h*.087;
    const Paint ink=mix(ice,sand,lit);
    glass(x,y,w,h,lit);
    color(ink);
    if (pilot) {
        // A flight suit identity badge, with a three-stripe shoulder flash.
        arc(x,cy,14,14,125,415,.78);
        disk(x,cy-3.86,4.75,5.4);
        facet({{x-10,cy+8},{x-8.3,cy+4.8},{x-3.1,cy+2.24},{x+3.1,cy+2.24},
               {x+8.3,cy+4.8},{x+10,cy+8},{x+10,cy+9},{x-10,cy+9}});
        for (int i=0;i<3;++i) tile(x-24.5+i*2.16,cy+2-i,1.18,4+i);
        tile(x+19,cy+1.5,5,1.5);
        tile(x+20.75,cy-.25,1.5,5);
    } else if (jobs) {
        border(x,cy,20,24,1.09);
        color(midnight);
        tile(x-5,cy-13,10,3);
        color(ink);
        border(x,cy-12,8,3.53,1.19);
        for (int i=0;i<3;++i) {
            const double v=cy-5+i*5.34;
            tile(x-6.7,v-.86,1.88,1.88);
            tile(x-2.24,v-.58,8.58,1.16);
        }
        for (int s : {-1,1}) {
            line(x+s*17,cy-3,x+s*20,cy,1.22);
            line(x+s*17,cy+3,x+s*20,cy,1.22);
        }
    } else if (news) {
        disk(x,cy,1.55,1.55);
        for (int a : {-50,130}) for (int j=0;j<3;++j)
            arc(x,cy,3.41+2.37*j,3.41+2.37*j,a,a+100,1.06);
        line(x,cy+2,x,cy+7.22,1.02);
        tile(x-3.5,cy+6.89,7,1);
    } else {
        for (int i=-1;i<=1;++i) {
            const double v=cy+i*5.4, u=x+(i==0 ? 5.6 : -6.3)+2*i;
            line(x-11,v,x+11,v,1.07);
            color(midnight);
            disk(u,v,2.5,2.5);
            color(ink);
            arc(u,v,2.06,2.06,0,360,1.1);
        }
    }
    color(mix(ink,white,lit));
    caption(pilot ? "PILOT FILE" : jobs ? "JOB BOARD" : news ? "NEWS" : "OPTIONS",
            x,y+.338*h,pilot || jobs ? 6.21 : 4.02,w-7);
}

void hatch(bool hangar, double lit) {
    const double x=hangar ? 494 : 148;
    const Paint lamp=mix(hangar ? ice : sand,white,lit);
    shimmer(x,174,34,9,lamp,.42+.57*lit);
    if (!lit) return;
    shimmer(x,233,69,68,sand,.31*lit);
    for (int s : {-1,1}) {
        const double edge=x+s*47;
        color(sand,.31*lit);
        line(edge,264,edge,207,3.1);
        color(sand,lit);
        line(edge,264,edge,207,1.12);
        line(edge,207,edge-18*s,190,1.12);
        line(edge-18*s,190,x+s*6,190,1.12);
        line(x+18*s,217,x+10*s,225,2);
        line(x+18*s,233,x+10*s,225,2);
    }
    color(midnight,.94*lit);
    tile(x-32,249,64,14);
    color(sand,lit);
    border(x,256,64,14,.76);
    caption(hangar ? "HANGAR" : "EXIT GAME",x,256,6.94,55);
}

void chart(double lit) {
    constexpr double x=294, y=215, r=39.25;
    const Paint ink=mix(ice,sand,lit);
    // The ring on the physical desk emits a transparent chart. A dark rim keeps
    // the meridians legible against both the bright planet and the window frame.
    glBegin(GL_TRIANGLES);
    color(ink,.63); glVertex2d(x,276);
    color(ink,0); glVertex2d(x-r-6,y-23); glVertex2d(x+r+6,y-23);
    glEnd();
    shimmer(x,274,67,14,ink,.64);
    shimmer(x,y,72,67,ink,.29+.15*lit);
    color(midnight,.86);
    disk(x,y,r,r);
    shimmer(x-12,y-7,r+10,r+10,mix(sea,sand,lit),.42-.15*lit);
    color(ink,.52);
    arc(x,y,r,r,0,360,.74);
    for (int i : {13,26,35}) arc(x,y,i,r,0,360,.32);
    for (int i=-2;i<=2;++i) {
        const double a=i*28*degree;
        arc(x,y-r*.94*std::sin(a),r*std::cos(a),r*.31*std::cos(a),0,360,.33);
    }
    color(ink,.91);
    for (int i=0;i<4;++i) arc(x,y,r+3,r+3,i*90+25,i*90+75,.75+.65*lit);
    ticks(x,y,r+6,r+6,60,0,360);
    glPushMatrix();
    glTranslated(x,y,0);
    glRotated(-23,0,0,1);
    color(ink,.76);
    arc(0,0,58,12,170,370,.54);
    color(ink);
    arc(0,0,58,12,0,180,1.07);
    glPopMatrix();
    constexpr Point route[]={{266,199},{279,218},{300,208},{312,227},{324,220}};
    for (unsigned i=1;i<5;++i) {
        const auto a=route[i-1], b=route[i];
        color(midnight);
        line(a.x,a.y,b.x,b.y,2.84);
        color(mix(sand,ice,lit));
        line(a.x,a.y,b.x,b.y,1);
    }
    for (auto a : route) {
        color(midnight);
        disk(a.x,a.y,3.21,3.21);
        color(white);
        disk(a.x,a.y,1.63,1.63);
    }
    shimmer(300,208,10,10,sand,.81);
    color(ink); arc(300,208,5,5,0,360,.86);
    const double bottom=y+45;
    color(midnight,.93);
    tile(x-31,bottom-6.7,62,13.4);
    color(ink);
    tile(x-31,bottom+6.14,62,.56);
    caption("STAR MAP",x,bottom,6.08,54,.29);
}

void scope(double x, double y, double r, int phase, int steps=8) {
    color(steel);
    for (int i=1;i<=3;++i) arc(x,y,r*i/3,r*i/3,0,360,.44);
    for (int i=0;i<4;++i) {
        const double a=degree*45*i;
        const double u=r*std::cos(a), v=r*std::sin(a);
        line(x-u,y-v,x+u,y+v,.34);
    }
    const double a=phase*360.0/steps*degree;
    color(ice);
    line(x,y,x+r*std::cos(a),y+r*std::sin(a),.63);
    for (int i=0;i<6;++i) {
        const double b=(14+137*i)*degree, d=(.23+.12*i)*r;
        color(i==1 ? sand : ice);
        disk(x+d*std::cos(b),y+d*std::sin(b),i==1 ? 1.57 : .87,i==1 ? 1.57 : .87);
    }
    color(sea); ticks(x,y,r,r,28,0,360);
}

void displayPhase(Region id, int phase) {
    if (id==deck::Station) {
        glass(73,45,124,62);
        color(ice);
        caption("ALPHA",55,34,16.8,71,.16);
        color(white);
        caption("STARBASE",55,49,5.7,68,.63);
        color(sea);
        tile(20,57,69,.51);
        for (int i=0;i<16;++i) {
            color(i<phase+5 ? ice : steel);
            tile(20+i*4.37,62,3.02,3.08);
        }
        color(sea);
        ticks(111,45,16.5,16.5,25,0,360);
        arc(111,45,18.5,18.5,18+45*phase,128+45*phase,.69);
        color(sand);
        facet({{111,32},{120,54},{111,49},{102,54}});
        color(midnight);
        facet({{111,39},{115,50},{111,48},{107,50}});
    } else if (id==deck::Scope) {
        glass(215,313,51,40);
        scope(211,313,15.81,phase);
        color(ice);
        for (int i=0;i<10;++i) tile(232,301+i*2.56,i==phase ? 5 : 2.06,1.09);
    } else if (id==deck::Signal) {
        glass(304,314,65,39);
        color(sea);
        caption("BAND",286,301.7,3.74,20);
        color(ice);
        caption("01",328,301.7,3.74,9);
        color(steel);
        for (int i=0;i<5;++i) tile(276,306+4.7*i,56,.34);
        for (int i=0;i<9;++i) tile(276+i*7,306,.31,19);
        for (int i=0;i<28;++i) {
            const double t=(i+phase*2)*.39;
            const double a=1.25+std::abs(std::sin(t)*std::cos(t*.41))*8.3;
            color(i%6 ? ice : sand);
            tile(276.7+1.96*i,315.4-a,1.04,2*a);
        }
    } else if (id==deck::Fuel) {
        glass(429,96,67,37);
        color(ice);
        caption("BERTH",413.5,85.4,4.07,24);
        color(sand);
        caption("02",451,85.4,4.07,12);
        for (int i=0;i<5;++i) {
            color(steel);
            tile(401,91.6+3.38*i,56,1.76);
            color(i==2 ? sand : ice);
            tile(401,91.6+3.38*i,17+3.41*((i*7+phase)%12),1.42);
        }
    } else if (id==deck::Link) {
        glass(597,67,76,51);
        scope(582,67,17.5,phase);
        color(ice);
        caption("RELAY",615,54.4,4.96,25);
        for (int i=0;i<10;++i) {
            color(i==phase ? white : i>7 ? steel : sea);
            tile(604,61.1+i*2.33,i==phase ? 22.6 : 11.5+(i*13)%11,1.18);
        }
    }
}

// The Sol flight lock is a circular iris. Its lower rim is behind the
// navigation console. Limit the running lights to the exposed arc.
void airlock(bool hangar, double lit) {
    const double x=hangar ? 216 : 76, y=hangar ? 121 : 172;
    const auto light=mix(hangar ? ice : sand,white,lit);
    shimmer(x,y,hangar ? 58 : 42,11,light,.31+.44*lit);
    if (!lit) return;
    const double cy=hangar ? 175 : 233;
    shimmer(x,cy,hangar ? 52 : 47,hangar ? 35 : 62,sand,.34*lit);
    if (hangar) {
        color(sand,lit);
        for (int i=0;i<4;++i) {
            const double start=i*90+12*lit;
            arc(217,175,17,17,start,start+61,1.54);
        }
        for (int i=0;i<3;++i) {
            arc(216,175,72+i,72+i,-32,21,1.13);
            arc(216,175,72+i,72+i,130,143,1.13);
        }
    } else {
        for (int s : {-1,1}) {
            color(sand,lit);
            line(x+40*s,269,x+40*s,205,1.32);
            line(x+40*s,205,x+25*s,187,1.32);
            line(x+25*s,187,x+6*s,187,1.32);
            for (int j=0;j<3;++j) {
                const double u=x+(15+6*j-lit*3)*s;
                line(u,219,u-5*s,225,1.26);
                line(u,231,u-5*s,225,1.26);
            }
        }
    }
    const double y0=hangar ? 202 : 256;
    color(midnight,.945*lit);
    tile(x-31,y0-7,62,14);
    color(sand,lit);
    border(x,y0,62,14,.76);
    caption(hangar ? "HANGAR" : "EXIT GAME",x,y0,7.23,55);
}

void systemMap(double lit) {
    constexpr double x=269,y=240;
    glass(x,245,80,53,lit);
    const auto ink=mix(ice,sand,lit);
    color(steel);
    for (int i=-3;i<=3;++i) tile(x+10*i,y-16,.32,32);
    for (int i=-2;i<=2;++i) tile(x-33,y+8*i,66,.32);
    glPushMatrix();
    glTranslated(x,y,0);
    glRotated(-16,0,0,1);
    for (int i=0;i<3;++i) {
        const double radius=13+8.68*i, a=degree*(58+154*i);
        color(ink,.73);
        arc(0,0,radius,.483*radius,0,360,.56);
        color(i==2 ? sand : white);
        disk(radius*std::cos(a),.483*radius*std::sin(a),2.24,2.24);
    }
    color(ink);
    disk(0,0,4.14,4.14);
    shimmer(0,0,15,15,ink,.88);
    glPopMatrix();
    color(ink);
    caption("STAR MAP",x,264.16,5.8,56,.32);
}

void gallery(Region id, int phase) {
    if (id==deck::Signal) {
        glass(357,51,30,33);
        scope(357,50,10.6,phase,7);
        color(ice);
        for (int i=0;i<7;++i) {
            color(i==phase ? sand : sea);
            tile(346.5+3.14*i,63,2,1.24);
        }
    } else if (id==deck::Scope) {
        glass(385,183,23,33);
        for (int i=0;i<7;++i) {
            color(i==phase ? sand : sea);
            const double dy=173.5+i*3.14;
            line(379,dy+2.44,385,dy,1.04);
            line(391,dy+2.44,385,dy,1.04);
        }
    } else if (id==deck::Station) {
        glass(555,190,21,24);
        color(sea);
        arc(555,190,7.3,7.3,0,360,.63);
        color(sand);
        arc(555,190,7.3,7.3,phase*360/7.,phase*360/7.+98,1.53);
        color(ice);
        facet({{555,184},{559,194},{555,192},{551,194}});
    } else if (id==deck::Fuel) {
        glass(364,222,25,31);
        for (int i=0;i<3;++i) {
            color(i==phase ? sand : sea);
            disk(358.3,215+i*7,1.62,1.62);
            tile(362,214.37+i*7,8.13,1.26);
        }
    } else if (id==deck::Link) {
        glass(444,232,30,41);
        color(ice);
        caption("GRID",444,219,4.11,20);
        for (int i=0;i<6;++i) {
            color(steel);
            tile(434,224+3.46*i,20,1.56);
            color(i==phase+1 ? sand : sea);
            tile(434,224+3.46*i,6+1.12*((i*3+phase)%12),1.47);
        }
    }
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
    if (id==deck::Hangar || id==deck::Transit) {
        if (frame.sol) airlock(id==deck::Hangar,lit);
        else hatch(id==deck::Hangar,lit);
    } else if (id==deck::Chart) {
        if (frame.sol) systemMap(lit);
        else chart(lit);
    }
    else if (id<=deck::Board) terminal(id,lit);
    else {
        ++stats().animations;
        if (frame.sol) gallery(id,phase);
        else displayPhase(id,phase);
    }
}

// The translucent menu occupies the original 256 by 180 area. All rows,
// including the shortcut underlines, arrive afterward as individual glyphs.
void directory() {
    Draw state;
    if (frame.sol) {
        glPushMatrix();
        glTranslated(640,-300,0);
        glScaled(-1,1,1);
    }
    color(midnight,.944);
    facet({{0,300},{167,300},{181,314},{181,459},{169,473},{0,473}});
    color(steel);
    line(0,300,167,300,.81);
    line(167,300,181,314,.81);
    line(181,314,181,459,.81);
    line(181,459,169,473,.81);
    line(169,473,0,473,.81);
    color(ice);
    tile(8,300,29,1.1);
    color(sea);
    tile(40,300,6,1.1);
    tile(49,300,3,1.1);
    color(steel,.92);
    tile(10,417,158,.43);
    for (int i=0;i<4;++i) tile(137+i*8,469,5,.68);
    if (focusY) {
        color(sand,.109*focusStrength);
        tile(2,focusY-9,173,18);
        color(sand,focusStrength);
        tile(3,focusY-7.56,2.25,15.12);
        line(169,focusY-3,172,focusY,.89);
        line(169,focusY+3,172,focusY,.89);
    }
    if (frame.sol) glPopMatrix();
}

bool menu(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!frame.complete() || key.palette) return false;
    if (key.format==2 && key.width==256 && key.height==256 && count==2 &&
        key.tag==(frame.sol ? 0xeffbd7744341d725ULL : 0xf186f1da3da06325ULL) && !legend) {
        instruments::Rect b;
        if (!instruments::rectangle(v,b) || !b.at(frame.sol ? 384 : 0,frame.sol ? 0 : 300,256,180)) return false;
        directory();
        legend=true;
        ++stats().panels;
        return true;
    }
    if (!legend) return false;
    if (key.format==2 && key.width==128 && key.height==32) {
        const bool ok=lettering::draw(key,v,c,uv,count,frame.directory(),false,lettering::Deck);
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
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!v || !c || !uv || count<2 || count%2 ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT || !plates::enabled()) return false;
    if (frame.active && (key.format==2 || (key.width==32 && key.height==32)))
        return menu(key,v,c,uv,count);
    if (key.format!=11 || key.palette || key.width<(frame.active && frame.sol ? 32u : 64u) || count!=2 ||
        OpenGL.DstBlend!=GL_ONE_MINUS_SRC_ALPHA) return false;
    instruments::Panel panel;
    // The game submits 240/255 white at rest. Fades stay entirely with the game.
    constexpr double full=240.0/255;
    const bool lamp=frame.active && !frame.sol && key.tag==deck::alpha[deck::Lamp].tag[0];
    if (!panel.read(v,c,lamp ? 200.0/255 : 1) || !panel.signal.same(full,full,full)) {
        frame.next=0;
        return false;
    }
    if (!frame.active) {
        if (!frame.background(key,panel.box)) return false;
        frame.active=frame.sol ? backdrop(europa,3) : backdrop(alpha,1);
        return frame.active;
    }
    int phase=-1;
    const Region id=frame.identify(key,panel.box,phase);
    if (id==deck::Count) return false;
    overlay(id,phase);
    return true;
}

void present() {
    if (frame.active) {
        auto& r=stats();
        if (frame.complete()) ++r.complete;
        if (++r.shown==1 || r.shown%240==0) {
            GlideMsg("Deck: %s=%u complete=%u focus=%u screens=%u mask=%08x\n",
                     frame.sol ? "europa" : "alpha",r.shown,r.complete,r.focused,r.animations,frame.seen);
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
    frame={};
    surface::release(alpha);
    surface::release(europa);
    alphaStats={};
    europaStats={};
    legend=pointer=false;
    focusY=0;
    focusStrength=0;
}
} // namespace rooms
