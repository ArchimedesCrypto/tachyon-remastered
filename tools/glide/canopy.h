// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cmath>
#include "plates.h"

namespace canopy {
enum Result { Original, Staging, Displayed };
enum Layer { NoLayer, Overhead, Sill, Console, Window };
struct View {
    uint64_t tag;
    unsigned width, height;
    long triangles;
    double left, top, right, bottom;
};

// The four known forward-view layers all lie on the same fixed camera plane.
constexpr View parts[] = {
    {0x9e8ac1fefffd030bULL, 64,64,8, 169.0,1.0,459.2,32.2},
    {0xc2bc939a6335788fULL,128,32,4, 1.0,412.4,639.0,479.0},
    {0x3b7b330e3c967833ULL,128,64,13,180.2,352.8,453.3,479.0},
    {0xd74377f194bdcc74ULL,256,128,15,1.0,1.0,639.0,462.4}
};

template<class Triangle>
Layer layer(const materials::Key& k, const Triangle* v, long count, bool write, bool blend) {
    if (!v || k.format != 5 || k.palette != 0x4d118319 || write == blend) return NoLayer;
    for (unsigned i = 0; i < 4; ++i) {
        const View& p = parts[i];
        if (k.tag != p.tag || k.width != p.width || k.height != p.height ||
            count != p.triangles || blend != (i==3)) continue;
        double left = 640, top = 480, right = 0, bottom = 0;
        for (long j = 0; j < count; ++j) {
            const auto& t = v[j];
            if (t.az != 1 || t.bz != 1 || t.cz != 1) return NoLayer;
            const double x[] = {t.ax,t.bx,t.cx}, y[] = {t.ay,t.by,t.cy};
            for (int n = 0; n < 3; ++n) {
                if (!(x[n] >= 0 && x[n] <= 640 && y[n] >= 0 && y[n] <= 480)) return NoLayer;
                if (x[n] < left) left = x[n];
                if (x[n] > right) right = x[n];
                if (y[n] < top) top = y[n];
                if (y[n] > bottom) bottom = y[n];
            }
        }
        if (std::fabs(left-p.left) > 1.5 || std::fabs(right-p.right) > 1.5 ||
            std::fabs(top-p.top) > 1.5 || std::fabs(bottom-p.bottom) > 1.5) return NoLayer;
        return Layer(i+1);
    }
    return NoLayer;
}

Result submit(const materials::Key& key, const TVertexStruct* v, long count, bool textured);
void end();
void flush();
void present();
void release();
}
