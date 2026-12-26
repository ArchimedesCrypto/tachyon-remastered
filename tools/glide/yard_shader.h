// SPDX-License-Identifier: LGPL-2.1-or-later
// Rolled steel, worn safety paint and recessed work lamps, in UV space.
// The vertex program is shared with the gate. No texture sampler is used.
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
uniform int role;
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
    return (w/b)*(1.-smoothstep(b-.64*a,b+.64*a,abs(d)));
}
float box(vec2 p,vec2 halfsize,float bevel,float aa) {
    vec2 q=abs(p)-halfsize;
    float d=max(max(q.x,q.y),.707107*(q.x+q.y+bevel));
    return 1.-smoothstep(-aa,aa,d);
}
float cycle(float t) { return fract(t+.5)-.5; }
float bell(vec2 p) { return exp(-dot(p,p)); }
float fog(vec2 p) {
    vec2 i=floor(p);
    vec2 f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(grain(i),grain(i+vec2(1.,0.)),f.x),
               mix(grain(i+vec2(0.,1.)),grain(i+vec2(1.)),f.x),f.y);
}

void main() {
    vec2 uv=chart.xy/max(chart.z,1.e-9);
    vec3 pos=vec3((ray.x-320.)/686.21,(240.-ray.y)/686.21,-1.)/max(ray.z,1.e-7);
    vec3 eye=-normalize(pos);
    vec3 crossArea=cross(dFdx(pos),dFdy(pos));
    vec3 n=crossArea*inversesqrt(max(1.e-30,dot(crossArea,crossArea)));
    if (dot(n,eye)<0.) n=-n;
    bool apron=role==1;
    bool walkway=role==2 || role==4 || role==6 || role==7;
    bool frontier=role>=20 && role<=26;
    bool interior=role<=9 || frontier || role==27;
    bool portal=role==5 || role==9;
    bool apartment=role==11 || role==15;
    bool pipe=role==12 || role==16 || role==18;
    bool fighter=role>=17 && role<=19;
    vec2 tiles=role==40 ? vec2(2.,3.) : role==41 ? vec2(4.,2.) :
               role==37 ? vec2(3.,2.) : role==38 ? vec2(3.,4.) :
               role==39 ? vec2(1.) : role==27 ? vec2(8.,10.) : role==28 ? vec2(2.,5.) :
               role==29 || role==33 ? vec2(1.) : role==30 ? vec2(5.,4.) :
               role==31 ? vec2(4.,5.) : role==32 ? vec2(4.,1.) :
               role==34 ? vec2(7.,6.) : role==35 ? vec2(3.,2.) : role==36 ? vec2(2.,2.) :
               role==20 ? vec2(10.,10.) : role==21 ? vec2(4.,2.) :
               role==22 || role==23 ? vec2(1.) : role==24 ? vec2(3.,2.) :
               role==25 ? vec2(2.,1.) : role==26 ? vec2(3.) :
               apron ? vec2(8.,8.) :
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
    vec3 base=apron ? steel*.84 : portal ? grey*.81 :
              role==2 || role==6 ? grey : role==4 ? iron : role==7 ? steel*.72 :
              role==3 || role==8 ? mix(steel,grey,.49) :
              role==10 || role==14 ? mix(white,grey,.29) :
              apartment ? steel : pipe ? iron : grey;
    // Preserve the fighter's oxide paint and blue-grey inserts.
    if (fighter) base=role==17 ? vec3(.735,.185,.07) :
                      role==18 ? vec3(.086,.137,.181) : vec3(.195,.305,.401);
    if (frontier) {
        base=role==20 ? vec3(.283,.277,.253) : role==21 ? vec3(.232,.229,.201) :
            role==23 ? vec3(.324,.291,.197) : role==24 ? vec3(.29,.291,.27) :
            role==26 ? vec3(.266,.259,.249) : vec3(.179,.214,.24);
    }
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
    float polished=apron || role==20 || role==27 ? .19 : pipe ? .37 : .24;
    vec3 emit=vec3(0.);
    vec3 paint=base*(1.+(seed-.5)*.28*fine);

    // Chamfered service panels. A shadow sits on the lower edge, with a
    // chamfer on the upper. Marks fade out before the pattern undersamples.
    float panel=box(p,vec2(.486),.043,aa);
    float litEdge=box(p-vec2(.003,.006),vec2(.478),.042,aa);
    float frame=box(p,vec2(.460),.04,aa);
    paint=mix(paint,tar*.7+(paint-tar*.7)*panel+.13*(panel-litEdge)+
              .056*(litEdge-frame),fine);
    vec2 stud=abs(p)-vec2(.414,.40);
    float bolt=strip(length(stud),.018,aa);
    float washer=strip(length(stud)-.021,.004,aa);
    paint+=grey*(.32*washer+.17*strip(length(stud+vec2(.003)),.008,aa))*tiny;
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

    // Let the plate show through rubbed paint. Retain average coverage at distance.
    float coverage=.78;
    if (apron || walkway || portal || role==3 || role==8 || role==20 || role==22 || role==27) {
        float scuff=fog(uv*39.)*.58+fog(uv*147.)*.42;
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
    } else if (role==20) {
        // Two chalk-white rings over a tyre-darkened, jointed deck.
        float pixel=max(footprint.x,footprint.y);
        float radius=length(t);
        float rings=max(strip(radius-.31,.009,pixel),strip(radius-.211,.011,pixel));
        float lane=strip(t.x,.009,footprint.x)*(1.-strip(t.y,.31,footprint.y));
        float curb=strip(abs(t.x)-.445,.028,footprint.x);
        float teeth=strip(cycle(15.*t.y+10.*abs(t.x)),.246,15.*footprint.y+10.*footprint.x);
        paint*=1.-.25*bell(vec2((radius-.272)*31.,0.));
        paint=mix(paint,mix(tar,gold,teeth),curb*coverage*fine);
        paint=mix(paint,white,max(rings,lane)*coverage*broad*panel);
    } else if (role==21) {
        // Modular service bays with light wells under chipped lacquer.
        vec2 a=abs(p);
        float recess=box(p,vec2(.38,.36),.106,aa);
        float well=box(p-vec2(0.,.069),vec2(.319,.224),.071,aa);
        float lamp=box(p-vec2(0.,.22),vec2(.243,.027),.018,aa);
        float diffuser=strip(cycle(p.x*17.),.303,17.*rate.x);
        float slots=strip(cycle(13.*p.y),.187,13.*rate.y);
        float bus=box(p+vec2(0.,.302),vec2(.232,.014),.01,aa);
        vec3 light=mix(amber,lampWhite,step(.81,seed));
        paint=mix(paint,iron,recess*fine);
        paint=mix(paint,tar+vec3(.094)*slots,well*fine);
        float power=step(.37,seed)*fine;
        paint+=light*(.25*bell((p-vec2(.0,.154))*vec2(4.,4.7)))*power;
        paint=mix(paint,grey,strip(a.x-.41,.011,rate.x)*.69*fine);
        emit+=light*(lamp*(.71+.32*diffuser)+.22*bus)*power;
    } else if (role==22) {
        float chamfer=strip(t.y,.349,footprint.y);
        float flag=strip(cycle(3.*t.x+1.54*t.y),.246,3.*footprint.x+1.54*footprint.y);
        float tape=strip(abs(t.y)-.408,.017,footprint.y);
        paint=mix(paint,tar,.68*broad);
        paint=mix(paint,gold,chamfer*flag*coverage*fine);
        paint=mix(paint,grey,tape*fine);
        emit+=amber*strip(abs(t.x)-.407,.031,footprint.x)*tape*fine;
    } else if (role==23) {
        vec2 a=abs(t);
        float rib=strip(a.x-.334,.036,footprint.x);
        float frame=strip(a.y-.366,.027,footprint.y);
        float label=box(t-vec2(.0,.151),vec2(.191,.054),.014,aa);
        float buckle=box(a-vec2(.341,.325),vec2(.074,.054),.013,aa);
        paint=mix(paint,tar+vec3(.056)*lit,cut*fine);
        paint=mix(paint,grey,max(frame,rib)*broad);
        paint=mix(paint,gold,buckle*broad);
        paint=mix(paint,white,label*fine);
        paint=mix(paint,white,strip(t.y+.178,.018,footprint.y)*strip(t.x,.149,footprint.x)*fine*.62);
    } else if (role==24) {
        float fold=strip(cycle(16.*t.y),.118,16.*footprint.y);
        float slat=strip(cycle(16.*t.y-.165),.103,16.*footprint.y);
        float edge=strip(abs(t.x)-.418,.036,footprint.x);
        float bracket=strip(abs(t.y)-.327,.038,footprint.y);
        paint*=1.-fold*.72*fine;
        paint+=grey*slat*.217*fine;
        paint=mix(paint,tar,edge*broad);
        emit+=amber*edge*bracket*.86*fine;
    } else if (role==25) {
        float cove=box(p,vec2(.384,.417),.102,aa);
        float pipe=strip(p.x,.049,rate.x);
        paint=mix(paint,tar+grey*.203*vent,cove*fine);
        paint=mix(paint,grey,pipe*fine*.65);
        emit+=amber*box(p,vec2(.229,.059),.027,aa)*fine*.71;
    } else if (role==26) {
        float girder=strip(abs(p.x)-.35,.063,rate.x);
        float plate=box(p,vec2(.248,.371),.062,aa);
        float chevron=strip(p.y-abs(p.x)+.11,.038,aa);
        paint=mix(paint,iron,girder*fine);
        paint=mix(paint,tar+grey*lit*.23,plate*fine);
        paint=mix(paint,gold,chevron*plate*fine*.61);
    } else if (apron) {
        // Europa apron, worn concentric stencils and two safety lanes.
        float dist=length(t);
        float edge=max(footprint.x,footprint.y);
        float ring=max(strip(dist-.329,.009,edge),strip(dist-.224,.01,edge));
        float marks=strip(t.x,.008,footprint.x)*(1.-strip(t.y,.329,footprint.y));
        float rail=abs(t.x)-.42;
        float bars=strip(cycle(14.*t.y+11.*abs(t.x)),.246,14.*footprint.y+11.*footprint.x);
        float zone=strip(rail,.018,footprint.x);
        paint=mix(paint,mix(tar,gold,bars),zone*coverage*fine);
        paint=mix(paint,white,max(ring,marks)*coverage*broad*panel);
        paint*=1.-.33*strip(rail+.05,.003,footprint.x)*fine;
    } else if (walkway) {
        float axis=(role==4 || role==6) ? t.y : t.x;
        float along=(role==4 || role==6) ? t.x : t.y;
        float axisAA=(role==4 || role==6) ? footprint.y : footprint.x;
        float flowAA=(role==4 || role==6) ? footprint.x : footprint.y;
        float edge=abs(axis)-.39;
        float track=strip(edge,.046,axisAA);
        float repeat=cycle(along*12.);
        float grate=strip(repeat,.31,12.*flowAA);
        float bar=strip(cycle(along*48.),.12,48.*flowAA);
        float slash=strip(cycle(18.*along+17.*abs(axis)),.245,18.*flowAA+17.*axisAA);
        paint=mix(paint,tar,track*broad);
        paint=mix(paint,steel,track*grate*(.44+.56*bar)*fine);
        paint=mix(paint,mix(tar,gold,slash),strip(edge+.084,.018,axisAA)*coverage*fine);
        if (role==6 || role==4) {
            float window=box(p,vec2(.414,.19),.062,aa);
            float bezel=box(p,vec2(.46,.294),.094,aa);
            paint=mix(paint,tar,bezel*broad);
            paint=mix(paint,steel,window*broad);
            emit+=lampWhite*window*strip(p.y,.036,rate.y)*.61*broad;
        } else {
            float arrows=strip(cycle(6.*along-.89*abs(axis)),.068,6.*flowAA)*
                         strip(axis,.114,axisAA);
            paint=mix(paint,white,.58*arrows*coverage*fine);
            paint*=1.-.35*strip(abs(axis)-.183,.005,axisAA)*fine;
        }
    } else if (portal) {
        float border=max(footprint.x,footprint.y);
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
        paint=mix(paint,gold,grip*coverage*fine);
        float latch=strip(abs(t.x)-.33,.036,footprint.x);
        emit+=lampWhite*latch*strip(abs(t.y)-.361,.005,footprint.y)*.74*fine;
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
        float lane=strip(rail,.062,footprint.y)*broad;
        float lip=strip(rail+.091,.009,footprint.y)*broad;
        float diagonal=strip(cycle(16.*t.x+8.*t.y),.24,16.*footprint.x+8.*footprint.y);
        vec3 stripe=fighter ? white : interior ? mix(tar,gold,diagonal*coverage) : steel;
        paint=mix(paint,stripe,.91*lane);
        paint=mix(paint,tar,lip);
        float panelLamp=strip(rail+.091,.004,footprint.y)*strip(cycle(6.*t.x),.29,6.*footprint.x);
        emit+=lampWhite*panelLamp*.42*broad;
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
    vec3 bounce=vec3(.17,.177,.184)+shade*vec3(.54,.535,.514);
    vec3 color=paint*(bounce+vec3(.44,.428,.389)*lambert);
    color+=vec3(.94,.921,.87)*(polished*specular+.068*grazing);
    if (interior) {
        // Powder and brushed machining follow the grain of each panel. Kill
        // the high frequencies when the projected step is too small.
        float grit=(grain(floor(uv*vec2(144.,1216.)))-.5)*
                   (1.-smoothstep(.30,.87,max(footprint.x*144.,footprint.y*1216.)));
        float stain=fog(uv*vec2(17.,6.));
        float mottling=(fog(uv*21.)-.5)*.27+(fog(uv*72.)-.5)*.23*fine;
        color*=1.-.29*smoothstep(.48,.81,stain)*broad;
        float wear=box(p,vec2(.437),.058,aa)-box(p,vec2(.408),.058,aa);
        float groove=strip(abs(p.y)-.39,.017,rate.y);
        color*=1.+mottling+.23*grit+.12*wear*fine-.14*groove*fine;
        if (apron || role==7 || role==20 || role==27) {
            // A pool of ceiling light on the bay floor with a broader
            // specular response than the painted safety rails.
            float spot=bell(t*vec2(3.24,3.71));
            float bleached=bell(vec2(abs(t.x)-.347,t.y+.08)*vec2(18.,4.));
            float reflection=bell((t-vec2(.02,.21))*vec2(4.,11.));
            color*=.57+.91*spot+.13*bleached;
            color+=vec3(.062,.059,.05)*bleached;
            color+=vec3(.071,.067,.054)*reflection*(.91+grit*.24);
            color+=vec3(.021,.021,.019)*spot;
        } else if (role==3 || role==8) {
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
    if (frontier) {
        // One warm key over the repair deck and unlit steel away from the work lights.
        float soot=clamp(.62*fog(uv*67.)+.38*fog(uv*183.),0.,1.);
        color*=vec3(.979,.953,.908)*(.93+.14*soot);
        if (role==20) {
            color+=vec3(.136,.068,.024)*bell((t-vec2(.163,-.07))*vec2(4.2,6.1));
            color+=vec3(.044,.042,.038)*bell((t-vec2(-.289,.14))*vec2(8.2,4.6));
        }
    }
    color+=emit;
    // The presentation step doubles the back buffer.
    vec3 over=max(vec3(0.),color-.70);
    gl_FragColor=vec4(.5*(min(color,vec3(.70))+.30*over/(over+.30)),1.);
}
)glsl";
} // namespace yard
