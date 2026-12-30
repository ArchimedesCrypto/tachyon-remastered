// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "map_keys.h"
struct TVertexStruct;
struct TColorStruct;
struct TTextureStruct;
namespace materials { struct Key; }
namespace instruments { struct Offset; }
namespace lettering {
enum Context { Flight, Deck, SpanDeck, BoraDeck, Chart, Bindings, Offers, ExitPrompt, BoraFlight, Terminal };
bool draw(const materials::Key& key, const TVertexStruct* v, const TColorStruct* c,
          const TTextureStruct* uv, long count, const instruments::Offset& offset, bool courier, Context context=Flight,
          navigation::Theme theme=navigation::Green);
// Use the same licensed typeface on the new station instruments.
void caption(const char* label, double x, double y, double height, double width, double tracking=0.17);
unsigned retainedCells();
void present();
void release();
}
