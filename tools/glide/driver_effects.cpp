// SPDX-License-Identifier: LGPL-2.1-or-later
#include "layout.h"
#include <stdint.h>
#include <stdio.h>
#include "scene.h"
#include "GLRender.h"
#include "driver_effects.h"
#include "aperture.h"
#include "sky_shader.h"
#include "gate_effects.h"
#include "combat_vfx.h"
#include "combat_vfx_keys.h"

namespace frontend_screens {
namespace { frontend::Sequence frame; }

frontend::Screen submit(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
                        long count,bool eligible) {
    instruments::Panel panel;
    constexpr double full=240./255;
    if (!eligible || count!=2 || key.height!=256 || Glide.WindowWidth!=640 ||
        Glide.WindowHeight!=480 || Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT ||
        !panel.read(v,c) || !panel.signal.same(full,full,full)) {
        frame.tiles.next=0;
        return frontend::Screen::Count;
    }
    // Return a command for the end of this batch. Title and cabinet artwork
    // needs all six original tiles underneath, including this one.
    return frame.accept(key,panel.box) ? frame.screen : frontend::Screen::Count;
}

void present() { frame={}; driver_effects::advance(); }
void release() { frame={}; }
}

namespace driver_effects {
namespace {
// Optional manual binding for a measured strip frame
// per context with TACHYON_GATE=hexTag,width,height,effect,phase,innerPhase.
// Effect is 0..3 in gate_effects::Effect order. Phases are in [0,1].
struct Binding {
    uint64_t tag=0;
    unsigned width=0,height=0,effect=0;
    float phase=0,inner=0;
    bool mega=false;

    bool read() {
        char value[96], extra;
        const DWORD n=GetEnvironmentVariableA("TACHYON_GATE",value,sizeof(value));
        return n && n<sizeof(value) &&
            sscanf(value,"%16llx,%3u,%3u,%1u,%f,%f%c",&tag,&width,&height,&effect,
                   &phase,&inner,&extra)==6 && tag && width && height &&
            effect<=gate_effects::Pulse && phase>=0 && phase<=1 && inner>=0 && inner<=1;
    }
};

struct Context {
    scene::Api api{};
    bool initialized=false, tried=false, disabled=false;
    GLuint skyProgram=0,gateProgram=0;
    sky::Locations skyUniforms;
    gate_effects::Locations gateUniforms{};
    Binding gate;
    struct Counts { unsigned shown=0, fallback=0; };
    Counts counts[combat_vfx::Tractor+1]{};
    bool combatTried=false;
    GLuint combatProgram=0;
    int effect=-1, layer=-1, phase=-1;

    bool combat(const combat_vfx::Key& s) {
        if (!combatTried) {
            combatTried=true;
            if (!api.load()) return false;
            combatProgram=api.program(combat_vfx::vertex,combat_vfx::fragment);
            if (!combatProgram) return false;
            effect=api.uniform(combatProgram,"effect");
            layer=api.uniform(combatProgram,"layer");
            phase=api.uniform(combatProgram,"u");
            if (effect<0 || layer<0 || phase<0) {
                api.deleteProgram(combatProgram);
                combatProgram=0;
            }
        }
        if (!combatProgram) return false;
        api.use(combatProgram);
        api.setInt(effect,s.effect);
        api.setInt(layer,s.layer);
        api.setFloat(phase,s.u);
        return true;
    }

