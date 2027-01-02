// SPDX-License-Identifier: LGPL-2.1-or-later
// Render independent spherical meshes in the game's own camera and depth range.
#include "layout.h"
#include <cstdio>
#include <cstring>
#include <vector>
#include "worlds.h"
#include "orbit.h"
#include "atmosphere.h"
#include "scene.h"
#include "GLRender.h"
#include "rgb.h"

namespace worlds {
namespace {
using scene::api;
using orbit::Vec;
using orbit::Kind;
using surface::Map;
Map maps[orbit::Count] = {{0,0}, {4096,2048}, {512,256}, {1024,512}, {1024,512}, {1024,512},
                          {4096,2048}, {2048,1024}, {4096,2048}};
GLuint globeProgram = 0, grids[3] = {};
GLuint vaultProgram = 0;
GLint vaultMap = -1, vaultRepeat = -1, vaultBlack = -1;
bool vaultTried = false;
bool tried = false;
GLint globe, axisX, axisY, axisZ, lens, shell, albedo, air;
unsigned accepted[orbit::Count] = {}, missed[orbit::Count] = {};

// Unlike screen plates, the sphere can minify a map all the way to
// one texel. Leave the level-zero linear sampler intact on older ICDs.
void mipmaps() {
    PFNGLGENERATEMIPMAPPROC generate;
    if (!scene::entry(generate,"glGenerateMipmap")) return;
    generate(GL_TEXTURE_2D);
    GLint width=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&width);
    if (width>0) glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
}

GLuint texture(unsigned index) {
    if (!index || index >= sizeof(maps)/sizeof(*maps)) return 0;
    const bool vault=atmosphere::vault(Kind(index));
    // SKY1 validates slot, dimensions and CRC before allocation/upload.
    if (!maps[index].width) maps[index]={vault ? 2048u : 4096u,2048};
    return surface::texture(maps[index],"World","SKY1",index,GL_REPEAT,
                            vault ? GL_REPEAT : GL_CLAMP_TO_EDGE, mipmaps);
}

GLuint sphere(unsigned level) {
    if (grids[level]) return grids[level];
    GLuint id=glGenLists(1);
    if (!id) return 0;
    constexpr double pi=3.141592653589793;
    const int width=level==0 ? 48 : (level==1 ? 112 : 224);
    const int height=width/2;
    glNewList(id,GL_COMPILE);
    for (int y=0;y<height;++y) {
        glBegin(GL_TRIANGLE_STRIP);
        for (int x=0;x<=width;++x) {
            const double u=x/double(width);
            const double longitude=(u-.5)*2*pi;
            for (int j=0;j<=1;++j) {
                const double v=(y+j)/double(height);
                const double latitude=(.5-v)*pi;
                const double ring=std::cos(latitude);
                glTexCoord2d(u,v);
                glVertex3d(ring*std::sin(longitude),std::sin(latitude),ring*std::cos(longitude));
            }
        }
        glEnd();
    }
    glEndList();
    if (!glIsList(id)) { glDeleteLists(id,1); return 0; }
    grids[level]=id;
    return id;
}

bool prepare() {
    if (tried) return globeProgram!=0;
    tried=true;
    if (!api.programInfo) return false;
    const GLuint p=api.program(atmosphere::vertex,atmosphere::fragment);
    if (!p) return false;
    globe=api.uniform(p,"globe");
    axisX=api.uniform(p,"axisX");
    axisY=api.uniform(p,"axisY");
    axisZ=api.uniform(p,"axisZ");
    lens=api.uniform(p,"lens");
    shell=api.uniform(p,"shell");
    albedo=api.uniform(p,"albedo");
    air=api.uniform(p,"air");
    if (globe<0 || axisX<0 || axisY<0 || axisZ<0 || lens<0 || shell<0 || albedo<0 || air<0) {
        api.deleteProgram(p);
        return false;
    }
    globeProgram=p;
    return true;
}

void set(GLint id, Vec a) { api.setVector(id,float(a.x),float(a.y),float(a.z)); }

bool submit(Kind kind, const orbit::Body& b) {
    if (kind<orbit::Jovian || atmosphere::vault(kind) || !prepare()) return false;
    // Include the largest atmosphere shell when bounding reciprocal W.
    if (-b.center.z-1.062*b.radius<2000.) return false;
    const GLuint map = texture(unsigned(kind));
    if (!map) return false;
    const double diameter = 2*b.radius/(-b.center.z)*registration::focal*OpenGL.WindowHeight/480;
    const GLuint mesh=sphere(diameter>520 ? 2 : (diameter>140 ? 1 : 0));
    if (!mesh) return false;
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    // Background q <= .0005. Keep its depth ordering beyond d=32768.
    glDepthRange(31.0 / 32.0, 1.0);
    api.activeTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,map);
    api.use(globeProgram);
    api.setInt(albedo,0);
    api.setColor(globe,float(b.center.x),float(b.center.y),float(b.center.z),float(b.radius));
    set(axisX,b.east); set(axisY,b.north); set(axisZ,b.prime);
    set(lens,{registration::centerX,registration::centerY,registration::focal});
    const bool envelope=kind==orbit::Jovian || kind==orbit::Ocean || kind==orbit::Earth ||
        kind==orbit::Emerald || kind==orbit::GasGiant || kind==orbit::Ophelia;
    if (kind==orbit::Earth) api.setColor(air,.20f,.53f,1.f,.86f);
    else if (kind==orbit::Ocean) api.setColor(air,.21f,.64f,1.f,.94f);
    else if (kind==orbit::Jovian) api.setColor(air,.54f,.79f,1.f,.56f);
    else if (kind==orbit::Emerald) api.setColor(air,.18f,.84f,.46f,.72f);
    else if (kind==orbit::GasGiant) api.setColor(air,.82f,.52f,.36f,.52f);
    else if (kind==orbit::Ophelia) api.setColor(air,.34f,.74f,.88f,.64f);
    else api.setColor(air,.85f,.68f,.56f,.08f);
    // The translucent shell is below the opaque surface in painter order and
    // leaves no depth outside the planet's silhouette.
    if (envelope) {
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
        glDepthMask(GL_FALSE);
        api.setFloat(shell,kind==orbit::Jovian ? 1.045f : kind==orbit::Earth ? 1.031f : 1.062f);
        glCallList(mesh);
    }
    glDisable(GL_BLEND);
    glDepthMask(GL_TRUE);
    api.setFloat(shell,1.f);
    glCallList(mesh);
    api.use(0);
    glPopAttrib();
    return true;
}

