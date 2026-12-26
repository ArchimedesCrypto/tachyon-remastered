// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
namespace impacts {
// Resolve all required uniforms before touching draw state. A failed
// compilation, link or lookup leaves the original triangles available.
template<class Api, class Locations>
unsigned prepare(Api& api,const char* vertex,const char* fragment,Locations locations) {
    const unsigned id=api.program(vertex,fragment);
    if (!id) return 0;
    if (locations(id)) return id;
    api.deleteProgram(id);
    return 0;
}

// Both programs retain SRC_ALPHA, ONE. Factor coverage out of radiance
// so transparent texels contribute nothing, including to destination alpha.
constexpr const char* common=R"glsl(#version 120
vec4 emission(vec3 light,vec4 modulation) {
    float coverage=clamp(max(light.r,max(light.g,light.b)),0.0,1.0);
    if (coverage<=0.0) discard;
    return vec4(light*modulation.rgb/coverage,coverage*modulation.a);
}
)glsl";

// Shared by the existing aperture program and its two radial layers.
constexpr const char* radial=R"glsl(
float sqr(float a) { return a*a; }
float spot(float d,float w) { return exp(-sqr(d/w)); }
float strand(float d,float width,float px) {
    float w=max(width,px*.62);
    return (width/w)*exp(-sqr(d/w));
}
float wave(float x) { return .5+.5*cos(x); }
float hash(vec2 p) {
    vec3 q=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
    q+=dot(q,q.yzx+19.19);
    return fract((q.x+q.y)*q.z);
}
float drift(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x),f.y);
}

// Radius is the supplied wave position in units of the patch radius.
// No fixed hue here. The original vertex tint selects the energy colour.
vec3 ripple(vec2 p,float radius,float px) {
    vec2 a=abs(p);
    float r=length(p);
    float hex=max(a.x,dot(a,vec2(.5,.8660254)));
    float d=mix(r,hex,.27)-radius;
    float rim=strand(d,.014,px)+.38*strand(d+.074,.008,px);
    float field=strand(d,.065,px)+.42*strand(d+.17,.034,px);
    float flash=(exp(-18.0*r*r)+2.4*spot(r,.068))*(1.0-radius);
    float fade=1.0-smoothstep(.89,.987,r);
    return vec3((1.33*rim+.41*field+3.2*flash)*fade);
}

vec3 fireball(vec2 p,float px) {
    // Bounded, rotated octaves in local coordinates. Suppress unresolved
    // embers before they can flicker on receding or very small blasts.
    vec2 q=4.8*p+vec2(.34,-.71);
    float cloud=0.0;
    float scale=4.8;
    float gain=.57;
    for (int i=0;i<3;++i) {
        cloud+=gain*(drift(q)-.5)*(1.0-smoothstep(.35,.96,scale*px));
        q=mat2(1.76,1.28,-1.28,1.76)*q+vec2(.76,8.21);
        gain*=.5;
        scale*=2.18;
    }
    float r=length(p);
    float d=r+.49*cloud;
    float heat=1.0-smoothstep(.09,.75,d);
    float front=strand(d-.60,.045,px);
    vec2 cell=floor(q);
    vec2 jitter=vec2(hash(cell),hash(cell+17.0))-.5;
    vec2 ember=fract(q)-.5-.57*jitter;
    float spark=spot(length(ember),.097);
    float cinder=spark*smoothstep(.81,1.0,hash(cell-7.0))*(1.0-smoothstep(.09,.35,scale*px));
    vec3 soot=vec3(.051,.032,.024)*(.65-cloud);
    vec3 flame=mix(vec3(1.12,.20,.018),vec3(1.83,1.19,.42),heat*heat);
    vec3 plasma=mix(soot,flame,heat)+vec3(1.34,1.26,1.63)*spot(r,.21);
    plasma+=vec3(1.0,.40,.055)*(.66*front+.83*cinder*smoothstep(.35,.72,d));
    return plasma*(1.0-smoothstep(.77,.986,r));
}
)glsl";

