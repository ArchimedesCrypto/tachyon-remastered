// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstdio>
#include <cstring>
#include <vector>
#include "checksum.h"

namespace surface {
// Use only the caller's trusted dimensions to size the allocation.
inline bool readPacket(FILE* file, unsigned index, const char* magic, unsigned width,
                       unsigned height, std::vector<uint8_t>& image) {
    struct Header { char tag[4]; uint32_t slot, w, h, crc; } header;
    static_assert(sizeof(Header)==20,"RGB header mismatch");
    if (std::fread(&header,sizeof(header),1,file)!=1 || std::memcmp(header.tag,magic,4) ||
        header.slot!=index || header.w!=width || header.h!=height) return false;
    const unsigned size = width*height*3;
    image.resize(size);
    if (std::fread(image.data(),1,size,file)!=size || std::fgetc(file)!=EOF ||
        std::ferror(file) || transport::checksum(image.data(),size)!=header.crc) return false;
    return true;
}
} // namespace surface
