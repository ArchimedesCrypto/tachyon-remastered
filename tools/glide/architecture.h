// SPDX-License-Identifier: LGPL-2.1-or-later
// Material roles for the first gate study. No sampling of the old paint.
#pragma once
#include "yard.h"
struct TColorStruct;

namespace architecture {
enum Role {
    Unknown, Crown, Shroud, Rail, Fin, Cladding, Plenum, Lip, Rib,
    Spine, Conduit, Liner, Hub, RoleCount
};
struct Surface {
    uint64_t tag;
    unsigned w,h;
    Role role;
};

// The same surface may change material identity with distance. Use the
// complete key, not a shared palette or an order-dependent list index.
constexpr Surface gate[]={
    {0x8e239745b2337da3ULL,128,128,Crown},  {0xa385dadff3a77ee9ULL,64,64,Crown},
    {0xdef5b278f05b5780ULL,128,64,Shroud},  {0x078a0e33cd10cb90ULL,64,32,Shroud},
    {0x4eb5bd93060c1f7bULL,32,32,Rail},     {0xcb06a831f3fff70cULL,64,32,Fin},
    {0x0be74ca57ebc7744ULL,128,128,Cladding},{0xc2ffb4b77cddfa49ULL,64,64,Cladding},
    {0x485f4f474d57c0eaULL,64,64,Plenum},   {0xf8844feabea1d381ULL,32,32,Plenum},
    {0xb92fdaa6a3d41b43ULL,32,32,Lip},      {0x886a4a779e21972eULL,8,8,Lip},
    {0x952f6fcf68d25967ULL,64,64,Rib},
    {0x61b2f1ff2602a166ULL,128,128,Spine},  {0xa93bd1a0e7d663a7ULL,64,64,Spine},
    {0x8ed03b7111160d24ULL,64,128,Conduit}, {0x3c562c48e69d6699ULL,32,64,Conduit},
    {0xc3f4fc4337a12d34ULL,64,16,Liner},    {0xbbe4d3c601da4081ULL,32,8,Liner},
    {0x7a9c796e04c7b682ULL,256,128,Hub},    {0xbb68983a86a9e802ULL,128,64,Hub}
};
inline Role identify(const materials::Key& k,long n) {
    if (k.format!=5 || k.palette!=0xf43f6dde || n<1 || n>256) return Unknown;
    for (const auto& s:gate)
        if (s.tag==k.tag && s.w==k.width && s.h==k.height) return s.role;
    return Unknown;
}

yard::Finish launchBay(const materials::Key&,const TVertexStruct*,long);
bool draw(const materials::Key&,const TVertexStruct*,const TColorStruct*,const TTextureStruct*,long,
          yard::Finish launch);
bool shadow(const materials::Key&,const TVertexStruct*,const TColorStruct*,const TTextureStruct*,long);
void release();
} // namespace architecture
