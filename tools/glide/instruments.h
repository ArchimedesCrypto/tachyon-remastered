// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cmath>
#include "plates.h"

namespace instruments {
enum Sheet { None, Dial, Corners, Marks, Fill, Ship };

inline Sheet sheet(const materials::Key& k) {
    if (k.format != 2 || k.palette || k.width != k.height) return None;
    if (k.width == 128 && k.tag == 0xab5fbcbbfff3ed7aULL) return Ship;
    if (k.width != 256) return None;
    switch (k.tag) {
    case 0x82d210cf8fb2e953ULL: return Dial;
    case 0x43f45f8b53b8e995ULL: return Corners;
    case 0x8827dd41eea72d28ULL: return Marks;
    case 0x059e5035861cba45ULL: return Fill;
    default: return None;
    }
}

// Collapse an axis-aligned two-triangle instrument to its screen rectangle.
// Rotated marks, world draws and clipped or malformed shapes stay unchanged.
struct Rect {
    int left, top, width, height;
    int right() const { return left + width; }
    int bottom() const { return top + height; }
};

template<class Triangle>
bool rectangle(const Triangle* tri, Rect& r) {
    if (!tri) return false;
    int left = 640, top = 480, right = 0, bottom = 0;
    int x[6], y[6];
    for (int i = 0; i < 2; ++i) {
        const auto& t = tri[i];
        if (t.az != 0 || t.bz != 0 || t.cz != 0) return false;
        const double px[] = {t.ax,t.bx,t.cx}, py[] = {t.ay,t.by,t.cy};
        for (int j = 0; j < 3; ++j) {
            if (!(px[j] >= 0 && px[j] <= 640 && py[j] >= 0 && py[j] <= 480)) return false;
            const int ix = int(px[j]+.5), iy = int(py[j]+.5);
            if (std::fabs(px[j]-ix) > .01 || std::fabs(py[j]-iy) > .01) return false;
            x[3*i+j] = ix;
            y[3*i+j] = iy;
            if (ix < left) left = ix;
            if (ix > right) right = ix;
            if (iy < top) top = iy;
            if (iy > bottom) bottom = iy;
        }
    }
    if (left >= right || top >= bottom) return false;
    int mask[2] = {};
    for (int i = 0; i < 6; ++i) {
        if ((x[i] != left && x[i] != right) || (y[i] != top && y[i] != bottom)) return false;
        const int bit = 1 << ((x[i] == right) + 2*(y[i] == bottom));
        if (mask[i/3] & bit) return false;
        mask[i/3] |= bit;
    }
    const int common = mask[0]&mask[1];
    if (common != 6 && common != 9) return false;
    r = {left,top,right-left,bottom-top};
    return true;
}
} // namespace instruments