    void init() {
        initialized=true;
        char flag[2];
        const bool useSky=!(GetEnvironmentVariableA("TACHYON_SKY",flag,sizeof(flag))==1 && flag[0]=='0');
        char setting[96];
        disabled=GetEnvironmentVariableA("TACHYON_VFX",setting,sizeof(setting))==1 && setting[0]=='0';
        const bool useGate=!disabled && gate.read();
        tried=useGate;
        if ((!useSky && !useGate) || !api.load()) return;
        if (useSky) skyProgram=sky::prepare(api,skyUniforms);
        if (useGate) gateProgram=gate_effects::prepare(api,gateUniforms);
    }
};
Context ctx;
using gate_effects::signatures;
unsigned frameNumber=0;

const combat_vfx::Key* combatKey(const materials::Key& key) {
    if (key.format==14) return aperture::explosionPair(key);
    if (key.format!=5 || !key.palette) return nullptr;
    unsigned lo=0, hi=sizeof(combat_vfx::keys)/sizeof(combat_vfx::Key);
    while (lo<hi) {
        const unsigned mid=(lo+hi)/2;
        const auto& s=combat_vfx::keys[mid];
        if (s.tag<key.tag) lo=mid+1;
        else if (s.tag>key.tag) hi=mid;
        else return unsigned(s.width)==key.width && unsigned(s.height)==key.height ? &s : nullptr;
    }
    return nullptr;
}

bool combatGeometry(const combat_vfx::Key& key,const TVertexStruct* v,const TColorStruct* c,
                    const TTextureStruct* uv,long count) {
    using namespace combat_vfx;
    // Bind a shader around the existing draw. Clipped shell triangles and
    // crossed exhaust ribbons retain the driver's exact vertices and depth.
    const int effect=key.effect;
    if (effect==Shockwave || (effect==Explosion && key.layer>=4) ||
        effect==ShieldHit || (effect==RocketFlame && count==4) ||
        effect==Tractor || effect==Beacon) {
        light::Bounds b;
        if ((effect==ShieldHit && count>256) || !b.collect(v,c,uv,count) ||
            b.a.hi<=0 || b.u.width()<=0 || b.v.width()<=0) return false;
        if (effect==Tractor)
            return b.u.lo>=-.18 && b.u.hi<=2.01 && b.v.lo>=-1.01 && b.v.hi<=1.01;
        return b.u.lo>=-.01 && b.u.hi<=1.01 && b.v.lo>=-.01 && b.v.hi<=1.01;
    }
    if (!v || !c || !uv || count%2) return false;
    for (long i=0;i<count;i+=2) {
        light::Bounds card;
        if (!card.collect(v+i,c+i,uv+i,2) || card.a.hi<=0 ||
            !aperture::billboard(card,v+i,uv+i,true)) return false;
    }
    return true;
}

bool automatic(const materials::Key& key,Binding& binding) {
    if (key.format!=5 || !key.palette) return false;
    for (const auto& s:signatures) {
        if (key.tag!=s.tag || key.width!=s.width || key.height!=s.height) continue;
        if (s.count) {
            if (key.palette!=s.palette) return false;
            binding={s.tag,s.width,s.height,s.effect,float(s.ordinal)/s.count,s.height==32 ? 1.f : 0.f,s.mega!=0};
        } else binding={s.tag,s.width,s.height,s.effect,(frameNumber%72)/72.f,(frameNumber%47)/47.f};
        return true;
    }
    return false;
}
}

bool begin(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
           const TTextureStruct* uv,long count) {
    if (!presentation::remastered() || count<1 || count>2048 || Glide.WindowWidth!=640 ||
        Glide.WindowHeight!=480 || Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    if (!ctx.initialized) ctx.init();
    if (!ctx.disabled) {
        static constexpr combat_vfx::Key buoy={0,64,64,combat_vfx::Beacon,4,0};
        const auto* s=light::berthLight(key,count) ? &buoy : combatKey(key);
        if (s) {
            const bool ok=combatGeometry(*s,v,c,uv,count) && !glIsEnabled(GL_FOG) &&
                scene::backBuffer() && ctx.combat(*s);
            auto& totals=ctx.counts[s->effect];
            ++(ok ? totals.shown : totals.fallback);
            return ok;
        }
    }
    Binding g=ctx.gate;
    const bool live=automatic(key,g);
    if (!live && (count!=2 || key.format!=11 || key.palette)) return false;
    if (live && ctx.disabled) return false;
    if (live && !ctx.tried) {
        ctx.tried=true;
        if (ctx.api.load()) ctx.gateProgram=gate_effects::prepare(ctx.api,ctx.gateUniforms);
    }
    if (!ctx.skyProgram && !ctx.gateProgram) return false;
    const auto role=sky::identify(key);
    const bool background=role!=sky::Other;

    if (background) {
        if (!ctx.skyProgram || role==sky::Planet) return false;
    } else if (!ctx.gateProgram || key.tag!=g.tag || key.width!=g.width || key.height!=g.height)
        return false;

    light::Bounds box;
    // The portal is a 146-face mesh. Clipping can leave just a small
    // fraction of its UV chart, including vertices at the screen edge.
    const bool portal=live && (g.effect==gate_effects::Vortex || g.effect==gate_effects::Flare);
    if (!box.collect(v,c,uv,count,background) ||
        (live ? (box.u.lo<-.01 || box.v.lo<-.01 || box.u.hi>1.01 || box.v.hi>1.01 ||
                 (!portal && (box.edges || box.u.width()<.5 || box.v.width()<.5)))
              : !aperture::billboard(box,v,uv)) ||
        box.a.hi<=0 || glIsEnabled(GL_FOG) || !scene::backBuffer()) return false;
    auto& api=ctx.api;
    if (background) {
        // Nebula matte taps assume magnification. Whole planet cards also
        // contain scenery and are never eligible for this bridge.
        if (sky::select(key,ctx.skyProgram,role!=sky::Nebula || box.x.width()>=256)==sky::Other)
            return false;
        api.use(ctx.skyProgram);
        api.setInt(ctx.skyUniforms.sourceMap,0);
        api.setInt(ctx.skyUniforms.role,role);
    } else {
        // The gate vertex shader consumes unit UVs directly.
        if (!live) for (int i=0;i<2;++i)
            if (uv[i].aoow!=1 || uv[i].boow!=1 || uv[i].coow!=1) return false;
        if (live && g.effect==gate_effects::Boost && !drive::boostCard(box,g.phase)) return false;
        if (live && (g.effect==gate_effects::Trail || g.effect==gate_effects::Pulse) &&
            !bolts::projectileCard(box,g.effect==gate_effects::Pulse,g.phase)) return false;
        api.use(ctx.gateProgram);
        gate_effects::configure(api,ctx.gateUniforms,g.effect,g.phase,g.inner,g.mega);
    }
    return true;
}

// backBuffer verified that the caller had no program bound.
void end() { ctx.api.use(0); }
void advance() { ++frameNumber; }

void release() {
    const char* names[]={"beam","plasma","tracer","missile","explosion","shock",
                         "shield","arc","beacon","tractor"};
    if (ctx.initialized) for (int i=0;i<=combat_vfx::Tractor;++i)
        GlideMsg("CombatVfx: family=%s shown=%u fallback=%u\n",names[i],
                 ctx.counts[i].shown,ctx.counts[i].fallback);
    if (ctx.combatProgram) ctx.api.deleteProgram(ctx.combatProgram);
    if (ctx.skyProgram) ctx.api.deleteProgram(ctx.skyProgram);
    if (ctx.gateProgram) ctx.api.deleteProgram(ctx.gateProgram);
    ctx={};
    frameNumber=0;
}
}
