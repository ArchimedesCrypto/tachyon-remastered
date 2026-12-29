// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstring>
namespace engine_bridge {
// The resolver owns the GL list until shutdown. Only certify complete,
// single-PAK objects. Columns map SHP1 axes into model space.
struct Resident;
struct Asset {
    unsigned list;
    float axes[9], offset[3];
    const Resident* mesh;
};
using Resolver = bool (*)(const char*, Asset&);
void setResolver(Resolver);
bool resolveModel(const char* pakName, Asset&);
void init();
void shutdown();
void onFlush();
void onSwap();
bool replaced();
// Placement can also be linked alone for the pure-Glide renderer.
struct FrameClaims {
    const char* paths[12];
    unsigned count;
    bool enabled;
};
inline FrameClaims& claims() {
    static FrameClaims frame{};
    return frame;
}
inline bool active() { return claims().enabled; }
inline bool claimsStations() { return active(); }
inline bool replacedThisFrame(const char* path) {
    const auto& frame=claims();
    for (unsigned j=0;j<frame.count;++j) if (!std::strcmp(frame.paths[j],path)) return true;
    return false;
}
}
