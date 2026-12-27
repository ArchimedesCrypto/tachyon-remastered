// SPDX-License-Identifier: LGPL-2.1-or-later
// 256x256 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Hash all 256 rows, including those outside the 256x161 aperture.
#pragma once
#include <stdint.h>

namespace briefing_large {
constexpr uint64_t cards[] = {
    0xddbeff9409353ea2ULL, // JOBI03
    0xe9113b1c6e275459ULL, // JOBI06
    0xbf4cfed407294f8aULL, // JOBI19
    0x60a9ca9aa8e61f03ULL, // JOBI25
    0x7ca53bbeec02aa65ULL, // JPC_I02
    0x308fff5a24c56e8aULL, // JPC_I21
    0xe4d627038e66a321ULL, // JOBBC01
    0x25f9446996a2e021ULL, // JOBBC05
    0x56a5fedcfe52810fULL, // JOBI01B
    0x1d3f98fba34f12e5ULL, // JOBGC01
    0xaf947ec20f22aeacULL, // JOBGC04
    0xfd9635508b98747fULL, // JOB_BDST
    0x208114158888a673ULL, // JOB_GDST
    0xd100b6371d433369ULL, // JOB_GFRG
    0x071f9bc57e87318bULL, // JOB_GSCV
    0x4e0153d5d304a002ULL, // JPICBURK
};
} // namespace briefing_large
