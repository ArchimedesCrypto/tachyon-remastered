// SPDX-License-Identifier: LGPL-2.1-or-later
// Full-intensity primitives shared by station rooms and instrument panels.
#pragma once
#include "display.h"
#include "rgb.h"
#include "lettering.h"

namespace station {
using display::Paint;
using display::Point;
using display::arc;
using display::degree;
using display::disk;
using display::facet;
using display::line;
using display::tile;
inline void color(Paint p, double a=1) { glColor4d(p.r,p.g,p.b,a); }
using lettering::caption;
constexpr Paint midnight{.018,.042,.074}, steel{.105,.265,.346}, sea{.075,.673,.871};
constexpr Paint blue{.166,.532,1}, ice{.435,.971,.991}, sand{1,.673,.212}, white{.956,.994,1};
inline Paint mix(Paint a, Paint b, double t) {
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

inline bool picture(GLuint texture,double left,double top,double right,double bottom) {
    if (!texture) return false;
    Draw state;
    glDisable(GL_BLEND);
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D,texture);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glColor4f(1,1,1,1);
    glBegin(GL_QUADS);
    glTexCoord2d(0,0); glVertex2d(left,top);
    glTexCoord2d(1,0); glVertex2d(right,top);
    glTexCoord2d(1,1); glVertex2d(right,bottom);
    glTexCoord2d(0,1); glVertex2d(left,bottom);
    glEnd();
    return true;
}

inline bool backdrop(surface::Map& image, unsigned index) {
    return picture(surface::texture(image,"Room","BAY1",index),0,0,640,480);
}

inline void shimmer(double x, double y, double w, double h, Paint tint, double strength) {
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

inline void arrow(const instruments::Rect& b, bool hot) {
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

} // namespace station
