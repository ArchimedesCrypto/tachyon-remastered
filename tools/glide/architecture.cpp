// SPDX-License-Identifier: LGPL-2.1-or-later
#include "architecture.h"
#include "foundry.h"
#include "yard_shader.h"
#include "course.h"
#include "course_shader.h"
#include "airframe.h"
#include "light.h"
#include "scene.h"
#include "GLRender.h"

namespace architecture {
namespace {
using scene::api;
struct Pipeline {
    GLuint program=0;
    GLint surface=-1;
    bool tried=false;
} casing,coating,training,penumbra;
unsigned cast=0,skipped=0;
// The GLSL 1.20 hangar dispatch uses these contiguous Finish ranges.
static_assert(yard::Apron==1 && yard::DoorFrame==5 && yard::Pad==20 &&
              yard::PillarBase==26 && yard::DoorLeaf==42 && yard::Screen==62,
              "Update yard_shader.h hangar roles");
constexpr int trainingOffset=int(RoleCount)+int(yard::Count);
constexpr int capacity=trainingOffset+int(course::Count);
unsigned drawn[capacity]={},failed[capacity]={};

bool prepare(Pipeline& shader,const char* fragment,const char* setting="role") {
    if (shader.tried) return shader.program!=0;
    // A launch can precede the first model submission and scene setup.
    if (!api.setMatrix && !api.load()) return false;
    shader.tried=true;
    shader.program=api.program(foundry::vertex,fragment);
    if (!shader.program) return false;
    shader.surface=api.uniform(shader.program,setting);
    if (shader.surface<0) {
        api.deleteProgram(shader.program);
        shader.program=0;
        return false;
    }
    return true;
}

bool depthReady() {
    GLint func=0;
    GLboolean depth=0;
    glGetIntegerv(GL_DEPTH_FUNC,&func);
    glGetBooleanv(GL_DEPTH_WRITEMASK,&depth);
    return depth && glIsEnabled(GL_DEPTH_TEST) &&
           (func==GL_LESS || func==GL_LEQUAL) && !glIsEnabled(GL_STENCIL_TEST);
}

void paint(const Pipeline& shader,int role,const TVertexStruct* v,const TColorStruct* c,
           const TTextureStruct* uv,long count,GLuint footprint=0) {
    // Preserve viewport, depth, polygon offset and scissor. Position and
    // reciprocal depth pass through unaltered.
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    if (&shader==&penumbra) {
        api.activeTexture(GL_TEXTURE0);
        glBindTexture(GL_TEXTURE_2D,footprint);
        glDepthMask(GL_FALSE);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    } else glDisable(GL_BLEND);
    api.use(shader.program);
    api.setInt(shader.surface,role);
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
    api.use(0);
    glPopAttrib();
}
} // namespace

// Separate an interior pass before placement sees it. Clipped bay triangles
// are poor landmarks for an entire station, even when three happen to fit.
// The last close Sol views reach q=.00268, distant modules about .0006.
yard::Finish launchBay(const materials::Key& k,const TVertexStruct* v,long count) {
    const auto finish=yard::launchFinish(k,count);
    if (!finish || !v || Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return yard::None;
    for (long i=0;i<count;++i) {
        const auto& t=v[i];
        if (t.az>1./1600 || t.bz>1./1600 || t.cz>1./1600) return finish;
    }
    return yard::None;
}

bool draw(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count,yard::Finish launch) {
    const Role housing=identify(k,count);
    const yard::Finish finish=launch ? launch : housing ? yard::None : yard::identify(k,count);
    const course::Role gate=course::identify(k,count);
    if ((!housing && !finish && !gate) || !plates::enabled() ||
        (!launch && !airframe::available()) ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    light::Bounds b;
    const bool valid=b.collect(v,c,uv,count) && b.q.hi<.96 &&
        yard::coordinates(finish,b.u.lo,b.u.hi,b.v.lo,b.v.hi);
    const int role=gate ? int(gate) : housing ? int(housing) : int(finish);
    const int ix=role+(gate ? trainingOffset : housing ? 0 : int(RoleCount));
    Pipeline& shader=gate ? training : housing ? casing : coating;
    const char* fragment=gate ? course::fragment : housing ? foundry::fragment : yard::fragment;
    const bool ok=valid && depthReady() && scene::backBuffer() && prepare(shader,fragment);
    if (ok) {
        paint(shader,role,v,c,uv,count);
        ++drawn[ix];
    } else ++failed[ix];
    const unsigned seen=drawn[ix]+failed[ix];
    if (seen==1 || (ok && drawn[ix]==1) || (!ok && failed[ix]==1) || seen%5000==0)
        GlideMsg("%s: role=%u seen=%u shown=%u fallback=%u triangles=%ld "
                 "valid=%d uv=%.3f..%.3f/%.3f..%.3f shade=%.3f..%.3f launch=%d key=%016llx/%08x\n",
                 gate ? "Course" : housing ? "Gate" : "Yard",unsigned(role),seen,drawn[ix],failed[ix],count,int(valid),
                 b.u.lo,b.u.hi,b.v.lo,b.v.hi,b.r.lo,b.r.hi,int(launch),k.tag,k.palette);
    return ok;
}

bool shadow(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
            const TTextureStruct* uv,long count) {
    const GLuint footprint=airframe::footprint(k.tag==yard::singleShadow);
    if (!yard::shadow(k,count) || !plates::enabled() || !footprint ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    light::Bounds b;
    const bool valid=OpenGL.SrcBlend==GL_SRC_ALPHA && OpenGL.DstBlend==GL_ONE_MINUS_SRC_ALPHA &&
        b.collect(v,c,uv,count,true) && b.y.lo>=120 && b.y.hi>=245 &&
        b.x.width()>60 && b.y.width()>12 && b.u.width()>.12 && b.v.width()>.12 &&
        b.u.lo>=-.005 && b.v.lo>=-.005 && b.u.hi<=1.005 && b.v.hi<=1.005;
    bool ok=valid && scene::backBuffer() && !glIsEnabled(GL_STENCIL_TEST) &&
        prepare(penumbra,yard::shadowFragment,"penumbra");
    if (ok) {
        paint(penumbra,0,v,c,uv,count,footprint);
        ++cast;
    } else ++skipped;
    if ((ok && cast==1) || (!ok && skipped==1) || (cast+skipped)%2000==0)
        GlideMsg("Contact: shown=%u fallback=%u triangles=%ld valid=%d uv=%.3f..%.3f/%.3f..%.3f "
                 "blend=%x/%x width=%.1f y=%.1f..%.1f alpha=%.3f..%.3f\n",
                 cast,skipped,count,int(valid),b.u.lo,b.u.hi,b.v.lo,b.v.hi,OpenGL.SrcBlend,
                 OpenGL.DstBlend,b.x.width(),b.y.lo,b.y.hi,b.a.lo,b.a.hi);
    return ok;
}

void release() {
    if (casing.program) api.deleteProgram(casing.program);
    if (coating.program) api.deleteProgram(coating.program);
    if (penumbra.program) api.deleteProgram(penumbra.program);
    if (training.program) api.deleteProgram(training.program);
    training={};
    casing={};
    coating={};
    penumbra={};
    cast=skipped=0;
    for (int i=0;i<capacity;++i) drawn[i]=failed[i]=0;
}
} // namespace architecture
