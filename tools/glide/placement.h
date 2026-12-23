// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"

namespace placement {
bool paint();
void batch(const materials::Key& key, const TVertexStruct* v, long count, bool eligible);
void end();
void flush();
void present();
void release();
}
