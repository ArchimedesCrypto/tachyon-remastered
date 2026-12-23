// SPDX-License-Identifier: LGPL-2.1-or-later
#include "architecture.h"
#include "foundry.h"
#include "airframe.h"
#include "light.h"
#include "scene.h"
#include "GLRender.h"

namespace architecture {
namespace {
using scene::api;
GLuint program=0;
GLint surface=-1;
bool tried=false;
unsigned drawn[RoleCount]={},failed[RoleCount]={};

bool prepare() {
    if (tried) return program!=0;
    if (!api.programInfo) return false;
    tried=true;
    program=api.program(foundry::vertex,foundry::fragment);
    if (!program) return false;
    surface=api.uniform(program,"role");
    if (surface<0) {
        api.deleteProgram(program);
        program=0;
        return false;
    }
    return true;
}

bool ready() {
    GLint current=0,target=0,framebuffer=0,func=0;
    GLboolean depth=0;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&framebuffer);
    glGetIntegerv(GL_DRAW_BUFFER,&target);
    glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    glGetIntegerv(GL_DEPTH_FUNC,&func);
    glGetBooleanv(GL_DEPTH_WRITEMASK,&depth);
    return !current && !framebuffer && target==GL_BACK && depth && glIsEnabled(GL_DEPTH_TEST) &&
           (func==GL_LESS || func==GL_LEQUAL) && !glIsEnabled(GL_STENCIL_TEST) && prepare();
}

void paint(Role role,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv,long count) {
    // Preserve the original viewport, depth, polygon offset and scissor. These
    // are opaque surfaces. Position and reciprocal depth pass through unaltered.
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    api.use(program);
    api.setInt(surface,int(role));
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
    const Role role=identify(k,count);
    if (!role || !plates::enabled() || !airframe::available() ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    light::Bounds b;
    const bool valid=b.collect(v,c,uv,count) && b.q.hi<.96 &&
        b.u.lo>=-8 && b.v.lo>=-8 && b.u.hi<=8 && b.v.hi<=8;
    const bool ok=valid && ready();
    if (ok) {
        paint(role,v,c,uv,count);
        ++drawn[role];
    } else ++failed[role];
    const unsigned seen=drawn[role]+failed[role];
    if (seen==1 || (ok && drawn[role]==1) || (!ok && failed[role]==1) || seen%5000==0)
        GlideMsg("Gate: role=%u seen=%u shown=%u fallback=%u triangles=%ld "
                 "valid=%d uv=%.3f..%.3f/%.3f..%.3f shade=%.3f..%.3f\n",
                 unsigned(role),seen,drawn[role],failed[role],count,int(valid),
                 b.u.lo,b.u.hi,b.v.lo,b.v.hi,b.r.lo,b.r.hi);
    return ok;
}

void release() {
    if (program) api.deleteProgram(program);
    program=0;
    surface=-1;
    tried=false;
    for (int i=0;i<RoleCount;++i) drawn[i]=failed[i]=0;
}
} // namespace architecture
