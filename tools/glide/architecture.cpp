// SPDX-License-Identifier: LGPL-2.1-or-later
#include <string>
#include <vector>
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
} casing,coating,training,penumbra,launchPrograms[4];
GLuint noise=0;
unsigned cast=0,skipped=0;
// The GLSL 1.20 hangar dispatch uses these contiguous Finish ranges.
static_assert(yard::Apron==1 && yard::DoorFrame==5 && yard::Bridge==6 &&
              yard::Deck==7 && yard::Bay==8 && yard::Lock==9 && yard::Pad==20 &&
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

// Bake the GLSL grain lattice once, independent of the game and camera.
void bakeNoise(GLubyte* pixels) {
    auto frac=[](float x) { return x-int(x); };
    // Four horizontal repeats span 588 fine scuff cells. The extra
    // pages overlap at x=248 and x=496 so bilinear taps can straddle
    // the repeat boundary without changing sampler coordinates.
    float xs[590],zs[590];
    for (int x=0;x<590;++x) {
        xs[x]=frac(x*.1731f);
        zs[x]=frac(x*.1867f);
    }
    for (int y=0;y<256;++y) {
        float b=frac(y*.1327f);
        auto value=[&](int x) {
            float a=xs[x], c=zs[x];
            float d=a*(b+23.427f)+b*(a+23.427f)+c*(c+23.427f);
            return GLubyte(255*frac(((a+d)+(c+d))*(b+d))+.5f);
        };
        for (int x=0;x<256;++x) {
            GLubyte* texel=pixels+4*(256*y+x);
            texel[0]=value(x);
            texel[1]=y<149 && x<244 ? value(x+256) : texel[0];
            texel[2]=y<149 && x<78 ? value(x+512) :
                     y<149 && x>=240 ? value(x+256) : texel[0];
            pixels[4*(256*y+((x+83)&255))+3]=texel[0];
        }
    }
}

bool prepareLaunch(Pipeline& shader,int role) {
    if (!shader.tried) {
        // Constant folding removes unrelated material branches, while
        // sharing the panel, lighting and anti-aliasing code with coating.
        std::string source=yard::fragment;
        source.insert(source.find('\n')+1,"#define LAUNCH_ROLE "+std::to_string(role)+"\n");
        if (!prepare(shader,source.c_str(),"noiseTex")) return false;
    }
    if (!shader.program) return false;
    if (!noise) {
        std::vector<GLubyte> pixels(256*256*4);
        bakeNoise(pixels.data());
        GLint binding;
        glGetIntegerv(GL_TEXTURE_BINDING_2D,&binding);
        glGenTextures(1,&noise);
        if (!noise) return false;
        glBindTexture(GL_TEXTURE_2D,noise);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_REPEAT);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
        glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
        glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
        glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
        glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,256,256,0,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        glPopClientAttrib();
        glBindTexture(GL_TEXTURE_2D,binding);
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
           const TTextureStruct* uv,long count,GLuint texture=0) {
    // Preserve viewport, depth, polygon offset and scissor. Position and
    // reciprocal depth pass through unaltered.
    GLint previous,active=0,binding=0;
    glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
    glPushAttrib(GL_CURRENT_BIT|GL_ENABLE_BIT|
                 (&shader==&penumbra ? GL_DEPTH_BUFFER_BIT|GL_COLOR_BUFFER_BIT : 0));
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    if (texture) {
        glGetIntegerv(GL_ACTIVE_TEXTURE,&active);
        api.activeTexture(GL_TEXTURE0);
        glGetIntegerv(GL_TEXTURE_BINDING_2D,&binding);
        glBindTexture(GL_TEXTURE_2D,texture);
    }
    if (&shader==&penumbra) {
        glDepthMask(GL_FALSE);
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    } else glDisable(GL_BLEND);
    api.use(shader.program);
    api.setInt(shader.surface,texture ? 0 : role);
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
    api.use(previous);
    if (texture) {
        glBindTexture(GL_TEXTURE_2D,binding);
        api.activeTexture(active);
    }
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
    const bool hot=!gate && !housing && finish>=yard::Bridge && finish<=yard::Lock;
    Pipeline* shader=gate ? &training : housing ? &casing : &coating;
    const char* fragment=gate ? course::fragment : housing ? foundry::fragment : yard::fragment;
    bool ok=valid && depthReady() && scene::backBuffer();
    GLuint texture=0;
    if (ok && hot && prepareLaunch(launchPrograms[role-yard::Bridge],role)) {
        shader=&launchPrograms[role-yard::Bridge];
        texture=noise;
    } else if (ok) ok=prepare(*shader,fragment);
    if (ok) {
        paint(*shader,role,v,c,uv,count,texture);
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
    if (noise) glDeleteTextures(1,&noise);
    noise=0;
    for (auto& shader:launchPrograms) {
        if (shader.program) api.deleteProgram(shader.program);
        shader={};
    }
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
