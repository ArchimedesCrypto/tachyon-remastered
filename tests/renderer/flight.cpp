// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cassert>
#include <cstring>
#include <initializer_list>
#include "bora_dials.h"
#include "courier_dials.h"
#include "pillars.h"
#include "courier.h"

struct Triangle { double ax,ay,az,bx,by,bz,cx,cy,cz; };

int main() {
    using namespace instruments;
    using namespace canopy;
    static_assert(pillarCount==9,"Full-frame cabins");
    Motion orion;
    assert(orion.next(NoLayer)==Overhead && orion.next(Console)==Window);
    Courier mako;
    assert(mako.accept({Courier::first,Courier::palette,64,64,5},27,true,false,
                       {65.9,371.2,577.9,479}));
    assert(mako.phase==Courier::Shelf && !mako.moving());
    for (const auto& p:pillars) {
        const bool upper=!std::strcmp(p.path,"LabPhoenixCabin.pack") ||
                         !std::strcmp(p.path,"LabWarhammerCabin.pack") ||
                         !std::strcmp(p.path,"LabPoseidonCabin.pack");
        assert(p.frameAboveGlass()==upper);
        assert(!p.nextPane(0,0,0) && !p.nextPane(2,128,128));
        if (!std::strcmp(p.path,"LabBattleaxeCabin.pack")) {
            assert(p.nextPane(0,128,128) && p.nextPane(1,128,32));
            assert(!p.nextPane(0,128,32));
        }
        if (!std::strcmp(p.path,"LabCutlassCabin.pack")) {
            assert(p.nextPane(0,64,128) && p.nextPane(1,64,64));
            assert(!p.nextPane(1,64,128));
        }
        for (Pair a:{p.frame,p.glass}) {
            Triangle t{a.left+3,a.top-1,1,a.right+3,a.bottom+3,1,320,240,1};
            Drift d;
            assert(cockpitMesh(&t,1) && d.fit(a,&t,1));
            assert(std::fabs(d.x-3)<.001 && std::fabs(d.y-1)<.001 && d.roll>0);
            for (const auto& other:pillars) {
                if (&other==&p) continue;
                Drift wrong;
                assert(!wrong.fit(other.frame,&t,1));
                assert(!wrong.fit(other.glass,&t,1));
            }
            t.bx-=9;
            assert(!d.fit(a,&t,1));
            t.cz=0;
            assert(!cockpitMesh(&t,1));
        }
    }
    Offset offset{};
    materials::Key k{0x5aa125dac6838b02ULL,0,256,256,2};
    Panel anchor{{260,373,125,83},{}};
    assert(bora::identify(k,&anchor,1,offset,false)==Backing);
    assert(offset.x==2 && offset.y==-3);
    anchor.box.left+=8;
    assert(bora::identify(k,&anchor,1,offset,false)==Skip && offset.x==2);
    Panel port{{6,334,256,137},{170./512,95./512,0}};
    k.tag=0x8beeabe75159148dULL;
    assert(bora::identify(k,&port,1,offset,true)==Port);
    assert(bora::bar({239,376,19,96}) && !bora::bar({239,376,19,97}));
    assert(!bora::bar({0,0,3,3}));

    unsigned mask=0;
    for (const auto& ship:profiles) {
        const bool amber=ship.icon>=Cutlass;
        const unsigned size=amber ? 256 : 128;
        materials::Key key{ship.tag,0,size,size,2};
        assert(profile(key)==&ship);
        mask|=1u<<ship.icon;
        if (amber) {
            auto b=ship.hull;
            b.left+=2;
            b.top-=3;
            Panel group[]={{b,{}},{{531,368,79,42},{}},{{543,383,84,51},{}}};
            assert(bora::identify(key,group,3,offset,true)==Shields);
            group[0].box.width++;
            Offset zero{};
            assert(bora::identify(key,group,3,zero,true)==Skip);
        } else {
            Panel group[]={{ship.hull,{}},{{421,404,82,29},{}},{{421,425,85,33},{}}};
            assert(identify(Ship,group,3)==Shields);
        }
        key.palette=1;
        assert(!profile(key));
        key.palette=0;
        key.width=64;
        assert(!profile(key));
    }
    assert(mask==1023);
    assert(courier::supported({0xb753ce9fc0d58180ULL,0,256,256,2}));
}
