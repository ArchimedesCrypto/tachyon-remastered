// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
struct TVertexStruct;
struct TColorStruct;
struct TTextureStruct;
namespace materials { struct Key; }
namespace instruments { struct Offset; }
namespace lettering {
bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count, const instruments::Offset& offset, bool courier);
void present();
void release();
}
