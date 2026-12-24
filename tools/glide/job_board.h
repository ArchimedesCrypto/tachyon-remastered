// SPDX-License-Identifier: LGPL-2.1-or-later
// Match the station's flat job board once per presentation. The application
// supplies the offers, status, images, button states, selection and scrolling.
#pragma once
#include "map_keys.h"
struct TVertexStruct;
struct TColorStruct;
struct TTextureStruct;

namespace contracts {
using instruments::Rect;
constexpr uint64_t sheet[6]={
    0x4a5865b6f23f8070ULL,0x2903a9a7cf85ffacULL,0xe84369a231374e7aULL,
    0x6ae566152f5da50dULL,0xd0bff2f5d582971fULL,0x61e53a3d4d8ed355ULL
};

inline bool sprite(const materials::Key& k, unsigned width, unsigned height) {
    return k.format==11 && k.width==width && k.height==height && !k.palette;
}

enum Border { Other, Plain, Choice, Hover };
inline Border border(const materials::Key& k) {
    if (!sprite(k,128,128)) return Other;
    if (k.tag==0x2690475fc5836325ULL) return Plain;
    if (k.tag==0xcbac8418ecc55c55ULL) return Choice;
    if (k.tag==0xb29b924116be1d45ULL) return Hover;
    return Other;
}

inline int row(const Rect& b) {
    if (b.left!=339 || b.width!=128 || b.height!=96) return -1;
    return b.top==61 ? 0 : b.top==186 ? 1 : b.top==310 ? 2 : -1;
}

// The same picture may move between rows or remain selected off the list.
// These are stable artwork slots. The two training stations have distinct pictures.
constexpr uint64_t cards[]={
    0xc2c01edbd3de0d36ULL,0x4608741984a37fffULL,0xb45b44f77e185faeULL,
    0x2aa93aa666527aa4ULL,0x83910b1b21b4cd6eULL,
    0x69662384d95c18f9ULL,0xdb97d8c52bb22fb7ULL,0x00e552110fc7fcbfULL,0xbb93517a54ddc867ULL
};
inline unsigned cardIndex(const materials::Key& k) {
    if (!sprite(k,128,128) || !k.tag) return 0;
    for (unsigned i=0;i<sizeof(cards)/sizeof(cards[0]);++i)
        if (k.tag==cards[i]) return i+1;
    return 0;
}
inline unsigned position(const Rect& b) {
    if (b.left!=340 || b.width!=126 || b.height!=94) return 0;
    return b.top==62 ? 1u : b.top==187 ? 2u : b.top==311 ? 4u : 0u;
}
// A static illustration can cover the whole window. A moving badge is
// rendered separately and uses screen() below, even after the list scrolls.
constexpr uint64_t stills[]={0x6d8aa39e28076ca1ULL,0x9162f33790c20b70ULL};
constexpr unsigned cardCount=sizeof(cards)/sizeof(cards[0]);
constexpr unsigned fileCount=cardCount+sizeof(stills)/sizeof(stills[0]);
inline unsigned stillIndex(const materials::Key& k,const Rect& b) {
    if (!sprite(k,256,256) || !b.at(38,15,256,161)) return 0;
    for (unsigned i=cardCount;i<fileCount;++i)
        if (k.tag==stills[i-cardCount]) return i+1;
    return 0;
}
enum Screen { UnknownScreen, Course, Union, Corporation, SolPreview, SolGovernment };
inline Screen screen(const materials::Key& k, const Rect& b) {
    if (!sprite(k,256,256) || !b.at(38,15,256,161)) return UnknownScreen;
    switch (k.tag) {
        case 0xd5c55308aea623a0ULL: return Course;
        case 0x6bd3896ed977ebf5ULL: return Union;
        case 0x5b573b133e562c68ULL: return Corporation;
        case 0x3503754063d43787ULL: return SolPreview;
        case 0xab7ca17593f4e6c7ULL: return SolGovernment;
        default: return UnknownScreen;
    }
}

enum Arrow { Unknown, Up, Down, UpFocus, DownFocus, UpHeld, DownHeld };
inline Arrow rockerFace(const materials::Key& k) {
    if (!sprite(k,16,16)) return Unknown;
    switch (k.tag) {
        case 0xaa60db7282a2ac33ULL: return Up;
        case 0x9625c98f24211d58ULL: return Down;
        case 0xb13bfb14982c08adULL: return UpFocus;
        case 0xb4999f6e06841fe5ULL: return DownFocus;
        case 0x113e1b0c952e8746ULL: return UpHeld;
        case 0xae8e841a11b91e33ULL: return DownHeld;
        default: return Unknown;
    }
}

inline int scroll(const materials::Key& k, const Rect& b) {
    const auto face=rockerFace(k);
    if (face==Up || face==UpFocus || face==UpHeld) {
        if (b.at(299,240,13,16)) return 0;
        if (b.at(604,53,13,16)) return 2;
    }
    if (face==Down || face==DownFocus || face==DownHeld) {
        if (b.at(299,363,13,16)) return 1;
        if (b.at(604,394,13,16)) return 3;
    }
    return -1;
}

// The original thumb consists of nine adjacent vertical strokes. Preserve
// its live position and size. The right control is independent of the text.
template<class Vertices,class Color>
int railColumn(const Vertices& v,const Color& c) {
    if (v.ax!=v.bx || v.ax!=std::floor(v.ax) || v.az!=1 || v.bz!=1 || !(v.ay<v.by) ||
        c.ar!=0 || c.br!=0 || c.aa!=0 || c.ba!=0 || c.ag!=c.bg || c.ab!=c.bb ||
        !instruments::Paint{c.ar,c.ag,c.ab}.same(0,132./256,37./256)) return -1;
    if (v.ax>=606 && v.ax<=614 && v.ay>=70 && v.by<=394) return int(v.ax)-606;
    if (v.ax>=301 && v.ax<=309 && v.ay>=257 && v.by<=363) return int(v.ax)-301;
    return -1;
}

inline navigation::Button action(const materials::Key& k,const Rect& b) {
    // The two stations and the Galactic Map use the same frames and states.
    if (b.at(66,386,208,29)) return navigation::buttonFace(k,true);
    if (b.at(500,441,140,29)) return navigation::buttonFace(k,false);
    return navigation::None;
}

inline unsigned bezel(const materials::Key& k, const Rect& b) {
    if (sprite(k,256,256) && k.tag==0x8b2dfe8cc6c6b41dULL && b.at(23,0,256,204)) return 1;
    if (sprite(k,32,256) && k.tag==0x0cbde1e551ae7378ULL && b.at(279,0,32,204)) return 2;
    return 0;
}

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count);
bool indicator(const TVertexStruct& v, const TColorStruct& c);
void present();
void release();
} // namespace contracts
