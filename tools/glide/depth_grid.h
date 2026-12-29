// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "registration.h"

namespace registration {
// A conservative bound on a draw in 640 x 480 window coordinates.
// Reciprocal depth is positive and grows toward the camera.
struct Box {
    double left = 1e9, top = 1e9, right = -1e9, bottom = -1e9;
    double farQ = 1e9, nearQ = 0;
    bool add(double x, double y, double q) {
        if (!(std::isfinite(x) && std::isfinite(y) && q > 0 && q < 1)) return false;
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        if (y > bottom) bottom = y;
        if (q > nearQ) nearQ = q;
        if (q < farQ) farQ = q;
        return true;
    }
    bool project(Vec v, View view = {}) {
        if (!(v.z < -1)) return false;
        const double q = -1/v.z;
        return add(view.x + focal*v.x*q, view.y - focal*v.y*q, q/view.units);
    }
    bool valid() const {
        return left <= right && top <= bottom && farQ > 0 && farQ <= nearQ && nearQ < 1 &&
               std::isfinite(left) && std::isfinite(top) && std::isfinite(right) && std::isfinite(bottom);
    }
};

// A small untextured opaque draw can be depth tested directly. The general
// path below remains in effect for unknown sizes, HUD and background depths.
template<class Triangle>
bool depthBatch(const Triangle* v,long n,long limit=8) {
    if (!v || n<1 || n>limit) return false;
    Box b;
    for (long i=0;i<n;++i) {
        const auto& t=v[i];
        if (!b.add(t.ax,t.ay,t.az) || !b.add(t.bx,t.by,t.bz) || !b.add(t.cx,t.cy,t.cz)) return false;
    }
    return b.valid() && b.nearQ<.95 && b.left>=-.125 && b.right<=640.125 &&
           b.top>=-.125 && b.bottom<=480.125;
}

// Track only the nearest depth per tile. Expand the area by a logical pixel
// and take the nearest corner across the entire rectangle for each triangle.
// Only known background passes use this. A tie or overlap is inconclusive.
struct DepthGrid {
    static constexpr int step = 4, width = 640/step, height = 480/step;
    double nearest[height][width] = {};
    bool active = false;

    static int cell(double v, int count) {
        return v <= 0 ? 0 : v >= count*step ? count-1 : int(v)/step;
    }

    void reset() {
        if (!active) return;
        for (auto& row : nearest) for (auto& q : row) q = 0;
        active = false;
    }
    bool mark(const Box& bounds) {
        if (!bounds.valid() || bounds.left < -.125 || bounds.top < -.125 ||
            bounds.right > 640.125 || bounds.bottom > 480.125) return false;
        active = true;
        const int right = cell(bounds.right+1, width), end = cell(bounds.bottom+1, height);
        for (int row = cell(bounds.top-1,height); row <= end; ++row) {
            for (int col = cell(bounds.left-1,width); col <= right; ++col) {
                auto& q = nearest[row][col];
                if (q < bounds.nearQ) q = bounds.nearQ;
            }
        }
        return true;
    }
    bool behind(const Box& bounds,double* peak=nullptr) const {
        if (peak) *peak=0;
        if (!bounds.valid()) return false;
        if (!active) return true;
        const int right = cell(bounds.right,width), end = cell(bounds.bottom,height);
        for (int row = cell(bounds.top,height); row <= end; ++row)
            for (int col = cell(bounds.left,width); col <= right; ++col)
                if (peak) {
                    if (nearest[row][col]>*peak) *peak=nearest[row][col];
                } else if (nearest[row][col] >= bounds.farQ) return false;
        return !peak || *peak<bounds.farQ;
    }
    bool behind(const Region& r,double* peak=nullptr) const {
        if (r.invalid) {
            if (peak) *peak=0;
            return false;
        }
        return behind(Box{r.x0,r.y0,r.x1,r.y1,r.q0,r.q1},peak);
    }
};
} // namespace registration
