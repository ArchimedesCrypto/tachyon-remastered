// SPDX-License-Identifier: LGPL-2.1-or-later
// Independent metal, ceramic, glass and luminous trim, in UV space.
// The vertex program is shared with the gate. No texture sampler is used.
#pragma once
namespace yard {
constexpr const char* fragment=R"glsl(#version 120
uniform int role;
varying vec3 chart,ray,illum;
const vec3 white=vec3(.77,.818,.81);
const vec3 grey=vec3(.42,.497,.573);
const vec3 blue=vec3(.195,.305,.401);
const vec3 iron=vec3(.086,.137,.181);
const vec3 tar=vec3(.025,.055,.086);
const vec3 gold=vec3(.947,.49,.092);
const vec3 rust=vec3(.735,.185,.07);
const vec3 cool=vec3(.30,.88,1.13);
const vec3 amber=vec3(1.17,.627,.193);
float grain(vec2 cell) {
    vec3 n=fract(cell.xyx*vec3(.1731,.1327,.1867));
    n+=dot(n,n.yxz+23.427);
    return fract((n.x+n.z)*n.y);
}
float strip(float d,float w,float a) {
    float b=max(w,a);
    return (w/b)*(1.-smoothstep(b-.64*a,b+.64*a,abs(d)));
}
float box(vec2 p,vec2 halfsize,float bevel,float aa) {
    vec2 q=abs(p)-halfsize;
    float d=max(max(q.x,q.y),.707107*(q.x+q.y+bevel));
    return 1.-smoothstep(-aa,aa,d);
}
float cycle(float t) { return fract(t+.5)-.5; }

void main() {
    vec2 uv=chart.xy/max(chart.z,1.e-9);
    vec3 pos=vec3((ray.x-320.)/686.21,(240.-ray.y)/686.21,-1.)/max(ray.z,1.e-7);
    vec3 eye=-normalize(pos);
    vec3 crossArea=cross(dFdx(pos),dFdy(pos));
    vec3 n=crossArea*inversesqrt(max(1.e-30,dot(crossArea,crossArea)));
    if (dot(n,eye)<0.) n=-n;
    bool apron=role==1;
    bool walkway=role==2 || role==4 || role==6 || role==7;
    bool interior=role<=9;
    bool portal=role==5 || role==9;
    bool apartment=role==11 || role==15;
    bool pipe=role==12 || role==16 || role==18;
    bool fighter=role>=17;
    vec2 tiles=apron ? vec2(8.,8.) :
               role==3 || role==8 ? vec2(5.,4.) :
               role==2 ? vec2(2.,6.) : role==4 ? vec2(6.,1.) :
               role==6 ? vec2(6.,3.) : role==7 ? vec2(6.,6.) :
               role==11 ? vec2(6.,4.) : role==12 ? vec2(2.,7.) :
               role==15 ? vec2(4.,2.) : role==16 ? vec2(4.,1.) :
               fighter ? vec2(2.,2.) : vec2(4.,4.);
    vec2 scale=uv*tiles;
    vec2 footprint=max(vec2(.00002),.69*fwidth(uv));
    vec2 rate=footprint*tiles;
    float aa=max(rate.x,rate.y);
    float tiny=1.-smoothstep(.008,.061,aa);
    float fine=1.-smoothstep(.042,.227,aa);
    float broad=1.-smoothstep(.31,1.03,aa);
    vec2 cell=floor(scale);
    vec2 p=fract(scale)-.5;
    vec2 t=fract(uv)-.5;
    float seed=grain(cell+vec2(35.,float(role)*19.));
    vec3 base=apron ? blue*.84 : portal ? grey*.81 :
              role==2 || role==6 ? grey : role==4 ? iron : role==7 ? blue*.72 :
              role==3 || role==8 ? mix(blue,grey,.49) :
              role==10 || role==14 ? mix(white,grey,.29) :
              apartment ? blue : pipe ? iron : role==17 ? rust :
              role==19 ? blue : grey;
    float polished=apron ? .49 : pipe ? .37 : .24;
    vec3 emit=vec3(0.);
    vec3 paint=base*(1.+(seed-.5)*.28*fine);

    // Chamfered service panels. A shadow sits on the lower edge, with a
    // chamfer on the upper. Marks fade out before the pattern undersamples.
    float panel=box(p,vec2(.486),.043,aa);
    float litEdge=box(p-vec2(.003,.006),vec2(.478),.042,aa);
    float frame=box(p,vec2(.460),.04,aa);
    paint=mix(paint,tar*.7+(paint-tar*.7)*panel+.13*(panel-litEdge)+
              .056*(litEdge-frame),fine);
    float bolt=strip(length(abs(p)-vec2(.414,.40)),.013,aa);
    paint*=1.-.82*tiny*bolt;
    float seam=strip(abs(p.y)-.426,.004,rate.y);
    paint+=.044*seam*tiny;
    float cut=box(p,vec2(.336,.272),.089,aa);
    float inner=box(p,vec2(.316,.252),.08,aa);
    float vent=strip(cycle(12.*p.x+.16*p.y),.37,12.*rate.x);
    float lit=strip(cycle(12.*p.x+.16*p.y-.225),.095,12.*rate.x);
    float notches=strip(cycle(p.x*31.),.24,31.*rate.x);
    float label=box(p-vec2(.24,.342),vec2(.106,.017),.009,aa)*tiny;
    paint=mix(paint,white,label*notches);

    if (apron) {
        // Segmented landing guide and two parallel safety lanes.
        float dist=length(t);
        float edge=max(footprint.x,footprint.y);
        float gap=1.-strip(min(abs(t.x),abs(t.y)),.038,edge);
        float ring=gap*strip(dist-.329,.009,edge);
        float outer=gap*strip(dist-.353,.0025,edge);
        float marks=strip(max(abs(t.x),abs(t.y))-.334,.042,edge)*
                    strip(min(abs(t.x),abs(t.y)),.006,edge);
        float rail=abs(t.x)-.42;
        float bars=strip(cycle(14.*t.y+11.*abs(t.x)),.30,14.*edge);
        float zone=strip(rail,.018,footprint.x);
        paint=mix(paint,tar,(zone+outer*.56)*broad);
        paint=mix(paint,gold,zone*bars*fine);
        paint=mix(paint,white,max(ring,marks)*broad);
        paint*=1.-.33*strip(rail+.05,.003,footprint.x)*fine;
        emit+=cool*outer*.46*broad+amber*marks*.46;
        emit+=cool*strip(rail-.034,.004,footprint.x)*.71*fine;
    } else if (walkway) {
        float axis=(role==4 || role==6) ? t.y : t.x;
        float along=(role==4 || role==6) ? t.x : t.y;
        float axisAA=(role==4 || role==6) ? footprint.y : footprint.x;
        float flowAA=(role==4 || role==6) ? footprint.x : footprint.y;
        float edge=abs(axis)-.39;
        float track=strip(edge,.046,axisAA);
        float repeat=cycle(along*12.);
        float panelLight=strip(repeat,.312,12.*flowAA);
        float glass=strip(edge,.016,axisAA)*panelLight*broad;
        float slash=strip(cycle(18.*along+17.*abs(axis)),.231,18.*(axisAA+flowAA));
        paint=mix(paint,tar,track*broad);
        paint=mix(paint,gold,strip(edge+.084,.018,axisAA)*slash*fine);
        emit+=cool*glass*.92+cool*track*panelLight*.127*broad;
        if (role==6 || role==4) {
            float window=box(p,vec2(.414,.19),.062,aa);
            float bezel=box(p,vec2(.46,.294),.094,aa);
            paint=mix(paint,tar,bezel*broad);
            emit+=mix(cool,white,.56)*window*.87*broad;
        } else {
            float arrows=strip(cycle(6.*along-.89*abs(axis)),.068,6.*flowAA)*
                         strip(axis,.114,axisAA);
            paint=mix(paint,white,.81*arrows*fine);
            paint*=1.-.35*strip(abs(axis)-.183,.005,axisAA)*fine;
        }
    } else if (portal) {
        float border=max(footprint.x,footprint.y);
        float gate=box(t,vec2(.46,.414),.129,border);
        float liner=box(t,vec2(.415,.373),.118,border);
        float seam=box(t,vec2(.395,.352),.11,border);
        paint=mix(paint,tar,(gate-seam)*broad);
        paint=mix(paint,gold,strip(abs(t.y)-.455,.017,footprint.y)*broad);
        float groove=strip(abs(t.x)-.014,.004,footprint.x);
        paint=mix(paint,iron,groove*broad);
        float grip=strip(abs(t.x)-.092,.019,footprint.x)*
                   strip(t.y,.131,footprint.y);
        paint=mix(paint,tar,grip*broad);
        emit+=amber*grip*.32+cool*(liner-seam)*.66*broad;
    } else if (apartment) {
        // Rows of glazed decks. Vary light by compartment.
        float recess=box(p,vec2(.453,.263),.043,aa);
        float window=box(p,vec2(.41,.157),.031,aa);
        float mullion=strip(cycle((p.x+.41)*6.),.085,rate.x*6.);
        vec3 glazing=mix(tar,blue,smoothstep(-.20,.17,p.y));
        paint=mix(paint,tar,recess*fine);
        paint=mix(paint,glazing,window*(1.-mullion)*fine);
        float lamp=grain(cell+vec2(floor((p.x+.41)*6.)*13.091,2.71));
        vec3 hue=mix(cool,amber,step(.55,lamp));
        emit+=hue*(.17+.49*step(.47,lamp))*window*(1.-mullion)*fine;
        emit+=cool*.031*(1.-fine);
        paint=mix(paint,white,.72*strip(abs(p.y)-.32,.038,rate.y)*fine);
    } else if (pipe || role==19) {
        float inset=box(p,vec2(.408,.393),.078,aa);
        float ribbon=strip(abs(p.y)-.35,.032,rate.y);
        paint=mix(paint,tar+grey*(.19*vent+.41*lit),inset*fine);
        paint=mix(paint,fighter ? rust : gold,ribbon*.81*fine);
        emit+=cool*strip(p.y,.019,rate.y)*cut*.70*fine;
    } else {
        paint*=1.-.41*(cut-inner)*fine;
        if (seed>.72) {
            paint=mix(paint,tar+iron*vent+grey*.17*lit,cut*fine);
            emit+=amber*box(p+vec2(.165,.183),vec2(.089,.021),.008,aa)*.80*fine;
        }
        float rail=abs(t.y)-.36;
        float lane=strip(rail,.062,footprint.y)*broad;
        float lip=strip(rail+.091,.009,footprint.y)*broad;
        vec3 stripe=fighter ? white : interior ? gold : blue;
        paint=mix(paint,stripe,.91*lane);
        paint=mix(paint,tar,lip);
        float panelLamp=strip(rail+.091,.004,footprint.y)*strip(cycle(6.*t.x),.29,6.*footprint.x);
        emit+=cool*panelLamp*.72*broad;
        if (fighter) {
            float badge=strip(abs(t.x)-.17,.023,footprint.x);
            paint=mix(paint,white,badge*strip(t.y,.18,footprint.y)*broad);
        }
    }

    vec3 key=normalize(vec3(-.47,.46,.77));
    float lambert=max(0.,dot(n,key));
    float grazing=pow(max(0.,1.-abs(dot(n,eye))),3.6);
    float specular=pow(max(0.,dot(normalize(eye+key),n)),35.);
    float shade=clamp(dot(illum,vec3(.25,.63,.12)),0.,1.);
    vec3 bounce=vec3(.151,.187,.235)+shade*vec3(.57,.54,.49);
    vec3 color=paint*(bounce+vec3(.44,.428,.389)*lambert);
    color+=vec3(.82,.917,1.)*(polished*specular+.105*grazing);
    color+=emit;
    // The presentation step doubles the back buffer.
    vec3 over=max(vec3(0.),color-.70);
    gl_FragColor=vec4(.5*(min(color,vec3(.70))+.30*over/(over+.30)),1.);
}
)glsl";
} // namespace yard
