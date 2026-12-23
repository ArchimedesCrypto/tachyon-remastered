// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cmath>
#include "plates.h"

namespace canopy {
enum Result { Original, Staging, Displayed };
enum Layer { NoLayer, Overhead, Sill, Console, Window, Foot };
struct View {
    uint64_t tag;
    unsigned width, height;
    long triangles;
    double left, top, right, bottom;
};

// The forward-view layers share a fixed depth. Their screen bounds move
// together under steering and roll, with distinct parallax.
constexpr View parts[] = {
    {0x9e8ac1fefffd030bULL, 64,64,8, 169.0,1.0,459.2,32.2},
    {0xc2bc939a6335788fULL,128,32,4, 1.0,412.4,639.0,479.0},
    {0x3b7b330e3c967833ULL,128,64,13,180.2,352.8,453.3,479.0},
    {0xd74377f194bdcc74ULL,256,128,15,1.0,1.0,639.0,462.4},
    {0xbeb82d9bc38fdf88ULL,64,64,6,206.0,479.0,427.0,479.0}
};

struct Motion {
    double x=0, y=0, roll=0, lower=0, upper=0;
    double shiftY=0;
    bool extended=false, partial=false;
    // A brief whole-pixel kick moves both solid bands together. Test all
    // observable layers before attributing any of the motion to a kick.
    bool proposed=false, kick=false;
    double kickX=0, kickY=0;
    double consoleX() const { return kick ? x : (x-roll)/1.91; }
    double consoleY() const { return .53*y+.47*shiftY; }
    // Banking lifts one end of the trim and lowers the other. The visible
    // trim starts at the higher end, while the console stops at the lower.
    double lowerEdge(double side) const {
        if (kick) return std::fmin(0.,2.085+y);
        return std::fmin(0.,1.72+consoleY()+side*.14*std::fabs(roll));
    }
    bool moving() const {
        return std::fabs(x)>.25 || std::fabs(y)>.25 || std::fabs(roll)>.25 || shiftY!=0;
    }
    Layer next(Layer previous) const {
        if (previous==Console) return extended ? Foot : Window;
        if (previous==Foot) return Window;
        return Layer(previous+1);
    }

    bool topology(Layer section, long expected, long count) {
        if (section==Sill) {
            partial=count==6 && y< -1.26 && y> -5.6;
            extended=partial || (count==8 && (y < -3. || (proposed && kickY<=-3)));
            if (extended) return true;
        }
        if (section==Foot) return extended && count==(partial ? 3 : 6);
        if (section==Console && extended) return count==(partial ? 13 : 11);
        return count==expected;
    }