bool sky(Kind kind, const TVertexStruct* v, const TColorStruct* colors, const TTextureStruct* uv, long count) {
    char flag[2];
    if (GetEnvironmentVariableA("TACHYON_SKY",flag,sizeof flag)==1 && flag[0]=='0') return false;
    orbit::Samples input;
    if (!input.read(v,uv,count,true) || !(input.u1>input.u0 && input.v1>input.v0)) return false;
    if (!vaultTried) {
        vaultTried=true;
        if (!api.programInfo) return false;
        vaultProgram=api.program(atmosphere::vaultVertex,atmosphere::vaultFragment);
        if (vaultProgram) {
            vaultMap=api.uniform(vaultProgram,"vault");
            vaultRepeat=api.uniform(vaultProgram,"repeats");
            vaultBlack=api.uniform(vaultProgram,"blackPoint");
        }
    }
    if (!vaultProgram || vaultMap<0 || vaultRepeat<0 || vaultBlack<0) return false;
    const GLuint map=texture(unsigned(kind));
    if (!map) return false;
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_CULL_FACE);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDepthRange(1,1);
    glDepthMask(GL_FALSE);
    api.activeTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,map);
    api.use(vaultProgram);
    api.setInt(vaultMap,0);
    // Encoded Y medians, in orbit::Night ... Cinder order (study 54-A).
    // Shoal and Wave 55 vaults (Industrial, Hera, Olympus, Nereus) are calibrated
    // directly to zero median, so use a minimal 1/255 toe threshold.
    constexpr float median[]={7.152f,6.437f,12.521f,10.155f,4.646f,4.148f,4.858f,1.0f,4.148f};
    const unsigned slot=unsigned(kind-orbit::Night);
    api.setFloat(vaultBlack,slot<_countof(median) ? median[slot]/255.f : 1.0f/255.f);
    api.setFloat(vaultRepeat,kind==orbit::Belt || kind>=orbit::Spire ? 1.f : 2.f);
    glBegin(GL_TRIANGLES);
    for (long i=0;i<count;++i) {
        const auto& t=uv[i];
        const auto& p=v[i];
        if (colors) glColor3f(colors[i].ar,colors[i].ag,colors[i].ab);
        else glColor3f(1,1,1);
        glTexCoord4f(t.as,t.at,0,t.aoow); glVertex3f(p.ax,p.ay,p.az);
        if (colors) glColor3f(colors[i].br,colors[i].bg,colors[i].bb);
        else glColor3f(1,1,1);
        glTexCoord4f(t.bs,t.bt,0,t.boow); glVertex3f(p.bx,p.by,p.bz);
        if (colors) glColor3f(colors[i].cr,colors[i].cg,colors[i].cb);
        else glColor3f(1,1,1);
        glTexCoord4f(t.cs,t.ct,0,t.coow); glVertex3f(p.cx,p.cy,p.cz);
    }
    glEnd();
    api.use(0);
    glPopAttrib();
    return true;
}
} // namespace

