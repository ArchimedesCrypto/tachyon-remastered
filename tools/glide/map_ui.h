// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
struct TVertexStruct;
struct TColorStruct;
struct TTextureStruct;
namespace materials { struct Key; }

namespace navigation {
bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count, bool write);
bool connection(const TVertexStruct& v, const TColorStruct& c);
void present();
void release();
}
