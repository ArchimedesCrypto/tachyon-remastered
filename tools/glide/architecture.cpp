// SPDX-License-Identifier: LGPL-2.1-or-later
#include "architecture.h"
#include "foundry.h"
#include "yard.h"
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

// Placement has already collected these triangles. If the camera sees only
// a few clipped walls, its world fit can fail and restore the opaque layer.
// Shade that layer in place so a successful fit can still discard it.
bool target(bool closeBay,bool& staged) {
    if (scene::backBuffer()) return true;
    if (!closeBay) return false;
    GLint program=0;
    glGetIntegerv(GL_CURRENT_PROGRAM,&program);
    if (program) return false;
    // Only scene::end on a bound scene layer can return us to the main
    // buffer. Reopen without clearing, never paint an arbitrary FBO.
    scene::end();
    staged=scene::backBuffer() && scene::begin(false);
    return staged;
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

bool draw(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count) {
    const Role housing=identify(k,count);
    const yard::Finish finish=housing ? yard::None : yard::identify(k,count);
    const course::Role gate=course::identify(k,count);
    const bool bay=finish==yard::Bridge || finish==yard::Deck || finish==yard::Bay || finish==yard::Lock;
    if ((!housing && !finish && !gate) || !plates::enabled() ||
        (!bay && !airframe::available()) ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    light::Bounds b;
    const bool valid=b.collect(v,c,uv,count) && b.q.hi<.96 &&
        yard::coordinates(finish,b.u.lo,b.u.hi,b.v.lo,b.v.hi);
    const int role=gate ? int(gate) : housing ? int(housing) : int(finish);
    const int ix=role+(gate ? trainingOffset : housing ? 0 : int(RoleCount));
    Pipeline& shader=gate ? training : housing ? casing : coating;
    const char* fragment=gate ? course::fragment : housing ? foundry::fragment : yard::fragment;
    // Sol departure batches reach q >= .00268 even at the exit. Leave
    // distant station staging alone (the same materials at q ~ .0006).
    bool staged=false;
    const bool ok=valid && depthReady() && prepare(shader,fragment) &&
        target(bay && b.q.hi>1./500,staged);
    if (ok) {
        paint(shader,role,v,c,uv,count);
        // The driver's early return skips the normal placement::end().
        if (staged) scene::end();
        ++drawn[ix];
    } else ++failed[ix];
    const unsigned seen=drawn[ix]+failed[ix];
    if (seen==1 || (ok && drawn[ix]==1) || (!ok && failed[ix]==1) || seen%5000==0)
        GlideMsg("%s: role=%u seen=%u shown=%u fallback=%u triangles=%ld "
                 "valid=%d uv=%.3f..%.3f/%.3f..%.3f shade=%.3f..%.3f\n",
                 gate ? "Course" : housing ? "Gate" : "Yard",unsigned(role),seen,drawn[ix],failed[ix],count,int(valid),
                 b.u.lo,b.u.hi,b.v.lo,b.v.hi,b.r.lo,b.r.hi);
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
