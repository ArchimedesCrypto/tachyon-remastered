// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "sky_keys.h"
#include "impacts.h"

namespace sky {
// Supply normalized projective UVs and the engine's final vertex modulation,
// including range fade. Keep the original depth, blend and sampler state.
constexpr const char* vertex=R"glsl(#version 120
varying vec3 chart;
varying vec4 tint;
void main() {
    chart=gl_MultiTexCoord0.stq;
    tint=gl_Color;
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";

constexpr const char* fragment=R"glsl(#version 120
uniform sampler2D sourceMap;
uniform int role; // sky::Kind
varying vec3 chart;
varying vec4 tint;

float grain(vec2 p) {
    vec3 q=fract(p.xyx*vec3(.1031,.11369,.13787));
    q+=dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
float cloud(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(grain(i),grain(i+vec2(1,0)),f.x),
               mix(grain(i+vec2(0,1)),grain(i+1.),f.x),f.y)-.5;
}
float turbulence(vec2 p) {
    float px=length(fwidth(p));
    float sum=0., gain=.56;
    for (int i=0;i<8;++i) {
        sum+=gain*cloud(p)*(1.-smoothstep(.32,.95,px));
        p=mat2(1.68,1.26,-1.26,1.68)*p+vec2(7.4,3.2);
        px*=2.1;
        gain*=.56;
    }
    return sum;
}
// Stable across the fog animation. The source frame supplies the motion.
float wisps(vec2 p) {
    vec2 flow=vec2(turbulence(p),turbulence(p+12.3));
    float fold=turbulence(p*vec2(1.7,3.1)+3.6*flow);
    float ridge=exp(-14.*abs(fold));
    return 1.3*flow.x+.72*fold+.52*(ridge-.32);
}

// Reject the varying magenta PCX matte before interpolation. Use only
// magnified base-level draws. Interpolate premultiplied colour at the edge.
vec4 tap(vec2 cell) {
    vec4 c=texture2D(sourceMap,(clamp(cell,0.,255.)+.5)/256.);
    if (min(c.r,c.b)>.83 && c.g<.04) return vec4(0.);
    return vec4(c.rgb*c.a,c.a);
}
vec4 nebula(vec2 uv) {
    vec2 p=uv*256.-.5, i=floor(p), f=fract(p);
    vec4 c=mix(mix(tap(i),tap(i+vec2(1,0)),f.x),
               mix(tap(i+vec2(0,1)),tap(i+1.),f.x),f.y);
    // A single gain preserves channel ratios and leaves black space black.
    float gain=clamp(.64+.68*wisps(uv*8.),.22,1.);
    return vec4(c.rgb*gain/max(c.a,.00001),c.a);
}

float crater(vec2 p) {
    vec2 cell=floor(p);
    float radius=.09+.21*grain(cell);
    vec2 d=fract(p)-.5+.29*(vec2(grain(cell+7.),grain(cell-9.))-.5);
    float r=length(d)/radius;
    float relief=exp(-52.*(r-1.)*(r-1.))-.65*(1.-smoothstep(.55,1.,r));
    return relief*(.25+d.x-d.y)*(1.-smoothstep(.04,.28,length(fwidth(p))));
}
vec4 planet(vec2 uv) {
    vec2 p=2.*uv-1.;
    float r=length(p), aa=max(fwidth(r),.00001);
    vec3 n=vec3(p,sqrt(max(0.,1.-r*r)));
    vec3 sun=normalize(vec3(-.84,.54,.24));
    float light=dot(n,sun);
    vec2 land=p/(.65+.35*n.z);
    float terrain=turbulence(land*5.);
    float bands=turbulence(vec2(land.x*4.,land.y*33.+3.7*terrain));
    float scars=crater(land*14.)+.65*crater(land*48.)+.4*crater(land*125.);
    vec3 rock=mix(vec3(.25,.095,.065),vec3(.86,.51,.32),
                  clamp(.53+terrain+.68*bands+.35*scars,0.,1.));
    float rim=pow(1.-n.z,3.)*(.08+.92*smoothstep(-.24,.8,light));
    vec3 rgb=rock*(.037+.86*max(light,0.))+vec3(.98,.59,.35)*rim;
    float edge=1.-smoothstep(1.-.5*aa,1.+.5*aa,r);
    return vec4(rgb*step(.00001,edge),edge);
}

void main() {
    vec2 uv=chart.xy/max(chart.z,1.e-9);
    vec4 c=texture2D(sourceMap,uv);
    if (role==1) c=nebula(uv);
    if (role==2 || role==3) {
        // Never perturb UV, coverage or vertex fade. Bound the radiance
        // change even for bright frames and avoid channel clipping.
        float peak=max(c.r,max(c.g,c.b));
        c.rgb*=1.+.16*(1.-peak)*clamp(wisps(uv*6.),-1.,1.);
    }
    if (role==4) c=planet(uv);
    gl_FragColor=c*tint;
}
)glsl";

struct Locations { int sourceMap=-1, role=-1; };

template<class Api>
unsigned prepare(Api& api,Locations& locations) {
    return impacts::prepare(api,vertex,fragment,[&](unsigned id) {
        Locations found{api.uniform(id,"sourceMap"),api.uniform(id,"role")};
        if (found.sourceMap<0 || found.role<0) return false;
        locations=found;
        return true;
    });
}

// A confirmed draw includes its UV layout, fade and blending. In particular,
// MARSRENA and VENUSTER contain foreground scenery. Never replace whole cards.
inline Kind select(const materials::Key& key,unsigned program,bool confirmed) {
    return program && confirmed ? identify(key) : Other;
}
} // namespace sky
