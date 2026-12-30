// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <stddef.h>
#include <stdint.h>

namespace transport {
// Each row advances the previous remainder by one zero byte.
struct CrcSlices {
    uint32_t table[8][256];
    CrcSlices() {
        for (unsigned i=0;i<256;++i) {
            uint32_t r=i;
            for (unsigned bit=0;bit<8;++bit)
                r=(r>>1)^((r&1) ? 0xedb88320U : 0U);
            table[0][i]=r;
        }
        for (unsigned j=1;j<8;++j) for (unsigned i=0;i<256;++i) {
            const uint32_t r=table[j-1][i];
            table[j][i]=(r>>8)^table[0][r&255];
        }
    }
};

inline uint32_t checksum(const uint8_t* bytes, size_t size) {
    static const CrcSlices slices;
    const auto& t=slices.table;
    uint32_t crc=~uint32_t(0);
    while (size>=8) {
        // Byte indexing also handles unaligned packets on any host.
        crc=t[7][(crc^bytes[0])&255]^t[6][((crc>>8)^bytes[1])&255]^
            t[5][((crc>>16)^bytes[2])&255]^t[4][(crc>>24)^bytes[3]]^
            t[3][bytes[4]]^t[2][bytes[5]]^t[1][bytes[6]]^t[0][bytes[7]];
        bytes+=8;
        size-=8;
    }
    while (size--) crc=(crc>>8)^t[0][(crc^*bytes++)&255];
    return ~crc;
}
} // namespace transport
