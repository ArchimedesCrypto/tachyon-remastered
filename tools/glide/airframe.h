// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "depth_grid.h"

namespace airframe {
// Measured camera limits for the study origin. A clipped stern needs
// additional clearance on the projected model bounds before submission.
inline bool centerDepth(const registration::Frame& at,double depth) {
    if (at.hull==registration::Hull::Sable) {
        if ((at.support&registration::RearZoom) && at.view.units==1) return depth>5.96;
        if ((at.support&(registration::Handoff|registration::Corridor)) && at.view.units==1)
            return depth>7.15;
        return depth>8.1;
    }
    if ((at.support&registration::Corridor) && at.view.units==1) return depth>7;
    if ((at.support&registration::Approach) && (at.support&registration::Chase) &&
        at.view.units==1) return depth>10.75;
    return depth>12;
}
// Two detail levels of the independent study share a longitudinal set
// of boxes. A single box invents corners ahead of the wings in a tight
// flyby. Project the union into one conservative rectangle and depth range.
// Both endpoints of every edge must be inside it, including edges which
// join different slices. No retail model data enters these bounds.
struct Slices {
    struct Part {
        float lo[3]{33,33,33}, hi[3]{-33,-33,-33};
    } parts[64];
    void add(const float* p) {
        // The pack reader has already limited all positions to [-32,32].
        const unsigned index=unsigned(p[2]+32);
        Part& block=parts[index<64 ? index : 63];
        for (unsigned i=0;i<3;++i) {
            if (p[i]<block.lo[i]) block.lo[i]=p[i];
            if (p[i]>block.hi[i]) block.hi[i]=p[i];
        }
    }
    bool project(const registration::Frame& at, registration::Vec center, double scale,
                 registration::Box& bounds) const {
        for (const Part& part:parts) {
            if (part.lo[2]>part.hi[2]) continue;
            for (unsigned i=0;i<8;++i) {
                const auto p=center+(at.across*(i&1 ? part.hi[0] : part.lo[0])+
                                     at.up*(i&2 ? part.hi[1] : part.lo[1])+
                                     at.forward*(i&4 ? part.hi[2] : part.lo[2]))*scale;
                if (!(p.z < -1.35) || !bounds.project(p,at.view)) return false;
            }
        }
        return bounds.valid();
    }
};
bool available();
void endFrame();
unsigned footprint(bool single);
bool draw(const registration::Frame& pose, const registration::DepthGrid& background,
          bool distant=false, const registration::Box* miniature=nullptr);
// Optional survey. Replay the last distant mesh with all writes masked.
// Return -1 if the driver cannot measure the surviving depth samples.
int visibleSamples(const registration::Frame& pose, const registration::DepthGrid& background);
void release();
}
