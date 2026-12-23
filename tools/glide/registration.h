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

struct Region {
    double x0 = 1e6, y0 = 1e6, q0 = 1e6;
    double x1 = -1e6, y1 = -1e6, q1 = -1e6;
    unsigned points = 0, batches = 0;
    bool invalid = false;

    void add(double x, double y, double q) {
        if (!(x > 1.125 && x < 638.875 && y > 1.125 && y < 478.875 &&
              q > 0.0001 && q < 1)) {
            invalid = true;
            return;
        }
        ++points;
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
        if (q < q0) q0 = q;
        if (q > q1) q1 = q;
    }

    bool complete() const {
        return !invalid && points >= 6 && x1-x0 > .1 && y1-y0 > .1 && q1 < 1.7*q0;
    }
    Vec estimate() const {
        const double depth = .5 * (1/q0 + 1/q1);
        return {(.5*(x0+x1) - centerX) * depth / focal,
                (centerY - .5*(y0+y1)) * depth / focal,
                -depth};
    }
};

struct Frame {
    Vec origin, across, up, forward;
    double scale, error;
    Vec world(double x, double y, double z) const {
        return origin + (across*x + up*y + forward*z) * scale;
    }
};

struct Candidate {
    Region nose, drive, pod, envelope;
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
        default: return nullptr;
        }
    }

    bool fit(Frame& out) const {
        if (batches < 18 || batches > 32 || nose.batches != 1 || pod.batches != 1 ||
            !drive.batches || drive.batches > 2 ||
            !nose.complete() || !drive.complete() || !pod.complete()) return false;
        if (envelope.invalid || envelope.points < 750 || envelope.points > 2200) return false;
        const Vec a = nose.estimate(), b = drive.estimate(), c = pod.estimate();
        const double span = (a-b).length();
        const double errors[] = {span/11.32 - 1, (b-c).length()/10.17 - 1,
                                 (a-c).length()/7.31 - 1};
        double error = 0;
        for (double e : errors) {
            if (!(std::fabs(e) < .065)) return false;
            if (std::fabs(e) > error) error = std::fabs(e);
        }
        const Vec forward = (a-b) * (1/span);
        const Vec normal = forward.cross(b-c);
        const double length = normal.length();
        if (!(length > 3)) return false;
        const Vec up = normal * (1/length);
        const Vec across = up.cross(forward);
        const double scale = span / 14.95;
        out = {b + forward*(scale*6.75), across, up, forward, scale, error};
        // A second distant object must never disappear along with these surfaces.
        const double d = -out.origin.z;
        // Longest complete-view extremum in the calibration sample was 13.60 units.
        if (!(d > 16 && 1/envelope.q0 < d + 15 && 1/envelope.q1 > d - 15)) return false;
        if (backgroundQ >= envelope.q0 || backgroundQ * (d + 12) >= 1.0) return false;
        if (foregroundQ && foregroundQ <= envelope.q1) return false;
        const double x = centerX + out.origin.x*focal/d, y = centerY - out.origin.y*focal/d;
        const double radius = 15*focal/(d-15);
        return envelope.x0 > x-radius && envelope.x1 < x+radius &&
               envelope.y0 > y-radius && envelope.y1 < y+radius;
    }
};
} // namespace registration
