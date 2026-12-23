// SPDX-License-Identifier: LGPL-2.1-or-later
// Split opaque Orion submissions only where the live depth intervals are
// disjoint. Never infer a ship identity from the shared palette.
#pragma once
#include "registration.h"
#include "plates.h"

namespace formation {
enum Decision { Ordinary, Foreground, Distant, Ambiguous };

inline bool lowerDetail(const materials::Key& k) {
    if (k.format!=5 || k.palette!=0x4d118319) return false;
    return (k.tag==0x99c6b828b58928d1ULL && k.width==16 && k.height==16) ||
           (k.tag==0xb0cd45c21c6a2594ULL && k.width==64 && k.height==64) ||
           (k.tag==0xb7b24e379d25879dULL && k.width==32 && k.height==64);
}

struct Traffic {
    unsigned distant=0;
    double nearest=0;
    bool possible(const materials::Key& k) const {
        return k.format==5 && k.palette==0x4d118319 && (distant || lowerDetail(k));
    }

    // The closest ship in a mixed target view occupied 33..52 camera
    // units. An observed second hull occupied 165..182. Decline everything
    // between the two bands, including a batch spanning both depths.
    static constexpr double front=1./84, rear=1./110;

    Decision route(const materials::Key& k, bool mapped, const registration::Region& span,
                   const registration::Candidate& selected) {
        if (!possible(k)) return Ordinary;
        const bool low=lowerDetail(k);
        if ((!mapped && !low) || span.invalid || span.batches!=1 || span.points<3 ||
            !(span.q0>.0001 && span.q0<=span.q1 && span.q1<1) ||
            (selected.batches && (selected.palette!=k.palette || selected.envelope.invalid ||
                                  selected.envelope.q0<front))) return Ambiguous;
        if (span.q1<=rear) {
            ++distant;
            if (span.q1>nearest) nearest=span.q1;
            return Distant;
        }
        if (!low && mapped && span.q0>=front) return Foreground;
        return Ambiguous;
    }

    bool separate(const registration::Candidate& c) const {
        return !distant || (c.batches && c.palette==0x4d118319 && !c.envelope.invalid &&
                c.envelope.q0>=front && nearest>0 && nearest<=rear);
    }
};
} // namespace formation
