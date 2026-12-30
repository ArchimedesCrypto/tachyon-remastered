// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "instruments.h"

namespace instruments {
enum HullIcon { Orion, Poseidon, Pegasus, Phoenix, Archangel, Cutlass, Battleaxe, Mace, Claymore, Warhammer, Mako };
struct Profile {
    uint64_t tag;
    HullIcon icon;
    Rect hull;
};
constexpr Profile profiles[] = {
    {0xab5fbcbbfff3ed7aULL,Orion,{438,412,56,33}},
    {0x8eddb1df8fd61258ULL,Poseidon,{438,412,56,33}},
    {0xac3b91295697fd65ULL,Pegasus,{438,412,56,33}},
    {0xc57ffae9de3ec4d2ULL,Phoenix,{438,412,56,33}},
    {0x7ceab484e0815ba6ULL,Archangel,{438,412,56,33}},
    {0x6430d5b469251c6dULL,Cutlass,{540,383,62,39}},
    {0x2760d7a8ff9fdc97ULL,Battleaxe,{547,381,62,39}},
    {0x75066096b5b544d8ULL,Mace,{542,381,67,39}},
    {0xe4ff8735aed68021ULL,Claymore,{544,383,65,43}},
    {0x7b8cb8095f40b11dULL,Warhammer,{546,383,66,43}}
};
inline const Profile* profile(const materials::Key& k) {
    if (k.format!=2 || k.palette || k.width!=k.height) return nullptr;
    for (const auto& p:profiles)
        if (k.tag==p.tag && k.width==(p.icon>=Cutlass ? 256u : 128u)) return &p;
    return nullptr;
}

namespace bora {
constexpr uint64_t left=0x8beeabe75159148dULL, right=0x1222b38cb71be414ULL,
                   wipe=0x5aa125dac6838b02ULL;
inline bool supported(const materials::Key& k) {
    return k.format==2 && !k.palette && k.width==256 && k.height==256 &&
           (k.tag==left || k.tag==right || k.tag==wipe || profile(k));
}

inline bool orange(Paint c) { return c.same(170./512,95./512,0); }
inline bool bar(Rect b) {
    if (b.left==436 && b.top>=376 && b.top<=424 && (b.top-376)%16==0)
        return b.height==7 && b.width<=75;
    if (b.left==239 || b.left==381) return b.top==376 && b.width==19 && b.height<=96;
    if (b.left==138) return (b.top==400 || b.top==425) && b.height==3 && b.width<=82;
    if (b.left==48) return (b.top==453 || b.top==463) && b.height==5 && b.width<=47;
    return b.left==495 && b.top==460 && b.height==9 && b.width<=115;
}

inline Gauge identify(const materials::Key& k,Panel* p,long n,Offset& offset,bool active) {
    if (!supported(k) || !p || n<1 || n>14) return Skip;
    if (!active) {
        if (k.tag==wipe && n==1 && black(p,1) && p->box.height>=42 &&
            offset.registerRadar(HudRegistration::Bora,p->box,{258,376,125,83})) return Backing;
        // The meter batch shares the wipe sheet. Validate every bar
        // before accepting it in a frame without a radar draw.
        if (!hud().current(HudRegistration::Bora)) {
            hud().reject("Bora missing radar");
            return Skip;
        }
        Offset held{hud().x,hud().y};
        const Gauge g=identify(k,p,n,held,true);
        if (g) offset=held;
        else hud().reject("Bora secondary geometry");
        return g;
    }
    for (long i=0;i<n;++i) p[i].box=offset.local(p[i].box);
    if (k.tag==left && n==1) {
        offset.restore(p->box,{4,337,256,137});
        offset.restore(p->box,{449,456,171,17});
    }
    if (k.tag==right && n==1) offset.restore(p->box,{260,335,256,139});
    if (k.tag==right && n==14) {
        offset.restore(p[13].box,{5,360,100,83});
        offset.restore(p[6].box,{495,460,115,9});
        for (int i=11;i<=12;++i) offset.restore(p[i].box,{i==11 ? 381 : 239,376,19,96});
    }
    if (const auto* ship=profile(k)) {
        if (n==3) offset.restore(p[2].box,{541,386,84,51});
        const auto& b=ship->hull;
        if (n==3 && p->box.at(b.left,b.top,b.width,b.height) &&
            p[1].box.at(529,371,79,42) && p[2].box.at(541,386,84,51)) return Shields;
    }
    if (k.tag==left && n==1 && orange(p->signal)) {
        if (p->box.at(4,337,256,137)) return Port;
        if (p->box.at(449,456,171,17)) return Rims;
        if (p->box.at(297,221,45,38)) return Sight;
    }
    if (k.tag==right && n==1 && orange(p->signal) && p->box.at(260,335,256,139)) return Starboard;
    if (k.tag==right && n==14 && black(p,n)) {
        for (int i=0;i<4;++i) if (!p[i].box.at(436,376+16*i,75,7)) return Skip;
        if (p[4].box.at(138,400,82,3) && p[5].box.at(138,425,82,3) &&
            p[6].box.at(495,460,115,9) && p[7].box.at(267,336,105,13) &&
            p[8].box.at(166,344,105,13) && p[9].box.at(368,344,105,13) &&
            p[10].box.at(267,352,105,13) && p[11].box.at(381,376,19,96) &&
            p[12].box.at(239,376,19,96) && p[13].box.at(5,360,100,83)) return Fields;
    }
    if (k.tag==wipe && n<=11) {
        for (long i=0;i<n;++i) if (!bar(p[i].box)) return Skip;
        return Meters;
    }
    return Skip;
}
}
}
