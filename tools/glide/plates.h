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
// Set when the Shipyard backdrop passes through UI dispatch, before the
// game draws its rotating models. Reset at the next frame boundary.
inline bool& shipyardFrame() {
    static bool active = false;
    return active;
}
bool requested();
bool enabled();
bool mapped(const materials::Key& key);
void present();
void release();
void begin(const materials::Key& key, const TVertexStruct* triangles, TTextureStruct* uv,
           long count, int depth, bool write, bool blend);
void end();
}
