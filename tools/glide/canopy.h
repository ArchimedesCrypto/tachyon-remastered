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
    double consoleX() const { return (x-roll+(kick ? .91*kickX : 0))/1.91; }
    double consoleY() const { return .53*y+.47*shiftY; }
    // Banking lifts one end of the trim and lowers the other. The visible
    // trim starts at the higher end, while the console stops at the lower.
    double lowerEdge(double side) const {
        if (kick) return std::fmin(0.,2.085+.615*(y-kickY)+kickY+side*.14*std::fabs(roll));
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
            extended=partial || (count==8 && (y < -3. || (y< -1.85 && (upper<-.075 || (proposed && kickY<=-2)))));
            if (extended) return true;
        }
        if (section==Foot) return extended && count==(partial ? 3 : 6);
        if (section==Console && extended) return count==(partial ? 13 : 11);
        return count==expected;
    }

    // When a boost begins during a turn, remove the common whole-pixel
    // displacement from the steering signal. The overhead edges move by
    // 1.9 pixels per unit of screen shake and 2.05 per unit of pitch.
    // Require the sill, both console ends and the bottom seam to agree.
    bool translated(double l, double t, double r, double b) {
        if (!proposed) return false;
        const double pitch=y-.925*kickY;
        const double horizontal=x-kickX;
        const double bank=horizontal-1.91*((l+r)*.5-kickX);
        const double level=.53*pitch+kickY;
        const double edge=2.085+.615*pitch+kickY;
        // Only admit a first sliver of trim if both the predicted seam
        // and the console lie on the clip plane. A two-unit vertical
        // impulse can meet this condition with virtually no pitch.
        if (partial && ((kickY!=0 && (kickY!=-2 || std::fabs(pitch)>.16)) ||
            std::fabs(edge)>.10 || std::fabs(b)>.08)) return false;
        if (std::fabs(bank)>.42 || std::fabs(l-r)>.23 ||
            std::fabs(t-level)>.19 || std::fabs(upper-.075*kickY-.093*std::fabs(bank))>.18 ||
            std::fabs(lower+.482*kickY-.157*std::fabs(bank))>.19 ||
            std::fabs(b-std::fmin(0.,edge+.14*std::fabs(bank)))>.19 ||
            (extended ? edge>.11 : edge<-.09)) return false;
        kick=true;
        if (std::fabs(horizontal)<.16 && std::fabs(pitch)<.12 &&
            std::fabs(l-kickX)<.12 && std::fabs(r-kickX)<.12 && std::fabs(t-kickY)<.12) {
            x=kickX;
            y=kickY;
            roll=0;
        } else {
            y=pitch+kickY;
            roll=bank;
        }
        shiftY=kickY;
        return true;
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
                std::fabs(dx-kickX)<.43 && std::fabs(b-kickY)<.35 &&
                std::fabs(dy-.925*kickY)<.36;
            if (std::fabs(dx)>20 || std::fabs(dy)>6.5 || std::fabs(t)>.15 ||
                b-dy<-.58 || b-dy>.98) return false;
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
            const bool settled=proposed && std::fabs(x-kickX)<.16 &&
                std::fabs(upper+y-kickY)<.12 && std::fabs(y-.925*kickY)<.12;
            proposed=proposed && std::fabs(t-kickY)<.31 && !partial &&
                (extended ? kickY<=-2 : kickY>=-2);
            if (!proposed) {
                // During sustained pitch, estimate the common step from
                // the difference in vertical parallax of the two bands.
                const double step=std::round(-lower/.482);
                // The top can look settled when a pitch of one unit
                // offsets a jolt. Require the two estimates to be adjacent
                // and both bands to support the alternate displacement.
                const bool adjacent=std::fabs(step-kickY)==1 &&
                    std::fabs(lower+.482*step)<.065 && std::fabs(upper-.075*step)<.06;
                if ((!settled || partial || adjacent) &&
                    (!partial || step==0 || step==-2) && std::fabs(step)<=6 && std::fabs(y-.925*step)<5.4 &&
                    std::fabs(lower+.482*step)<(step==0 ? .13 : .17) &&
                    std::fabs(upper-.075*step)<.14) {
                    proposed=true;
                    kickY=step;
                }
            }
            if (!proposed && (lower<-.77 || lower>2.1)) return false;
            t=0;
        } else if (section==Console) {
            if (proposed) {
                kickX=std::round((1.91*(l+r)*.5-x)/.91);
                proposed=(std::fabs(kickX)>=2 || std::fabs(kickY)>=2) &&
                    std::fabs(kickX)<=6 && std::fabs(kickX-x)<7.2;
            }
            if (translated(l,t,r,b)) return true;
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
            b-=.77*y+.23*shiftY-.175*x+.52*roll;
            if (kick) b+=.10*kickX;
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
                if (!(x[n]>=-32 && x[n]<=672 && y[n]>=-32 && y[n]<=512)) return false;
                if (x[n]<l) l=x[n];
                if (x[n]>r) r=x[n];
                if (y[n]<t) t=y[n];
                if (y[n]>b) b=y[n];
            }
        }
        return true;
    }
};