bool draw(const materials::Key& k, const TVertexStruct* v, const TTextureStruct* t, long count, const TColorStruct* colors) {
    if (!presentation::remastered()) return false;
    const auto kind = orbit::identify(k);
    const bool backdrop=atmosphere::vault(kind);
    if (!kind || !plates::enabled() || !v || !t ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT ||
        (Glide.State.DepthBufferWritting!=0)==backdrop)
        return false;
    // A sky can precede every hull upload, including on the first flight.
    if ((!api.setMatrix && !api.load()) || !scene::backBuffer()) return false;
    orbit::Body b;
    orbit::Samples samples;
    const bool ok = backdrop ? sky(kind,v,colors,t,count) :
        samples.read(v,t,count) && samples.sphere(b) && samples.planar(b) &&
        b.residual < .007 && b.orientation < .014 && b.radius < .36*(-b.center.z) &&
        orbit::dot(b.prime,orbit::normalized(b.center)) < -.996 && submit(kind,b);
    if (ok) ++accepted[kind];
    else ++missed[kind];
    const unsigned seen = accepted[kind]+missed[kind];
    if (seen==1 || seen%240==0)
        GlideMsg("World: slot=%u seen=%u shown=%u fallback=%u fit=%.5f basis=%.5f\n",
            unsigned(kind),seen,accepted[kind],missed[kind],b.residual,b.orientation);
    return ok;
}

bool draw(const materials::Key& k, const TVertexStruct* v, const TTextureStruct* t, long count) {
    return draw(k,v,t,count,nullptr);
}

void release() {
    for (auto& m : maps) surface::release(m);
    for (auto& id : grids) {
        if (id) glDeleteLists(id,1);
        id=0;
    }
    if (globeProgram) api.deleteProgram(globeProgram);
    if (vaultProgram) api.deleteProgram(vaultProgram);
    vaultProgram=0;
    vaultMap=vaultRepeat=vaultBlack=-1;
    vaultTried=false;
    globeProgram=0;
    tried=false;
    for (unsigned i=0;i<orbit::Count;++i) accepted[i]=missed[i]=0;
}
} // namespace worlds
