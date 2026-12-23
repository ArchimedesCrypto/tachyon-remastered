// SPDX-License-Identifier: LGPL-2.1-or-later
// Letzer. Frosted instrument housings, recessed guide tracks, copper clamps.
// The additive navigation lamps run over this opaque pass.
#pragma once
namespace course {
constexpr const char* fragment=R"glsl(#version 120
uniform int role;
varying vec3 chart,ray,illum;
const vec3 ceramic=vec3(.69,.785,.819);
const vec3 deep=vec3(.032,.058,.093);
const vec3 alloy=vec3(.218,.31,.395);
const vec3 copper=vec3(.885,.335,.094);
const vec3 lamp=vec3(.087,.76,1.0);

float strip(float v,float r,float aa) {
    float w=max(r,aa);
    return (r/w)*(1.-smoothstep(w-aa*.71,w+aa*.71,abs(v)));
}
float edge(vec2 p,vec2 r,float b,float aa) {
    vec2 q=abs(p)-r;
    return 1.-smoothstep(-aa,aa,max(max(q.x,q.y),(q.x+q.y+b)*.7071));
}
float groove(float t) { return abs(fract(t+.5)-.5); }
void main() {
    vec2 uv=chart.xy/max(chart.z,1.e-8);
    vec3 P=vec3((ray.x-320.)/686.21,(240.-ray.y)/686.21,-1.)/max(ray.z,1.e-7);
    vec3 E=-normalize(P);
    vec3 normal=cross(dFdx(P),dFdy(P));
    normal*=inversesqrt(max(dot(normal,normal),1.e-28));
    if (dot(normal,E)<0.) normal=-normal;
    float rim=pow(1.-clamp(dot(E,normal),0.,1.),3.);
    vec3 L=normalize(vec3(-.62,.51,.53));
    float key=max(dot(L,normal),0.);
    float spec=pow(max(dot(normal,normalize(E+L)),0.),32.);
    vec2 q=role==2 ? uv.yx : uv;
    vec2 rate=max(vec2(.00034),fwidth(q)*.61);
    float aa=max(rate.x,rate.y);
    float fine=1.-smoothstep(.028,.22,aa);
    vec2 p=fract(q)-.5;
    vec2 d=abs(p);
    float rack=strip(groove(q.x*8.),.19,rate.x*8.);
    vec3 finish=alloy;
    vec3 lights=vec3(0.);
    if (role==1) {
        float cap=edge(p,vec2(.463,.452),.196,aa);
        float recess=edge(p,vec2(.337,.344),.145,aa);
        float crown=edge(p,vec2(.283,.283),.121,aa);
        float stud=strip(length(d-vec2(.261,.37)),.024,aa);
        finish=mix(deep,copper,cap);
        finish=mix(finish,deep,recess);
        finish=mix(finish,alloy,crown);
        finish=mix(finish,ceramic,stud);
        lights+=lamp*strip(length(p)-.183,.014,aa)*(.34+.54*fine);
    } else if (role<=4) {
        bool socket=role==4;
        float bevel=edge(p,vec2(.493,.489),.055,aa);
        float shell=edge(p,vec2(.478,.471),.065,aa);
        float grooveWidth=socket ? .088 : role==3 ? .203 : .155;
        float trim=strip(d.y-.391,.035,rate.y);
        float channel=strip(p.y,grooveWidth,rate.y);
        float fillet=strip(d.y-grooveWidth,.011,rate.y);
        float catchPlate=edge(d-vec2(.432,.3),vec2(.027,.059),.013,aa);
        finish=mix(deep,alloy,bevel);
        finish=mix(finish,socket ? copper : ceramic,shell*.85);
        finish=mix(finish,alloy,trim);
        finish=mix(finish,deep,channel);
        finish=mix(finish,ceramic,fillet);
        finish=mix(finish,copper,catchPlate);
        finish*=1.-.53*strip(groove(4.*q.x),.021,rate.x*4.)*fine;
        finish+=vec3(.107,.131,.152)*strip(groove(4.*q.x-.033),.013,rate.x*4.)*fine;
        lights+=lamp*strip(d.y-.394,.008,rate.y)*(.11+.76*rack)*fine;
    } else {
        // Preserve the light sequence even when several rings share one draw.
        float pulse=role==8 ? 0. : role==5 ? 1. : role==6 ? .86 : .68;
        float lip=edge(p,vec2(.47,.47),.12,aa);
        float inset=edge(p,vec2(.381,.383),.107,aa);
        finish=mix(deep,alloy,lip);
        finish=mix(finish,deep,inset);
        lights+=lamp*pulse*(strip(d.y-.396,.019,rate.y)+strip(d.x-.396,.019,rate.x))*lip;
        // Four synchronized direction indicators. Use a bright unlit core
        // so the short lights survive both ambient shadow and minification.
        vec2 cell=vec2(p.x,p.y*1.74);
        float lens=edge(cell,vec2(.32,.182),.137,aa);
        float hot=edge(cell,vec2(.241,.105),.074,aa);
        float glow=exp(-dot(cell,cell)*12.);
        lights+=pulse*(vec3(1.05,.63,.027)*lens+vec3(.81,.74,.38)*hot+
                       vec3(.63,.36,.024)*glow);
    }
    float exposure=.62+.38*clamp(dot(illum,vec3(.35,.5,.15)),0.,1.);
    vec3 color=finish*exposure*(.38+.57*key+.24*rim)+lights;
    color+=vec3(.39,.52,.615)*(.48*spec+.23*rim);
    gl_FragColor=vec4(.5*clamp(color,0.,1.),1.);
}
)glsl";
} // namespace course
