// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "instruments.h"

namespace instruments { namespace courier {
constexpr uint64_t display=0xfd47d3d804de8fc0ULL, legend=0xb464667db692b33bULL,
                   profile=0xb753ce9fc0d58180ULL, corners=0x82d210cf8fb2e953ULL,
                   lamps=0x8827dd41eea72d28ULL;

inline bool supported(const materials::Key& k) {
    return !k.palette && k.width==256 && k.height==256 && k.format==2 &&
           (k.tag==display || k.tag==legend || k.tag==profile || k.tag==corners || k.tag==lamps);
}

inline bool bezel(const Panel& p) { return p.signal.same(0,.498,.035); }

inline bool insets(const Panel* p, long n) {
    if (n!=14 || !bezel(p[0]) || !black(p+1,13) || !p[0].box.at(537,346,96,120) ||
        !p[1].box.at(240,340,41,12) || !p[2].box.at(143,452,41,12) ||
        !p[7].box.at(392,362,121,26) || !p[8].box.at(392,422,121,26) ||
        !p[13].box.at(539,348,92,116)) return false;
    for (int i=0;i<4;++i)
        if (!p[3+i].box.at(25,382+14*i,103,7) ||
            !p[9+i].box.at(288,340+97*(i/2)+16*(i%2),83,13)) return false;
    return true;
}

inline bool charge(const Rect& b, int y) {
    return b.top==y && b.left==392 && b.width>=1 && b.width<=121 && b.height==3;
}

// The reticle shares its draw with the live bar clips. Require the original
// order and draw only present bars. This leaves the radar blips untouched.
inline int slot(const Rect& b) {
    if (b.top==431 && b.height==32 && b.left>=190 && b.right()<=276 && b.width>0) return 1;
    if (b.left==25 && b.height==3 && b.width>=0 && b.width<=103 &&
        b.top>=386 && b.top<=428 && (b.top-386)%14==0) return 2+(b.top-386)/14;
    if (b.left>=47 && b.right()<=128 && b.top==462 && b.height==3 &&
        (b.width>0 || (b.width==0 && (b.left==47 || b.left==128)))) return 6;
    return -1;
}

// A throttle or power row at zero can be two triangles on one vertical
// line. Keep that slot in the sequence check, but never paint its pixels.
template<class Triangle>
inline bool emptyBar(const Triangle* v,const Offset& shift,Panel& out) {
    if (!v) return false;
    const double x=v[0].ax, y=v[0].ay<v[0].by ? v[0].ay : v[0].by;
    const double top=v[0].cy<y ? v[0].cy : y;
    if (!(x>=0 && x<=640 && top>=0 && top<=477) || x!=int(x) || top!=int(top)) return false;
    Rect b{int(x),int(top),0,3};
    if (slot(shift.local(b))<2) return false;
    for (int i=0;i<2;++i) {
        const auto& t=v[i];
        if (t.az!=0 || t.bz!=0 || t.cz!=0 || t.ax!=x || t.bx!=x || t.cx!=x ||
            (t.ay!=top && t.ay!=top+3) || (t.by!=top && t.by!=top+3) ||
            (t.cy!=top && t.cy!=top+3) || (t.ay==t.by && t.by==t.cy)) return false;
    }
    out={b,{}};
    return true;
}

inline bool aiming(const Panel* p,long n) {
    if (n<1 || n>7 || !p[0].box.at(296,218,51,48) || !bezel(p[0])) return false;
    int last=0;
    for (long i=1;i<n;++i) {
        int current=slot(p[i].box);
        if (current<=last) return false;
        last=current;
    }
    return true;
}

// No persistent cockpit mode. Only accept a new anchor after the matching
// windshield, and require the paired label strips before changing its inserts.
inline Gauge identify(const materials::Key& k, Panel* p, long n, Offset& offset, unsigned seen) {
    if (!supported(k) || !p || n<1 || n>14) return Skip;
    if (!(seen&((1u<<Backing)|(1u<<Port)))) {
        if (k.tag==display && n==1 && black(p,1) &&
            offset.registerRadar(HudRegistration::Mako,p->box,{150,361,129,87})) {
            p->box=offset.local(p->box);
            return Backing;
        }
        if (k.tag!=legend || n!=2) return Skip;
        if (!hud().current(HudRegistration::Mako)) {
            hud().reject("Mako missing radar");
            return Skip;
        }
        Offset held{hud().x,hud().y};
        const Gauge g=identify(k,p,n,held,1u<<Backing);
        if (g==Port) offset=held;
        else hud().reject("Mako legend geometry");
        return g;
    }
    for (long i=0;i<n;++i) p[i].box=offset.local(p[i].box);
    if (k.tag==legend && n==2) {
        offset.restore(p[0].box,{25,338,256,128});
        offset.restore(p[1].box,{281,338,256,128});
    }
    if (k.tag==display && n==14) {
        offset.restore(p[0].box,{537,346,96,120});
        offset.restore(p[13].box,{539,348,92,116});
        offset.restore(p[12].box,{288,453,83,13});
    }
    if (k.tag==legend && n==2 && bezel(p[0]) && bezel(p[1]) &&
        p[0].box.at(25,338,256,128) && p[1].box.at(281,338,256,128)) return Port;
    if (!(seen&(1u<<Port))) return Skip;
    if (k.tag==display && insets(p,n)) return Fields;
    if (!(seen&(1u<<Fields))) return Skip;
    if (k.tag==display && aiming(p,n)) return Sight;
    if (k.tag==corners && n==2 && p[0].box.at(266,357,15,15) && p[1].box.at(143,432,15,15) &&
        p[0].signal.same(.039,.039,.039) && p[1].signal.same(.039,.039,.039)) return Rims;
    if (k.tag==profile && n==3 && p[0].box.at(313,379,46,36) &&
        p[1].box.at(286,373,84,26) && p[2].box.at(290,394,96,38)) return Shields;
    if (k.tag==display && (n==2 || n==3) && charge(p[0].box,385) && charge(p[1].box,445) &&
        (n==2 || (p[2].box.at(519,368,5,61) && p[2].signal.same(.498,0,0)))) return Meters;
    if (k.tag==lamps && n==2 && p[0].box.at(498,362,5,5) && p[1].box.at(498,422,5,5))
        return Starboard;
    return Skip;
}
} } // namespace instruments::courier
