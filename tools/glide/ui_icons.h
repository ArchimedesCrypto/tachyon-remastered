// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"

namespace ui_icons {
bool draw(const materials::Key& key, const TVertexStruct* vertices, long count,
          const TTextureStruct* uv=nullptr);
void release();
}
