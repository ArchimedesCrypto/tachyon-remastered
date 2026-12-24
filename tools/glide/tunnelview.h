// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "drive.h"
#include <initializer_list>

namespace tunnelview {
using namespace registration;
constexpr uint32_t palette=0xa6e066fbu;

// A flyby in the gate leaves only the drive and one cut support visible.
// Require an independently observed tunnel wall and this precise pass.
// The ordinary fit remains authoritative for all complete silhouettes.
inline bool eligible(const Candidate& c,bool wall) {
    const Region& e=c.envelope;
    if (!wall || c.palette!=palette || c.backgroundQ || c.foregroundQ ||
        c.batches<5 || c.batches>29 || e.invalid || !e.edge || e.points<270 ||
        e.points>(c.pod.edge && c.brace.points==3 ? 1230u : 1170u) || !(e.x1>=638.875 && e.x0>104 && e.x0<569 &&
        e.y0>146 && e.y0<235 && e.y1>246 && e.y1<=419.125 &&
        e.q0>1./50 && e.q1<1./5.4 && e.q1>1./32 && e.q0<e.q1)) return false;
    const Region& m=c.drive;
    const Region& t=c.post;
    if (m.batches!=2 || m.points<81 || m.points>234 || t.batches!=1 ||
        t.points<18 || t.points>72 || m.invalid || t.invalid ||
        (m.edge && !t.edge) || !(m.q0>=e.q0 && m.q1<=e.q1 &&
        t.q0>=e.q0 && t.q1<=e.q1 && m.q1>m.q0 && t.q1>t.q0 &&
        m.q1<1.39*m.q0 && t.q1<1.51*t.q0 && m.x1-m.x0>12 && m.y1-m.y0>14))
        return false;
    const bool closePost=t.points>=27 && m.points>=132 && e.points<=303 &&
        t.x1-t.x0>145 && e.y1>380 && e.x0>350 && e.x0<416;
    if (c.batches<8 && !(t.edge && (t.points>=42 || closePost) && m.points>=132 && e.x0>350 &&
                         e.q0>1./18 && e.q1>1./12)) return false;
    if (c.nose.batches && (!c.nose.edge && c.pod.complete())) return false;
    for (const Region* r:{&c.nose,&c.pod,&c.brace,&c.spine,&c.chin,&c.crown})
        if (r->invalid || r->batches>1) return false;
    return true;
}

inline Vec horizon(Vec f) {
    const double exit=.5*(1-f.z);
    return Vec{-.16+.29*exit,.98,.165+.08*exit}.cross(f);
}

// A small animated light can arrive between the halo and the jet when
// the nose is still visible. Keep its original order by resolving these
// views immediately. Verify the proposed axis against three full regions.
inline bool bow(const Candidate& c,Frame& out,bool wall) {
    if (!eligible(c,wall) || c.batches<20 || c.nose.batches!=1 ||
        c.nose.points<21 || c.nose.points>84 || !c.drive.complete() ||
        !c.post.complete() || !c.spine.complete() || c.spine.points!=18 ||
        !c.crown.complete() || c.crown.points!=12) return false;
    const Vec b=c.drive.estimate(), chord=c.nose.estimate()-b;
    const double d=-b.z, span=chord.length();
    if (!(d>17 && d<32 && span>10.42 && span<11.87 &&
          b.x>-.12 && b.x<6.75 && std::fabs(b.y)<.8)) return false;
    const Vec f=chord*(1/span);
    const bool coming=f.z>.78 && f.z<.97 && f.y<-.07 && f.y>-.27 &&
        f.x>.22 && f.x<.57 && c.nose.edge && c.pod.complete();
    const bool going=f.z>-.9 && f.z<-.59 && f.y>.085 && f.y<.24 &&
        f.x>.43 && f.x<.79 && (!c.pod.batches || c.pod.edge);
    if (!coming && !going) return false;
    const Vec normal=horizon(f);
    const Vec x=normal*(1/normal.length()),u=f.cross(x);
    // At the departing edge the outboard marker returns before its
    // brace covers a second triangle. Verify the pod independently.
    if (going && c.pod.batches && !(c.brace.points==3 && c.nose.complete() &&
        c.pod.x1>=638.875 && c.pod.x0>586 && c.pod.points>=87 && c.pod.points<=171 &&
        (c.pod.estimate()-b+x*6.48-f*7.77).length()<.56)) return false;
    if (!((c.post.estimate()-b+u*.15-f*1.71).length()<.25 &&
          (c.spine.estimate()-b-x*.24-u*.79-f*4.77).length()<.34 &&
          (c.crown.estimate()-b-x*.25-u*1.04-f*4.27).length()<.33)) return false;
    constexpr double scale=11.32/14.95;
    out={b+f*(6.75*scale),x,u,f,scale,std::fabs(span/11.32-1),Corridor|Edge};
    return true;
}

inline drive::Pass identify(const materials::Key& key,long count) {
    if (key.palette==palette && key.format==5 && key.width==32 && key.height==32 &&
        key.tag==0x36b58b65c19a3e25ULL && count==12) return drive::Diffuser;
    return drive::identify(key,palette,count,true);
}

inline Vec center(const light::Bounds& box) {
    return {box.dx.midpoint(),box.dy.midpoint(),box.dz.midpoint()};
}
inline double power(const light::Bounds& box) {
    if (!(box.a.lo>=.999 && box.a.hi<=1.001 && box.r.lo>=0 && box.r.hi<=1.001 &&
          box.g.lo>=0 && box.g.hi<=1.001 && box.b.lo>=0 && box.b.hi<=1.001 &&
          std::fabs(box.r.midpoint()-box.g.midpoint())<.01 &&
          std::fabs(box.r.midpoint()-box.b.midpoint())<.01)) return 0;
    return box.r.midpoint();
}

// Hold just two brightness values and the measured axis for this group.
// The ordinary light queue retains fallback flares until submission.
struct Crossing {
    Vec haloCenter{}, jetCenter{};
    double halo=0, diffuser=0;
    bool ready=false;
    bool observe(const Candidate& c,drive::Pass pass,const light::Bounds& span) {
        const double value=power(span);
        if (ready || !(value>.025 && value<=1.001 && span.q.lo>1./45 &&
                       span.q.hi<1./5 && span.q.hi>span.q.lo)) return false;
        const Vec mid=center(span);
        const double d=(c.drive.estimate()-mid).length();
        const double w=span.dx.width(),h=span.dy.width(),z=span.dz.width();
        if (pass==drive::Halo && !halo) {
            if (!(span.points>=48 && span.points<=90 && (span.points==48 || span.edges) &&
                  d<1.1 && w>1.3 && w<5 && h>1 && h<5 && z>.4 && z<5)) return false;
            haloCenter=mid;
            halo=value;
            return true;
        }
        if (!halo) return false;
        if (pass==drive::Diffuser && !diffuser) {
            const bool partial=span.points==36 && !span.edges && c.batches==5 &&
                c.post.edge && c.envelope.x0>380 && c.envelope.x0<500 &&
                h>.74 && z>1 && span.x.width()<18;
            if (!((span.points==72 || partial) && d<.94 && w>(partial ? .08 : .35) &&
                  w<2.7 && h>.35 && h<2.7 && z>.35 && z<2.7)) return false;
            diffuser=value;
            return true;
        }
        if (pass!=drive::Jet || span.points!=96 || span.edges ||
            !(d>2.32 && d<3.09 && w>3.05 && w<6.16 && h>1.17 && h<3.22 &&
              z>1.29 && z<6 && (mid-haloCenter).length()>1.39 &&
              (mid-haloCenter).length()<3.48)) return false;
        jetCenter=mid;
        ready=true;
        return true;
    }

