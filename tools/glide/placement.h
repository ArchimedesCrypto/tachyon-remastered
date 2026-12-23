// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"

namespace placement {
void batch(const materials::Key& key, const TVertexStruct* v, long count, bool eligible);
void flush();
void present();
void release();
}
