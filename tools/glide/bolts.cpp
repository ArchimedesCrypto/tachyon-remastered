// SPDX-License-Identifier: LGPL-2.1-or-later
#include <string>
#include "bolts.h"
#include "driver_effects.h"
#include "impacts.h"
#include "scene.h"
#include "layout.h"
#include "GLRender.h"

namespace bolts {
namespace {
using scene::api;
GLuint program=0;
bool tried=false;
GLint endpoint0, endpoint1, settings, spectrum;
unsigned submitted[Families][4]={}, missed[Families][4]={};

bool prepare() {
    if (tried) return program!=0;
    if (!api.setMatrix && !api.load()) return false;
    tried=true;
    const std::string fragment=std::string(impacts::common)+impacts::boltBody;
    program=impacts::prepare(api,impacts::boltVertex,fragment.c_str(),[](GLuint id) {
        endpoint0=api.uniform(id,"startPoint");
        endpoint1=api.uniform(id,"endPoint");
        settings=api.uniform(id,"pulse");
        spectrum=api.uniform(id,"family");
        return endpoint0>=0 && endpoint1>=0 && settings>=0 && spectrum>=0;
    });
    return program!=0;
}

void set(GLint id,Vec v) {
    api.setVector(id,float(v.x),float(v.y),float(v.z));
}

bool render(Effect shot,const light::Bounds& b,const TVertexStruct* v,
            const TColorStruct* c,const TTextureStruct* uv,long count) {
    if (b.edges || b.q.hi>.49 || b.q.lo<.0001 || b.u.width()<.94 || b.v.width()<.94 ||
        b.a.lo<.98 || b.r.lo<.95 || b.g.lo<.95 || b.b.lo<.95) return false;
    const double minimum=.79*480/OpenGL.WindowHeight;
    const auto pass=shot.pass;
    const auto family=shot.family;
    const auto& f=profile[family];
    Segment line;
    double pad=0;
    if (pass==Trail) {
        // A fitted axis cannot reproduce slope bias from the original mesh.
        if (!uniformTint(b) || glIsEnabled(GL_POLYGON_OFFSET_FILL) ||
            !line.fit(v,count,family)) return false;
        pad=std::fmax(minimum,174*b.q.hi*f.radius)*3.66;
    } else {
        if (!flare(pass,v,count,family) || b.x.width()>180 || b.y.width()>180) return false;
    }
    // Do not draw outside the logical viewport or turn a near-plane
    // degeneracy into a very large flash.
    const double x0=std::fmax(1.,b.x.lo-pad), x1=std::fmin(639.,b.x.hi+pad);
    const double y0=std::fmax(1.,b.y.lo-pad), y1=std::fmin(479.,b.y.hi+pad);
    if (pad>88 || !(x1>x0 && y1>y0)) return false;
    if (!scene::backBuffer() || !prepare()) return false;
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    api.use(program);
    set(endpoint0,line.first);
    set(endpoint1,line.last);
    api.setInt(spectrum,int(family));
    api.setVector(settings,float(pass),f.radius,float(minimum));
    if (pass==Trail) {
        glColor4f(c->ar,c->ag,c->ab,c->aa);
        glBegin(GL_QUADS);
        glVertex3d(x0,y0,line.first.z);
        glVertex3d(x1,y0,line.first.z);
        glVertex3d(x1,y1,line.first.z);
        glVertex3d(x0,y1,line.first.z);
        glEnd();
    } else {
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
    api.use(0);
    glPopAttrib();
    return true;
}
} // namespace

// A pulse follows the retail fade, including during a paused frame.
// Smoke ribbons may span several depths and retain the source UV chart.
bool projectileCard(const light::Bounds& b,bool pulse,float& phase) {
    if (b.points<6 || b.q.hi>.99 || b.x.width()<.25 || b.y.width()<.25) return false;
    if (pulse) phase=1.f-float(std::fmin(1.,b.a.hi));
    return true;
}

bool additiveState() {
    // The hook precedes OpenGLide's alpha-test update. Reject texture tests
    // that require the original texel and leave the active depth function alone.
    if (OpenGL.Fog || OpenGL.SrcBlend!=GL_SRC_ALPHA || OpenGL.DstBlend!=GL_ONE ||
        (Glide.State.AlphaOther==GR_COMBINE_OTHER_TEXTURE &&
         Glide.State.AlphaTestFunction!=GR_CMP_ALWAYS)) return false;
    GLboolean write=GL_TRUE;
    glGetBooleanv(GL_DEPTH_WRITEMASK,&write);
    return !write && glIsEnabled(GL_DEPTH_TEST) && glIsEnabled(GL_BLEND);
}

bool draw(const materials::Key& key,const TVertexStruct* v,const TColorStruct* c,
          const TTextureStruct* uv,long count) {
    const Effect shot=identify(key,count);
    if (!shot.pass || !presentation::remastered() || !plates::enabled()) return false;
    light::Bounds b;
    const bool ok=OpenGL.WindowHeight && Glide.WindowWidth==640 && Glide.WindowHeight==480 &&
        Glide.State.OriginInformation==GR_ORIGIN_UPPER_LEFT && additiveState() &&
        b.collect(v,c,uv,count) && render(shot,b,v,c,uv,count);
    ++(ok ? submitted : missed)[shot.family][shot.pass];
    return ok;
}

void release() {
    if (program) api.deleteProgram(program);
    program=0;
    tried=false;
    const char* names[Families]={"cyan","amber","crimson","violet","green"};
    for (int f=0;f<Families;++f) {
        auto& s=submitted[f];
        auto& m=missed[f];
        GlideMsg("Bolts: family=%s shown=%u fallback=%u trail=%u tip=%u halo=%u\n",
                 names[f],s[Trail]+s[Tip]+s[Halo],m[Trail]+m[Tip]+m[Halo],s[Trail],s[Tip],s[Halo]);
        for (int i=0;i<4;++i) s[i]=m[i]=0;
    }
}
} // namespace bolts
