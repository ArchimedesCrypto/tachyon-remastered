// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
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
    {"LabMaceCabin.pack","LabMaceCabinWide.pack",128,64,{113.6,367.7,532,367.7},64,128,{125.1,30.8,514.7,30.2},{{128,128}}},
    {"LabWarhammerCabin.pack","LabWarhammerCabinWide.pack",32,32,{40.3,29.7,612,24.9},128,128,{170.1,369.1,475.4,368.9},{{128,64}}},
    {"LabPoseidonCabin.pack","LabPoseidonCabinWide.pack",64,64,{232.8,45.1,423,45.1},256,256,{70.4,113.8,574.6,127.5},{}},
    {"LabPegasusCabin.pack","LabPegasusCabinWide.pack",128,128,{143.8,434.5,505,434.5},256,256,{41.3,106.5,609.9,106.5},{}},
    {"LabArchangelCabin.pack","LabArchangelCabinWide.pack",128,128,{20.2,156.3,626.7,213.5},256,256,{24.4,81.7,604.7,81.1},{{64,128}}},
    {"LabCutlassCabin.pack","LabCutlassCabinWide.pack",128,32,{193.4,405.8,447.5,405.8},128,128,{44.5,60.8,610.8,62.2},{{64,128},{64,64}}},
    {"LabBattleaxeCabin.pack","LabBattleaxeCabinWide.pack",128,64,{192.6,425.5,447.6,425.5},128,128,{139,379.9,504.3,379.9},{{128,128},{128,32}}},
    {"LabClaymoreCabin.pack","LabClaymoreCabinWide.pack",32,32,{12.9,397.2,622.8,113.6},64,128,{87.6,93.7,573.3,93.7},{{128,64}}},
};
constexpr unsigned pillarCount=sizeof(pillars)/sizeof(*pillars);

struct Drift {
    double x=0,y=0,roll=0;
    template<class Triangle>
    bool fit(Pair ref,const Triangle* v,long count) {
        double best[2]={500,500},dx[2]={},dy[2]={};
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
        if (best[0]>=500 || best[1]>=500 || std::fabs(dx[0]-dx[1])>4) return false;
        x=(dx[0]+dx[1])*.5;
        y=(dy[0]+dy[1])*.5;
        roll=(dy[1]-dy[0])/(ref.right-ref.left);
        return std::fabs(y)<=12 && std::fabs(roll)<.035;
    }
};

template<class Triangle>
bool cockpitMesh(const Triangle* v,long n) {
    if (!v || n<1 || n>512) return false;
    for (long i=0;i<n;++i) {
        const auto& t=v[i];
        if (t.az!=1 || t.bz!=1 || t.cz!=1 ||
            !(t.ax>=0 && t.ax<=640 && t.ay>=0 && t.ay<=480 &&
              t.bx>=0 && t.bx<=640 && t.by>=0 && t.by<=480 &&
              t.cx>=0 && t.cx<=640 && t.cy>=0 && t.cy<=480)) return false;
    }
    return true;
}
}
