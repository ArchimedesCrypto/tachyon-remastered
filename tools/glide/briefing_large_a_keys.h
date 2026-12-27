// SPDX-License-Identifier: LGPL-2.1-or-later
// 256x256 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Hash all 256 rows, including those outside the 256x161 aperture.
// No byte-identical retail aliases. Unlike the thumbnails, JOBFRN26 and
// JOBDIS09 differ, as do JOBBOR09 and JOBGAL09.
#pragma once
#include <stdint.h>

namespace briefing_large_a {
constexpr uint64_t cards[] = {
    0x264941c2f92a5298ULL, // JOBB09
    0xb2923a526e664567ULL, // JOBBC03B
    0x063fadb10a795ae0ULL, // JOBBC03C
    0x5b19cd56f14ae797ULL, // JOBBC03D
    0x6b84cc39f8ccbaebULL, // JOBBC07
    0x2f6c1106f1de45c2ULL, // JOBBOR07
    0x40cc5c997a113a4bULL, // JOBBOR08
    0x1c37b176ed696e17ULL, // JOBBOR09
    0x12eb019e3c8d9f2bULL, // JOBCASS
    0x997ee8dc63fea3efULL, // JOBCASSB
    0xd5226e2ac1a1ef69ULL, // JOBCNGRT
    0x2712b79b5016ed05ULL, // JOBDIS08
    0xb95f03110dfed241ULL, // JOBDIS09
    0xaa1044b8f7e9acf3ULL, // JOBDIS10
    0x7d10ed2f94a08964ULL, // JOBFOG
    0x01b52a01c1c6b0b7ULL, // JOBFRN24
    0xbec72d8527590cb4ULL, // JOBFRN25
    0x53bd137bfada1599ULL, // JOBFRN26
};
} // namespace briefing_large_a
