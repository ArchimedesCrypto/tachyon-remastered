// SPDX-License-Identifier: LGPL-2.1-or-later
// Weathered steel jackets, ochre markings and a dark ribbed core for Sol.
#pragma once
namespace foundry {
constexpr const char* vertex=R"glsl(#version 120
varying vec3 chart,ray,illum;
void main() {
    chart=gl_MultiTexCoord0.stq;
    ray=gl_Vertex.xyz;
    illum=gl_Color.rgb;
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";
constexpr const char* fragment=R"glsl(#version 120
uniform int role;
varying vec3 chart,ray,illum;
const vec3 cladding=vec3(.408,.402,.376);
const vec3 silver=vec3(.343,.346,.332);
const vec3 graphite=vec3(.142,.141,.131);
const vec3 ochre=vec3(.634,.488,.169);
const vec3 workLamp=vec3(.948,.813,.596);

float randomCell(vec2 p) {
    vec3 h=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));
    h+=dot(h,h.yzx+19.19);
    return fract((h.x+h.y)*h.z);
}
float ridge(float distance,float radius,float px) {
    float span=max(radius,px);
    return (radius/span)*(1.0-smoothstep(.12,1.0,abs(distance)/span));
}
float plate(vec2 p,vec2 r,float corner,float px) {
    vec2 d=abs(p)-r;
    float cut=max(max(d.x,d.y),(d.x+d.y+corner)*.7071);
    return 1.0-smoothstep(-px,px,cut);
}
float bar(float v,float w,float px) {
    return 1.0-smoothstep(w-px,w+px,abs(v));
}
float lineGrid(float u) {return abs(fract(u+.5)-.5);}

