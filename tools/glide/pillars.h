// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include <initializer_list>
#include "canopy.h"

namespace canopy {
// P8 cockpit materials can be remapped by the sector palette. Register
// two widely separated vertices on the forward frame, then require its
// matching glazing before discarding any staged geometry.
struct Pair {
    double left, top, right, bottom;
};
struct Pillar {
    const char* path;
    const char* wide;  // Same ship at 3840 by 2160. The file is optional.
    unsigned w,h;
    Pair frame;
    unsigned gw,gh;
    Pair glass;
    // Dimensions of additional glass draws, in submission order.
    unsigned extra[2][2];

    bool bora=false;
    bool frameAboveGlass() const {
        return frame.top+frame.bottom < glass.top+glass.bottom;
    }
    bool nextPane(unsigned index,unsigned width,unsigned height) const {
        return index<2 && extra[index][0] && extra[index][0]==width && extra[index][1]==height;
    }
};
// Project the cockpit PAK vertices from exterior camera 0 at 50 degrees
// horizontal FOV, centered at (319.5,239.5). Use the embedded translucent
// materials, including MHCPIT's lower pane in the first mesh.
constexpr Pillar pillars[] = {
    {"LabPhoenixCabin.pack","LabPhoenixCabinWide.pack",64,64,{48.3,43.8,572.7,47.3},256,256,{167.2,468.8,463.8,469.3},{}},
    {"LabMaceCabin.pack","LabMaceCabinWide.pack",128,64,{113.6,367.7,532,367.7},64,128,{125.1,30.8,514.7,30.2},{{128,128}},true},
    {"LabWarhammerCabin.pack","LabWarhammerCabinWide.pack",32,32,{40.3,29.7,612,24.9},128,128,{170.1,369.1,475.4,368.9},{{128,64}},true},
    {"LabPoseidonCabin.pack","LabPoseidonCabinWide.pack",64,64,{232.8,45.1,423,45.1},256,256,{70.4,113.8,574.6,127.5},{}},
    {"LabPegasusCabin.pack","LabPegasusCabinWide.pack",128,128,{143.8,434.5,505,434.5},256,256,{41.3,106.5,609.9,106.5},{}},
    {"LabArchangelCabin.pack","LabArchangelCabinWide.pack",128,128,{20.2,156.3,626.7,213.5},256,256,{24.4,81.7,604.7,81.1},{{64,128}}},
    {"LabCutlassCabin.pack","LabCutlassCabinWide.pack",128,32,{193.4,405.8,447.5,405.8},128,128,{44.5,60.8,610.8,62.2},{{64,128},{64,64}},true},
    {"LabBattleaxeCabin.pack","LabBattleaxeCabinWide.pack",128,64,{192.6,425.5,447.6,425.5},128,128,{139,379.9,504.3,379.9},{{128,128},{128,32}},true},
    {"LabClaymoreCabin.pack","LabClaymoreCabinWide.pack",32,32,{12.9,397.2,622.8,113.6},64,128,{87.6,93.7,573.3,93.7},{{128,64}},true},
};
constexpr unsigned pillarCount=sizeof(pillars)/sizeof(*pillars);

// FNV-1a of the unmodified P8 mip. Ship indices 0/1 are Orion/Mako,
// followed by pillars[] in pack order. Shared entries are intentional.
enum Surface { Frame, Trim, Glazing, Pane };
struct CockpitMaterial {
    unsigned ship;
    uint64_t tag;
    unsigned w,h;
    Surface role;
    Pair anchors[2];
    uint64_t remaps[3]; // reserved palette slots 216, 218 or 234
    bool matches(const materials::Key& k,bool blend) const {
        return k.format==5 && k.tag && w==k.width &&
               (tag==k.tag || remaps[0]==k.tag || remaps[1]==k.tag || remaps[2]==k.tag) && h==k.height &&
               blend==(role==Glazing || role==Pane);
    }
};
constexpr CockpitMaterial inventory[] = {
    // ORN_VC.PAK
    {0,0x9e8ac1fefffd030bULL,64,64,Frame,{}}, // OCPTRIM
    {0,0xa4367f3576854516ULL,128,32,Trim,{},{0xc2bc939a6335788fULL}}, // OSPAN01
    {0,0x09c693774d79d9d9ULL,128,64,Trim,{},{0x3b7b330e3c967833ULL}}, // CORN61
    {0,0x41d64f008f9be6c4ULL,64,64,Trim,{},{0xbeb82d9bc38fdf88ULL}}, // OCPTRIM2
    {0,0x1bcf39b6f4399943ULL,256,128,Glazing,{},{0xd74377f194bdcc74ULL}}, // CORN65
    // WASPCPIT.PAK
    {1,0x7a274029181759d9ULL,64,64,Frame,{},{0x5cd73a6e81131feeULL,0xcec4763246bcaa48ULL}}, // OCPWALL
    {1,0x1e27f185a142e0c0ULL,32,32,Trim,{},{0x27630ea646c2e55cULL,0x2b0c454ac7f94cc0ULL}}, // OPODTOPH
    {1,0x603610d7db382b87ULL,64,128,Trim,{},{0xbd4178af573bf0fbULL,0xdaf67c3e8b2fd003ULL}}, // OCPITPAN
    {1,0x89d3b9aa64951a51ULL,64,32,Trim,{},{0x428964c75ce9e7caULL,0x8cea21bca59a7b12ULL}}, // OCPEDGE
    {1,0xb812df04b351e2c7ULL,64,64,Trim,{},{0x59441b912c960657ULL,0x5e7cb380f57bad81ULL,0xc6fd54dec6ffb899ULL}}, // OBSEMTLH
    {1,0xc6e6683b63ddb32eULL,64,64,Glazing,{},{0xee84a318a20132f1ULL}}, // OCPGLAS
    {1,0x37da304ce35ed488ULL,32,128,Pane,{},{0x2eedb1f8a5b58433ULL,0xc1deaccce16adf77ULL}}, // OTOPGLAS
    // PHOXCPIT.PAK
    {2,0x9e8ac1fefffd030bULL,64,64,Frame,{{48.3,43.8,572.7,47.3},{131.4,7.8,489.8,10.6}}}, // OCPTRIM
    {2,0x41d64f008f9be6c4ULL,64,64,Trim,{{175.2,467.6,455.2,468.5},{258.8,478.9,367.1,478.9}},{0xbeb82d9bc38fdf88ULL}}, // OCPTRIM2
    {2,0xa1cd62c9532e7f29ULL,64,64,Trim,{{258.8,478.9,367.1,478.9},{261.8,452.7,364.7,452.7}},{0x1ed2506eb2481378ULL}}, // OCPTRIM3
    {2,0x2b9c227dabb71c27ULL,128,32,Trim,{{258.8,478.9,367.1,478.9}},{0xba6aa662983f5bd6ULL}}, // OSPAN01
    {2,0x7da57975a534ff4dULL,64,32,Trim,{}}, // OCWAL01
    {2,0x523e95144789cc61ULL,64,64,Trim,{{48.3,43.8,572.7,47.3},{54.5,18.2,566.9,21.4}}}, // OCPTRIM4
    {2,0xe222dd448b8ba169ULL,256,256,Glazing,{{54.5,18.2,566.9,21.4},{104.3,106.3,517.7,109.3}},{0x1fa168a40994936aULL}}, // OCPGLAS
    // MACECPIT.PAK
    {3,0xe452f2f5be143d0dULL,128,64,Frame,{{113.6,367.7,532.0,367.7},{165.9,418.1,479.7,418.1}},{0x30d2ca25ba888f6eULL,0xb427b2fe10d0bafdULL}}, // ITOPFNTH
    {3,0xf2ebe91923ae8081ULL,32,32,Trim,{{1.0,18.7,639.9,20.1},{37.0,44.7,605.1,47.5}},{0x6396ea5b8f7af33dULL}}, // ICPITMTL
    {3,0x69a0449d52bb5242ULL,8,8,Trim,{{26.1,376.1,618.6,376.1},{69.2,452.8,574.7,452.8}},{0x99a67ae4b293d56dULL}}, // IYELOL
    {3,0xf3deb8144d50ae96ULL,64,128,Trim,{{165.9,418.1,479.7,418.1},{182.8,456.7,460.6,454.7}},{0x5c73a5e7610b796bULL,0x8ee2d28975a7d938ULL}}, // IRUTRH
    {3,0x889de92123dd4d41ULL,128,128,Trim,{{253.9,418.8,386.2,418.8},{266.1,465.6,374.2,465.6}},{0x166d4b99a4a1fd54ULL,0x73841f870bcb1175ULL,0x9674bc151658a4ccULL}}, // ICONBTMH
    {3,0x0ae0f3039935605dULL,64,32,Trim,{{43.2,45.1,599.1,45.1},{245.6,405.0,396.9,405.2}},{0x18df4b2a5b92bc41ULL,0x5d364088dc6e1d01ULL}}, // IRALGRVH
    {3,0x110336e9c553a43fULL,128,64,Trim,{{253.9,418.8,386.2,418.8},{274.3,361.2,365.8,360.6}},{0x7c3eab12843f1434ULL,0xff10e15b1b56d2dfULL}}, // ICONTOPH
    {3,0xc7cd43bd5d41ed01ULL,128,32,Trim,{{253.9,418.8,386.2,418.8},{266.1,465.6,374.2,465.6}},{0x0f5620a0b94f80acULL}}, // ISIDPANH
    {3,0x9427e82a6ed75ff7ULL,128,64,Trim,{{266.1,465.6,374.2,465.6}},{0x86b58331adb7e9fdULL}}, // ICPFLRH
    {3,0x04913cfaccd559a4ULL,64,32,Trim,{{83.9,19.5,556.1,18.8}},{0x0befa17fe92c3cfaULL,0x41afe24f57f9dacaULL}}, // IRALBAKH
    {3,0xa37a64556d58be39ULL,128,64,Trim,{{9.9,23.9,630.6,25.5}},{0x7fb4a3d5d1dbda35ULL}}, // IRERPANH
    {3,0x7cf4e994fd7d73f9ULL,64,128,Glazing,{{88.1,6.0,551.9,5.4},{125.1,30.8,514.7,30.2}},{0x8becbd810786e9fdULL}}, // IGLASFNT
    {3,0x5563f3e268287034ULL,128,128,Pane,{},{0xf5c9733e9b208c16ULL}}, // IGLASSID
    // WHCPIT.PAK
    {4,0xc97f267235ecb797ULL,32,32,Frame,{{40.3,29.7,612.1,24.9},{101.8,397.9,542.1,397.2}},{0x65728adb62b42193ULL}}, // ICPML01
    {4,0xb46784e5e45d6c9cULL,64,64,Trim,{},{0x2116b67ff722ece8ULL}}, // ICWAL01
    {4,0x250594b64c5f15f1ULL,64,64,Trim,{{91.6,430.6,552.3,430.0},{145.5,410.6,497.8,410.3}}}, // OCPONGH
    {4,0xe95c1f11fb3a4083ULL,64,32,Trim,{{40.3,29.7,612.1,24.9},{49.6,21.2,602.4,16.6}},{0x0731c6fb285800fcULL,0xe91330140d40c5b2ULL}}, // IRALGRVH
    {4,0x12d46ad676e3d33bULL,128,32,Trim,{{91.6,430.7,552.3,430.0}},{0x5cfa55a046725043ULL,0x963cbdfa7320c9d5ULL}}, // OSIDPANH
    {4,0x627d9b2f41f87edeULL,128,64,Trim,{{91.6,430.7,552.3,430.0},{163.3,407.9,479.3,407.9}},{0x255baa0d1e6ecdc4ULL,0x990ad0bcb84388b2ULL}}, // OFNTPANH
    {4,0xbddf82711adeb586ULL,32,128,Trim,{{101.8,397.9,542.1,397.2},{145.5,410.6,497.8,410.3}},{0xbfbbae29949b3957ULL}}, // OFNTRALH
    {4,0x4622e186088bd1c4ULL,128,128,Pane,{},{0x082b31ddbf2ae684ULL}}, // OGLSTOPH
    {4,0x5da203c03c11b14fULL,128,128,Glazing,{{49.6,21.2,604.5,22.9},{85.9,57.5,565.1,60.2}},{0x567d07da54745ca2ULL}}, // IREFFRNT
    {4,0xf745a6d949ef5604ULL,128,64,Pane,{},{0xdfd80b4a619fdc31ULL}}, // IREFSIDE
    // CLAW_VC.PAK
    {5,0x9e8ac1fefffd030bULL,64,64,Frame,{{3.5,16.8,519.3,8.9},{136.4,8.9,423.0,45.1}}}, // DCLAWVC2
    {5,0xa2573e4c3397d05cULL,64,64,Trim,{{242.6,396.3,404.3,402.7},{255.3,385.9,391.7,385.9}}}, // DCLAWVC3
    {5,0x82fc739c0ef1ea00ULL,64,128,Trim,{{242.7,402.7,404.3,402.7},{255.3,385.9,391.7,385.9}},{0x002ecc0045df8369ULL}}, // DCLAWVC1
    {5,0xbcec3ea41caa16fcULL,64,128,Pane,{},{0x62419c837885edacULL}}, // DCLAWVC5
    {5,0x8cf9a618b9a0b7a2ULL,256,256,Glazing,{{3.5,16.8,574.6,127.5},{70.4,113.8,528.3,101.8}},{0xa714c360c746bb0fULL}}, // DCLAWVC4
    // BL_CPIT.PAK
    {6,0xe5a7e934b481d250ULL,128,128,Frame,{{123.7,471.3,525.1,471.3},{143.8,434.5,505.0,434.5}},{0x9f2e6abb9bc8f703ULL}}, // KBLCOCK2
    {6,0x96e98eb46c082938ULL,128,128,Trim,{{122.5,464.3,526.0,464.3},{142.3,428.2,506.3,428.2}}}, // KBLCOCK4
    {6,0xe06c489f3e89bc7dULL,128,128,Trim,{{253.5,475.4,393.0,475.4},{263.4,462.8,383.1,462.8}},{0x703715b89d4aa1e7ULL}}, // KBLCOCK3
    {6,0x4ff3f86905a8ddc0ULL,128,128,Trim,{{12.1,148.5,639.1,148.5},{41.3,116.9,609.9,116.9}},{0x0d6f79e074f07705ULL}}, // KBLCOCK1
    {6,0x95c5bcdadd255a65ULL,256,256,Glazing,{{3.1,232.8,639.1,138.1},{12.1,138.1,609.9,106.5}},{0x873293a2439612c6ULL}}, // KBLGLASS
    // PEGAS_VC.PAK
    {7,0xe5a7e934b481d250ULL,128,128,Frame,{{3.6,82.0,638.4,65.7},{6.2,214.8,637.5,273.1}},{0x9f2e6abb9bc8f703ULL}}, // PEGPIT2
    {7,0x9ef0be272083b490ULL,64,32,Trim,{}}, // CPMTL
    {7,0x31513c856e3ce0a6ULL,128,128,Trim,{{256.1,424.5,379.4,424.4},{259.4,406.5,375.6,406.1}},{0x3b6e82b8c2e4ab08ULL}}, // CPANFNT
    {7,0x8e1c9ee4d0ff1757ULL,128,32,Trim,{{145.1,409.7,491.8,409.4},{192.5,456.7,444.7,456.6}},{0xdfc65e73efedac43ULL}}, // SPANFNT
    {7,0xa4367f3576854516ULL,128,32,Trim,{{145.1,409.7,491.8,409.4},{192.5,456.7,444.7,456.6}},{0xc2bc939a6335788fULL}}, // SPANBAK
    {7,0xfb99fb89f682c3b7ULL,128,64,Trim,{{262.6,479.4,373.9,479.4}},{0x9903ff88b6a26ce4ULL}}, // CPFLOOR
    {7,0x821ba28673b87bcdULL,256,256,Glazing,{{24.4,81.7,604.7,81.1},{55.9,27.7,571.3,27.4}},{0xca3a087800de064fULL}}, // CPGLASS
    {7,0x0804b4b463aa9df8ULL,64,128,Pane,{},{0xf41a9ac5b5ebdefeULL}}, // CPGLASS2
    // CUT_CAN.PAK
    {8,0x6b65dc8363368a94ULL,128,32,Frame,{{187.8,473.3,453.1,473.2},{193.4,405.8,447.5,405.8}},{0x8925809f764e232dULL,0xf11c6f08cf0f8febULL}}, // ISPAN01
    {8,0x315cb986fe7df00fULL,64,64,Trim,{{1.2,25.6,619.6,76.8},{36.9,76.7,610.8,62.2}},{0x11b06e14f2f69116ULL}}, // ICANO03
    {8,0x3807f60d164b1b4cULL,64,128,Trim,{{36.9,76.7,619.6,76.8}},{0x702c753abad033d4ULL,0xbb96ca376da0faa6ULL}}, // ICRAIL01
    {8,0xa61bddb6c31f7607ULL,64,64,Trim,{{166.4,476.4,473.8,476.4}},{0x5c6299013de39437ULL}}, // ICWAL01
    {8,0x965b6e352d864cf2ULL,128,64,Trim,{{187.8,473.3,453.1,473.2},{193.4,405.8,447.5,405.8}},{0x9a3c6159dbd2cc83ULL,0xd4a584cb78c37596ULL}}, // IFPAN01
    {8,0xbed792a1d34bbb25ULL,64,64,Trim,{{166.4,476.4,473.8,476.4},{172.9,408.1,453.1,473.2}}}, // ICANO02
    {8,0xa52d12efe89d9321ULL,128,32,Trim,{},{0x1a060fb35ba2fd98ULL}}, // ISPAN02
    {8,0xdb148fde2e12fc61ULL,128,128,Trim,{{33.4,76.8,619.6,76.8},{127.8,46.8,526.1,46.8}},{0xe4d9384707e8e8a6ULL}}, // ITRAIL01
    {8,0xe1cfecf4a73ed04bULL,64,64,Trim,{{33.4,76.8,619.6,76.8},{44.5,60.8,610.8,62.2}},{0x98c4fddb33ea0e99ULL}}, // ITRAIL02
    {8,0x2f3dcad4261c005aULL,128,128,Glazing,{{44.5,60.8,610.8,62.2},{111.1,106.8,532.3,106.8}},{0x531a3aa9289e5a8cULL}}, // IREF02
    {8,0x9cf37c425d431f82ULL,64,128,Pane,{},{0x2ba1839a47d1b3ceULL}}, // IREF03
    {8,0xc7d1d5c2e2badef7ULL,64,64,Pane,{},{0x09e8b38e60f44c8fULL}}, // IREF01
    // MHCPIT.PAK
    {9,0x9427e82a6ed75ff7ULL,128,64,Trim,{},{0x86b58331adb7e9fdULL}}, // ICPFLRH
    {9,0xf2110c07d0a2ada2ULL,128,64,Frame,{{192.6,425.5,447.6,425.5}},{0x92d95b91ec2791feULL,0xb00a60f566dd8304ULL}}, // ICONPANH
    {9,0xa52d12efe89d9321ULL,128,32,Trim,{{95.6,457.6,546.2,457.6},{109.3,477.7,532.2,477.7}},{0x1a060fb35ba2fd98ULL}}, // ISPAN02
    {9,0xf2ebe91923ae8081ULL,32,32,Trim,{{38.8,46.0,606.9,46.0},{69.2,46.1,573.3,46.2}},{0x6396ea5b8f7af33dULL}}, // ICPITMTL
    {9,0x8a91b8777b170a3aULL,32,128,Trim,{{69.2,46.1,573.3,46.2},{81.7,82.5,560.6,82.6}},{0x5ae99108f0b2f6e4ULL}}, // IRALSIDH
    {9,0xf64cbf7494988809ULL,64,32,Trim,{{111.4,19.2,527.2,19.3},{121.4,55.5,517.3,55.5}},{0xb39720ea32ba85c8ULL,0xff3bbe883d201f2cULL}}, // IRALTOPH
    {9,0x8fad062656aab858ULL,128,128,Glazing,{{109.3,477.7,532.2,477.7},{118.5,464.1,523.0,464.1}},{0x6edf68a20e94836bULL}}, // IGBTSIDH
    {9,0x0bd7e1d59f13ed5eULL,128,128,Pane,{},{0xf074fd258d34fe0bULL}}, // IGTPSIDH
    {9,0x97444265ffc4ece7ULL,128,32,Pane,{},{0xecc272a72729c085ULL}}, // IGTOPH
    // SCB_C.PAK
    {10,0xf2ebe91923ae8081ULL,32,32,Frame,{{6.9,129.8,631.7,402.0},{12.9,397.2,622.8,113.6}},{0x6396ea5b8f7af33dULL}}, // ICPITMTL
    {10,0xf6e7c60880600eb8ULL,128,64,Trim,{{147.2,454.6,505.3,454.6},{200.0,367.3,441.9,367.3}},{0x3cb39d059cc31ee1ULL,0x7edeea3acb1ff97cULL,0x85277617c0681f3bULL}}, // ICONPANH
    {10,0x9427e82a6ed75ff7ULL,128,64,Trim,{{124.8,472.3,527.2,472.3}},{0x86b58331adb7e9fdULL}}, // ICPFLRH
    {10,0xab8e155c112992a0ULL,128,32,Trim,{},{0xd01cf6b937df61ceULL,0xe1771e360a733b57ULL}}, // ISIDPANH
    {10,0x47c71e9123f1f78cULL,128,32,Trim,{{86.5,401.1,565.2,401.1},{147.2,454.6,505.3,454.6}},{0xab3727a8f40df3fcULL,0xcfe0c03c6b9a282bULL}}, // IFNTPANH
    {10,0xcbfdc5a413bc0dabULL,128,64,Trim,{{147.2,454.6,505.3,454.6},{152.4,375.5,497.0,375.5}},{0x52b9a570c3250626ULL,0x7829add2081c5e06ULL}}, // ICONSIDH
    {10,0xa67920ad7d11d9fcULL,64,32,Trim,{{41.0,113.6,622.8,113.6},{87.7,113.1,573.3,113.1}},{0x42e6d1117556da06ULL,0xa4ec371fce49c6e8ULL}}, // IRALGRVH
    {10,0xcaf18fe8dabeff28ULL,64,128,Glazing,{{87.6,93.7,573.3,93.7},{127.7,199.6,527.3,199.6}},{0x0cd590a1a9749375ULL}}, // ITOPGLSH
    {10,0xba1b3dee6b0952c0ULL,128,64,Pane,{},{0x76ee1aa4fc2af2e3ULL}}, // ISIDGLSH
};

inline const CockpitMaterial* surface(unsigned ship,Surface role) {
    for (const auto& m:inventory) if (m.ship==ship && m.role==role) return &m;
    return nullptr;
}

struct Drift {
    double x=0,y=0,roll=0;
    template<class Triangle>
    bool fit(const CockpitMaterial& m,const Triangle* v,long count) {
        const auto& p=pillars[m.ship-2];
        const Pair main=m.role==Frame ? p.frame : m.role==Glazing ? p.glass : Pair{};
        // Under pitch the closest vertex may be on the next rib. Test
        // paired translations first, then allow roll and clipped edges.
        for (const Pair& a:{main,m.anchors[0],m.anchors[1]}) {
            if (a.right<=a.left) continue;
            for (long i=0;i<count;++i) {
                const auto& t=v[i];
                const double px[]={t.ax,t.bx,t.cx}, py[]={t.ay,t.by,t.cy};
                for (int j=0;j<3;++j) {
                    const double dx=px[j]-a.left, dy=py[j]-a.top;
                    if (std::fabs(dx)>48.75 || std::fabs(dy)>34.75) continue;
                    auto agrees=[&](double u,double w) {
                        return std::fabs(u-a.right-dx)<.15 && std::fabs(w-a.bottom-dy)<.15;
                    };
                    for (long k=0;k<count;++k) {
                        const auto& r=v[k];
                        if (agrees(r.ax,r.ay) || agrees(r.bx,r.by) || agrees(r.cx,r.cy)) {
                            x=dx; y=dy; roll=0;
                            return true;
                        }
                    }
                }
            }
        }
        for (const Pair& a:{main,m.anchors[0],m.anchors[1]})
            if (a.right>a.left && fit(a,v,count,true)) return true;
        return false;
    }
    template<class Triangle>
    bool fit(Pair ref,const Triangle* v,long count,bool moving=false) {
        const double radius2=moving ? 4096 : 500;
        double best[2]={radius2,radius2},dx[2]={},dy[2]={};
        for (long i=0;i<count;++i) {
            const auto& t=v[i];
            const double px[]={t.ax,t.bx,t.cx}, py[]={t.ay,t.by,t.cy};
            for (int j=0;j<3;++j) for (int k=0;k<2;++k) {
                const double u=px[j]-(k ? ref.right : ref.left);
                const double w=py[j]-(k ? ref.bottom : ref.top);
                const double distance=u*u+w*w;
                if (distance<best[k]) {
                    best[k]=distance;
                    dx[k]=u;
                    dy[k]=w;
                }
            }
        }
        if (best[0]>=radius2 || best[1]>=radius2) return false;
        x=(dx[0]+dx[1])*.5;
        y=(dy[0]+dy[1])*.5;
        roll=(dy[1]-dy[0])/(ref.right-ref.left);
        if (!moving) return std::fabs(dx[0]-dx[1])<=4 && std::fabs(y)<=12 && std::fabs(roll)<.035;
        // A tilted diagonal pillar rotates horizontally as well as vertically.
        // At the screen edge one endpoint may stop before the other.
        const bool clipped=ref.left+dx[0]<=2.75 || ref.right+dx[1]>=637.25;
        const double skew=dx[1]-dx[0];
        return std::fabs(x)<=48.75 && std::fabs(y)<=34.75 && std::fabs(roll)<.155 &&
               (std::fabs(skew)<=(clipped ? 37 : 13) ||
                std::fabs(skew+roll*(ref.bottom-ref.top))<=11);
    }
};

template<class Triangle>
bool cockpitMesh(const Triangle* v,long n,Extent* bounds=nullptr,
                 const CockpitMaterial* interior=nullptr) {
    if (!v || n<1 || n>512) return false;
    // Camera-0 PAK replay across sway/pitch gives 0.3692..1.2791, except
    // Cutlass IREF02/IREF03 (up to 1.7339). GLRender clamps the entire
    // triangle when A exceeds one, but can preserve larger B/C depths.
    const bool cutlassGlass=interior && interior->ship==8 &&
        (interior->role==Glazing || (interior->role==Pane && interior->w==64 && interior->h==128));
    const auto front=[interior](float z,float ceiling) {
        return interior ? z>=.35f && z<=ceiling : std::fabs(z-1.f)<=1.2e-7f;
    };
    for (long i=0;i<n;++i) {
        const auto& t=v[i];
        const float ceiling=cutlassGlass && t.az>=.90f && t.az<=1.f ? 1.75f : 1.35f;
        if (!front(t.az,1.35f) || !front(t.bz,ceiling) || !front(t.cz,ceiling) ||
            !(t.ax>=-32 && t.ax<=672 && t.ay>=-32 && t.ay<=512 &&
              t.bx>=-32 && t.bx<=672 && t.by>=-32 && t.by<=512 &&
              t.cx>=-32 && t.cx<=672 && t.cy>=-32 && t.cy<=512)) return false;
        if (bounds) {
            bounds->l=std::fmin(bounds->l,std::fmin(t.ax,std::fmin(t.bx,t.cx)));
            bounds->r=std::fmax(bounds->r,std::fmax(t.ax,std::fmax(t.bx,t.cx)));
            bounds->t=std::fmin(bounds->t,std::fmin(t.ay,std::fmin(t.by,t.cy)));
            bounds->b=std::fmax(bounds->b,std::fmax(t.ay,std::fmax(t.by,t.cy)));
        }
    }
    return true;
}
}
