// SPDX-License-Identifier: LGPL-2.1-or-later
// Independent optical studies. These shaders never sample a game texture.
#pragma once

namespace aurora {
constexpr const char* vertex=R"glsl(#version 120
varying vec4 chart;
varying vec4 tint;
varying vec2 screen;
void main() {
    chart=vec4(gl_MultiTexCoord0.stq,gl_Vertex.z);
    screen=gl_Vertex.xy;
    tint=gl_Color;
    gl_Position=gl_ModelViewProjectionMatrix*gl_Vertex;
}
)glsl";

constexpr const char* fragment=R"glsl(#version 120
varying vec4 chart;
varying vec4 tint;
varying vec2 screen;
uniform vec4 optic; // type and phase, or type and radial placement
const float tau=6.28318531;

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

// Each point on the membrane is shaded at its live perspective-correct
// coordinate. Three ranks of filaments converge near the axial guide.
vec3 veil(vec2 p,float r,float px,float a,float phase) {
    float angle=3.0*a-phase;
    float bend=angle+9.8*r+1.8*sin(5.2*r-2.0*a+.6);
    float arcs=wave(bend);
    float ripple=wave(31.0*r+2.5*sin(bend)+3.0*a+phase);
    float scallop=.018*sin(12.0*a+phase)+.015*cos(9.0*a-phase);
    float rim=r-.853-scallop;
    float edge=r-.93+.006*cos(6.0*a);
    float inner=sin(3.0*a+12.0*r-phase+.4*sin(6.0*a-5.0*r))*.26;
    float fine=1.0-smoothstep(.008,.067,px);
    float sheet=spot(r-.67,.30)*(.25+.49*arcs+.26*ripple);
    vec3 cold=vec3(.07,.40,.99), cyan=vec3(.12,.89,1.0);
    vec3 blue=vec3(.18,.17,.66), white=vec3(.76,.96,1.0);
    vec3 result=mix(blue,cold,r)*(.11+.33*sheet+.08*ripple);
    result+=blue*(.24*spot(rim,.145)+.18*spot(r-.4,.22)*arcs);
    result+=cold*(.49*spot(rim,.055)+.25*spot(edge,.046));
    result+=cyan*(.42*strand(rim,.010,px)+.53*strand(edge,.008,px));
    result+=white*strand(rim+.013,.003,px)*(.34+.53*wave(6.0*a+phase));
    float thread=strand(inner,.018,px*3.4)+.44*strand(inner+.048,.008,px*3.4);
    result+=mix(blue,cyan,r)*(.33*thread*spot(r-.56,.36));
    // The copper ticks pulse in three bands, opposite the flow of the water.
    float pulse=sqr(sqr(wave(3.0*a+phase)));
    float dashes=smoothstep(.24,.46,wave(96.0*a))*.68+.32;
    result+=vec3(1,.46,.12)*strand(r-.897,.008,px)*pulse*mix(.75,dashes,fine);
    result+=white*(strand(r-.771,.003,px)*.38*arcs+strand(r-.597,.002,px)*.18*ripple)*fine;
    float throat=r-.318-sin(6.0*a-phase)*.006;
    result+=vec3(.08,.58,1)*(.13+.22*arcs)*spot(throat,.092);
    result+=vec3(.68,.93,1.0)*strand(throat,.006,px)*(.28+.27*pulse);
    result+=vec3(.94,.48,.13)*strand(r-.349,.005,px)*wave(12.0*a+phase);
    return result*smoothstep(.247,.315,r)*(1.0-smoothstep(.94,1.0,r));
}

vec3 beacon(vec2 p,float r,float px,float a,float phase) {
    float pulse=.84+.16*cos(phase);
    float d=r-.45-.041*sin(3.0*a-phase);
    vec3 light=vec3(.11,.45,.94)*(.50*spot(r,.67)+.42*spot(d,.128));
    light+=vec3(.52,.91,1.0)*(.56*strand(d,.029,px)+.24*strand(d+.09,.014,px));
    light+=vec3(1.48,1.24,.91)*spot(r,.19)*pulse;
    light+=vec3(.34,.70,.96)*.56*spot(p.x,.035+.032*px)*spot(p.y,.65);
    return light*(1.0-smoothstep(.79,1.0,r));
}

