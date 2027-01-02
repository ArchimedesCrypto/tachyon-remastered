// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
namespace combat_vfx {
// Only after validating the submitted pass. Unit UVs, s along the ribbon.
// Straight alpha: SRC_ALPHA, ONE for light or ONE_MINUS_SRC_ALPHA for smoke.
// Keep original depth test and scissor, disable depth writes.
enum Effect { Beam, PlasmaBall, Tracer, RocketFlame, Explosion, Shockwave, ShieldHit, ArcSpark, Beacon, Tractor };
constexpr const char* vertex=R"glsl(#version 120
varying vec4 tint;
varying vec2 uv;
varying vec3 projective;
varying vec3 eye;
void main() {
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
    tint=gl_Color;
    eye=vec3((gl_Vertex.xy-vec2(320,240))/640.0,1.0);
    projective=gl_MultiTexCoord0.stq;
    uv=gl_MultiTexCoord0.st/gl_MultiTexCoord0.q;
}
)glsl";

constexpr const char* fragment=R"glsl(#version 120
varying vec4 tint;
varying vec2 uv;
varying vec3 projective;
varying vec3 eye;
uniform int effect;
uniform float u;
uniform int layer; // 0 main, 1 debris streak, 2 decoy flare, 3 endpoint or engine cap

float bell(float d,float w) {
    float t=d/w;
    return exp(-t*t);
}
float hash(vec2 p) {
    vec3 v=fract(p.xyx*vec3(.113,.103,.137));
    v+=dot(v,v.yzx+17.19);
    return fract((v.x+v.y)*v.z);
}
float field(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.0-2.0*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.0),f.x),f.y);
}
float cloud(vec2 p) {
    return .56*field(p)+.29*field(2.1*p+3.4)+.15*field(4.4*p);
}
float star(vec2 p) {
    return bell(p.x,.026)*bell(p.y,.39)+bell(p.y,.036)*bell(p.x,.51);
}
vec3 beam(float x,float y) {
    float a=23.0*x-6.283185*u;
    float twist=.29*sin(a);
    float sheath=bell(y,.46)*(.34+.12*cos(a+7.0*y));
    float coil=bell(y-twist,.055)+bell(y+twist,.035);
    float emitter=bell(x-.085,.054)*bell(y,.41);
    return vec3(1.94*bell(y,.12)+sheath+.34*coil+1.7*emitter);
}
vec3 plasma(vec2 p) {
    float d=length(p*vec2(1.15,1.58));
    float heat=cloud(6.0*p+vec2(-2.7*u,u));
    float edge=d+.56*(heat-.5);
    vec3 fire=vec3(.46,.12,1.0)*bell(edge-.58,.28)*(.38+heat);
    fire+=vec3(.26,.75,1.4)*bell(edge-.51,.088)*heat;
    return fire+vec3(1.8,2.1,2.5)*bell(d,.39)+(.23+u)*star(p);
}
vec3 tracer(float x,float y) {
    vec2 q=vec2(x-.21,y*.53);
    float streak=bell(y,.025+.084*(1.0-x))*(1.0-x);
    float flash=(1.0-.78*u)*(star(q*1.55)+bell(length(q),.12));
    return vec3(2.2,1.38,.58)*streak+vec3(1.6,1.1,.68)*flash;
}
vec3 rocket(float x,float y) {
    float w=.44*(1.0-.91*x);
    float cell=abs(2.0*fract(3.8*x+1.5*x*x-u)-1.0);
    float diamonds=bell(abs(y)-w*cell,.048);
    vec3 jet=vec3(1.0,.24,.018)*bell(y,1.32*w);
    jet+=vec3(1.0,.71,.36)*(diamonds+1.6*bell(y,.52*w));
    return jet*(1.0-x)+vec3(1.5,1.3,.93)*bell(x-.09,.075)*bell(y,.52);
}
vec3 explosion(vec2 p,float r,out float smoke) {
    float radius=.21+.59*sqrt(u);
    vec2 q=p/radius;
    float n=cloud(q*4.6-vec2(.7,1.3)*u);
    float d=length(q)+.81*(n-.5);
    float h=1.36-d*.74-u*.76+.35*(field(q*13.0)-.5);
    vec3 fire=mix(vec3(.13,.014,.009),vec3(1.0,.16,.012),smoothstep(.0,.36,h));
    fire=mix(fire,vec3(1.5,.84,.17),smoothstep(.32,.74,h));
    float body=1.0-smoothstep(.81,1.12,d);
    smoke=body*(1.0-.69*u);
    return (fire*body+vec3(2.3,2.1,1.9)*bell(r,.24)*(1.0-u))*(1.0-.94*u*u);
}
vec3 shock(float r) {
    float d=r-(.1+.79*u);
    return vec3(1.4,.89,.39)*bell(d,.045)+vec3(.82,.18,.05)*bell(d+.05,.14);
}
vec3 shield(vec2 p,float r) {
    vec3 hue=vec3(1.0);
    if (layer==2) hue=vec3(255,239,234)/255.0;
    if (layer==3) hue=vec3(60,134,210)/210.0;
    if (layer==4) hue=vec3(236,208,216)/236.0;
    if (layer==7) hue=vec3(148.0/248.0);

    // Reconstruct a local view ray from the submitted reciprocal depth.
    // No dependence on the visible bounds of the clipped hit mesh.
    vec3 pos=eye.xyz/max(1e-7,projective.z);
    vec3 n=cross(dFdx(pos),dFdy(pos));
    float facing=abs(dot(n,normalize(pos)))*inversesqrt(max(1e-28,dot(n,n)));
    float rim=pow(clamp(1.0-facing,0.0,1.0),3.0);
    vec2 q=p*12.0, cell=vec2(1.7320508,1.0);
    vec2 a=mod(q,cell)-.5*cell, b=mod(q+.5*cell,cell)-.5*cell;
    vec2 h=abs(dot(a,a)<dot(b,b) ? a : b);
    float edge=.5-max(h.y,dot(h,vec2(.8660254,.5)));
    float px=max(.001,length(fwidth(q)));
    float grid=(1.0-smoothstep(.012,.012+px,edge))*(1.0-smoothstep(.22,.7,px));
    float d=r-.87*u;
    float wave=bell(d,.068)+.37*bell(d+.15,.036)*u;
    float volume=bell(d,.25)*(.16+.22*grid+.39*rim);
    return hue*(wave+volume+exp(-18.0*r*r)*(1.0-u));
}
vec3 arc(float x,float y,float px) {
    float f=0.0, amp=.72;
    vec2 q=vec2(7.0*x,13.0*u);
    for (int i=0;i<5;i++) {
        f+=amp*(field(q)-.5);
        q=q*2.17+3.0;
        amp*=.55;
    }
    float d=y-f*sin(3.141593*x);
    float w=max(.017,px*.66);

    return vec3(.24,.41,1.0)*bell(d,.124)+vec3(1.3,1.6,2.1)*bell(d,w)*(.017/w);
}
// Integrate the steady card across the fragment footprint when its rim
// is narrower than a pixel. Fold coverage into energy before averaging.
vec3 buoy(vec2 p) {
    float r=length(p);
    vec3 core=1.35*bell(r,.315)*vec3(.93,1.0,1.14);
    vec3 rim=bell(r-.95,.046)*vec3(.14,.028,.009);
    return min(vec3(1.0),core+rim)*(1.0-smoothstep(.97,1.0,r));
}
vec3 filteredBuoy(vec2 p,vec2 dx,vec2 dy) {
    float span=max(length(dx),length(dy));
    float tight=1.0-smoothstep(.003,.0078,span), r=length(p);
    if (span<.04) {
        vec3 core=(1.12*bell(r,.085)+.09*bell(r,.315))*vec3(.93,1.0,1.14);
        vec3 ring=bell(r-.95,.046)*vec3(.14,.028,.009);
        return mix(buoy(p),min(vec3(1.0),core+ring)*(1.0-smoothstep(.97,1.0,r)),tight);
    }
    // A slightly narrower reconstruction preserves the resolved core.
    // Integrate the full pixel once the diameter drops below four pixels.
    float stride=.25*mix(.8,1.0,smoothstep(.5,1.0,span));
    vec3 sum=vec3(0.0);
    for (int j=0;j<4;++j)
        for (int i=0;i<4;++i)
            sum+=buoy(p+stride*((float(i)-1.5)*dx+(float(j)-1.5)*dy));
    return sum/16.0;
}

