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
// The seven controls are ordered from idle to focused. The monitors cycle
// through eight states, including variable pauses at phase zero.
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
    {{411,188,163,97},256,128,8,{0x7513119c0b822f9eULL,0xeeca1680cca91c0cULL,0x20f3be871a26d535ULL,0x8cdad36fb9d3a9eeULL,
      0xf6d5deb9b9775215ULL,0x78396507b9bca9b9ULL,0x77c482c428bea5d6ULL,0xa580a46faf670c96ULL}},
    // Transit
    {{61,174,145,120},256,128,8,{0xa0ae7210c602537aULL,0x367e448e5a1b9931ULL,0x1a38fee30c52ac85ULL,0x72635039d4db93f4ULL,
      0x222e25186a869422ULL,0xaf936e333ccfd817ULL,0x9c6feeff21014e6fULL,0xe9d3c7bc74d77df3ULL}},
    // File
    {{555,327,85,86},128,128,8,{0xddaa116392a1f2caULL,0x7990fbed45921d29ULL,0xf899d82cc4646f43ULL,0x2b88557a01a72f9eULL,
      0xe19c88b774219b96ULL,0x2fe82498f816bb1aULL,0xb198c2721365ec43ULL,0xe4f3b6a1f3cf8696ULL}},
    // Options
    {{0,199,65,57},128,64,8,{0xa029ccc9e4373ac0ULL,0x5ddbbc1c198c2133ULL,0x3e0b1295f37b0907ULL,0x23568bc45e7c1c3eULL,
      0xf59dbed4b63b0359ULL,0xb909c0e798045f04ULL,0xffcf00942155af8dULL,0x8bfc63a3954b0cdaULL}},
    // News
    {{70,202,44,48},64,64,8,{0x13bdc72546d7f6edULL,0x8c141a468fea1bd1ULL,0x2304c71a9af384f2ULL,0xb227a8a989c2b129ULL,
      0x2951730614fec4c8ULL,0x0951e93bb3ffd878ULL,0xa03c04a39b7bd6a2ULL,0x9ca59c424f103ea7ULL}},
    // Chart
    {{223,153,142,128},256,128,8,{0x6ca8bdd6b7525e6dULL,0x5162caf4d6d68d87ULL,0xe6c618a31540e547ULL,0x618d369fbe9a3485ULL,
      0xcc3352eb1fa40210ULL,0x56babd6d48e1a872ULL,0x749a2d17a2505dacULL,0x36487f0fb94b1f9eULL}},
    // Board
    {{466,320,85,78},128,128,8,{0xc3b96710534abf1bULL,0xb02d5ae67b00b92fULL,0x8b9500a31676a78bULL,0x38de9f5980c7de53ULL,
      0xef505149d1e411fcULL,0xe398ac10a89a7e27ULL,0x484f5109752f79efULL,0x1d68708651333831ULL}},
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

