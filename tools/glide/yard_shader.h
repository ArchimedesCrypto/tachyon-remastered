// SPDX-License-Identifier: LGPL-2.1-or-later
// Rolled steel, worn safety paint and recessed work lamps, in UV space.
// The vertex program is shared with the gate. Launch variants share a value-noise lattice.
#pragma once
namespace yard {
constexpr const char* shadowFragment=R"glsl(#version 120
uniform sampler2D penumbra;
varying vec3 chart;
void main() {
    vec2 p=chart.xy/max(chart.z,1.e-9);
    vec2 shadow=texture2D(penumbra,clamp(p,.001,.999)).rg;
    gl_FragColor=vec4(.004,.009,.016,.46*shadow.r+.24*shadow.g);
}
)glsl";
constexpr const char* fragment=R"glsl(#version 120
#ifdef LAUNCH_ROLE
const int role=LAUNCH_ROLE;
uniform sampler2D noiseTex;
#else
uniform int role;
#endif
varying vec3 chart,ray,illum;
const vec3 white=vec3(.758,.742,.672);
const vec3 grey=vec3(.439,.442,.427);
const vec3 steel=vec3(.246,.257,.263);
const vec3 iron=vec3(.133,.139,.137);
const vec3 tar=vec3(.037,.038,.035);
const vec3 gold=vec3(.704,.553,.167);
const vec3 rust=vec3(.496,.233,.113);
const vec3 lampWhite=vec3(.884,.826,.703);
const vec3 amber=vec3(.954,.688,.238);
float grain(vec2 cell) {
    vec3 n=fract(cell.xyx*vec3(.1731,.1327,.1867));
    n+=dot(n,n.yxz+23.427);
    return fract((n.x+n.z)*n.y);
}
float strip(float d,float w,float a) {
    float b=max(w,a);
#ifdef LAUNCH_ROLE
    // Linear edge ramp shares the reciprocal across parallel seams.
    return (w/b)*clamp(.5+(b-abs(d))/a,0.,1.);
#else
    return (w/b)*(1.-smoothstep(b-.64*a,b+.64*a,abs(d)));
#endif
}
float box(vec2 p,vec2 halfsize,float bevel,float aa) {
    vec2 q=abs(p)-halfsize;
    float d=max(max(q.x,q.y),.707107*(q.x+q.y+bevel));
#ifdef LAUNCH_ROLE
    return clamp(.5-.69*d/aa,0.,1.);
#else
    return 1.-smoothstep(-aa,aa,d);
#endif
}
float cycle(float t) { return fract(t+.5)-.5; }
float bell(vec2 p) { return exp(-dot(p,p)); }
float fog(vec2 p) {
#ifdef LAUNCH_ROLE
    // Align texel centers with integer lattice points.
    vec3 values=texture2D(noiseTex,(p+.5)/256.).rgb;
    return p.x<248. ? values.r : p.x<496. ? values.g : values.b;
#else
    vec2 i=floor(p);
    vec2 f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(grain(i),grain(i+vec2(1.,0.)),f.x),
               mix(grain(i+vec2(0.,1.)),grain(i+vec2(1.)),f.x),f.y);
#endif
}

// One repeat is a complete 256-texel pad. The surround closes toward
// the near end. Paint and joints follow the chart, independent of the camera.
vec3 landingPad(vec2 uv,float aa,float wear,bool hub) {
    vec2 q=uv*256.;
    float px=aa*256.;
    float edge=abs(q.x-128.)+.34*q.y-117.;
    float deck=(1.-smoothstep(-px,px,edge))*strip(q.y-127.,119.,px);
    vec3 outside=hub ? vec3(.425,.30,.065) : vec3(.136,.13,.124);
    vec3 floorPaint=hub ? vec3(.33,.335,.278) : vec3(.354,.343,.333);
    vec3 c=mix(outside,floorPaint,deck);
    c*=1.-.36*strip(edge-2.,1.4,px);
    // Stagger the slab joints and let grime collect against the lip.
    float row=floor((q.y+8.)/47.);
    float seam=max(strip(cycle((q.y+8.)/47.)*47.,.42,px),
                   strip(cycle(q.x/61.+.31*row)*61.,.34,px));
    c*=1.-.29*seam-.14*exp(-abs(edge)*.19);
    float r=length(q-vec2(128.,146.));
    float ring=max(strip(r-56.,1.65,px),strip(r-36.,1.55,px));
    float lead=strip(q.x-129.,1.65,px)*strip(q.y-51.,38.,px);
    float tail=strip(q.x-128.,1.18,px)*strip(q.y-220.,17.,px);
    float turn=strip(q.y-67.,.94,px)*strip(q.x-172.,43.,px);
    float spur=strip(q.x-192.,.88,px)*strip(q.y-43.,23.,px);
    float approach=max(max(lead,tail),.52*max(turn,spur));
    c=mix(c,vec3(.88,.865,.81),max(ring,approach)*wear);
    if (hub) {
        float pool=bell((uv-vec2(.64,.29))*vec2(3.7,3.1));
        c*=.64+.86*pool;
        c+=vec3(.13,.08,.008)*pool;
    }
    return c;
}

