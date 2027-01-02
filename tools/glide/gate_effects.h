// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
namespace gate_effects {
// Shade only a verified source pass, with its original transform, depth and
// SRC_ALPHA, ONE blend. Supply unit UVs (s runs from nozzle to tail).
enum Effect { Vortex, Boost, Trail, Pulse, Flare, Lines, Strands, Wall, Lightning };
struct Signature {
    unsigned long long tag;
    unsigned width,height,effect,mega,ordinal,count,palette;
};
constexpr Signature signatures[]={
#include "effect_keys.h"
};

constexpr const char* vertex=R"glsl(#version 120
varying vec4 tint;
varying vec2 uv;
void main() {
    tint=gl_Color;
    uv=gl_MultiTexCoord0.st;
    gl_TexCoord[0]=gl_MultiTexCoord0;
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";

constexpr const char* fragment=R"glsl(#version 120
varying vec4 tint;
varying vec2 uv;
uniform int effect;
uniform float phase;      // supplied cycle or one-shot pulse progress
uniform float innerPhase; // separate external flash chart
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

// Monotone annular luminance anchors in encoded RGB. Keep the funnel
// throat dark: its independently scaled core is a separate submitted mesh.
float envelope(float r,bool mega) {
    float y=.3*smoothstep(.15,.25,r)+1.0*smoothstep(.25,.35,r)
           +3.0*smoothstep(.35,.45,r);
    if (mega) {
        y+=8.7*smoothstep(.45,.55,r)+25.4*smoothstep(.55,.65,r)
           +51.4*smoothstep(.65,.75,r)+27.4*smoothstep(.75,.81,r);
        return y-88.3*smoothstep(.81,.91,r)-28.9*smoothstep(.91,.99,r);
    }
    y+=5.3*smoothstep(.45,.55,r)+10.4*smoothstep(.55,.65,r)
       +25.5*smoothstep(.65,.75,r)+57.4*smoothstep(.75,.87,r);
    return y-16.6*smoothstep(.87,.91,r)-86.3*smoothstep(.91,1.0,r);
}
vec3 vortex(vec2 p,float r,float px,bool mega) {
    float a=atan(p.y,p.x+.000001), t=tau*phase;
    vec2 dir=p/max(.001,r);
    vec2 q=dir*(2.0+r)+vec2(cos(t),sin(t))*.45;
    float detail=1.0-smoothstep(.01,.045,px);
    float cloud=noiseField(q*3.0)+.45*noiseField(q*7.0)
               +.18*mix(.5,noiseField(q*15.0),detail)-.815;
    float modes=.30*cos((mega ? 1.0 : 7.0)*a+3.0*r+.5*sin(t))
               +.24*cos((mega ? 2.0 : 5.0)*a-2.0*r+1.2)
               +.19*cos((mega ? 7.0 : 1.0)*a+4.0*r-2.1)
               +.15*sin((mega ? 5.0 : 8.0)*a-3.0*r)
               +.12*sin((mega ? 8.0 : 13.0)*a+2.0*r+t);
    float y=max(0.0,envelope(r+.012*cloud,mega)*(1.0+.42*modes+.58*cloud));
    vec3 low=mega ? vec3(74,31,166) : vec3(32,54,104);
    vec3 mid=mega ? vec3(163,100,254) : vec3(64,108,180);
    vec3 peak=mega ? vec3(193,156,253) : vec3(132,156,192);
    vec3 hue=mix(mix(low,mid,smoothstep(24.0,110.0,y)),peak,smoothstep(110.0,164.0,y));
    return min(vec3(1),hue*y/(255.0*dot(hue,vec3(.2126,.7152,.0722))));
}
vec3 flare(vec2 p,float r,bool mega) {
    bool flash=innerPhase>.5;
    float a=atan(p.y,p.x+.000001);
    float d=flash ? length(p*vec2(1,mega ? .65 : .58)) : r;
    float burst=flash ? .21*cos(4.0*a) : .08*cos(3.0*a+tau*phase);
    d*=1.0-burst*smoothstep(.08,.55,d);
    float f=flash ? .82*spot(d,.237)+.18*spot(d,.54)
                  : .64*spot(d,.318)+.36*spot(d,.574);
    vec3 hue=mix(gateColor,mega ? vec3(244,88,252)/255.0 : vec3(.25,.72,1),smoothstep(.05,.5,f));
    hue=mix(hue,mega ? vec3(248,148,252)/255.0 : vec3(.52,.86,1),smoothstep(.5,.84,f));
    return f*mix(hue,vec3(248,248,252)/255.0,smoothstep(.84,1.0,f));
}
// Integer harmonics close on both cylinder seams. The source ordinal
// already accounts for translation and the engine rotates the child layers.
vec3 passage(vec2 st) {
    float t=tau*phase, a=tau*st.x, z=tau*st.y;
    float footprint=fwidth(a);
    if (effect==8) {
        float bend=.48*sin(2.0*z)+.16*sin(7.0*z+t)+.09*sin(17.0*z)+.045*sin(33.0*z-t);
        float d=sin(3.0*a+bend);
        float fork=sin(3.0*a+bend+.63*sin(4.0*z+t));
        float light=strand(d,.105,3.0*footprint)+.56*strand(fork,.061,3.0*footprint);
        return vec3(.05,.48,.46)*spot(d,.57)+light*vec3(.94,1,1);
    }
    z-=t;
    float bend=.27*sin(z)+.14*sin(3.0*z+a);
    float ridge=.5+.24*cos(7.0*a+bend)+.16*cos(13.0*a-2.0*z)
                    +.10*sin(21.0*a+z+(effect==6 ? 0.0 : t));
    if (effect==7) return vec3(.44,0,.74)*pow(max(0.0,(ridge-.22)/.78),1.45);
    float f=max(0.0,(ridge-(effect==5 ? .5 : .68))*(effect==5 ? 2.0 : 3.125));
    return effect==5 ? vec3(.11,.18,.42)*f*f*f : vec3(.045,.25,.30)*f*f;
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
    vec2 chart=uv/gl_TexCoord[0].q;
    vec2 p=2.0*chart-1.0;
    vec2 px=fwidth(p);
    float r=length(p);
    vec3 light;
    if (effect==0 || effect>=4) {
        bool mega=gateColor.r>gateColor.g;
        if (effect==0) light=vortex(p,r,max(px.x,px.y),mega);
        else if (effect==4) light=flare(p,r,mega);
        else light=passage(chart);
        gl_FragColor=vec4(light*tint.rgb,tint.a);
        return;
    } else if (effect==3) {
        light=pulse(p,r,max(px.x,px.y))*(1.0-smoothstep(.91,.99,r));
    } else if (effect==1 || effect==2) {
        float x=clamp(chart.x,0.0,1.0);
        px.x*=.5;
        light=effect==1 ? boost(x,p.y,px) : trail(x,p.y,px);
        light*=smoothstep(.0,max(.026,px.x),x)*(1.0-smoothstep(.67,1.0,x));
        light*=1.0-smoothstep(.72,.99,abs(p.y));
    } else discard;
    float coverage=clamp(max(light.r,max(light.g,light.b)),0.0,1.0);
    if (coverage<=0.0 || tint.a<=0.0) discard;
    gl_FragColor=vec4(light*tint.rgb/coverage,coverage*tint.a);
}
)glsl";

struct Locations {
    int effect, phase, innerPhase, gateColor;
};

template<class Api>
void configure(Api& api,const Locations& loc,int effect,float phase,float flash,bool mega) {
    api.setInt(loc.effect,effect);
    api.setFloat(loc.phase,phase);
    api.setFloat(loc.innerPhase,flash);
    if (mega) api.setVector(loc.gateColor,132.f/255,0.f,200.f/255);
    else api.setVector(loc.gateColor,.035f,.65f,1.f);
}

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
