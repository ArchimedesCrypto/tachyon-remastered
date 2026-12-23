// SPDX-License-Identifier: LGPL-2.1-or-later
// Render independent spherical meshes in the game's own camera and depth range.
#include <cstdio>
#include <cstring>
#include <vector>
#include "worlds.h"
#include "orbit.h"
#include "atmosphere.h"
#include "scene.h"
#include "GLRender.h"
#include "airframe.h"
#include "checksum.h"

namespace worlds {
namespace {
using scene::api;
using orbit::Vec;
using orbit::Kind;
struct Map {
    unsigned width, height;
    GLuint texture = 0;
    bool tried = false;
};
Map maps[] = {{0,0}, {4096,2048}, {512,256}, {1024,512}, {1024,512}, {1024,512},
              {4096,2048}, {2048,1024}, {4096,2048}, {2048,2048}, {2048,2048}, {2048,2048},
              {2048,2048}, {2048,2048}, {2048,2048}, {2048,2048}, {2048,2048}};
static_assert(sizeof(maps)/sizeof(*maps)==orbit::Count,"surface index mismatch");
GLuint globeProgram = 0, grids[3] = {};
GLuint vaultProgram = 0;
GLint vaultMap = -1, vaultRepeat = -1;
bool vaultTried = false;
bool tried = false;
GLint globe, axisX, axisY, axisZ, lens, shell, albedo, air;
unsigned accepted[orbit::Count] = {}, missed[orbit::Count] = {};

bool upload(FILE* file, Map& m, unsigned index) {
    struct Header { char tag[4]; uint32_t slot, w, h, crc; } header;
    static_assert(sizeof(Header)==20,"SKY1 header mismatch");
    if (std::fread(&header,sizeof(header),1,file)!=1 || std::memcmp(header.tag,"SKY1",4) ||
        header.slot!=index || header.w!=m.width || header.h!=m.height) return false;
    const unsigned size = m.width*m.height*3;
    std::vector<uint8_t> image(size);
    if (std::fread(image.data(),1,size,file)!=size || std::fgetc(file)!=EOF ||
        std::ferror(file) || transport::checksum(image.data(),size)!=header.crc) return false;
    glGenTextures(1,&m.texture);
    if (!m.texture) return false;
    glPushAttrib(GL_TEXTURE_BIT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glBindTexture(GL_TEXTURE_2D,m.texture);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_S,GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,index>=orbit::Night ? GL_REPEAT : GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_GENERATE_MIPMAP,GL_TRUE);
    glPixelStorei(GL_UNPACK_ALIGNMENT,1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH,0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS,0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS,0);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,m.width,m.height,0,GL_RGB,GL_UNSIGNED_BYTE,image.data());
    GLint w=0,h=0,mip=0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_WIDTH,&w);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,0,GL_TEXTURE_HEIGHT,&h);
    glGetTexLevelParameteriv(GL_TEXTURE_2D,1,GL_TEXTURE_WIDTH,&mip);
    if (unsigned(mip)==m.width/2) glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR_MIPMAP_LINEAR);
    glPopClientAttrib();
    glPopAttrib();
    return unsigned(w)==m.width && unsigned(h)==m.height;
}

