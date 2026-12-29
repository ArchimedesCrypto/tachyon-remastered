// SPDX-License-Identifier: LGPL-2.1-or-later
// A centered F2 zoom stays on the rear axis while the detail changes.
// Do not reuse this calculation for an arbitrary side view or a card.
#pragma once
#include "sable.h"
#include <initializer_list>

namespace sable {
struct RearView {
    unsigned remaining=0;
    void advance(bool available,bool centered) {
        if (!available) remaining=0;
        else if (centered) remaining=8;
        else if (remaining) --remaining;
    }
};

inline bool rear(const Candidate& c,unsigned mask,Frame& out,bool tracked, Failure fail={}) {
    const bool far=mask==farMask, middle=mask==middleMask, wide=far || middle;
    const bool tail=mask==0xfff || mask==0x1fff;
    if (!tracked) return fail("untracked");
    if (c.palette!=flight || (!wide && !tail) ||
        c.batches!=(far ? 8u : middle ? 10u : mask==0xfff ? 12u : 13u)) return fail("lod");
    const Region& e=c.envelope;
    if (e.invalid || !(e.q0>1./338 && e.q1>e.q0 && e.q1<1./1.66) ||
        c.backgroundQ>=e.q0 || (c.foregroundQ && c.foregroundQ<=e.q1)) return fail("depth");
    for (const Region* v:{&c.nose,&c.drive,&c.brace,&c.pod})
        if (v->batches!=1 || !v->complete()) return fail("landmarks");
    const Region& post=c.post;
    // At maximum magnification the intact rear support spans two depths.
    if (post.batches!=1 || post.edge || post.invalid || post.points<6 ||
        (!post.complete() && !(!wide && e.y1>468 && post.points>=30 && post.points<=51 &&
          post.x1-post.x0>215 && post.y1-post.y0>90 && post.q1<2.29*post.q0 &&
          post.q0>.18 && post.q1<.59))) return fail("post");
    const Vec a=c.nose.estimate(), b=c.drive.estimate(), p=c.pod.estimate();
    const double span=(a-b).length();
    if (!(span>6.04 && span<6.39)) return fail("span");
    const Vec f=(a-b)*(1/span), normal=f.cross(b-p);
    const double separation=normal.length();
    if (!(separation>1.27 && separation<1.56)) return fail("axis");
    const Vec side=normal*(-1/separation), u=f.cross(side);
    const Vec center=b+f*(size*nozzle-.08)-u*(size*height+.081);
    const double d=-center.z, scale=d/focal;
    const double x=(.5*(e.x0+e.x1)-centerX)*scale;
    const double y=(.5*(e.y0+e.y1)-centerY)*scale;
    const double w=(e.x1-e.x0)*scale, h=(e.y1-e.y0)*scale;
    const double fore=d-1/e.q1, aft=1/e.q0-d;
    // A small yaw exposes fewer pod faces. At level pitch the top of
    // the post disappears too. Check each support against the current
    // hull before refreshing the rear context across the LOD change.
    if (middle && !e.edge && d>89 && d<150 && centered(e,295,345,222,263) &&
        e.points>=630 && e.points<=690 && c.nose.points>=45 && c.nose.points<=48 &&
        c.drive.points>=36 && c.drive.points<=48 && c.pod.points>=45 && c.pod.points<=54 &&
        c.brace.points>=225 && c.brace.points<=258 &&
        std::fabs(f.x)<.125 && f.y>.015 && f.y<.085 && f.z<-.99 &&
        std::fabs(u.x)<.075 && u.y>.99 && u.z>0 && u.z<.095 &&
        std::fabs(center.x)<.19 && center.y>.16 && center.y<.39 &&
        std::fabs(center.x-x)<.08 && std::fabs(center.y+y-.49)<.06 &&
        w>4.62 && w<4.9 && h>2.56 && h<2.73 &&
        fore>3.94 && fore<4.08 && aft>5.13 && aft<5.36 &&
        span>6.11 && span<6.33 && separation>1.3 && separation<1.39 &&
        (a-p).length()>3.63 && (a-p).length()<4.06 &&
        (b-p).length()>2.81 && (b-p).length()<3.12) {
        const Vec brace=c.brace.estimate(), support=post.estimate();
        const double reach=(b-brace).length(), length=(a-support).length();
        const double offset=(center-support).length();
        const bool shortPost=post.points>=72 && post.points<=78 &&
            offset<.56 && length>2.64 && length<2.84;
        const bool fullPost=post.points>=81 && post.points<=90 &&
            offset>.88 && offset<1.05 && length>2.15 && length<2.42;
        if ((shortPost || fullPost) && (center-brace).length()<1.01 &&
            reach>3.58 && reach<3.76) {
            out={center,side,u,f,size,std::fabs(span/6.14-1),RearZoom,{},Hull::Sable};
            return true;
        }
    }
    if (!(std::fabs(f.x)<.036 && f.y>-.01 && f.y<.255 && f.z<-.966 &&
          std::fabs(u.x)<.075 && u.y>.956 && u.z>-.01 && u.z<.26 &&
          std::fabs(center.x)<.36 && center.y>-.08 && center.y<.86 &&
          std::fabs(center.x-x)<.12 && center.y+y>.28 && center.y+y<1.04 &&
          w>4.4 && w<4.93 && h>2.39 && h<3.72)) return fail("framing");
    const Vec brace=c.brace.estimate(), support=post.estimate();
    if (wide) {
        // A flat rear view hides a row of the side pod and exposes a
        // shorter post. Check both changes before using that combination.
        const bool level=middle && c.pod.points==48 && (post.points==72 || post.points==75) &&
            f.y<.065 && std::fabs(f.x)<.015 && (center-support).length()<.59;
        const double bow=(a-p).length(), tailSpan=(b-p).length(), length=(a-support).length();
        // Losing the aft tip shifts the center of the brace by half of
        // the lost depth. Check that the opposite end stays in place.
        const double reach=(b-brace).length();
        if (e.edge || !centered(e,295,345,222,263) ||
            !(span<6.24 && fore>3.82 && fore<4.19 &&
              (center-brace).length()<1.53 && (center-support).length()<1.12)) return fail("wide-envelope");
        if (level ? !(aft>4.41 && aft<5.41 && reach>3.21 && reach<3.82 &&
                      std::fabs(2*reach-aft-2.11)<.10) :
                    !(aft>5.12 && aft<5.55 && reach>3.46 && reach<4.34)) return fail("reach");
        if (level ? !(bow>3.78 && bow<3.97 && tailSpan>2.77 && tailSpan<2.99 &&
                      length>2.61 && length<2.89) :
                    !(bow>3.53 && bow<3.81 && tailSpan>2.98 && tailSpan<3.26 &&
                      length>2.08 && length<2.44)) return fail("wide-distances");
        if (far ? !(d>151 && d<326 && e.points>=438 && e.points<=516 &&
                    c.pod.points==42 && (post.points==54 || post.points==57)) :
                  !(d>81 && d<177 && e.points>=594 && e.points<=690 &&
                    (level || (c.pod.points==54 && post.points>=81 && post.points<=105)))) return fail("wide-counts");
    } else {
        if (!(d>5.96 && d<99 && e.points>=816 && e.points<=966 && span>6.2 &&
              c.brace.points==15 && c.nose.points>=63 && c.nose.points<=78 &&
              c.drive.points>=18 && c.drive.points<=42 &&
              std::fabs(center.x)<.14 && center.y<.51 &&
              fore>4.04 && fore<4.32 && aft>4.97 && aft<5.39 &&
              (a-brace).length()<.49 && (b-support).length()<.34 &&
              (a-p).length()>2.5 && (a-p).length()<2.72 &&
              (b-p).length()>4.22 && (b-p).length()<4.47)) return fail("tail");
        if (e.edge && !(d<9.2 && e.y1>=478.875 && e.y0>110 && e.x0>35 && e.x1<604)) return fail("edge");
    }
    const unsigned supportBits=RearZoom | (wide ? 0u : unsigned(Chase));
    out={center,side,u,f,size,std::fabs(span/(wide ? 6.14 : 6.29)-1),supportBits,{},Hull::Sable};
    return true;
}
} // namespace sable
