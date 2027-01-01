// SPDX-License-Identifier: LGPL-2.1-or-later
// Logical coordinates are pixel edges. Only raster clips and clicks round to integers.
#pragma once
#include <algorithm>
#include <cmath>
#include <initializer_list>

namespace presentation {
enum class Pass { Safe, Wide };
enum class Origin { UpperLeft, LowerLeft };
struct Point { double x, y; };
struct Pixel { int x, y; };
struct Rect { int x, y, width, height; };
struct Ortho { double left, right, bottom, top; };
struct Clip {
    Rect viewport;  // Also set the scissor for restricted clears.
    Ortho ortho;
};

struct Layout {
    // Reference pitch for legacy 4K calibration. Use scale() for raster operations.
    static constexpr double s = 2160.0 / 480;
    static constexpr double r = 4.0 / 3;
    static constexpr double W = 2560.0 / 3;
    static constexpr double L = -320.0 / 3;
    static constexpr double R = 2240.0 / 3;

    bool wide = false;  // Internal raster, independent of the display size.
    unsigned framebuffer = 0;
    int height = 2160;

    static int snapHeight(int h) {
        return h<=720 ? 720 : h>=2160 ? 2160 : ((h+4)/9)*9;
    }
    constexpr int safeWidth() const { return height*4/3; }
    int wideWidth() const { return height*16/9; }
    constexpr int safeX() const { return wide ? height*2/9 : 0; }
    constexpr double scale() const { return double(height)/480; }
    Rect drawable() const { return {0, 0, wide ? wideWidth() : safeWidth(), height}; }
    constexpr Rect safe() const { return {safeX(), 0, safeWidth(), height}; }
    int tolerance() const { return int(std::ceil(2*scale())); }
    bool symmetricInset(const int* box) const {
        const int pad=tolerance();
        return box[0]<=safeX()+pad && box[0]+box[2]>=safeX()+safeWidth()-pad &&
               box[1]>pad && std::abs(2*box[1]+box[3]-height)<=int(std::ceil(scale()))+1;
    }

    // Build 19321 passes inclusive (0,y,639,479-y) to Glide. Recover y
    // from the upper edge and check both independently truncated endpoints.
    // A one-pixel guard on all four sides is ordinary flight.
    bool letterboxClip(const int* box) const {
        const int top=height-box[1]-box[3];
        if (top<=0 || top>height/8) return false;
        const int y=(top*480+height-1)/height;
        if (top!=y*height/480) return false;
        const int left=box[0]-safeX(), right=left+box[2];
        if (!left && right==639*height/480 && box[1]==height-(479-y)*height/480)
            return true;
        return box[1]==height-(480-y)*height/480 &&
               ((!left && right==safeWidth()) ||
                (y>=2 && left==height/480 && right==639*height/480));
    }

    // Retail can stop two logical pixels short of the full 640x480 clip.
    bool coversSafe(const int* box) const {
        const auto area=safe();
        const int pad=tolerance();
        return box[0]<=area.x+pad && box[1]<=pad &&
               box[0]+box[2]>=area.x+area.width-pad && box[1]+box[3]>=area.height-pad;
    }

    constexpr Point raster(double x, double y) const { return {safeX() + scale()*x, scale()*y}; }

    // The source-based UI audit and registration fixtures use the original
    // 4K calibration. Check it at compile time against the dynamic mapping.
    constexpr bool matchesReference(double x, double y) const {
        const Rect area={wide ? 480 : 0, 0, 2880, 2160};
        const Point point={safe().x + s*x, s*y};
        return safe().x==area.x && safe().y==area.y && safe().width==area.width &&
               safe().height==area.height && raster(x,y).x==point.x && raster(x,y).y==point.y;
    }

    // Only call for producers that normalized the widened field back to 0..640.
    static double producerX(double x) { return 320 + (x - 320)*r; }