vec3 beacon(float r,float px) {
    vec3 hue=vec3(.54,.81,1.0);
    if (layer==1) hue=vec3(.12,.43,1.0);
    if (layer==2) hue=vec3(1.0,.095,.046);
    if (layer==3) hue=vec3(1.0,.64,.055);
    float width=max(.048,.68*px);
    float core=bell(r,width)*(.048/width);
    float halo=.44*bell(r,.14)+.14*bell(r,.36)+.026*bell(r,.65);
    return mix(hue,vec3(1.0),.69)*core*1.36+hue*halo;
}

// TSMK wraps twice around the outer shell. TSMG runs backwards down
// the inner shell. Recover shared axial distance before moving the rings.
vec3 tractor(vec2 st) {
    float z=layer==0 ? st.y : .5-.5*st.y;
    float a=6.2831853*(layer==0 ? st.x*.5 : st.x);
    float cycle=7.0*z-u*2.0;
    float wave=abs(fract(cycle+.5)-.5);
    float w=max(.047,.6*fwidth(cycle));
    float ring=bell(wave,w)*(.047/w)+.23*bell(wave,.16);
    float shimmer=.87+.13*sin(9.0*a+12.56637*(z-u));
    float spark=pow(max(0.0,cos(23.0*a+6.2831853*u)),24.0)*bell(wave,.067);
    float fade=smoothstep(0.0,.075,z)*(1.0-smoothstep(.87,1.0,z));
    vec3 mist=mix(vec3(.025,.31,.24),vec3(.03,.34,.54),z);
    vec3 crest=mix(vec3(.24,1.0,.76),vec3(.44,.94,1.0),z);
    float rim=pow(abs(sin(a)),6.0);
    vec3 outer=mist*(.24+.53*rim)+crest*(.36*ring+.39*spark);
    vec3 inner=mist*.36+crest*(.15*ring+.075*bell(wave,.27));
    return (layer==0 ? outer : inner)*fade*shimmer;
}

