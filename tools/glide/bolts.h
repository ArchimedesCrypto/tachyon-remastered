// SPDX-License-Identifier: LGPL-2.1-or-later
// Recover the moving pulse's centerline from this draw alone.
#pragma once
#include "light.h"

struct TVertexStruct;
struct TTextureStruct;
struct TColorStruct;

namespace bolts {
using registration::Vec;
using light::Interval;

enum Pass { Other, Trail, Tip, Halo };
inline Pass identify(const materials::Key& key, long count) {
    if (key.width!=16 || key.height!=16 || key.format!=5 || key.palette!=0x5281eb61) return Other;
    if (key.tag==0x7436fd0bc4ef5490ULL && count==24) return Trail;
    if (key.tag==0x3bfda4cd1bde431bULL && count==2) return Tip;
    if (key.tag==0x034753143388b413ULL && count==2) return Halo;
    return Other;
}

inline double dot(Vec a, Vec b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
inline Vec camera(double x, double y, double q) {
    const double z=1./q;
    return Vec{(x-registration::centerX)*z/registration::focal,
               (registration::centerY-y)*z/registration::focal,-z};
}
inline Vec project(Vec p) {
    const double q=-1/p.z;
    return Vec{registration::centerX+registration::focal*q*p.x,
               registration::centerY-registration::focal*q*p.y,q};
}

struct Moments {
    Vec origin{}, x{}, y{}, z{};
    int count=0;
    void add(Vec p) {
        ++count;
        const Vec delta=p-origin;
        origin=origin+delta*(1./count);
        const Vec d=p-origin;
        x=x+d*delta.x; y=y+d*delta.y; z=z+d*delta.z;
    }
    bool principal(Vec& axis) const {
        if (count!=72) return false;
        axis=x.x>y.y ? (x.x>z.z ? x : z) : (y.y>z.z ? y : z);
        // Repeated multiplication converges rapidly for a long narrow segment.
        for (int step=0;step<5;++step) {
            const Vec r{x.x*axis.x+x.y*axis.y+x.z*axis.z,
                        y.x*axis.x+y.y*axis.y+y.z*axis.z,
                        z.x*axis.x+z.y*axis.y+z.z*axis.z};
            const double n=r.length();
            if (!(n>1e-6) || !std::isfinite(n)) return false;
            axis=r*(1/n);
        }
        return true;
    }
};

template<class P, class Visitor>
void visit(const P* p, long count, Visitor&& f) {
    for (long i=0;i<count;++i) {
        f(camera(p[i].ax,p[i].ay,p[i].az));
        f(camera(p[i].bx,p[i].by,p[i].bz));
        f(camera(p[i].cx,p[i].cy,p[i].cz));
    }
}

struct Segment {
    Vec first{}, last{};
    double width=0;
    template<class P> bool fit(const P* points,long count) {
        if (count!=24 || !points) return false;
        Moments cloud;
        visit(points,count,[&](Vec p){ cloud.add(p); });
        Vec axis;
        if (!cloud.principal(axis)) return false;
        Interval length;
        const Vec across=axis.cross(std::fabs(axis.z)<.85 ? Vec{0,0,1} : Vec{0,1,0});
        const Vec side=across*(1/across.length()), up=axis.cross(side);
        Interval u,v;
        visit(points,count,[&](Vec p){
            const Vec d=p-cloud.origin;
            length.add(dot(d,axis));
            u.add(dot(d,side));
            v.add(dot(d,up));
        });
        // Refuse mixed shots, cut tails and very different weapon families.
        const double l=length.width();
        width=std::fmax(u.width(),v.width());
        if (!(l>22 && l<27 && width>.19 && width<1.10 &&
              std::fmin(u.width(),v.width())>.12)) return false;
        const Vec c=cloud.origin+side*u.midpoint()+up*v.midpoint();
        const Vec a=c+axis*length.lo, b=c+axis*length.hi;
        if (!(a.z<-2 && b.z<-2)) return false;
        first=project(a);
        last=project(b);
        return true;
    }
};

// The small cap is normal to the bolt, even when seen edge-on. The glow
// behind it faces the camera. A 3D diagonal works for either orientation.
template<class P>
bool flare(Pass pass,const P* p,long count) {
    if (!p || count!=2 || (pass!=Tip && pass!=Halo)) return false;
    const double low=pass==Tip ? .46 : 3.8, high=pass==Tip ? 1.05 : 5.4;
    for (long i=0;i<count;++i) {
        const Vec a=camera(p[i].ax,p[i].ay,p[i].az);
        const Vec b=camera(p[i].bx,p[i].by,p[i].bz);
        const Vec c=camera(p[i].cx,p[i].cy,p[i].cz);
        const double longest=std::fmax((b-a).length(),
            std::fmax((c-a).length(),(b-c).length()));
        const double twiceArea=(b-a).cross(c-a).length();
        if (!(longest>low && longest<high && twiceArea>.18*longest*longest)) return false;
    }
    return true;
}

bool draw(const materials::Key&,const TVertexStruct*,const TColorStruct*,const TTextureStruct*,long);
void release();
} // namespace bolts