vec3 glint(vec2 p,float px) {
    vec2 d=abs(p);
    float g=spot(p.y,.111)*spot(p.x,.43)*.32;
    float hair=strand(p.y,.018,px)*(.26+.76*spot(p.x,.40));
    float refraction=strand(d.x-.545,.019,px)*spot(p.y,.065);
    return (vec3(.23,.55,.97)*g+vec3(.57,.93,1)*hair+
        vec3(.79,.34,.12)*refraction*.41)*(1.0-smoothstep(.62,1.0,d.x));
}

vec3 mote(vec2 p,float px) {
    float t=.5+.5*p.y;
    float width=.045+.11*(1.0-t);
    float core=strand(p.x,width,px)*spot(p.y+.35,.48);
    float wake=strand(p.x,width*2.0,px)*spot(p.y,.68);
    vec3 tail=mix(vec3(.96,.58,.26),vec3(.16,.62,.95),smoothstep(.2,.7,t));
    return (vec3(.86,.96,1)*core+tail*wake*.46)*(1.0-smoothstep(.79,1.0,abs(p.y)));
}

// A circular source with a granulated surface, fine curved prominences
// and a feathered transparent exterior for the separately drawn sky.
vec3 solar(vec2 p,float r,float px,float a,bool photosphere) {
    float ray=wave(21.0*a+sin(9.0*a)+2.0*sin(4.0*a+r*1.7));
    float needles=sqr(sqr(wave(39.0*a-1.7*cos(13.0*a+r*6.0))));
    float grain=drift(31.0*p)+.52*drift(67.0*p)+.28*drift(113.0*p);
    float radius=.398+.008*(grain-.87);
    float edge=max(px,.005);
    float disk=1.0-smoothstep(radius-edge,radius+edge,r);
    float shell=spot(r-radius,.046)*(.41+.22*ray);
    if (photosphere) {
        vec3 face=mix(vec3(1.16,.67,.27),vec3(1.39,1.16,.89),
                      .47*grain+.54*spot(r,.30));
        return face*disk+vec3(.95,.38,.095)*shell;
    }
    float d=max(0.0,r-.32);
    float taper=1.0-smoothstep(.76,1.0,r);
    float wind=(.27+.32*ray+.31*needles)*exp(-6.4*d);
    float beam=.13*(spot(p.y,.014)+.34*spot(p.x,.034));
    return vec3(1.0,.62,.23)*(.40*wind+.32*shell+beam)*taper;
}

// Copper and cyan tracers on two differently moving cylindrical layers.
// All angular terms are periodic across the texture seam. At the vanishing
// point, suppress fine waves until each strand spans at least one pixel.
vec3 passage(vec2 uv,float phase,bool outer) {
    float a=tau*uv.x;
    float z=uv.y;
    float df=max(length(dFdx(uv)),length(dFdy(uv)));
    float farFade=1.0-smoothstep(.02,.11,df);
    float flow=a+z*4.3+phase;
    float sweep=.19*sin(2.0*a+z*7.0+phase);
    if (outer) {
        float w=flow+.62*sin(2.0*flow+z*2.4)+sweep;
        float beam=sqr(wave(w));
        float cloud=wave(3.0*a+2.0*sweep-z*10.0-phase);
        float streak=wave(7.0*a+8.0*sweep+z*12.0+phase);
        float fil=sin(flow+.33*sin(3.0*a-z*6.0));
        float hair=strand(fil,.026,14.0*df);
        vec3 haze=mix(vec3(.038,.025,.12),vec3(.12,.28,.63),beam);
        haze*=.36+.32*cloud+.18*streak*farFade;
        vec3 arch=vec3(.15,.53,.82)*(.21*spot(fil,.22)+.41*hair);
        return .48*(haze+arch*farFade);
    }
    float band=sin(2.0*a+z*6.5-.9*sin(z*8.0+a)+phase);
    float trace=strand(band,.037,20.0*df);
    float echo=strand(band+.24,.013,20.0*df);
    float focus=sqr(wave(a-z*11.0+phase));
    vec3 pulse=mix(vec3(.03,.14,.40),vec3(.44,.20,.08),focus);
    return .46*farFade*(pulse*(.26*spot(band,.25)+.7*trace+.39*echo)+
           vec3(.03,.09,.23)*wave(3.0*a+z*1.7+phase));
}

