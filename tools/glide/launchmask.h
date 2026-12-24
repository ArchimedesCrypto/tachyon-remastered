// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "registration.h"

// The first departure image is a horizontal strip only eight logical
// pixels high. Neither the original driver nor the model supplies a pose.
namespace launchmask {
using namespace registration;

inline bool band(double top,double bottom) {
    return std::fabs(top-236)<.09 && std::fabs(bottom-244)<.09;
}
inline bool opening(bool textured,long n,double left,double top,double right,double bottom) {
    return !textured && n==8 && std::fabs(left-1)<.09 && std::fabs(right-639)<.09 &&
           band(top,bottom);
}
inline bool within(const Region& r,const Region& e,unsigned batches,unsigned points) {
    return !r.invalid && !r.edge && r.batches==batches && r.points==points &&
           r.x0>=e.x0 && r.x1<=e.x1 && r.x1-r.x0>1 &&
           r.q0>=e.q0 && r.q1<=e.q1 && r.q1>r.q0;
}
inline bool fit(const Candidate& c,Frame& out,bool masked) {
    const Region& e=c.envelope;
    if (!masked || c.palette!=0x4d118319 || c.batches!=20 || c.backgroundQ ||
        c.foregroundQ || e.invalid || e.edge || e.points!=525 ||
        !band(e.y0,e.y1) || !(e.x0>182 && e.x0<191 && e.x1>536 && e.x1<551 &&
        e.q0>1./44 && e.q0<1./41 && e.q1>1./35 && e.q1<1./33) ||
        c.nose.batches || c.pod.batches || c.spine.batches || c.crown.batches ||
        !within(c.drive,e,2,84) || !band(c.drive.y0,c.drive.y1) ||
        !within(c.chin,e,1,36) || !band(c.chin.y0,c.chin.y1) ||
        !within(c.post,e,1,18) || !band(c.post.y0,c.post.y1) ||
        !within(c.brace,e,1,15) || !(c.brace.y0>242 && c.brace.y0<243.75 &&
        std::fabs(c.brace.y1-e.y1)<.09)) return false;
    const Vec b=c.drive.estimate();
    // Use the observed drive-to-keel chord. Correct for the vertical
    // offset and the visible side of the keel. Roll is an estimate from
    // the first unobstructed shot and is valid only inside the mask.
    const Vec chord=c.chin.estimate()-b+Vec{0,.54,.46};
    const double span=chord.length();
    if (!(span>8.46 && span<9.01 && b.z<-35.45 && b.z>-36.55 &&
          b.x>-6.78 && b.x<-6.15)) return false;
    const Vec f=chord*(1/span);
    if (!(f.x>.97 && f.z<-.13 && f.z>-.215 && f.y>.04 && f.y<.09)) return false;
    const Vec side=Vec{0,.92,.39}.cross(f);
    const Vec x=side*(1/side.length()), u=f.cross(x);
    // The narrow opening cuts the post and brace on different faces.
    const Vec aft=c.post.estimate()-b, a=c.brace.estimate()-b;
    if (!((a+x*3.12-u*.64-f*7.01).length()<.29 &&
          (aft+x*.76-u*.2-f*1.75).length()<.24)) return false;
    constexpr double scale=11.32/14.95;
    out={b+f*(6.75*scale),x,u,f,scale,std::fabs(span/8.75-1),Opening};
    return true;
}

// Intersect any existing scissor with the logical image. Round inward.
// Keep the bottom edge inside the observed 35 active rows at 2160p.
inline bool intersect(const int* view,int* rect) {
    if (view[2]<640 || view[2]>16384 || view[3]<480 || view[3]>16384 ||
        rect[2]<=0 || rect[3]<=0) return false;
    const int low=view[1]+int(std::ceil(236.125*view[3]/480.-.5));
    const int high=view[1]+int(std::floor(244.*view[3]/480.));
    const int begin=rect[1]>low ? rect[1] : low;
    const int end=rect[1]+rect[3]<high ? rect[1]+rect[3] : high;
    if (end<=begin) return false;
    rect[1]=begin;
    rect[3]=end-begin;
    return true;
}
} // namespace launchmask
