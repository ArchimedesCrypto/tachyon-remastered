// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
namespace gate_effects {
// Shade only a verified source pass, with its original transform, depth and
// SRC_ALPHA, ONE blend. Supply unit UVs (s runs from nozzle to tail).
enum Effect { Vortex, Boost, Trail, Pulse, Flare };

constexpr const char* vertex=R"glsl(#version 120
varying vec4 tint;
varying vec2 uv;
void main() {
    tint=gl_Color;
    uv=gl_MultiTexCoord0.st/gl_MultiTexCoord0.q;
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";

constexpr const char* fragment=R"glsl(#version 120
varying vec4 tint;
varying vec2 uv;
uniform int effect;
uniform float phase;      // supplied cycle or one-shot pulse progress
uniform float innerPhase; // independent inner tube cycle
uniform vec3 gateColor;   // outer aperture RGB
const float tau=6.2831853;

float spot(float d,float width) {
    float x=d/width;
    return exp(-x*x);
}
float strand(float d,float width,float px) {
    float w=max(width,.62*px);
    return width/w*spot(d,w);
}
float hash(vec2 p) {
    vec3 q=fract(p.xyx*vec3(.1031,.11369,.13787));
    q+=dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
float noiseField(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);
}

vec3 vortex(vec2 p,float r,float px) {
    // Sample on a circle so radial streaks join across the polar seam.
    vec2 dir=p/max(.001,r);
    float spin=tau*phase-3.2*r;
    vec2 q=mat2(cos(spin),sin(spin),-sin(spin),cos(spin))*dir;
    float detail=1.0-smoothstep(.12,.48,32.0*px/max(r,.04));
    float warp=.036*(noiseField(5.0*q)-.5)+.012*(noiseField(19.0*q)-.5)*detail;
    float d=r+warp*smoothstep(.04,.23,r)*(1.0-smoothstep(.68,.88,r));
    float rings=tau*(11.0*d-phase);
    float bands=.82+.18*cos(rings)*(1.0-smoothstep(.02,.05,px));
    float ray=noiseField(32.0*dir+1.3*q);
    float streak=pow(ray,6.0)*spot(fract(1.6*r-innerPhase+ray)-.5,.18);
    float arcs=pow(.5+.5*cos(3.0*atan(p.y,p.x+.00001)+tau*phase),6.0);
    vec3 field=gateColor*(.035+.13*arcs*spot(d-.83,.15));
    field+=vec3(.19,.49,1.0)*spot(d,.34);
    vec3 core=vec3(1.04,1.28,1.34)*spot(d,.15);
    vec3 rim=gateColor*strand(r-.894,.043,px)+vec3(.72,.96,1.0)*strand(r-.89,.012,px);
    return field*bands+core+rim*(.025+.16*arcs)+vec3(.68,.81,1.0)*streak*detail*.85;
}

vec3 boost(float x,float y,vec2 px) {
    float cycle=x*(3.6+2.1*x)-phase;
    float cell=abs(fract(cycle)-.5)*2.0;
    float resolved=1.0-smoothstep(.16,.48,(3.6+4.2*x)*px.x);
    float width=.41*(1.0-.87*x);
    float shock=strand(abs(y)-width*cell,.048,px.y)*resolved;
    float hot=strand(y,width*.61,px.y)*exp(-3.9*x);
    vec3 jet=vec3(1.0,.13,.015)*spot(y,width*1.67);
    jet+=vec3(1.0,.46,.047)*(shock+.74*strand(y,width,px.y));
    return jet*(1.0-x)+vec3(2.3,2.08,1.61)*hot;
}

vec3 trail(float x,float y,vec2 px) {
    vec2 q=vec2(9.0*x,2.6*y)+vec2(cos(tau*phase),sin(tau*phase))*.42;
    float footprint=max(9.0*px.x,2.6*px.y);
    float cloud=(noiseField(q)-.5)*(1.0-smoothstep(.25,.85,footprint));
    cloud+=.46*(noiseField(q*2.53)-.5)*(1.0-smoothstep(.10,.34,footprint));
    float d=y-(.14+.59*x)*cloud;
    float smoke=spot(d,.19+.44*x)*(.72+cloud);
    float core=strand(d,.13-.10*x,px.y)*exp(-4.8*x);
    vec3 soot=mix(vec3(.87,.32,.075),vec3(.32,.25,.20),smoothstep(.0,.69,x));
    return soot*smoke+vec3(1.82,1.03,.46)*core;
}

vec3 pulse(vec2 p,float r,float px) {
    float u=clamp(phase,0.0,1.0);
    float d=r-u;
    float a=atan(p.y,p.x+(r<.0001 ? .001 : 0.0));
    float resolved=1.0-smoothstep(.09,.38,7.0*px/max(.01,r));
    float bend=.028*sin(13.0*a+tau*u)+.013*sin(31.0*a-2.0*tau*u);
    float arcs=strand(d-bend,.004,px)+strand(d+bend+.031,.005,px);
    vec3 cyan=vec3(.08,.85,1.0), violet=vec3(.50,.14,1.0);
    vec3 front=cyan*(strand(d,.012,px)+.47*strand(d,.045,px));
    front+=violet*(.39*strand(d+.064,.064,px)+strand(d+.11,.006,px));
    return (front+vec3(.61,.87,1.0)*arcs*resolved)*(1.0-smoothstep(.76,1.0,u));
}

void main() {
    vec2 p=2.0*uv-1.0;
    vec2 px=fwidth(p);
    float r=length(p);
    vec3 light;
    if (effect==0 || effect==3) {
        float footprint=max(px.x,px.y);
        light=effect==0 ? vortex(p,r,footprint) : pulse(p,r,footprint);
        light*=1.0-smoothstep(.91,.99,r);
    } else if (effect==4) {
        light=gateColor*.36*spot(r,.45)+vec3(.71,.94,1.0)*spot(r,.14);
    } else if (effect==1 || effect==2) {
        float x=clamp(uv.x,0.0,1.0);
        px.x*=.5;
        light=effect==1 ? boost(x,p.y,px) : trail(x,p.y,px);
        light*=smoothstep(.0,max(.026,px.x),x)*(1.0-smoothstep(.67,1.0,x));
        light*=1.0-smoothstep(.72,.99,abs(p.y));
    } else discard;
    float coverage=clamp(max(light.r,max(light.g,light.b)),0.0,1.0);
    if (coverage<=0.0 || tint.a<=0.0) discard;
    // The two gate layers carry a coloured vertex fade. Preserve its
    // intensity and alpha without multiplying cyan by a second hue.
    vec3 modulation=(effect==0 || effect==4) ? vec3(max(tint.r,max(tint.g,tint.b))) : tint.rgb;
    gl_FragColor=vec4(light*modulation/coverage,coverage*tint.a);
}
)glsl";

struct Locations {
    int effect, phase, innerPhase, gateColor;
};

// Resolve the entire interface before touching draw state. On failure the
// caller retains its original draw and any previously published locations.
template<class Api>
unsigned prepare(Api& api,Locations& locations) {
    const unsigned id=api.program(vertex,fragment);
    if (!id) return 0;
    const Locations found={api.uniform(id,"effect"),api.uniform(id,"phase"),
                           api.uniform(id,"innerPhase"),api.uniform(id,"gateColor")};
    if (found.effect<0 || found.phase<0 || found.innerPhase<0 || found.gateColor<0) {
        api.deleteProgram(id);
        return 0;
    }
    locations=found;
    return id;
}
} // namespace gate_effects