constexpr const char* boltVertex=R"glsl(#version 120
varying vec4 tint;
varying vec2 pixel;
varying vec3 chart;
void main() {
    tint=gl_Color;
    pixel=gl_Vertex.xy;
    chart=gl_MultiTexCoord0.stq;
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";

constexpr const char* boltBody=R"glsl(
varying vec4 tint;
varying vec2 pixel;
varying vec3 chart;
uniform vec3 startPoint, endPoint;
uniform vec3 pulse; // effect, width multiplier, minimum radius
uniform int family;
void main() {
    vec3 light;
    // Keep the colours legible in a crossfire. Each pulse's longitudinal
    // pattern is symmetric because its principal axis has no preferred sign.
    bool gold=family==1;
    bool red=family==2;
    bool violet=family==3;
    bool green=family==4;
    vec3 hot=red ? vec3(1.40,.86,.70) : gold ? vec3(1.28,1.17,.76) : vec3(1.1,1.18,1.2);
    vec3 energy=red ? vec3(1.0,.084,.035) : gold ? vec3(1.0,.65,.02) : vec3(.018,.74,1.0);
    vec3 fringe=red ? vec3(.71,.02,.092) : gold ? vec3(.73,.195,.009) : vec3(.075,.21,.68);
    if (violet) {
        hot=vec3(1.15,.99,1.36);
        energy=vec3(.67,.26,1.0);
        fringe=vec3(.35,.1,.78);
    }
    if (green) {
        hot=vec3(.86,1.38,1.04);
        energy=vec3(.17,1.0,.29);
        fringe=vec3(.018,.71,.28);
    }
    if (pulse.x<1.5) {
        vec2 path=endPoint.xy-startPoint.xy;
        float len2=dot(path,path);
        float t=clamp(dot(pixel-startPoint.xy,path)/max(.00001,len2),0.0,1.0);
        float q=mix(startPoint.z,endPoint.z,t);
        vec4 clip=gl_ModelViewProjectionMatrix*vec4(pixel,q,1.0);
        gl_FragDepth=gl_DepthRange.near+gl_DepthRange.diff*(.5+.5*clip.z/clip.w);
        // Interpolate reciprocal depth in screen space. The closed light volume
        // tapers near both ends so a pulse can be seen from either direction.
        vec2 delta=pixel-(startPoint.xy+path*t);
        float edge=min(t,1.0-t);
        float taper=mix(1.0,.29+.71*smoothstep(0.0,.22,edge),smoothstep(.3,4.0,len2));
        float fullWidth=174.0*q*pulse.y;
        float radius=max(fullWidth*taper,pulse.z);
        float a2=dot(delta,delta)/(radius*radius);
        // Approximate a one-pixel box filter by adding its variance to
        // the Gaussian. Preserve integrated light on subpixel trails.
        float footprint=length(fwidth(pixel))/radius;
        float variance=1.0+12.7*footprint*footprint/12.0;
        float spine=exp(-12.7*a2/variance)*inversesqrt(variance);
        float field=exp(-2.90*a2);
        float glow=exp(-.56*a2);
        float spacing=red ? 4.0 : gold ? 10.0 : violet ? 5.0 : 7.0;
        float resolved=1.0-smoothstep(.22,.5,spacing*fwidth(t));
        float coil=.76+.24*resolved*cos(6.2831853*spacing*t);
        vec3 core=hot*spine;
        vec3 sheath=energy*field;
        vec3 corona=fringe*glow*coil;
        float distant=clamp(fullWidth/pulse.z,.16,1.0);
        light=(core+sheath+corona)*distant*(1.0-smoothstep(9.0,13.0,a2));
    } else {
        // Preserve the camera tilt of the small end cap and its true depth.
        vec2 p=2.0*chart.xy/chart.z-1.0;
        gl_FragDepth=gl_FragCoord.z;
        float d=dot(p,p);
        if (d>1.0) discard;
        if (pulse.x<2.5) {
            light=(family==0 ? vec3(.84,1.18,1.24) : hot)*exp(-3.6*d);
        } else {
            float ring=(sqrt(d)-.27)*22.0;
            vec3 base=family==0 ? vec3(.035,.48,1.0) : mix(energy,fringe,.35);
            vec3 bloom=base*(.45*exp(-12.0*d)+.12*exp(-4.4*d));
            vec3 ringColor=family==0 ? vec3(.126,.48,.85) : energy;
            light=bloom+ringColor*.072*exp(-ring*ring);
        }
        light*=1.0-smoothstep(.64,1.0,d);
    }
    gl_FragColor=emission(light*.5,tint);
}
)glsl";

} // namespace impacts
