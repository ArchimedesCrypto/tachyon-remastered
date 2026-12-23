// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cmath>
#include <initializer_list>
#include "GlOgl.h"
#include "instruments.h"

namespace display {
using instruments::Paint;
constexpr double degree = 3.141592653589793 / 180;
struct Point { double x,y; };

// Flight instruments precede a full-screen gain pass. Station menus supply their own color.
// Keep highlight headroom, including on a fully charged shield.
inline void color(Paint p, double a = 1) { glColor4d(.5*p.r,.5*p.g,.5*p.b,a); }

inline void tile(double x, double y, double w, double h) {
    glRectd(x,y,x+w,y+h);
}

inline void facet(std::initializer_list<Point> vertices) {
    glBegin(GL_TRIANGLE_FAN);
    for (Point p : vertices) glVertex2d(p.x,p.y);
    glEnd();
}

// Filled ribbons scale with the viewport. Driver line-width ranges vary across devices.
inline void line(double x1, double y1, double x2, double y2, double size) {
    const double dx = x2-x1, dy = y2-y1;
    const double length = std::sqrt(dx*dx + dy*dy);
    if (length < .001) return;
    const double u = .5*dy*size/length, v = .5*dx*size/length;
    facet({{x1-u,y1+v},{x2-u,y2+v},{x2+u,y2-v},{x1+u,y1-v}});
}

inline void arc(double x, double y, double w, double h, double start, double end, double size) {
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

inline void disk(double x, double y, double w, double h) {
    glBegin(GL_TRIANGLE_FAN);
    glVertex2d(x,y);
    for (int i=0;i<=64;++i) {
        const double angle=i*5.625*degree;
        glVertex2d(x+w*std::cos(angle),y+h*std::sin(angle));
    }
    glEnd();
}
} // namespace display
