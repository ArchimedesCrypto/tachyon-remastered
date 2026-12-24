// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "registration.h"

namespace chaseview {
using namespace registration;

// Only the duration of a validated cockpit or steady stern view persists.
// A match from this secondary path can never renew the allowance.
struct Context {
    unsigned remaining=0;
    void advance(bool enabled,bool cabin,bool blocked,bool rear) {
        if (!enabled || blocked) remaining=0;
        else if (cabin) remaining=144;
        else if (rear) remaining=36;
        else if (remaining) --remaining;
    }
};

// A long zoom can spend several seconds outside the close-view range.
// Recognize an ordinary, centered stern view anew as the camera returns.
// Never refresh the allowance using a pose inferred by the fallback.
inline bool zoom(const Candidate& c,const Frame& pose,bool fullSky,bool single) {
    return fullSky && single && c.palette==0x4d118319 && c.batches==28 &&
           pose.hull==Hull::Kite && !pose.support && pose.view.units==1 &&
           c.nose.complete() && c.nose.points==9 && c.drive.complete() &&
           c.drive.batches==2 && c.pod.complete() && c.post.complete() &&
           c.spine.complete() && c.spine.points==18 && c.crown.complete() &&
           c.crown.points==12 && c.brace.batches==1 && c.brace.points==3 &&
           !c.brace.invalid && !c.brace.edge && pose.error<.05 &&
           pose.origin.z< -16 && pose.origin.z> -65 &&
           std::fabs(pose.origin.x)<.24 && std::fabs(pose.origin.y)<.25 &&
           std::fabs(pose.forward.x)<.022 && pose.forward.y>.11 &&
           pose.forward.y<.212 && pose.forward.z<-.97 && pose.up.y>.94 &&
           std::fabs(pose.up.x)<.22;
}

inline double dot(Vec a,Vec b) { return a.x*b.x+a.y*b.y+a.z*b.z; }
inline bool bounded(const Region& r,unsigned least,unsigned most) {
    return !r.invalid && r.points>=least && r.points<=most &&
           r.x1-r.x0>.1 && r.y1-r.y0>.1 && r.q0>1./38 && r.q1<1./5 &&
           r.q1<1.7*r.q0;
}

// The F2 camera crosses the edge of both aft references at once. Solve
// a new basis from three centerline regions. Their transverse separation
// fixes roll. A grazing tip or tiny remnant of the drive needs independent
// confirmation on the opposite side of the ship.
inline bool fit(const Candidate& c,Frame& out,bool fullSky,bool recent) {
    const Region& e=c.envelope;
    if (!recent || !fullSky || c.palette!=0x4d118319 || c.batches<26 || c.batches>28 ||
        e.invalid || e.points<990 || e.points>1440 || !(e.q0>1./32 && e.q1<1./5.25 &&
        e.q1>1./14 && e.q0<e.q1 && e.x0<99 && e.x1>548 && e.y0<209 && e.y1>325) ||
        c.backgroundQ>=e.q0 || (c.foregroundQ && c.foregroundQ<=e.q1)) return false;
    const bool clipped=c.drive.edge || c.pod.edge || c.post.edge;
    const bool slim=c.brace.points==3;
    const bool lowerRim=c.drive.batches==1 && c.drive.edge && c.post.edge &&
        c.drive.y0>436 && c.drive.y1>=478.875 && c.drive.points<=66;
    const bool upperRim=c.pod.edge && c.pod.y0<=1.125 && c.pod.y1<85 &&
        c.drive.batches==2 && c.drive.points>=102 && c.post.points>=27;
    const bool grazing=c.nose.edge && c.nose.x0<=1.125 && c.nose.x1>42 &&
        c.nose.x1<77 && c.nose.y0>99 && c.nose.y1<224 &&
        c.drive.complete() && c.post.complete() && upperRim;
    const bool bothEdges=c.batches==26 && c.drive.batches==2 &&
        c.drive.edge && c.post.edge && c.drive.y0>408 && c.drive.y1>=478.875 &&
        c.pod.edge && c.pod.y0<=1.125 && c.pod.y1<146;
    const bool sliver=lowerRim && c.drive.points<15 && c.drive.y0>470 && c.pod.complete();
    if ((c.batches==26 && !lowerRim && !grazing && !bothEdges) || (!clipped && !slim) || (clipped && !e.edge) || (!lowerRim && c.drive.batches!=2) ||
        c.post.batches!=1 || c.pod.batches!=1 || c.brace.batches!=1 ||
        c.spine.batches!=1 || c.chin.batches!=1 || c.crown.batches!=1 || c.nose.batches!=1 ||
        !(grazing ? bounded(c.nose,93,111) : c.nose.complete()) || !c.spine.complete() || !c.chin.complete() || !c.crown.complete() ||
        c.spine.points!=18 || c.crown.points!=12 || c.chin.points<30 || c.chin.points>66 ||
        c.nose.points<9 || (!grazing && c.nose.points>90) || c.brace.edge ||
        !bounded(c.brace,3,27) || !bounded(c.drive,sliver ? 6 : (lowerRim ? 15 : 24),231) ||
        !bounded(c.post,24,96) || !bounded(c.pod,upperRim ? 72 : 99,174)) return false;

    const Vec b=c.spine.estimate(), a=c.nose.estimate()-b, lower=c.chin.estimate()-b;
    const double span=a.length();
    // Two extents of the forward reference appear as its far face turns
    // away. Neither changes the physical size of the model.
    const double reach=(grazing || span>6.4) ? 6.615 : 6.185;
    const double chord=std::sqrt(reach*reach+.805*.805);
    const double error=std::fabs(span/chord-1);
    const Vec side=a.cross(lower);
    const double area=side.length();
    if (!(error<.043 && area>4.35 && area<6.55)) return false;
    const Vec across=side*(1/area), along=a*(1/span);
    const Vec forward=(along*reach + along.cross(across)*.805)*(1/chord);
    const Vec up=forward.cross(across);
    const Vec origin=b-up*.805+forward*.383;
    const double d=-origin.z;
    if (!(d>(sliver ? 10.1 : 10.35) && d<16.75 && std::fabs(origin.x)<.62 && std::fabs(origin.y)<.52 &&
          forward.x>(grazing ? -1. : -.96) && forward.x<.075 && forward.y>.145 && forward.y<.795 &&
          forward.z<-.015 && up.x>-.13 && up.x<.31 && up.y>.395 && up.z>.1 &&
          1./e.q1<d-.65 && 1./e.q1>d-6.55 && 1./e.q0>d+3.15 && 1./e.q0<d+14.65))
        return false;
    if (slim && !(c.nose.points==9 && d>12 && forward.z<-.93 &&
                  std::fabs(forward.x)<.07 && up.y>.9)) return false;
    const Vec sideCheck=c.brace.estimate()-b, crest=c.crown.estimate()-b;
    if (!(dot(lower,up)>-1.55 && dot(lower,up)<-1.12 &&
          dot(lower,forward)>3.74 && dot(lower,forward)<4.27 &&
          dot(sideCheck,across)>-3.53 && dot(sideCheck,across)<-2.84 &&
          dot(sideCheck,up)>-1.39 && dot(sideCheck,up)<-.07 &&
          dot(sideCheck,forward)>2.29 && dot(sideCheck,forward)<3.09 &&
          (crest-up*.25+forward*.41).length()<.19)) return false;
    constexpr double scale=11.32/14.95;
    const Vec drive=origin-forward*(6.75*scale);
    if (!((c.drive.estimate()-drive).length()<(c.drive.edge ? 1.27 : .65) &&
          (c.post.estimate()-drive+up*.151-forward*1.701).length()<.79)) return false;
    if (grazing || sliver || bothEdges || (upperRim && c.pod.points<99 &&
                              (!c.drive.complete() || !c.post.complete()))) {
        const Vec sidePod=c.pod.estimate()-drive;
        if (!(dot(sidePod,across)>-6.97 && dot(sidePod,across)<-6.14 &&
              std::fabs(dot(sidePod,up))<.95 && dot(sidePod,forward)>6.87 &&
              dot(sidePod,forward)<8.15)) return false;
    }
    if (grazing && !(forward.x<-.89 && forward.y<.43 && d>12 &&
                   (c.drive.estimate()-drive).length()<.39 && error<.041)) return false;
    const double left=centerX+drive.x*focal/(-drive.z);
    const double top=centerY-drive.y*focal/(-drive.z);
    // A remaining sliver at the lower edge can show only the far side
    // of the socket. The independent 3D distance check still applies.
    const double margin=sliver ? 46 : (lowerRim ? 32 : 8);
    if (!(left>c.drive.x0-margin && left<c.drive.x1+margin && top>c.drive.y0-8 &&
          top<c.drive.y1+(c.drive.edge ? 126 : 8))) return false;
    unsigned flags=Approach|Chase;
    if (e.edge) flags|=Edge;
    if (c.drive.edge) flags|=WithoutDrive;
    if (c.pod.edge) flags|=WithoutPod;
    if (d<=16) flags|=Close;
    out={origin,across,up,forward,scale,error,flags};
    return true;
}
} // namespace chaseview
