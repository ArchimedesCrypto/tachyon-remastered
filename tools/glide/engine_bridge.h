// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
namespace engine_bridge {
// The resolver owns the GL list until shutdown. Only certify complete,
// single-PAK objects. Columns map SHP1 axes into model space.
struct Asset {
    unsigned list;
    float axes[9], offset[3];
};
using Resolver = bool (*)(const char*, Asset&);
void setResolver(Resolver);
bool resolveModel(const char* pakName, Asset&);
void init();
void shutdown();
void onFlush();
void onSwap();
bool replaced();
}
