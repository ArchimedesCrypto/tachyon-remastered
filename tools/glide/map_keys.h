// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "instruments.h"

namespace navigation {
using instruments::Rect;

enum Theme { Green, Amber, Violet };
struct Sheet { Theme theme; uint64_t tags[6]; };

// Match one sheet from the first tile through the last. Restart on a new
// top-left tile, but never combine tiles from different sheets or themes.
struct TileSequence {
    unsigned next=0, candidate=0;
    template<unsigned N>
    const Sheet* accept(const materials::Key& k, const Rect& box, const Sheet (&pages)[N]) {
        if (box.left==0 && box.top==0) {
            next=0;
            candidate=0;
            while (candidate<N && k.tag!=pages[candidate].tags[0]) ++candidate;
        }
        const unsigned i=next;
        const int x=int(i%3)*256, y=int(i/3)*256;
        if (candidate>=N || i>=6 || k.tag!=pages[candidate].tags[i] || k.format!=11 || k.palette!=0 ||
            k.width!=(x==512 ? 128u : 256u) || k.height!=256 ||
            !box.at(x,y,x==512 ? 128 : 256,y ? 224 : 256)) {
            next=0;
            return nullptr;
        }
        if (++next<6) return nullptr;
        next=0;
        return &pages[candidate];
    }
};

// FNV-1a over zero-padded little-endian ARGB1555 uploads. MAP.MNU
// specifies GAL_MAP for Revert/EXIT. MAP_BKGD is the separate chart art.
constexpr Sheet sheets[]={
    {Green, { // GGAL_MAP.PCX
        0xddfcb91456829879ULL,0x9664b94340db49ecULL,0x7b0ead41f3ff639bULL,
        0xa9e8033fefc44fc0ULL,0xb09321a780b1c715ULL,0x52f13207b71f5cf6ULL}},
    {Amber, { // AGAL_MAP.PCX
        0xa2f5f8d351457a64ULL,0xac09f1f8f2924d67ULL,0xab85b79a94abc7baULL,
        0x2d338ee5528590d0ULL,0x92cdba538b4a2ff9ULL,0xc30b92ecb5aaecfdULL}},
    {Violet, { // GAL_MAP.PCX
        0x77c169c0739029d9ULL,0xbc1090fbe908eba5ULL,0xe0023b64bee7f5e9ULL,
        0x6fdf668077a4eb13ULL,0xfebe5497a211ad76ULL,0x563eb1f8a0f6a780ULL}},
    {Violet, { // MAP_BKGD.PCX
        0xd68bd219c35acb30ULL,0xa1d2d077d048260bULL,0x9832dc965b5a9a67ULL,
        0xd784e86c3b0667fbULL,0xbf810a685ba6c721ULL,0xd39c47b6edc8de12ULL}},
};

struct CursorKeys { uint64_t normal, hot, zoom; };
constexpr CursorKeys cursors[]={
    {0x89556260e1598118ULL,0xf745085d9fee787bULL,0xaf1f71f56945b221ULL},
    {0xb91bb157dda7bc56ULL,0xf745085d9fee787bULL,0xf9ef9e964e0eab40ULL},
    {0x0f4144b61a4a11feULL,0x43a72e3edf807b7bULL,0x8f127ae4315cbab4ULL},
};

struct Cloud { uint64_t key; Rect box; unsigned height; };
constexpr Cloud clouds[]={
    {0x5dcb50f7a0214a69ULL,{447,211,176,188},256},
    {0xfc3ddf07934372ddULL,{175,36,179,190},256},
    {0x704cba8f69766c10ULL,{28,276,135,139},256},
    {0xe05680d4072c4011ULL,{43,56,115,108},256},
    {0x5bd30074401ef22fULL,{385,58,151,185},256},
    {0x1375088dce55315dULL,{154,225,152,71},128},
    {0x95110cefd19bf4a1ULL,{252,252,166,166},256}
};

inline int cloud(const materials::Key& k, const Rect& b) {
    if (k.width!=256 || k.format!=11 || k.palette) return -1;
    for (unsigned i=0;i<7;++i) {
        const auto& c=clouds[i];
        if (k.tag==c.key && k.height==c.height &&
            b.at(c.box.left,c.box.top,c.box.width,c.box.height)) return int(i);
    }
    return -1;
}

enum Mark { Other, Ordinary, Base, Active, ActiveBase, Location, Destination };
inline Mark mark(const materials::Key& k) {
    if (k.width!=32 || k.height!=32 || k.format!=11 || k.palette) return Other;
    switch (k.tag) {
    case 0xe0d611ef610a99d8ULL: return Ordinary;
    case 0x8e706bb69b208d41ULL: return Base;
    case 0xce4d4eb8df00496bULL: return Active;
    case 0x3c7beec77a5b2bbbULL: return ActiveBase;
    case 0xedcbcce042af45fdULL: return Location;
    case 0xabed7b610c262c45ULL: return Destination;
    default: return Other;
    }
}

inline int corner(const materials::Key& k, const Rect& b, Theme theme) {
    if (k.width!=16 || k.height!=16 || k.format!=11 || k.palette) return -1;
    constexpr uint64_t ids[][4]={
        {0x5262dbe42a6520baULL,0x5072ab87a95f9aaaULL,0x159d792faeb6b37eULL,0x217b8bca6596e31eULL},
        {0x05290f99aad15297ULL,0xe47e6ad3a939f757ULL,0x376405cc670ee53fULL,0x0d302e14542e7e8fULL},
        {0x8c730f3713bf8e8aULL,0x26532df735906362ULL,0xa45278adfffdc8c4ULL,0xe27420b9e2074922ULL},
    };
    for (int i=0;i<4;++i)
        if (k.tag==ids[theme][i] && b.at(i%2 ? 604 : 19,i>1 ? 397 : 32,16,16)) return i;
    return -1;
}
// Two adjacent triangles in a rotating 32-unit marker. Extract the common
// diagonal without relying on winding or on the order of the six vertices.
struct Ring {
    double x=0, y=0, angle=0;
    template<class Triangle>
    bool read(const Triangle* t, unsigned side=32) {
        if (!t || (side!=32 && side!=256)) return false;
        double px[6],py[6];
        for (int i=0;i<2;++i) {
            const auto& a=t[i];
            if (a.az!=0 || a.bz!=0 || a.cz!=0) return false;
            px[3*i]=a.ax; px[3*i+1]=a.bx; px[3*i+2]=a.cx;
            py[3*i]=a.ay; py[3*i+1]=a.by; py[3*i+2]=a.cy;
        }
        const double margin=side;
        for (int i=0;i<6;++i) if (!(px[i]>=-margin && px[i]<=640+margin &&
                                    py[i]>=-margin && py[i]<=480+margin)) return false;
        auto d2=[&](int a, int b) {
            const double u=px[a]-px[b], v=py[a]-py[b];
            return u*u+v*v;
        };
        int a=-1,b=-1,p=-1,q=-1;
        for (int i=0;i<3;++i) {
            if (d2(i,3)<.001 || d2(i,4)<.001 || d2(i,5)<.001) {
                if (a==-1) a=i;
                else b=i;
            } else p=i;
        }
        if (a<0 || b<0 || p<0) return false;
        for (int i=3;i<6;++i)
            if (d2(a,i)>.001 && d2(b,i)>.001) {
                if (q!=-1) return false;
                q=i;
            }
        // Each screen endpoint is rounded to 1/16. Bound the *length*
        // error, including diagonal views at both sprite scales.
        const double diagonal=std::sqrt(2.)*side;
        auto fits=[&](int i,int j,double length) {
            return std::fabs(std::sqrt(d2(i,j))-length)<.09;
        };
        if (q<0 || !fits(a,b,diagonal) || !fits(p,q,diagonal) ||
            !fits(a,p,side) || !fits(a,q,side) || !fits(b,p,side) || !fits(b,q,side)) return false;
        x=.5*(px[a]+px[b]);
        y=.5*(py[a]+py[b]);
        x=std::round(x*2)*.5;
        y=std::round(y*2)*.5;
        angle=std::atan2(py[p]-py[a],px[p]-px[a]);
        return x>=19 && x<=620 && y>=32 && y<=413;
    }
};

enum Track { Unknown, Path, Crossing, Selected };
template<class Vertex, class Color>
Track track(const Vertex& v, const Color& c) {
    const auto onChart=[](double x, double y) {
        return x>=19 && y>=32 && x<=620 && y<=413;
    };
    if (!onChart(v.ax,v.ay) || !onChart(v.bx,v.by) ||
        (v.ax==v.bx && v.ay==v.by) || v.az!=1 || v.bz!=1 || c.aa!=0 || c.ba!=0 ||
        c.ar!=c.br || c.ag!=c.bg || c.ab!=c.bb || c.ab!=0) return Unknown;
    const instruments::Paint p{c.ar,c.ag,c.ab};
    if (p.same(0,200./256,0)) return Path;
    if (p.same(200./256,0,0)) return Crossing;
    if (p.same(255./256,255./256,0)) return Selected;
    return Unknown;
}

enum Button { None, Reset, ResetFocus, ResetDown, Back, BackFocus, BackDown };
inline bool resetButton(Button k) { return k==Reset || k==ResetFocus || k==ResetDown; }
inline Button buttonFace(const materials::Key& k, bool primary, Theme theme) {
    if (k.width!=256 || k.height!=32 || k.format!=11 || k.palette) return None;
    // NAV4 and NAV3 each have normal, focus and pressed cells.
    constexpr uint64_t faces[][6]={
        {0x526c66219d42903dULL,0xdb59945fcbffe78aULL,0x5fb02e5c76e6c66dULL,
         0x8cb709b739d48411ULL,0xc471f5cac965e443ULL,0x1eb4b2b2319b55f5ULL},
        {0x0eb68d51d6f3bf75ULL,0x3b9e4040aa2794f6ULL,0x94e604d3020c5480ULL,
         0x594c0e9be282b75dULL,0x42236231f61f1552ULL,0x7f54f5955927d20eULL},
        {0xf17f91f35fc54d65ULL,0xe5ffac70d7551393ULL,0x3a3a202ba0d4cb77ULL,
         0x2058e984fa53679fULL,0xf041f7a6251f7a4fULL,0x4ad63dd213d2c27dULL},
    };
    const int start=primary ? Reset : Back;
    for (int i=start;i<start+3;++i)
        if (k.tag==faces[theme][i-1]) return Button(i);
    return None;
}
inline Button button(const materials::Key& k, const Rect& b, Theme theme=Green) {
    if (b.at(300,423,208,29)) return buttonFace(k,true,theme);
    if (b.at(514,423,140,29)) return buttonFace(k,false,theme);
    return None;
}
} // namespace navigation
