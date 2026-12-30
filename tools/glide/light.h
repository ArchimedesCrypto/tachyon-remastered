// SPDX-License-Identifier: LGPL-2.1-or-later
// Statistics for transient, additive batches in a single rendering call.
// No source pixels, point arrays, game state or cross-frame tracking.
#pragma once
#include <cmath>
#include "plates.h"
#include "registration.h"

namespace light {
using registration::Vec;

struct Interval {
    double lo=1e9, hi=-1e9;
    void add(double v) { if (v<lo) lo=v; if (v>hi) hi=v; }
    double width() const { return hi-lo; }
    double midpoint() const { return (lo+hi)*.5; }
};

struct Bounds {
    Interval x,y,q,u,v,r,g,b,a,dx,dy,dz;
    int points=0, edges=0;
    bool add(double sx, double sy, double z, double s, double t, double w,
             double red, double green, double blue, double alpha, bool drifting=false) {
        if (!(sx>=.8 && sx<=639.2 && sy>=.8 && sy<=479.2 && z>=.00001 && z<=(drifting ? 1.5 : 1) &&
              w>0 && std::fabs(s/w)<=100 && std::fabs(t/w)<=100 &&
              red>=0 && red<=1.01 && green>=0 && green<=1.01 &&
              blue>=0 && blue<=1.01 && alpha>=0 && alpha<=1.01)) return false;
        x.add(sx); y.add(sy); q.add(z); u.add(s/w); v.add(t/w);
        r.add(red); g.add(green); b.add(blue); a.add(alpha);
        dx.add((sx-registration::centerX)/(registration::focal*z));
        dy.add((registration::centerY-sy)/(registration::focal*z));
        dz.add(-1/z);
        ++points;
        if (sx<1.1 || sx>638.9 || sy<1.1 || sy>478.9 ||
            std::fabs(sy-61)<.05 || std::fabs(sy-419)<.05) ++edges;
        return true;
    }
    template<class Position, class Color, class UV>
    bool collect(const Position* p,const Color* c,const UV* uv,long count,bool sky=false,bool drifting=false) {
        if (!p || !c || !uv || count<=0 || count>2048) return false;
        for (long i=0;i<count;++i) {
            const auto& t=uv[i]; const auto& v=p[i]; const auto& k=c[i];
            if (sky && (v.az!=0 || v.bz!=0 || v.cz!=0)) return false;
            // For a light on the background there is no physical depth.
            // Measure only the chart and the directions on the unit plane.
            if (!add(v.ax,v.ay,sky?1:v.az,t.as,t.at,t.aoow,k.ar,k.ag,k.ab,k.aa,drifting) ||
                !add(v.bx,v.by,sky?1:v.bz,t.bs,t.bt,t.boow,k.br,k.bg,k.bb,k.ba,drifting) ||
                !add(v.cx,v.cy,sky?1:v.cz,t.cs,t.ct,t.coow,k.cr,k.cg,k.cb,k.ca,drifting)) return false;
        }
        return true;
    }
};
enum class Overlay { Unknown, Particle, Gantry, Lattice };
inline Overlay overlay(const materials::Key& k) {
    if (k.format==11 && !k.palette) {
        if (k.width==16 && k.height==16 && k.tag==0xb1b0fc5c182a03a6ULL)
            return Overlay::Particle;
        if (k.width==128 && k.height==256 && k.tag==0xca3747489ab2480bULL)
            return Overlay::Gantry;
        if (k.width==128 && k.height==128 && k.tag==0x947da682ba27a344ULL)
            return Overlay::Lattice;
    }
    return Overlay::Unknown;
}
inline bool berthLight(const materials::Key& k,long count) {
    return (count==2 || count==3) && k.tag==0xa3ad233b0d78ba2fULL && k.palette==0x822e6927 &&
           k.width==64 && k.height==64 && k.format==5;
}
inline bool survey(const materials::Key& k) {
    if (k.format!=5) return false;
    return k.palette==0x52f78938 || k.palette==0x5281eb61 || k.palette==0xae191379 || k.palette==0xc3ede574 ||
           k.palette==0xa297b655 || k.palette==0x85d20256 || k.palette==0x450e315c ||
           k.palette==0xf13837bb || k.palette==0x9c3414d7 || k.palette==0x5e1ef338 || k.palette==0xb76be45c ||
           k.palette==0xf43f6dde || k.palette==0xc3b45df4 || k.palette==0x6e2ee751 ||
           k.palette==0x4921afa9 || k.palette==0xec66513a || k.palette==0x61883832 ||
           k.palette==0x4fb6b27c || k.palette==0xdc32eced || k.palette==0x3cf40181;
}
} // namespace light
