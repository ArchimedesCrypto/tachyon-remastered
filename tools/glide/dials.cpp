// SPDX-License-Identifier: LGPL-2.1-or-later
// Original flight instruments in logical screen space. The application still owns all readings.
#include "layout.h"
#include <algorithm>
#include <cmath>
#include <vector>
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
constexpr Paint modalPlate{2./255,4./255,94./255}, modalBlue{0,2./255,112./255};
constexpr Paint modalRed{254./255,0,0}, modalAccent{254./255,54./255,32./255};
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
struct Registration {
    Offset shift;
    unsigned sequence=0, age=0;
    bool current() const {
        return sequence && sequence==canopy::cockpitSequence() && age<=2;
    }
} anchor;
unsigned shifted=0;
keychart::Window help;
unsigned lists=0, cells=0, kept=0;
unsigned confirmations=0, exitCells=0, exitRetained=0;

struct Drawing {
    bool moved, wide, ownProjection;
    explicit Drawing(bool fixed=false):moved(!fixed && offset.moved()) {
        wide=!fixed && presentation::wideView() && canopy::cockpitDrawn();
        // A dial may be nested in the last cinematic batch. Restore its
        // caller's lens on exit, even before the full cockpit is ready.
        ownProjection=wide || (!fixed && presentation::wideView() && presentation::camera().cinematic);
        if (!fixed) presentation::camera()={};
        // Captions save their own texture bindings and environment.
        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT |
                     GL_FOG_BIT | GL_LIGHTING_BIT | GL_TRANSFORM_BIT | GL_VIEWPORT_BIT | GL_SCISSOR_BIT);
        // The artwork spans the whole raster. Keep the original 4.5x
        // instrument pitch even when the last panel used an inset clip.
        if (ownProjection) {
            const auto pass=presentation::active.full(wide ? presentation::Pass::Wide : presentation::Pass::Safe);
            glViewport(pass.viewport.x,0,pass.viewport.width,pass.viewport.height);
            glDisable(GL_SCISSOR_TEST);
            glMatrixMode(GL_PROJECTION);
            glPushMatrix();
            glLoadIdentity();
            glOrtho(pass.ortho.left,pass.ortho.right,480,0,-1,1);
            glMatrixMode(GL_MODELVIEW);
        }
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
        if (ownProjection) {
            glMatrixMode(GL_PROJECTION);
            glPopMatrix();
        }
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
        color(modalPlate);
        facet({{200,88},{200,75},{205,70},{300,70},{308,78},{308,88}});
        color(modalBlue);
        tile(205,70,95,.7);
        line(200.5,75,205,70.5,1.1);
        tile(200,75,1,13);
        line(300,70.3,307.8,78,.7);
        return true;
    }
    if (part==keychart::ExitBody) {
        color({.004,.008,.16},.88);
        facet({{200,88},{434,88},{440,94},{440,164},{434,170},{206,170},{200,164}});
        color(modalBlue);
        tile(200,88,234,.7);
        line(434,88.35,439.65,94,.7);
        tile(439.3,94,.7,70);
        tile(200,89,.7,75);
        tile(206,169.3,228,.7);
        line(200.35,164,206,169.65,.7);
        line(434,169.65,439.65,164,.7);
        color(modalRed);
        tile(200,88,108,1.1);
        color(modalAccent,.42);
        tile(210,139,220,.6);
        color(modalBlue);
        facet({{296,147},{300,143},{344,143},{344,157},{340,161},{296,161}});
        color(modalAccent);
        tile(296,148,1,13);
        tile(343,143,1,13);
        color(modalAccent,.6);
        tile(210,151,78,.6);
        tile(352,151,78,.6);
        return true;
    }
    if (part==keychart::Tab) {
        color(modalPlate);
        facet({{120,43},{120,25},{125,20},{232,20},{243,31},{243,43}});
        color(modalBlue);
        line(125,20,232,20,.65);
        color(modalAccent);
        tile(120,26,1.6,17);
        line(120.6,25.6,125.5,20.7,1.6);
        return true;
    }
    color({.008,.024,.043},.925);
    facet({{120,43},{525,43},{530,48},{530,441},{524,447},{125,447},{120,442}});
    color(modalPlate);
    facet({{120,43},{525,43},{530,48},{530,64},{120,64}});
    color(modalBlue);
    tile(120,43,405,.5);
    tile(120,63.5,410,.5);
    color(modalAccent);
    tile(120,43,123,.82);
    tile(120,43,1.6,21);
    for (int row=0;row<30;++row) {
        const double y=65.5+row*12;
        if (row%2==0) {
            color({.123,.255,.322},.24);
            tile(121,y,408,12);
        }
        color(row%5==0 ? modalAccent : cold,row%5==0 ? .85 : .19);
        tile(122.5,y+5.35,row%5==0 ? 2.9 : 1.65,1.1);
    }
    color({.025,.068,.106},.95);
    facet({{120,426},{530,426},{530,441},{524,447},{125,447},{120,442}});
    color(modalBlue,.89);
    tile(120,426,410,.6);
    tile(120,64,.55,378);
    tile(529.45,64,.55,377);
    tile(125,446.45,399,.55);
    color(modalRed);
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
bool instrument(Panel& panel,const TVertexStruct* v,const TColorStruct* c,bool health,int margin=0) {
    return panel.read(v,c,health ? c->aa : 1,640,margin);
}

// The ship is a fixed oblique illustration. Coordinates are local to HULL,
// including its transparent margins. Even-odd contours keep wing slots and
// exhaust bores open. Rasterize the vectors only once per context at 8x
// (4K flight uses 4.5x). Neither damage nor cockpit motion is baked in.
constexpr int density=8;
struct Enamel { unsigned char light,coverage; };
GLuint hullTextures[Mako+1]={};

