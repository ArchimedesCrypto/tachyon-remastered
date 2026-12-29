// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
struct TVertexStruct;
struct TColorStruct;
struct TTextureStruct;
namespace materials { struct Key; }

namespace rooms {
void observe(const materials::Key&,const TVertexStruct*,const TColorStruct*,long);
bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count);
bool chart(const materials::Key&,const TVertexStruct*,const TColorStruct*,
           const TTextureStruct*,long,bool write);
void present();
void release();
}