    // The sloping sides of the overhead band intersect the upper clip
    // plane. Their separation varies with pitch, even in a bank. The
    // difference between two lateral motions isolates the roll component.
    bool observe(Layer section, double l, double t, double r, double b) {
        if (section==Overhead) {
            const double dx=(l+r)*.5;
            const double dy=(r-l)/4.10;
            kickX=std::round(dx);
            kickY=std::round(b);
            kick=false;
            proposed=std::fabs(kickX)<=6 && std::fabs(kickY)<=6 &&
                (std::fabs(kickX)>=2 || std::fabs(kickY)>=2) &&
                std::fabs(dx-kickX)<.16 && std::fabs(b-kickY)<.12 &&
                std::fabs(dy-.925*kickY)<.12;
            if (std::fabs(dx)>20 || std::fabs(dy)>6.5 || std::fabs(t)>.15 ||
                (!proposed && b-dy<-.24) || b-dy>.98) return false;
            x=dx;
            y=dy;
            upper=b-dy;
            lower=roll=shiftY=0;
            extended=partial=false;
            return true;
        }
        if (section==Sill) {
            lower=.56*y-t;
            // A simultaneous one-pixel movement of the entire cockpit
            // does not have the pitch parallax of a normal control input.
            // Keep the observation provisional until the console agrees.
            proposed=proposed && std::fabs(t-kickY)<.12 && !partial &&
                extended==(kickY<=-3);
            if (!proposed && (lower<-.77 || lower>2.1)) return false;
            t=0;
        } else if (section==Console) {
            if (proposed && std::fabs(l-kickX)<.12 && std::fabs(r-kickX)<.12 &&
                std::fabs(t-kickY)<.12 && std::fabs(b-std::fmin(0.,2.085+kickY))<.13) {
                kick=true;
                x=kickX;
                y=shiftY=kickY;
                roll=0;
                return true;
            }
            if (lower<-.77 || lower>2.1 || upper<-.24) return false;
            const double lean=x-1.91*(l+r)*.5;
            const double residual=t-.53*y;
            const double step=residual>.32 ? 1 : residual<-.32 ? -1 : 0;
            if (std::fabs(lean)>8.7 || std::fabs(l+r)>14 || std::fabs(l-r)>.42 ||
                std::fabs(upper-.093*std::fabs(lean))>.30 ||
                std::fabs(residual-.47*step)>.32 ||
                std::fabs(lower+.44*step-.157*std::fabs(lean))>.32) return false;
            roll=lean;
            shiftY=step;
            l-=consoleX(); r-=consoleX(); t-=consoleY();
            if (extended && !partial) b-=lowerEdge(1);
        } else if (section==Foot) {
            // At the clipping boundary, only the left or right end of
            // the narrow strip intersects the viewport.
            if (partial) {
                // Bounds are offsets from a 221-unit interval. At first
                // contact a corner may cover less than one logical pixel.
                const double left=l-consoleX(), right=r-consoleX();
                return extended && t>=-2.35 && t<.04 &&
                    std::fabs(t-lowerEdge(-1))<.75 && std::fabs(b)<.1 &&
                    l-r<=221. && ((std::fabs(left)<6 && right<=1) ||
                                  (std::fabs(right)<6 && left>=-1));
            }
            return extended && std::fabs(l-consoleX())<6 && std::fabs(r-consoleX())<6 &&
                   t<.04 && std::fabs(t-lowerEdge(-1))<.4 && std::fabs(b)<.1;
        } else if (section==Window) {
            if (kick) b-=y-.275*x;
            else b-=.77*y+.23*shiftY-.175*x+.52*roll;
        } else return false;
        return std::fabs(l)<.65 && std::fabs(t)<.65 &&
               std::fabs(r)<.65 && std::fabs(b)<.65;
    }
};

struct Extent {
    double l=640,t=480,r=0,b=0;
    template<class Triangle>
    bool measure(const Triangle* v, long count) {
        if (!v || count<1 || count>64) return false;
        for (long j = 0; j < count; ++j) {
            const auto& tri = v[j];
            if (tri.az != 1 || tri.bz != 1 || tri.cz != 1) return false;
            const double x[]={tri.ax,tri.bx,tri.cx}, y[]={tri.ay,tri.by,tri.cy};
            for (int n=0;n<3;++n) {
                if (!(x[n]>=0 && x[n]<=640 && y[n]>=0 && y[n]<=480)) return false;
                if (x[n]<l) l=x[n];
                if (x[n]>r) r=x[n];
                if (y[n]<t) t=y[n];
                if (y[n]>b) b=y[n];
            }
        }
        return true;
    }
};

template<class Triangle>
Layer layer(const materials::Key& k, const Triangle* v, long count, bool write, bool blend,
            Motion* active=nullptr) {
    if (!v || k.format != 5 || k.palette != 0x4d118319 || write == blend) return NoLayer;
    Motion still;
    Motion& motion=active ? *active : still;
    for (unsigned i = 0; i < sizeof(parts)/sizeof(parts[0]); ++i) {
        const View& p = parts[i];
        if (k.tag != p.tag || k.width != p.width || k.height != p.height ||
            blend != (i==3) || !motion.topology(Layer(i+1),p.triangles,count)) continue;
        Extent e;
        if (!e.measure(v,count) ||
            !motion.observe(Layer(i+1),e.l-p.left,e.t-p.top,e.r-p.right,e.b-p.bottom))
            return NoLayer;
        return Layer(i+1);
    }
    return NoLayer;
}

bool courierView();
Result submit(const materials::Key& key, const TVertexStruct* v, long count, bool textured);
void end();
void flush();
void present();
void release();
}
