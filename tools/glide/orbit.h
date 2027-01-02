// SPDX-License-Identifier: LGPL-2.1-or-later
// Register a newly shaded analytic sphere from projection and depth in the current draw.
// Nothing about a particular vertex arrangement is needed between draw calls.
#pragma once
#include <cmath>
#include "registration.h"
#include "plates.h"

namespace orbit {
using registration::Vec;
inline double dot(Vec a, Vec b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
inline Vec normalized(Vec v) {
    const double n = v.length();
    return n > 1e-12 ? v*(1/n) : Vec{};
}

enum Kind { Other, Jovian, Ember, Ash, Rust, Ochre, Ocean, Luna, Earth, Night, Violet, Belt, Cobalt,
            Spire, Coronet, Furnace, Shoal, Cinder, Industrial, Hera, Olympus,
            Emerald, GasGiant, Moon11, Moon08, Nereus, Ophelia, Count };

constexpr bool isVault(unsigned slot) {
    return (slot>=Night && slot<=Olympus) || slot==Nereus;
}

inline Kind identify(const materials::Key& k) {
    if (k.format != 5 || k.width != k.height) return Other;
    // Normally the upload path supplies neutral PALs. Keep the measured
    // slider-67 signatures scoped to these exact format, tag and size tuples.
    struct Body { uint64_t tag; unsigned palette, size; Kind kind; unsigned pal67; };
    constexpr Body list[] = {
        {0xd3aa842298348d4eULL,0x4a5c7aa0,256,Jovian,0x1ba6603f},
        {0x55d06311fc488db7ULL,0x74ae5bff,64,Ember,0x64e02e47},
        {0x63a858ef74553856ULL,0x311e1ddf,64,Ash,0xf9fc2912},
        {0xe8d4f920a24839e4ULL,0x1a54b832,128,Rust,0xb7787a8d},
        {0x1c6fa18ebcee03b2ULL,0x03fc2741,64,Ochre,0x080ce0ef},
        {0xc0d8a728722ac6e1ULL,0x450e315c,256,Ocean,0x5388f691},
        {0x0091ea5965a819e1ULL,0x20c37f23,256,Luna,0x04fa55f6},
        {0x506dcb8b89cc83e5ULL,0xaddb58f5,256,Earth,0xc26cf35e},
        {0xf3d629e48f19fe88ULL,0x0273f3c2,128,Night,0xe487026b},
        {0x92beb27d37de2d84ULL,0x233c8d19,128,Violet,0x333ed9b7},
        {0xdf42efd291f4bee7ULL,0x07ce7046,128,Belt,0xebaee0d1},
        {0x8fad4fb62ad6388bULL,0x854a299a,128,Cobalt,0x7494e44e},
        {0x098ec6eff2b2e77aULL,0x68c69c46,128,Spire,0xbd764de1},
        {0x3050d3a0a0fecc28ULL,0xcdf93361,128,Coronet,0x01dae2a6},
        {0xaff21b097f73b9c7ULL,0x8bcca761,128,Furnace,0x29a25b1e},
        {0x82779dcfd1814ba7ULL,0xa995ffba,128,Shoal,0xfdd93abb},
        {0x48ef3fb899e5846bULL,0x8a2c506f,128,Cinder,0x24c86fbe},
        {0x68358ea4dbd0b67dULL,0x3ac1a3ee,128,Industrial,0xebf1ec20},
        {0x5bb56b2f59fc19cfULL,0xcee73720,128,Hera,0x372d60a7},
        {0xbdf74052859d187eULL,0xdd758f5a,128,Olympus,0xc5e1e13c},
        {0x3f93766f7e9b202aULL,0x03c59aad,128,Emerald,0x811a4634},
        {0x31f724663b5a829dULL,0xcbe85a3d,128,GasGiant,0x7828532b},
        // Translated indices and raw P8 uploads use the same external PAL.
        {0x7d2073d2e27e55cdULL,0x28cbdc41,64,Moon11,0xb1339951},
        {0x1c22ea99ce27a149ULL,0x28cbdc41,64,Moon11,0xb1339951},
        {0x34d5e9733aad0b13ULL,0x94b94811,64,Moon08,0xd68da72f},
        {0x649989e7f30d03cdULL,0x94b94811,64,Moon08,0xd68da72f},
        {0x043a1d3d54957a98ULL,0x06711777,128,Nereus,0x175951cd},
        {0xf491c6d7704f777aULL,0x81f599f1,128,Ophelia,0xe28e8834}
    };
    for (const Body& p : list)
        if (p.tag == k.tag && p.size == k.width &&
            (p.palette == k.palette || p.pal67 == k.palette)) return p.kind;
    return Other;
}

struct Symmetric {
    Vec x{}, y{}, z{};
    void add(Vec a) {
        x = x + a*a.x; y = y + a*a.y; z = z + a*a.z;
    }
    bool solve(Vec b, Vec& out) const {
        const Vec yz = y.cross(z);
        const double d = dot(x,yz);
        if (!(d > 1e-8*x.length()*y.length()*z.length())) return false;
        out = (yz*b.x + z.cross(x)*b.y + x.cross(y)*b.z)*(1/d);
        return true;
    }
};

struct Body {
    Vec center{}, east{}, north{}, prime{};
    double radius = 0, residual = 0, orientation = 0, polar = 0;
};

struct Samples {
    // A Ganymede view submitted 158 triangles in one draw. Reserve bounded
    // scratch space for 256, including extra triangles along a clipped edge.
    static constexpr int capacity = 3*256;
    struct Point { Vec p; double u,v; };
    Point samples[capacity];
    int count = 0, clipped = 0;
    double u0 = 1e6, v0 = 1e6, u1 = -1e6, v1 = -1e6;
    bool add(double x, double y, double q, double s, double t, double w, bool sky=false) {
        if (count >= capacity || !(x>=.8 && x<=639.2 && y>=.8 && y<=479.2 && w>0 &&
            (sky ? q==0 : q>1e-6 && q<.00025))) return false;
        const double u=s/w, v=t/w;
        if (!(std::fabs(u)<200 && std::fabs(v)<200)) return false;
        if (sky && !(u>=-.002 && v>=-.002 && u<=1.002 && v<=1.002)) return false;
        if (u<u0) u0=u;
        if (u>u1) u1=u;
        if (v<v0) v0=v;
        if (v>v1) v1=v;
        // Clipped triangles introduce non-surface samples along the viewport edge.
        // Gate cinematics also clip against two 60-unit letterbox bands.
        if (!sky && (x<1.25 || x>638.75 || y<1.25 || y>478.75 ||
            std::fabs(y-61)<.06 || std::fabs(y-419)<.06)) { ++clipped; return true; }
        const double depth=sky ? 1 : 1/q;
        const double scale=depth/registration::focal;
        Vec p{(x-registration::centerX)*scale,(registration::centerY-y)*scale,-depth};
        samples[count++]={p,u,v};
        return true;
    }
    template<class Vertex, class UV>
    bool read(const Vertex* v, const UV* t, long n, bool sky=false) {
        if (!v || !t || n<1 || n>capacity/3) return false;
        for (long i=0;i<n;++i) {
            const auto& r=v[i];
            const auto& uv=t[i];
            if (!add(r.ax,r.ay,r.az,uv.as,uv.at,uv.aoow,sky) ||
                !add(r.bx,r.by,r.bz,uv.bs,uv.bt,uv.boow,sky) ||
                !add(r.cx,r.cy,r.cz,uv.cs,uv.ct,uv.coow,sky)) return false;
        }
        return true;
    }

    bool sphere(Body& out) const {
        if (count < 12) return false;
        Vec mean{};
        for (int i=0;i<count;++i) mean=mean+samples[i].p;
        mean=mean*(1./count);
        Symmetric normal;
        Vec rhs{};
        for (int i=0;i<count;++i) {
            const Vec d=samples[i].p-mean;
            normal.add(d);
            rhs=rhs+d*(.5*dot(d,d));
        }
        Vec delta;
        if (!normal.solve(rhs,delta)) return false;
        out.center=mean+delta;
        double total=0;
        for (int i=0;i<count;++i) total+=(samples[i].p-out.center).length();
        out.radius=total/count;
        if (!(out.radius>1 && out.center.z < -out.radius-1)) return false;
        double err=0;
        for (int i=0;i<count;++i) {
            const double e=(samples[i].p-out.center).length()/out.radius-1;
            err+=e*e;
        }
        out.residual=std::sqrt(err/count);
        return std::isfinite(out.residual);
    }

    // A disk projection uses two orthogonal axes in the apparent plane of
    // the world. Fit both and derive a third perpendicular for our own maps.
    bool planar(Body& b) const {
        Symmetric normal;
        Vec u{}, v{};
        if (count < 12 || !(b.radius>1)) return false;
        for (int i=0;i<count;++i) {
            const auto& p=samples[i];
            const Vec n=(p.p-b.center)*(1/b.radius);
            normal.add(n);
            u=u+n*(2*p.u-1);
            v=v+n*(1-2*p.v);
        }
        Vec horizontal, vertical;
        if (!normal.solve(u,horizontal) || !normal.solve(v,vertical)) return false;
        if (!(horizontal.length()>.92 && horizontal.length()<1.08 &&
              vertical.length()>.92 && vertical.length()<1.08)) return false;
        b.north=normalized(vertical);
        b.east=normalized(horizontal-b.north*dot(horizontal,b.north));
        b.prime=b.east.cross(b.north);
        double sum=0, poles=0;
        for (int i=0;i<count;++i) {
            const auto& p=samples[i];
            const Vec n=(p.p-b.center)*(1/b.radius);
            const double du=dot(n,b.east)-(2*p.u-1), dv=dot(n,b.north)-(1-2*p.v);
            sum+=du*du+dv*dv;
            poles+=dv*dv;
        }
        b.orientation=std::sqrt(sum/count);
        b.polar=std::sqrt(poles/count);
        return b.prime.length()>.99;
    }
};
} // namespace orbit