// Hangar surfaces are matte. Keep the game's vertex light and avoid
// the specular, repeating service panels and lamps of the exterior yards.
vec3 hangar(vec2 chartUV) {
    vec2 uv=fract(chartUV), p=uv-.5, a=abs(p);
    float aa=max(.0001,.65*max(fwidth(chartUV.x),fwidth(chartUV.y)));
    float fine=1.-smoothstep(.004,.034,aa);
    float dirt=fog(uv*vec2(15.,8.));
    float scuff=fog(uv*vec2(53.,137.));
    float wear=.86-.46*fine*smoothstep(.52,.81,scuff);
    float patina=.92+.15*(dirt-.5)+fine*(.19*(scuff-.5)+.09*(grain(floor(uv*840.))-.5));
    vec3 c=steel;
    float rim=box(p,vec2(.47),.066,aa)-box(p,vec2(.413),.061,aa);
    float bolts=strip(length(a-vec2(.437)),.016,aa);
    float r=length(p);
    if (role==1 || role==20) {
        c=landingPad(uv,aa,wear,role==20);
    } else if (role==2) { // sloped plating
        float joint=strip(p.y+.16*p.x-.12,.006,aa);
        c=vec3(.59,.58,.57)-.18*joint-.12*strip(a.x-.46,.012,aa);
    } else if (role==3) { // paired load-bearing flanges
        c=vec3(.42,.345,.246)+.32*strip(a.x-.19,.056,aa);
        c-=.22*strip(a.x-.26,.014,aa);
    } else if (role==4 || role==43) { // gray and bright door edging
        c=role==4 ? vec3(.405)-.21*strip(p.y+.45,.05,aa) :
                    vec3(.29)+.49*strip(p.y+.077,.19,aa);
        c-=.085*strip(a.y-.37,.009,aa);
    } else if (role==5) { // heavy beveled frame
        c=vec3(.49)+.17*box(p,vec2(.405),.094,aa)+.23*rim;
        c-=.18*strip(a.x-.36,.009,aa);
    } else if (role==42 || role==58) { // Sol and Hub door leaves
        c=role==42 ? vec3(.29,.284,.268) : vec3(.55,.55,.50)-.29*smoothstep(.24,.47,p.y);
        c+=.095*rim-.17*strip(p.x,.009,aa);
        c-=.085*strip(a.y-.265,.006,aa);
        c-=.14*box(a-vec2(.064,.024),vec2(.022,.092),.01,aa);
    } else if (role==44 || role==45 || role==56 || role==57) {
        bool cap=role==44 || role==57;
        float sheen=bell(vec2(p.x*4.6,cap ? uv.y*2.5 : 0.));
        float rib=cap ? r-.358 : a.y-.326;
        c=vec3(.234+.49*sheen+.11*strip(rib,.029,aa)-.17*strip(rib-.033,.008,aa));
        if (cap) c-=.15*strip(r-.115,.021,aa);
        if (role>=56) c*=.59;
    } else if (role==46 || role==47) { // recessed lower bays and access hatch
        float inset=box(p,vec2(.39,.402),.07,aa);
        c=vec3(.56)-.31*inset+.09*rim;
        if (role==46) c+=.29*strip(p.x,.236,aa)*inset;
        else c-=.14*strip(p.x,.009,aa)*inset;
    } else if (role==23) { // JCRATE06 in both palettes
        c=vec3(.421,.342,.155)+vec3(.21,.185,.098)*max(rim,strip(a.y-.18,.045,aa));
        c-=.13*strip(a.x-.32,.012,aa);
    } else if (role==21 || role==22) {
        c=vec3(.24,.247,.218)+.072*rim;
        if (role==22) {
            c*=.47;
            c+=vec3(.26,.28,.24)*bell((p-vec2(0.,.12))*4.);
            c-=.06*strip(p.x,.016,aa);
        }
    } else if (role==24 || role==25 || role==49) {
        float lip=role==24 ? a.x : a.y;
        c=vec3(.19,.20,.18)+.084*strip(lip-.23,.051,aa);
        if (role==49) c=mix(vec3(.075),vec3(.32,.27,.15),max(rim,smoothstep(.1,.3,p.y)));
    } else if (role==26) { // pillar foot
        c=vec3(.26)+.095*rim-.16*box(p,vec2(.303,.36),.12,aa);
        c+=.083*strip(p.x,.052,aa);
    } else if (role==48) { // round vent
        c=vec3(.21)+.13*strip(r-.39,.031,aa);
        c-=strip(r,.34,aa)*(.08+.095*strip(cycle(p.y*13.),.26,13.*aa));
    } else if (role==50) {
        c=vec3(.52,.36,.075)*(1.-.38*rim);
    } else if (role==51 || role==53) { // ramp panel and twin stair treads
        float tread=cycle(uv.y*2.);
        c=role==51 ? vec3(.29)-.14*strip(a.x-.31,.015,aa) :
                     vec3(.145)+.14*smoothstep(-.36,.42,tread)+.105*strip(tread-.41,.044,2.*aa);
    } else if (role==54 || role==59 || role==60) {
        float axis=role==59 ? p.y : p.x;
        c=vec3(.074,.079,.067)+.058*strip(abs(axis)-.26,.047,aa);
        if (role==60) c+=.08*strip(p.y+.21,.083,aa);
    } else if (role==55 || role==61) {
        c=vec3(.19,.19,.167)+.16*strip(r-.36,.044,aa);
        if (role==55) c+=vec3(.25,.27,.22)*bell(p*vec2(4.,2.));
        else c+=vec3(.16,.093,.01)*strip(r-.25,.05,aa);
    } else if (role==52) {
        c=vec3(.31)+.59*box(p,vec2(.414),.05,aa);
    } else if (role==62) {
        // Recessed phosphor display with a small scope and status bars.
        float glass=box(p,vec2(.44,.393),.03,aa);
        vec2 scope=(p-vec2(-.175,.04))*vec2(2.,1.);
        float trace=strip(length(scope)-.204,.008,2.*aa);
        float crosshair=max(strip(scope.x,.005,2.*aa),strip(scope.y,.005,aa));
        trace+=.58*crosshair*strip(length(scope),.24,2.*aa);
        float row=floor((p.y+.15)*12.);
        float bars=strip(cycle(p.y*12.),.135,aa*12.)*strip(p.y-.04,.19,aa);
        bars*=strip(p.x-.178,.08+.056*grain(vec2(row,4.)),aa);
        float header=strip(p.y+.25,.014,aa)*strip(p.x,.36,aa);
        c=vec3(.115,.14,.12)+glass*(vec3(.054,.211,.068)+
          vec3(.18,.39,.18)*max(header,max(bars,trace))*fine);
    }
    c*=patina;
    if (role!=1 && role!=20) c*=1.-.39*bolts*fine;
    return c*(.72+.61*clamp(dot(illum,vec3(.25,.63,.12)),0.,1.));
}

