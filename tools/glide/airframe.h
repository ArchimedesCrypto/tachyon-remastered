// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "depth_grid.h"

namespace airframe {
bool available();
unsigned footprint(bool single);
bool draw(const registration::Frame& pose, const registration::DepthGrid& background,
          bool distant=false);
void release();
}
