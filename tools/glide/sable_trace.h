// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <cstring>
#include <iomanip>
#include <sstream>
#include "sable_zoom.h"
#include "sable_pass.h"
#include "depth_grid.h"

namespace sabletrace {
using namespace registration;

struct Gates {
    unsigned mask, panels, rear, departure;
    bool top, bottom, bars, tunnel, blocked;
    float bias;
};

enum class Miss { None, Blocked, Clipped, Incomplete, Inconsistent };

inline Miss classify(const Candidate& c,bool blocked) {
    if (blocked) return Miss::Blocked;
    if (c.envelope.invalid || c.envelope.edge) return Miss::Clipped;
    if (!c.nose.complete() || !c.drive.complete() || !c.pod.complete()) return Miss::Incomplete;
    return Miss::Inconsistent;
}

struct Decision {
    const char* primary="-";
    const char* rear="-";
    const char* orbit="-";
    bool pose=false;
    bool fit=false;
    unsigned support=0;
    const char* reason="-";
    Miss fallback=Miss::None;
};

// Keep the lab replay and the live short-circuit order identical. The
// output frame is fresh, before any drawing or history lookup.
inline Decision solve(const Candidate& c,const Gates& g,const sablepass::Flyby& flyby,
                      bool clear,Frame& out) {
    Decision d;
    const bool sky=g.top && g.bottom, preview=g.panels==7;
    if (g.blocked) d.primary="blocked";
    else if (c.palette==sable::passage) {
        if (g.panels || sky || !g.tunnel) d.primary="tunnel-context";
        else if (sable::transit(c,g.mask,out)) {
            d.primary="transit";
            d.pose=true;
        } else if (flyby.fit(c,g.mask,true,out)) {
            d.primary="flyby";
            d.pose=true;
        } else d.primary="transit+flyby";
    } else if (sable::fit(c,g.mask,preview,out,g.bars,false,false,{&d.primary})) {
        d.primary="ok";
        d.pose=true;
    } else if (sky && !g.bars && !preview && c.palette!=sable::berth) {
        if (!g.panels && sable::rear(c,g.mask,out,g.rear!=0,{&d.rear})) {
            d.rear="ok";
            d.pose=true;
        } else if (sable::fit(c,g.mask,false,out,false,true,g.departure!=0,{&d.orbit})) {
            d.orbit="ok";
            d.pose=true;
        }
    }
    if (d.pose && !preview) out.biasUnits=g.bias;
    d.support=out.support;
    d.reason=g.blocked ? "blocked" : !d.pose ? "geometry" : !clear ? "background" :
        !std::isfinite(out.biasUnits) ? "bias" : "fit";
    d.fit=d.pose && clear && std::isfinite(out.biasUnits);
    if (!d.fit) d.fallback=classify(c,g.blocked);
    return d;
}

constexpr unsigned limit=4096;

// Only aggregate values cross the log boundary. DepthGrid::behind depends
// on the maximum Q under this envelope, so no tile map is needed.
struct Record {
    unsigned frame, source;
    uint64_t interruption;
    bool split, active, clear;
    double peak;
    Gates gates;
    sablepass::Flyby flyby;
    Candidate candidate;

    bool behind() const {
        const auto& e=candidate.envelope;
        return !e.invalid && Box{e.x0,e.y0,e.x1,e.y1,e.q0,e.q1}.valid() &&
               (!active || peak<e.q0);
    }

    // One field order for reading and writing. Bias can be non-finite,
    // so pass its bits without depending on the CRT's spelling of NaN.
    template<class Field> void fields(Field field) {
        auto& c=candidate;
        auto& g=gates;
        auto& f=flyby;
        uint32_t bias;
        std::memcpy(&bias,&g.bias,sizeof bias);
        field(frame,source,c.palette,g.mask,c.batches,g.panels,g.rear,g.departure,
              g.top,g.bottom,g.bars,g.tunnel,g.blocked,bias,split,active,clear,
              peak,c.backgroundQ,c.foregroundQ,interruption);
        std::memcpy(&g.bias,&bias,sizeof bias);
        field(f.glow.x,f.glow.y,f.glow.z,f.jet.x,f.jet.y,f.jet.z,f.halo,f.powerJet,f.edge);
        for (auto* r:{&c.nose,&c.drive,&c.pod,&c.brace,&c.post,&c.envelope,
                      &c.spine,&c.chin,&c.crown})
            field(r->batches,r->points,r->invalid,r->edge,r->x0,r->y0,r->x1,r->y1,r->q0,r->q1);
    }
};

inline std::string signature(const Decision& d) {
    static const char* const names[]={"-","blocked","clipped","incomplete","inconsistent"};
    std::ostringstream s;
    s.imbue(std::locale::classic());
    s<<d.primary<<'/'<<d.rear<<'/'<<d.orbit<<'/'<<d.reason<<'/'<<names[unsigned(d.fallback)]<<'/'<<d.support;
    return s.str();
}

inline std::string encode(Record& r,const Decision& d,const char* boundary,const char* outcome) {
    std::ostringstream s;
    s.imbue(std::locale::classic());
    s<<"Mako1 "<<boundary<<' '<<outcome<<' '<<signature(d)<<std::setprecision(17);
    r.fields([&](auto... values){
        (void)std::initializer_list<int>{((s<<' '<<values),0)...};
    });
    return s.str();
}
}
