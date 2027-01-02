// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "engine_bridge.h"
#include "cadence.h"
#include "engine_catalog.h"
#include <cstdio>
#include "shape.h"
#include <windows.h>
#include <GL/gl.h>
#include "scene.h"
#include "shading.h"
#include <algorithm>

namespace engine_bridge {
inline float determinant(const float* m) {
    return m[0]*(m[4]*m[8]-m[5]*m[7])+m[1]*(m[5]*m[6]-m[3]*m[8])+
           m[2]*(m[3]*m[7]-m[4]*m[6]);
}

inline bool valid(const Instance& i) {
    if (!i.objectPtr || !i.modelPtr || (!i.asset.mesh && !i.asset.list) || !(i.nearZ>0 && i.farZ>i.nearZ &&
        i.farZ<=32768 && i.focal>0 && i.focal<65536 && std::abs(i.cx)<640 && std::abs(i.cy)<480))
        return false;
    for (auto p : {i.pos,i.asset.offset}) for (int j=0;j<3;j++)
        if (!(std::abs(p[j])<=32768)) return false;
    for (auto m : {i.mat,i.asset.axes}) {
        for (int j=0;j<9;j++) if (!(std::abs(m[j])<=32768)) return false;
        if (!(std::abs(determinant(m))>0)) return false;
    }
    return true;
}

using scene::api;
using scene::entry;

// Keep the modelview in camera coordinates for inverse-transpose normals.
// Clip in positive engine Z before the reciprocal-W projection.
constexpr char vertex[]=R"glsl(#version 120
attribute vec3 position;
attribute vec3 normal;
attribute vec2 texcoord;
uniform vec3 lens;
varying vec3 eyePosition;
varying vec3 eyeNormal;
varying vec2 uv;
void main() {
    vec4 p = gl_ModelViewMatrix * vec4(position,1.0);
    gl_ClipVertex = p;
    eyePosition = p.xyz * vec3(1,1,-1);
    eyeNormal = gl_NormalMatrix * normal * vec3(1,1,-1);
    uv = texcoord;
    gl_Position = gl_ProjectionMatrix * vec4(lens.xy*p.z + lens.z*vec2(p.x,-p.y),1.0,p.z);
}
)glsl";

struct MeshApi {
    PFNGLGENBUFFERSPROC buffers;
    PFNGLBINDBUFFERPROC bind;
    PFNGLBUFFERDATAPROC fill;
    PFNGLGETBUFFERPARAMETERIVPROC inspect;
    PFNGLDELETEBUFFERSPROC freeBuffers;
    PFNGLGENVERTEXARRAYSPROC arrays;
    PFNGLBINDVERTEXARRAYPROC activate;
    PFNGLDELETEVERTEXARRAYSPROC freeArrays;
    PFNGLENABLEVERTEXATTRIBARRAYPROC enable;
    PFNGLVERTEXATTRIBPOINTERPROC input;
    PFNGLGETATTRIBLOCATIONPROC attribute;
    PFNGLGENERATEMIPMAPPROC mipmaps;

    bool load() {
        return entry(buffers, "glGenBuffers") && entry(bind, "glBindBuffer") &&
            entry(fill, "glBufferData") && entry(inspect, "glGetBufferParameteriv") &&
            entry(freeBuffers, "glDeleteBuffers") && entry(arrays, "glGenVertexArrays") &&
            entry(activate, "glBindVertexArray") && entry(freeArrays, "glDeleteVertexArrays") &&
            entry(enable, "glEnableVertexAttribArray") && entry(input, "glVertexAttribPointer") &&
            entry(attribute, "glGetAttribLocation") && entry(mipmaps, "glGenerateMipmap");
    }
};
static MeshApi gpu = {};

struct Part {
    shape::Surface material;
    GLuint array, buffers[2];
    bool reversed;
};
struct Level {
    Part parts[32];
    unsigned count;
    bool blended;
};

