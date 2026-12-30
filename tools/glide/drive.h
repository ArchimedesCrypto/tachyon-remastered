// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "registration.h"
#include "fleet_drives.h"
#include "plates.h"
#include "sable.h"
#include "light.h"

// Independent drive effects may follow a successful model draw in the same frame.
// Use a material, state and distance test. Keep only extrema and color averages.
namespace engine_bridge { struct Instance; }
namespace drive {
using registration::Vec;
using registration::Frame;

enum Pass { None = 0, Halo = 1, Diffuser = 2, Jet = 4 };

// The original additive passes are measured against the original landmarks.
// Never feed the replacement scale, pitch or center correction back into them.
inline Vec reference(const Frame& at) {
    if (at.hull==registration::Hull::Sable) return at.world(0,sable::height,-sable::nozzle);
    return at.world(0,0,-6.75);
}

// Shared by both LODs and all emitting mouths. Offsets from the measured
// drive landmark are in game units along the corrected rigid basis. Apply
// the small cross-section correction about the nose-to-tail chord as in
// fleet::study, so adjusting height doesn't change the measured pitch.
inline Frame modelFrame(Frame at) {
    const bool kite=at.hull==registration::Hull::Kite;
    if (!kite && at.hull!=registration::Hull::Sable) return at;
    const Vec pivot=reference(at);
    if (kite) {
        // Nose patch rise 2.069 degrees, authored probe .281, retail -2.366.
        at.pitchDown(4.716);
        at.scale=1.08656;
        at.origin=pivot - at.across*.0053 + at.up*(.1425-.02*at.scale)
                        + at.forward*(6.75*at.scale-.5254);
    } else {
        at.scale=.60488;
        at.origin=pivot + at.across*.0101 - at.up*(.0854+sable::height*at.scale)
                        + at.forward*(sable::nozzle*at.scale+.1078);
    }
    const double height=kite ? 1.003423 : .96404;
    const double slope=kite ? .0049 : -.21171;
    at.across=at.across*(kite ? .98865 : .99868);
    at.forward=at.forward+at.up*((1-height)*slope);
    at.up=at.up*height;
    return at;
}

struct Nozzle { Vec mouth{}; double bore=0; Vec axis{}; double idle=0, travel=0; };
inline const fleet_drives::Hull* enginesFor(registration::Hull hull) {
    using registration::Hull;
    using fleet_drives::hulls;
    switch (hull) {
    case Hull::Kite: return &hulls[0];
    case Hull::Sable: return &hulls[1];
    case Hull::Archangel: return &hulls[2];
    case Hull::Battleaxe: return &hulls[3];
    case Hull::Claymore: return &hulls[4];
    case Hull::Cutlass: return &hulls[5];
    case Hull::Mace: return &hulls[6];
    case Hull::Pegasus: return &hulls[7];
    case Hull::Phoenix: return &hulls[8];
    case Hull::Poseidon: return &hulls[9];
    case Hull::Warhammer: return &hulls[10];
    default: return nullptr;
    }
}
struct Cluster { Nozzle nozzles[8]; unsigned count=0; Vec aft{}; };
Cluster authoritativeCluster(const engine_bridge::Instance& i);
bool authoritativeReady();
unsigned drawAuthoritative(const engine_bridge::Instance& i);

inline Cluster cluster(const Frame& measured) {
    const Frame at=modelFrame(measured);
    Cluster out;
    out.aft=at.forward*(-1);
    // The shader needs a unit direction and a circular bore that fits
    // inside the narrower dimension of the transformed lip.
    double radiusScale=at.scale;
    if (at.hull==registration::Hull::Kite || at.hull==registration::Hull::Sable) {
        out.aft=out.aft*(1/out.aft.length());
        radiusScale*=std::fmin(at.across.length(),at.up.length());
    }
    if (at.hull==registration::Hull::Sable) {
        for (int i=-1; i<=1; ++i)
            out.nozzles[out.count++]={at.world(i*.62928,.1652,-sable::nozzle),
                                      (i ? .195 : .233)*radiusScale};
    } else if (at.hull!=registration::Hull::Kite) {
        if (const auto* hull=enginesFor(at.hull)) {
            for (unsigned i=0;i<hull->count;++i) {
                const auto& s=hull->sockets[i];
                out.nozzles[out.count++]={at.world(s.x,s.up,-s.aft),s.bore*at.scale};
            }
        }
    } else {
        if (const auto* hull=enginesFor(at.hull)) {
            for (unsigned i=0;i<hull->count;++i) {
                const auto& s=hull->sockets[i];
                out.nozzles[out.count++]={at.world(s.x,s.up,-s.aft),s.bore*radiusScale};
            }
        }
    }
    return out;
}

inline Pass openingPass(const materials::Key& k, unsigned palette, long count) {
    if (palette!=0x4d118319 || palette!=k.palette || k.format!=5 ||
        k.width!=64 || k.height!=64) return None;
    if (k.tag==0x79babb1c74271c2eULL && count==19) return Halo;
    if (k.tag==0x8d91e5450354201cULL && count==22) return Jet;
    return None;
}

inline Pass identify(const materials::Key& k, unsigned palette, long count, bool chase=false) {
    if (!palette || palette != k.palette || k.format != 5 || k.width != k.height) return None;
    if (sable::family(palette)) {
        if (!chase && (palette==sable::flight || palette==sable::passage) && k.width==16) {
            // The side and rear camera angles use two different halo counts.
            if (k.tag==0x9db0e7769d6d25f9ULL && (count==6 || count==12)) return Halo;
            if (k.tag==0xa1863b2f1a93c97cULL && count==12) return Jet;
        }
        if (k.width!=32) return None;
        if (k.tag==0x54a4f32953fa5df2ULL && (count==12 || (!chase && count==4))) return Halo;
        if (k.tag==0xe79f86553aef16c8ULL && count==12) return Jet;
        return None;
    }
    // The Quarantine Compromised launch and F2 view use a second pair of
    // effects on the same mounts. Sample::belongs still verifies the span.
    if (k.width == 64 && (count == 16 || (chase && count>16 && count<=32)) &&
        (k.tag == 0x79babb1c74271c2eULL || k.tag == 0x3a4c1538bcc4cddeULL)) return Halo;
    if (k.width == 32 && count == 24 && k.tag == 0x36b58b65c19a3e25ULL) return Diffuser;
    if (k.width == 64 && (count == 32 || (chase && count>32 && count<=72)) &&
        (k.tag == 0x8d91e5450354201cULL || k.tag == 0xafb8ff5a7ef7734cULL)) return Jet;
    return None;
}

// The Mako rear camera clips a single nozzle against the bottom edge.
// Only the verified rear zoom can request these additional triangle counts.
inline Pass croppedBell(const Frame& f, const materials::Key& k, unsigned palette, long count) {
    using namespace registration;
    if (f.hull!=Hull::Sable || (f.support&(Chase|RearZoom))!=(Chase|RearZoom) ||
        palette!=sable::flight || k.palette!=palette || k.format!=5 ||
        k.width!=32 || k.height!=32 || f.forward.z>=-.96 ||
        !(f.origin.z< -5.96 && f.origin.z> -10.25)) return None;
    if (k.tag==0x54a4f32953fa5df2ULL && count==13) return Halo;
    if (k.tag==0xe79f86553aef16c8ULL && count>12 && count<=21) return Jet;
    return None;
}

// In a formation the near emitter can arrive after the tail but before
// the nose. Keep only the current light's bounds and brightness until we
// have all three landmarks. A clipped or mixed-depth light is ineligible.
struct PendingHalo {
    Vec center{};
    double power=0;
    bool accepts(const materials::Key& k,long n,const registration::Candidate& c) const {
        return !power && n==16 && k.tag==0x79babb1c74271c2eULL &&
               c.palette==0x4d118319 && identify(k,c.palette,n)==Halo &&
               c.batches>=18 && c.batches<32 && !c.nose.batches &&
               c.drive.complete() && c.pod.complete() && !c.envelope.invalid &&
               !c.envelope.edge && c.envelope.q0>=1./84;
    }
    bool measure(const light::Bounds& box,const registration::Region& drive) {
        if (power || box.points!=48 || box.edges || !drive.complete() ||
            !(box.q.lo>=1./84 && box.q.hi<=1./12 && box.dz.width()<7 &&
              box.x.width()>.5 && box.y.width()>.5 &&
              box.dx.width()<8 && box.dy.width()<8 &&
              box.a.lo>=.999 && box.a.hi<=1.001 && box.r.lo>=0 && box.r.hi<=1.001 &&
              std::fabs(box.r.midpoint()-box.g.midpoint())<.01 &&
              std::fabs(box.r.midpoint()-box.b.midpoint())<.01)) return false;
        const Vec origin={box.dx.midpoint(),box.dy.midpoint(),box.dz.midpoint()};
        if (!((origin-drive.estimate()).length()<2.5 && box.r.midpoint()>.001)) return false;
        center=origin;
        power=box.r.midpoint();
        return true;
    }
    bool fits(const Frame& pose) const {
        return power>0 && pose.hull!=registration::Hull::Sable &&
               (center-reference(pose)).length()<2.5;
    }
};

// On a steep rear orbit the old plume can leave the viewport before
// either new emitter. A clipped plume can have more than 32 triangles.
// Require both preceding light passes on this very hull. The geometric
// test below must then prove the cut is at the remote end of the jet.
inline bool orbitJet(const Frame& pose,unsigned palette,unsigned drawn,
                     const materials::Key& k,long count) {
    if (pose.hull!=registration::Hull::Kite || palette!=0x4d118319 ||
        (pose.support & registration::Chase) || count<=32 || count>72 ||
        (drawn & (Halo|Diffuser|Jet))!=(Halo|Diffuser) ||
        identify(k,palette,count,true)!=Jet) return false;
    const double d=-reference(pose).z;
    return d>6.5 && d<44 && pose.forward.z<-.42;
}

// A 16px halo or a clipped rear bell must not authorize a side cut.
// Set this alongside Halo only after the full flight lamp actually drew.
constexpr unsigned fullSableHalo=16; // bit 8 belongs to the windshield
inline bool sideJet(const Frame& pose,unsigned palette,unsigned drawn,
                    const materials::Key& k,long count,bool recentCockpit) {
    using namespace registration;
    if (pose.hull!=Hull::Sable || pose.view.units!=1 || pose.scale!=sable::size ||
        (pose.support!=0 && pose.support!=Edge && pose.support!=Chase &&
         !(recentCockpit && pose.support==Handoff)) ||
        (drawn & (Halo|fullSableHalo|Jet))!=(Halo|fullSableHalo) ||
        palette!=sable::flight || k.palette!=palette || k.format!=5 ||
        k.width!=32 || k.height!=32 || k.tag!=0xe79f86553aef16c8ULL ||
        count<15 || count>18) return false;
    // Intersect the measured aft axis with the outgoing x=1 or 639
    // plane. The socket must be inside and the cut within jet reach.
    const Vec p=reference(pose);
    const double sign=pose.forward.x<0 ? 1. : -1.;
    const double slope=319./focal;
    const double outward=-sign*pose.forward.x-slope*pose.forward.z;
    const double gap=-slope*p.z-sign*p.x;
    return -p.z>6 && -p.z<14 && std::fabs(pose.forward.x)>.15 &&
           sign*p.x>0 && outward>0 && gap>.65*outward && gap<4.55*outward;
}

struct Sample {
    Vec rgb{};
    double alpha = 0;
    double closest = 1e6, farthest = 0;
    double start = 1e6, end = -1e6, radius = 0;
    unsigned points = 0, edges = 0, bottom = 0;
    unsigned outgoing = 0;
    double firstEdge = 1e6, lastEdge = -1e6;

