// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
struct TVertexStruct;
struct TColorStruct;
struct TTextureStruct;
namespace materials {
struct Key;
const Key& selected();
bool surveyFrame();
void release();
void upload(unsigned texture, unsigned width, unsigned height, int format,
            unsigned palette, const unsigned char* pixels, unsigned available);
void forget(unsigned texture);
void select(unsigned texture);
void batch(const TVertexStruct* triangles, const TColorStruct* colors, const TTextureStruct* uv,
           long count, bool textured, int depthMode,
           bool depthWrite, bool blended);
void present();
}
