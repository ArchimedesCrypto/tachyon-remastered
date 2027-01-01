// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"

namespace comm_portraits {
bool draw(const materials::Key& key, const TVertexStruct* vertices, long count);
void present();
void release();
}