void main() {
    vec2 uv=chart.xy/max(chart.z,1.e-9);
    if (role<=5 || (role>=20 && role<=26) || role>=42) {
        gl_FragColor=vec4(.5*hangar(uv),1.);
        return;
    }
    vec3 pos=vec3((ray.x-320.)/686.21,(240.-ray.y)/686.21,-1.)/max(ray.z,1.e-7);
    vec3 eye=-normalize(pos);
    vec3 crossArea=cross(dFdx(pos),dFdy(pos));
    vec3 n=crossArea*inversesqrt(max(1.e-30,dot(crossArea,crossArea)));
    if (dot(n,eye)<0.) n=-n;
    bool walkway=role==6 || role==7;
    bool interior=role<=9 || role==27;
    bool portal=role==9;
    bool apartment=role==11 || role==15;
    bool pipe=role==12 || role==16 || role==18;
    bool fighter=role>=17 && role<=19;
    vec2 tiles=role==40 ? vec2(2.,3.) : role==41 ? vec2(4.,2.) :
               role==37 ? vec2(3.,2.) : role==38 ? vec2(3.,4.) :
               role==39 ? vec2(1.) : role==27 ? vec2(8.,10.) : role==28 ? vec2(2.,5.) :
               role==29 || role==33 ? vec2(1.) : role==30 ? vec2(5.,4.) :
               role==31 ? vec2(4.,5.) : role==32 ? vec2(4.,1.) :
               role==34 ? vec2(7.,6.) : role==35 ? vec2(3.,2.) : role==36 ? vec2(2.,2.) :
               role==8 ? vec2(5.,4.) :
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
    vec3 base=portal ? vec3(132.,120.,108.)/255. :
              role==6 ? vec3(12.,20.,28.)/255. : role==7 ? vec3(56.,68.,76.)/255. :
              role==8 ? vec3(132.,128.,128.)/255. :
              role==10 || role==14 ? mix(white,grey,.29) :
              apartment ? steel : pipe ? iron : grey;
    // Preserve the fighter's oxide paint and blue-grey inserts.
    if (fighter) base=role==17 ? vec3(.735,.185,.07) :
                      role==18 ? vec3(.086,.137,.181) : vec3(.195,.305,.401);
    if (role>=27 && role<=36) {
        base=role==27 ? vec3(.252,.253,.244) : role==28 ? vec3(.186,.19,.183) :
             role==30 ? vec3(.514,.581,.593) : role==31 ? vec3(.627,.636,.592) :
             role==34 ? vec3(.487,.368,.219) : role==35 ? vec3(.49,.491,.449) :
             role==36 ? vec3(.358,.299,.248) : vec3(.16,.192,.224);
    }
    if (role==37) base=vec3(.294,.371,.408);
    if (role==38) base=vec3(.14,.191,.238);
    if (role==39) base=vec3(.486,.304,.141);
    if (role==40) base=vec3(.306,.382,.416);
    if (role==41) base=steel;
    float polished=role==27 ? .19 : pipe ? .37 : .24;
    vec3 emit=vec3(0.);
    vec3 paint=base*(1.+(seed-.5)*.28*fine);

    // Chamfered service panels. A shadow sits on the lower edge, with a
    // chamfer on the upper. Marks fade out before the pattern undersamples.
    float label=box(p-vec2(.24,.342),vec2(.106,.017),.009,aa)*tiny;
#ifdef LAUNCH_ROLE
    // The panel center has no hardware except for the stencilled label.
    if (max(abs(p.x),abs(p.y))>.38-2.*aa || label>0.)
#endif
    {
        float panel=box(p,vec2(.486),.043,aa);
        float litEdge=box(p-vec2(.003,.006),vec2(.478),.042,aa);
        float frame=box(p,vec2(.460),.04,aa);
        paint=mix(paint,tar*.7+(paint-tar*.7)*panel+.13*(panel-litEdge)+
                  .056*(litEdge-frame),fine);
        vec2 stud=abs(p)-vec2(.414,.40);
        if (max(abs(stud.x),abs(stud.y))<.027+2.*aa) {
            float bolt=strip(length(stud),.018,aa);
            float washer=strip(length(stud)-.021,.004,aa);
            paint+=grey*(.32*washer+.17*strip(length(stud+vec2(.003)),.008,aa))*tiny;
            paint*=1.-.82*tiny*bolt;
        }
        float seam=strip(abs(p.y)-.426,.004,rate.y);
        paint+=.044*seam*tiny;
        float notches=strip(cycle(p.x*31.),.24,31.*rate.x);
        paint=mix(paint,white,label*notches);
    }
    float cut=box(p,vec2(.336,.272),.089,aa);
    float inner=box(p,vec2(.316,.252),.08,aa);
    float vent=strip(cycle(12.*p.x+.16*p.y),.37,12.*rate.x);
    float lit=strip(cycle(12.*p.x+.16*p.y-.225),.095,12.*rate.x);

    // Let the plate show through rubbed paint. Retain average coverage at distance.
    float coverage=.78;
    if (walkway || portal || role==8 || role==27) {
#ifdef LAUNCH_ROLE
        float scuff=texture2D(noiseTex,(uv*39.+vec2(83.5,.5))/256.).a*.58+
                    fog(uv*147.)*.42;
#else
        float scuff=fog(uv*39.)*.58+fog(uv*147.)*.42;
#endif
        coverage+=fine*(.19-.65*smoothstep(.48,.72,scuff));
    }
    if (role==40) {
        // A split service mast with ceramic covers and paired marker lamps.
        float rib=abs(p.x)-.31;
        float channel=box(p,vec2(.254,.41),.076,aa);
        float inset=box(p,vec2(.196,.373),.053,aa);
        float ladder=strip(cycle(p.y*8.),.14,rate.y*8.);
        float cover=box(p-vec2(0.,.071),vec2(.123,.266),.039,aa);
        float stripe=strip(abs(t.x)-.454,.026,footprint.x);
        paint=mix(paint,iron,channel*fine);
        paint=mix(paint,tar+grey*ladder*.44,inset*fine);
        paint=mix(paint,grey,cover*fine);
        paint=mix(paint,white,strip(rib,.024,rate.x)*fine);
        paint=mix(paint,rust,stripe*broad);
        float slit=box(vec2(rib,p.y-.308),vec2(.037,.083),.022,aa);
        emit+=lampWhite*(.94*slit+.11*bell(vec2(rib,p.y-.308)*8.))*fine;
        emit+=amber*box(t,vec2(.127,.019),.013,max(footprint.x,footprint.y))*broad;
    } else if (role==41) {
        // Recessed light cells behind angled baffles, visible from below.
        float socket=box(p,vec2(.433,.418),.115,aa);
        float lens=box(p,vec2(.377,.327),.105,aa);
        float blade=strip(cycle(p.x*9.+p.y),.107,rate.x*9.+rate.y);
        float edge=strip(abs(p.y)-.355,.016,rate.y);
        float clips=strip(abs(p.x)-.204,.052,rate.x);
        paint=mix(paint,tar,socket*fine);
        paint=mix(paint,steel,lens*fine);
        paint=mix(paint,gold,edge*clips*fine);
        vec3 lamp=mix(amber,lampWhite,seed);
        emit+=lamp*(.036*broad+(.32-.21*blade)*lens*fine);
    } else if (role==37) {
        // Insulated freight bays with impact strips and recessed locking bars.
        float lock=box(p,vec2(.396,.344),.079,aa);
        float door=box(p,vec2(.359,.302),.052,aa);
        float press=strip(cycle(p.x*8.),.133,8.*rate.x);
        float cap=strip(abs(t.y)-.392,.069,footprint.y);
        float mark=strip(abs(t.x)-.32,.042,footprint.x);
        vec3 enamel=mix(vec3(.357,.115,.038),vec3(.88,.438,.11),.49+.43*seed);
        paint=mix(paint,tar,lock*fine);
        paint=mix(paint,enamel*(1.-.28*press),door*fine);
        paint=mix(paint,white,cap*mark*broad);
        paint=mix(paint,steel,strip(t.y-.352,.016,footprint.y)*broad);
        emit+=amber*box(p-vec2(.23,-.19),vec2(.046,.017),.01,aa)*fine*.81;
    } else if (role==38) {
        float rib=strip(abs(p.y)-.328,.063,rate.y);
        float lips=strip(abs(p.y)-.295,.016,rate.y);
        float plate=box(p,vec2(.38,.209),.054,aa);
        float lamp=strip(p.y,.014,rate.y)*strip(p.x,.29,rate.x);
        paint=mix(paint,iron,plate*fine);
        paint=mix(paint,grey,rib*fine);
        paint=mix(paint,gold,lips*fine);
        emit+=lampWhite*lamp*.57*fine;
    } else if (role==39) {
        float wrap=strip(cycle(t.y*6.),.117,6.*footprint.y);
        paint=mix(paint,iron,wrap*broad);
        paint=mix(paint,white,strip(t.x,.036,footprint.x)*broad*.76);
    } else if (role==27) {
        // Flared launch guides with a dark blast track down the center.
        vec2 d=abs(t);
        float seamline=strip(d.x-.292,.021,footprint.x);
        float lamp=strip(cycle(t.y*11.),.149,footprint.y*11.);
        float boxedge=strip(d.x-.411,.008,footprint.x);
        float tread=strip(cycle(14.*t.y-9.*d.x),.24,14.*footprint.y+9.*footprint.x);
        float lane=strip(t.x,.257,footprint.x);
        float stop=strip(d.x-.352,.093,footprint.x)*strip(cycle(6.*t.y),.021,6.*footprint.y);
        paint*=.87+.27*lane-.17*bell(vec2(9.*t.x,0.));
        paint=mix(paint,tar,(seamline+boxedge)*broad);
        float curb=strip(d.x-.353,.036,footprint.x);
        paint=mix(paint,mix(tar,gold,tread),curb*coverage*fine);
        paint=mix(paint,white,stop*fine);
        paint=mix(paint,white,strip(d.x-.292,.006,footprint.x)*lamp*coverage*broad);
        emit+=amber*boxedge*strip(cycle(t.y*5.),.094,footprint.y*5.)*.57*broad;
    } else if (role==28) {
        // Gussets, tubular stays and a power raceway in a deep frame.
        float middle=box(p,vec2(.37,.388),.111,aa);
        float spread=abs(p.y)*.74;
        float crosspiece=strip(abs(p.x)-spread,.042,aa);
        float race=strip(abs(p.x)-.342,.031,rate.x);
        paint=mix(paint,tar+.056*vent,middle*fine);
        paint=mix(paint,grey,(crosspiece+race)*fine*.82);
        paint=mix(paint,iron,strip(abs(p.x)-spread-.015,.009,aa)*fine);
        paint=mix(paint,gold,strip(abs(t.x)-.453,.013,footprint.x)*broad);
        emit+=lampWhite*box(p,vec2(.043,.011),.004,aa)*fine;
    } else if (role==29) {
        float socket=box(t,vec2(.38,.27),.089,max(footprint.x,footprint.y));
        float glass=box(t,vec2(.339,.18),.061,max(footprint.x,footprint.y));
        float screen=strip(cycle(t.x*8.),.388,footprint.x*8.);
        paint=mix(paint,tar,socket*broad);
        paint=mix(paint,grey,glass*fine*.51);
        vec3 lamp=mix(amber,lampWhite,step(.32,seed));
        emit+=lamp*(glass*(.58+.24*screen)+.24*bell(t*vec2(4.,3.)))*broad;
    } else if (role==30) {
        // Two staggered banks of windows set into pale modular cladding.
        float socket=box(p,vec2(.414,.274),.06,aa);
        float lip=box(p,vec2(.436,.308),.067,aa);
        vec2 grille=vec2(cycle(6.*p.x),abs(p.y)-.125);
        float shade=strip(grille.x,.326,rate.x*6.)*strip(grille.y,.056,rate.y);
        float window=shade*strip(p.x,.377,rate.x);
        float occupancy=grain(cell*19.+floor(vec2(6.*p.x+.5,sign(p.y))));
        vec3 pane=mix(lampWhite,vec3(1.04,.776,.47),step(.43,occupancy));
        paint=mix(paint,iron,lip*fine);
        paint=mix(paint,tar+steel*.095,socket*fine);
        paint=mix(paint,grey,strip(abs(p.y)-.34,.013,rate.y)*.82*fine);
        paint=mix(paint,rust,strip(abs(t.y)-.452,.016,footprint.y)*broad);
        emit+=pane*(.16+.80*step(.41,occupancy))*window*fine;
        emit+=pane*.019*broad;
    } else if (role==31) {
        float face=box(p,vec2(.411,.428),.09,aa);
        float lip=box(p-vec2(.004,.027),vec2(.401,.394),.067,aa);
        float socket=box(p+vec2(.0,.115),vec2(.262,.164),.066,aa);
        float labelbox=box(p-vec2(.0,.265),vec2(.197,.038),.019,aa);
        paint+=.25*(face-lip)*fine;
        paint=mix(paint,steel,lip*fine*.29);
        paint=mix(paint,tar+iron*.63*vent,socket*fine);
        paint=mix(paint,mix(rust,white,step(.46,seed)),labelbox*fine);
        paint=mix(paint,gold,strip(t.x+.33,.029,footprint.x)*fine*.72);
        emit+=lampWhite*strip(abs(p.x)-.287,.008,rate.x)*strip(p.y+.107,.113,rate.y)*fine*.45;
    } else if (role==32) {
        float blade=cycle(36.*t.x);
        float fin=strip(blade,.365,36.*footprint.x);
        float warm=strip(blade+.374,.054,36.*footprint.x);
        float pins=strip(cycle(t.y*4.),.043,4.*footprint.y);
        float opening=strip(t.y,.377,footprint.y);
        paint=mix(paint,tar+.67*steel*fin,opening*broad);
        paint=mix(paint,grey,pins*fine*.68);
        emit+=amber*(warm*.68+.062)*opening*(1.-pins)*broad;
    } else if (role==33) {
        float rib=strip(abs(t.x)-.351,.076,footprint.x);
        float chip=strip(cycle(9.*t.y+2.*t.x),.216,9.*footprint.y+2.*footprint.x);
        float weld=strip(cycle(t.y*4.),.034,4.*footprint.y);
        paint=mix(paint,steel,rib*broad);
        paint=mix(paint,gold,rib*chip*fine*.65);
        paint=mix(paint,grey,weld*fine*.78);
        emit+=lampWhite*strip(abs(t.x)-.27,.01,footprint.x)*weld*fine*.5;
    } else if (role>=34 && role<=36) {
        // Discarded machinery. Jagged stacks of underplates surround winding
        // cables and burned cavities. Detail disappears in the distance.
        float heat=fog(uv*5.3+vec2(3.,.7));
        float ash=fog(uv*29.+heat);
        float soot=fog(uv*109.);
        float stain=smoothstep(.37,.67,.68*heat+.29*ash+.17*soot);
        float corrosion=smoothstep(.49,.68,.59*ash+.35*soot+.18*heat);
        vec3 weathered=mix(vec3(.176,.099,.067),vec3(.566,.249,.072),ash);
        float marks=strip(cycle(p.y*16.+p.x),.297,rate.y*16.+rate.x);
        float lug=strip(abs(p.x)-.367,.018,rate.x);
        float erosion=1.-.79*corrosion;
        float broken=step(.34,seed);
        if (role==34) {
            float door=box(p+vec2(.01,.025),vec2(.38,.31),.102,aa);
            float duct=box(p,vec2(.292,.234),.08,aa);
            float tubing=strip(abs(p.x)-.194,.048,rate.x);
            float rim=strip(abs(p.x)-.223,.009,rate.x);
            paint=mix(paint,iron,door*fine);
            paint=mix(paint,tar+iron*.68*marks,duct*fine);
            paint=mix(paint,grey,(tubing*.51+rim*.32)*fine*broken);
            paint=mix(paint,gold,strip(abs(t.y)-.231,.017,footprint.y)*erosion*fine*.84);
        } else if (role==35) {
            float slot=strip(p.x,.286,rate.x)*strip(p.y,.268,rate.y);
            paint=mix(paint,tar+.276*vent,slot*fine*.94);
            paint=mix(paint,iron,marks*lug*fine);
            paint=mix(paint,white,strip(p.y+.314,.027,rate.y)*fine*.56);
        } else {
            float sill=strip(abs(t.y)-.402,.028,footprint.y);
            float saw=strip(cycle(t.x*11.+t.y*1.94),.206,11.*footprint.x+1.94*footprint.y);
            paint=mix(paint,tar,sill*broad);
            paint=mix(paint,gold,sill*saw*fine);
            paint=mix(paint,grey,lug*fine);
        }
        paint=mix(paint,weathered,.58*stain+.31*corrosion);
        paint*=.57+.67*ash+.23*(soot-.5)*fine;
        paint=mix(paint,tar,.74*smoothstep(.58,.89,.4*heat+.48*ash+.32*soot)*broad);
        emit+=vec3(.33,.079,.026)*label*step(.79,seed);
    } else if (walkway) {
        float axis=(role==6) ? t.y : t.x;
        float along=(role==6) ? t.x : t.y;
        float axisAA=(role==6) ? footprint.y : footprint.x;
        float flowAA=(role==6) ? footprint.x : footprint.y;
        float edge=abs(axis)-.39;
        if (abs(axis)>.28-2.*axisAA) {
            float track=strip(edge,.046,axisAA);
            float repeat=cycle(along*12.);
            float grate=strip(repeat,.31,12.*flowAA);
            float bar=strip(cycle(along*48.),.12,48.*flowAA);
            float slash=strip(cycle(18.*along+17.*abs(axis)),.245,18.*flowAA+17.*axisAA);
            paint=mix(paint,vec3(32.,46.,59.)/255.,track*broad);
            paint=mix(paint,vec3(100.,100.,112.)/255.,track*grate*(.44+.56*bar)*fine);
            paint=mix(paint,mix(vec3(12.,20.,40.),vec3(40.,48.,52.),slash)/255.,strip(edge+.084,.018,axisAA)*coverage*fine);
        }
        if (role==6) {
            float window=box(p,vec2(.414,.19),.062,aa);
            float bezel=box(p,vec2(.46,.294),.094,aa);
            paint=mix(paint,tar,bezel*broad);
            paint=mix(paint,vec3(32.,52.,68.)/255.,window*broad);
            emit+=vec3(248./255.)*window*strip(p.y,.036,rate.y)*broad;
        } else {
            float arrows=strip(cycle(6.*along-.89*abs(axis)),.068,6.*flowAA)*
                         strip(axis,.114,axisAA);
            paint=mix(paint,vec3(100.,100.,112.)/255.,.58*arrows*coverage*fine);
            paint*=1.-.35*strip(abs(axis)-.183,.005,axisAA)*fine;
        }
    } else if (portal) {
        float border=max(footprint.x,footprint.y);
        if (max(abs(t.x),abs(t.y))>.30-border || abs(t.x)<.12+2.*border) {
            float gate=box(t,vec2(.46,.414),.129,border);
            float liner=box(t,vec2(.415,.373),.118,border);
            float seam=box(t,vec2(.395,.352),.11,border);
            paint=mix(paint,tar,(gate-seam)*broad);
            paint=mix(paint,grey,strip(abs(t.y)-.455,.017,footprint.y)*broad);
            float groove=strip(abs(t.x)-.014,.004,footprint.x);
            paint=mix(paint,iron,groove*broad);
            float grip=strip(abs(t.x)-.092,.019,footprint.x)*
                       strip(t.y,.131,footprint.y);
            paint=mix(paint,tar,grip*broad);
            paint=mix(paint,grey,(liner-seam)*broad);
            paint=mix(paint,vec3(204.,152.,28.)/255.,grip*coverage*fine);
            float latch=strip(abs(t.x)-.33,.036,footprint.x);
            emit+=lampWhite*latch*strip(abs(t.y)-.361,.005,footprint.y)*.74*fine;
        }
    } else if (apartment) {
        // Rows of glazed decks. Vary light by compartment.
        float recess=box(p,vec2(.453,.263),.043,aa);
        float window=box(p,vec2(.41,.157),.031,aa);
        float mullion=strip(cycle((p.x+.41)*6.),.085,rate.x*6.);
        vec3 glazing=mix(tar,steel,smoothstep(-.20,.17,p.y));
        paint=mix(paint,tar,recess*fine);
        paint=mix(paint,glazing,window*(1.-mullion)*fine);
        float lamp=grain(cell+vec2(floor((p.x+.41)*6.)*13.091,2.71));
        vec3 hue=mix(lampWhite,amber,step(.55,lamp));
        emit+=hue*(.17+.49*step(.47,lamp))*window*(1.-mullion)*fine;
        emit+=lampWhite*.031*(1.-fine);
        paint=mix(paint,white,.72*strip(abs(p.y)-.32,.038,rate.y)*fine);
    } else if (pipe || role==19) {
        float inset=box(p,vec2(.408,.393),.078,aa);
        float ribbon=strip(abs(p.y)-.35,.032,rate.y);
        paint=mix(paint,tar+grey*(.19*vent+.41*lit),inset*fine);
        paint=mix(paint,fighter ? vec3(.735,.185,.07) : gold,ribbon*.81*fine);
        emit+=lampWhite*strip(p.y,.019,rate.y)*cut*.70*fine;
    } else {
        paint*=1.-.41*(cut-inner)*fine;
        if (seed>.72) {
            paint=mix(paint,tar+iron*vent+grey*.17*lit,cut*fine);
            emit+=amber*box(p+vec2(.165,.183),vec2(.089,.021),.008,aa)*.80*fine;
        }
        float rail=abs(t.y)-.36;
        if (abs(rail)<.12+2.*footprint.y) {
            float lane=strip(rail,.062,footprint.y)*broad;
            float lip=strip(rail+.091,.009,footprint.y)*broad;
            float diagonal=strip(cycle(16.*t.x+8.*t.y),.24,16.*footprint.x+8.*footprint.y);
            vec3 stripe=fighter ? white : interior ? mix(tar,gold,diagonal*coverage) : steel;
            paint=mix(paint,stripe,.91*lane);
            paint=mix(paint,tar,lip);
            float panelLamp=strip(rail+.091,.004,footprint.y)*strip(cycle(6.*t.x),.29,6.*footprint.x);
            emit+=lampWhite*panelLamp*.42*broad;
        }
        if (fighter) {
            float badge=strip(abs(t.x)-.17,.023,footprint.x);
            paint=mix(paint,white,badge*strip(t.y,.18,footprint.y)*broad);
        }
    }

    vec3 key=normalize(vec3(-.47,.46,.77));
    float lambert=max(0.,dot(n,key));
#ifndef LAUNCH_ROLE
    float grazing=pow(max(0.,1.-abs(dot(n,eye))),3.6);
#else
    // Approximate the shallow grazing lobe. Keep the sharp highlight exact.
    float grazing=max(0.,1.-abs(dot(n,eye)));
    grazing=grazing*grazing*grazing*(.36+.64*grazing);
#endif
    float specular=pow(max(0.,dot(normalize(eye+key),n)),35.);
    float shade=clamp(dot(illum,vec3(.25,.63,.12)),0.,1.);
    vec3 bounce=vec3(.17,.177,.184)+shade*vec3(.54,.535,.514);
    vec3 color=paint*(bounce+vec3(.44,.428,.389)*lambert);
    color+=vec3(.94,.921,.87)*(polished*specular+.068*grazing);
    if (role>=6 && role<=9) {
        color=paint*(.36+.54*shade+.425*lambert);
        color+=vec3(.88,.94,1.)*(polished*specular+.068*grazing);
    }
    if (interior) {
        // Powder and brushed machining follow the grain of each panel. Kill
        // the high frequencies when the projected step is too small.
        float grit=(grain(floor(uv*vec2(144.,1216.)))-.5)*
                   (1.-smoothstep(.30,.87,max(footprint.x*144.,footprint.y*1216.)));
#ifdef LAUNCH_ROLE
        // Retain the cubic interpolation around the stain threshold.
        vec2 stainUV=uv*vec2(17.,6.);
        vec2 weight=smoothstep(vec2(0.),vec2(1.),fract(stainUV));
        float stain=texture2D(noiseTex,(floor(stainUV)+weight+.5)/256.).r;
        float coarse=texture2D(noiseTex,(uv*21.+.5)/256.).r;
        vec2 detail=texture2D(noiseTex,(uv*72.+.5)/256.).rg;
        float mottling=(coarse-.5)*.27+((uv.x<248./72. ? detail.r : detail.g)-.5)*.23*fine;
#else
        float stain=fog(uv*vec2(17.,6.));
        float mottling=(fog(uv*21.)-.5)*.27+(fog(uv*72.)-.5)*.23*fine;
#endif
        color*=1.-.29*smoothstep(.48,.81,stain)*broad;
        float wear=box(p,vec2(.437),.058,aa)-box(p,vec2(.408),.058,aa);
        float groove=strip(abs(p.y)-.39,.017,rate.y);
        color*=1.+mottling+.23*grit+.12*wear*fine-.14*groove*fine;
        if (role==7 || role==27) {
            // A pool of ceiling light on the bay floor with a broader
            // specular response than the painted safety rails.
            float spot=bell(t*vec2(3.24,3.71));
            float bleached=bell(vec2(abs(t.x)-.347,t.y+.08)*vec2(18.,4.));
            float reflection=bell((t-vec2(.02,.21))*vec2(4.,11.));
            if (role==7) {
                color*=.96+.34*spot+.13*bleached;
                color+=vec3(.045,.059,.078)*(bleached+reflection+.18*spot);
                // Keep a cool diffuse response on the shaded deck through mip transitions.
                color.b=max(color.b,color.r+17./255.);
            } else {
                color*=.57+.91*spot+.13*bleached;
                color+=vec3(.062,.059,.05)*bleached;
                color+=vec3(.071,.067,.054)*reflection*(.91+grit*.24);
                color+=vec3(.021,.021,.019)*spot;
            }
        } else if (role==8) {
            float lamp=bell((abs(p)-vec2(.21,.38))*vec2(4.8,6.9));
            float uplight=bell((t-vec2(.0,.38))*vec2(1.4,5.9));
            float sconce=box(abs(p)-vec2(.21,.38),vec2(.08,.01),.008,aa);
            color*=.59+.26*uplight+.26*lamp*fine;
            color+=vec3(.063,.057,.044)*lamp*fine;
            emit+=mix(lampWhite,amber,step(.85,seed))*sconce*fine*.44;
        } else if (portal) {
            float light=bell(vec2(abs(t.x)-.37,t.y)*vec2(8.,2.9));
            float grill=strip(cycle(26.*p.y),.235,26.*rate.y);
            color*=.62+.43*light;
            color+=lampWhite*light*.062;
            color=mix(color,tar,grill*strip(abs(t.x)-.09,.017,footprint.x)*fine);
        }
    }
    color+=emit;
    // The presentation step doubles the back buffer.
    vec3 over=max(vec3(0.),color-.70);
    gl_FragColor=vec4(.5*(min(color,vec3(.70))+.30*over/(over+.30)),1.);
}
)glsl";
} // namespace yard
