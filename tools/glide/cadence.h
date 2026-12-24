// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
// Optional timing at the end of one complete draw. No waits or queries
// on the graphics context. A driver restart discards a partial sample.
namespace cadence {
void present(bool enabled);
void beforeSwap();
void afterSwap();
void cancel();
}
