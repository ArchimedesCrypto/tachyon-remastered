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

namespace dials {
namespace {
using namespace instruments;
constexpr double degree = 3.141592653589793 / 180;
constexpr Paint ink{.012,.036,.061}, pearl{.93,1,.97}, ice{.32,.97,.94}, amber{1,.65,.18};
unsigned calls[GaugeCount] = {};
unsigned seen = 0, frames = 0;

struct Point { double x,y; };
struct Drawing {
    Drawing() {
        glPushAttrib(GL_ALL_ATTRIB_BITS);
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
    ~Drawing() { glPopAttrib(); }
};

void color(Paint p, double a = 1) { glColor4d(p.r,p.g,p.b,a); }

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
} // namespace

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c, long count) {
    using namespace instruments;
    if (!plates::enabled() || !airframe::available() || !v || !c ||
        Glide.WindowWidth != 640 || Glide.WindowHeight != 480 ||
        Glide.State.OriginInformation != GR_ORIGIN_UPPER_LEFT ||
        count < 2 || count > 6 || count % 2) return false;
    const Sheet id = sheet(key);
    if (id == None) return false;
    Panel p[3];
    for (long i = 0; i < count/2; ++i)
        if (!p[i].read(v+2*i,c+2*i)) return false;
    const Gauge g = identify(id,p,count/2);
    if (!g || (seen & (1u << g)) || (g != Backing && !(seen & (1u << Backing)))) return false;
    seen |= 1u << g;
    ++calls[g];
    if (g == Backing) return false;
    Drawing state;
    switch (g) {
    case Sight: sight(p->box); break;
    case Shields: shields(p); break;
    default: return false;
    }
    return true;
}

void present() {
    if (seen && (++frames == 1 || frames % 240 == 0))
        GlideMsg("Dials: displays=%u sight=%u shields=%u\n", frames, calls[instruments::Sight],
                 calls[instruments::Shields]);
    seen = 0;
}

void release() {
    frames = seen = 0;
    for (auto& n : calls) n = 0;
}
} // namespace dials
