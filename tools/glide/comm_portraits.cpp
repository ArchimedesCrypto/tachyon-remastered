// SPDX-License-Identifier: LGPL-2.1-or-later
#include "streamed_plates.h"
#include "comm_portraits.h"
#include "portrait_keys.h"
#include "scene.h"
#include <cstdio>

namespace comm_portraits {
namespace {
struct Record {
    uint32_t slot, crc;
    bool dimensions(unsigned& width, unsigned& height) const {
        width = height = 512;
        return true;
    }
};
static_assert(sizeof(Record)==8, "PRT1 layout");
streamed_plates::Cache<Record,portrait_keys::slots,6> cache = {};
GLuint radio=0;
bool attempted=false;
struct Counts { unsigned frames,matched,shown,fallback,grain; };
Counts counts{};
void report() {
    FILE* log=nullptr;
    if (fopen_s(&log,"OpenGLid.log","a")) return;
    fprintf(log,"Portraits: matched=%u shown=%u fallback=%u grain=%u\n",
             counts.matched,counts.shown,counts.fallback,counts.grain);
    fclose(log);
}
constexpr char vertex[]=R"glsl(#version 120
void main() {
    gl_Position=ftransform();
    gl_TexCoord[0]=gl_MultiTexCoord0;
}
)glsl";
constexpr char fragment[]=R"glsl(#version 120
uniform sampler2D face;
uniform float tick, scanStrength;
uniform vec4 signalColor;
float noiseAt(vec2 p) {
    return fract(sin(dot(p,vec2(12.9898,78.233))) * 43758.5453);
}
void main() {
    vec2 uv=gl_TexCoord[0].xy;
    vec4 s=texture2D(face,uv);
    vec2 p=uv*128.0;
    float grain=noiseAt(floor(p*2.0)+vec2(17.0,31.0)*mod(tick,127.0))-.5;
    float band=noiseAt(vec2(floor(p.y/3.0),mod(tick,113.0)))-.5;
    float gain=.99+.02*(noiseAt(vec2(mod(tick,97.0),7.0))-.5);
    float scan=1.0-scanStrength*(.5+.5*cos(6.2831853*p.y));
    vec3 rgb=s.rgb*signalColor.rgb*gain*scan+vec3(.060*grain+.018*band);
    gl_FragColor=vec4(clamp(rgb,0.0,1.0),s.a*signalColor.a);
}
)glsl";

bool transmission(unsigned slot,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv) {
    instruments::Panel p;
    if (!c || !uv || !p.read(v,c,128./255.) || !p.box.at(492,20,128,128)) return false;
    for (int j=0;j<2;++j) {
        const auto& a=v[j];
        const auto& t=uv[j];
        auto corner=[](float x,float y,float u,float h,float q) {
            return q>0 && std::abs(128*u/q-(x-492))<=.51f && std::abs(128*h/q-(y-20))<=.51f;
        };
        if (t.aoow!=uv->aoow || t.boow!=uv->aoow || t.coow!=uv->aoow ||
            !corner(a.ax,a.ay,t.as,t.at,t.aoow) || !corner(a.bx,a.by,t.bs,t.bt,t.boow) ||
            !corner(a.cx,a.cy,t.cs,t.ct,t.coow)) return false;
    }
    station::Draw state;
    auto& gl=scene::api;
    const bool loaded=gl.load();
    GLint previous=0;
    if (loaded) {
        glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
        gl.activeTexture(GL_TEXTURE0);
    }
    const unsigned first=1+4*((slot-1)/4);
    cache.open("LabPortraits.pack","PRT1");
    for (unsigned j=first;j<first+4;++j) if (!cache.texture(j)) return false;
    if (!cache.bind(slot,"LabPortraits.pack","PRT1")) return false;
    PFNGLBLENDFUNCSEPARATEPROC blend=nullptr;
    if (scene::entry(blend,"glBlendFuncSeparate")) blend(GL_SRC_ALPHA,GL_ONE,GL_ONE,GL_ZERO);
    else glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    if (!attempted && loaded) {
        attempted=true;
        radio=gl.program(vertex,fragment);
    }
    if (loaded) gl.use(radio);
    if (radio) {
        GLint viewport[4];
        glGetIntegerv(GL_VIEWPORT,viewport);
        const float lines=float(viewport[3])/480.f;
        gl.setInt(gl.uniform(radio,"face"),0);
        gl.setFloat(gl.uniform(radio,"tick"),float((GetTickCount64()*24/1000)%(127*113*97)));
        gl.setFloat(gl.uniform(radio,"scanStrength"),.04f*std::fmin(1.f,std::fmax(0.f,(lines-2.f)/2.5f)));
        gl.setColor(gl.uniform(radio,"signalColor"),c->ar,c->ag,c->ab,c->aa);
    } else {
        glTexEnvi(GL_TEXTURE_ENV,GL_TEXTURE_ENV_MODE,GL_MODULATE);
        glColor4f(c->ar,c->ag,c->ab,c->aa);
    }
    glBegin(GL_QUADS);
    glTexCoord2f(0,0); glVertex2i(492,20);
    glTexCoord2f(1,0); glVertex2i(620,20);
    glTexCoord2f(1,1); glVertex2i(620,148);
    glTexCoord2f(0,1); glVertex2i(492,148);
    glEnd();
    if (loaded) gl.use(previous);
    return true;
}
}

bool draw(const materials::Key& key,const TVertexStruct* vertices,long count,
          const TColorStruct* colors,const TTextureStruct* uv,bool additive) {
    if (!vertices || key.width!=128 || key.height!=128 || key.format!=11 || key.palette ||
        count!=2 || !plates::enabled()) return false;
    instruments::Rect box;
    if (!instruments::rectangle(vertices,box,Glide.WindowWidth)) return false;
    const bool speaking=box.at(492,20,128,128) && colors;
    auto speak=[&](unsigned slot) {
        ++counts.matched;
        const bool shown=additive && transmission(slot,vertices,colors,uv);
        if (shown) ++counts.shown;
        if (shown && radio) ++counts.grain;
        else ++counts.fallback;
        return shown;
    };
    for (const auto& entry:portrait_keys::keys) {
        if (entry.tag!=key.tag) continue;
        // Source quartets precede Jake and the F-still aliases.
        if (speaking && &entry < portrait_keys::keys+portrait_keys::slots-1)
            return speak(entry.slot);
        return cache.draw(entry.slot,box,"LabPortraits.pack","PRT1");
    }
    if (speaking && additive) {
        for (const auto& alias:portrait_keys::aliases)
            if (alias.tag==key.tag) return speak(alias.slot);
        ++counts.fallback;
    }
    return false;
}

bool draw(const materials::Key& key,const TVertexStruct* vertices,long count) {
    return draw(key,vertices,count,nullptr,nullptr,false);
}

void present() {
    if (++counts.frames%240==0) report();
}

void release() {
    report();
    counts={};
    if (radio) scene::api.deleteProgram(radio);
    radio=0;
    attempted=false;
    cache.release();
}
}
