// SPDX-License-Identifier: LGPL-2.1-or-later
// Split opaque Orion submissions only where the live depth intervals are
// disjoint. Never infer a ship identity from the shared palette.
#pragma once
#include "registration.h"
#include "plates.h"

namespace formation {
enum Decision { Ordinary, Foreground, Distant, MoveAndKeep, MoveAndStage, Ambiguous };

inline bool lowerDetail(const materials::Key& k) {
    if (k.format!=5 || k.palette!=0x4d118319) return false;
    return (k.tag==0x99c6b828b58928d1ULL && k.width==16 && k.height==16) ||
           (k.tag==0xb0cd45c21c6a2594ULL && k.width==64 && k.height==64) ||
           (k.tag==0xb7b24e379d25879dULL && k.width==32 && k.height==64);
}

// A fast crossing may last less than a dozen frames. Sample the first
// burst in full, then limit synchronous readbacks during long pauses.
struct DepthTrial {
    unsigned pairs=0;
    bool sample() {
        const unsigned index=pairs++;
        return index<96 || index%12==0;
    }
    static int hidden(int before, int after) {
        return before>=0 && after>=0 && after<=before ? before-after : -1;
    }
};

struct Traffic {
    unsigned distant=0;
    double nearest=0;
    bool possible(const materials::Key& k) const {
        return k.format==5 && k.palette==0x4d118319;
    }

    // The closest ship in a mixed target view occupied 33..52 camera
    // units. An observed second hull occupied 165..182. Decline everything
    // between the two bands, including a batch spanning both depths.
    static constexpr double front=1./84, rear=1./110;

    // A distant engine glow may split the near hull. It can stay on the
    // normal target only when its full depth range is behind that hull.
    bool backlight(const materials::Key& k, long count, const registration::Region& span,
                   registration::Candidate& c) const {
        if (!distant || k.palette!=0x4d118319 || k.format!=5 || k.width!=64 || k.height!=64 ||
            (k.tag!=0x79babb1c74271c2eULL && k.tag!=0x8d91e5450354201cULL) ||
            count<2 || count>32 || span.batches!=1 || span.invalid ||
            span.points!=3*unsigned(count) || !(span.q0>.0001 && span.q0<=span.q1 && span.q1<=rear) ||
            !separate(c)) return false;
        return c.separated(span.q1,false);
    }

    // A frame may begin with either ship. Complete far submissions can
    // accumulate on the ordinary layer until a close submission arrives.
    // Move them together, preserving their original depth and visibility.
    // Never depend on the previous frame, including after an art switch.
    bool apart(const registration::Candidate& c) const {
        const auto& e=c.envelope;
        return c.batches && c.palette==0x4d118319 && !e.invalid && e.points>=3 &&
               e.q0>.0001 && e.q0<=e.q1 && e.q1<=rear;
    }

    void remember(unsigned n, double q) {
        distant+=n;
        if (q>nearest) nearest=q;
    }

    Decision route(const materials::Key& k, bool mapped, const registration::Region& span,
                   const registration::Candidate& c) {
        if (!possible(k)) return Ordinary;
        const bool low=lowerDetail(k);
        if ((!mapped && !low) || span.invalid || span.batches!=1 || span.points<3 ||
            !(span.q0>.0001 && span.q0<=span.q1 && span.q1<1) ||
            (c.batches && (c.palette!=k.palette || c.envelope.invalid))) return Ambiguous;
        const bool behind=span.q1<=rear, ahead=span.q0>=front;
        if (low && !behind) return Ambiguous;
        if (c.batches && c.envelope.q0<front) {
            if (distant) return Ambiguous;
            if (apart(c) && (low || ahead)) {
                remember(c.batches,c.envelope.q1);
                if (low) remember(1,span.q1);
                return low ? MoveAndKeep : MoveAndStage;
            }
            return low ? Ambiguous : Ordinary;
        }
        if (behind && (low || distant || c.batches)) {
            remember(1,span.q1);
            return Distant;
        }
        if (!distant) return Ordinary;
        return ahead && mapped ? Foreground : Ambiguous;
    }

    // A full second model needs its own landmark fit at the measured
    // camera depth. Do not borrow scale, direction or a missing surface
    // from the ship in front of it.
    bool solve(const registration::Candidate& c, const registration::Candidate& other,
               registration::Frame& pose) const {
        if (!distant || distant!=other.batches || !separate(c) || !apart(other) ||
            other.envelope.edge || other.envelope.q1!=nearest ||
            !other.nose.complete() || !other.drive.complete() || !other.pod.complete() ||
            !other.fit(pose)) return false;
        return pose.origin.z<=-110 && pose.origin.z>=-300 && pose.error<.05 &&
               other.envelope.q1<c.envelope.q0;
    }

    bool separate(const registration::Candidate& c) const {
        return !distant || (c.batches && c.palette==0x4d118319 && !c.envelope.invalid &&
                c.envelope.q0>=front && nearest>0 && nearest<=rear);
    }
};
} // namespace formation
