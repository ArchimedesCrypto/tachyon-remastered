// SPDX-License-Identifier: LGPL-2.1-or-later
// 128x128 indexed PCX, level zero ARGB1555, little-endian FNV-1a.
// Recompute with tools.glide.portraits.draw_key on each named PCX.
// JPICTRING, JPICTRNG and JPIC_LOR share a sitter but have distinct uploads.
#pragma once
#include <stdint.h>

namespace briefing_small_b {
constexpr uint64_t cards[] = {
    0x0fa9b78bd9fb2395ULL, // JOBNE24T
    0x9a6429d52e6f4e2eULL, // JOBNE25T
    0xd22727700c866d12ULL, // JOBNE26T
    0x4f2dd39dbb3e5ceaULL, // JPC_G17
    0x584cc5f4bc2ef60dULL, // JPC_I11
    0x662e790b231f4b23ULL, // JPC_MALT
    0xe8bfaa685c600821ULL, // JPC_RORY
    0x2731fd1272da95e6ULL, // JPICBASE
    0x51cc2eac093c9d6eULL, // JPICBORA
    0x369fdb630cda6de7ULL, // JPICTRING
    0x54a46b22d4c5f9bbULL, // JPICTRNG
    0xdc098f6523c85864ULL, // JPIC_HAJ
    0xda9e41baeb3a0e20ULL, // JPIC_LAK
    0xb5d7b44f434218a4ULL, // JPIC_LOR
    0x9fe98b36d1aba97cULL, // JPIC_MAL
    0x72179637a3bb6a93ULL, // JPIC_ONR
};
} // namespace briefing_small_b
