// SPDX-License-Identifier: LGPL-2.1-or-later
// Keep the berth, personnel card, chase and letterboxed exterior views distinct.
#pragma once
#include "plates.h"
#include "registration.h"

namespace sable {
using namespace registration;
constexpr unsigned passage = 0x747e6f15;
constexpr unsigned berth = 0x1e80a029;
constexpr unsigned flight = 0xef4e72ef;
constexpr unsigned salvage = 0x3e254e04;
constexpr unsigned independence = 0x912da83c;
constexpr double size = .485;
constexpr double nozzle = 6.32;
constexpr double height = .11;

inline bool family(unsigned palette) {
    return palette==berth || palette==flight || palette==salvage || palette==independence ||
           palette==passage;
}

// Report the first failed test on each attempted camera path.
struct Failure {
    const char** reason=nullptr;
    bool operator()(const char* why) const { if (reason) *reason=why; return false; }
};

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
// The upload palette selects a camera profile only after identification.
inline unsigned surfaceBit(const materials::Key& k) {
    if (k.format!=5 || !k.palette) return 0;
    for (unsigned i=0; i<sizeof(patches)/sizeof(Patch); ++i) {
        const auto& p = patches[i];
        if (p.tag==k.tag && k.width==p.w && k.height==p.h) return 1u<<i;
    }
    return 0;
}

inline unsigned bit(const materials::Key& k) {
    return family(k.palette) ? surfaceBit(k) : 0;
}

// The ramp and the F2 sweep have two additional detail levels. Neither is
// accepted in a pilot card or berth. Reserve disjoint bits so a
// partial draw cannot borrow a missing surface from another detail level.
constexpr Patch outlying[] = {
    {0x44ede53c51f349c3ULL,32,32}, {0x1bbf003ec546b614ULL,32,32},
    {0x50450a5149636a4aULL,16,16}, {0xa0f44c2aa07b6dd9ULL,16,16},
    {0x3512cdf615eb0c67ULL,16,32}, {0xc806429bad2c95efULL,16,16},
    {0xe27d4e70fd40b530ULL,32,32}, {0xe22260d77b3266ccULL,32,64},
    {0xbda8104a7481c118ULL,16,8}, {0xc8fc1f0594280f77ULL,16,16},
    {0x0e59442050789b33ULL,32,16}
};
constexpr unsigned farMask=0xffu<<16, middleMask=0x7fbu<<16;
constexpr unsigned approaching=0x1ffu<<16, crossing=0x3ffu<<16;
inline unsigned detailBit(const materials::Key& k) {
    if (k.format!=5 || !k.palette) return 0;
    for (unsigned i=0; i<sizeof(outlying)/sizeof(Patch); ++i) {
        const auto& p=outlying[i];
        if (k.tag==p.tag && k.width==p.w && k.height==p.h) return 1u<<(16+i);
    }
    return 0;
}

inline unsigned outlyingBit(const materials::Key& k) {
    return k.palette==flight || k.palette==passage ? detailBit(k) : 0;
}

// Observe the unobstructed sky interval once per frame, before any candidate.
// A normal flight sky extends to the top and bottom of the 480-line viewport.
struct Bars {
    double top=480, bottom=0, left=640, right=0;
    bool add(double x,double y,double q) {
        if (!(x>=.875 && x<=639.125 && y>=2 && y<=478 && q==0)) return false;
        left=std::fmin(x,left);
        right=std::fmax(x,right);
        top=std::fmin(y,top);
        bottom=std::fmax(y,bottom);
        return true;
    }
    bool valid() const {
        return right-left>145 && top>=60 && top<=81 && bottom>=399 && bottom<=420 &&
               std::fabs(top+bottom-480)<.45;
    }
    // The Alpha gate shot opens with a whole-width sky. Its symmetrical
    // black margins are still growing during the first distant hulls.
    bool arriving(const materials::Key& k,long count) const {
        return k.tag==0x098ec6eff2b2e77aULL && k.palette==0x68c69c46 && k.format==5 &&
               k.width==128 && k.height==128 && count>=24 && count<=36 &&
               left<=1.125 && right>=638.875 && top>=2 && top<60 &&
               bottom>420 && bottom<=478 && std::fabs(top+bottom-480)<.45;
    }
};

// An external camera can see different fragments of the sky in separate
// draws. Require world-depth zero at both vertical limits of the viewport.
struct OpenSky {
    bool top=false, bottom=false;
    void sample(double x,double y,double q) {
        if (!(x>=.875 && x<=639.125 && q==0)) return;
        top|=y>=.875 && y<=1.125;
        bottom|=y>=478.875 && y<=479.125;
    }
    bool full() const { return top && bottom; }
};

inline Region* region(Candidate& c, unsigned mask) {
    switch (mask) {
    case 1u<<16: return &c.brace;
    case 1u<<17: return &c.post;
    case 1u<<21: return &c.drive;
    case 1u<<22: return &c.nose;
    case 1u<<23: return &c.pod;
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

// During the first part of the F2 sweep the same camera traverses two
// coarser levels before the familiar rear and orbit views. A material
// match alone could be another courier anywhere in the sector. Only the
// recent cockpit, a full-height sky and a complete, centered five-region
// observation can reach this test.
constexpr unsigned broadside=0x7ffu<<16;
inline bool swingView(const Region& env, unsigned mask, Vec origin,Vec up,Vec forward) {
    const double d=-origin.z, scale=d/focal;
    const double x=((env.x0+env.x1)*.5-centerX)*scale;
    const double y=((env.y0+env.y1)*.5-centerY)*scale;
    const double w=(env.x1-env.x0)*scale, h=(env.y1-env.y0)*scale;
    const double fore=d-1/env.q1, aft=1/env.q0-d;
    // At speed the crossing continues farther left before the detail
    // changes. Its width follows the projected bow-to-tail axis.
    if (mask==crossing && d>88 && d<117 && env.points>=765 && env.points<=825 &&
        centered(env,272,348,212,270) && origin.x>-1.06 && origin.x<-.86 &&
        origin.y>-.22 && origin.y<.16 && forward.x<-.79 &&
        forward.y>-.55 && forward.y<-.18 && forward.z>.06 && forward.z<.32 &&
        std::fabs(up.x)<.12 && up.y>.52 && up.y<.66 && up.z>.74 && up.z<.86 &&
        origin.x-x>.26 && origin.x-x<.61 && origin.y+y>.27 && origin.y+y<.78 &&
        std::fabs(w+9.2*forward.x)<.25 && h>4.35 && h<6.1 &&
        fore>.9 && fore<1.58 && aft>2.46 && aft<2.96)
        return true;
    // When the pilot is moving, the camera follows the nose further into
    // the dive. The ship stays almost centered until the high pass ends.
    // Its projected midline must agree with the independent marker fit.
    if ((mask==farMask || mask==crossing) && centered(env,284,349,212,270) &&
        origin.x>-.81 && origin.x<.21 && origin.y>-.24 && origin.y<.99 &&
        x> -1.16 && x<.17 && y>-.41 && y<.87 &&
        origin.x-x>.01 && origin.x-x<.47 && origin.y+y>.27 && origin.y+y<.84 &&
        forward.x<-.32 && forward.y<-.32 && forward.y>-.73 &&
        forward.z>.08 && forward.z<.74 && std::fabs(up.x)<.16 &&
        up.y>.39 && up.y<.78 && up.z>.65 && up.z<.94 &&
        w>4.73 && w<8.82 && h>5.15 && h<7.54 &&
        fore>1.02 && fore<3.06 && aft>2.31 && aft<3.43) {
        if (mask==farMask)
            return d>156 && d<198 && h>6.73 && forward.z>.35 && forward.y<-.48 &&
                   env.points>=486 && env.points<=549;
        return d>82 && d<178 && env.points>=708 && env.points<=825;
    }
    if (!(centered(env,272,352,210,271) && x> -1.49 && x<-.42 && y>-.78 && y<.93 &&
          w>4.62 && w<9.6 && h>3.95 && h<7.61 && fore>.58 && fore<3.15 &&
          aft>2.17 && aft<4.29 && origin.x>-.93 && origin.x<-.39 &&
          origin.y>-.39 && origin.y<.98 && std::fabs(up.x)<.17 &&
          up.y>.32 && up.y<.84 && up.z>.55 && up.z<.96 &&
          forward.x<-.31 && forward.y>-.75 && forward.y<.68 &&
          forward.z>-.74 && forward.z<.7)) return false;
    if (mask==farMask)
        return d>156 && d<193 && env.points>=486 && env.points<=549 &&
               h>6.73 && origin.y<.27 && forward.z>.35 && forward.y<-.48;
    if (mask==crossing)
        return d>82 && d<178 && env.points>=666 && env.points<=825 &&
               origin.y<.45 && forward.z>-.17 && forward.y<.21;
    if (mask==broadside)
        return d>82 && d<138 && env.points>=663 && env.points<=759 &&
               w>7.6 && forward.x<-.83 && forward.y>-.13 && forward.y<.49;
    return mask==middleMask && d>81 && d<124 && env.points>=651 && env.points<=753 &&
           origin.y>.42 && forward.y>.19 && forward.z<-.1;
}

inline bool distant(const Candidate& input, unsigned mask, Frame& out, bool swing=false, Failure fail={}) {
    const bool farLevel=mask==farMask;
    const bool toward=mask==approaching || mask==crossing;
    const bool added=swing && mask==broadside;
    if ((!farLevel && !toward && mask!=middleMask && !added) || input.palette!=flight ||
        input.batches!=(farLevel ? 8u : mask==approaching ? 9u : added ? 11u : 10u)) return fail("lod");
    const Region& env=input.envelope;
    if (env.invalid || env.edge || !centered(env,204,365,212,274) ||
        !(env.q0>1./385 && env.q0<env.q1 && env.q1<1./73) ||
        (!swing && (farLevel ? (env.points<435 || env.points>564) :
          toward ? (env.points<720 || env.points>828) : (env.points<585 || env.points>708))) ||
        input.backgroundQ>=env.q0 || (input.foregroundQ && input.foregroundQ<=env.q1))
        return fail("envelope");
    const Region* references[]={&input.nose,&input.drive,&input.pod,&input.brace,&input.post};
    for (const auto* r:references) if (r->batches!=1 || !r->complete()) return fail("landmarks");
    const Vec a=input.nose.estimate(), b=input.drive.estimate(), c=input.pod.estimate();
    const double span=(a-b).length(), bow=(a-c).length(), aft=(b-c).length();
    const bool foreshortened=!swing && farLevel && env.points==507 &&
        input.drive.points==9 && input.pod.points==21 && input.post.points==66 &&
        centered(env,304,336,230,251) && env.q0>1./182 && env.q1<1./154 &&
        span>6.4 && span<6.5 && bow>2.39 && bow<2.46 && aft>4.61 && aft<4.74;
    // At the first nine-batch view the pod can appear 0.002 units nearer
    // the bow. Retain the depth, call counts and marker checks for this pose.
    const bool approachingEdge=!swing && mask==approaching && env.points==765 &&
        input.nose.points==42 && input.drive.points==9 && input.pod.points==57 &&
        input.brace.points==261 && input.post.points==102 && centered(env,306,333,233,249) &&
        env.q0>1./177 && env.q1<1./151 && span>6.42 && span<6.49 &&
        bow>2.41 && bow<=2.43 && aft>4.65 && aft<4.72;
    if (!foreshortened && !approachingEdge &&
        !(span>6.02 && span<6.49 && bow>2.43 && bow<4.14 && aft>2.74 && aft<4.72))
        return fail("distances");
    const Vec forward=(a-b)*(1/span), normal=forward.cross(b-c);
    const double separation=normal.length();
    if (!(separation>1.17 && separation<1.92)) return fail("axis");
    const Vec across=normal*(-1/separation), up=forward.cross(across);
    const Vec origin=b+forward*(nozzle*size-.08)-up*(height*size+.081);
    const Vec brace=input.brace.estimate(), post=input.post.estimate();
    const double d=-origin.z;
    if (swing) {
        if (!(separation>1.48 && separation<1.87 && bow>3.31 && bow<4.04 &&
              aft>3.05 && aft<3.83 && (origin-brace).length()<1.51 &&
              (origin-post).length()<1.56 && (a-post).length()>1.66 &&
              (a-post).length()<2.34 && (b-brace).length()>3.48 &&
              (b-brace).length()<4.36 && swingView(env,mask,origin,up,forward))) return fail("swing");
        out={origin,across,up,forward,size,std::fabs(span/6.26-1),unsigned(Handoff),{},Hull::Sable};
        return true;
    }
    // The forward view of the gate approach introduces two intermediate
    // sets of surfaces before the full detail exterior rolls past the camera.
    if (toward && !(centered(env,294,350,224,258) && up.y>.94 &&
          origin.x>-.67 && origin.x<-.19 && origin.y>.19 && origin.y<.82 &&
          forward.x>.19 && forward.x<.59 && forward.y>-.16 && forward.y<.04 &&
          forward.z>.79 && d>90 && d<175 && span>6.24 && separation<1.63 &&
          (origin-post).length()<1.67 && (origin-brace).length()<1.55)) return fail("approach");
    if (!(up.y>.76 && d>(farLevel ? 145 : 79) && d<(farLevel ? 370 : 176) &&
          origin.x> -9.5 && origin.x<1.4 && std::fabs(origin.y)<1.65 &&
          1/env.q0<d+6.65 && 1/env.q1>d-6.65 &&
          (origin-brace).length()<1.65 && (origin-post).length()<1.75 &&
          (a-post).length()>1.65 && (a-post).length()<2.7 &&
          (b-brace).length()>3.08 && (b-brace).length()<4.44)) return fail("distant");
    out={origin,across,up,forward,size,std::fabs(span/6.26-1),0u,{},Hull::Sable};
    return true;
}

// In the tunnel the foreground camera first sees the bow. As the ship passes
// the camera it can be clipped or completely offscreen. Wait for a complete
// group on the far side. A queued tunnel wall is required by the caller.
inline bool transit(const Candidate& input,unsigned mask,Frame& out) {
    const bool end=mask==farMask;
    const bool distant=end || mask==middleMask;
    const bool bow=mask==0x73ff || mask==0x77ff;
    const bool rear=mask==0x1fff;
    const auto& env=input.envelope;
    if (input.palette!=passage || (!bow && !rear && !distant) || env.invalid || env.edge ||
        input.batches!=(end ? 8u : distant ? 10u : mask==0x77ff ? 14u : 13u) ||
        !(env.q0>1./208 && env.q1<1./8 && env.q0<env.q1) ||
        input.backgroundQ>=env.q0 || (input.foregroundQ && input.foregroundQ<=env.q1))
        return false;
    const bool hidden=mask==0x73ff;
    const Region* markers[]={&input.nose,&input.pod,&input.brace,&input.post};
    for (auto r:markers) if (r->batches!=1 || !r->complete()) return false;
    // The leading edge of the nozzle peeks past the post for an instant.
    // Its single face is usable only within the close crossing and with all
    // four other references present, including the post immediately behind it.
    const auto& drive=input.drive;
    const bool sliver=mask==0x77ff && drive.points==3 && !drive.invalid && !drive.edge &&
        drive.x1-drive.x0>9 && drive.x1-drive.x0<16 && drive.y1-drive.y0>1 &&
        drive.y1-drive.y0<4 && drive.q0>1./36 && drive.q1<1./24 && drive.q1<drive.q0*1.03;
    if (!hidden && (drive.batches!=1 || (!sliver && !drive.complete()))) return false;
    if (hidden && (input.drive.batches || input.drive.points || input.drive.invalid)) return false;
    const Vec a=input.nose.estimate(), b=(hidden ? input.post : drive).estimate(), c=input.pod.estimate();
    const double span=(a-b).length(), bowSpan=(a-c).length(), tailSpan=(b-c).length();
    if (!(span>6.03 && span<6.64)) return false;
    const Vec forward=(a-b)*(1/span), normal=forward.cross(b-c);
    const double separation=normal.length();
    if (!(separation>1.19 && separation<1.53)) return false;
    const Vec across=normal*(-1/separation), up=forward.cross(across);
    const Vec origin=b+forward*(nozzle*size-(hidden ? 0 : .08))-up*(height*size+(hidden ? .189 : .081));
    const double d=-origin.z;
    const double w=(env.x1-env.x0)*d/focal, h=(env.y1-env.y0)*d/focal;
    const Vec brace=input.brace.estimate(), post=input.post.estimate();
    if (!(up.y>.88 && std::fabs(up.x)<.23 && forward.x>.02 && forward.x<.87 &&
          1./env.q0<d+6.4 && 1./env.q1>d-6.4)) return false;
    if (distant) {
        if (end && !(env.points>=435 && env.points<=507 && d>157 && d<200 &&
                     origin.x>9.5 && origin.y>4.0)) return false;
        if (!end && !(env.points>=612 && env.points<=720 && d>86 && d<176)) return false;
        if (!(centered(env,298,411,195,267) && origin.x>.64 && origin.x<17.1 &&
              origin.y>.12 && origin.y<7.4 && up.y>.97 && forward.z<-.96 &&
              span<6.35 && bowSpan>3.53 && bowSpan<4.11 && tailSpan>2.71 && tailSpan<3.19 &&
              (origin-brace).length()<1.17 && (origin-post).length()<1.22 &&
              w>4.44 && w<5.18 && h>2.31 && h<2.98)) return false;
    } else {
        if (!(bowSpan>2.32 && bowSpan<2.76 && tailSpan>4.11 && tailSpan<4.79 &&
              (a-brace).length()<.52 && (b-post).length()<.64)) return false;
        if (bow) {
            const bool inbound=centered(env,176,475,167,386) && std::fabs(origin.x)<.41 &&
                origin.y>.17 && origin.y<.59 && w>4.57 && w<5.57 && h>3.03 && h<4.11;
            const bool crossingCamera=!hidden && centered(env,250,638.75,178,419.125) &&
                origin.x>.05 && origin.x<3.35 && origin.y>-.76 && origin.y<.58 &&
                forward.x>.26 && forward.x<.49 && forward.y>-.31 &&
                w>4.62 && w<6.29 && h>3.23 && h<4.93 && d>13;
            if (!(env.points>=996 && env.points<=1125 && d>12.6 && d<32 &&
                  forward.z>.84 && forward.y<-.06 && span>6.22 &&
                  (inbound || crossingCamera))) return false;
        } else if (!(env.points>=900 && env.points<=1011 && d>20 && d<96 &&
                     centered(env,296,638,166,316) && origin.x>.68 && origin.x<12 &&
                     origin.y>.08 && origin.y<1.35 && forward.z<-.53 &&
                     span<6.48 && w>4.16 && w<5.48 && h>2.18 && h<3.64)) return false;
    }
    out={origin,across,up,forward,size,std::fabs(span/(distant ? 6.26 : 6.34)-1),
         hidden ? unsigned(WithoutDrive) : 0u,{},Hull::Sable};
    return true;
}

inline bool orbitSet(unsigned mask,unsigned batches) {
    switch (mask) {
    case 0x1fff: case 0x73ff: case 0x37ff: return batches==13;
    case 0x3fff: case 0x77ff: return batches==14;
    case 0x7fff: return batches==15;
    default: return false;
    }
}

// Check the camera framing in depth-scaled units, independent of zoom.
// The near orbit can clip the aft post while both drive and brace remain
// visible. Never infer a missing drive from a clipped post.
inline bool orbitView(const Region& env,Vec origin,Vec up,Vec forward) {
    const double d=-origin.z;
    const double scale=d/focal;
    const double x=(.5*(env.x0+env.x1)-centerX)*scale;
    const double y=(.5*(env.y0+env.y1)-centerY)*scale;
    const double w=(env.x1-env.x0)*scale, h=(env.y1-env.y0)*scale;
    const double fore=d-1/env.q1, aft=1/env.q0-d;
    return d>8.1 && d<95 && std::fabs(origin.x)<1.27 &&
           origin.y>-.04 && origin.y<.94 && up.y>.90 && up.z>.09 && up.z<.43 &&
           std::fabs(up.x)<.12 && std::fabs(forward.y)<.44 &&
           std::fabs(x)<1.23 && y>-.23 && y<1.33 &&
           w>4.15 && w<9.52 && h>2.53 && h<5.25 &&
           fore>1.56 && fore<5.37 && aft>2.22 && aft<5.65 &&
           (!env.edge || (d<12.2 && env.y0>95));
}

// F2 can start well above the stern or on a high pass across the beam.
// Only a recently confirmed Mako cockpit can supply the extra context.
// No pose survives a frame. A settled rear view ends the allowance.
struct Departure {
    unsigned budget=0;
    void advance(bool enabled, bool cockpit, bool other, bool settled) {
        if (!enabled || other || settled) budget=0;
        else if (cockpit) budget=120;
        else if (budget) --budget;
    }
};

inline bool departureView(const Region& env, Vec origin, Vec up, Vec forward) {
    const double d=-origin.z, scale=d/focal;
    const double x=(.5*(env.x0+env.x1)-centerX)*scale;
    const double y=(.5*(env.y0+env.y1)-centerY)*scale;
    const double w=(env.x1-env.x0)*scale, h=(env.y1-env.y0)*scale;
    const double fore=d-1/env.q1, aft=1/env.q0-d;
    return !env.edge && env.points>=930 && env.points<=1155 &&
           d>11.6 && d<94 && origin.x>-.91 && origin.x<-.05 &&
           origin.y>-.42 && origin.y<.91 && std::fabs(up.x)<.066 &&
           up.y>.41 && up.y<.94 && up.z>.35 && up.z<.92 &&
           forward.x<-.12 && forward.z<.41 && forward.y>-.64 && forward.y<.71 &&
           std::fabs(origin.x-.88*forward.x)<.16 &&
           std::fabs(origin.y-.81*forward.y-.23*up.y)<.29 &&
           x> -1.28 && x<.05 && y>-.73 && y<1.06 &&
           w>4.28 && w<9.43 && h>2.58 && h<6.36 &&
           fore>.62 && fore<4.43 && aft>2.18 && aft<5.47;
}

// Follow the same moving approach at full detail. The drive, nose, pod
// and forward brace must remain whole. Only the aft post can graze the
// edge as the rear camera goes under the ship.
inline bool dive(const Region& env,unsigned mask,Vec origin,Vec up,Vec forward) {
    const double d=-origin.z, scale=d/focal;
    const double x=(.5*(env.x0+env.x1)-centerX)*scale;
    const double y=(.5*(env.y0+env.y1)-centerY)*scale;
    const double w=(env.x1-env.x0)*scale, h=(env.y1-env.y0)*scale;
    const double fore=d-1/env.q1, aft=1/env.q0-d;
    // On a moving return from F1 the camera can be above the quarter
    // while still well outside the close dive. The projected midpoint
    // follows the measured hull better than a fixed offset along forward.
    // Require the intact rear set and check both ends in depth as it turns.
    if ((mask==0x1fff || mask==0x3fff) && !env.edge &&
        env.points>=930 && env.points<=1080 && d>24 && d<76 &&
        origin.x>-.98 && origin.x<.12 && origin.y>.32 && origin.y<.99 &&
        std::fabs(up.x)<.085 && up.y>.43 && up.y<.94 && up.z>.34 && up.z<.91 &&
        forward.x<-.29 && forward.y>.10 && forward.y<.66 && forward.z<-.04 &&
        std::fabs(origin.x-x)<.42 && origin.y+y>.23 && origin.y+y<.81 &&
        w>4.55 && w<9.28 && h>3.9 && h<5.95 &&
        fore>.82 && fore<4.17 && aft>2.31 && aft<5.08 &&
        std::fabs(fore+4.55*forward.z)<.86 && std::fabs(w+8.96*forward.x)<1.85)
        return true;
    if (!(d>7.15 && d<95 && std::fabs(up.x)<.11 && up.y>.39 && up.y<.99 &&
          up.z>.18 && up.z<.94 && origin.x>-.91 && origin.x<.18 &&
          origin.y>-.4 && origin.y<.82 && forward.x<-.01 &&
          x> -1.27 && x<.19 && y>-.61 && y<1.09 &&
          origin.y+y>.14 && origin.y+y<1.02 &&
          w>4.08 && w<9.42 && h>3.15 && h<7.48 &&
          fore>.57 && fore<4.45 && aft>2.12 && aft<5.46)) return false;
    if (mask==0x77ff)
        return !env.edge && d>10.5 && env.points>=1017 && env.points<=1155 &&
               forward.x<-.32 && forward.y<-.04 && forward.y>-.71 &&
               forward.z>-.04 && forward.z<.74 && up.y<.79 &&
               origin.x-x>.025 && origin.x-x<.54 && fore<3.18 && aft<3.5;
    if (mask==0x37ff)
        return !env.edge && env.points>=915 && env.points<=1095 &&
               forward.x<-.73 && std::fabs(forward.z)<.41 && up.y<.66 &&
               w>6.74 && h<5.96 && fore<2.29 && aft<3.33;
    return (mask==0x1fff || mask==0x3fff) && d<14 && env.points>=831 && env.points<=1095 &&
           forward.z<-.19 && forward.y>.13 && forward.y<.76 &&
           std::fabs(origin.x-.94*forward.x)<.24 &&
           (!env.edge || (d<10 && env.y1>=478.875 && env.y0>5));
}

// The moving F2 pass crosses the beam at full detail, then rises
// toward the stern. Require both measured supports and the projected
// hull width and depth, including the short all-material broadside.
inline bool highPass(const Region& env,unsigned mask,Vec origin,Vec up,Vec forward) {
    const double d=-origin.z, scale=d/focal;
    const double x=(.5*(env.x0+env.x1)-centerX)*scale;
    const double y=(.5*(env.y0+env.y1)-centerY)*scale;
    const double w=(env.x1-env.x0)*scale, h=(env.y1-env.y0)*scale;
    const double fore=d-1/env.q1, aft=1/env.q0-d;
    return (mask==0x77ff || mask==0x7fff || mask==0x3fff || mask==0x1fff) &&
        !env.edge && env.points>=975 && env.points<=1110 && d>51 && d<92 &&
        origin.x>-1.29 && origin.x<-.43 && origin.y>.11 && origin.y<1.23 &&
        std::fabs(up.x)<.05 && up.y>.48 && up.y<.85 && up.z>.54 && up.z<.9 &&
        forward.x<-.6 && forward.y>-.21 && forward.y<.53 &&
        forward.z>-.65 && forward.z<.12 &&
        origin.x-x>-.12 && origin.x-x<.48 && origin.y+y>.38 && origin.y+y<.87 &&
        std::fabs(w+9.22*forward.x)<.26 && h>4.05 && h<5.2 &&
        fore>.78 && fore<3.28 && aft>2.38 && aft<4.13 &&
        std::fabs(fore+4.1*forward.z)<1.48;
}

// With a little steering the rear orbit can remain almost level as
// full detail returns. Distinguish it from a distant actor using the
// projected midpoint, both depth extremes and the complete rear set.
inline bool levelOrbit(const Candidate& c,Vec origin,Vec up,Vec forward) {
    const Region& e=c.envelope;
    const double d=-origin.z, scale=d/focal;
    const double x=(.5*(e.x0+e.x1)-centerX)*scale;
    const double y=(.5*(e.y0+e.y1)-centerY)*scale;
    const double w=(e.x1-e.x0)*scale, h=(e.y1-e.y0)*scale;
    const double fore=d-1/e.q1, aft=1/e.q0-d;
    return !e.edge && e.points>=912 && e.points<=990 && d>45 && d<95 &&
        c.nose.points==72 && c.drive.points==36 && c.brace.points==15 &&
        c.pod.points>=18 && c.pod.points<=30 && c.post.points>=39 && c.post.points<=48 &&
        std::fabs(origin.x)<.2 && origin.y>.08 && origin.y<.27 &&
        std::fabs(forward.x)<.13 && forward.y>.025 && forward.y<.10 && forward.z<-.98 &&
        std::fabs(up.x)<.04 && up.y>.99 && up.z>.02 && up.z<.10 &&
        std::fabs(origin.x-x)<.085 && std::fabs(origin.y+y-.49)<.06 &&
        w>4.6 && w<4.87 && h>2.56 && h<2.78 &&
        fore>4.11 && fore<4.26 && aft>4.99 && aft<5.21;
}

inline bool fit(const Candidate& input, unsigned mask, bool preview, Frame& out, bool bars=false,
                bool fullSky=false, bool recentCockpit=false, Failure fail={}) {
    if (input.palette==passage) return fail("passage");
    const bool cinematic=bars && !preview && input.palette!=berth;
    const bool spinning=fullSky && !bars && !preview && input.palette!=berth &&
                        orbitSet(mask,input.batches);
    const bool leaving=spinning && recentCockpit && input.palette==flight &&
        (!input.envelope.edge || ((mask==0x1fff || mask==0x3fff) && input.post.edge)) && input.drive.complete() &&
        (mask==0x1fff || mask==0x77ff || mask==0x37ff || mask==0x3fff);
    const bool clippedPost=spinning && input.envelope.edge && input.post.edge &&
        input.drive.complete() && input.post.points>=6 && !input.post.invalid;
    if (mask>>16) {
        if (cinematic) return distant(input,mask,out,false,fail);
        if (bars || preview || !fullSky || !recentCockpit) return fail("sweep-context");
        return distant(input,mask,out,true,fail);
    }
    if (!family(input.palette) || (mask & required)!=required || mask>=1u<<15 ||
        input.batches<12 || input.batches>15 || input.nose.batches!=1 ||
        input.drive.batches>1 || input.pod.batches!=1 || input.post.batches!=1 ||
        input.brace.batches!=1 || input.drive.invalid || input.drive.edge ||
        !input.nose.complete() || (!input.post.complete() && !clippedPost) || !input.pod.complete() ||
        !input.brace.complete()) return fail("landmarks");
    const Region& env = input.envelope;
    if (env.invalid || (env.edge && !spinning) || env.points<765 || env.points>1260 ||
        !(env.q0>0 && env.q0<env.q1 && env.q1<.25)) return fail("envelope");
    if (input.backgroundQ>=env.q0 || (input.foregroundQ && input.foregroundQ<=env.q1))
        return fail("depth");
    const bool dock = input.palette==berth;
    const bool chase = !preview && !dock && !cinematic && !spinning;
    if (preview) {
        if (input.palette!=flight || input.backgroundQ || input.foregroundQ || !centered(env,379,514,318,369) ||
            env.q0<=1./150 || env.q1>=1./100) return fail("card");
    } else if (dock) {
        if (!centered(env,227,416,149,340) || env.q0<=1./112 || env.q1>=1./21 ||
            env.points<935 || input.batches!=14) return fail("berth");
    } else if (cinematic) {
        if (input.batches<13 || !centered(env,98,544,74,406) ||
            !(env.q0>1./115 && env.q1<1./8)) return fail("cinema");
    } else if (spinning) {
        if (env.points<830 || env.points>1170 || env.q0<1./102 || env.q1>=1./4) return fail("orbit-range");
    } else {
        // A matched paint family can also occur on distant actors in story scenes.
        // The rear camera sits within a narrow distance band over the player.
        if (env.q1<1./10 || env.q0<1./19 || env.x0>215 || env.x1<425 ||
            env.y0>209 || env.y1<326 || !(mask & (1u<<11))) return fail("chase-range");
    }
    const View view = preview ? personnel : View{};
    auto point = [view](const Region& r) { return r.local(view).estimate(); };
    // A glancing view can leave only one triangle on the drive face.
    // Its measured center must still agree with a complete independent post.
    const bool sliver=spinning && mask==0x77ff && input.drive.points==3 &&
        input.drive.batches==1 && input.drive.x1-input.drive.x0>.1 &&
        input.drive.y1-input.drive.y0>.1 && input.drive.q1<1.3*input.drive.q0 &&
        input.post.complete();
    const bool narrow=cinematic && input.palette==flight && mask==0x77ff &&
        input.drive.batches==1 && input.drive.points>=6 && input.drive.points<=12 &&
        input.drive.x1>input.drive.x0 && input.drive.y1-input.drive.y0>1. &&
        input.drive.q0>1./105 && input.drive.q1<1./79 &&
        input.drive.q1<input.drive.q0*1.015 && input.post.complete();
    const bool backup = !input.drive.complete() && !sliver && !narrow;
    if (backup && !preview && !(spinning && mask==0x73ff && !input.drive.batches)) return fail("drive");
    const Vec a=point(input.nose), b=point(backup ? input.post : input.drive), c=point(input.pod);
    if ((a-point(input.brace)).length()>.53 || (b-point(input.post)).length()>.68) return fail("supports");
    const double span=(a-b).length(), bow=(a-c).length(), aft=(b-c).length();
    const double error=std::fmax(std::fabs(span/6.34-1),
        std::fmax(std::fabs(bow/2.55-1), std::fabs(aft/4.40-1)));
    const double normalLimit=preview ? .078 : spinning && env.q1>.085 ? .096 : .053;
    if (!(error<normalLimit || (leaving && error<.079))) return fail("distances");
    const Vec forward=(a-b)*(1/span);
    const Vec normal=forward.cross(b-c);
    const double separation=normal.length();
    if (!(separation>1.14 && separation<1.72)) return fail("axis");
    const Vec across=normal*(-1/separation);
    const Vec up=forward.cross(across);
    const Vec socket=backup ? b-up*.189 : b-forward*.08-up*.081;
    const Vec origin=socket+(forward*nozzle-up*height)*size;
    const double d=-origin.z;
    const bool high=spinning && recentCockpit && input.palette==flight &&
        input.drive.complete() && span>6.23 && span<6.38 && separation>1.51 && separation<1.62 &&
        highPass(env,mask,origin,up,forward);
    if (!(up.y>.8 || leaving || high)) return fail("up");
    if (std::fabs(origin.x)>(cinematic ? 10. : dock ? 3.15 : 1.6) || (!high && std::fabs(origin.y)>.99) ||
        !(1/(env.q0*view.units)<d+6.65 && 1/(env.q1*view.units)>d-6.65)) return fail("origin");
    if (preview && !(d>60 && d<65 && up.y>.96)) return fail("card-pose");
    if (dock && !(d>28 && d<106 && forward.z>.65)) return fail("berth-pose");
    if (cinematic) {
        // The passing launch camera is off axis. The close loss camera stays
        // centered. Neither provides a stable player identity outside its shot.
        const bool launch=input.palette==flight && d>40 && d<100 && up.y>.94 &&
            forward.x<-.24 && forward.z<-.28 && origin.x<.8 && (mask & (1u<<11));
        const bool loss=d>13 && d<28 && std::fabs(origin.x)<.85 &&
            std::fabs(origin.y)<.75 && env.points>=900 && input.batches>=14;
        const bool arrival=input.palette==flight && d>39 && d<102 && up.y>.94 &&
            (mask==0x77ff || mask==0x7fff || mask==0x3fff || mask==0x1fff) &&
            centered(env,226,416,209,277) && env.points>=897 && env.points<=1191 &&
            forward.x>.39 && forward.y>-.11 && forward.y<.12 &&
            origin.x>-.85 && origin.x<-.11 && origin.y>.07 && origin.y<.61 &&
            separation>1.20 && separation<1.5 && span>6.10 && span<6.55;
        if (!launch && !arrival && !loss) return fail("shot");
    }
    // At the right-hand crop the rear post and lower silhouette can
    // clip before the drive. Keep the full drive requirement. The post
    // still locates the near plane, but cannot supply a pose on its own.
    if (clippedPost && mask==0x1fff && input.palette==flight && input.drive.batches==1 &&
        env.points>=885 && env.points<=930 && input.nose.points==72 &&
        input.brace.points==15 && input.pod.points==30 && input.drive.points==18 &&
        input.post.points==33 && input.post.x1>=638.875 && input.post.q1==env.q1 &&
        env.x0>85 && env.x0<120 && env.y0>130 && env.y0<165 && env.y1>=478.875 &&
        d>7.3 && d<8.1 && d-1/env.q1>3.32 && d-1/env.q1<3.78 &&
        1/env.q0-d>4.31 && 1/env.q0-d<4.72 &&
        origin.x>.16 && origin.x<.33 && origin.y>.08 && origin.y<.26 &&
        forward.x>-.58 && forward.x<-.47 && forward.y>.12 && forward.y<.21 && forward.z<-.79 &&
        std::fabs(up.x)<.14 && up.y>.96 && up.z>.08 && up.z<.19 &&
        span>6.21 && span<6.34 && separation>1.4 && separation<1.54 &&
        (b-point(input.post)).length()<.38) {
        out={origin,across,up,forward,size,error,RearZoom|Edge,view,Hull::Sable};
        return true;
    }
    const bool level=spinning && mask==0x1fff && input.palette==flight &&
        span>6.24 && span<6.34 && (b-point(input.post)).length()<.25 &&
        levelOrbit(input,origin,up,forward);
    const bool transition=spinning && !(error<normalLimit && (level || orbitView(env,origin,up,forward)));
    if (transition && !high && !(leaving && error<.079 && !backup &&
        span>6.19 && span<6.39 && separation>1.36 &&
        (departureView(env,origin,up,forward) || dive(env,mask,origin,up,forward)))) return fail("transition");
    if (spinning && (separation<1.26 || separation>(transition ? 1.70 : 1.66) || !(span>6.17 && span<6.59))) return fail("orbit-axis");
    if (chase && !(d>8.5 && d<11.5 && forward.z<-.85 && std::fabs(origin.x)<.65)) return fail("chase-pose");
    const unsigned support=transition ? unsigned(Handoff) : chase ? unsigned(Chase) :
        spinning ? ((backup ? unsigned(WithoutDrive) : 0u) | (env.edge ? unsigned(Edge) : 0u)) : 0u;
    out={origin,across,up,forward,size,error,support,view,Hull::Sable};
    return true;
}
} // namespace sable
