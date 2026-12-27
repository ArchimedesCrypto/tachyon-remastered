// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstring>
#include "depth_grid.h"
#include "fleet_hulls.h"

namespace world_hulls {
using namespace registration;

struct Profile { const char *label, *path; unsigned unit; int source; double metres; };
struct Mask {
    uint64_t low, high;
    bool has(unsigned i) const { return ((i<64 ? low : high)>>(i%64))&1; }
    Mask intersect(Mask other) const { return {low&other.low, high&other.high}; }
    bool any() const { return low || high; }
};
struct Surface { uint64_t tag; unsigned width,height; Mask owners; };
struct Mark { int shortest,middle,longest,x,y,z; };
struct Geometry { unsigned faces; double span; unsigned count; Mark marks[32]; };
#include "world_keys.h"
constexpr unsigned count=sizeof(profiles)/sizeof(Profile);
static_assert(count<=128,"World mask overflow");

inline const Surface* identify(const materials::Key& key) {
    if (key.format!=5 || !key.palette) return nullptr;
    unsigned first=0, last=sizeof(surfaces)/sizeof(Surface);
    while (first<last) {
        const unsigned i=(first+last)/2;
        const auto& s=surfaces[i];
        if (key.tag==s.tag)
            return key.width==s.width && key.height==s.height ? &s : nullptr;
        if (key.tag<s.tag) last=i; else first=i+1;
    }
    return nullptr;
}

inline int preference() {
    char name[64];
    const auto n=GetEnvironmentVariableA("TACHYON_WORLD_VARIANT",name,sizeof(name));
    if (n && n<sizeof(name))
        for (unsigned i=0;i<count;++i)
            if (!std::strcmp(name,profiles[i].label)) return int(i);
    return -1;
}

struct Group {
    Mask owners{};
    unsigned triangles=0,distinct=0;
    int preferred=-1;
    uint64_t tags[3]{};
    Box box;
    Vec lo{1e10,1e10,1e10},hi{-1e10,-1e10,-1e10};

    struct Match { Vec local, camera; };
    Match matches[32]{};
    unsigned matched=0,seen=0;
    static Vec camera(double x,double y,double q) {
        return {(x-centerX)/(q*focal),(centerY-y)/(q*focal),-1/q};
    }

    void observe(const Geometry& g,Vec a,Vec b,Vec c) {
        const double k=50000/g.span;
        const double ab=(a-b).length()*k,bc=(b-c).length()*k,ca=(c-a).length()*k;
        const double shortEdge=std::fmin(ab,std::fmin(bc,ca)),large=std::fmax(ab,std::fmax(bc,ca));
        for (unsigned i=0;i<g.count;++i) {
            const auto& m=g.marks[i];
            if ((seen&(1u<<i)) || std::fabs(m.shortest-shortEdge)>1.5 ||
                std::fabs(m.longest-large)>1.5 || std::fabs(m.middle-(ab+bc+ca-shortEdge-large))>1.5) continue;
            seen|=1u<<i;
            matches[matched++]={{m.x/k,m.y/k,m.z/k},(a+b+c)*(1./3)};
            return;
        }
    }

    bool orient(Frame& pose,double span) const {
        if (matched<4) return false;
        // Work in normalized units so probes and multi-kilometre assemblies
        // have the same conditioning thresholds.
        const auto& a=matches[0];
        unsigned b=0,c=0;
        double longest=0,widest=0;
        for (unsigned i=1;i<matched;++i) {
            const double d=(matches[i].local-a.local).length();
            if (d>longest) { longest=d; b=i; }
        }
        const Vec axis=matches[b].local-a.local;
        for (unsigned i=1;i<matched;++i) {
            const double d=axis.cross(matches[i].local-a.local).length();
            if (d>widest) { widest=d; c=i; }
        }
        const double k=1000/span;
        fleet::Basis local,live;
        if (!local.make(axis*k,(matches[c].local-a.local)*k) ||
            !live.make((matches[b].camera-a.camera)*k,(matches[c].camera-a.camera)*k)) return false;
        const fleet::Basis r{live.apply({local.x.x,local.y.x,local.z.x}),
                             live.apply({local.x.y,local.y.y,local.z.y}),
                             live.apply({local.x.z,local.y.z,local.z.z})};
        const auto center=a.camera-r.apply(a.local);
        for (unsigned i=0;i<matched;++i)
            if (!((center+r.apply(matches[i].local)-matches[i].camera).length()<span*.002)) return false;
        pose.origin=center;
        pose.across=r.x;
        pose.up=r.y;
        pose.forward=r.z;
        pose.worldExtent={0,0,span};
        return true;
    }