// Non-owning binding snapshot. Keep gate_rig's direct member access.
struct MeshBindings {
    GLuint program;
    GLint lens, tint, emission, attributes, enabled, position, normal, texcoord;
    shading::SectorUniforms lighting;
};
struct MeshProgram {
    HGLRC owner=nullptr;
    MeshBindings bindings{};
    void release() {
        if (bindings.program && owner==wglGetCurrentContext()) api.deleteProgram(bindings.program);
        bindings={};
        owner=nullptr;
    }
};
static MeshProgram meshProgram;

struct Resident : MeshBindings {
    Resident() : MeshBindings{} {}
    Level levels[2]{};
    GLuint maps[17]{};
    unsigned threshold=0;
    float low[3]{}, high[3]{};
    // Far simplification may extend past the Near bounds used for MFD fitting.
    float worldLow[3]{}, worldHigh[3]{};
    void release();
    bool upload(const shape::Model&,GLenum* error=nullptr,const char* path=nullptr);
    int lod(float focal, float nearZ) const;
    int lod(float focal, float nearZ, const float* projection, int height,
            const Instance* worldInstance=nullptr,DrawTrace* trace=nullptr) const;
};

inline void Resident::release() {
    for (auto& level:levels) {
        for (unsigned j=0;j<level.count;++j) {
            auto& part=level.parts[j];
            gpu.freeArrays(1,&part.array);
            gpu.freeBuffers(2,part.buffers);
            part={};
        }
        level.count=0;
        level.blended=false;
    }
    glDeleteTextures(_countof(maps),maps);
    memset(maps,0,sizeof maps);
    program=0;
}

bool uploadImage(GLuint& id, const shape::Map& data) {
    glGenTextures(1, &id);
    if (!id) return false;
    glBindTexture(GL_TEXTURE_2D, id);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS, 0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS, 0);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, data.width, data.height, 0,
                 GL_RGBA, GL_UNSIGNED_BYTE, data.rgba.data());
    glPopClientAttrib();
    gpu.mipmaps(GL_TEXTURE_2D);
    GLint w = 0, h = 0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_WIDTH, &w);
    glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_HEIGHT, &h);
    return unsigned(w) == data.width && unsigned(h) == data.height;
}

template<typename T>
bool uploadBuffer(GLenum target, GLuint id, const std::vector<T>& data) {
    gpu.bind(target, id);
    const GLsizeiptr bytes = data.size()*sizeof(T);
    gpu.fill(target, bytes, data.data(), GL_STATIC_DRAW);
    GLint actual = 0;
    gpu.inspect(target, GL_BUFFER_SIZE, &actual);
    return actual == bytes;
}

void input(GLint slot, int width, size_t offset) {
    gpu.enable(slot);
    gpu.input(slot, width, GL_FLOAT, GL_FALSE, sizeof(shape::Vertex), reinterpret_cast<const void*>(offset));
}

bool uploadPart(const Resident& asset, Part& part, const shape::Part& data) {
    part.material = data.surface;
    // Some resolver meshes wind against their normals. Determine the sign
    // once at upload, skipping degenerate faces.
    part.reversed=false;
    for (size_t j=0;j+2<data.indices.size();j+=3) {
        const auto& a=data.vertices[data.indices[j]];
        const auto& b=data.vertices[data.indices[j+1]];
        const auto& c=data.vertices[data.indices[j+2]];
        float frame[9];
        for (int k=0;k<3;++k) {
            frame[k]=b.position[k]-a.position[k];
            frame[k+3]=c.position[k]-a.position[k];
            frame[k+6]=a.normal[k]+b.normal[k]+c.normal[k];
        }
        float sign=determinant(frame);
        if (std::abs(sign)>1e-10f) { part.reversed=sign<0; break; }
    }
    gpu.arrays(1, &part.array);
    gpu.buffers(2, part.buffers);
    if (!part.array || !part.buffers[0] || !part.buffers[1]) return false;
    gpu.activate(part.array);
    if (!uploadBuffer(GL_ARRAY_BUFFER, part.buffers[0], data.vertices) ||
        !uploadBuffer(GL_ELEMENT_ARRAY_BUFFER, part.buffers[1], data.indices)) return false;
    input(asset.position, 3, offsetof(shape::Vertex, position));
    input(asset.normal, 3, offsetof(shape::Vertex, normal));
    input(asset.texcoord, 2, offsetof(shape::Vertex, uv));
    return true;
}

