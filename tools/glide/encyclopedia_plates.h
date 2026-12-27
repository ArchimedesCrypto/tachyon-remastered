// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"

namespace encyclopedia_plates {
bool draw(const materials::Key& key, const TVertexStruct* vertices, long count);
void release();
}
