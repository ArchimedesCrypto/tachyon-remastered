// SPDX-License-Identifier: LGPL-2.1-or-later
// A new Alpha concourse with independently drawn, game-timed instruments.
// The application handles input, choices, navigation, audio and the pilot.
#include <cmath>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "display.h"
#include "rgb.h"
#include "deck.h"
#include "lettering.h"
#include "rooms.h"

namespace rooms {
namespace {
using namespace display;
void color(Paint p, double a=1) { glColor4d(p.r,p.g,p.b,a); }
using lettering::caption;
using deck::Region;
constexpr Paint midnight{.018,.042,.074}, steel{.105,.265,.346}, sea{.075,.673,.871};
constexpr Paint blue{.166,.532,1}, ice{.435,.971,.991}, sand{1,.673,.212}, white{.956,.994,1};
surface::Map alpha{2880,2160};
deck::Frame frame;
unsigned shown=0, complete=0, focused=0, animations=0;
unsigned panels=0, typeCells=0, rejected=0, cursors=0;
bool legend=false, pointer=false;
int focusY=0;
double focusStrength=0;

Paint mix(Paint a, Paint b, double t) {
    return {a.r+(b.r-a.r)*t,a.g+(b.g-a.g)*t,a.b+(b.b-a.b)*t};
}

struct Draw {
    Draw() {
        glPushAttrib(GL_ALL_ATTRIB_BITS);
        glDisable(GL_DEPTH_TEST);
        glDepthMask(GL_FALSE);
        glDisable(GL_FOG);
        glDisable(GL_COLOR_SUM);
        glDisable(GL_ALPHA_TEST);
        glDisable(GL_LIGHTING);
        glDisable(GL_CULL_FACE);
        glDisable(GL_TEXTURE_2D);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        glShadeModel(GL_SMOOTH);
    }
    ~Draw() { glPopAttrib(); }
};

bool backdrop() {
    const GLuint texture=surface::texture(alpha,"Room","BAY1",1);
    if (!texture) return false;
    Draw state;
    glDisable(GL_BLEND);
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D,texture);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glColor4f(1,1,1,1);
    glBegin(GL_QUADS);
    glTexCoord2d(0,0); glVertex2d(0,0);
    glTexCoord2d(1,0); glVertex2d(640,0);
    glTexCoord2d(1,1); glVertex2d(640,480);
    glTexCoord2d(0,1); glVertex2d(0,480);
    glEnd();
    return true;
}

void shimmer(double x, double y, double w, double h, Paint tint, double strength) {
    glBegin(GL_TRIANGLE_FAN);
    color(tint,strength);
    glVertex2d(x,y);
    color(tint,0);
    for (int i=0;i<=64;++i) {
        const double a=i*5.625*degree;
        glVertex2d(x+w*std::cos(a),y+h*std::sin(a));
    }
    glEnd();
}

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
    const double x=pilot ? 598 : jobs ? 508 : news ? 91 : 32;
    const double y=pilot ? 369 : jobs ? 358 : news ? 226 : 228;
    const double w=pilot ? 71 : jobs ? 69 : news ? 36 : 43;
    const double h=pilot ? 58 : jobs ? 55 : 37;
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

void scope(double x, double y, double r, int phase) {
    color(steel);
    for (int i=1;i<=3;++i) arc(x,y,r*i/3,r*i/3,0,360,.44);
    for (int i=0;i<4;++i) {
        const double a=degree*45*i;
        const double u=r*std::cos(a), v=r*std::sin(a);
        line(x-u,y-v,x+u,y+v,.34);
    }
    const double a=phase*45*degree;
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

void overlay(Region id, int phase) {
    // The game drives both directions, including abandoned transitions.
    const double lit=phase/7.0;
    if (id<=deck::Board && lit>focusStrength) {
        focusStrength=lit;
        constexpr int rows[]={398,458,378,438,338,358,318};
        focusY=rows[id-deck::Hangar];
        ++focused;
    }
    if (id==deck::Lamp) return;  // The header light is part of the Cycles render.
    Draw state;
    if (id==deck::Hangar || id==deck::Transit) hatch(id==deck::Hangar,lit);
    else if (id==deck::Chart) chart(lit);
    else if (id<=deck::Board) terminal(id,lit);
    else {
        ++animations;
        displayPhase(id,phase);
    }
}

// The translucent menu occupies the original 256 by 180 area. All rows,
// including the shortcut underlines, arrive afterward as individual glyphs.
void directory() {
    Draw state;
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
}

void arrow(const instruments::Rect& b, bool hot) {
    Draw state;
    glPushMatrix();
    glTranslated(b.left,b.top,0);
    color(midnight);
    facet({{0,0},{18,8},{10,11},{8,18}});
    line(9,9,16,16,4.81);
    color(hot ? sand : white);
    line(9,9,15.53,15.53,2.18);
    facet({{.9,.9},{15,8.1},{9,9.6},{8.1,15}});
    color(hot ? midnight : blue);
    facet({{4.5,4.5},{10.45,7.69},{7.6,7.69},{7.69,10.45}});
    color(midnight);
    disk(16.75,16.75,3.12,3.12);
    color(hot ? sand : ice);
    disk(16.75,16.75,2.02,2.02);
    glPopMatrix();
}

bool menu(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!frame.complete() || key.palette) return false;
    if (key.format==2 && key.width==256 && key.height==256 && count==2 &&
        key.tag==0xf186f1da3da06325ULL && !legend) {
        instruments::Rect b;
        if (!instruments::rectangle(v,b) || !b.at(0,300,256,180)) return false;
        directory();
        legend=true;
        ++panels;
        return true;
    }
    if (!legend) return false;
    if (key.format==2 && key.width==128 && key.height==32) {
        const bool ok=lettering::draw(key,v,c,uv,count,{},false,true);
        (ok ? typeCells : rejected)+=unsigned(count/2);
        return ok;
    }
    const bool hot=key.tag==0xf745085d9fee787bULL;
    if (pointer || key.format!=11 || key.width!=32 || key.height!=32 || count!=2 ||
        (!hot && key.tag!=0x89556260e1598118ULL)) return false;
    instruments::Panel p;
    if (!p.read(v,c) || p.box.width!=22 || p.box.height!=22) return false;
    arrow(p.box,hot);
    pointer=true;
    ++cursors;
    return true;
}
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    if (!v || !c || !uv || count<2 || count%2 ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT || !plates::enabled()) return false;
    if (frame.active && (key.format==2 || key.width==32))
        return menu(key,v,c,uv,count);
    if (key.format!=11 || key.palette || key.width<64 || count!=2 ||
        OpenGL.DstBlend!=GL_ONE_MINUS_SRC_ALPHA) return false;
    instruments::Panel panel;
    // Alpha submits 240/255 white at rest. Fades stay entirely with the game.
    constexpr double full=240.0/255;
    const bool lamp=frame.active && key.tag==deck::alpha[deck::Lamp].tag[0];
    if (!panel.read(v,c,lamp ? 200.0/255 : 1) || !panel.signal.same(full,full,full)) {
        frame.next=0;
        return false;
    }
    if (!frame.active) {
        if (!frame.background(key,panel.box)) return false;
        frame.active=backdrop();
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
        if (frame.complete()) ++complete;
        if (++shown==1 || shown%240==0) {
            GlideMsg("Deck: alpha=%u complete=%u focus=%u screens=%u mask=%08x\n",
                     shown,complete,focused,animations,frame.seen);
            GlideMsg("Concourse: panels=%u letters=%u retained=%u pointers=%u\n",
                     panels,typeCells,rejected,cursors);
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
    shown=complete=focused=animations=0;
    panels=typeCells=rejected=cursors=0;
    legend=pointer=false;
    focusY=0;
    focusStrength=0;
}
} // namespace rooms
