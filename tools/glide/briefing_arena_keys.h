// SPDX-License-Identifier: LGPL-2.1-or-later
// 128x128 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Recompute with tools.glide.portraits.draw_key on each named PCX.
// JOBFR26T is byte-identical to JOBDI09T and shares its entry.
#pragma once
#include <stdint.h>

namespace briefing_arena {
constexpr uint64_t cards[] = {
    0xe3d13be570764eefULL, // JOBI34T
    0x25f554d2c071f35cULL, // JOBI35T
    0x4ecc2983f43afff4ULL, // JOBI36T
    0x67b5a9276e387855ULL, // JOBI37T
    0x447f343de218bde5ULL, // JOBI38T
    0xa7020157aa8f1b41ULL, // JOBI39T
    0x04ebfaed88092358ULL, // JOBI40T
    0xc555e90b0bc0fb4cULL, // JOBI41T
    0xb39e1e559469f5b0ULL, // JOBDI08T
    0x3f4697144e2f3b81ULL, // JOBDI09T
    0x8d176391aa312726ULL, // JOBDI10T
    0xfc99329360cab796ULL, // JOBFR25T
    0x271838c297d623fdULL, // JOBFR27T
    0xb658b1ce691101b3ULL, // JOBB05T
    0xc1281dbb0cca2d1bULL, // JOBB09T
    0xab8412a8314b9fafULL, // JOBG07T
};
} // namespace briefing_arena