inline Layer material(const materials::Key& k,bool write,bool blend) {
    if (k.format!=5 || write==blend) return NoLayer;
    for (unsigned i=0;i<sizeof(parts)/sizeof(*parts);++i) {
        const View& p=parts[i];
        if (k.tag==p.tag && k.width==p.width && k.height==p.height && blend==(i==3))
            return Layer(i+1);
    }
    return NoLayer;
}

template<class Triangle>
Layer layer(const materials::Key& k, const Triangle* v, long count, bool write, bool blend,
            Motion* active=nullptr,const Extent* measured=nullptr) {
    const Layer part=material(k,write,blend);
    if (!part || (!active && k.palette!=0x4d118319)) return NoLayer;
    Motion still;
    Motion& motion=active ? *active : still;
    const View& p=parts[part-1];
    Extent e;
    if (count<1 || count>64) return NoLayer;
    if (measured) e=*measured;
    else if (!e.measure(v,count)) return NoLayer;
    const double l=e.l-p.left,t=e.t-p.top,r=e.r-p.right,b=e.b-p.bottom;
    // Prefer the calibrated parallax fit. A failed fit may have mutated
    // its provisional kick, so only commit a complete observation.
    Motion fit=motion;
    if (fit.topology(part,p.triangles,count) && fit.observe(part,l,t,r,b)) {
        motion=fit;
        return part;
    }
    // Within a staged sequence the material identifies each panel even
    // when clipping changes the triangulation or flash changes the palette.
    if (!active || count>p.triangles+12) return NoLayer;
    if (part==Foot)
        return e.t>=440 && e.b>=454 && e.l>=140 && e.r<=495 ? Foot : NoLayer;
    if (std::fabs(t)>34 || std::fabs(b)>38) return NoLayer;
    if (part==Overhead) {
        const double dx=(l+r)*.5, pitch=(r-l)/4.1;
        if (std::fabs(dx)>48 || std::fabs(pitch)>28) return NoLayer;
        motion={};
        motion.x=dx;
        motion.y=std::fabs(pitch-b)<6 ? pitch : b;
        motion.upper=b-motion.y;
    } else {
        if (std::fabs(l)>48 || std::fabs(r)>48) return NoLayer;
        if (part==Sill) {
            motion.lower=.56*motion.y-t;
            motion.extended=count>4;
            motion.partial=count==6;
        }
        if (part==Console) {
            // Use the measured lower center directly for large common
            // impulses. Limit the tilt independently of the translation.
            const double dx=(l+r)*.5;
            motion.roll=std::fmax(-24.,std::fmin(24.,motion.x-1.91*dx));
            motion.kick=true;
            motion.kickX=(1.91*dx-motion.x+motion.roll)/.91;
            motion.shiftY=(t-.53*motion.y)/.47;
        }
    }
    return part;
}

// Optional render-thread evidence. Neither signal can start a cockpit draw.
void hintPlayerShip(const char* pakName);
void clearPlayerHint();
void shieldProfile(unsigned icon);
bool wideCockpit();
void fallback(const char* reason);
unsigned cockpitSequence();
bool courierView();
bool kiteView();
bool cockpitDrawn();
bool stagingActive();
Result submit(const materials::Key& key, const TVertexStruct* v, long count, bool textured,
              bool exterior=false);
void end();
void flush();
void present();
void leaveView();
void release();
}