    static Point project(double x, double y, double distance, double focal) {
        return {320 + focal*x/distance, 240 - focal*y/distance};
    }

    double horizontalFov(double oldRadians, Pass pass) const {
        return wide && pass == Pass::Wide ? 2*std::atan(r*std::tan(oldRadians/2)) : oldRadians;
    }

    Point ndc(double x, double y, Pass pass, Origin origin = Origin::UpperLeft) const {
        const double half = wide && pass == Pass::Wide ? W/2 : 320;
        return {(x - 320)/half, (origin == Origin::UpperLeft ? 240 - y : y - 240)/240};
    }

    // Only a verified full pass may expand. Partial clips keep their logical bounds.
    Clip full(Pass pass, Origin origin = Origin::UpperLeft) const {
        const bool expand = wide && pass == Pass::Wide;
        return clip(expand ? L : 0, 0, expand ? R : 640, 480, origin);
    }

    Clip clip(double x0, double y0, double x1, double y1, Origin origin) const {
        const auto edge = [this](double x) {
            if (wide && x == L) return 0;
            if (wide && x == R) return wideWidth();
            return safe().x + int(std::floor(x*height/480));
        };
        const int a = edge(x0), b = edge(x1);
        const int low = int(std::floor(y0*height/480)), high = int(std::floor(y1*height/480));
        const bool upper = origin == Origin::UpperLeft;
        return {{a, upper ? height - high : low, b - a, high - low},
                {x0, x1, upper ? y1 : y0, upper ? y0 : y1}};
    }

    // Viewer coordinates only. The game owner already receives logical events.
    bool click(Rect outer, double x, double y, Pixel& target) const {
        if (outer.width <= 0 || outer.height <= 0) return false;
        const double u = (x - outer.x)*drawable().width/outer.width;
        const double v = (y - outer.y)*height/outer.height;
        const Rect area = safe();
        if (!(u >= area.x && u < area.x + area.width && v >= 0 && v < height)) return false;
        target = {int(std::floor((u - area.x)*640/area.width)), int(std::floor(v*480/height))};
        return true;
    }

