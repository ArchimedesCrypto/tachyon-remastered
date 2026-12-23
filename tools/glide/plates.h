// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <stdint.h>
struct TVertexStruct;
struct TTextureStruct;

namespace materials {
struct Key {
    uint64_t tag;
    unsigned palette, width, height;
    int format;
};
}

namespace plates {
bool requested();
bool enabled();
bool mapped(const materials::Key& key);
void present();
void release();
void begin(const materials::Key& key, const TVertexStruct* triangles, TTextureStruct* uv,
           long count, int depth, bool write, bool blend);
void end();
}
