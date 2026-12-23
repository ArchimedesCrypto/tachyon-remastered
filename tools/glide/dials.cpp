// SPDX-License-Identifier: LGPL-2.1-or-later
// Original flight instruments in logical screen space. The application still owns all readings.
#include <cmath>
#include <initializer_list>
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "instruments.h"
#include "airframe.h"
#include "dials.h"
#include "lettering.h"

namespace dials {
namespace {
using namespace instruments;
constexpr double degree = 3.141592653589793 / 180;
constexpr Paint ink{.012,.036,.061}, pearl{.93,1,.97}, ice{.32,.97,.94}, amber{1,.65,.18};
constexpr Paint deep{.018,.06,.093}, edge{.18,.51,.60}, cold{.5,.78,.85};
unsigned calls[GaugeCount] = {};
unsigned seen = 0, frames = 0;
Offset offset;
unsigned shifted=0;

struct Point { double x,y; };
struct Drawing {
    Drawing() {
        glPushAttrib(GL_ALL_ATTRIB_BITS);
        if (offset.moved()) {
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
        if (offset.moved()) glPopMatrix();
        glPopAttrib();
    }
};

// These instruments precede a full-screen gain pass in the original renderer.
// Keep highlight headroom, including on a fully charged shield.
void color(Paint p, double a = 1) { glColor4d(.5*p.r,.5*p.g,.5*p.b,a); }

void tile(double x, double y, double w, double h) {
    glRectd(x,y,x+w,y+h);
}

void facet(std::initializer_list<Point> vertices) {
    glBegin(GL_TRIANGLE_FAN);
    for (Point p : vertices) glVertex2d(p.x,p.y);
    glEnd();
}

// Filled ribbons scale with the viewport. Driver line-width ranges vary across devices.
void line(double x1, double y1, double x2, double y2, double size) {
    const double dx = x2-x1, dy = y2-y1;
    const double length = std::sqrt(dx*dx + dy*dy);
    if (length < .001) return;
    const double u = .5*dy*size/length, v = .5*dx*size/length;
    facet({{x1-u,y1+v},{x2-u,y2+v},{x2+u,y2-v},{x1+u,y1-v}});
}

void arc(double x, double y, double w, double h, double start, double end, double size) {
    const int steps = int(std::ceil((end-start)/3));
    if (steps < 1) return;
    glBegin(GL_TRIANGLE_STRIP);
    for (int i = 0; i <= steps; ++i) {
        const double a = (start+(end-start)*i/steps)*degree;
        const double u = std::cos(a), v = std::sin(a);
        glVertex2d(x+u*(w-.5*size),y+v*(h-.5*size));
        glVertex2d(x+u*(w+.5*size),y+v*(h+.5*size));
    }
    glEnd();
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

void radar() {
    // The radar contacts still come from the game. Only paint beneath them.
    const double x = 321.5, y = 422.5, rx = 64, ry = 43;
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
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count) {
    using namespace instruments;
    if (!plates::enabled() || !airframe::available() || !v || !c ||
        Glide.WindowWidth != 640 || Glide.WindowHeight != 480 ||
        Glide.State.OriginInformation != GR_ORIGIN_UPPER_LEFT ||
        count < 2 || count % 2) return false;
    if (key.height == 16 && (seen & (1u << Backing)))
        return lettering::draw(key,v,c,uv,count,offset);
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
    lettering::release();
    frames = seen = shifted = 0;
    offset={};
    for (auto& n : calls) n = 0;
}
} // namespace dials
