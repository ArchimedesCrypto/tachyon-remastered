// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "instruments.h"

namespace deck {
using instruments::Rect;
enum Region : unsigned {
    Wall1, Wall2, Wall3, Wall4, Wall5, Wall6, Hangar, Transit, File, Options, News, Chart, Board,
    Signal, Scope, Station, Fuel, Link, Lamp, Count
};
struct RegionKey {
    Rect rect;
    unsigned width, height, phases;
    uint64_t tag[8];

    int resolve(const materials::Key& key, const Rect& b) const {
        if (key.format!=11 || key.palette || key.width!=width || key.height!=height ||
            !b.at(rect.left,rect.top,rect.width,rect.height)) return -1;
        for (unsigned i=0;i<phases;++i) if (tag[i]==key.tag) return int(i);
        return -1;
    }
};

// Keys are material identifiers and hit regions. All visible artwork is independent.
// Each control has idle and focused states. The monitor entries follow the phase
// order observed across several cycles, including pauses at phase zero.
constexpr RegionKey alpha[] = {
    // Wall1
    {{0,0,256,256},256,256,1,{0xeb30d65a171bd455ULL}},
    // Wall2
    {{256,0,256,256},256,256,1,{0xd4ff81318146dbb3ULL}},
    // Wall3
    {{512,0,128,256},128,256,1,{0xe7376928ecb61dcaULL}},
    // Wall4
    {{0,256,256,224},256,256,1,{0x264a782bb55c2149ULL}},
    // Wall5
    {{256,256,256,224},256,256,1,{0x936500b4d18e7697ULL}},
    // Wall6
    {{512,256,128,224},128,256,1,{0xc2c585e9bbdcdd34ULL}},
    // Hangar
    {{411,188,163,97},256,128,2,{0x7513119c0b822f9eULL,0xa580a46faf670c96ULL}},
    // Transit
    {{61,174,145,120},256,128,2,{0xa0ae7210c602537aULL,0xe9d3c7bc74d77df3ULL}},
    // File
    {{555,327,85,86},128,128,2,{0xddaa116392a1f2caULL,0xe4f3b6a1f3cf8696ULL}},
    // Options
    {{0,199,65,57},128,64,2,{0xa029ccc9e4373ac0ULL,0x8bfc63a3954b0cdaULL}},
    // News
    {{70,202,44,48},64,64,2,{0x13bdc72546d7f6edULL,0x9ca59c424f103ea7ULL}},
    // Chart
    {{223,153,142,128},256,128,2,{0x6ca8bdd6b7525e6dULL,0x36487f0fb94b1f9eULL}},
    // Board
    {{466,320,85,78},128,128,2,{0xc3b96710534abf1bULL,0x1d68708651333831ULL}},
    // Signal
    {{266,287,76,53},128,64,8,{0x1102330bd31a33c4ULL,0x99dd3c3aba73ad1aULL,0xdfe0471117dc3f92ULL,0x039f42c709ea1e40ULL,
      0x09becf3a8308e728ULL,0xc2622a51fb3b039aULL,0xd3a9baa44d39aef8ULL,0x7c024256b6e420b1ULL}},
    // Scope
    {{186,284,58,59},64,64,8,{0x36cdb5324b9c6a65ULL,0x72828bd59313907dULL,0x717bf461480a90beULL,0xb8499105605281caULL,
      0x569e60aef6780811ULL,0x3f1b44901c426e26ULL,0xb0fa37a7f5a8753eULL,0xde1246c7f826b90aULL}},
    // Station
    {{0,0,153,94},256,128,8,{0xbf3f1456144648f1ULL,0x6a30323d223b2b50ULL,0x55c6b6f7b0e9075fULL,0xe280ac982b66f716ULL,
      0x3e9272fb433c74d2ULL,0x9dee16ff9488a8c5ULL,0x56b1d476eb87d680ULL,0x67be53d48d25d598ULL}},
    // Fuel
    {{387,70,84,52},128,64,8,{0x0930bd97a943691aULL,0xbddd684cba7cc6a4ULL,0x6ffe06bd1206cfadULL,0xe005082cef61c6afULL,
      0x90bc5b907e38189cULL,0xa5726484020506d2ULL,0xb74a548abe295f99ULL,0xaaa3eda024ecf7d6ULL}},
    // Link
    {{554,32,86,74},128,128,8,{0xb7303b368e12ba91ULL,0x50d12452788bbafdULL,0xe19d1c02984b8587ULL,0xa20439be44c4063dULL,
      0xbae28e39044bc6dfULL,0x3901c50a62bf2aadULL,0x2c78fd27ebce94e8ULL,0xd791108b339fef69ULL}},
    // Lamp
    {{484,43,63,25},64,32,1,{0x6e5fdd4f8b4e2d60ULL}},
};
static_assert(sizeof(alpha)/sizeof(*alpha)==Count,"missing Alpha region");

struct Frame {
    unsigned next=0, seen=0;
    bool active=false;

    // Leave five original tiles visible until the identity of the sixth is confirmed.
    // A different sheet, wrong order or incomplete frame cannot enable any of the overlays.
    bool background(const materials::Key& key, const Rect& box) {
        if (active) return false;
        if (alpha[Wall1].resolve(key,box)==0) next=1;
        else if (next && next<=Wall6 && alpha[next].resolve(key,box)==0) ++next;
        else next=0;
        return next==Hangar;
    }

    Region identify(const materials::Key& key, const Rect& box, int& phase) {
        if (!active) return Count;
        for (unsigned i=Hangar;i<Count;++i) {
            if (seen&(1u<<i)) continue;
            int p=alpha[i].resolve(key,box);
            if (p>=0) {
                phase=p;
                seen|=1u<<i;
                return Region(i);
            }
        }
        return Count;
    }

    bool complete() const {
        return active && seen==((1u<<Count)-(1u<<Hangar));
    }
};
} // namespace deck
