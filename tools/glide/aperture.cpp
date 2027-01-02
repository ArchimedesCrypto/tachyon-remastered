// SPDX-License-Identifier: LGPL-2.1-or-later
#include <string>
#include "aperture.h"
#include "bolts.h"
#include "impacts.h"
#include "aurora.h"
#include "light.h"
#include "scene.h"
#include "layout.h"
#include "GLRender.h"

namespace aperture {
namespace {
using scene::api;
GLuint program=0,gateProgram=0;
gate_effects::Locations gateUniforms{};
bool gate(Pass pass) {
    return pass==Tunnel || pass==Wake || pass==Veil || pass==Beacon || pass==Glint;
}
GLint settings=-1;
bool tried=false;
unsigned drawn[Count]={},rejected[Count]={};
// A single tunnel view can interleave over 230 small lights with one hull.
// Keep an absolute limit even if another build emits many more than this.
constexpr int capacity=320;
Effect queued[capacity]={};
GLuint lists=0;
int pending=0;
unsigned resolved=0,batches=0,held[Count]={},overflow=0;
bool painted=false;
unsigned clipped=0, streakReports=0, streakFailures=0;
int highWater=0;

bool prepare(Pass pass) {
    if (gate(pass)) {
        if (!gateProgram && api.load()) gateProgram=gate_effects::prepare(api,gateUniforms);
        return gateProgram!=0;
    }
    if (tried) return program!=0;
    if (!api.load()) return false;
    tried=true;
    const std::string fragment=std::string(impacts::common)+impacts::radial+aurora::fragmentBody;
    program=impacts::prepare(api,aurora::vertex,fragment.c_str(),[](GLuint id) {
        settings=api.uniform(id,"optic");
        return settings>=0;
    });
    return program!=0;
}

bool valid(Effect& fx,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv,long count) {
    if (!v || !c || !uv) return false;
    light::Bounds box;
    if (fx.pass==Sun || fx.pass==Corona) {
        const bool ok=box.collect(v,c,uv,count,true);
        if (drawn[fx.pass]+rejected[fx.pass]==0 ||
            (count==2 && !drawn[fx.pass] && rejected[fx.pass]<4))
            GlideMsg("Solar: pass=%u ok=%u edges=%d uv=%.5f..%.5f/%.5f..%.5f gain=%.3f alpha=%.3f\n",
                     unsigned(fx.pass),unsigned(ok),box.edges,box.u.lo,box.u.hi,box.v.lo,box.v.hi,
                     box.r.hi,box.a.hi);
        return ok && box.u.width()>0 && box.v.width()>0 && box.u.lo>-.12 && box.v.lo>-.12 &&
               box.u.hi<1.12 && box.v.hi<1.12;
    }
    const bool collected=box.collect(v,c,uv,count,false,fx.pass==Drift);
    if ((fx.pass==Mote || fx.pass==Drift) && (!collected || box.q.hi>=.85 ||
        box.u.lo<-.004 || box.u.hi>1.004 || box.v.lo<-.004 || box.v.hi>1.004)) {
        const bool cropped=collected && croppedStreak(fx.pass,box);
        if (cropped) ++clipped;
        static const bool survey=GetFileAttributesA("LabSurvey.enabled")!=INVALID_FILE_ATTRIBUTES;
        if (survey && !cropped && streakFailures<32) {
            // Keep aggregate screen and depth limits even if collect stopped early.
            // This distinguishes a near clipping face from an invalid chart.
            ++streakFailures;
            light::Interval x,y,q;
            for (long i=0;i<count;++i) {
                x.add(v[i].ax); x.add(v[i].bx); x.add(v[i].cx);
                y.add(v[i].ay); y.add(v[i].by); y.add(v[i].cy);
                q.add(v[i].az); q.add(v[i].bz); q.add(v[i].cz);
            }
            GlideMsg("Dust limit: pass=%u n=%ld valid=%d edge=%d xy=%.3f..%.3f/%.3f..%.3f q=%.8f..%.8f uv=%.4f..%.4f/%.4f..%.4f\n",
                     unsigned(fx.pass),count,int(collected),box.edges,x.lo,x.hi,y.lo,y.hi,q.lo,q.hi,
                     box.u.lo,box.u.hi,box.v.lo,box.v.hi);
        }
        if (survey && cropped && streakReports<8) {
            ++streakReports;
            GlideMsg("Streak: pass=%u n=%ld valid=%d edge=%d q=%.5f..%.5f uv=%.5f..%.5f/%.5f..%.5f cropped=%d\n",
                     unsigned(fx.pass),count,int(collected),box.edges,box.q.lo,box.q.hi,
                     box.u.lo,box.u.hi,box.v.lo,box.v.hi,int(cropped));
        }
        return cropped;
    }
    if (!collected || !(box.q.hi<.85 && box.u.width()>0 && box.v.width()>0))
        return false;
    if (radialLight(fx.pass)) return billboard(box,v,uv);
    if (masked(fx.pass)) return chartFits(fx.pass,box);
    if (fx.pass==Flood)
        return box.u.lo>=-12 && box.u.hi<=12 && box.v.lo>=-12 && box.v.hi<=12;
    if ((fx.pass==Shell || fx.pass==Front) &&
        !radial(fx,box.x.lo,box.y.lo,box.x.hi,box.y.hi,-box.dz.hi,-box.dz.lo,box.edges))
        return false;
    // WRPTUBE2 wraps across the U seam and uses signed V coordinates.
    // The two WZAP cylinders repeat the same sequence twice and three times.
    if (fx.wrappedTunnel)
        return box.u.lo>=-.254 && box.u.hi<=3.004 && box.v.lo>=-1.004 && box.v.hi<=1.004;
    const bool corridor=fx.pass==Tunnel || fx.pass==Wake;
    return box.u.lo>=-.004 && box.v.lo>=-.004 && box.u.hi<=(corridor ? 2.004 : 1.004) &&
           box.v.hi<=1.004;
}

void coverage(Pass p) {
    if (masked(p)) {
        glDepthMask(GL_TRUE);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    } else {
        glDepthMask(GL_FALSE);
        glBlendFunc(gate(p) ? GL_SRC_ALPHA : GL_ONE,GL_ONE);
    }
}

bool blendMatches(Pass p) {
    if (radialLight(p)) return bolts::additiveState();
    return p==Sun || (OpenGL.SrcBlend==GL_SRC_ALPHA &&
                      OpenGL.DstBlend==(masked(p) ? GL_ONE_MINUS_SRC_ALPHA : GL_ONE));
}

void bindEffect(Effect fx) {
    if (gate(fx.pass)) {
        int role=fx.pass==Veil ? gate_effects::Vortex : gate_effects::Flare;
        float phase=fx.phase/6.28318530718f;
        if (fx.pass==Tunnel || fx.pass==Wake) {
            const bool wall=fx.pass==Tunnel;
            role=fx.wrappedTunnel ? (wall ? gate_effects::Wall : gate_effects::Lightning)
                                  : (wall ? gate_effects::Lines : gate_effects::Strands);
            // The original lookup arrays begin at WLIN0005 and WRPTB_07.
            if (!fx.wrappedTunnel) phase+=wall ? 5.f/32 : 7.f/16;
        }
        api.use(gateProgram);
        gate_effects::configure(api,gateUniforms,role,phase,fx.pass==Glint ? 1.f : 0.f,fx.mega);
        return;
    }
    api.use(program);
    if (fx.radius>0)
        api.setColor(settings,float(fx.pass),fx.centerX,fx.centerY,fx.radius);
    else api.setColor(settings,float(fx.pass),fx.phase,0,0);
}

void start(Effect fx) {
    // Keep the current depth test, scissor and draw order. The two masked
    // materials discard outside their contour before writing depth.
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    if (!radialLight(fx.pass)) glDisable(GL_POLYGON_OFFSET_FILL);
    glEnable(GL_BLEND);
    if (!radialLight(fx.pass)) coverage(fx.pass);
    bindEffect(fx);
}

void triangles(const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv,long count) {
    glBegin(GL_TRIANGLES);
    for (long i=0;i<count;++i) {
        const auto& p=v[i];
        const auto& t=uv[i];
        const auto& k=c[i];
        glColor4f(k.ar,k.ag,k.ab,k.aa);
        glTexCoord4f(t.as,t.at,0,t.aoow); glVertex3f(p.ax,p.ay,p.az);
        glColor4f(k.br,k.bg,k.bb,k.ba);
        glTexCoord4f(t.bs,t.bt,0,t.boow); glVertex3f(p.bx,p.by,p.bz);
        glColor4f(k.cr,k.cg,k.cb,k.ca);
        glTexCoord4f(t.cs,t.ct,0,t.coow); glVertex3f(p.cx,p.cy,p.cz);
    }
    glEnd();
}

bool supported() {
    return plates::enabled() && OpenGL.WindowHeight &&
           Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
           Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT;
}

const char* name(Pass p) {
    switch (p) {
    case Tunnel: return "Tunnel";
    case Wake: return "Wake";
    case Mote: return "Mote";
    case Blast: return "Blast";
    case Shock: return "Shock";
    case Flash: return "Flash";
    case Jet: return "Jet";
    case Cinder: return "Cinder";
    case Spark: return "Spark";
    case Stream: return "Stream";
    default: return "other";
    }
}

unsigned hits(Pass p) { return drawn[p]+held[p]; }

void record(Pass p,bool deferred) {
    ++(deferred ? held[p] : drawn[p]);
    if (hits(p)==1)
        GlideMsg("Aperture: pass=%u %s first=%s target=%dx%d\n",unsigned(p),name(p),
                 deferred ? "held" : "direct",presentation::active.drawable().width,
                 presentation::active.drawable().height);
}

bool reject(Pass p,const char* reason) {
    if (++rejected[p]<=3)
        GlideMsg("Aperture: pass=%u %s fallback=%u reason=%s\n",unsigned(p),name(p),rejected[p],reason);
    return false;
}

bool ready(Effect& fx,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv,long count) {
    if (!supported()) return reject(fx.pass,"presentation/remaster");
    if (!blendMatches(fx.pass)) return reject(fx.pass,"blend/depth");
    if (!valid(fx,v,c,uv,count)) return reject(fx.pass,"geometry/UV");
    if (!scene::backBuffer()) return reject(fx.pass,"target");
    return prepare(fx.pass) || reject(fx.pass,"shader");
}
} // namespace

bool draw(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count) {
    Effect fx=identify(k,count,OpenGL.Blend!=0,Glide.State.DepthBufferWritting!=0,PaletteSource::Live);
    if (!fx.pass || !ready(fx,v,c,uv,count)) return false;
    start(fx);
    triangles(v,c,uv,count);
    api.use(0);
    glPopAttrib();
    if (fx.pass==Tunnel || fx.pass==Wake) painted=true;
    record(fx.pass,false);
    return true;
}

// Additive light and alpha cutouts can arrive between parts of the same hull.
// Queue only our texture-free commands, for this opaque group only.
// The active OpenGL context owns the command lists and depth buffer.
bool hold(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count,unsigned propulsion) {
    Effect fx=propulsion ? Effect{Propulsion,float(propulsion)} :
        identify(k,count,OpenGL.Blend!=0,Glide.State.DepthBufferWritting!=0);
    if ((!propulsion && !canHold(fx.pass)) || !ready(fx,v,c,uv,count)) return false;
    if (!glIsEnabled(GL_DEPTH_TEST)) return reject(fx.pass,"depth test");
    if (pending>=capacity) {
        if (!overflow++) GlideMsg("Lights: limit of %d reached, using normal order\n",capacity);
        return false;
    }
    GLint func=0,list=0,rect[4],view[4];
    GLdouble range[2],projection[16],model[16];
    GLboolean mask[4];
    glGetIntegerv(GL_LIST_INDEX,&list);
    glGetIntegerv(GL_DEPTH_FUNC,&func);
    if (list || (func!=GL_LESS && func!=GL_LEQUAL)) return false;
    glGetIntegerv(GL_VIEWPORT,view);
    glGetIntegerv(GL_SCISSOR_BOX,rect);
    const bool clipped=glIsEnabled(GL_SCISSOR_TEST)!=0;
    glGetBooleanv(GL_COLOR_WRITEMASK,mask);
    glGetDoublev(GL_DEPTH_RANGE,range);
    glGetDoublev(GL_PROJECTION_MATRIX,projection);
    glGetDoublev(GL_MODELVIEW_MATRIX,model);
    if (!lists) lists=glGenLists(capacity);
    if (!lists) return false;
    glNewList(lists+pending,GL_COMPILE);
    glMatrixMode(GL_PROJECTION);
    glLoadMatrixd(projection);
    glMatrixMode(GL_MODELVIEW);
    glLoadMatrixd(model);
    glViewport(view[0],view[1],view[2],view[3]);
    if (clipped) {
        glEnable(GL_SCISSOR_TEST);
        glScissor(rect[0],rect[1],rect[2],rect[3]);
    } else glDisable(GL_SCISSOR_TEST);
    glColorMask(mask[0],mask[1],mask[2],mask[3]);
    glEnable(GL_DEPTH_TEST);
    glDepthRange(range[0],range[1]);
    glDepthFunc(func);
    triangles(v,c,uv,count);
    glEndList();
    if (!glIsList(lists+pending)) return false;
    queued[pending++]=fx;
    return true;
}

// An animated wall queued within this particular group distinguishes a
// transit shot from the same paint family in a normal exterior view.
bool paintedTunnel() { return painted; }
void endFrame() { painted=false; }

bool hasTunnel() {
    for (int i=0;i<pending;++i)
        if (queued[i].pass==Tunnel || queued[i].pass==Wake) return true;
    return false;
}

void finish(unsigned deliveredLights) {
    if (!pending) return;
    GLdouble projection[16],model[16];
    GLint current=0;
    glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    glGetDoublev(GL_PROJECTION_MATRIX,projection);
    glGetDoublev(GL_MODELVIEW_MATRIX,model);
    start(queued[0]);
    for (int i=0;i<pending;++i) {
        const Effect fx=queued[i];
        if (i) {
            const auto& prev=queued[i-1];
            if (masked(fx.pass)!=masked(prev.pass) || gate(fx.pass)!=gate(prev.pass)) coverage(fx.pass);
            if (fx.pass!=prev.pass || fx.phase!=prev.phase || fx.mega!=prev.mega ||
                fx.wrappedTunnel!=prev.wrappedTunnel) bindEffect(fx);
        }
        if (fx.pass==Propulsion && (deliveredLights&unsigned(fx.phase))) continue;
        glCallList(lists+i);
        record(fx.pass,true);
    }
    glMatrixMode(GL_PROJECTION);
    glLoadMatrixd(projection);
    glMatrixMode(GL_MODELVIEW);
    glLoadMatrixd(model);
    api.use(current);
    glPopAttrib();
    glDeleteLists(lists,capacity);
    lists=0;
    resolved+=pending;
    ++batches;
    const bool record=pending>highWater;
    if (record) highWater=pending;
    if (batches==1 || batches%60==0 || (record && highWater>128))
        GlideMsg("Lights: after_hull=%u total=%u motes=%u dust=%u gate=%u tunnel=%u peak=%d overflow=%u grain=%u girder=%u lattice=%u flood=%u\n",
                 batches,resolved,held[Mote],held[Drift],held[Veil]+held[Glint]+held[Beacon],
                 held[Tunnel]+held[Wake],highWater,overflow,held[Grain],held[Girder],held[Lattice],held[Flood]);
    pending=0;
}

void release() {
    unsigned fallback=0;
    for (unsigned n : rejected) fallback+=n;
    GlideMsg("Aperture summary: tunnel=%u wake=%u blast=%u shock=%u fallback=%u mote=%u flash=%u jet=%u cinder=%u spark=%u stream=%u\n",
             hits(Tunnel),hits(Wake),hits(Blast),hits(Shock),fallback,hits(Mote),hits(Flash),
             hits(Jet),hits(Cinder),hits(Spark),hits(Stream));
    endFrame();
    if (lists) glDeleteLists(lists,capacity);
    if (clipped) GlideMsg("Streak: accepted=%u\n",clipped);
    clipped=streakReports=streakFailures=0;
    lists=resolved=batches=overflow=0;
    pending=highWater=0;
    if (gateProgram) api.deleteProgram(gateProgram);
    gateProgram=0;
    if (program) api.deleteProgram(program);
    program=0;
    settings=-1;
    tried=false;
    for (int i=0;i<Count;++i) drawn[i]=rejected[i]=held[i]=0;
}
} // namespace aperture
