// SPDX-License-Identifier: LGPL-2.1-or-later
// 128x128 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Recompute with tools.glide.portraits.draw_key on each named PCX.
// JOBFR26T is byte-identical to JOBDI09T (arena).
// JOBMYS9T is byte-identical to JOBGAL8T (GalSpan).
// Use the existing slots for these two aliases when registering the cards.
#pragma once
#include <stdint.h>

namespace briefing_small_a {
constexpr uint64_t cards[] = {
    0x6282ec8ce9e18a16ULL, // JOBB10T
    0xd2385b2369cc966aULL, // JOBB13T
    0x2843b93b43a8b3dfULL, // JOBB18T
    0xc78f2102f2919d83ULL, // JOBB24T
    0x8eb9c121aacd66c0ULL, // JOBB31T
    0x3f4697144e2f3b81ULL, // JOBFR26T
    0xec9ea462cc93ef3bULL, // JOBG16T
    0xbd30d4b63e52398bULL, // JOBG22T
    0x24489393fa6fa70dULL, // JOBG23T
    0x47282360855ab822ULL, // JOBG26T
    0x8a7eff9f46a5dc31ULL, // JOBG32T
    0x2f943a82541972bbULL, // JOBGC51B
    0x64cd47ea12e222bdULL, // JOBI20T
    0x9d9c3a2938b26db6ULL, // JOBI21T
    0xa171566470e7b711ULL, // JOBMYS8T
    0xcf5bcc81b6b033d0ULL, // JOBMYS9T
};
} // namespace briefing_small_a