bool compile(MeshBindings& asset) {
    const GLuint p = api.program(vertex, shading::fragment);
    if (!p) return false;
    asset.program = p;
    api.use(p);
    asset.lighting.locate(p);
    asset.lens = api.uniform(p, "lens");
    asset.tint = api.uniform(p, "tint");
    asset.emission = api.uniform(p, "emission");
    asset.attributes = api.uniform(p, "attributes");
    asset.enabled = api.uniform(p, "enabledMaps");
    asset.position = gpu.attribute(p, "position");
    asset.normal = gpu.attribute(p, "normal");
    asset.texcoord = gpu.attribute(p, "texcoord");
    const GLint paint = api.uniform(p, "paint"), surface = api.uniform(p, "surface");
    const GLint lamps = api.uniform(p, "lamps");
    if (asset.lens < 0 || asset.tint < 0 || asset.emission < 0 ||
        asset.attributes < 0 || asset.enabled < 0 || asset.position < 0 || asset.normal < 0 ||
        asset.texcoord < 0 || paint < 0 || surface < 0 || lamps < 0) return false;
    api.setInt(paint, 0);
    api.setInt(surface, 1);
    api.setInt(lamps, 2);
    return true;
}

struct PartMaps {
    uint32_t indices[3] = {UINT32_MAX, UINT32_MAX, UINT32_MAX};

    void bind(const Resident& asset, unsigned unit, uint32_t index) {
        if (indices[unit] == index) return;
        api.activeTexture(GL_TEXTURE0 + unit);
        glBindTexture(GL_TEXTURE_2D, asset.maps[index]);
        indices[unit] = index;
    }
};

namespace {
bool verified(); // engine_bridge.cpp checks the image base and full executable digest.
}

inline int liveBrightness() {
    __try {
        const unsigned value=*reinterpret_cast<const volatile unsigned*>(0x5B2C9C);
        if (value<=255) return int(value);
    } __except(EXCEPTION_EXECUTE_HANDLER) {}
    return -1;
}

inline int savedBrightness() {
    unsigned value=128;
    if (FILE* file=fopen("space.sav","rb")) {
        if (fseek(file,0xdc,SEEK_SET) || fread(&value,sizeof value,1,file)!=1 || value>255)
            value=128;
        fclose(file);
    }
    return int(value);
}

inline float brightness() {
    static const bool pinned=uintptr_t(GetModuleHandleW(nullptr))==0x400000 && verified();
    int value=pinned ? liveBrightness() : -1;
    if (value<0) {
        static const int saved=savedBrightness();
        value=saved;
    }
    // Retail LUT evaluated at mid-grey (128 -> sqrt(255*128) ~= 181).
    // Keep fractional shifts so a slider step cannot cause a visible jump.
    return 1.f+(value*.5f-64.f)*53.f/(128.f*128.f);
}

void render(const Resident& asset, const Part& part, PartMaps& maps, float gain, bool reflected) {
    // Positive camera Z reverses glTF winding. Lens and viewport Y flips cancel.
    glFrontFace(reflected!=part.reversed ? GL_CCW : GL_CW);
    const shape::Surface& m = part.material;
    gpu.activate(part.array);
    maps.bind(asset, 0, m.colorMap);
    maps.bind(asset, 1, m.metalMap);
    maps.bind(asset, 2, m.lightMap);
    api.setVector(asset.enabled, float(m.colorMap != 0), float(m.metalMap != 0), float(m.lightMap != 0));
    api.setColor(asset.tint, m.tint[0], m.tint[1], m.tint[2], m.tint[3]);
    api.setVector(asset.emission, m.emission[0], m.emission[1], m.emission[2]);
    api.setVector(asset.attributes, m.metallic, m.roughness, gain);
    glDrawElements(GL_TRIANGLES, m.indices, GL_UNSIGNED_INT, nullptr);
}

