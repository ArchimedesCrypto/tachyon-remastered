// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"

namespace sky {
enum Kind { Other, Nebula, FogField, FogFrame, Planet };
struct Entry { uint64_t tag; Kind kind; };

// Largest level, little-endian opaque ARGB1555. These identify candidate
// uploads only. Neither a sector binding nor a draw type follows from a PCX.
constexpr Entry entries[] = {
    {0x4d061aebb9a3fda7ULL, Nebula}, // NEB_1
    {0xf57d8abd818493c8ULL, Nebula}, // NEB_2
    {0x32eae204c4ee5a5fULL, Nebula}, // NEB_3
    {0xa0788eae2b22c32dULL, Nebula}, // NEB_4
    {0x06c64acbaa97caa2ULL, Nebula}, // NEB_5
    {0x88cf4af9886da130ULL, Nebula}, // NEB_6
    {0xd5aecf6b416c7e7eULL, Nebula}, // NEB_7
    {0xd0cff4811fccae58ULL, FogField}, // FOGBLUE
    {0x5f26dc7b344b36e4ULL, FogField}, // FOGCYAN
    {0xae08e44f2717326eULL, FogField}, // FOGDBLU
    {0xd9438d4f0b78220fULL, FogField}, // FOGGREEN
    {0x1b5e0d87b7745aafULL, FogField}, // FOGLORNG
    {0x1b55087c9846b1a3ULL, FogField}, // FOGLTGRN
    {0x2135ac90403fd267ULL, FogField}, // FOGRED
    {0xf5c75a2a4b0b119eULL, FogField}, // FOGTEST
    {0xed9e1b17f7031e78ULL, FogField}, // FOGVIO
    {0x6fb988f8ea85e8e1ULL, FogFrame}, // FOG1_01
    {0xe3e90ab8439acb29ULL, FogFrame}, // FOG1_02
    {0x5c3990d870b44214ULL, FogFrame}, // FOG1_03
    {0x67399890bfe174e8ULL, FogFrame}, // FOG1_04
    {0x3bc8e8565e72fbe1ULL, FogFrame}, // FOG1_05
    {0x6ccca38fcc55d526ULL, FogFrame}, // FOG1_06
    {0x86f1b72ffacb663cULL, FogFrame}, // FOG1_07
    {0x89735224d669ff19ULL, FogFrame}, // FOG1_08
    {0x03ccb2056320bef5ULL, FogFrame}, // FOG1_09
    {0x1053889db93e6669ULL, FogFrame}, // FOG1_10
    {0x721504c1506fa576ULL, FogFrame}, // FOG1_11
    {0x2ce86ff2a04ab9bcULL, FogFrame}, // FOG1_12
    {0xcc22ce0bcd78f967ULL, FogFrame}, // FOG1_13
    {0x7736852822491b57ULL, FogFrame}, // FOG1_14
    {0xb673ae06e4be2c65ULL, FogFrame}, // FOG1_15
    {0x9acdf29c84c9e5c1ULL, FogFrame}, // FOG1_16
    {0x10a1539727ca0fd8ULL, FogFrame}, // FOG1_17
    {0x944a7e084bffa102ULL, FogFrame}, // FOG1_18
    {0x8023556152bfb623ULL, FogFrame}, // FOG1_19
    {0xea8d7ed863d9b54bULL, FogFrame}, // FOG1_20
    {0xa7f8142abbb197caULL, FogFrame}, // FOG1_21
    {0x2b9ca5ef23959da1ULL, FogFrame}, // FOG1_22
    {0x26d3e0e141cde994ULL, FogFrame}, // FOG1_23
    {0xc6626b0e0d0efeaaULL, FogFrame}, // FOG1_24
    {0x4a0c71697c6f5e69ULL, FogFrame}, // FOG1_25
    {0xaddc305009adfe69ULL, FogFrame}, // FOG1_26
    {0xfd27d00fe41267f1ULL, FogFrame}, // FOG1_27
    {0x2a354270e3a3d299ULL, FogFrame}, // FOG1_28
    {0x2ee715901c1558a7ULL, FogFrame}, // FOG1_29
    {0x966ee16e88e8da07ULL, FogFrame}, // FOG1_30
    {0x5f354a5f0d22b076ULL, FogFrame}, // FOG1_31
    {0xd22c9ce78198fa5eULL, FogFrame}, // FOG1_32
    {0x95fd00828825fbddULL, Planet}, // MARSRENA
    {0xd3edc965714da0f4ULL, Planet}, // VENUSTER
};

inline Kind identify(const materials::Key& key) {
    if (key.format!=11 || key.palette || key.width!=key.height) return Other;
    for (const auto& entry : entries) {
        const unsigned size=entry.kind==FogFrame ? 64 : 256;
        if (key.width==size && key.tag==entry.tag) return entry.kind;
    }
    return Other;
}
} // namespace sky
