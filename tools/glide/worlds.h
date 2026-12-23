// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
struct TVertexStruct;
struct TTextureStruct;
namespace materials { struct Key; }

namespace worlds {
bool draw(const materials::Key& k, const TVertexStruct* v, const TTextureStruct* t, long count);
void release();
}
