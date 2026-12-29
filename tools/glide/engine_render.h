// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "engine_bridge.h"
#include "engine_catalog.h"
#include <cstdio>
#include "shape.h"
#include <windows.h>
#include <GL/gl.h>
#include "scene.h"
#include "shading.h"
#include <algorithm>

namespace engine_bridge {
struct Instance {
    unsigned viewGen, objectPtr, modelPtr;
    float pos[3], mat[9];
    float cx, cy, focal, nearZ, farZ;
    Asset asset;
};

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
};

struct Resident {
    Level levels[2]{};
    GLuint program=0, maps[17]{};
    GLint lens, tint, emission, attributes, enabled, position, normal, texcoord;
    unsigned threshold;
    float low[3], high[3];
    void release();
    bool upload(const shape::Model&);
    int lod(float focal, float nearZ) const;
};

inline void Resident::release() {
    if (program) api.deleteProgram(program);
    for (auto& level:levels) {
        for (unsigned j=0;j<level.count;++j) {
            auto& part=level.parts[j];
            gpu.freeArrays(1,&part.array);
            gpu.freeBuffers(2,part.buffers);
            part={};
        }
        level.count=0;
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

bool compile(Resident& asset) {
    const GLuint p = api.program(vertex, shading::fragment);
    if (!p) return false;
    asset.program = p;
    api.use(p);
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

inline bool Resident::upload(const shape::Model& model) {
    if (!api.load() || !gpu.load() || model.levels[0].parts.empty()) return false;
    GLint vao,buffer,previous;
    glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&vao);
    glGetIntegerv(GL_ARRAY_BUFFER_BINDING,&buffer);
    glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
    glPushAttrib(GL_TEXTURE_BIT);
    api.activeTexture(GL_TEXTURE0);
    bool ok=compile(*this);
    for (size_t j=0;ok && j<model.maps.size();++j) ok=uploadImage(maps[j+1],model.maps[j]);
    threshold=model.threshold;
    for (int k=0;k<3;++k) { low[k]=32; high[k]=-32; }
    for (int l=0;l<2;++l) {
        auto& level=levels[l];
        for (auto& part:model.levels[l].parts) {
            if (!ok) break;
            ok=uploadPart(*this,level.parts[level.count++],part);
            if (!l) for (auto& v:part.vertices) for (int k=0;k<3;++k) {
                low[k]=(std::min)(low[k],v.position[k]);
                high[k]=(std::max)(high[k],v.position[k]);
            }
        }
    }
    api.use(previous);
    gpu.activate(vao);
    gpu.bind(GL_ARRAY_BUFFER,buffer);
    glPopAttrib();
    if (!ok || glGetError()!=GL_NO_ERROR) { release(); return false; }
    return true;
}

inline int Resident::lod(float focal,float nearZ) const {
    GLfloat m[16],projection[16];
    GLint viewport[4];
    glGetFloatv(GL_MODELVIEW_MATRIX,m);
    glGetFloatv(GL_PROJECTION_MATRIX,projection);
    glGetIntegerv(GL_VIEWPORT,viewport);
    float bottom=1e30f,top=-1e30f;
    for (int corner=0;corner<8;++corner) {
        float y=m[13], z=m[14];
        for (int k=0;k<3;++k) {
            float v=(corner&(1<<k)) ? high[k] : low[k];
            y+=m[4*k+1]*v;
            z+=m[4*k+2]*v;
        }
        if (z<=nearZ) return 0;
        bottom=(std::min)(bottom,y/z);
        top=(std::max)(top,y/z);
    }
    return levels[1].count && (top-bottom)*focal*std::abs(projection[5])*viewport[3]*.5f<threshold;
}

// The bridge still supplies pre-loader assembly frames. Recognize only
// catalogued scale/translation pairs, leaving arbitrary resolver poses intact.
inline const engine_catalog::Assembly* legacyAssembly(const Asset& asset) {
    const auto m=asset.axes;
    if (m[1] || m[2] || m[3] || m[4] || m[6] || m[8]) return nullptr;
    for (const auto& a:engine_catalog::assemblies)
        if (m[0]==a.scale[0] && m[5]==a.scale[1] && m[7]==-a.scale[2] &&
            std::abs(asset.offset[0]-a.offset[0])<1e-7f &&
            std::abs(asset.offset[1]+a.offset[2])<1e-7f &&
            std::abs(asset.offset[2]-a.offset[1])<1e-7f) return &a;
    return nullptr;
}

// Keep the driver's pixel-space projection and depth range. After division
// the third coordinate is exactly Glide's reciprocal W.
inline void draw(const Instance& i) {
    constexpr GLenum framebufferSRGB=0x8DB9;
    const GLboolean srgb=glIsEnabled(framebufferSRGB);
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glDisable(GL_COLOR_SUM);
    glDisable(framebufferSRGB); // GL_FRAMEBUFFER_SRGB: the shader already encodes sRGB.
    glEnable(GL_CULL_FACE);
    glCullFace(GL_BACK);
    const bool reflected=(determinant(i.mat)<0)!=(determinant(i.asset.axes)<0);
    glFrontFace(reflected ? GL_CCW : GL_CW);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
    glDepthFunc(GL_LEQUAL);
    glMatrixMode(GL_MODELVIEW);
    glPushMatrix();
    glLoadIdentity();
    GLdouble front[]={0,0,1,-i.nearZ}, back[]={0,0,-1,i.farZ};
    if (!i.asset.mesh) { front[2]=-i.nearZ; front[3]=1; back[2]=i.farZ; back[3]=-1; }
    glClipPlane(GL_CLIP_PLANE0,front);
    glClipPlane(GL_CLIP_PLANE1,back);
    glEnable(GL_CLIP_PLANE0);
    glEnable(GL_CLIP_PLANE1);
    const float lens[]={i.focal,0,0,0, 0,-i.focal,0,0, i.cx,i.cy,0,1, 0,0,1,0};
    if (!i.asset.mesh) glLoadMatrixf(lens);
    auto transform=[](const float* m,const float* t) {
        const float a[]={m[0],m[1],m[2],0,m[3],m[4],m[5],0,m[6],m[7],m[8],0,t[0],t[1],t[2],1};
        glMultMatrixf(a);
    };
    transform(i.mat,i.pos);
    if (const auto* a=legacyAssembly(i.asset)) {
        glTranslatef(a->offset[0],a->offset[1],a->offset[2]);
        glScalef(a->scale[0],a->scale[1],a->scale[2]);
    } else transform(i.asset.axes,i.asset.offset);

    if (i.asset.mesh) {
        const auto& mesh=*i.asset.mesh;
        GLint vao,previous;
        glGetIntegerv(GL_VERTEX_ARRAY_BINDING,&vao);
        glGetIntegerv(GL_CURRENT_PROGRAM,&previous);
        api.use(mesh.program);
        api.setVector(mesh.lens,i.cx,i.cy,i.focal);
        const Level& level=mesh.levels[mesh.lod(i.focal,i.nearZ)];
        PartMaps maps;
        const float gain=brightness();
        for (unsigned pass=0;pass<2;++pass) {
            if (pass) {
                glEnable(GL_BLEND);
                glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
                glDepthMask(GL_FALSE);
            }
            for (unsigned j=0;j<level.count;++j)
                if (level.parts[j].material.blend==pass) render(mesh,level.parts[j],maps,gain,reflected);
        }
        gpu.activate(vao);
        api.use(previous);
    } else glCallList(i.asset.list);
    glPopMatrix();
    if (api.activeTexture) api.activeTexture(GL_TEXTURE0);
    glPopAttrib();
    if (srgb) glEnable(framebufferSRGB);
}
}