// The simulation already positions, expands and fades every sheet of a
// detonation. The turbulence follows that same fade, even when paused.
float turbidity(vec2 q,float px) {
    mat2 oct=mat2(1.76,1.28,-1.28,1.76);
    float result=.5;
    float gain=.54;
    for (int i=0;i<4;++i) {
        result+=gain*(drift(q)-.5)*(1.0-smoothstep(.42,1.12,px));
        q=oct*q+vec2(.76,8.21);
        gain*=.56;
        px*=2.18;
    }
    return result;
}

vec3 detonation(vec2 p,float layer) {
    float px=max(.0001,max(length(dFdx(p)),length(dFdy(p))));
    float r=length(p);
    float edge=1.0-smoothstep(.81,.996,r);
    float energy=dot(tint.rgb,vec3(.299,.587,.114));
    vec3 ice=vec3(.24,.73,1.0);
    vec3 hot=vec3(1.0,.36,.046);
    vec3 core=vec3(1.0,.875,.66);
    if (layer>17.5) {
        float h=length(vec2(dFdx(p.y),dFdy(p.y)));
        float trace=strand(p.y,.009,h)+.23*strand(p.y,.051,h);
        float spread=.45*spot(r,.38)+.19*spot(r,.67);
        return edge*(core*trace*spot(p.x,.58)*.62+vec3(.98,.66,.54)*spread);
    }
    if (layer>16.5) {
        return edge*(.85*core*spot(r,.35)+.32*hot*spot(r,.71));
    }
    if (layer>15.5) {
        // Narrow points interpolate into a strip across two pairs of
        // triangles. Fade all sides, including the end against the hull.
        float taper=1.0-smoothstep(.72,.999,abs(p.y));
        float dx=max(.001,length(vec2(dFdx(p.x),dFdy(p.x))));
        return taper*(.69*core*strand(p.x,.14,dx)+.37*hot*strand(p.x,.46,dx));
    }
    if (layer>14.5) {
        float glint=strand(p.x,.08,px)+strand(p.y,.08,px);
        return edge*(.88*core*spot(r,.29)+.23*ice*spot(r,.65)+.23*core*glint);
    }
    float offset=1.0-energy;
    float fog=turbidity(p*(4.6+1.44*offset)+vec2(.34,-.71)*offset,px*6.0);
    float curl=fog-.5;
    if (layer>13.5) {
        float heat=1.0-smoothstep(.01,.82,r+curl*.67);
        float rim=strand(r+curl*.25-.44,.104,px);
        return edge*(mix(hot,core,heat*heat)*heat*(.46+.45*fog)+hot*.18*rim);
    }
    if (layer>12.5) {
        float a=atan(p.y,p.x+.00001);
        float spoke=sqr(sqr(wave(a*8.0+.36*sin(a*3.0)+2.1*curl)));
        float ray=.48*spoke*spot(r-.53,.26)*(1.0-smoothstep(.06,.16,px));
        return edge*(core*spot(r,.39)*.68+hot*ray);
    }
    if (layer>11.5) {
        float flash=spot(r+curl*.17,.59);
        float flare=strand(p.y+.04*curl,.023,px)*spot(p.x,.65);
        return edge*(core*(flash*.61+.48*flare)+hot*.18*spot(r,.77));
    }
    if (layer>10.5) {
        float radius=r-.821+curl*.09;
        float front=strand(radius,.012,px)+.34*strand(radius+.052,.008,px);
        float sheath=spot(radius+.08,.126)*(.33+fog*.37);
        return edge*ice*(front*(.22+.68*fog)+sheath*.44);
    }
    float d=r+.27*curl;
    float heat=1.0-smoothstep(.12,.78,d);
    float rim=strand(d-.64,.084,px);
    float cloud=smoothstep(.25,.68,fog);
    vec3 flame=mix(vec3(.94,.16,.022),core,heat*heat);
    return edge*(flame*(.51+.65*cloud)*heat+hot*rim*(.29+.54*cloud));
}