    Point relative(Rect outer, double dx, double dy) const {
        if (outer.width <= 0 || outer.height <= 0) return {};
        return {dx*640/(wide ? .75*outer.width : outer.width), dy*480/outer.height};
    }
};
static_assert(Layout{}.matchesReference(640,480) && Layout{true}.matchesReference(640,480),
              "Default raster must preserve the 4K UI calibration");
// Aspect changes preserve the safe buffer width and LFB stride.
extern Layout active;
// Keep the physical drawable and safe-area offset fixed during comparison.
// One state shared by the presentation, Glide and engine translation units.
inline bool& remastered() {
    static bool enabled=true;
    return enabled;
}
inline bool wideView() { return remastered() && active.wide; }
// 19321's 4524A0 caps y at 241 and submits (0,y,639,479-y).
// At 240 and 241 the inclusive bounds cross. Keep the logical clip for
// Glide state queries but give GL an empty raster, never a negative height.
inline bool closedWipe(unsigned left,unsigned top,unsigned right,unsigned bottom) {
    return wideView() && left==0 && right==639 && (top==240 || top==241) && bottom==479-top;
}
extern bool widePlate;
// The game supplies the pointer in logical coordinates. Poll only the
// button edge at swap, even when Options is not being displayed.
extern bool aspectHover, flight;
bool fullFlight();
// Projection evidence survives swap independently of drawable ownership.
// Never carry widePlate into a new frame (it also gates world detection).
struct CameraHistory {
    unsigned hold=0, buttons=0;
    bool berth=false, hangar=false, bars=false, cinematic=false, opening=false;
    void advance() {
        hold=bars ? 2 : hold ? hold-1 : 0;
        buttons=0;
        berth=hangar;
        hangar=bars=cinematic=opening=false;
    }
};
// The room bridge can suppress all retail berth materials. Preserve that
// launch evidence without changing the lens used for the shipyard UI.
inline bool& roomSubmitted() {
    static bool submitted=false;
    return submitted;
}
inline CameraHistory& camera() {
    static CameraHistory history;
    return history;
}
// Indexed SPACE03, 05 and 07..20 PAK level-zero signatures. Some of
// these have no SKY1 replacement. Keep the original texture for those.
template<class Key>
bool spaceMap(const Key& k) {
    if (k.format!=5 || k.width!=k.height) return false;
    switch (k.tag) {
    case 0xd876f7106b1c993eULL: return k.width==64;
    case 0x8fad4fb62ad6388bULL: case 0x464cab0082c90b14ULL:
    case 0x27a05165a8b13324ULL: case 0xbe95e6939bac1c89ULL:
    case 0xb970956d0c285af8ULL: case 0x2fee449d1924fd55ULL:
    case 0x184742ea92dd8ce2ULL: return k.width==128;
    case 0x36b694f5d49af9e2ULL: case 0x552442db92d42ce8ULL:
    case 0x3acd5f49b8225606ULL: case 0xd6f2d36db79311f3ULL:
    case 0x099ba6243ef0b97bULL: case 0xe3aea9cd433f17d9ULL:
    case 0xb92225e045a299ecULL: case 0x9059e2906aba7af7ULL: return k.width==256;
    default: return false;
    }
}
// The flight dome is often split across several uploads. A top or
// bottom boundary distinguishes it from the inset launch/cinematic sky.
template<class Vertex>
bool dome(const Vertex* vertices,long count,bool cockpit=false,bool* touchesEdge=nullptr) {
    if (!active.wide || !vertices || count<1) return false;
    bool edge=false;
    for (long i=0;i<count;++i) {
        const auto& v=vertices[i];
        if (v.az!=0 || v.bz!=0 || v.cz!=0) return false;
        for (float y : {v.ay,v.by,v.cy}) edge|=y<=1.125f || y>=478.875f;
    }
    if (touchesEdge) *touchesEdge=edge;
    return flight || cockpit || edge;
}
struct WorldView {
    bool expanded=false;
    explicit WorldView(bool sky=false,bool spatial=false);
    WorldView(bool sky,bool spatial,bool glideRaster);
    ~WorldView();
    WorldView(const WorldView&)=delete;
    WorldView& operator=(const WorldView&)=delete;

    // The legacy black frame uses the last pixel (639,479) or the active
    // symmetric letterbox clip (0,y)-(639,479-y). Its sides become interior
    // 1-pixel seams in a wide view, including over bridged 16:9 hangar rooms.
    template<class Vertex,class Color>
    bool frameLine(const Vertex& v,const Color& primary,const Color& secondary) const {
        if (!expanded && !(wideView() && (roomSubmitted() || camera().hangar))) return false;
        const auto minX=(std::min)(v.ax,v.bx), maxX=(std::max)(v.ax,v.bx);
        const auto minY=(std::min)(v.ay,v.by), maxY=(std::max)(v.ay,v.by);
        const bool spansX=minX<=1.f && maxX>=638.f;
        const bool spansY=minY<=61.f && maxY>=418.f && std::abs(minY+maxY-479.f)<=1.5f;
        const bool side=v.ax==v.bx && (v.ax<=1.f || v.ax>=638.f) && spansY;
        const bool cap=v.ay==v.by && (v.ay<=61.f || v.ay>=418.f) && spansX;
        const auto black=[](const Color& c) {
            return c.ar==0 && c.ag==0 && c.ab==0 && c.br==0 && c.bg==0 && c.bb==0;
        };
        return (side || cap) && black(primary) && black(secondary);
    }
};
inline unsigned defaultFbo() { return active.framebuffer; }
inline int offset() { return active.safe().x; }
inline int physicalWidth(int safeWidth) { return active.wide ? active.drawable().width : safeWidth; }
} // namespace presentation
