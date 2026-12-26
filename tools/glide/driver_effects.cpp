// SPDX-License-Identifier: LGPL-2.1-or-later
#include <stdint.h>
#include <stdio.h>
#include "scene.h"
#include "GLRender.h"
#include "driver_effects.h"
#include "aperture.h"
#include "sky_shader.h"
#include "gate_effects.h"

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

void present() { frame={}; }
void release() { frame={}; }
}

namespace driver_effects {
namespace {
// No inferred gate identities or wall clock. Bind one measured strip frame
// per context with TACHYON_GATE=hexTag,width,height,effect,phase,innerPhase.
// Effect is 0..3 in gate_effects::Effect order. Phases are in [0,1].
struct Binding {
    uint64_t tag=0;
    unsigned width=0,height=0,effect=0;
    float phase=0,inner=0;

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
    bool initialized=false;
    GLuint skyProgram=0,gateProgram=0;
    sky::Locations skyUniforms;
    gate_effects::Locations gateUniforms{};
    Binding gate;

    void init() {
        initialized=true;
        char flag[2];
        const bool useSky=GetEnvironmentVariableA("TACHYON_SKY",flag,sizeof(flag))==1 && flag[0]=='1';
        const bool useGate=gate.read();
        if ((!useSky && !useGate) || !api.load()) return;
        if (useSky) skyProgram=sky::prepare(api,skyUniforms);
        if (useGate) gateProgram=gate_effects::prepare(api,gateUniforms);
    }
};
Context ctx;
}

bool begin(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
           const TTextureStruct* uv,long count) {
    if (count!=2 || key.format!=11 || key.palette || Glide.WindowWidth!=640 ||
        Glide.WindowHeight!=480 || Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    if (!ctx.initialized) ctx.init();
    if (!ctx.skyProgram && !ctx.gateProgram) return false;
    const auto role=sky::identify(key);
    const bool background=role!=sky::Other;
    const auto& g=ctx.gate;
    if (background) {
        if (!ctx.skyProgram || role==sky::Planet) return false;
    } else if (!ctx.gateProgram || key.tag!=g.tag || key.width!=g.width || key.height!=g.height)
        return false;

    light::Bounds box;
    if (!box.collect(v,c,uv,count,background) || !aperture::billboard(box,v,uv) ||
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
        for (int i=0;i<2;++i)
            if (uv[i].aoow!=1 || uv[i].boow!=1 || uv[i].coow!=1) return false;
        api.use(ctx.gateProgram);
        api.setInt(ctx.gateUniforms.effect,g.effect);
        api.setFloat(ctx.gateUniforms.phase,g.phase);
        api.setFloat(ctx.gateUniforms.innerPhase,g.inner);
        api.setVector(ctx.gateUniforms.gateColor,.62f,.18f,1.f);
    }
    return true;
}

// backBuffer verified that the caller had no program bound.
void end() { ctx.api.use(0); }

void release() {
    if (ctx.skyProgram) ctx.api.deleteProgram(ctx.skyProgram);
    if (ctx.gateProgram) ctx.api.deleteProgram(ctx.gateProgram);
    ctx={};
}
}
