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
bool rectangle(const Triangle* tri, Rect& r, int rightLimit=640, int margin=0) {
    if (!tri || margin<0 || margin>96 || rightLimit<1 || rightLimit>2048) return false;
    int left=rightLimit+margin, top=480+margin, right=-margin, bottom=-margin;
    int x[6], y[6];
    for (int i = 0; i < 2; ++i) {
        const auto& t = tri[i];
        if (t.az != 0 || t.bz != 0 || t.cz != 0) return false;
        const double px[] = {t.ax,t.bx,t.cx}, py[] = {t.ay,t.by,t.cy};
        for (int j = 0; j < 3; ++j) {
            if (!(px[j]>=-margin && px[j]<=rightLimit+margin &&
                  py[j]>=-margin && py[j]<=480+margin)) return false;
            const int ix=int(std::round(px[j])), iy=int(std::round(py[j]));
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

// Only station callers with a material and layout check opt into this.
// Keep the original batch intact for Glide fallthrough and perspective draws.
template<class Triangle>
bool stationPair(const Triangle* v, Triangle (&pair)[2]) {
    if (!v || !std::isfinite(v->az)) return false;
    for (int i=0;i<2;++i) {
        auto& t=pair[i];
        t=v[i];
        if (t.az!=v->az || t.bz!=v->az || t.cz!=v->az) return false;
        t.az=t.bz=t.cz=0;
        t.ax=std::round(t.ax); t.bx=std::round(t.bx); t.cx=std::round(t.cx);
        t.ay=std::round(t.ay); t.by=std::round(t.by); t.cy=std::round(t.cy);
    }
    return true;
}

// The canopy owns the lifetime of a registration. Only a complete radar
// refreshes it, and a camera change or an untagged frame invalidates it.
struct HudRegistration {
    enum Family { NoneActive, Bora, Mako } family=NoneActive;
    int x=0,y=0;
    unsigned age=3;
    bool visible=false;
    void (*report)(const char*)=nullptr;
    bool current(Family f) const { return visible && family==f && age<=2; }
    void reject(const char* reason) const { if (visible && report) report(reason); }
};
inline HudRegistration& hud() {
    static HudRegistration state;
    return state;
}
constexpr int hudSway=16;

struct Paint {
    double r, g, b;
    bool same(double red, double green, double blue) const {
        return std::fabs(r-red) < .005 && std::fabs(g-green) < .005 && std::fabs(b-blue) < .005;
    }
};

// Accept flat, opaque signals by default. All six corners must agree before suppressing
// a batch. Fades, interpolation, extra indicators and unfamiliar layouts pass through.
struct Panel {
    Rect box;
    Paint signal;
    double alpha=1;
    template<class Triangle, class Color>
    bool read(const Triangle* vertices, const Color* colors, double opacity=1, int rightLimit=640, int margin=0) {
        if (!margin && hud().visible && rightLimit==640) margin=hudSway;
        if (!colors || !rectangle(vertices, box, rightLimit, margin)) return false;
        alpha=colors->aa;
        if (!(alpha>=0 && alpha<=1)) return false;
        signal = {colors->ar, colors->ag, colors->ab};
        if (!(signal.r >= 0 && signal.r <= 1 && signal.g >= 0 && signal.g <= 1 &&
              signal.b >= 0 && signal.b <= 1)) return false;
        for (int i = 0; i < 2; ++i) {
            const auto& c = colors[i];
            if (c.aa!=alpha || !(std::fabs(c.aa-opacity)<1e-6) || c.ba!=c.aa || c.ca!=c.aa ||
                c.ar != signal.r || c.ag != signal.g || c.ab != signal.b ||
                c.br != signal.r || c.bg != signal.g || c.bb != signal.b ||
                c.cr != signal.r || c.cg != signal.g || c.cb != signal.b) return false;
        }
        return true;
    }
};

enum Gauge { Skip, Backing, Sight, Shields, Port, Starboard, Rims, Fields,
             Bay, Tint, Meters, GaugeCount };

inline bool baseTone(const Paint& p) {
    return p.r > .21 && p.r < .25 && p.g >= 0 && p.g < .022 && std::fabs(p.b-.5) < .005;
}

inline bool black(const Panel* p, long n) {
    for (long i = 0; i < n; ++i) if (!p[i].signal.same(0,0,0)) return false;
    return true;
}

// The values arrive as clipped bars. Never derive a power level from the pilot
// settings or fill an absent row. Power allocation grows outwards from x = 577.
inline int meter(const Rect& b) {
    if (b.width == 21 && b.height > 0 && b.height <= 60) {
        if (b.left == 396 && b.bottom() == 424) return 0;
        if (b.left == 227 && b.bottom() == 423) return 1;
    }
    if (b.height == 6 && b.width > 0 && b.width <= 98 && b.left+b.right() == 1154 &&
        b.top >= 414 && b.top <= 456 && (b.top-414)%14 == 0) return 2+(b.top-414)/14;
    return -1;
}

inline bool meters(const Panel* p, long n) {
    if (n < 1 || n > 6) return false;
    int last = -1;
    for (long i = 0; i < n; ++i) {
        const int slot = meter(p[i].box);
        if (slot <= last) return false;
        last = slot;
    }
    return true;
}

inline bool fields(const Panel* p, long n) {
    if (n != 10 || !black(p,n)) return false;
    for (int i = 0; i < 4; ++i)
        if (!p[i].box.at(526,413+14*i,102,8) ||
            !p[i+6].box.at(242+80*(i/2),346+16*(i%2),79,13)) return false;
    return p[4].box.at(99,399,119,26) && p[5].box.at(99,439,119,26);
}

inline Gauge identify(Sheet id, const Panel* p, long n) {
    if (!p || n < 1) return Skip;
    if (id == Dial && n == 1 && p->box.at(257,379,129,87) && p->signal.same(0,0,0))
        return Backing;
    if (id == Corners && n == 1 && p->box.at(301,223,37,37) && p->signal.same(.5,0,.5))
        return Sight;
    if (id == Ship && n == 3 && p[0].box.at(438,412,56,33) &&
        p[1].box.at(421,404,82,29) && p[2].box.at(421,425,85,33)) return Shields;
    if (n == 2 && baseTone(p[0].signal) && baseTone(p[1].signal)) {
        if (id == Corners && p[0].box.at(3,348,93,119) && p[1].box.at(96,338,256,128))
            return Port;
        if (id == Dial && p[0].box.at(352,338,256,128) && p[1].box.at(608,381,29,84))
            return Starboard;
    }
    if (id == Corners && n == 3 && baseTone(p[0].signal) && black(p+1,2) &&
        p[0].box.at(3,313,7,45) && p[1].box.at(183,361,41,15) && p[2].box.at(419,361,41,15))
        return Rims;
    if (id == Marks && fields(p,n)) return Fields;
    if (id == Corners && n == 1 && p->box.at(5,355,89,91) && black(p,1)) return Bay;
    if (id == Fill && n == 3 && black(p,n) && p[0].box.at(96,383,147,78) &&
        p[1].box.at(401,383,208,78) && p[2].box.at(608,383,27,78)) return Tint;
    if (id == Marks && meters(p,n)) return Meters;
    return Skip;
}

// The radar, sight, instruments and numerals share an integer movement.
// Use the black radar rectangle as the primary registration.
// Validate in panel coordinates but leave all game-supplied vertices alone.
struct Offset {
    int x=0, y=0;
    bool moved() const { return x!=0 || y!=0; }
    Rect local(Rect r) const {
        r.left-=x; r.top-=y;
        return r;
    }
    static constexpr int sway=hudSway;
    bool registerRadar(HudRegistration::Family family, Rect b, Rect ref) {
        auto& h=hud();
        const bool cockpit=h.visible && h.family==family;
        const int limit=cockpit ? sway : 7;
        const Offset shift{b.left-ref.left,b.top-ref.top};
        if (b.width==ref.width && b.height==ref.height &&
            std::abs(shift.x)<=limit && std::abs(shift.y)<=limit) {
            *this=shift;
            if (cockpit) { h.x=x; h.y=y; h.age=0; }
            return true;
        }
        // A clipped backing must lie inside the previous one and keep
        // two adjacent edges. Tiny fragments cannot establish a pose.
        if (h.current(family)) {
            const Rect r=Offset{h.x,h.y}.local(b);
            if (r.width*2>=ref.width && r.height*2>=ref.height &&
                r.left>=ref.left && r.top>=ref.top && r.right()<=ref.right() &&
                r.bottom()<=ref.bottom() && (r.left==ref.left || r.right()==ref.right()) &&
                (r.top==ref.top || r.bottom()==ref.bottom())) {
                *this={h.x,h.y};
                return true;
            }
        }
        h.reject("HUD radar geometry or sway");
        return false;
    }
    // Restore only edges cut exactly at the logical raster boundary.
    void restore(Rect& b,Rect ref) const {
        if (b.left==-x && b.left>ref.left && b.right()==ref.right()) {
            b.left=ref.left; b.width=ref.width;
        }
        if (b.right()==640-x && b.right()<ref.right() && b.left==ref.left) b.width=ref.width;
        if (b.bottom()==480-y && b.bottom()<ref.bottom() && b.top==ref.top) b.height=ref.height;
    }
    Gauge normalize(Sheet id, Panel* p, long n, bool anchored, int limit=3) {
        if (!p || n<1 || n>10) return Skip;
        if (!anchored) {
            if (id!=Dial || n!=1) return Skip;
            const Offset shift{p->box.left-257,p->box.top-379};
            if (std::abs(shift.x)>limit || std::abs(shift.y)>limit) return Skip;
            Panel base{shift.local(p->box),p->signal};
            if (identify(id,&base,1)!=Backing) return Skip;
            *this=shift;
            *p=base;
            return Backing;
        }
        for (long i=0;i<n;++i) p[i].box=local(p[i].box);
        // The outer housing can be clipped at the raster edge during sway.
        // Restore only the clipped side before checking the complete layout.
        if (n==2 && id==Corners && x< -3 && p[0].box.left==-x && p[0].box.right()==96) {
            p[0].box.left=3;
            p[0].box.width=93;
        }
        if (n==2 && id==Dial && x>3 && p[1].box.right()==640-x && p[1].box.left==608)
            p[1].box.width=29;
        return identify(id,p,n);
    }
};
} // namespace instruments