inline bool Resident::upload(const shape::Model& model,GLenum* error,const char* path) {
    if (!wglGetCurrentContext()) return false;
    // Errors are sticky across the retail GL and bridge paths. Consume all
    // prior flags before the first upload operation, even on a retry.
    static unsigned staleReports=0;
    for (GLenum stale=glGetError();stale!=GL_NO_ERROR;stale=glGetError()) {
        if (staleReports<16) {
            ++staleReports;
            if (FILE* log=fopen("OpenGLid.log","a")) {
                fprintf(log,"Bridge pre-upload: packFile=%s staleGlError=0x%x context=%p\n",
                    path ? path : "-",stale,wglGetCurrentContext());
                fclose(log);
            }
        }
    }
    if (!api.load() || !gpu.load() || model.levels[0].parts.empty()) {
        if (error) *error=glGetError();
        return false;
    }
    GLint vao,buffer,previous;
    glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&vao);
    glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&buffer);
    glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
    glPushAttrib(GL_TEXTURE_BIT);
    api.activeTexture(GL_TEXTURE0);
    // The bridge owns one context from init to shutdown, including periods
    // when its last resident has just been evicted.
    const auto currentContext=wglGetCurrentContext();
    bool ok=meshProgram.owner==currentContext;
    if (!meshProgram.owner) {
        ++cadence::performance().shaderCompiles;
        meshProgram.owner=currentContext;
        ok=compile(meshProgram.bindings);
        if (!ok) meshProgram.release();
    }
    if (ok) static_cast<MeshBindings&>(*this)=meshProgram.bindings;
    for (size_t j=0;ok && j<model.maps.size();++j) ok=uploadImage(maps[j+1],model.maps[j]);
    threshold=model.threshold;
    for (int k=0;k<3;++k) { low[k]=32; high[k]=-32; }
    for (int l=0;l<2;++l) {
        auto& level=levels[l];
        if (l) {
            memcpy(worldLow,low,sizeof low);
            memcpy(worldHigh,high,sizeof high);
        }
        float* lo=l ? worldLow : low;
        float* hi=l ? worldHigh : high;
        for (auto& part:model.levels[l].parts) {
            if (!ok) break;
            ok=uploadPart(*this,level.parts[level.count++],part);
            level.blended |= part.surface.blend!=0;
            for (auto& v:part.vertices) for (int k=0;k<3;++k) {
                lo[k]=(std::min)(lo[k],v.position[k]);
                hi[k]=(std::max)(hi[k],v.position[k]);
            }
        }
    }
    api.use(previous);
    gpu.activate(vao);
    gpu.bind(GL_ARRAY_BUFFER,buffer);
    glPopAttrib();
    const GLenum status=glGetError();
    if (error) *error=status;
    if (!ok || status!=GL_NO_ERROR) { release(); return false; }
    return true;
}

namespace {
float lodScale();
int worldLod(const Instance&,float pixels,float limit);
}

inline int Resident::lod(float focal,float nearZ) const {
    GLfloat projection[16];
    GLint viewport[4];
    glGetFloatv(GL_PROJECTION_MATRIX,projection);
    glGetIntegerv(GL_VIEWPORT,viewport);
    return lod(focal,nearZ,projection,viewport[3]);
}