void illustrate(HullIcon icon,Rect box,int stride,Enamel* image) {
    const int w=box.width*density,h=box.height*density;
    const auto outline=[&](std::initializer_list<Point> path) {
        Point a=*(path.end()-1);
        for (Point b:path) {
            for (int y=0;y<h;++y) {
                const double v=(y+.5)/density;
                if ((v<a.y)==(v<b.y)) continue;
                const double cross=a.x+(b.x-a.x)*(v-a.y)/(b.y-a.y);
                for (int x=0;x<w && x+.5<density*cross;++x)
                    image[y*stride+x].coverage^=255;
            }
            a=b;
        }
    };
    switch (icon) {
    case Orion:
        outline({
            {1.25,15.25},{3,18.25},{3,20.5},{4.5,22},{17.5,22},{18.5,21},{19.5,22},{21.5,22},
            {22.5,21},{31.5,30},{32.75,29.75},{33.75,28},{37.25,28},{38.5,29},{39.75,28.75},{40,24.5},
            {39,23.5},{40,22.5},{40,18.75},{40.5,18},{41.75,18.75},{43.75,17.75},{44.25,15},{47.25,14},
            {49.25,15.75},{50.5,16},{51.5,14},{54.25,16.75},{55,16.5},{54.75,15.25},{52,12.75},{51.75,11.25},
            {47.5,8},{46,8.5},{47,10.5},{46.25,11},{41.75,11},{40.5,10},{38.5,10},{37.25,11},
            {35.25,11},{34.5,10},{29.75,10},{23.5,6},{20.25,6},{19.75,4.25},{16.75,1.25},{16,1.5},
            {16,3.75},{14.75,5},{12.5,5},{11.75,6},{9.5,6},{7.25,7.25},{3.25,11.25},{3,13.75},
        });
        outline({
            {20,6.25},{20,10.25},{18.75,12},{15.5,12},{13.75,13},{11,11.75},{11,9.25},{13.25,7},
            {17.5,5},
        });
        outline({
            {31.5,24},{32,24.75},{31.5,26},{31,25.25},
        });
        break;
    case Poseidon:
        outline({
            {3,7.5},{3,16.25},{2,17.5},{2,20.5},{3,21.75},{3,25.5},{4.5,27},{8.75,26.75},
            {10.25,23},{16.25,23},{20.25,26.75},{22.75,27},{25.5,29},{29.25,29},{30.5,30},{32.5,30},
            {33.75,29},{37.5,29},{38.25,28},{40.75,28.75},{43.25,26},{45.75,26.75},{46.75,25.75},{47.25,20.25},
            {48.5,21},{52.5,21},{54,19.5},{52.75,16.25},{51.25,16},{46.75,11.25},{39.25,8},{34.75,4.25},
            {34.25,4.25},{34,5.5},{36,7.5},{34.75,8},{27.5,4},{25.25,4},{23.5,2},{19.5,1},
            {17.25,3.25},{17,5.75},{15,7.5},{15,9.75},{11.25,10.25},{10.25,11.25},{10.75,12.75},{7.5,16},
            {3.75,7.25},
        });
        outline({
            {29.5,20},{30,20.75},{29.5,22},{29,21.25},
        });
        outline({
            {42.75,21},{43,22.25},{42.5,23},{42,21.75},
        });
        outline({
            {38.75,22.25},{37.75,24},{36.25,23.75},{37.25,22},
        });
        break;
    case Pegasus:
        outline({
            {52,6.5},{51.25,6.25},{50,8.5},{50,10.75},{48.75,11},{45.75,8.25},{41.5,6},{39.25,6},
            {31.5,2},{29.5,2},{29,3.5},{30.75,5.25},{30.75,6},{27.25,6},{26.75,4.25},{22.5,3},
            {21.25,4.25},{20.75,6},{19.25,6.25},{18.25,7.25},{18.75,9},{16.5,9},{14.75,10},{8.75,4.25},
            {6.5,4},{4.25,6.25},{1,12.5},{1,16.5},{4.25,19.75},{7.25,20},{9,21.25},{9,22.75},
            {6.25,25.25},{6,26.5},{6.75,26.75},{9.75,24.25},{11,26.75},{11,29.5},{12.25,30.75},{13,30.5},
            {13,27.25},{15,26.5},{15,23.5},{14,22.75},{14,20.75},{15,18.25},{17.5,18},{18.75,17},
            {22.5,17},{23.75,16},{26.25,16},{28.75,17},{30.5,20},{36.25,20},{38.5,22},{39.75,21.75},
            {40,20.5},{38,18.75},{37.25,15},{42.25,15},{43.5,16},{45.75,16},{47,17.75},{47,21.5},
            {48,22.25},{48,24.5},{49.5,25},{51,21.25},{55,19.5},{54,17.25},{54,13.5},{53,12.25},
            {53,9.5},{52,8.75},
        });
        break;
    case Phoenix:
        outline({
            {1,30.5},{2.75,30.75},{6,24.25},{10.5,20},{11.25,21.75},{14.25,24.75},{15.75,24.75},{16,20.5},
            {15,19.75},{15,17.75},{16.5,16},{17.5,17},{23.75,17},{24.25,18.75},{25.75,18.25},{34.5,26},
            {36.75,25.75},{37.75,24.75},{38,23.5},{36,21.75},{34,17.75},{34.25,16},{36.25,17.75},{37.75,18},
            {41.25,21.75},{43,20.5},{43.5,17},{54.25,22.75},{54.75,22.75},{55,21.5},{53.25,21},{51.75,19.25},
            {50.25,19},{44.75,14.25},{42.5,13},{39.25,13},{33.75,8.25},{28.25,8},{28,6.75},{28.5,6},
            {29.5,7},{31.5,7},{31.75,6.25},{28.25,5},{26.75,3.25},{24.25,3},{21.5,1},{18.5,1},
            {17.75,4},{14.5,4},{13.75,5},{11.25,5.25},{12,6.5},{9.25,9.75},{14.75,7},{15.75,7},
            {17,8.5},{14.75,10},{9.5,11},{8.25,12.25},{9,15.75},{4.25,19.25},{3,21.5},{3,24.25},
            {2,25.5},{2,28.25},
        });
        break;
    case Archangel:
        outline({
            {55,17.5},{47.75,10.25},{45.25,10},{38.75,4.25},{37.25,4},{36.75,2.25},{35.25,1.25},{35.25,2.75},
            {40,7.25},{40,8.75},{38.5,10},{37.5,9},{35.25,9},{28.5,5},{26.5,5},{25.5,6},
            {23,3.75},{22.75,2.25},{21.5,2},{20,3.5},{20.75,5.75},{18,6.5},{17.75,11},{15.25,12},
            {10.5,12},{9.5,13},{8.5,12},{6.25,12},{4,9.75},{4,7.5},{2.25,5.25},{2,7.5},
            {3,8.75},{3,14.25},{0,17},{0,18},{1,18.25},{3.25,23.75},{6.5,26},{8.25,26},
            {9.5,27},{19.5,27},{19.75,26.25},{18,23.25},{18,21.5},{16,18.5},{16.75,18},{21.5,18},
            {23.25,17},{25.5,20},{30.5,20},{31.75,19},{35.5,19},{37.25,16},{40.5,16},{41.5,15},
            {43.75,16},{50.75,22.75},{54.75,19.75},
        });
        break;
    case Cutlass:
        outline({
            {0,16},{0,22},{1,22.25},{1.5,24},{4.5,24},{5.75,22.75},{6,15.75},{6.75,15},
            {8.75,15},{9.5,16},{14.5,16},{15.75,15},{18.25,15},{19.5,16},{21.75,16},{22.25,17.75},
            {24.5,20},{25.75,19.75},{27.5,18},{30,20.25},{30.25,21.75},{31.75,22},{32.25,23.75},{35.25,26.75},
            {36.75,27},{41,31.25},{41.25,32.75},{43.25,34.75},{46.5,35},{47,33.25},{48,32.5},{48,30.5},
            {44,26.75},{44.5,25},{45.5,26},{47.25,26},{49.75,27},{51,28.25},{51.25,29.75},{52.75,30},
            {55.5,33},{58.75,32.75},{60,31.5},{60,28.5},{52,21.75},{50.75,18.25},{48.25,18},{46.75,16.25},
            {45,15.75},{45,14.25},{47.75,14},{49.25,15.75},{51.75,16},{53.25,17.75},{55.5,19},{57.5,19},
            {59.25,17},{62,17},{62,14},{60.25,14},{59.5,13},{56.25,13},{55,11.75},{54.75,9.25},
            {52.5,8},{50.75,8},{49.5,7},{44.75,7},{40.5,4},{35.75,4},{34.5,3},{24.5,3},
            {18.25,6.25},{16.75,9},{13.5,9},{10.75,11},{8.5,11},{6.75,13},{5.25,13.25},{2.75,16},
        });
        outline({
            {22.25,14},{24,14.25},{23.75,16},{22,15.75},
        });
        outline({
            {58.75,29},{59,30.75},{57.75,32},{56.25,32},{55,30.5},{56.25,29},
        });
        outline({
            {45.25,30},{47,31.25},{47,32.75},{44.5,34},{43,32.75},{43,31.75},{44.25,30},
        });
        break;
    case Battleaxe:
        outline({
            {5,22.5},{5,29.5},{6,30.75},{6,33.5},{8.5,36},{9.75,35.75},{11.75,34},{14.5,35},
            {26.25,29},{28.5,29},{29.75,28},{32.25,28},{41.25,37.75},{44.5,38},{45,35.5},{44,34.75},
            {43.75,33.25},{42,32.5},{43.75,31.75},{43,30.25},{43.25,29},{46.25,29},{48.5,30},{51.5,27},
            {53.5,29},{55.5,29},{57,27.5},{55.75,24.25},{54.75,23.25},{53.25,23},{52.75,21.25},{50.75,19.25},
            {46.5,17},{43.25,18},{38.5,14},{36.25,14.75},{35,12.25},{35,10.5},{34,9.25},{34,7.75},
            {34.75,6.25},{33,4.75},{32.75,3.25},{29.5,1},{27.5,1},{25.25,3.25},{23.75,9},{17.25,12.25},
            {17,14.5},{17.75,15.75},{16.25,16.25},{12.25,20.25},{12,21.75},{9.75,24},{8.25,24},{6.5,22},
        });
        outline({
            {31.5,6},{32,6.75},{31.5,8},{31,7.25},
        });
        outline({
            {29.5,15},{31,16.75},{30.5,19},{28,16.5},
        });
        outline({
            {41.5,18},{43.5,20},{45.75,20},{47,22.75},{46.75,24},{45.25,24.25},{43.5,26},{42.5,25},
            {40.75,25},{38.25,24},{37,21.5},{37.25,21},{39.75,20.75},{40,19.25},
        });
        outline({
            {24,19.5},{25.25,19},{26,19.5},{24.75,20},
        });
        outline({
            {36.5,19},{37,19.25},{36.75,21},{36,20.25},
        });
        outline({
            {32.5,20},{33,20.75},{32.75,22},{32,21.25},
        });
        outline({
            {23.75,23.25},{23.75,24},{18.25,26.25},{16.75,28},{12.75,30},{11.25,30},{10,28.75},{10,26.25},
            {11.25,25},{12.75,24.75},{15.25,22},{20.25,22},{21.5,23},
        });
        outline({
            {8,33.5},{9.25,33},{10,33.5},{8.75,34},
        });
        outline({
            {43.75,35},{43.75,35.75},{42.25,36.75},{42,35.25},
        });
        break;
    case Mace:
        outline({
            {0,25},{0,26},{1.25,26.75},{3.5,27},{4.75,26},{7.5,26},{8.25,24},{9.75,24},
            {13.25,32.75},{14.5,34},{17.5,34},{18,31.5},{15.25,26.25},{18.25,24},{21.5,24},{24.5,22},
            {27.25,26.75},{30,26.25},{30,27.75},{28.25,30.75},{30.25,32.75},{31.75,32},{34.25,32},{36.5,34},
            {39.5,34},{40.25,33},{42.25,33},{45.5,36},{47.5,36},{49.75,34.75},{51.25,31},{52.5,32},
            {54.5,32},{55.75,30.75},{56,29.5},{55,28.75},{54.25,26},{55.75,26},{57.5,28},{61.5,28},
            {62.75,26.75},{57,20.5},{57.75,20},{61.75,19.75},{61.75,18.25},{55.75,18},{54.5,17},{52.25,17},
            {48.75,14.25},{47.25,14},{45.75,12.25},{43.25,12},{40.5,10},{38.25,10},{36.5,8},{32.25,8},
            {30.5,6},{27.5,6},{25.25,7.25},{24.25,9},{21.25,8.25},{19.75,11},{17.25,11.25},{13.75,15},
            {12.25,15.25},{13,16.75},{12.75,19},{11.25,19},{9.25,17.25},{8,18.5},{7.75,22},{5.5,22},
        });
        outline({
            {39,17.5},{40.25,17},{41.75,17.75},{42.5,17},{46,19.5},{41.75,20},
        });
        outline({
            {34,18.5},{32.75,20},{29,20.75},{29.25,19},{31.5,19},{32.75,18},
        });
        outline({
            {49,23.75},{49.75,23},{51,23.5},{50.25,24},
        });
        outline({
            {48.75,24},{48.75,24.75},{47.25,25.75},{47,24.25},
        });
        outline({
            {53.25,29},{55,29.25},{54.75,31},{53,30.75},
        });
        outline({
            {44,32.5},{46.25,30},{49,30.25},{48.75,34},{45.75,34},
        });
        outline({
            {41.5,30},{42,30.75},{41.5,32},{41,31.25},
        });
        outline({
            {37,32.5},{38.25,32},{39,32.5},{37.75,33},
        });
        break;
    case Claymore:
        outline({
            {8.25,9.25},{9.25,12.75},{11.25,14.75},{12.75,15},{13,16.25},{11.75,18},{8.5,17},{6.75,19},
            {5.25,19.25},{4.25,20.25},{5.25,22.75},{13.5,31},{15.5,31},{17.75,29.75},{18,26.5},{17,25.5},
            {19.5,23},{20.25,25.75},{23.5,28},{27.75,27},{28,28.75},{27,29.5},{27.25,32.75},{32,37.25},
            {32.25,38.75},{36,43},{39,43},{39,41.25},{40.75,40},{43.75,41.75},{43.75,39.25},{40,36.5},
            {42.5,36},{45.5,34},{46.5,35},{51.5,35},{54.75,33.25},{55,35.75},{53.25,36.25},{53,37.5},
            {55.5,40},{57.75,39.75},{57,38.25},{57.25,36},{59.75,36},{60.25,37.75},{61.75,36.75},{60.75,33.25},
            {58.75,31.25},{57,30.75},{57,27.75},{59.75,26},{63.5,26},{64,24.5},{62.5,23},{60.5,23},
            {59.25,24},{53.25,24},{52,21.25},{51.75,19.25},{49,18.5},{49.75,18},{52.75,17.75},{49.75,11.25},
            {47.5,10},{43.25,10},{41.75,8.25},{37.75,6.25},{36.5,7},{34.25,6},{31.5,3},{26.25,3},
            {23,0},{15,0},{15,3.5},{16,4.5},{14.25,5},{13.25,4.25},{14,5.25},{15,9.75},
            {14.5,10},{11.75,8.25},
        });
        outline({
            {21.5,7},{22,7.75},{21.5,10},{21,9.25},
        });
        outline({
            {25.5,15},{26,16.75},{23.5,20},{23,18.25},
        });
        outline({
            {46.5,21},{49,25.5},{48.75,26},{47.25,26},{46,23.75},
        });
        outline({
            {28,29.25},{29.75,29},{31,30.75},{29.25,31},
        });
        outline({
            {44,30.5},{46,30.25},{45.25,31},
        });
        outline({
            {31.25,31},{32,31.25},{31.75,32},
        });
        outline({
            {50.75,31},{50.75,31.75},{49.25,32.75},{49,31.25},
        });
        outline({
            {37,31.25},{36.75,34},{33.25,33.75},{33.25,33},{34.5,33},{36.25,31.25},
        });
        break;
    case Warhammer:
        outline({
            {4.25,5.25},{5,6.5},{4,8.5},{5,9.75},{5,13.25},{4,15.75},{2,17.5},{2,21.5},
            {3,22.25},{3,24.5},{6.5,25},{8.25,24},{10.25,25.75},{11.75,26},{12.75,27.75},{11.75,29},
            {9.5,29},{9.25,29.75},{12.5,32},{14.75,32},{15.5,33},{23.5,33},{24.75,32},{30.25,32},
            {32.75,33},{35.25,35.75},{36.75,36},{38.5,38},{43.5,38},{44.75,37},{48.5,37},{50.75,35.75},
            {53,33.5},{53,29.5},{52,28.75},{52,27.25},{54.5,27},{55.75,26},{57.5,26},{58.75,25},
            {60.5,25},{63,22.5},{62.5,19},{60.5,19},{59.25,20},{56.5,20},{55.25,21},{52.5,21},
            {51.25,22},{49.5,21},{47.25,21},{46.25,17.25},{51.75,16.75},{54,14.5},{53.75,12.25},{49.5,9},
            {47.25,9},{44.5,7},{41.25,7},{39.75,5.25},{38.25,5},{36.75,3.25},{32.5,1},{31.25,1.25},
            {34,5.5},{32.5,7},{30.75,5.25},{27.25,5},{24.75,2.25},{22.25,2},{21.5,1},{20.5,1},
            {18.75,3},{17.25,3.25},{17,4.75},{15.25,6.25},{14,8.5},{14.25,9.75},{16,10.75},{15.5,14},
            {14.5,13},{12.25,13},{9,9.75},{7.75,6.25},{5.5,5},
        });
        outline({
            {17,21.75},{18.75,21},{20.5,23},{23.5,23},{25.25,22},{29,24.5},{26.5,25},{23.25,27},
            {20.5,27},{19.75,28},{17.75,28},{17,27.25},
        });
        outline({
            {13,22.5},{14.25,22},{15,22.5},{13.75,23},
        });
        break;
    case Mako:
        outline({
            {6.25,3.25},{6,6.5},{7,7.75},{7.25,10.75},{9.25,12.75},{10.75,13},{13.25,15.75},{16,16.5},
            {13.25,18},{10.75,18},{9.25,17.25},{5.75,20},{4.25,20.25},{2.25,22.25},{2.25,23.75},{4.25,25.75},
            {5.75,26},{8.25,28.75},{14.5,32},{16.25,32},{20.5,34},{22.5,34},{24.75,32.25},{16,23.75},
            {16,22.25},{21.5,22},{22.25,21},{23.75,21},{23.75,21.75},{22,23.5},{22,24.5},{22.75,24.75},
            {24.75,23.75},{28.5,20},{30.5,22},{33.25,22},{34.5,23},{36.75,23},{42.25,28.75},{43.75,28.75},
            {44,26.5},{41,20.75},{42.25,19},{46,18},{46,17},{42.5,14},{40.75,14},{39.5,13},
            {37.75,13},{35.25,12},{35,7.5},{33.75,6.25},{27.5,3},{24.75,3},{23.5,2},{14.75,2},
            {13.5,1},{11.25,1},{11,0},{10,0},{8.75,2},{7.25,2.25},
        });
        outline({
            {12,8.25},{13.25,8},{14,8.5},{12.75,9},
        });
        break;
    }

    // Light the bevel from upper left. The edge stays inside the stencil.
    const bool heavy=icon>=Cutlass && icon<=Warhammer;
    for (int y=0;y<h;++y) for (int x=0;x<w;++x) {
        const int i=y*stride+x;
        const bool lip=x<3 || y<3 || !image[i-3*stride-3].coverage;
        const bool shadow=x+3>=w || y+3>=h || !image[i+3*stride+3].coverage;
        image[i].light=lip ? (heavy ? 125 : 212) : shadow ? 34 : heavy ? 49 : 86;
    }
    // Tapered ribs with a narrow polished ridge, recessed seam and a
    // shaded flank. Widths are full widths perpendicular to the spine.
    const auto rib=[&](double x,double y,double u,double v,double start,double end,double light) {
        const double dx=u-x,dy=v-y,len=std::sqrt(dx*dx+dy*dy);
        const double pad=(std::max)(start,end)*.5;
        const int l=(std::max)(0,int(((std::min)(x,u)-pad)*density));
        const int t=(std::max)(0,int(((std::min)(y,v)-pad)*density));
        const int r=(std::min)(w,int(((std::max)(x,u)+pad)*density+1));
        const int b=(std::min)(h,int(((std::max)(y,v)+pad)*density+1));
        for (int row=t;row<b;++row) for (int col=l;col<r;++col) {
            const double a=(col+.5)/density-x,c=(row+.5)/density-y;
            const double s=(dx*a+dy*c)/(len*len);
            if (s<0 || s>1) continue;
            const double width=start+(end-start)*s;
            const double dist=(dx*c-dy*a)/len;
            if (width<=0 || 2*std::fabs(dist)>width) continue;
            const double q=dist/width+.5;
            const double crest=(std::max)(0.,1-std::fabs(q-.33)*8);
            const double value=q>.94 ? .18 : .27+.50*(1-q)+.38*crest;
            image[row*stride+col].light=(unsigned char)(std::min)(255.,value*light);
        }
    };
    const auto jet=[&](double x,double y,double radius) {
        for (int row=0;row<h;++row) for (int col=0;col<w;++col) {
            const double dx=((col+.5)/density-x)/radius,dy=((row+.5)/density-y)/radius;
            const double d=dx*dx+1.6*dy*dy+.55*dx*dy;
            if (d<=1) image[row*stride+col].light=d<.48 ? 19 : dy<0 ? 224 : 103;
        }
    };
    switch (icon) {
    case Orion: // Scythe around a deep port opening, straight starboard boom.
        rib(3,14,17,3,6,1,223);
        rib(4,14,17,19,10,5,195);
        rib(5,20,23,18,3,5,255);
        rib(23,12,48,13,7,3,176);
        rib(46,8,55,16,4,1,242);
        rib(22,7,43,17,4,5,212);
        rib(16,13,35,26,7,3,246);
        rib(22,6,34,23,3,10,221);
        rib(24,19,39,22,4,2,255);
        rib(24,21,33,30,2,1,208);
        for (int j=0;j<3;++j) {
            rib(6+j*3,15,8+j*3,18,1,1.8,252);
            rib(29+j*4,23,32+j*4,28,2,1,234);
        }
        break;
    case Poseidon: // Split delta, upturned outer fins, four aft drives.
        rib(4,21,21,9,8,7,193);
        rib(3,7,6,27,1,5,255);
        rib(9,22,18,11,2,6,246);
        rib(19,9,20,22,4,5,192);
        rib(34,5,54,19,1,4,214);
        rib(24,7,50,19,6,4,181);
        rib(20,2,38,21,8,16,229);
        rib(17,3,31,18,3,2,255);
        rib(28,5,40,18,1,3,255);
        rib(24,17,30,24,5,8,234);
        rib(30,20,41,20,4,5,255);
        for (int j=0;j<4;++j) {
            rib(29+j*5,21,25+j*5,26,3.5,4,216);
            jet(25+j*5,26,1.9);
        }
        break;
    case Pegasus: // Broad swept port pod, stepped bridge, forked tips.
        rib(2,15,8,4,5,3,218);
        rib(7,5,14,17,6,13,255);
        rib(2,16,14,17,2,5,255);
        rib(12,11,12,31,4,0,240);
        rib(15,16,23,4,5,1,216);
        rib(18,13,30,8,8,4,255);
        rib(22,8,38,18,7,4,213);
        rib(28,7,40,22,3,1,255);
        rib(29,2,47,14,1,9,255);
        rib(32,9,47,14,2,2,228);
        rib(52,5,49,24,1,4,232);
        rib(46,12,55,19,3,4,255);
        break;
    case Phoenix: // Two open crescents and narrow swept-back vanes.
        rib(1,31,11,15,0,4,251);
        rib(9,10,17,4,1,3,245);
        rib(10,14,22,10,5,6,221);
        rib(9,11,15,25,1,4,233);
        rib(18,3,36,25,7,3,199);
        rib(14,5,28,16,2,7,178);
        rib(18,12,35,26,2,1,255);
        rib(18,2,27,7,3,2,254);
        rib(29,9,42,20,3,5,207);
        rib(34,10,55,22,3,.4,213);
        break;
    case Archangel: // Cup-shaped port wing, long diagonal starboard blade.
        rib(3,9,15,25,2,12,193);
        rib(2,17,17,24,7,5,201);
        rib(2,21,15,27,1,3,255);
        rib(16,13,18,27,1,2,255);
        rib(10,19,23,7,4,8,217);
        rib(21,3,38,14,3,8,223);
        rib(16,14,36,13,3,6,174);
        rib(24,16,37,15,3,2,255);
        for (int j=0;j<4;++j) jet(26+j*3,18-j*.35,1.4);
        rib(35,2,54,18,.4,2,231);
        rib(39,9,52,21,5,6,211);
        rib(39,11,49,21,2,1,255);
        break;
    case Cutlass: // Slender crossbar over two long hollow nacelles.
        rib(0,19,28,5,2,7,158);
        rib(2,16,4,23,3,5,153);
        rib(29,5,62,15,6,2,151);
        rib(42,9,57,18,3,2,123);
        rib(25,4,40,22,8,14,156);
        rib(20,12,30,5,6,6,155);
        rib(30,9,43,18,3,6,171);
        rib(34,22,41,15,6,5,206);
        rib(35,22,45,31,6,6,155);
        rib(44,18,57,29,6,5,148);
        for (int j=0;j<3;++j) rib(9+j*3,11-j,10+j*3,15-j,2,2,151);
        jet(45,31.5,3.2); jet(57,29.5,3);
        break;
    case Battleaxe: // Raised cab, triangular outriggers, single central lance.
        rib(6,27,27,7,1,6,145);
        rib(6,23,9,34,3,4,167);
        rib(9,33,29,24,2,6,184);
        rib(29,5,56,25,5,2,138);
        rib(47,19,49,28,4,5,167);
        rib(17,19,29,3,6,10,138);
        rib(28,1,31,13,5,9,154);
        rib(22,15,42,35,3,6,192);
        rib(30,12,40,30,3,5,118);
        jet(9,33,2.1); jet(43,36,2.5); jet(55,26,2);
        break;
    case Mace: // Canted outriggers and transverse tail over a nozzle cluster.
        rib(0,25,29,9,1,7,156);
        rib(9,18,15,33,2,4,178);
        rib(13,24,29,19,3,5,192);
        rib(27,8,61,20,5,1,120);
        rib(35,8,62,27,4,3,171);
        rib(20,10,30,21,4,9,150);
        rib(28,7,39,21,8,6,151);
        rib(30,31,37,24,2,9,169);
        rib(35,17,47,30,4,9,166);
        rib(36,22,51,21,4,2,195);
        jet(38,32,2); jet(47,32,4); jet(54,30,2.3);
        break;
    case Claymore: // Box wing and paired, staggered, double-boom tail.
        rib(6,23,18,14,2,5,156);
        rib(7,23,16,29,3,6,133);
        rib(9,10,24,15,3,6,197);
        rib(16,15,24,26,2,5,221);
        rib(17,1,24,16,4,9,168);
        rib(18,1,37,13,3,12,223);
        rib(27,4,37,12,4,4,255);
        rib(37,7,52,15,2,4,157);
        rib(40,13,56,31,7,3,184);
        rib(28,14,41,31,12,5,189);
        rib(27,30,41,41,1,6,159);
        rib(48,18,59,35,3,7,183);
        rib(53,26,64,24,2,1,182);
        rib(35,34,46,31,3,2,245);
        jet(36,30,2.6); jet(50,29,2.5);
        jet(41,41,3.7); jet(59,36,3.6);
        break;
    case Warhammer: // Bulky stepped spine, curled left fin and swept tailplane.
        rib(3,21,23,17,6,9,132);
        rib(5,6,14,26,2,4,162);
        rib(16,8,31,18,6,12,138);
        rib(9,30,38,28,1,7,153);
        rib(37,28,62,20,7,3,155);
        rib(33,3,52,16,1,4,164);
        rib(34,8,50,32,10,6,134);
        rib(20,2,36,20,4,13,168);
        rib(30,8,41,33,4,10,143);
        rib(29,27,42,35,3,4,171);
        for (int j=0;j<3;++j) rib(40+j*4,24,46+j*3,33-j,2,2,190);
        rib(37,37,52,34,1,2,140);
        break;
    case Mako: // Open cheek, swept lower wing, three cooling louvers.
        rib(7,4,15,14,3,2,187);
        rib(8,3,28,12,5,8,183);
        rib(16,2,34,8,2,4,217);
        rib(20,2,34,12,2,2,255);
        rib(10,20,27,17,6,4,167);
        rib(4,21,24,33,5,1,152);
        rib(7,19,17,28,4,8,181);
        rib(21,24,31,12,.5,2,167);
        for (int j=0;j<3;++j) rib(29+j*4,18+j,36+j*5,12+j*2,2,1,195);
        rib(29,20,40,21,1,2,254);
        rib(38,20,44,28,2,1,191);
        break;
    }
}

