// SPDX-License-Identifier: LGPL-2.1-or-later
// Identify only the light passes supported in the measured sectors.
// The live frame selects the phase, including while paused or in a cutaway.
#pragma once
#include "plates.h"
#include "light.h"
#include "combat_vfx_keys.h"
#include "gate_effects.h"
struct TColorStruct;

namespace aperture {
enum Pass { Other, Veil, Beacon, Glint, Mote, Sun, Corona, Tunnel, Wake, Drift,
            Blast, Shock, Flash, Jet, Cinder, Spark, Stream, Fleck, Halo, Shell, Front,
            Grain, Girder, Lattice, Flood, Propulsion, Count };
inline bool radialLight(Pass pass) { return pass==Blast || pass==Shock; }

// Complete, camera-facing sheets only. The two layers have independent
// positions and sizes, so never infer one draw from the other.
template<class Position,class UV>
bool billboard(const light::Bounds& b,const Position* v,const UV* uv,bool ribbon=false) {
    const double w=b.x.width(), h=b.y.width();
    if (!v || !uv || b.points!=6 || b.edges || !(w>0 && h>0 && (ribbon || (w<=1.01*h && h<=1.01*w)) &&
        b.q.lo>0 && b.q.hi<=b.q.lo*1.0001)) return false;
    // A bounding box alone also admits two unrelated or duplicate triangles.
    // Index corners by their UV bits and require a shared diagonal.
    light::Vec corners[4]={};
    unsigned seen=0, shared=0;
    for (int i=0;i<2;++i) {
        unsigned face=0;
        auto corner=[&](double x,double y,double s,double t,double q) {
            const double u=s/q, vCoord=t/q;
            const unsigned index=(u>.5 ? 1 : 0)+(vCoord>.5 ? 2 : 0);
            const unsigned bit=1u<<index;
            if (std::fabs(u-(index&1))>.01 || std::fabs(vCoord-(index>>1))>.01 ||
                (face&bit)) return false;
            const light::Vec p{x,y,0};
            if ((seen&bit) && (p-corners[index]).length()>.001) return false;
            corners[index]=p;
            face|=bit;
            return true;
        };
        const auto& p=v[i];
        const auto& t=uv[i];
        if (!corner(p.ax,p.ay,t.as,t.at,t.aoow) || !corner(p.bx,p.by,t.bs,t.bt,t.boow) ||
            !corner(p.cx,p.cy,t.cs,t.ct,t.coow)) return false;
        shared=seen&face;
        seen|=face;
    }
    const auto x=corners[1]-corners[0], y=corners[2]-corners[0];
    return (shared==9 || shared==6) && (corners[3]-corners[0]-x-y).length()<.01*w &&
           x.cross(y).length()>.99*x.length()*y.length() &&
           (ribbon || std::fabs(x.length()-y.length())<.01*w);
}

struct Effect {
    Pass pass=Other;
    float phase=0;
    float centerX=0,centerY=0,radius=0;
    bool wrappedTunnel=false, mega=false;
};
constexpr uint64_t fronts[]={
    0x3b09eb254a89b94aULL,0x5ddebc51b423fa23ULL,0x98e19396e8f09e6eULL,
    0x7b5fccb0caed2f9cULL,0x686dc510a9a42d30ULL,0x3455c18fde740711ULL,0xaf3720f918d0aeafULL
};
// The shell has a real depth range. The inner ring is a single, planar
// eight-triangle fan. Never stretch a cut-off or combined pair to fit.
inline bool radial(Effect& fx,double left,double top,double right,double bottom,
                   double zNear,double zFar,int edges) {
    if (edges || !(left>=.8 && right<=639.2 && top>=.8 && bottom<=479.2 &&
                   zNear>1 && zNear<=zFar)) return false;
    const double width=right-left,height=bottom-top;
    if (!(width>=2 && height>=2 && width<=height*1.09 && height<=width*1.09)) return false;
    if (fx.pass==Front) {
        if (zFar>zNear*1.0001) return false;
    } else if (fx.pass!=Shell || zFar<zNear*1.001 || zFar>zNear*2.) return false;
    fx.centerX=float(.5*(left+right));
    fx.centerY=float(.5*(top+bottom));
    fx.radius=float(.25*(width+height));
    return true;
}
// The two tunnel layers advance independently, often skipping a frame
// on the faster inner layer. A phase is local to exactly one light draw.
// WRPTUBE2 has independent WRPT2_00..15 and WZAP_01..08 sequences.
constexpr uint64_t wall2[] = {
    0xf0f8df22e1951594ULL,0x6f00c5b51a82b156ULL,0x3434ec43222d8d5fULL,0x9fe5b9eadaa64f06ULL,
    0xd25aa810d9400d51ULL,0x26a74192d2bdca7fULL,0xeb733c557fbd3951ULL,0x33f34e5247e28e0fULL,
    0xc66aa7299afe979eULL,0xced05d21f20d04e9ULL,0x3d3165f3fd465f6eULL,0x470c6e47061778beULL,
    0x84146eea555742a0ULL,0xfaf65d089d3d6166ULL,0x27b617c31d3a30f5ULL,0xac6f798fbfc9eca5ULL
};
constexpr uint64_t zap2[] = {
    0xd40c619ece6ab9faULL,0xcacbf89cf72aa107ULL,0xd0244fd6c64c86a2ULL,0xff6cfccaa444212dULL,
    0xa22da67b488aa904ULL,0xbf209e05324d4917ULL,0xe4eb1fae42ed6202ULL,0xfea18d3b1876ff2aULL
};
constexpr uint64_t outer[] = {
    0x34068808ba32466dULL,0x88d828e2ea8b2cb1ULL,0xf57e1fc95113c4ccULL,0x301ac5e0f0de3a3aULL,
    0xeff6e75386465e43ULL,0x2f77886a7575dff6ULL,0x972412da96fadca2ULL,0x4daf6b9731e9e10aULL,
    0x7a6daa81eae91d6cULL,0x288f8f25e74f3434ULL,0x82ba23ac9c8badacULL,0x2d93a0656093a02fULL,
    0x88e45e03ef7cfa7dULL,0x0530113162d38a69ULL,0xbb360dda964576d1ULL,0x844dcc3ed1454f30ULL,
    0xf109fb9033dd0dc1ULL,0x2fe893e92928ef11ULL,0x28dcc3b547029d05ULL,0x212969e6cb84e344ULL,
    0x3a0d23b6c3a524a1ULL,0x1a63230cf878aecbULL,0xb98b94566a778949ULL,0x7bc30af4543237ffULL,
    0xcd1b260005fe9d51ULL,0x18c19020c8640d79ULL,0x85b8f4f67ccb3a97ULL,0xb1b75aabf1e2ded4ULL,
    0xdff1664284f73e23ULL,0x7eb5ab553c2a2a43ULL,0x581e556789a27886ULL,0x225933ddaa32af78ULL
};
constexpr uint64_t inner[] = {
    0xfaead7293417f4aeULL,0x3ced7389e174c5e6ULL,0xbfbd5c292e24e252ULL,0xa8089ee332f717f2ULL,
    0x65041f35e4df8366ULL,0x53dd98ee499c7732ULL,0xc3fef7951f3b6bb2ULL,0x69355fbf7e180c9aULL,
    0x16b7adb8f83fc1e2ULL,0x481e01bed604b21aULL,0xc34d57748d6d9576ULL,0x9c7a75b9af24b8beULL,
    0x4b1ec7a0052f8d6eULL,0xa1c5f57587b9e462ULL,0x610ec4ccd383ac5aULL,0x57bfcf2a0d21a9baULL
};
// The small embers use several different image sequences. Their ordering
// isn't known. Drive the new smoke from the live colour and footprint.
constexpr uint64_t embers[] = {
    0xf5893583d70506d2ULL,
    0x05067bc83f1c75a4ULL,0x22a0b58a818abc4cULL,0x2affeefc2943a983ULL,0x2b3eda881c3faf6aULL,
    0x349a553c4555bca1ULL,0x4644b7e7b28a605aULL,0x4997e8828e0ee485ULL,0x4ace5ae7d5425569ULL,
    0x4f37af80408cf172ULL,0x54686bbc05c9d821ULL,0x5a0d94f1c8bd2ed9ULL,0x624d43e66bda3bdbULL,
    0x628e812092e20222ULL,0x66e1a1f3e6b544c7ULL,0x6d824874901f2f4fULL,0x8d99400d27708a4fULL,
    0x9b9ea905da4f5500ULL,0x9e158598da15b9c9ULL,0xbdb739a64975f856ULL,0xbf127bac241d8d70ULL,
    0xd245ea0260965084ULL,0xd3b934c64b5c9413ULL,0xd627abfabb7a8196ULL,0xd758424d97e7397dULL,
    0xdaf5f9f426a55681ULL,0xe78dfb440eca4ac6ULL,0xeb0480f736b1927dULL,
    0x0521f534d3686211ULL,0x0a4b7152ac92e9f0ULL,0x0f06aaa89e4e6df9ULL,0x1720e0199a8213b9ULL,
    0x22f0e9d08dccd434ULL,0x244b3ad2a50c061bULL,0x2981fcd1fe40e1c7ULL,0x2a50c9d39c1ce892ULL,
    0x2baca55b1ee1e568ULL,0x3464567a873f7dcaULL,0x39f913be6b6b1211ULL,0x3bd567446c41765bULL,
    0x52bff99181d592dcULL,0x5586ee0dfcf66cb7ULL,0x6d223595b86d0599ULL,0x72578ab47d4516e6ULL,
    0x72b71b87525f6d0bULL,0x737687ba438a881fULL,0x7d343079f31d5f9cULL,0x7e9bab447d59228dULL,
    0x84de2daa17794433ULL,0x864e938d43ed4462ULL,0x8858cf1162491f28ULL,0x8de0380aec799ff2ULL,
    0x8f5fb0f67f1b47e1ULL,0x95c4ae2fafffdbb2ULL,0x97f9b17c0710e27aULL,0x998a3636b9532a76ULL,
    0xa54f0b985e7966adULL,0xa58921a06d51341fULL,0xa6a19bb1c53a0fb1ULL,
    0xa9946839950646e3ULL,0xa9b87a5fe05e77a7ULL,
    0xae87341438c11d5eULL,0xaf5fda224a9fa07dULL,0xb52203f3bf3e57d0ULL,0xb55d65a5b73616b0ULL,
    0xb94cb434fe9d295bULL,0xbb052f381fcdb3fbULL,0xbb0dc00ac0bb9b64ULL,0xbec9670bcfbd1232ULL,
    0xbf5b40c9e872a1baULL,0xc65f6d9c66b0c958ULL,0xc722fae5ba4680c9ULL,0xc813f0654b451afaULL,
    0xc827877f14870b91ULL,0xcaf1128fed77c363ULL,0xd0fb4c1896d627e7ULL,0xda9d2d68382254f8ULL,
    0xe110ba13fc856f73ULL,0xee162bcc07d59dafULL,0xeee1af7a025fed92ULL,0xefd39b98f9361531ULL,
    0xf30c99367c845411ULL,0xfc4930b53350b045ULL
};
struct LightKey { uint64_t tag; unsigned palette, extent; Pass pass; };
constexpr LightKey transients[] = {
    {0xa38ab62dcf0575c0ULL,0x4921afa9,128,Shock},
    {0xc492de867c55c406ULL,0x4921afa9,128,Blast},
    {0x09b02595bcc3da44ULL,0x4921afa9,128,Flash},
    {0xddcb6f54a4457e36ULL,0x4921afa9,128,Jet},
    {0x25f0f0c3cfabbcb2ULL,0xec66513a,128,Spark},
    {0x95cfa067ed4d7559ULL,0xb76be45c,64,Stream},
    {0x42219666d41a10aeULL,0x61883832,16,Fleck},
    {0x037ef0742417fef9ULL,0xdc32eced,32,Halo}
};
template<unsigned N>
inline Effect cycle(Pass pass,uint64_t tag,const uint64_t (&frames)[N]) {
    for (unsigned i=0;i<N;++i)
        if (tag==frames[i]) return {pass,6.28318530718f*i/N};
    return {};
}
inline bool masked(Pass p) { return p==Grain || p==Girder || p==Lattice; }
inline bool chartFits(Pass p,const light::Bounds& b) {
    if (p==Lattice)
        return b.q.hi<.85 && b.u.width()>0 && b.v.width()>0 && b.a.lo>.98 &&
               b.u.lo>=-32 && b.u.hi<=32 && b.v.lo>=-32 && b.v.hi<=32;
    if (!(b.q.hi<.85 && b.u.width()>0 && b.v.width()>0 &&
          b.u.lo>=-.01 && b.u.hi<=1.01 && b.a.lo>.98)) return false;
    if (p==Grain)
        return b.v.lo>=-.16 && b.v.hi<=1.01 && b.dz.width()<.01 &&
               b.dx.width()<=.18 && b.dy.width()<=.18;
    return p==Girder && b.v.lo>=-32 && b.v.hi<=32;
}
// Offline catalog checks use the measured palette. Live P8 uploads may
// have a brightness-adjusted palette with no standalone PAL to reverse.
// Paired alpha/index uploads belong to the combat program only. Never
// interpret either companion plane as an independent aperture light.
inline const combat_vfx::Key* explosionPair(const materials::Key& k) {
    if (k.format!=14 || k.width!=64 || k.height!=64 || k.palette!=0x4921afa9) return nullptr;
    for (const auto& pair:combat_vfx::ap88) if (k.tag==pair.tag) return &pair;
    return nullptr;
}

enum class PaletteSource { Catalog, Live };
inline Effect identify(const materials::Key& k,long n,bool blended,bool depthWrite=false,
                       PaletteSource source=PaletteSource::Catalog) {
    if (depthWrite) {
        if (!blended || n<1 || n>96) return {};
        const auto key=light::overlay(k);
        if (key==light::Overlay::Particle && n<=3) return {Grain};
        if (key==light::Overlay::Gantry) return {Girder};
        if (key==light::Overlay::Lattice) return {Lattice};
        return {};
    }
    if (k.format!=5 || n<=0) return {};
    // Each WRPTUBE2 layer has 552 faces before clipping. Allow split edge triangles.
    if (blended && k.palette==0xf13837bb && k.height==64 && n<=1024 &&
        (k.width==64 || k.width==32)) {
        Effect fx=k.width==64 ? cycle(Tunnel,k.tag,wall2) : cycle(Wake,k.tag,zap2);
        fx.wrappedTunnel=fx.pass!=Other;
        return fx;
    }
    if (blended && n<=500 && k.palette && k.width==k.height) {
        for (const auto& key:transients)
            if ((key.pass==Stream || key.pass==Fleck) && key.tag==k.tag &&
                key.extent==k.width && (source==PaletteSource::Live || key.palette==k.palette))
                return {key.pass};
    }
    if (n>256) return {};
    if (k.palette==0x24057737 && k.width==128 && k.height==128 && n<=12) {
        if (!blended && k.tag==0x3cb6df30f3075f98ULL) return {Sun};
        if (blended && k.tag==0x894f8343075a77b9ULL) return {Corona};
    }
    if (!blended) return {};
    if (k.palette==0x5f9810d2 && n<=32 && k.height==64 &&
        ((k.width==128 && k.tag==0x2f283b2b12a36b33ULL) ||
         (k.width==64 && k.tag==0xca48d09a80219ec8ULL))) return {Flood};
    if (k.palette && k.width==k.height && n<=64) {
        const bool live=source==PaletteSource::Live;
        if (k.width==32 && (live || k.palette==0x4921afa9)) {
            for (uint64_t tag : embers) if (tag==k.tag) return {Cinder};
        }
        for (const auto& key : transients) {
            const bool adjusted=live && key.pass>=Blast && key.pass<=Stream;
            if (key.tag==k.tag && key.extent==k.width && (adjusted || key.palette==k.palette))
                return {key.pass};
        }
    }
    if (k.palette==0x4fb6b27c && k.width==64 && k.height==64) {
        if (k.tag==0xdd961d72f20c81d8ULL && n>=32 && n<=160) return {Shell};
        if (n==8) for (uint64_t key : fronts) if (key==k.tag) return {Front};
        return {};
    }
    if (k.palette==0x9c3414d7 && k.width==32 && k.height==32) {
        const Effect wall=cycle(Tunnel,k.tag,outer);
        if (wall.pass) return wall;
        return cycle(Wake,k.tag,inner);
    }
    if (k.width==64 || k.width==128) {
        for (const auto& s:gate_effects::signatures) {
            if (!s.count || k.tag!=s.tag || k.palette!=s.palette ||
                k.width!=s.width || k.height!=s.height) continue;
            const Pass pass=s.effect==gate_effects::Vortex ? Veil : s.height==32 ? Glint : Beacon;
            if (pass!=Veil && n>8) return {};
            Effect fx{pass,6.28318530718f*s.ordinal/s.count};
            fx.mega=s.mega!=0;
            return fx;
        }
    }
    if (k.palette==0xc3ede574 && k.width==16 && k.height==32 && n<=32 &&
        k.tag==0x3aa8babd9d1d864bULL) return {Mote};
    if (k.palette==0x85d20256 && k.width==8 && k.height==32 && n<=8 &&
        k.tag==0x2ea1c6c1a6015fe8ULL) return {Drift};
    return {};
}
// The ends of a streak can cross the viewport between two hull draws.
// Only the measured additive effects tolerate a cropped UV margin.
inline bool croppedStreak(Pass pass,const light::Bounds& b) {
    // A passing streak can reach the near plane before it meets a screen
    // edge. Keep the original submitted depth so OpenGL clips it. For an
    // interior hit require one full two-triangle dust chart.
    if (pass!=Mote && pass!=Drift) return false;
    const bool nearDust=pass==Drift && b.q.lo>0 && b.q.lo<.85 && b.q.hi>=.85 && b.q.hi<=1.5;
    if (nearDust && !b.edges)
        return b.points==6 && std::fabs(b.u.lo-.0005)<.0002 && std::fabs(b.u.hi-.9995)<.0002 &&
               std::fabs(b.v.lo-.0837)<.0002 && std::fabs(b.v.hi-.9163)<.0002;
    return b.edges>=2 && b.points>=6 &&
           b.points<=(pass==Mote ? 96 : 24) && b.q.lo>0 && (b.q.hi<=1 || nearDust) &&
           b.u.width()>.001 && b.v.width()>.001 &&
           b.u.lo>=-.15 && b.u.hi<=1.15 && b.v.lo>=-.15 && b.v.hi<=1.15;
}
inline bool canHold(Pass pass) {
    return pass==Mote || pass==Drift || pass==Veil || pass==Beacon || pass==Glint ||
           pass==Tunnel || pass==Wake || pass==Flood || masked(pass);
}
bool draw(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count);
bool hold(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count,unsigned propulsion=0);
bool hasTunnel();
bool paintedTunnel();
void endFrame();
void finish(unsigned deliveredLights=0);
void release();
} // namespace aperture