    bool add(const Frame& at, double x, double y, double q, double r, double g, double b, double a) {
        using namespace registration;
        if (!(q > .0001 && q < 1 && x >= 1 && x <= 639 && y >= 1 && y <= 479 &&
              r >= 0 && r <= 1.001 && g >= 0 && g <= 1.001 && b >= 0 && b <= 1.001 &&
              a >= .999 && a <= 1.001 && std::fabs(r-g) < .01 && std::fabs(g-b) < .01)) return false;
        const bool masked=at.support&Opening;
        if (masked && !(y>=235.91 && y<=244.09)) return false;
        const Vec p = {(x-centerX)/(focal*q), (centerY-y)/(focal*q), -1/q};
        const Vec offset = p - reference(at);
        const double d = offset.length();
        const double axial = -(offset.x*at.forward.x+offset.y*at.forward.y+offset.z*at.forward.z);
        const double side = offset.cross(at.forward).length();
        if (!std::isfinite(d) || !std::isfinite(axial) || !std::isfinite(side)) return false;
        if (d < closest) closest = d;
        if (d > farthest) farthest = d;
        if (axial < start) start = axial;
        if (axial > end) end = axial;
        if (side > radius) radius = side;
        rgb = rgb + Vec{r,g,b};
        alpha += a;
        ++points;
        if (x<1.1 || x>638.9 || y<1.1 || y>478.9 ||
            (masked && (y<236.1 || y>243.9))) {
            ++edges;
            if (y>478.9 && x>1.1 && x<638.9) ++bottom;
            if (y>1.1 && y<478.9 && (at.forward.x<0 ? x>638.9 : x<1.1)) ++outgoing;
            if (axial<firstEdge) firstEdge=axial;
            if (axial>lastEdge) lastEdge=axial;
        }
        return true;
    }