// The underlying 3D mesh keeps its own depth and silhouette. Use the
// screen plane for the emission field to avoid visible UV sector seams.
vec3 wavefront(vec2 p,bool shell) {
    float px=max(.0002,max(length(dFdx(p)),length(dFdy(p))));
    float r=length(p);
    float energy=dot(tint.rgb,vec3(.299,.587,.114));
    float fade=1.-smoothstep(.926,.994,r);
    float eddy=turbidity(9.*p+vec2(-.3,1.9)*energy,px*9.);
    float cloud=turbidity(22.*p-vec2(2.7,.48)*energy,px*22.);
    if (shell) {
        float d=r-.915+.049*(eddy-.5);
        float rim=strand(d,.012,px)+.52*strand(d+.037,.0049,px);
        float wall=spot(d+.043,.088)*(.23+.77*cloud);
        vec3 glow=vec3(.076,.37,.93)*wall*.96;
        return fade*(glow+vec3(.44,.87,1.18)*rim*(.46+.82*eddy));
    }
    float d=r-.831+.123*(eddy-.5)+.07*(cloud-.5);
    float rim=strand(d,.021,px)+.33*strand(d+.124,.012,px);
    float wall=spot(d+.063,.132)*(.56+.86*cloud);
    vec3 heat=mix(vec3(1.,.21,.029),vec3(1.18,.84,.34),smoothstep(.27,.86,eddy));
    return fade*(heat*wall+vec3(1.16,.76,.37)*rim);
}

// A pair of channel rails with bolted chevrons and amber clearance lamps.
// The vertical chart repeats, including across negative tile boundaries.
vec4 truss(vec2 uv) {
    float x=uv.x;
    float y=fract(uv.y*2.);
    float aa=clamp(length(fwidth(vec2(x,uv.y*2.))),.001,.04);
    float rail=abs(abs(x-.5)-.436);
    float brace=abs(abs(x-.5)-.405*abs(2.*y-1.))*.75;
    float strap=min(y,1.-y);
    float seam=abs(y-.5);
    float joint=min(max(abs(x-.5)-.114,seam-.095),max(rail-.106,strap-.083));
    float edge=min(min(rail-.056,strap-.038),min(brace-.042,joint));
    float a=1.-smoothstep(-aa*.6,aa*.6,edge);
    if (a<.04) discard;
    vec3 plate=vec3(.25,.35,.42)+vec3(.24,.29,.29)*smoothstep(-.025,-.008,edge);
    plate+=vec3(.19,.27,.31)*spot(rail-.037,.011);
    plate*=1.-.64*spot(rail,.017);
    float rivet=length(vec2(abs(x-.5)-.072,seam-.047));
    plate+=vec3(.28,.33,.35)*spot(rivet,.016);
    vec3 metal=plate*(.24+1.62*tint.rgb);
    float lamp=spot(abs(x-.5),.058)*spot(y-.5,.019);
    metal+=vec3(1.54,.67,.09)*lamp;
    return vec4(metal,a*tint.a);
}

// The square Alpha Starbase screen repeats in both directions. Keep the
// center open for ships crossing behind the two slotted diagonal webs.
vec4 lattice(vec2 uv) {
    vec2 p=abs(fract(uv)-.5);
    float aa=clamp(fwidth(uv.x)+fwidth(uv.y),.001,.042);
    float rail=.5-max(p.x,p.y);
    float web=abs(p.x-p.y)*.7071;
    float hub=length(p);
    float edge=min(rail-.034,min(web-.025,hub-.071));
    float cov=1.-smoothstep(-aa*.55,aa*.55,edge);
    if (cov<.04) discard;
    vec3 metal=vec3(.235,.308,.371)*(1.-.5*spot(web,.011));
    metal+=vec3(.245,.291,.32)*(spot(rail-.024,.006)+spot(web-.017,.006));
    metal*=.28+1.55*tint.rgb;
    float lock=1.-smoothstep(.056,.061,hub);
    metal=mix(metal,vec3(.13,.18,.24),lock);
    metal+=vec3(.65,.31,.04)*(spot(hub-.048,.008)+spot(rail-.017,.004));
    metal+=vec3(.48,.92,1.06)*spot(hub,.021);
    return vec4(metal,cov*tint.a);
}