bool prepareHull(HullIcon icon,Rect box) {
    auto& texture=hullTextures[icon];
    if (texture) return true;
    glGenTextures(1,&texture);
    if (!texture) return false;
    const int stride=box.width*density>512 ? 1024 : 512;
    std::vector<Enamel> image(stride*512);
    illustrate(icon,box,stride,image.data());
    glPushAttrib(GL_TEXTURE_BIT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glBindTexture(GL_TEXTURE_2D,texture);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glTexImage2D(GL_TEXTURE_2D,0,GL_LUMINANCE8_ALPHA8,stride,512,0,
                 GL_LUMINANCE_ALPHA,GL_UNSIGNED_BYTE,image.data());
    GLint width=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&width);
    glPopClientAttrib();
    glPopAttrib();
    if (width!=stride) {
        glDeleteTextures(1,&texture);
        texture=0;
        return false;
    }
    return true;
}

// A strip between two cubic Beziers. Only GalSpan's continuous ring has
// a dark outer bevel and a highlight that peaks at the center of each arc.
struct Curve {
    Point a,b,c,d;
    Point at(double t) const {
        const double s=1-t;
        const auto blend=[&](double w,double x,double y,double z) {
            return s*s*s*w+3*s*t*(s*x+t*y)+t*t*t*z;
        };
        return {blend(a.x,b.x,c.x,d.x),blend(a.y,b.y,c.y,d.y)};
    }
};

