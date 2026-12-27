// SPDX-License-Identifier: LGPL-2.1-or-later
// 256x256 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Hash every row, including the padding below the 256x161 aperture.
// JPC_I06 is byte-identical to JOBI06. Reuse its existing draw slot.
// JOBMYS09 and JOBGAL08 differ at this size despite the shared thumbnail.
#pragma once
#include <stdint.h>

namespace briefing_large_c {
constexpr uint64_t cards[] = {
    0x81c2b3bfd8844f1bULL, // JOBI40A
    0x7618a468c88443a3ULL, // JOBI40B
    0xa6f340e9cda11d3fULL, // JOBI41
    0x8649556c9bf87811ULL, // JOBMYS08
    0xbffce02d3c45af14ULL, // JOBMYS09
    0xcb7e49b6d6a369faULL, // JOBNEU24
    0x8f57a8edff86f501ULL, // JOBNEU25
    0xd97adf9090fa42edULL, // JOBNEU26
    0xe905129167b55a08ULL, // JOBSING
    0x0a9f30aab5ef4af1ULL, // JOBSING2
    0x0597713d290a5354ULL, // JOBSING3
    0x0c2b277e20914798ULL, // JOBWING
    0x44abe94aa8bf6fadULL, // JOB_GAIA
    0xe323938cd51ef1daULL, // JOB_VOID
    0xe9113b1c6e275459ULL, // JPC_I06
    0xdc5a717d91642563ULL, // JPC_LAK1
    0x1def87b82f3df1f7ULL, // JPICHAL2
};
} // namespace briefing_large_c
