// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"
struct TColorStruct;

namespace placement {
bool sableExterior();
bool allowPlate(const TVertexStruct* v,long count);
bool collectLight(const materials::Key& key, const TVertexStruct* v, const TColorStruct* color,
                  const TTextureStruct* uv, long count);
bool glazingPass(const TVertexStruct* v, const TColorStruct* color, long count);
void batch(const materials::Key& key, const TVertexStruct* v, long count, bool eligible);
bool effect(const materials::Key& key, const TVertexStruct* v, const TColorStruct* color, long count);
void end();
void flush();
void present();
void resetContinuity();
void release();
}
