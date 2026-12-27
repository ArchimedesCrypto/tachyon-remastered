// SPDX-License-Identifier: LGPL-2.1-or-later
// 128x128 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Recompute with tools.glide.portraits.draw_key on each named PCX.
#pragma once
#include <stdint.h>

namespace briefing_story {
constexpr uint64_t cards[] = {
    0x28df44bc315fa036ULL, // JOBI12T
    0x5e2049d2eedc288aULL, // JOBI14T
    0xa6ae79900242df9cULL, // JOBI19T
    0xe006f29eed06bd96ULL, // JOBI25T
    0xf38ca8655e1b6e08ULL, // JOBI27T
    0xc2a830916393b470ULL, // JOBI28T
    0x222c49c7e5cad64eULL, // JOBI29T
    0x98d5c97302bb6007ULL, // JOBI30T
    0xce47759107f7d153ULL, // JOBI33T
    0x593ac29bcf6b8721ULL, // JOBI47T
    0x3d4d3caa4ce1f4c7ULL, // JOBI48T
    0xe215dd87329885beULL, // JPC_I06T
    0x69b4546554e1c254ULL, // JPICHALY
    0xe93c104f4d3a3a75ULL, // JPICKUIP
    0x3397db21de08752dULL, // JOBFR24T
    0x03d91e842dbd76d5ULL, // JPICFRIG
};
} // namespace briefing_story