// Only ordinary world meshes opt into rejection (-1) and temporal history.
// Gate articulation and single-object views still use the stateless LOD path.
inline int Resident::lod(float focal,float nearZ,const float* p,int height,const Instance* instance,DrawTrace* trace) const {
    if (!instance && !levels[1].count) return 0;
    GLfloat m[16];
    glGetFloatv(GL_MODELVIEW_MATRIX,m);
    const float* lo=instance ? worldLow : low;
    const float* hi=instance ? worldHigh : high;
    float bottom=1e30f,top=-1e30f;
    unsigned outside=15;
    bool behind=true,clipped=false;
    for (int corner=0;corner<8;++corner) {
        float x=m[12],y=m[13],z=m[14];
        for (int k=0;k<3;++k) {
            float v=(corner&(1<<k)) ? hi[k] : lo[k];
            x+=m[4*k]*v;
            y+=m[4*k+1]*v;
            z+=m[4*k+2]*v;
        }
        // Engine camera Z is positive forward. Only a wholly rearward
        // box can be discarded when any corner touches the near plane.
        behind &= z<=0;
        const unsigned bit=1u<<corner;
        if (trace && instance && z>instance->farZ) trace->farMask|=bit;
        if (z<=nearZ) {
            if (trace) trace->nearMask|=bit;
            clipped=true;
            continue;
        }
        if (instance && (outside || trace)) {
            // Match the vertex shader and Glide's pixel-space glOrtho.
            const float cx=p[0]*(instance->cx*z+focal*x)+p[12]*z;
            const float cy=p[5]*(instance->cy*z-focal*y)+p[13]*z;
            const float margin=1.08f*z;
            if (trace) {
                if (cx < -z) trace->left|=bit;
                if (cx > z) trace->right|=bit;
                if (cy < -z) trace->bottom|=bit;
                if (cy > z) trace->top|=bit;
            }
            outside &= (cx < -margin ? 1u : 0u) | (cx > margin ? 2u : 0u) |
                       (cy < -margin ? 4u : 0u) | (cy > margin ? 8u : 0u);
        }
        bottom=(std::min)(bottom,y/z);
        top=(std::max)(top,y/z);
    }
    if (instance && (behind || (!clipped && outside))) return -1;
    if (clipped || !levels[1].count) return 0;
    const float pixels=(top-bottom)*focal*std::abs(p[5])*height*.5f;
    const float limit=threshold*(std::max)(.25f,height/2160.f)*lodScale();
    return instance ? worldLod(*instance,pixels,limit) : int(pixels<limit);
}

// Keep the driver's pixel-space projection and depth range. After division
// the third coordinate is exactly Glide's reciprocal W.
class BatchScope {
    static constexpr GLenum framebufferSRGB=0x8DB9;
    GLint vao=0,previous=0,viewport[4]{};
    GLfloat projection[16]{};
    const GLboolean srgb;
    const bool meshes;
    const shading::SectorUniforms* lighting;
public:
    BatchScope(const BatchScope&)=delete;
    BatchScope& operator=(const BatchScope&)=delete;
    explicit BatchScope(const Instance& first)
        : srgb(glIsEnabled(framebufferSRGB)),meshes(first.asset.mesh!=nullptr),
          lighting(meshes ? &first.asset.mesh->lighting : nullptr) {
        if (meshes) {
            glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&vao);
            glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
            glGetFloatv(GL_PROJECTION_MATRIX,projection);
            glGetIntegerv(GL_VIEWPORT,viewport);
            api.use(first.asset.mesh->program);
        }
        // Resolver display lists may also set the current color.
        glPushAttrib(GL_ENABLE_BIT|GL_DEPTH_BUFFER_BIT|GL_COLOR_BUFFER_BIT|GL_POLYGON_BIT|
                     GL_TEXTURE_BIT|GL_TRANSFORM_BIT|GL_VIEWPORT_BIT|(meshes ? 0 : GL_CURRENT_BIT));
        glDisable(GL_COLOR_SUM);
        glDisable(framebufferSRGB); // GL_FRAMEBUFFER_SRGB: the shader already encodes sRGB.
        glEnable(GL_CULL_FACE);
        glCullFace(GL_BACK);
        glDisable(GL_POLYGON_OFFSET_FILL);
        glDisable(GL_ALPHA_TEST);
        glDisable(GL_FOG);
        glDisable(GL_LIGHTING);
        glEnable(GL_DEPTH_TEST);
        glDepthFunc(GL_LEQUAL);
        glEnable(GL_CLIP_PLANE0);
        glEnable(GL_CLIP_PLANE1);
        glMatrixMode(GL_MODELVIEW);
        glPushMatrix();
    }
    ~BatchScope() {
        if (meshes) {
            lighting->apply({});
            gpu.activate(vao);
            api.use(previous);
        }
        glMatrixMode(GL_MODELVIEW);
        glPopMatrix();
        if (api.activeTexture) api.activeTexture(GL_TEXTURE0);
        glPopAttrib();
        if (srgb) glEnable(framebufferSRGB);
    }
    bool submit(const Instance& i,bool forceNear=false,bool worldMesh=false,DrawTrace* trace=nullptr) const;
};