    bool point(double x,double y,double q) {
        if (!(x>1 && x<639 && y>1 && y<479 && q>1.e-7 && box.add(x,y,q))) return false;
        const Vec v=camera(x,y,q);
        lo={std::fmin(lo.x,v.x),std::fmin(lo.y,v.y),std::fmin(lo.z,v.z)};
        hi={std::fmax(hi.x,v.x),std::fmax(hi.y,v.y),std::fmax(hi.z,v.z)};
        return true;
    }

    template<class Triangle>
    bool add(const Surface& s,const Triangle* batch,long n) {
        if (!batch || n<1 || n>4096 || triangles+n>150000) return false;
        if (!triangles) preferred=preference();
        owners=triangles ? owners.intersect(s.owners) : s.owners;
        triangles+=n;
        if (distinct<3 && s.tag!=tags[0] && s.tag!=tags[1]) tags[distinct++]=s.tag;
        const int selected=resolve();
        const auto* g=selected<0 ? nullptr : &geometry[profiles[selected].source];
        for (long i=0;i<n;++i) {
            const auto& t=batch[i];
            if (!point(t.ax,t.ay,t.az) || !point(t.bx,t.by,t.bz) || !point(t.cx,t.cy,t.cz)) return false;
            if (g && g->count) observe(*g,camera(t.ax,t.ay,t.az),camera(t.bx,t.by,t.bz),camera(t.cx,t.cy,t.cz));
        }
        return owners.any();
    }

    int resolve() const {
        int selected=-1;
        if (preferred>=0 && profiles[preferred].source>=0 && owners.has(profiles[preferred].source))
            selected=preferred;
        else for (unsigned i=0;i<count;++i) if (owners.has(i)) {
            if (selected>=0) return -1;
            selected=int(i);
        }
        return selected;
    }

    bool fit(Frame& pose) const {
        int selected=resolve();
        if (selected<0) {
            // Shared station kits require both geometric and material evidence.
            // An incomplete or ambiguous assembly stays on the stock layer.
            const double measured=(hi-lo).length();
            for (unsigned i=0;i<count;++i) if (owners.has(i)) {
                const auto& g=geometry[i];
                if (measured<.65*g.span || measured>1.45*g.span ||
                    triangles<.29*g.faces || triangles>.61*g.faces) continue;
                if (selected>=0) return false;
                selected=int(i);
            }
        }
        if (selected<0 || !box.valid() || box.nearQ>2.5*box.farQ ||
            box.right-box.left<2 || box.bottom-box.top<2) return false;
        const auto& p=profiles[selected];
        const auto& g=geometry[p.source];
        if (triangles*10<g.faces || triangles>g.faces || triangles<2 ||
            (distinct<2 && g.faces>100 && matched<4)) return false;
        pose={(lo+hi)*.5,{1,0,0},{0,1,0},{0,0,1},double(p.unit),0,0,{},Hull::World};
        pose.worldIndex=selected;
        pose.worldExtent=hi-lo;
        if (g.faces==2) {
            // The authored Mars disc faces -Z.
            pose.across={-1,0,0};
            pose.forward={0,0,-1};
        }
        // Repeated symmetric modules have no isolated landmarks.
        // Their envelope gives size and centre but cannot recover roll.
        if (matched>=4) return orient(pose,g.span);
        return !g.count || distinct>=2;
    }
};
}
