// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "plates.h"
#include "registration.h"

namespace orion {
constexpr unsigned windows=0x52ce5c3b;
enum Gap : unsigned { None=0, Relay=1, Streak=2, Grain=4 };

// Only between the measured aft assembly and the late nose. The Windows
// palette also occurs in the cockpit and on the shared engine alone.
inline bool prefix(const registration::Candidate& c,unsigned source) {
    return source==windows && c.palette==0x4d118319 && c.batches>=18 && c.batches<=27 &&
        !c.envelope.invalid && c.envelope.q0>=1./84 && !c.nose.batches &&
        c.post.complete() && c.drive.complete();
}

inline Gap identify(const materials::Key& k,long n,bool blend,bool write) {
    if (n<1 || n>8) return None;
    if (!blend && write && k.format==5 && (k.palette==0xf43f6dde || k.palette==0x1b961449) && k.width==16 &&
        ((k.tag==0x980fb6d3514b59beULL && k.height==8) ||
         (k.tag==0xd83d683bde53aca3ULL && k.height==4))) return Relay;
    if (blend && !write && k.format==5 && (k.palette==0x85d20256 || k.palette==0xac0bebf8) && k.width==8 &&
        k.height==32 && k.tag==0x2ea1c6c1a6015fe8ULL) return Streak;
    if (blend && write && n<=3 && k.format==11 && !k.palette && k.width==16 &&
        k.height==16 && k.tag==0xcd59fa684440955bULL) return Grain;
    return None;
}

// Commit just the limiting depth, after validating the entire batch.
// Candidate::solve checks it again against the completed hull.
inline bool separate(registration::Candidate& c,Gap gap,const registration::Region& r) {
    if (!r.points || r.invalid) return false;
    if (gap==Relay) return r.q1<1./1000 && c.separated(r.q1,false);
    return (gap==Streak || gap==Grain) && c.separated(r.q0,true);
}

struct Trace {
    static constexpr unsigned limit=512;
    unsigned records=0, last=0, state=0;
    uint64_t tag=0;
    bool take(unsigned frame,uint64_t trigger,unsigned flags) {
        if (records>=limit || (records && trigger==tag && flags==state && frame-last<120))
            return false;
        ++records;
        last=frame;
        tag=trigger;
        state=flags;
        return true;
    }
};
}
