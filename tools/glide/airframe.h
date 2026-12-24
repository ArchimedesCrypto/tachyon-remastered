// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "depth_grid.h"

namespace airframe {
// Measured camera limits for the study origin. A clipped stern needs
// additional clearance on the projected model bounds before submission.
inline bool centerDepth(const registration::Frame& at,double depth) {
    if (at.hull==registration::Hull::Sable) return depth>8.1;
    if ((at.support&registration::Approach) && (at.support&registration::Chase) &&
        at.view.units==1) return depth>10.75;
    return depth>12;
}
bool available();
unsigned footprint(bool single);
bool draw(const registration::Frame& pose, const registration::DepthGrid& background,
          bool distant=false);
void release();
}