// Europa has its own wall sequence, mirrored menu and five shorter display loops.
constexpr RegionKey europa[] = {
    // Wall1
    {{0,0,256,256},256,256,1,{0xa2fd822480a593d9ULL}},
    // Wall2
    {{256,0,256,256},256,256,1,{0x1fde9324464dca33ULL}},
    // Wall3
    {{512,0,128,256},128,256,1,{0xccf9722aae3c0a8bULL}},
    // Wall4
    {{0,256,256,224},256,256,1,{0x57dfe0c7946fcd23ULL}},
    // Wall5
    {{256,256,256,224},256,256,1,{0x2fe3227d44afc05aULL}},
    // Wall6
    {{512,256,128,224},128,256,1,{0xc42aab36f9e832a9ULL}},
    // Hangar
    {{118,121,200,103},256,128,8,{0xd2b653c25e1b674dULL,0x6488cf0d7edc6ccfULL,0xaea353452c16feb7ULL,0x16d2a364fe9a3d87ULL,
      0xdee9e877d2af3000ULL,0x91c874543c93055cULL,0x423de86c36c3b0c8ULL,0x812c0aafed940c22ULL}},
    // Transit
    {{39,156,119,147},128,256,8,{0xd9aaed5b853a152fULL,0x5c2849da10658e9fULL,0xdf862297357190d5ULL,0x04e4b6b560659057ULL,
      0x79637f8c4351416bULL,0x1e738667fe7abaa8ULL,0xff5ef96a9598d198ULL,0x3b6a28cf22f31aacULL}},
    // File
    {{164,326,106,116},128,128,8,{0xc954f8082b4c611cULL,0x5cd365c9af31c810ULL,0xaea6b947488d0767ULL,0xad7b77493686a0cbULL,
      0x5a7d03517bf34891ULL,0x82bb692326235365ULL,0xd95ca18404f21e4dULL,0x90712084e04f37c3ULL}},
    // Options
    {{385,31,50,54},64,64,8,{0xf4d2c2d1cbead91cULL,0x88c362a6fb602aa0ULL,0x394bb8196bbfdd89ULL,0x085debeb93bc6d76ULL,
      0x87079308f7e70d4dULL,0x53cb496eba402fb7ULL,0x945644519a6370d8ULL,0xc2fee8a1ceafb2c7ULL}},
    // News
    {{262,19,60,63},64,64,8,{0x3ff5d7543e5fb656ULL,0xb640da39fbd9a564ULL,0xe7a8e28d92b35248ULL,0x03f35ad65e64711aULL,
      0xda7f2cbe0fea0bbdULL,0x9eab1f0a1931655bULL,0x87aa35672b597c65ULL,0x3c8415c33cf0bd89ULL}},
    // Chart
    {{222,209,96,72},128,128,8,{0x58145224923f53c3ULL,0xb4534a10c482f414ULL,0x36e1dfdd5eeba077ULL,0xdf5edfb3b855d2b8ULL,
      0x8c71e26b4bcd09b4ULL,0x18c543a9da86c51eULL,0xc9db8a1a4fd74442ULL,0x88400ff2094c39b7ULL}},
    // Board
    {{353,285,91,85},128,128,8,{0xdfc01679e1b077f5ULL,0x80e1f57dc977a723ULL,0xc6b6f2888e91dad1ULL,0xe79bf49d72743e46ULL,
      0x47332c0bafd939feULL,0x44dbe81edc3e2fe0ULL,0x4a166ac8d59a7ddcULL,0xa9352313b97f924dULL}},
    // Signal
    {{338,29,38,44},64,64,7,{0xb6ce6beb522ae0e9ULL,0x9e8825e79e42a85cULL,0x84c9d868f7053fc7ULL,0xc8f311f40dda0f0fULL,
      0xe5a94fefe2d976acULL,0xbf15bae63753a797ULL,0x399fcd25ec1aa97dULL}},
    // Scope
    {{370,161,30,44},32,64,7,{0xea7d76f446f19050ULL,0xf1045671b1671a83ULL,0x86744b99a54f067dULL,0x2825405217957a7dULL,
      0x796b4198dc018d0cULL,0x1f62e452b6f335fdULL,0xc98c2c3aace6f36eULL}},
    // Station
    {{541,149,27,39},32,64,7,{0xff8c9fc0b64cac64ULL,0x6b64ce1e4c5720fbULL,0xe631f6876e345b33ULL,0x01db224c8bf863a2ULL,
      0x2b9ca436c674dfa0ULL,0xda2dabb22701d37fULL,0x4f4c92684e6c5cebULL}},
    // Fuel
    {{347,201,34,42},64,64,3,{0x264bdd6b108dd032ULL,0x52f2c001d004db97ULL,0x9813f7d209dc7e6eULL}},
    // Link
    {{425,205,38,55},64,64,4,{0x3531f3c378729f63ULL,0xa87fef5be805a2e4ULL,0xd8e944516bfe89bbULL,0xe761ad62a5299005ULL}},
};
static_assert(sizeof(europa)/sizeof(*europa)==Lamp,"missing Europa region");

struct Frame {
    unsigned next=0, seen=0;
    bool active=false, sol=false;

    const RegionKey* table() const { return sol ? europa : alpha; }
    Region end() const { return sol ? Lamp : Count; }
    // Both directories have the same seven rows and 159 units of type.
    // Shift only the validation bounds. The glyphs draw at game coordinates.
    instruments::Offset directory() const {
        return sol ? instruments::Offset{461,-300} : instruments::Offset{};
    }

    // Leave five original tiles visible until the identity of the sixth is confirmed.
    // A different sheet, wrong order or incomplete frame cannot enable any of the overlays.
    bool background(const materials::Key& key, const Rect& box) {
        if (active) return false;
        if (alpha[Wall1].resolve(key,box)==0) { sol=false; next=1; }
        else if (europa[Wall1].resolve(key,box)==0) { sol=true; next=1; }
        else if (next && next<=Wall6 && table()[next].resolve(key,box)==0) ++next;
        else next=0;
        return next==Hangar;
    }

    Region identify(const materials::Key& key, const Rect& box, int& phase) {
        if (!active) return Count;
        for (unsigned i=Hangar;i<end();++i) {
            if (seen&(1u<<i)) continue;
            int p=table()[i].resolve(key,box);
            if (p>=0) {
                phase=p;
                seen|=1u<<i;
                return Region(i);
            }
        }
        return Count;
    }

    bool complete() const {
        return active && seen==((1u<<end())-(1u<<Hangar));
    }
};
} // namespace deck
