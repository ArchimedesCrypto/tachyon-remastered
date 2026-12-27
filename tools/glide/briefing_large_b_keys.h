// SPDX-License-Identifier: LGPL-2.1-or-later
// FNV-1a over 256x256 little-endian ARGB1555, level zero, index zero clear.
// JOBG16 is RGB on disk. The menu loader treats it as indexed (see parity test).
// JOBGAL9T aliases JOBBOR9T, but JOBGAL09 and JOBBOR09 have distinct route labels
// and hashes. Likewise JOBGAL8T shares JOBMYS9T's key only at thumbnail size.
#pragma once
#include <stdint.h>

namespace briefing_large_b {
constexpr uint64_t cards[] = {
    0x572742ac01f4321fULL, // JOBFRN27
    0x363bb52aa5b66385ULL, // JOBG16
    0xe9ae50cbab101349ULL, // JOBGAL07
    0x2790bcf5b3c78a52ULL, // JOBGAL08
    0xfdfc5900d4cc8f22ULL, // JOBGAL09
    0x479e769d6999db4eULL, // JOBGC01B
    0x969c5a8e302edc22ULL, // JOBGC06
    0x7cf7701aa329388aULL, // JOBGC51
    0xb40dbd03ec2342beULL, // JOBI11
    0xc59ead93a950681dULL, // JOBI34A
    0x1f0140f9ca929fa9ULL, // JOBI34B
    0xb128da0a8465a76dULL, // JOBI35A
    0x5683e0b29f25c5b1ULL, // JOBI35B
    0xe0331179baa6e873ULL, // JOBI36
    0x48a6586968420c8dULL, // JOBI37
    0x614dee321d701eceULL, // JOBI38
    0xb6ffabead90fed5dULL, // JOBI39
};
} // namespace briefing_large_b