void shieldArc(const Panel& panel,HullIcon icon,bool front) {
    const auto vertex=[&](Point p,double value) {
        const auto& c=panel.signal;
        glColor4d(c.r*value,c.g*value,c.b*value,panel.alpha);
        glVertex2d(panel.box.left+p.x,panel.box.top+p.y);
    };
    const auto band=[&](Curve outer,Curve inner,bool polished=false) {
        for (int layer=0;layer<=(polished ? 1 : 0);++layer) {
            glBegin(GL_TRIANGLE_STRIP);
            for (int j=0;j<=64;++j) {
                const double t=j/64.;
                const Point a=outer.at(t),b=inner.at(t);
                if (polished) {
                    const double k=.14+.36*std::sin(t*degree*180);
                    const Point m{a.x*.62+b.x*.38,a.y*.62+b.y*.38};
                    if (!layer) { vertex(a,.48*k); vertex(m,.56*k); }
                    else { vertex(m,.86*k); vertex(b,k); }
                } else { vertex(a,.59); vertex(b,.64); }
            }
            glEnd();
        }
    };
    if (icon==Mako) {
        if (front) {
            band({{1.8,25.6},{-0.3,19.9},{0.4,13.7},{5.7,8.8}},{{10.5,24.4},{7.8,18.8},{7,14},{12.8,12}});
            band({{7.7,7.6},{16.8,0.3},{30.9,-0.3},{46,1.7}},{{12.9,8.6},{22,3.2},{32,2.6},{45.9,4.8}});
            band({{50.1,2.6},{62.1,4.8},{76.1,10.8},{83.9,17.3}},{{47.8,4.8},{58.8,7.6},{70,13.2},{75.3,18}});
        } else {
            band({{0.2,9.7},{9,21.3},{25.6,29.7},{43.4,34.4}},{{10.1,7.7},{20.1,14.8},{30.1,19.7},{44.5,22.3}});
            band({{46.4,34.9},{69.4,40},{89.3,35.3},{95.7,19.7}},{{46.5,22.4},{61.8,24.3},{72.4,20.9},{77.6,14.3}});
            band({{94.8,16.5},{94.3,9.5},{90.9,4.5},{86.6,0.5}},{{78.5,12.3},{79,8.1},{78.6,5},{75.1,2.6}});
        }
    } else if (icon<Cutlass) {
        // Orion and Archangel use the wider outside lip.
        if (icon==Orion || icon==Archangel) {
            if (front) band({{0,29},{-1,-3.6},{63.2,-11.2},{82,19.1}},{{11.3,27.4},{9.1,2.3},{60,-3.9},{74.1,20}},true);
            else band({{0.2,11.3},{10.6,44.3},{89.3,41.3},{84.3,0.5}},{{12.7,8.5},{20.2,29.6},{77.8,27.7},{74.2,0.4}},true);
        } else {
            if (front) band({{0.6,29.4},{-0.2,-2.5},{63,-10.1},{81.6,19}},{{10.8,27.2},{9.4,2},{59.7,-4.1},{74.4,19.8}},true);
            else band({{1.4,11.8},{10.7,43.2},{88.9,40.3},{83.4,0.6}},{{12.9,8.9},{20.2,29.7},{77.8,27.7},{74.7,0.3}},true);
        }
    } else {
        // Bora's belt turns away at the left and back at the right.
        // The narrow end plates are foreshortened, not circular sectors.
        const auto plate=[&](Point a,Point b,Point c,Point d,double light) {
            glBegin(GL_TRIANGLE_STRIP);
            vertex(a,light); vertex(d,light*.94);
            vertex(b,light); vertex(c,light*.94);
            glEnd();
        };
        if (front) {
            plate({1.6,31.3},{5.3,26.3},{7.8,42},{2.2,36.1},.66);
            plate({0,23.7},{2.3,14.6},{5,25.1},{1.6,31.3},.75);
            plate({2.7,14.4},{8.3,9.4},{10.5,19.9},{5.3,24.9},.72);
            plate({8.4,8.9},{16.1,5},{18.3,14.9},{10.6,19.2},.76);
            plate({16.4,4.7},{25.4,1.5},{26.6,11.2},{18.7,14.3},.84);
            plate({26.9,1.5},{35.9,0},{36,9.8},{27.5,11},.88);
            plate({37,0},{46.5,0},{46.6,9.6},{37,9.6},.89);
            plate({48,0},{57.9,1.1},{56.6,10.9},{47.5,9.3},.87);
            plate({59.2,1.3},{69.2,4.3},{67.8,15},{59,10.9},.72);
            plate({70.6,4.6},{79,8.7},{77.1,20.3},{69.4,14.5},.70);
        } else {
            plate({0,25.8},{14.6,32.8},{15.4,47.1},{2,40},.72);
            plate({15.7,33.5},{34.1,36.4},{33.5,51},{16.8,48},.60);
            plate({35,36.9},{53.1,35.9},{52.1,50.5},{35,51},.49);
            plate({54.6,35.6},{70.1,31.5},{67.3,46.3},{53,50.4},.47);
            plate({70.5,30.6},{80,22},{77.8,37.2},{67.5,45.6},.60);
            plate({80,22},{84,14.4},{81,29.8},{77.8,37.2},.56);
            plate({73.6,0},{82,7.1},{84,14.4},{71.4,12},.68);
            glBegin(GL_TRIANGLES);
            vertex({71.4,12},.65); vertex({84,14.4},.68); vertex({80,22},.54);
            glEnd();
        }
    }
}

