// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "frontend_keys.h"

namespace frontend {
// Draw after the sixth backdrop tile and before any live sprites. The caller
// owns the top-down RGB texture and the 640 x 480 logical projection.
// Pass zero to retain the existing title, credits or cabinet artwork.
void render(Screen screen,unsigned texture=0);
}
