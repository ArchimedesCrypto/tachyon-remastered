// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstring>
#include "layout.h"
#include <stdint.h>
namespace npc_drives { struct Hull; }
namespace engine_bridge {
// The resolver owns the GL list until shutdown. Only certify complete,
// single-PAK objects. Columns map SHP1 axes into model space.
struct Resident;
struct Asset {
    unsigned list;
    float axes[9], offset[3];
    const Resident* mesh;
    const char* study;
};
struct Propulsion {
    unsigned hullId;
    int8_t command;
    int brightness, intensity;
    bool boost, valid;
    const npc_drives::Hull* sockets;
    bool npc;
};
// Optional per-player diagnostics. One bit per bounding-box corner per plane.
struct DrawTrace {
    unsigned left=0,right=0,bottom=0,top=0,nearMask=0,farMask=0,triangles=0;
    int level=-2; // -2 no submission, -1 culled
};
struct FogState {
    float nearEye, farEye, rgb[3];
    bool enabled;
};
using FogCheck = bool (*)(const FogState&);
struct SectorLight {
    float sun[3], rgb[3], ambient;
    unsigned background, mode, table;
    uintptr_t owner;
    int grade[3];
    float gain;
    int ambientLevel, ambientRGB[3], directional[3], bias, scaleQ16;
    FogState fog;
    bool enabled;
};
// The placement renderer links independently of the CPU bridge. Only
// publish a bias-free view snapshot, never a pointer into engine scratch.
inline SectorLight& flightLight() {
    static SectorLight light{};
    return light;
}
struct Instance {
    unsigned viewGen, objectPtr, modelPtr;
    float pos[3], mat[9];
    float cx, cy, focal, nearZ, farZ;
    Asset asset;
    Propulsion propulsion;
    SectorLight sector;
};

using Resolver = bool (*)(const char*, Asset&);
void setResolver(Resolver);
bool resolveModel(const char* pakName, Asset&);
using LogicalView = bool (*)();
void init(LogicalView logicalView=nullptr,FogCheck check=nullptr);
void shutdown();
void onFlush();
void onSwap();
bool replaced();
const char* playerShipPak();
// Placement can also be linked alone for the pure-Glide renderer.
struct FrameClaims {
    const char* paths[32];
    unsigned count;
    bool enabled;
    // Retail corridor decisions never pin a mesh or count as replacements.
    const char* protectedPaths[16];
    unsigned protectedCount;

    bool dockProtected(const char* path) const {
        for (unsigned j=0;j<protectedCount;++j)
            if (!std::strcmp(protectedPaths[j],path)) return true;
        return false;
    }
    void protectDock(const char* path) {
        if (protectedCount<sizeof(protectedPaths)/sizeof(*protectedPaths) && !dockProtected(path))
            protectedPaths[protectedCount++]=path;
    }
};
inline FrameClaims& claims() {
    static FrameClaims frame{};
    return frame;
}
inline bool active() { return presentation::remastered() && claims().enabled; }
inline bool& mfdScope() {
    static bool inside=false;
    return inside;
}
struct CloudDepth {
    bool enabled;
    explicit CloudDepth(bool apply,bool finiteBody=false,bool translucent=false);
    ~CloudDepth();
    CloudDepth(const CloudDepth&)=delete;
    CloudDepth& operator=(const CloudDepth&)=delete;
};

// Build 19321 calls 425000 after 4BABF0 at 458574. 4B9250 draws
// successive four-triangle fog sheets with a centre vertex and four
// screen corners. 4B9579 writes 10/distance at vertex+8, but the
// 3dfx path (Hw_3dfx+8DE3) takes oow from +12, fixed at 1 by 4B93A0.
// That places every sheet in front of the ship's reciprocal eye depth.
inline bool& lateFog() {
    static bool rendering=false;
    return rendering;
}
inline bool& twilightView() {
    static bool enabled=false;
    return enabled;
}
template<class Vertex> bool twilightFan(const Vertex* vertices,long count) {
    if (!twilightView() || mfdScope() || !vertices || count<=0) return false;
    for (long j=0;j<count;++j) {
        const auto& v=vertices[j];
        int centres=0;
        auto point=[&](float x,float y) {
            if (std::abs(x-320)<=1 && std::abs(y-240)<=1) { ++centres; return true; }
            return (std::abs(x)<=1 || std::abs(x-639)<=1) &&
                   (std::abs(y)<=1 || std::abs(y-479)<=1);
        };
        if (!point(v.ax,v.ay) || !point(v.bx,v.by) || !point(v.cx,v.cy) ||
            centres!=1 || v.az!=v.bz || v.az!=v.cz) return false;
    }
    return true;
}
inline bool ownsMfd() { return active() && mfdScope(); }
inline bool claimsStations() { return active(); }
inline bool replacedThisFrame(const char* path) {
    const auto& frame=claims();
    for (unsigned j=0;j<frame.count;++j) if (!std::strcmp(frame.paths[j],path)) return true;
    return false;
}
}

namespace drive {
// Lazily entered on the first drawable cluster in a camera pass.
class AuthoritativeBatch {
    int previous=0;
    bool active=false,srgb=false;
public:
    AuthoritativeBatch()=default;
    AuthoritativeBatch(const AuthoritativeBatch&)=delete;
    AuthoritativeBatch& operator=(const AuthoritativeBatch&)=delete;
    unsigned submit(const engine_bridge::Instance&);
    ~AuthoritativeBatch();
};
}