    bool fit(const Candidate& c,Frame& out,bool wall) const {
        if (!ready || !halo || !eligible(c,wall)) return false;
        const Vec tail=c.drive.estimate(), shaft=tail-jetCenter;
        const double span=shaft.length();
        if (!(span>2.32 && span<3.09)) return false;
        const Vec f=shaft*(1/span);
        // The illuminated shaft gives heading but no absolute roll.
        // Tilt the horizon between the two verified, unobstructed views.
        const Vec normal=horizon(f);
        const double norm=normal.length();
        if (!(norm>.76 && f.x>.23 && f.y>-.34 && f.y<.26 && f.z>-.92 && f.z<.96 &&
              tail.x>-.14 && tail.x<6.82 && tail.y>-1.31 && tail.y<.81 &&
              tail.z< -9.25 && tail.z> -32)) return false;
        const Vec x=normal*(1/norm),u=f.cross(x);
        const Vec post=c.post.estimate()-tail;
        const double reach=post.x*f.x+post.y*f.y+post.z*f.z;
        const double radius=post.cross(f).length();
        // A clipped rear post can shorten dramatically as it leaves the
        // frame. The uncut post must still reach its normal mounting point.
        if (!(reach>.26 && reach<1.95 && radius<.71 &&
              (c.post.edge || (reach>1.44 && radius<.46)))) return false;
        if (c.nose.complete()) {
            const Vec bow=c.nose.estimate()-tail;
            if (!(bow.length()>10.35 && bow.length()<12 && bow.cross(f).length()<1.12 &&
                  (bow-f*11.32).length()<1.25)) return false;
        }
        constexpr double scale=11.32/14.95;
        out={tail+f*(6.75*scale),x,u,f,scale,0,Corridor|Edge};
        return true;
    }
};
} // namespace tunnelview