void main() {
    if (optic.x>20.5) {
        vec2 uv=chart.xy/max(chart.z,1.0e-10);
        if (optic.x>24.5) {
            // Preserve a visible flare through the original draw footprint
            // if the replacement hull or its nozzle fit was rejected.
            float r=length(2.*uv-1.);
            vec3 glow=vec3(.16,.58,1.)*spot(r,.50)+vec3(.88,.90,1.)*spot(r,.21);
            gl_FragColor=vec4(glow*tint.rgb*tint.a*(1.-smoothstep(.68,.98,r)),0.);
        } else if (optic.x>23.5) {
            vec2 p=2.*abs(fract(uv)-.5);
            float d=max(p.x-.61,0.)*2.3;
            float halo=exp(-4.1*d*d-4.3*p.y*p.y);
            float stripe=spot(p.y,.095)*spot(d,.26);
            vec3 glow=vec3(.42,.67,.95)*halo+vec3(1.,.88,.66)*stripe;
            gl_FragColor=vec4(glow*tint.rgb*tint.a,0.);
        } else if (optic.x>22.5) {
            gl_FragColor=lattice(uv);
        } else if (optic.x>21.5) {
            gl_FragColor=truss(uv);
        } else {
            vec2 p=(uv-vec2(.5,.5))*vec2(1.,.94);
            float r=length(p);
            float a=.84*spot(r,.118)+.19*spot(r,.231);
            if (a<.04) discard;
            vec3 dust=mix(vec3(.42,.72,1.08),vec3(1.45,1.53,1.61),spot(r,.109));
            gl_FragColor=vec4(dust*tint.rgb,a*tint.a);
        }
        return;
    }
    if (optic.x>18.5) {
        vec3 glow=wavefront((screen-optic.yz)/max(1.,optic.w),optic.x<19.5);
        gl_FragColor=vec4(.5*glow*tint.rgb*tint.a,0.);
        return;
    }
    vec2 uv=chart.xy/max(chart.z,1.0e-10);
    if (optic.x>9.5) {
        vec3 burst=detonation(2.0*uv-1.0,optic.x);
        gl_FragColor=vec4(burst*tint.rgb*tint.a*.50,0.0);
        return;
    }
    if (optic.x>8.5) {
        vec2 p=(2.0*uv-1.0)*vec2(1.0,1.21);
        float px=max(.001,length(vec2(dFdx(p.x),dFdy(p.x))));
        float tip=strand(p.x,.17,px)*spot(p.y+.26,.39);
        float tail=strand(p.x,.33,px)*spot(p.y,.56);
        vec3 glimmer=vec3(.81,.92,1.0)*tip+vec3(.26,.54,.92)*tail*.63;
        gl_FragColor=vec4(glimmer*tint.rgb*tint.a*.49*(1.0-smoothstep(.73,.98,abs(p.y))),0.0);
        return;
    }
    if (optic.x>6.5) {
        vec3 tunnel=passage(uv,optic.y,optic.x<7.5);
        gl_FragColor=vec4(tunnel*tint.rgb*tint.a*.5,0.0);
        return;
    }
    vec2 p=2.0*uv-1.0;
    float r=length(p);
    float px=max(.00002,max(length(dFdx(p)),length(dFdy(p))));
    float angle=atan(p.y,p.x+.000001);
    vec3 lamp;
    if (optic.x<1.5) lamp=veil(p,r,px,angle,optic.y);
    else if (optic.x<2.5) lamp=beacon(p,r,px,angle,optic.y);
    else if (optic.x<3.5) lamp=glint(p,px);
    else if (optic.x<4.5) lamp=mote(p,px);
    else lamp=solar(p,r,px,angle,optic.x<5.5);
    gl_FragColor=vec4(lamp*tint.rgb*tint.a*.50,0.0);
}
)glsl";
} // namespace aurora