void main() {
    if (effect==9) {
        vec3 energy=tractor(projective.xy/projective.z);
        float gain=max(energy.r,max(energy.g,energy.b));
        if (gain<=0.0 || tint.a<=0.0) discard;
        gl_FragColor=vec4(energy*tint.rgb/gain,gain*tint.a);
        return;
    }
    vec2 chart=(effect>=3 && effect<=6) ? projective.xy/projective.z : uv;
    vec2 p=chart*2.0-1.0;
    float r=length(p), x=chart.x, y=p.y, smoke=0.0;
    vec2 dx=dFdx(p), dy=dFdy(p);
    float px=fwidth(y);
    if (max(abs(p.x),abs(p.y))>=1.0 || tint.a<=0.0) discard;
    vec3 light;
    if (effect==8 && layer==4) light=filteredBuoy(p,dx,dy);
    else if (effect==8) light=beacon(r,max(fwidth(p.x),px));
    else if (effect==4 && layer==1) {
        smoke=(1.0-smoothstep(.28,.98,r))*(.24+.54*cloud(p*4.0));
        light=vec3(.61,.67,.74)*smoke;
    } else if (effect==4 && layer==2) {
        light=(vec3(1.6,1.3,.91)*bell(r,.4)+vec3(.72)*star(p))*(1.0-.83*u);
    } else if (layer==1 && effect==7) {
        float streak=bell(y,.064-.046*x)*bell(x-.32,.32);
        light=vec3(2.2,1.05,.29)*streak+vec3(1.2,.8,.43)*bell(y,.19)*bell(x-.21,.08);
    } else if (layer==2 && effect==7) {
        light=vec3(1.5,1.11,.62)*(bell(r,.28)+.55*star(p)+.26*bell(r,.6))*(1.0-.72*u);
    } else if (layer==3 && (effect==0 || effect==3)) {
        vec3 cap=effect==0 ? vec3(.73) : vec3(1.0,.42,.11);
        light=cap*bell(r,.47)+vec3(1.8)*bell(r,.18);
    } else if (effect==6) light=shield(p,r);
    else if (effect==4 && layer>=4) {
        vec3 color=layer==4 ? vec3(1,.09,.025) : layer==5 ? vec3(.1,1,.2) : vec3(.68,.17,1);
        light=color*(bell(r,.38)+.26*bell(r,.74));
    } else if (layer!=0) discard;
    else if (effect==0) light=beam(x,y);
    else if (effect==1) light=plasma(p);
    else if (effect==2) light=tracer(x,y);
    else if (effect==3) light=rocket(x,y);
    else if (effect==4) light=explosion(p,r,smoke);
    else if (effect==5) light=shock(r);
    else if (effect==7) light=arc(x,y,px);
    else discard;
    bool ribbon=(effect==7 && layer==1) || (layer==0 && (effect==0 || effect==2 || effect==3 || effect==7));
    float edge=ribbon ? max(abs(p.x),abs(p.y)) : r;
    float mask=(effect==8 && layer==4) ? 1.0 : 1.0-smoothstep(.9,1.0,edge);
    float a=clamp(max(smoke,max(light.r,max(light.g,light.b))),0.0,1.0);
    if (a*mask<=0.0) discard;
    gl_FragColor=vec4(light*tint.rgb/a,a*mask*tint.a);
}
)glsl";
} // namespace combat_vfx
