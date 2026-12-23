// SPDX-License-Identifier: LGPL-2.1-or-later
#include "aperture.h"
#include "aurora.h"
#include "airframe.h"
#include "light.h"
#include "scene.h"
#include "GLRender.h"

namespace aperture {
namespace {
using scene::api;
GLuint program=0;
GLint settings=-1;
bool tried=false;
unsigned drawn[Count]={},rejected[Count]={};

bool prepare() {
    if (tried) return program!=0;
    if (!api.programInfo) return false;
    tried=true;
    program=api.program(aurora::vertex,aurora::fragment);
    if (!program) return false;
    settings=api.uniform(program,"optic");
    if (settings<0) {
        api.deleteProgram(program);
        program=0;
        return false;
    }
    return true;
}

bool valid(Effect fx,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv,long count) {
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
    if (!box.collect(v,c,uv,count) || !(box.q.hi<.85 && box.u.width()>0 && box.v.width()>0))
        return false;
    const bool corridor=fx.pass==Tunnel || fx.pass==Wake;
    return box.u.lo>=-.004 && box.v.lo>=-.004 && box.u.hi<=(corridor ? 2.004 : 1.004) &&
           box.v.hi<=1.004;
}

bool submit(Effect fx,const TVertexStruct* v,const TColorStruct* c,const TTextureStruct* uv,long count) {
    if (!valid(fx,v,c,uv,count)) return false;
    GLint current=0,framebuffer=0,target=0;
    glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&framebuffer);
    glGetIntegerv(GL_DRAW_BUFFER,&target);
    if (current || framebuffer || target!=GL_BACK || !prepare()) return false;

    // Keep the current depth test, scissor and draw order. Add only emitted
    // light, leaving the space outside the disk completely transparent.
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_ONE,GL_ONE);
    api.use(program);
    api.setColor(settings,float(fx.pass),fx.phase,0,0);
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
    return true;
}
} // namespace

bool draw(const materials::Key& k,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count) {
    const Effect fx=identify(k,count,OpenGL.Blend!=0);
    const Pass p=fx.pass;
    if (!p || !plates::enabled() || !airframe::available() || !OpenGL.WindowHeight ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return false;
    const bool blend=p==Sun || (OpenGL.SrcBlend==GL_SRC_ALPHA && OpenGL.DstBlend==GL_ONE);
    const bool ok=blend && submit(fx,v,c,uv,count);
    if (ok) ++drawn[p]; else ++rejected[p];
    const unsigned seen=drawn[p]+rejected[p];
    if (seen==1 || (ok && drawn[p]==1) || (!ok && rejected[p]==1) || seen%1000==0) {
        GlideMsg("Aperture: pass=%u shown=%u fallback=%u triangles=%ld blend=%x/%x\n",
                 unsigned(p),drawn[p],rejected[p],count,OpenGL.SrcBlend,OpenGL.DstBlend);
    }
    return ok;
}

void release() {
    if (program) api.deleteProgram(program);
    program=0;
    settings=-1;
    tried=false;
    for (int i=0;i<Count;++i) drawn[i]=rejected[i]=0;
}
} // namespace aperture