inline bool BatchScope::submit(const Instance& i,bool forceNear,bool worldMesh,DrawTrace* trace) const {
    const bool reflected=(determinant(i.mat)<0)!=(determinant(i.asset.axes)<0);
    if (!meshes) glFrontFace(reflected ? GL_CCW : GL_CW);
    glDisable(GL_BLEND);
    glDepthMask(GL_TRUE);
    glLoadIdentity();
    GLdouble front[]={0,0,1,-i.nearZ}, back[]={0,0,-1,i.farZ};
    // Retail admits INDPNDCE by module. Once any module admits the whole
    // station, the module far plane can bisect even its near-detail mesh.
    // Keep the bridge's depth ceiling and the normal near/side clipping.
    if (worldMesh && i.asset.study && !strcmp(i.asset.study,"independence_base"))
        back[3]=32768;
    if (!i.asset.mesh) { front[2]=-i.nearZ; front[3]=1; back[2]=i.farZ; back[3]=-1; }
    glClipPlane(GL_CLIP_PLANE0,front);
    glClipPlane(GL_CLIP_PLANE1,back);
    const float lens[]={i.focal,0,0,0, 0,-i.focal,0,0, i.cx,i.cy,0,1, 0,0,1,0};
    if (!i.asset.mesh) glLoadMatrixf(lens);
    auto transform=[](const float* m,const float* t) {
        const float a[]={m[0],m[1],m[2],0,m[3],m[4],m[5],0,m[6],m[7],m[8],0,t[0],t[1],t[2],1};
        glMultMatrixf(a);
    };
    transform(i.mat,i.pos);
    transform(i.asset.axes,i.asset.offset);

    if (i.asset.mesh) {
        const auto& mesh=*i.asset.mesh;
        const int index=forceNear ? 0 : mesh.lod(i.focal,i.nearZ,projection,viewport[3],worldMesh ? &i : nullptr,trace);
        if (trace) trace->level=index;
        if (index<0) return false;
        // A shared program may draw a ship immediately after a station.
        mesh.lighting.apply(worldMesh ? i.sector : SectorLight{},
                            worldMesh && shading::eligibleHull(i.asset.study));
        api.setVector(mesh.lens,i.cx,i.cy,i.focal);
        const Level& level=mesh.levels[index];
        PartMaps maps;
        const float gain=worldMesh && i.sector.enabled ? 1.f : brightness();
        for (unsigned pass=0;pass<2;++pass) {
            if (pass) {
                if (!level.blended) break;
                glEnable(GL_BLEND);
                glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
                glDepthMask(GL_FALSE);
            }
            for (unsigned j=0;j<level.count;++j)
                if (level.parts[j].material.blend==pass) {
                    render(mesh,level.parts[j],maps,gain,reflected);
                    if (trace) trace->triangles+=level.parts[j].material.indices/3;
                }
        }
    } else glCallList(i.asset.list);
    return true;
}

inline void draw(const Instance& i,bool forceNear=false) {
    BatchScope batch(i);
    batch.submit(i,forceNear);
}
}
