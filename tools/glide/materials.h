// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
struct TVertexStruct;
namespace materials {
struct Key;
const Key& selected();
void release();
void upload(unsigned texture, unsigned width, unsigned height, int format,
            unsigned palette, const unsigned char* pixels, unsigned available);
void select(unsigned texture);
void batch(const TVertexStruct* triangles, long count, bool textured, int depthMode,
           bool depthWrite, bool blended);
void present();
}
