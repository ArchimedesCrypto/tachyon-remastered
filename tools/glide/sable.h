// SPDX-License-Identifier: LGPL-2.1-or-later
// Calibrated to the high-detail hangar, personnel card and close exterior view.
// Distant traffic and partial draws retain the game's original appearance.
#pragma once
#include "plates.h"
#include "registration.h"

namespace sable {
using namespace registration;
constexpr unsigned berth = 0x1e80a029;
constexpr unsigned flight = 0xef4e72ef;
constexpr unsigned salvage = 0x3e254e04;
constexpr double size = .485;
constexpr double nozzle = 6.32;
constexpr double height = .11;

inline bool family(unsigned palette) { return palette == berth || palette == flight || palette == salvage; }

struct Patch { uint64_t tag; unsigned w, h; };
constexpr Patch patches[] = {
    {0x402b3dd3077943d7ULL,32,32}, {0xccc8addaa5437004ULL,64,64},
    {0x37407440096721e4ULL,32,16}, {0x7c1b288ffff99cb8ULL,64,64},
    {0xb1d48121c9ab1c0fULL,32,32}, {0x8de886713bb9c07cULL,32,64},
    {0x209e0e47ed7be6c7ULL,32,32}, {0x85818005749290f6ULL,64,64},
    {0xf57db8753e50c065ULL,16,16}, {0x2ef3cb68643cbf51ULL,64,128},
    {0xc803f5984dd4c449ULL,32,32}, {0x39258ded19f65653ULL,64,32},
    {0xe04b31b8db8c6f2dULL,64,64}, {0x804e1ed57cb306c7ULL,32,32},
    {0x8515b844d420d040ULL,16,16},
};
constexpr unsigned required = (1u<<10)-1;
inline unsigned bit(const materials::Key& k) {
    if (k.format != 5 || !family(k.palette)) return 0;
    for (unsigned i=0; i<sizeof(patches)/sizeof(Patch); ++i) {
        const auto& p = patches[i];
        if (p.tag==k.tag && k.width==p.w && k.height==p.h) return 1u<<i;
    }
    return 0;
}

inline Region* region(Candidate& c, unsigned mask) {
    switch (mask) {
    case 1u<<0: return &c.brace;
    case 1u<<2: return &c.pod;
    case 1u<<6: return &c.post;
    case 1u<<8: return &c.nose;
    case 1u<<10: return &c.drive;
    default: return nullptr;
    }
}

inline bool centered(const Region& r, double left, double right, double top, double bottom) {
    return r.x0>=left && r.x1<=right && r.y0>=top && r.y1<=bottom;
}

inline bool fit(const Candidate& input, unsigned mask, bool preview, Frame& out) {
    if (!family(input.palette) || (mask & required)!=required || mask>=1u<<15 ||
        input.batches<12 || input.batches>15 || input.nose.batches!=1 ||
        input.drive.batches>1 || input.pod.batches!=1 || input.post.batches!=1 ||
        input.brace.batches!=1 || input.drive.invalid || input.drive.edge ||
        !input.nose.complete() || !input.post.complete() || !input.pod.complete() ||
        !input.brace.complete()) return false;
    const Region& env = input.envelope;
    if (env.invalid || env.edge || env.points<765 || env.points>1260 ||
        !(env.q0>0 && env.q0<env.q1 && env.q1<.25)) return false;
    if (input.backgroundQ>=env.q0 || (input.foregroundQ && input.foregroundQ<=env.q1))
        return false;
    const bool dock = input.palette==berth;
    const bool chase = !preview && !dock;
    if (preview) {
        if (input.palette!=flight || input.backgroundQ || input.foregroundQ || !centered(env,379,514,318,369) ||
            env.q0<=1./150 || env.q1>=1./100) return false;
    } else if (dock) {
        if (!centered(env,227,416,149,340) || env.q0<=1./112 || env.q1>=1./21 ||
            env.points<935 || input.batches!=14) return false;
    } else {
        // A matched paint family can also occur on distant actors in story scenes.
        // The rear camera sits within a narrow distance band over the player.
        if (env.q1<1./10 || env.q0<1./19 || env.x0>215 || env.x1<425 ||
            env.y0>209 || env.y1<326 || !(mask & (1u<<11))) return false;
    }
    const View view = preview ? personnel : View{};
    auto point = [view](const Region& r) { return r.local(view).estimate(); };
    const bool backup = !input.drive.complete();
    if (backup && !preview) return false;
    const Vec a=point(input.nose), b=point(backup ? input.post : input.drive), c=point(input.pod);
    if ((a-point(input.brace)).length()>.53 || (b-point(input.post)).length()>.68) return false;
    const double span=(a-b).length(), bow=(a-c).length(), aft=(b-c).length();
    const double error=std::fmax(std::fabs(span/6.34-1),
        std::fmax(std::fabs(bow/2.55-1), std::fabs(aft/4.40-1)));
    if (!(error<(preview ? .078 : .053))) return false;
    const Vec forward=(a-b)*(1/span);
    const Vec normal=forward.cross(b-c);
    const double separation=normal.length();
    if (!(separation>1.14 && separation<1.72)) return false;
    const Vec across=normal*(-1/separation);
    const Vec up=forward.cross(across);
    if (!(up.y>.8)) return false;
    const Vec socket=backup ? b-up*.189 : b-forward*.08-up*.081;
    const Vec origin=socket+(forward*nozzle-up*height)*size;
    const double d=-origin.z;
    if (std::fabs(origin.x)>(dock ? 3.15 : 1.6) || std::fabs(origin.y)>.99 ||
        !(1/(env.q0*view.units)<d+6.65 && 1/(env.q1*view.units)>d-6.65)) return false;
    if (preview && !(d>60 && d<65 && up.y>.96)) return false;
    if (dock && !(d>28 && d<106 && forward.z>.65)) return false;
    if (chase && !(d>8.5 && d<11.5 && forward.z<-.85 && std::fabs(origin.x)<.65)) return false;
    out={origin,across,up,forward,size,error,chase ? unsigned(Chase) : 0u,view,Hull::Sable};
    return true;
}
} // namespace sable
