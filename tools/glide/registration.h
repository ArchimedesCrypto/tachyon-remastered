// SPDX-License-Identifier: LGPL-2.1-or-later
// Aggregate screen regions only. Positive X right, Y up and Z toward the observer.
#pragma once
#include <cmath>
#include <stdint.h>

namespace registration {
struct Vec {
    double x, y, z;
    Vec operator+(Vec v) const { return {x+v.x, y+v.y, z+v.z}; }
    Vec operator-(Vec v) const { return {x-v.x, y-v.y, z-v.z}; }
    Vec operator*(double s) const { return {x*s, y*s, z*s}; }
    double length() const { return std::sqrt(x*x + y*y + z*z); }
    Vec cross(Vec b) const { return {y*b.z-z*b.y, z*b.x-x*b.z, x*b.y-y*b.x}; }
};

// Estimated independently from the motion of three material regions in the lab.
// Use this profile only with the original 640 x 480 projection.
constexpr double focal = 686.21;
constexpr double centerX = 320.0;
constexpr double centerY = 240.0;
struct View {
    double x = centerX, y = centerY, units = 1;
};
constexpr View personnel{445,341,2};

struct Region {
    double x0 = 1e6, y0 = 1e6, q0 = 1e6;
    double x1 = -1e6, y1 = -1e6, q1 = -1e6;
    unsigned points = 0, batches = 0;
    bool invalid = false, edge = false;

    void add(double x, double y, double q) {
        if (!(x >= .875 && x <= 639.125 && y >= .875 && y <= 479.125 &&
              q > 0.0001 && q < 1)) {
            invalid = true;
            return;
        }
        if (x <= 1.125 || x >= 638.875 || y <= 1.125 || y >= 478.875) edge = true;
        ++points;
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
        if (q < q0) q0 = q;
        if (q > q1) q1 = q;
    }

    bool complete() const {
        return !invalid && !edge && points >= 6 && x1-x0 > .1 && y1-y0 > .1 && q1 < 1.7*q0;
    }
    Vec estimate() const {
        const double depth = .5 * (1/q0 + 1/q1);
        return {(.5*(x0+x1) - centerX) * depth / focal,
                (centerY - .5*(y0+y1)) * depth / focal,
                -depth};
    }
    Region local(View view) const {
        Region r = *this;
        r.x0 -= view.x-centerX;
        r.x1 -= view.x-centerX;
        r.y0 -= view.y-centerY;
        r.y1 -= view.y-centerY;
        r.q0 *= view.units;
        r.q1 *= view.units;
        return r;
    }
};

enum class Hull { Kite, Sable };

struct Frame {
    Vec origin, across, up, forward;
    double scale, error;
    unsigned support;
    View view{};
    Hull hull = Hull::Kite;
    float biasUnits = 0;
    Vec world(double x, double y, double z) const {
        return origin + (across*x + up*y + forward*z) * scale;
    }
};

enum Support : unsigned { WithoutDrive = 1, WithoutPod = 2, Close = 4, Edge = 8, Chase = 16, Handoff = 32,
                          Approach = 64 };

inline bool orient(Vec a, Vec b, Vec c, bool useBrace, Frame& out) {
    const double span = (a-b).length();
    if (!(span > 8.5 && span < 13)) return false;
    const Vec f = (a-b) * (1/span);
    const Vec normal = f.cross(b-c);
    const double length = normal.length();
    if (!(length > (useBrace ? 2.5 : 3))) return false;
    Vec up = normal * (1/length);
    // The nearer support sits a little above the plane through the other three.
    if (useBrace) up = (up*3.115 - up.cross(f)*.281) * (1/std::sqrt(3.115*3.115+.281*.281));
    const double scale = span / 14.95;
    out = {b + f*(scale*6.75), up.cross(f), up, f, scale, 0, 0};
    return true;
}

struct Candidate {
    Region nose, drive, pod, brace, post, envelope;
    Region spine, chin, crown;
    unsigned batches = 0;
    uint32_t palette = 0;
    double backgroundQ = 0;
    double foregroundQ = 0;

    // Only buffer depth extrema for work kept on the real render target.
    // Check both limits again when the full envelope is available.
    bool separated(double q, bool foreground) {
        if (!(q > 0 && std::isfinite(q)) || !envelope.points) return false;
        if (foreground) {
            if (q <= envelope.q1) return false;
            if (!foregroundQ || q < foregroundQ) foregroundQ = q;
        } else {
            if (q >= envelope.q0) return false;
            if (q > backgroundQ) backgroundQ = q;
        }
        return true;
    }

    Region* region(uint64_t tag) {
        switch (tag) {
        case 0x7e477c88ce53bda3ULL: return &nose;
        case 0xb7777635340881c3ULL: return &drive;
        case 0xeb6837404713fdaaULL: return &pod;
        case 0xff0bd792818904d0ULL: return &brace;
        case 0x567074d460099229ULL: return &post;
        case 0x5e8d0d20f063ceadULL: return &spine;
        case 0x98526882b910e360ULL: return &chin;
        case 0x78fc2876d4907f3bULL: return &crown;
        default: return nullptr;
        }
    }