void main() {
    vec2 uv=chart.xy/max(chart.z,1.e-10);
    vec3 position=vec3((ray.x-320.)/686.21,(240.-ray.y)/686.21,-1.)/max(ray.z,1.e-7);
    vec3 eye=-normalize(position);
    vec3 area=cross(dFdx(position),dFdy(position));
    vec3 n=area*inversesqrt(max(dot(area,area),1.e-30));
    if (dot(n,eye)<0.) n=-n;
    // Mirrored surface charts share the same finish. Distances are in chart
    // space, giving the seams and decals a stable location through camera cuts.
    bool rib=role==8;
    bool tube=role==10;
    bool hub=role==12;
    bool painted=role==4 || role==7;
    bool dark=role==3 || role==6 || rib || role==11;
    vec2 tiles=hub ? vec2(8,4) : tube ? vec2(2,5) :
               role==2 || role==4 ? vec2(5,2) :
               role==11 ? vec2(8,1) : dark ? vec2(2,2) : vec2(4,4);
    vec2 grid=uv*tiles;
    vec2 px2=max(fwidth(grid)*.64,vec2(.00025));
    float px=max(px2.x,px2.y);
    float micro=1.-smoothstep(.025,.14,px);
    float detail=1.-smoothstep(.12,.60,px);
    float atScale=1.-smoothstep(.55,1.6,px);
    vec2 tile=floor(grid);
    vec2 p=fract(grid)-.5;
    float seed=randomCell(tile+vec2(float(role)*31.,5.));
    vec3 metal=dark ? graphite : painted ? graphite*1.54 : role==9 ? silver : cladding;
    if (hub) metal=mix(silver,cladding,.46);
    metal*=1.+(seed-.5)*.29*detail;
    vec3 glow=vec3(0.);
    float shine=dark ? .13 : .22;

    // Paired access plates, dark gutters, bright bevel and stepped corners.
    float outer=plate(p,vec2(.483),.078,px);
    float bevel=plate(p,vec2(.464),.078,px);
    float edge=outer-bevel;
    metal=mix(metal,metal*(.22+.78*outer)+edge*.24,detail);
    float screw=ridge(length(abs(p)-vec2(.396,.374)),.024,px);
    float rimLight=ridge(length(abs(p)-vec2(.396,.374))-.027,.008,px);
    metal*=1.-.76*screw*micro;
    metal+=silver*.47*rimLight*micro;
    float trim=ridge(abs(p.y)-.426,.009,px);
    metal+=vec3(.046,.059,.074)*trim*micro;
    float bay=plate(p-vec2(.0,.06),vec2(.33,.18),.065,px);
    float serial=plate(p+vec2(.24,.32),vec2(.112,.027),.012,px);
    float marks=ridge(lineGrid((p.x+.12)*21.),.24,px*21.);
    if (dark || tube) {
        // Recesses with a ribbed radiator and a painted lip.
        float blades=ridge(lineGrid(10.*p.x+.18*p.y),.32,10.*px2.x);
        float stepLight=ridge(lineGrid(10.*p.x+.18*p.y-.18),.21,10.*px2.x);
        float cut=plate(p,vec2(.36,.39),.07,px)*detail;
        metal=mix(metal,vec3(.029,.03,.026)+blades*vec3(.107,.109,.102)+
                  stepLight*vec3(.083,.098,.105),cut);
        metal=mix(metal,ochre*.89,ridge(abs(p.y)-.372,.037,px2.y)*detail);
        float diode=plate(p+vec2(.12,.283),vec2(.148,.023),.013,px)*detail;
        glow+=workLamp*diode*.61*step(.57,seed);
    } else {
        metal=mix(metal,metal*.65,serial*marks*micro);
        if (seed>.69) {
            metal=mix(metal,graphite*.6,bay*detail);
            float dash=plate(p-vec2(0,.06),vec2(.25,.045),.031,px);
            glow+=mix(workLamp,vec3(.938,.649,.232),step(.87,seed))*dash*.73*detail;
            glow+=workLamp*.056*bay*detail;
        } else {
            float inset=plate(p-vec2(.0,.06),vec2(.308,.159),.057,px);
            metal*=1.-.34*max(0.,bay-inset)*micro;
        }
    }

    // Structural rails stay dark between short, recessed inspection lights.
    vec2 rate=max(.58*fwidth(uv),vec2(.0001));
    float rail=abs(fract(uv.x)-.5);
    float flow=role==2 || role==11 || hub ? abs(fract(uv.y)-.5) : rail;
    float fp=role==2 || role==11 || hub ? rate.y : rate.x;
    float along=role==2 || role==11 || hub ? uv.x : uv.y;
    float stepSize=role==2 || role==11 || hub ? rate.x : rate.y;
    float fixture=ridge(lineGrid(along*8.),.146,8.*stepSize)*detail;
    if (role==1 || role==2 || role==9 || hub) {
        float band=bar(flow-.268,.049,fp);
        float hatch=bar(lineGrid(along*15.+flow*7.),.24,15.*stepSize+7.*fp);
        metal=mix(metal,mix(graphite,ochre,hatch*detail),band*atScale);
        float inset=bar(flow,.08,fp);
        metal=mix(metal,graphite*.48,inset*atScale);
        metal=mix(metal,silver,ridge(flow-.059,.012,fp)*atScale);
        glow+=workLamp*.71*ridge(flow,.017,fp)*fixture;
    }
    if (tube || role==11 || role==6) {
        float pair=ridge(flow-.306,.035,fp)+ridge(flow-.415,.009,fp);
        metal=mix(metal,graphite*.3,bar(flow-.306,.084,fp)*atScale);
        metal=mix(metal,silver,pair*atScale);
        glow+=workLamp*.39*pair*fixture;
    }
    if (role==4 || role==5) {
        float dash=bar(abs(p.y)-.24,.065,px2.y)*bar(p.x,.34,px2.x);
        metal=mix(metal,graphite*.62,dash*detail);
        if (painted) metal=mix(metal,ochre,marks*dash*micro);
    }

    // Vary grime at the plate scale and mill marks at the tool scale.
    float grit=randomCell(floor(grid*vec2(18.,147.)))-.5;
    float brush=1.-smoothstep(.24,.82,max(px2.x*18.,px2.y*147.));
    float soot=ridge(abs(p.x)-.451,.082,px)*(.19+.24*seed);
    metal*=1.-soot*detail+.26*grit*brush;
    // Retain the broad light level already present on the surface. A cool rim
    // and a narrow brushed highlight describe edges as the camera passes by.
    float rim=pow(max(0.,1.-abs(dot(n,eye))),3.);
    float facing=clamp(dot(n,normalize(vec3(-.48,.58,.66))),0.,1.);
    vec3 halfVector=normalize(eye+normalize(vec3(-.67,.42,.62)));
    float lobe=pow(max(0.,dot(n,halfVector)),26.);
    float light=clamp(dot(illum,vec3(.28,.56,.16)),0.,1.);
    vec3 bounce=vec3(.144,.15,.16)+vec3(.51,.52,.55)*light;
    vec3 diffuse=metal*(bounce+vec3(.50,.435,.356)*facing);
    vec3 specular=vec3(.87,.926,1.)*(lobe*shine+rim*.115);
    // The stock presentation doubles the back-buffer intensity. Keep some
    // bright-edge headroom so the sunlit cladding and ochre still have seams.
    vec3 color=diffuse+specular+glow;
    vec3 excess=max(vec3(0.),color-.68);
    color=min(color,vec3(.68))+.32*excess/(excess+.32);
    gl_FragColor=vec4(.5*color,1.);
}
)glsl";
} // namespace foundry
