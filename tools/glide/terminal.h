// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "station.h"
#include "map_keys.h"

namespace terminal {
using namespace station;
constexpr Paint ink{.009,.019,.036}, plate{.032,.082,.123}, blueSlate{.071,.167,.222};
constexpr Paint pale{.555,.753,.839}, amber{.994,.762,.315};

inline void gradient(double l,double t,double r,double b,Paint top,Paint low) {
    glBegin(GL_QUADS);
    color(top); glVertex2d(l,t); glVertex2d(r,t);
    color(low); glVertex2d(r,b); glVertex2d(l,b);
    glEnd();
}

inline void rim(double l,double t,double r,double b,double width) {
    tile(l,t,r-l,width);
    tile(l,b-width,r-l,width);
    tile(l,t+width,width,b-t-2*width);
    tile(r-width,t+width,width,b-t-2*width);
}

inline void brackets(double l,double t,double r,double b,double span,double width) {
    for (int i=0;i<4;++i) {
        const double x=(i&1) ? r : l, y=(i&2) ? b : t;
        const double u=(i&1) ? -1 : 1, v=(i&2) ? -1 : 1;
        line(x-u*.5*width,y,x+span*u,y,width);
        line(x,y,x,y+span*v,width);
    }
}

// A recessed key with the application's own label and shortcut drawn later.
inline void key(const instruments::Rect& b, navigation::Button kind) {
    const bool back=!navigation::resetButton(kind);
    const bool down=kind==navigation::ResetDown || kind==navigation::BackDown;
    const bool hot=down || kind==navigation::ResetFocus || kind==navigation::BackFocus;
    const double x=b.left,y=b.top,r=b.right(),s=b.bottom(),cy=.5*(y+s);
    const Paint p=hot ? amber : back ? pale : sea;
    Draw state;
    glPushMatrix();
    if (down) glTranslated(0,1,0);
    color(mix(ink,p,down ? .235 : hot ? .145 : .092));
    facet({{x,y+6},{x+6,y},{r,y},{r,s-6},{r-6,s},{x,s}});
    color(p,hot ? .98 : .69);
    line(x,y+6,x+6,y,.69);
    line(x+6,y,r,y,.69);
    line(r,y,r,s-6,.69);
    line(r,s-6,r-6,s,.69);
    line(r-6,s,x,s,.69);
    line(x,s,x,y+6,.69);
    if (down) {
        color(ink,.84);
        tile(x+7,y+.5,r-x-7,2.5);
        color(white);
        line(x+1,s-1.1,r-6,s-1.1,.42);
    }
    color(hot ? amber : back ? pale : ice,hot ? 1 : .82);
    if (back) {
        line(x+16,cy-4,x+12,cy,1.31);
        line(x+12,cy,x+16,cy+4,1.31);
        line(x+12,cy,x+23,cy,1.31);
    } else {
        for (int i=0;i<2;++i) {
            const double a=r-23+5*i;
            line(a,cy-3.72,a+3.72,cy,1.24);
            line(a,cy+3.72,a+3.72,cy,1.24);
        }
        for (int i=0;i<3;++i) tile(x+13+3.45*i,cy-4,1.1,8);
    }
    glPopMatrix();
}

inline void rocker(const instruments::Rect& b, bool down, bool hot=false, bool pressed=false) {
    const double x=b.left+.5*b.width,y=b.top+.5*b.height+(pressed ? 1. : 0.),d=down ? 1 : -1;
    color(hot ? amber : steel,hot ? .25 : .38);
    tile(b.left,b.top,b.width,b.height);
    color(pressed ? white : hot ? amber : ice);
    for (double dir:{-1.,1.}) line(x+dir*3.52,y-d*1.88,x,y+d*1.64,1.37);
}
} // namespace terminal
