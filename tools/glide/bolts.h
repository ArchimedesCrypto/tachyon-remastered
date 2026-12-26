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
enum Family { Cyan, Amber, Crimson, Violet, Green, Families };
struct Signature {
    uint64_t trail,tip,halo;
    double shortLimit,longLimit,tipMin,tipMax,haloMin,haloMax;
    float radius;
};
// Each effect has three distinct materials, even when several shots cross.
// Dimensions in camera units. The palette alone cannot identify any of them.
constexpr Signature profile[Families]={
    {0x7436fd0bc4ef5490ULL,0x3bfda4cd1bde431bULL,0x034753143388b413ULL,
     22,27,.46,1.05,3.8,5.4,.78f},
    {0x460faf3cf5f0d328ULL,0x52bcfd7583570ed3ULL,0x84ada619823f4336ULL,
     20.2,22.5,.72,1.05,3.15,3.78,.79f},
    {0x4ac49bf857ec9e2aULL,0x33d9417bd43256c3ULL,0x100f7c0df4ef58d0ULL,
     24.4,27.1,1.25,1.67,3.8,4.5,1.07f},
    {0xbab8fe10306b3027ULL,0xf160c2ba6b0f14abULL,0xaa83f805ac70c281ULL,
     20.2,22.5,.72,1.05,3.15,3.78,.92f},
    {0x3f754ab586de52b8ULL,0x5f29ccba2e9e4845ULL,0x13c252797d1cc775ULL,
     16.9,19.5,1.03,1.32,2.66,3.12,.97f}
};
struct Effect { Pass pass=Other; Family family=Cyan; };
inline Effect identify(const materials::Key& key, long count) {
    if (key.width!=16 || key.height!=16 || key.format!=5 || key.palette!=0x5281eb61 ||
        (count!=2 && count!=24)) return {};
    for (int i=0;i<Families;++i) {
        const auto& f=profile[i];
        if (count==24 && key.tag==f.trail) return {Trail,Family(i)};
        if (count==2 && key.tag==f.tip) return {Tip,Family(i)};
        if (count==2 && key.tag==f.halo) return {Halo,Family(i)};
    }
    return {};
}

// The reconstructed trail has no per-vertex chart. Never average a gradient
// into a single colour or alpha. Tips and halos retain their own vertices.
inline bool uniformTint(const light::Bounds& b) {
    return b.r.width()==0 && b.g.width()==0 && b.b.width()==0 && b.a.width()==0;
}

// Shared with the two additive radial passes in the aperture renderer.
bool additiveState();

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
    template<class P> bool fit(const P* points,long count,Family family=Cyan) {
        if (count!=24 || !points || unsigned(family)>=Families) return false;
        const auto& f=profile[family];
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
        if (!(l>f.shortLimit && l<f.longLimit && width>.19 && width<1.10 &&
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
bool flare(Pass pass,const P* p,long count,Family family=Cyan) {
    if (!p || count!=2 || (pass!=Tip && pass!=Halo) || unsigned(family)>=Families) return false;
    const auto& f=profile[family];
    const double low=pass==Tip ? f.tipMin : f.haloMin, high=pass==Tip ? f.tipMax : f.haloMax;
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
