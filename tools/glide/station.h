// SPDX-License-Identifier: LGPL-2.1-or-later
// Full-intensity primitives shared by station rooms and instrument panels.
#pragma once
#include "display.h"
#include "rgb.h"
#include "layout.h"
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
// Station tubes: one green phosphor, slate blueprint film and the small lamps.
constexpr Paint phosphor{.157,.91,.22}, emerald{.055,.47,.15}, limeHot{.8,1,.47}, crtDark{.008,.03,.018};
constexpr Paint slate{.235,.24,.4}, draft{.47,.46,.71}, draftHot{.74,.76,.98}, dust{.42,.45,.5};
constexpr Paint ember{1,.17,.05}, amberLamp{1,.6,.2}, coolLamp{.78,.93,.9}, neon{.3,.98,.58};
struct RoomPalette { Paint bed, glow, ink, hot; };
constexpr RoomPalette greenRoomPalette{crtDark,emerald,phosphor,limeHot};
constexpr RoomPalette spanRoomPalette{{.012,.025,.042},{.10,.29,.40},{.39,.72,.88},{.79,.96,1}};
constexpr RoomPalette boraRoomPalette{{.039,.024,.009},{.46,.24,.043},{.96,.61,.17},{1,.87,.48}};
constexpr RoomPalette vegasRoomPalette{crtDark,emerald,{.31,.97,.48},{1,.84,.22}};
constexpr RoomPalette dispatchRoomPalette{{.022,.015,.059},{.28,.15,.59},{.32,.84,.98},{.82,.85,1}};
constexpr RoomPalette quarantineRoomPalette{{.007,.023,.009},{.036,.37,.12},{.46,.88,.15},{.86,1,.46}};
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

struct Backdrop {
    // Source dimensions stay fixed. The viewport scales both plates.
    surface::Map centered{2880,2160}, wide{3840,2160};
    void release() {
        surface::release(centered);
        surface::release(wide);
    }
};

inline bool backdrop(Backdrop& image, unsigned index) {
    using namespace presentation;
    const GLuint texture=active.wide ? surface::texture(image.wide,"RoomWide","BAY2",index) : 0;
    if (!texture)
        return picture(surface::texture(image.centered,"Room","BAY1",index),0,0,640,480);

    // Only the static picture may extend past the safe viewport.
    const auto pass=active.full(Pass::Wide);
    const auto& v=pass.viewport;
    const auto& o=pass.ortho;
    glPushAttrib(GL_SCISSOR_BIT|GL_TRANSFORM_BIT|GL_VIEWPORT_BIT);
    glViewport(v.x,v.y,v.width,v.height);
    glDisable(GL_SCISSOR_TEST);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    glOrtho(o.left,o.right,o.bottom,o.top,-1,1);
    glMatrixMode(GL_MODELVIEW);
    widePlate=picture(texture,o.left,o.top,o.right,o.bottom);
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glPopAttrib();
    return widePlate;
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

// The original pointer: a hollow neon kite and the round pilot light behind it.
inline void arrow(const instruments::Rect& b, bool hot, Paint normal=neon, Paint highlight=sand) {
    Draw state;
    glPushMatrix();
    glTranslated(b.left,b.top,0);
    constexpr Point rim[]={{.6,.6},{16.6,8.5},{16.6,13.4},{13.9,16.6},{8.5,16.6}};
    constexpr Point hole[]={{5.3,5.3},{12.3,9.1},{12.4,11.5},{11.5,12.4},{9.1,12.3}};
    const auto ribbon=[&](double inset) {
        glBegin(GL_TRIANGLE_STRIP);
        for (int i=0;i<=5;++i) {
            const Point o=rim[i%5], h=hole[i%5];
            glVertex2d(o.x+(o.x-9)*inset,o.y+(o.y-9)*inset);
            glVertex2d(h.x-(h.x-10)*inset,h.y-(h.y-10)*inset);
        }
        glEnd();
    };
    color(crtDark,.86);
    ribbon(.1);
    disk(18.4,18.4,3.45,3.45);
    color(hot ? highlight : normal);
    ribbon(0);
    disk(18.4,18.4,2.75,2.75);
    color(hot ? white : mix(normal,white,.6),.62);
    line(1.4,1.2,15.8,8.3,.5);
    disk(17.7,17.6,.8,.8);
    glPopMatrix();
}

} // namespace station