    bool fit(Frame& out) const {
        if (batches < 18 || batches > 32 || nose.batches != 1 || pod.batches > 1 ||
            drive.batches > 2 || brace.batches > 1 || post.batches > 1 ||
            !nose.complete() || drive.invalid || pod.invalid || brace.invalid || post.invalid ||
            envelope.invalid || envelope.points < 750 || envelope.points > 2200) return false;
        const bool noDrive = !drive.batches;
        const bool noPod = !pod.batches || pod.edge;
        if ((noDrive && noPod) || (noDrive ? drive.points != 0 : !drive.complete()) ||
            (noPod ? (!pod.batches && pod.points) || (pod.edge && !envelope.edge) : !pod.complete()))
            return false;
        const bool supported = brace.batches == 1 && post.batches == 1 &&
                               brace.complete() && post.complete();
        if ((noPod || noDrive || envelope.edge) && !supported) return false;
        const Vec a = nose.estimate(), c = noPod ? brace.estimate() : pod.estimate();
        Vec b = noDrive ? post.estimate() : drive.estimate();
        Frame pose = {};
        if (noDrive) {
            // Iteratively remove the small support offset in the new basis.
            for (int i = 0; i < 3; ++i) {
                if (!orient(a,b,c,false,pose)) return false;
                b = post.estimate() - pose.across*.032 + pose.up*.151 - pose.forward*1.701;
            }
        }
        if (!orient(a,b,c,noPod,pose)) return false;
        const double errors[] = {(a-b).length()/11.32 - 1,
                                 (b-c).length()/(noPod ? 8.056 : 10.17) - 1,
                                 (a-c).length()/(noPod ? 4.996 : 7.31) - 1};
        for (double e : errors) {
            if (!(std::fabs(e) < .065)) return false;
            if (std::fabs(e) > pose.error) pose.error = std::fabs(e);
        }
        // A second distant object must never disappear along with these surfaces.
        const double d = -pose.origin.z;
        if (noDrive) pose.support |= WithoutDrive;
        if (noPod) pose.support |= WithoutPod;
        if (d <= 16) pose.support |= Close;
        if (envelope.edge) pose.support |= Edge;
        if (pose.support) {
            if (!supported || (envelope.edge && d > 40)) return false;
            const Vec left = b - pose.across*3.115 + pose.up*.281 + pose.forward*7.423;
            const Vec aft = b + pose.across*.032 - pose.up*.151 + pose.forward*1.701;
            if (!((brace.estimate()-left).length() <= .40 && (post.estimate()-aft).length() <= .50))
                return false;
        }
        // F2 can settle just inside the general camera cutoff. Require a
        // centered view looking forward over the engines with both measured
        // supports, a visible nose, and a complete rear assembly.
        if (d<=13) {
            if (!(d>11.5 && supported && !noDrive && pose.forward.z<-.94 &&
                  std::fabs(pose.origin.x)<.46 && std::fabs(pose.origin.y)<.48 &&
                  pose.up.y>.90 && pose.error<.045 && batches>=25 &&
                  envelope.points>=950 && envelope.x0<95 && envelope.x1>545 &&
                  envelope.q1<1./5.5 && envelope.q0>1./28 &&
                  drive.estimate().z<-6 && drive.estimate().z>-8.7)) return false;
            // In the settled F2 view only the near face of the brace is
            // visible. Its perspective center has a measured 9.2 degree
            // offset. Correct in the ship's basis so banking still follows
            // the current draw. Do not force a level horizon in another view.
            if (noPod && std::fabs(pose.forward.x)<.032 &&
                std::fabs(pose.forward.y-.216)<.035) {
                constexpr double slope=.1614;
                pose.up=(pose.up+pose.across*slope)*(1/std::sqrt(1+slope*slope));
                pose.across=pose.up.cross(pose.forward);
            }
            pose.support|=Chase;
        }
        // Longest complete-view extremum in the calibration sample was 13.60 units.
        if (!(1/envelope.q0 < d + 15 && 1/envelope.q1 > d - 15 &&
              1/envelope.q1 > 3)) return false;
        if (backgroundQ >= envelope.q0 || backgroundQ * (d + 12) >= 1.0) return false;
        if (foregroundQ && foregroundQ <= envelope.q1) return false;
        const double x = centerX + pose.origin.x*focal/d, y = centerY - pose.origin.y*focal/d;
        const double offAxis = std::fmax(std::fabs(pose.origin.x), std::fabs(pose.origin.y))/d;
        const double radius = 15*focal*(d > 16 ? 1/(d-15) : envelope.q1*(1+offAxis));
        if (!(envelope.x0 > x-radius && envelope.x1 < x+radius &&
              envelope.y0 > y-radius && envelope.y1 < y+radius)) return false;
        out = pose;
        return true;
    }

    bool inset(Frame& out) const {
        // The Personnel File draws a rotating, double-scale preview. Its pose is
        // solved in the normal camera convention after checking the observed panel.
        if (palette != 0x4d118319 || batches < 26 || envelope.points < 1020 ||
            envelope.points > 1500 || backgroundQ || foregroundQ || envelope.edge ||
            !(envelope.x0 >= 285 && envelope.x1 <= 605 && envelope.y0 >= 320 &&
              envelope.y1 <= 365 && envelope.q0 > 1.0/155 && envelope.q1 < 1.0/95))
            return false;
        Candidate c = *this;
        c.nose = nose.local(personnel);
        c.drive = drive.local(personnel);
        c.pod = pod.local(personnel);
        c.post = post.local(personnel);
        c.brace = brace.local(personnel);
        c.envelope = envelope.local(personnel);
        Frame p{};
        if (!c.fit(p)) return false;
        const double z = -p.origin.z;
        if (!(z >= 60 && z <= 65 && std::fabs(p.origin.x) <= 1.8 && std::fabs(p.origin.y) < .5))
            return false;
        p.view = personnel;
        out = p;
        return true;
    }
};
} // namespace registration