void shields(const Panel* p,HullIcon icon) {
    const auto& b=p->box;
    const double u=double(b.width*density)/(b.width*density>512 ? 1024 : 512);
    const double v=double(b.height*density)/512;
    glPushAttrib(GL_TEXTURE_BIT | GL_ENABLE_BIT);
    glEnable(GL_TEXTURE_2D);
    glBindTexture(GL_TEXTURE_2D,hullTextures[icon]);
    glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
    glColor4d(p->signal.r,p->signal.g,p->signal.b,p->alpha);
    glBegin(GL_TRIANGLE_STRIP);
    glTexCoord2d(0,0); glVertex2i(b.left,b.top);
    glTexCoord2d(u,0); glVertex2i(b.right(),b.top);
    glTexCoord2d(0,v); glVertex2i(b.left,b.bottom());
    glTexCoord2d(u,v); glVertex2i(b.right(),b.bottom());
    glEnd();
    glPopAttrib();
    shieldArc(p[1],icon,true);
    shieldArc(p[2],icon,false);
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
    case Shields: shields(p,ship->icon); break;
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
    if (g==Shields && !prepareHull(ship->icon,p->box)) return false;
    Drawing state;
    boraGauge(g,p,n,ship);
    boraActive=true;
    if (g==Backing && offset.moved()) ++shifted;
    seen|=1u<<g;
    ++calls[g];
    return true;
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
    if (g==Shields && !prepareHull(Mako,p->box)) return false;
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
    case Shields: shields(p,Mako); break;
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
    if (!presentation::remastered()) return false;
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
    if (key.height == 16 && (seen & (1u << Backing))) {
        const unsigned before=lettering::retainedCells();
        const bool ok=lettering::draw(key,v,c,uv,count,offset,canopy::courierView(),
                                     boraActive ? lettering::BoraFlight : lettering::Flight);
        if (lettering::retainedCells()!=before) canopy::fallback("unsupported flight text cell");
        return ok;
    }
    if (const auto* shield=profile(key)) canopy::shieldProfile(shield->icon);
    else if (key.tag==courier::profile && courier::supported(key)) canopy::shieldProfile(Mako);
    if (canopy::courierView()) return courierDraw(key,v,c,count);
    if (boraActive || (!seen && bora::supported(key))) return boraDraw(key,v,c,count);
    if (count > 20) return false;
    const auto* ship=profile(key);
    const Sheet id = ship && ship->icon<Cutlass ? Ship : sheet(key);
    if (id == None) return false;
    Panel p[10];
    for (long i = 0; i < count/2; ++i)
        if (!instrument(p[i],v+2*i,c+2*i,ship!=nullptr,Offset::sway)) return false;
    const bool anchored=(seen & (1u << Backing))!=0;
    Gauge g=offset.normalize(id,p,count/2,anchored,Offset::sway);
    if (!anchored && !g && id==Dial && count==2 && p->box.width==129 &&
        p->box.height==87 && black(p,1) && canopy::cockpitDrawn())
        canopy::fallback("radar displacement");
    if (g==Backing) {
        anchor={offset,canopy::cockpitSequence(),0};
    } else if (!anchored && anchor.current()) {
        // Require an exact secondary group in the same cockpit before
        // admitting text. A borrowed registration never resets its age.
        g=anchor.shift.normalize(id,p,count/2,true);
        if (g!=Sight && g!=Shields && g!=Port) return false;
        offset=anchor.shift;
        seen|=1u<<Backing;
    }
    if (!g || (seen & (1u << g)) || (g != Backing && !(seen & (1u << Backing)))) return false;
    constexpr unsigned housingParts = (1u << Port) | (1u << Starboard);
    if (g == Starboard && !(seen & (1u << Port))) return false;
    if (g >= Rims && (seen & housingParts) != housingParts) return false;
    if (g == Meters && !(seen & (1u << Fields))) return false;
    if (g==Shields && !prepareHull(ship->icon,p->box)) return false;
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
    if (anchor.sequence && ++anchor.age>2) anchor={};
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
    anchor={};
    help={};
    lists=cells=kept=0;
    confirmations=exitCells=exitRetained=0;
    lettering::release();
    for (auto& texture:hullTextures) {
        if (texture) glDeleteTextures(1,&texture);
        texture=0;
    }
    frames = seen = shifted = 0;
    boraActive=false;
    offset={};
    for (auto& n : calls) n = 0;
}
} // namespace dials