    bool belongs(Pass pass, bool chase=false, bool single=false) const {
        if (single) {
            if (edges || closest>1.1 || start<-.9 || start>.88 || radius>1.25) return false;
            if (pass==Halo) return (points==36 || (!chase && (points==12 || points==18))) &&
                radius>.19 && farthest<1.62 && end<1.45;
            return pass==Jet && points==36 && radius>.11 &&
                farthest<4.65 && end>1.5 && end<4.55;
        }
        if (!points || closest > 1.35 || start < -2.25 || start > .82) return false;
        switch (pass) {
        case Halo:
            return (points == 48 || (chase && edges && points>48 && points<=96)) &&
                   radius > 1.2 && radius < 3.2 && farthest < 3.8;
        case Diffuser:
            return points == 72 && radius > .6 && radius < 1.8 && farthest < 2 && end < 1.55;
        case Jet:
            if (!(radius > .55 && radius < 2 && farthest < 6.9 && start>-.8 && end<6.65))
                return false;
            if (chase && edges && points>96 && points<=216) return end>2.25;
            return points==96 && end>4.35;
        default:
            return false;
        }
    }
    bool opening(Pass pass) const {
        if (edges<3 || closest>1.35 || start< -1.65 || start>1.1) return false;
        if (pass==Halo) return points==57 && radius>.66 && radius<2.4 && farthest<2.9;
        if (pass==Jet) return points==66 && radius>.22 && radius<1.9 &&
                              end>4 && end<6.65 && farthest<6.9;
        return false;
    }
    bool clippedBell(Pass pass) const {
        if (edges<2 || bottom!=edges || closest>1.1 || start<-.9 ||
            start>.86 || radius>1.28 || radius<.11) return false;
        if (pass==Halo) return (points==36 || points==39) && radius>.19 &&
                               farthest<1.62 && end<1.45;
        return pass==Jet && points>=36 && points<=63 && farthest<4.65 &&
               end>1.06 && end<4.55 && lastEdge>.63;
    }
    bool clippedSideJet() const {
        // Keep the single-bell root and radius limits. Only the far end
        // may be shortened, with every cut on the same outgoing side.
        return points>=45 && points<=54 && edges>=2 && edges==outgoing &&
               closest<=1.1 && start>=-.9 && start<=.88 && radius>.11 && radius<=1.25 &&
               farthest<4.65 && end<4.55 && end-start>.65 && firstEdge>.25 &&
               lastEdge>.7 && lastEdge>end-.65;
    }
    bool clippedOrbitJet() const {
        return points>96 && edges>=2 && lastEdge>2.25 && lastEdge>end-1.4 &&
               belongs(Jet,true);
    }
    double power() const { return points ? (rgb.x + rgb.y + rgb.z) / (3*points) : 0; }
};

bool draw(const Frame& at, Pass pass, double power, bool sideCut=false);
void release();
} // namespace drive
