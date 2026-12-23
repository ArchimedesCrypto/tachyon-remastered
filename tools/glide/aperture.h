// SPDX-License-Identifier: LGPL-2.1-or-later
// Identify only the light passes supported by the current Sol study.
// The live frame selects the phase, including while paused or in a cutaway.
#pragma once
#include "plates.h"
struct TColorStruct;

namespace aperture {
enum Pass { Other, Veil, Beacon, Glint, Mote, Sun, Corona, Tunnel, Wake, Drift, Count };
struct Effect {
    Pass pass=Other;
    float phase=0;
};
constexpr uint64_t fields[] = {
    0x8a23ce9b0e448bd9ULL,0xde00075a356c6172ULL,0x479be3932c630b61ULL,0xc26560d6724b6439ULL,
    0x99ba3e407bf414a4ULL,0xeff21eb0c7337057ULL,0xf9b16f1c83180c33ULL,0xc8d5be6add3155b0ULL,
    0x736ab27d3676586aULL,0xb36c9cb67ad8fdc8ULL,0x7330aefbde2d344dULL,0x5a25c86a4c45b859ULL,
    0xf32496c266f350d4ULL,0xbdc8d77371b2362aULL,0xaa40a8d884ff93b6ULL,0x6625a02f64df1877ULL
};
constexpr uint64_t beacons[] = {
    0xd79a68e31ee80382ULL,0xe2596e778c5946d7ULL,0x2b981b113a4c629aULL,0x90019b70a57db3a2ULL,
    0xf60a7aad236788f5ULL,0x77beef4d86575faeULL,0x0097a2e86fef61d8ULL,0x9e1703c1ab781725ULL
};
// The two tunnel layers advance independently, often skipping a frame
// on the faster inner layer. A phase is local to exactly one light draw.
constexpr uint64_t outer[] = {
    0x34068808ba32466dULL,0x88d828e2ea8b2cb1ULL,0xf57e1fc95113c4ccULL,0x301ac5e0f0de3a3aULL,
    0xeff6e75386465e43ULL,0x2f77886a7575dff6ULL,0x972412da96fadca2ULL,0x4daf6b9731e9e10aULL,
    0x7a6daa81eae91d6cULL,0x288f8f25e74f3434ULL,0x82ba23ac9c8badacULL,0x2d93a0656093a02fULL,
    0x88e45e03ef7cfa7dULL,0x0530113162d38a69ULL,0xbb360dda964576d1ULL,0x844dcc3ed1454f30ULL,
    0xf109fb9033dd0dc1ULL,0x2fe893e92928ef11ULL,0x28dcc3b547029d05ULL,0x212969e6cb84e344ULL,
    0x3a0d23b6c3a524a1ULL,0x1a63230cf878aecbULL,0xb98b94566a778949ULL,0x7bc30af4543237ffULL,
    0xcd1b260005fe9d51ULL,0x18c19020c8640d79ULL,0x85b8f4f67ccb3a97ULL,0xb1b75aabf1e2ded4ULL,
    0xdff1664284f73e23ULL,0x7eb5ab553c2a2a43ULL,0x581e556789a27886ULL,0x225933ddaa32af78ULL
};
constexpr uint64_t inner[] = {
    0xfaead7293417f4aeULL,0x3ced7389e174c5e6ULL,0xbfbd5c292e24e252ULL,0xa8089ee332f717f2ULL,
    0x65041f35e4df8366ULL,0x53dd98ee499c7732ULL,0xc3fef7951f3b6bb2ULL,0x69355fbf7e180c9aULL,
    0x16b7adb8f83fc1e2ULL,0x481e01bed604b21aULL,0xc34d57748d6d9576ULL,0x9c7a75b9af24b8beULL,
    0x4b1ec7a0052f8d6eULL,0xa1c5f57587b9e462ULL,0x610ec4ccd383ac5aULL,0x57bfcf2a0d21a9baULL
};
template<unsigned N>
inline Effect cycle(Pass pass,uint64_t tag,const uint64_t (&frames)[N]) {
    for (unsigned i=0;i<N;++i)
        if (tag==frames[i]) return {pass,6.28318530718f*i/N};
    return {};
}
inline Effect identify(const materials::Key& k,long n,bool blended) {
    if (k.format!=5 || n<=0 || n>256) return {};
    if (k.palette==0x24057737 && k.width==128 && k.height==128 && n<=12) {
        if (!blended && k.tag==0x3cb6df30f3075f98ULL) return {Sun};
        if (blended && k.tag==0x894f8343075a77b9ULL) return {Corona};
    }
    if (!blended) return {};
    if (k.palette==0x9c3414d7 && k.width==32 && k.height==32) {
        const Effect wall=cycle(Tunnel,k.tag,outer);
        if (wall.pass) return wall;
        return cycle(Wake,k.tag,inner);
    }
    if (k.palette==0xae191379 && k.width==64 && k.height==64) {
        const Effect field=cycle(Veil,k.tag,fields);
        if (field.pass) return field;
        if (n<=8) return cycle(Beacon,k.tag,beacons);
    }
    if (k.palette==0xa297b655 && k.width==64 && k.height==32 && n<=8 &&
        k.tag==0xd9531b017490d073ULL) return {Glint};
    if (k.palette==0xc3ede574 && k.width==16 && k.height==32 && n<=32 &&
        k.tag==0x3aa8babd9d1d864bULL) return {Mote};
    if (k.palette==0x85d20256 && k.width==8 && k.height==32 && n<=8 &&
        k.tag==0x2ea1c6c1a6015fe8ULL) return {Drift};
    return {};
}
inline bool canHold(Pass pass) {
    return pass==Mote || pass==Drift || pass==Veil || pass==Beacon || pass==Glint ||
           pass==Tunnel || pass==Wake;
}
bool draw(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count);
bool hold(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count);
void finish();
void release();
} // namespace aperture