GLuint texture(unsigned index) {
    if (!index || index >= sizeof(maps)/sizeof(*maps)) return 0;
    Map& m = maps[index];
    if (!m.tried) {
        m.tried = true;
        char path[40];
        std::snprintf(path,sizeof(path),"LabWorld%u.pack",index);
        FILE* input = std::fopen(path,"rb");
        bool ok = false;
        if (input) {
            try { ok = upload(input,m,index); } catch (...) { ok = false; }
            std::fclose(input);
        }
        if (!ok && m.texture) {
            glDeleteTextures(1,&m.texture);
            m.texture=0;
        }
        GlideMsg("World: surface=%u %s\n",index,ok ? "ready" : "unavailable, using original");
    }
    return m.texture && glIsTexture(m.texture) ? m.texture : 0;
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
    if (kind<orbit::Jovian || kind>=orbit::Night || !prepare()) return false;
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
    api.activeTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,map);
    api.use(globeProgram);
    api.setInt(albedo,0);
    api.setColor(globe,float(b.center.x),float(b.center.y),float(b.center.z),float(b.radius));
    set(axisX,b.east); set(axisY,b.north); set(axisZ,b.prime);
    set(lens,{registration::centerX,registration::centerY,registration::focal});
    const bool envelope=kind==orbit::Jovian || kind==orbit::Ocean || kind==orbit::Earth;
    if (kind==orbit::Earth) api.setColor(air,.20f,.53f,1.f,.86f);
    else if (kind==orbit::Ocean) api.setColor(air,.21f,.64f,1.f,.94f);
    else if (kind==orbit::Jovian) api.setColor(air,.54f,.79f,1.f,.56f);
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

bool sky(Kind kind, const TVertexStruct* v, const TTextureStruct* uv, long count) {
    orbit::Samples input;
    if (!input.read(v,uv,count,true) || !(input.u1>input.u0 && input.v1>input.v0)) return false;
    if (!vaultTried) {
        vaultTried=true;
        if (!api.programInfo) return false;
        vaultProgram=api.program(atmosphere::vaultVertex,atmosphere::vaultFragment);
        if (vaultProgram) {
            vaultMap=api.uniform(vaultProgram,"vault");
            vaultRepeat=api.uniform(vaultProgram,"repeats");
        }
    }
    if (!vaultProgram || vaultMap<0 || vaultRepeat<0) return false;
    const GLuint map=texture(unsigned(kind));
    if (!map) return false;
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_COLOR_SUM);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_CULL_FACE);
    glDepthMask(GL_FALSE);
    api.activeTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D,map);
    api.use(vaultProgram);
    api.setInt(vaultMap,0);
    api.setFloat(vaultRepeat,kind==orbit::Belt || kind>=orbit::Spire ? 1.f : 2.f);
    glBegin(GL_TRIANGLES);
    for (long i=0;i<count;++i) {
        const auto& t=uv[i];
        const auto& p=v[i];
        glTexCoord4f(t.as,t.at,0,t.aoow); glVertex3f(p.ax,p.ay,p.az);
        glTexCoord4f(t.bs,t.bt,0,t.boow); glVertex3f(p.bx,p.by,p.bz);
        glTexCoord4f(t.cs,t.ct,0,t.coow); glVertex3f(p.cx,p.cy,p.cz);
    }
    glEnd();
    api.use(0);
    glPopAttrib();
    return true;
}
} // namespace

bool draw(const materials::Key& k, const TVertexStruct* v, const TTextureStruct* t, long count) {
    const auto kind = orbit::identify(k);
    const bool backdrop=kind>=orbit::Night;
    if (!kind || !plates::enabled() || !airframe::available() || !v || !t ||
        Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT ||
        (Glide.State.DepthBufferWritting!=0)==backdrop)
        return false;
    GLint current=0, framebuffer=0, buffer=0;
    glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&framebuffer);
    glGetIntegerv(GL_DRAW_BUFFER,&buffer);
    if (current || framebuffer || buffer!=GL_BACK) return false;
    orbit::Body b;
    orbit::Samples samples;
    const bool ok = backdrop ? sky(kind,v,t,count) :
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

void release() {
    for (auto& m : maps) {
        if (m.texture) glDeleteTextures(1,&m.texture);
        m.texture=0;
        m.tried=false;
    }
    for (auto& id : grids) {
        if (id) glDeleteLists(id,1);
        id=0;
    }
    if (globeProgram) api.deleteProgram(globeProgram);
    if (vaultProgram) api.deleteProgram(vaultProgram);
    vaultProgram=0;
    vaultMap=vaultRepeat=-1;
    vaultTried=false;
    globeProgram=0;
    tried=false;
    for (unsigned i=0;i<orbit::Count;++i) accepted[i]=missed[i]=0;
}
} // namespace worlds
