// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cstdio>
#include <cstddef>
#include "airframe.h"
#include "drive.h"
#include "shape.h"
#include "contact.h"
#include "shading.h"
#include "scene.h"

namespace airframe {
namespace {
using scene::api;
using scene::entry;
using registration::Vec;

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
MeshApi gpu = {};

struct Part {
    shape::Surface material;
    GLuint array, buffers[2];
};
struct Level {
    Part parts[32];
    unsigned count;
};
struct Asset {
    Level levels[2];
    GLuint program, maps[17], footprint;
    GLint transform, lens, tint, emission, attributes, enabled, position, normal, texcoord;
    uint32_t threshold;
    float minimum[3], maximum[3];
};
Asset asset = {};
bool tried = false, ready = false;
int previousLevel = -1;
unsigned samples[2] = {};

struct Bindings {
    GLint array, buffer, program;
    Bindings() {
        glGetIntegerv(GL_VERTEX_ARRAY_BINDING, &array);
        glGetIntegerv(GL_ARRAY_BUFFER_BINDING, &buffer);
        glGetIntegerv(GL_CURRENT_PROGRAM, &program);
        glPushAttrib(GL_ALL_ATTRIB_BITS);
    }
    ~Bindings() {
        gpu.activate(array);
        gpu.bind(GL_ARRAY_BUFFER, buffer);
        api.use(program);
        glPopAttrib();
    }
};

void discard() {
    if (asset.program) api.deleteProgram(asset.program);
    for (auto& level : asset.levels) {
        for (unsigned i = 0; i < level.count; ++i) {
            Part& p = level.parts[i];
            if (p.array) gpu.freeArrays(1, &p.array);
            gpu.freeBuffers(2, p.buffers);
        }
    }
    for (GLuint id : asset.maps) if (id) glDeleteTextures(1, &id);
    if (asset.footprint) glDeleteTextures(1,&asset.footprint);
    asset = {};
    ready = false;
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

bool uploadPart(Part& part, const shape::Part& data) {
    part.material = data.surface;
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

bool compile() {
    const GLuint p = api.program(shading::vertex, shading::fragment);
    if (!p) return false;
    asset.program = p;
    api.use(p);
    asset.transform = api.uniform(p, "objectToCamera");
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
    if (asset.transform < 0 || asset.lens < 0 || asset.tint < 0 || asset.emission < 0 ||
        asset.attributes < 0 || asset.enabled < 0 || asset.position < 0 || asset.normal < 0 ||
        asset.texcoord < 0 || paint < 0 || surface < 0 || lamps < 0) return false;
    api.setInt(paint, 0);
    api.setInt(surface, 1);
    api.setInt(lamps, 2);
    return true;
}

bool upload(const shape::Model& model) {
    if (!gpu.load()) return false;
    Bindings bindings;
    if (!compile()) return false;
    api.activeTexture(GL_TEXTURE0);
    for (unsigned i = 0; i < model.maps.size(); ++i)
        if (!uploadImage(asset.maps[i+1], model.maps[i])) return false;
    for (unsigned i = 0; i < 2; ++i) {
        Level& level = asset.levels[i];
        for (const auto& p : model.levels[i].parts) {
            if (!uploadPart(level.parts[level.count++], p)) return false;
            if (!i) for (const auto& v : p.vertices) {
                for (int axis = 0; axis < 3; ++axis) {
                    if (v.position[axis] < asset.minimum[axis]) asset.minimum[axis] = v.position[axis];
                    if (v.position[axis] > asset.maximum[axis]) asset.maximum[axis] = v.position[axis];
                }
            }
        }
    }
    asset.threshold = model.threshold;
    // A rejected or unavailable shadow is independent of the hull upload.
    try {
        shape::Map falloff;
        if (contact::stamp(model.levels[0],falloff) && !uploadImage(asset.footprint,falloff)) {
            if (asset.footprint) glDeleteTextures(1,&asset.footprint);
            asset.footprint=0;
        }
    } catch (...) {
        if (asset.footprint) glDeleteTextures(1,&asset.footprint);
        asset.footprint=0;
    }
    GlideMsg("Contact: mask=%u\n",unsigned(asset.footprint!=0));
    GlideMsg("Model: Kite 07 SHP1 %08x ready, triangles=%u/%u maps=%u threshold=%u\n",
             model.crc, model.levels[0].triangles, model.levels[1].triangles,
             unsigned(model.maps.size()), model.threshold);
    return true;
}

bool load(FILE* file) {
    if (std::fseek(file, 0, SEEK_END)) return false;
    const long n = std::ftell(file);
    if (n < 12 || size_t(n) > sizeof(shape::Header)+shape::limit || std::fseek(file, 0, SEEK_SET))
        return false;
    shape::Model model = {};
    {
        std::vector<uint8_t> bytes(n);
        if (std::fread(bytes.data(), 1, bytes.size(), file) != bytes.size() ||
            !shape::parse(bytes.data(), bytes.size(), model)) return false;
    }
    return upload(model);
}

void prepare() {
    tried = true;
    FILE* file = std::fopen("LabShape.pack", "rb");
    if (file) {
        try { ready = load(file); } catch (...) { ready = false; }
        std::fclose(file);
    }
    if (!ready) {
        discard();
        GlideMsg("Model: unavailable, retaining original geometry\n");
    }
}

void map(unsigned unit, uint32_t index) {
    api.activeTexture(GL_TEXTURE0 + unit);
    glBindTexture(GL_TEXTURE_2D, asset.maps[index]);
}

void render(const Part& part) {
    const shape::Surface& m = part.material;
    gpu.activate(part.array);
    map(0, m.colorMap);
    map(1, m.metalMap);
    map(2, m.lightMap);
    api.setVector(asset.enabled, float(m.colorMap != 0), float(m.metalMap != 0), float(m.lightMap != 0));
    api.setColor(asset.tint, m.tint[0], m.tint[1], m.tint[2], m.tint[3]);
    api.setVector(asset.emission, m.emission[0], m.emission[1], m.emission[2]);
    api.setVector(asset.attributes, m.metallic, m.roughness, .5f);
    glDrawElements(GL_TRIANGLES, m.indices, GL_UNSIGNED_INT, nullptr);
}

void column(GLfloat* out, Vec v, float w) {
    out[0] = float(v.x);
    out[1] = float(v.y);
    out[2] = float(v.z);
    out[3] = w;
}

double projectedHeight(const registration::Frame& at, Vec origin, double scale,
                       const registration::DepthGrid& background) {
    registration::Box bounds;
    for (unsigned i = 0; i < 8; ++i) {
        const Vec v = origin + (at.across*(i&1 ? asset.maximum[0] : asset.minimum[0]) +
            at.up*(i&2 ? asset.maximum[1] : asset.minimum[1]) +
            at.forward*(i&4 ? asset.maximum[2] : asset.minimum[2]))*scale;
        if (!bounds.project(v, at.view)) return 0;
    }
    if (!background.behind(bounds)) return 0;
    if (at.view.units != 1 && (bounds.left < 274 || bounds.right > 616 ||
                               bounds.top < 280 || bounds.bottom > 392)) return 0;
    return (bounds.bottom-bounds.top)*OpenGL.WindowHeight/480.0;
}
} // namespace

bool available() { return ready; }
unsigned footprint() { return ready ? asset.footprint : 0; }

bool draw(const registration::Frame& at, const registration::DepthGrid& background) {
    if (!tried) prepare();
    if (!ready) return false;
    // Keep the twin nozzle midpoint at the drive landmark. The body is deliberately original.
    const double scale = drive::modelScale;
    const Vec exhaust = at.world(0,0,-6.75);
    const Vec origin = exhaust + (at.forward*6.75 - at.up*.04)*scale;
    if (!(origin.z < -12)) return false;
    GLfloat matrix[16];
    const double size = scale*at.view.units;
    column(matrix, at.across*size, 0);
    column(matrix+4, at.up*size, 0);
    column(matrix+8, at.forward*size, 0);
    column(matrix+12, origin*at.view.units, 1);

    const double height = projectedHeight(at, origin, scale, background);
    if (!(height > 0)) return false;
    const double boundary = asset.threshold * (previousLevel == 0 ? .90 : 1.0);
    const int index = height >= boundary ? 0 : 1;
    if (!samples[index]) GlideMsg("Model: drawing %s at %.1f px\n", index ? "far" : "near", height);
    previousLevel = index;
    ++samples[index];

    Bindings bindings;
    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDisable(GL_COLOR_SUM);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glDepthMask(GL_TRUE);
    glEnable(GL_CULL_FACE);
    glFrontFace(GL_CCW);
    glCullFace(GL_BACK);
    api.use(asset.program);
    api.setVector(asset.lens, float(at.view.x), float(at.view.y), float(registration::focal));
    api.setMatrix(asset.transform, 1, GL_FALSE, matrix);
    const Level& level = asset.levels[index];
    for (unsigned i = 0; i < level.count; ++i)
        if (!level.parts[i].material.blend) render(level.parts[i]);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    for (unsigned i = 0; i < level.count; ++i)
        if (level.parts[i].material.blend) render(level.parts[i]);
    return true;
}

void release() {
    if (ready) GlideMsg("Model: submitted near=%u far=%u\n", samples[0], samples[1]);
    discard();
    gpu = {};
    tried = false;
    previousLevel = -1;
    samples[0] = samples[1] = 0;
}
} // namespace airframe
