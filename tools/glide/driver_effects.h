// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "frontend_screens.h"
struct TColorStruct;

namespace frontend_screens {
frontend::Screen submit(const materials::Key&,const TVertexStruct*,const TColorStruct*,long,bool eligible);
void present();
void release();
}

namespace light { struct Bounds; }
namespace drive { bool boostCard(const light::Bounds&,float&); }
namespace bolts { bool projectileCard(const light::Bounds&,bool,float&); }

namespace driver_effects {
bool begin(const materials::Key&,const TVertexStruct*,const TColorStruct*,const TTextureStruct*,long);
void end();
void advance();
void release();
}
