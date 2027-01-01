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
constexpr navigation::Sheet sheets[]={
    {navigation::Green, { // GJOBBKGD.PCX
        0x4a5865b6f23f8070ULL,0x2903a9a7cf85ffacULL,0xe84369a231374e7aULL,
        0x6ae566152f5da50dULL,0xd0bff2f5d582971fULL,0x61e53a3d4d8ed355ULL}},
    {navigation::Amber, { // AJOBBKGD.PCX
        0x78cfbd66890b3ec3ULL,0x679dcaacb238736cULL,0x781ef9de9ba66675ULL,
        0x2a64c94be1b04fa7ULL,0xb1f9b60d55124266ULL,0xb59a595f382de531ULL}},
    {navigation::Violet, { // JOB_BKGD.PCX
        0x721b386554e09d49ULL,0x3b618df5d821150dULL,0x0b8bbb3f141577b9ULL,
        0x2f7fd15ee5f3214fULL,0x6030f37d901715cdULL,0x4bfd6c3c26d8db63ULL}},
};

inline bool sprite(const materials::Key& k, unsigned width, unsigned height) {
    return k.format==11 && k.width==width && k.height==height && !k.palette;
}

enum Border { Other, Plain, Choice, Hover };
inline Border border(const materials::Key& k, navigation::Theme theme=navigation::Green) {
    if (!sprite(k,128,128)) return Other;
    constexpr uint64_t borders[][3]={
        {0x2690475fc5836325ULL,0xcbac8418ecc55c55ULL,0xb29b924116be1d45ULL},
        {0x2690475fc5836325ULL,0xdd0f46d8b6bebf5dULL,0xb2802a12cbb5a045ULL},
        {0xcccfa39d10ec2325ULL,0xa4c6ae0aec8e4dadULL,0x3216a61125fc1295ULL},
    };
    for (int i=Plain;i<=Hover;++i)
        if (k.tag==borders[theme][i-1]) return Border(i);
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
enum Screen { UnknownScreen, Course, Union, Corporation, Patrol, JobStill };
inline Screen completionFace(const materials::Key& k,const Rect& b) {
    if (!sprite(k,256,256) || !b.at(350,100,256,161)) return UnknownScreen;
    switch (k.tag) {
    case 0xd5c55308aea623a0ULL: case 0xef00ee3bbd6013a0ULL: return Course;
    case 0x6bd3896ed977ebf5ULL: case 0xff45364a15796c71ULL: return Union;
    case 0x5b573b133e562c68ULL: case 0xf5270f5dd97d5c68ULL: return Corporation;
    case 0xf87e0a28d5f93b1dULL: case 0x0cf628289d29331dULL: return Patrol;
    case 0x9162f33790c20b70ULL: case 0x84f23743832db770ULL: return JobStill;
    default: return UnknownScreen;
    }
}
bool completion(Screen face,navigation::Theme theme,const Rect& box);

// Check all six perspective-divided coordinates against the submitted quad.
// Accept texel centres as well as pixel boundaries, including a clipped exit.
template<class V,class T>
bool pictureUV(const V* vertices,const T* uv,const Rect& b,int width,int height,int rows) {
    for (int j=0;j<2;++j) {
        const auto& v=vertices[j];
        const auto& t=uv[j];
        auto match=[&](double x,double y,double u,double h,double q) {
            return q>0 && q==uv[0].aoow && std::abs(u/q*width-(x-b.left))<=.51 &&
                std::abs(h/q*height-(y-b.top)*rows/b.height)<=.51;
        };
        if (!match(v.ax,v.ay,t.as,t.at,t.aoow) || !match(v.bx,v.by,t.bs,t.bt,t.boow) ||
            !match(v.cx,v.cy,t.cs,t.ct,t.coow)) return false;
    }
    return true;
}
inline Screen screen(const materials::Key& k, const Rect& b) {
    if (!sprite(k,256,256) || !b.at(38,15,256,161)) return UnknownScreen;
    switch (k.tag) {
        case 0xd5c55308aea623a0ULL: return Course;
        case 0x6bd3896ed977ebf5ULL: return Union;
        case 0x5b573b133e562c68ULL: return Corporation;
        default: return UnknownScreen;
    }
}

enum Arrow { Unknown, Up, Down, UpFocus, DownFocus, UpHeld, DownHeld };
inline Arrow rockerFace(const materials::Key& k, navigation::Theme theme=navigation::Green) {
    if (!sprite(k,16,16)) return Unknown;
    constexpr uint64_t arrows[][6]={
        {0xaa60db7282a2ac33ULL,0x9625c98f24211d58ULL,0xb13bfb14982c08adULL,
         0xb4999f6e06841fe5ULL,0x113e1b0c952e8746ULL,0xae8e841a11b91e33ULL},
        {0xfaaf8b813ecede0dULL,0x7705193c5919b529ULL,0x9cd40af7b4675c9bULL,
         0xdd70673dc35aed6fULL,0x4bad1498abb5b4d8ULL,0x53b339cede3637a8ULL},
        {0xa6bc3523e44dbb33ULL,0x85d8df929e918ac2ULL,0xc7db805306e70789ULL,
         0xcfcf75e4be44e959ULL,0x0866589227c8e389ULL,0x95448efd24bfd101ULL},
    };
    for (int i=Up;i<=DownHeld;++i)
        if (k.tag==arrows[theme][i-1]) return Arrow(i);
    return Unknown;
}

inline int scroll(const materials::Key& k, const Rect& b, navigation::Theme theme=navigation::Green) {
    const auto face=rockerFace(k,theme);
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

inline navigation::Button action(const materials::Key& k,const Rect& b, navigation::Theme theme=navigation::Green) {
    // The two stations and the Galactic Map use the same frames and states.
    if (b.at(66,386,208,29)) return navigation::buttonFace(k,true,theme);
    if (b.at(500,441,140,29)) return navigation::buttonFace(k,false,theme);
    return navigation::None;
}

inline unsigned bezel(const materials::Key& k, const Rect& b, navigation::Theme theme=navigation::Green) {
    constexpr uint64_t monitor[][2]={
        {0x8b2dfe8cc6c6b41dULL,0x0cbde1e551ae7378ULL},
        {0xabace8c285ac50d0ULL,0xaaac31ff89136063ULL},
        {0xd3db295dec60d4f6ULL,0x366873b804bed45dULL},
    };
    if (sprite(k,256,256) && k.tag==monitor[theme][0] && b.at(23,0,256,204)) return 1;
    if (sprite(k,32,256) && k.tag==monitor[theme][1] && b.at(279,0,32,204)) return 2;
    return 0;
}

bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count);
bool indicator(const TVertexStruct& v, const TColorStruct& c);
void present();
void release();
} // namespace contracts
