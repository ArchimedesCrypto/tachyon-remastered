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
    bool at(int x, int y, int w, int h) const {
        return left == x && top == y && width == w && height == h;
    }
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

struct Paint {
    double r, g, b;
    bool same(double red, double green, double blue) const {
        return std::fabs(r-red) < .005 && std::fabs(g-green) < .005 && std::fabs(b-blue) < .005;
    }
};

// Only accept flat, opaque signals. All six corners must agree before suppressing
// a batch. Fades, interpolation, extra indicators and unfamiliar layouts pass through.
struct Panel {
    Rect box;
    Paint signal;
    template<class Triangle, class Color>
    bool read(const Triangle* vertices, const Color* colors) {
        if (!colors || !rectangle(vertices, box)) return false;
        signal = {colors->ar, colors->ag, colors->ab};
        if (!(signal.r >= 0 && signal.r <= 1 && signal.g >= 0 && signal.g <= 1 &&
              signal.b >= 0 && signal.b <= 1)) return false;
        for (int i = 0; i < 2; ++i) {
            const auto& c = colors[i];
            if (c.aa != 1 || c.ba != 1 || c.ca != 1 ||
                c.ar != signal.r || c.ag != signal.g || c.ab != signal.b ||
                c.br != signal.r || c.bg != signal.g || c.bb != signal.b ||
                c.cr != signal.r || c.cg != signal.g || c.cb != signal.b) return false;
        }
        return true;
    }
};

enum Gauge { Skip, Backing, Sight, Shields, GaugeCount };

inline Gauge identify(Sheet id, const Panel* p, long n) {
    if (!p || n < 1) return Skip;
    if (id == Dial && n == 1 && p->box.at(257,379,129,87) && p->signal.same(0,0,0))
        return Backing;
    if (id == Corners && n == 1 && p->box.at(301,223,37,37) && p->signal.same(.5,0,.5))
        return Sight;
    if (id == Ship && n == 3 && p[0].box.at(438,412,56,33) &&
        p[1].box.at(421,404,82,29) && p[2].box.at(421,425,85,33)) return Shields;
    return Skip;
}
} // namespace instruments
