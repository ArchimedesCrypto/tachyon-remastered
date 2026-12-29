// SPDX-License-Identifier: LGPL-2.1-or-later
#include <cstdio>
#include <cstddef>
#include "airframe.h"
#include "drive.h"
#include "shape.h"
#include "contact.h"
#include "shading.h"
#include "scene.h"
#include "world_hulls.h"
#include "layout.h"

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
    Slices slices;
};
struct Study {
    const char* label;
    const char* path;
    Asset asset{};
    bool tried=false, ready=false;
    int previous[2]={-1,-1};
    unsigned samples[2]={};
    bool world=false;
};
Study kite{"Kite 07","LabShape.pack"};
Study sable{"Sable 18","LabSable.pack"};

// Keep the two revision-selectable studies pinned once used. The other
// studies share the remaining slots, MRU first. No CPU packet survives upload.
Study fleet[] = {
    {"Poseidon", "LabPoseidonHull.pack"},
    {"Pegasus", "LabPegasusHull.pack"},
    {"Phoenix", "LabPhoenixHull.pack"},
    {"Archangel", "LabArchangelHull.pack"},
    {"Cutlass", "LabCutlassHull.pack"},
    {"Battleaxe", "LabBattleaxeHull.pack"},
    {"Mace", "LabMaceHull.pack"},
    {"Claymore", "LabClaymoreHull.pack"},
    {"Warhammer", "LabWarhammerHull.pack"},
};
constexpr unsigned capacity=3;
Study* recent[capacity] = {};
unsigned residents = 0;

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

void discard(Asset& asset) {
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

bool uploadPart(const Asset& asset, Part& part, const shape::Part& data) {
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

bool compile(Asset& asset) {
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

constexpr unsigned worldCapacity=12;
Study worldStudies[world_hulls::count]{};
Study* worldRecent[worldCapacity]{};
// The MRU prefix touched since the last swap is pinned. An over-capacity
// sector may retain a stock model, but cannot churn its visible hulls.
unsigned worldResidents=0, worldPinned=0;

Study* worldStudy(unsigned index) {
    if (index>=world_hulls::count) return nullptr;
    auto& study=worldStudies[index];
    const auto& profile=world_hulls::profiles[index];
    study.world=true;
    study.label=profile.label;
    study.path=profile.path;
    return &study;
}

Study* selectStudy(registration::Hull hull) {
    using registration::Hull;
    if (hull == Hull::Kite) return &kite;
    if (hull == Hull::Sable) return &sable;
    const unsigned index = unsigned(hull) - unsigned(Hull::Poseidon);
    return index < sizeof(fleet)/sizeof(Study) ? &fleet[index] : nullptr;
}

void retire(Study& study) {
    if (study.ready) GlideMsg("Model: submitted near=%u far=%u with %s\n",
        study.samples[0],study.samples[1],study.label);
    discard(study.asset);
    study = Study{study.label,study.path};
}

void touch(Study& study) {
    if (&study == &kite || &study == &sable) return;
    if (study.world) {
        unsigned i=0;
        while (i<worldResidents && worldRecent[i]!=&study) ++i;
        if (i>=worldPinned) ++worldPinned;
        if (i==worldResidents) ++worldResidents;
        for (;i;--i) worldRecent[i]=worldRecent[i-1];
        worldRecent[0]=&study;
        return;
    }
    unsigned i = 0;
    while (i < residents && recent[i] != &study) ++i;
    if (i == residents) ++residents;
    for (; i; --i) recent[i] = recent[i-1];
    recent[0] = &study;
}

bool upload(Study& study, const shape::Model& model) {
    auto& asset=study.asset;
    if (!gpu.load()) return false;
    // Evict only after CRC and geometry validation, before allocating GPU objects.
    if (study.world) {
        if (worldResidents==worldCapacity) {
            retire(*worldRecent[--worldResidents]);
            worldRecent[worldResidents]=nullptr;
        }
    } else if (residents + kite.ready + sable.ready == capacity) {
        retire(*recent[--residents]);
        recent[residents] = nullptr;
    }
    Bindings bindings;
    if (!compile(asset)) return false;
    api.activeTexture(GL_TEXTURE0);
    for (unsigned i = 0; i < model.maps.size(); ++i)
        if (!uploadImage(asset.maps[i+1], model.maps[i])) return false;
    for (unsigned i = 0; i < 2; ++i) {
        Level& level = asset.levels[i];
        for (const auto& p : model.levels[i].parts) {
            if (!uploadPart(asset, level.parts[level.count++], p)) return false;
            for (const auto& v : p.vertices) {
                asset.slices.add(v.position);
                if (i) continue;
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
    GlideMsg("Model: %s SHP1 %08x ready, triangles=%u/%u maps=%u threshold=%u\n",
             study.label, model.crc, model.levels[0].triangles, model.levels[1].triangles,
             unsigned(model.maps.size()), model.threshold);
    return true;
}

bool load(Study& study, FILE* file) {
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
    return upload(study, model);
}

void prepare(Study& study) {
    study.tried = true;
    FILE* file = std::fopen(study.path, "rb");
    if (file) {
        try { study.ready = load(study,file); } catch (...) { study.ready = false; }
        std::fclose(file);
    }
    if (!study.ready) {
        discard(study.asset);
        GlideMsg("Model: %s unavailable, retaining original geometry\n",study.label);
    }
}

// Valid only inside one submit, where no other code changes texture bindings.
struct PartMaps {
    uint32_t indices[3] = {UINT32_MAX, UINT32_MAX, UINT32_MAX};

    void bind(const Asset& asset, unsigned unit, uint32_t index) {
        if (indices[unit] == index) return;
        api.activeTexture(GL_TEXTURE0 + unit);
        glBindTexture(GL_TEXTURE_2D, asset.maps[index]);
        indices[unit] = index;
    }
};

void render(const Asset& asset, const Part& part, PartMaps& maps) {
    const shape::Surface& m = part.material;
    gpu.activate(part.array);
    maps.bind(asset, 0, m.colorMap);
    maps.bind(asset, 1, m.metalMap);
    maps.bind(asset, 2, m.lightMap);
    api.setVector(asset.enabled, float(m.colorMap != 0), float(m.metalMap != 0), float(m.lightMap != 0));
    api.setColor(asset.tint, m.tint[0], m.tint[1], m.tint[2], m.tint[3]);
    api.setVector(asset.emission, m.emission[0], m.emission[1], m.emission[2]);
    api.setVector(asset.attributes, m.metallic, m.roughness, 1.0f);
    glDrawElements(GL_TRIANGLES, m.indices, GL_UNSIGNED_INT, nullptr);
}

void column(GLfloat* out, Vec v, float w) {
    out[0] = float(v.x);
    out[1] = float(v.y);
    out[2] = float(v.z);
    out[3] = w;
}

double projectedHeight(const Asset& asset, const registration::Frame& at, Vec origin, double scale,
                       const registration::DepthGrid& background) {
    registration::Box bounds;
    if (at.hull==registration::Hull::World) {
        // Placement already checked the observed world triangles against
        // the depth grid. A station's enclosing box can straddle the eye
        // even when the visible structure is entirely in front of it.
        const double span = at.worldExtent.length();
        // Only fall back when the bounding sphere reaches the near plane.
        // Keep the tighter projected LOD and clearance tests at distance.
        // A reflected station must also clear the near plane with the
        // actual packet corners, even if its retail oriented box cleared.
        if (-at.origin.z - .5*span <= 1.0 && !at.reflected())
            return span*registration::focal * OpenGL.WindowHeight/480.0;
    }
    if ((at.support&registration::Corridor) ||
        (at.hull==registration::Hull::Sable && (at.support&(registration::Handoff|registration::RearZoom)) && origin.z>-12)) {
        if (!asset.slices.project(at,origin,scale,bounds)) return 0;
    } else for (unsigned i = 0; i < 8; ++i) {
        const Vec v = origin + (at.across*(i&1 ? asset.maximum[0] : asset.minimum[0]) +
            at.up*(i&2 ? asset.maximum[1] : asset.minimum[1]) +
            at.forward*(i&4 ? asset.maximum[2] : asset.minimum[2]))*scale;
        if ((at.support&registration::Approach) && !(v.z < -3)) return 0;
        if (!bounds.project(v, at.view)) return 0;
    }
    if (!at.clears(bounds.farQ) || !background.behind(bounds)) return 0;
    if (at.view.units != 1 && (bounds.left < 274 || bounds.right > 616 ||
                               bounds.top < 280 || bounds.bottom > 392)) return 0;
    return (bounds.bottom-bounds.top)*OpenGL.WindowHeight/480.0;
}
} // namespace

void endFrame() { worldPinned=0; }
bool available() { return kite.ready || sable.ready || residents || worldResidents; }
unsigned footprint(bool single) {
    auto& study=single ? sable : kite;
    return study.ready ? study.asset.footprint : 0;
}

// Inner brackets of dials::targetPane, excluding range and shield readouts.
constexpr int paneLeft=7, paneRight=92, paneTop=369, paneBottom=444;

static void clipTarget() {
    const auto r=presentation::active.clip(paneLeft,paneTop,paneRight,paneBottom,
                                            presentation::Origin::UpperLeft).viewport;
    GLint x=r.x,y=r.y,right=x+r.width,top=y+r.height;
    if (glIsEnabled(GL_SCISSOR_TEST)) {
        GLint prior[4];
        glGetIntegerv(GL_SCISSOR_BOX,prior);
        if (prior[0]>x) x=prior[0];
        if (prior[1]>y) y=prior[1];
        if (prior[0]+prior[2]<right) right=prior[0]+prior[2];
        if (prior[1]+prior[3]<top) top=prior[1]+prior[3];
    }
    glEnable(GL_SCISSOR_TEST);
    glScissor(x,y,right>x ? right-x : 0,top>y ? top-y : 0);
}

static bool submit(const registration::Frame& measured, const registration::DepthGrid& background,
                   bool distant, bool survey, const registration::Box* miniature=nullptr) {
    // The Mako zoom limits were measured at the original fitted center.
    // Keep that guard as well as the draw center and actual mesh checks.
    if (measured.hull==registration::Hull::Sable && !centerDepth(measured,-measured.origin.z)) return false;
    const auto at = drive::modelFrame(measured);
    const bool world=at.hull==registration::Hull::World;
    Study* selected = world ? worldStudy(at.worldIndex) : selectStudy(at.hull);
    if (!selected) return false;
    auto& study = *selected;
    if (world && !study.tried && worldPinned==worldCapacity) return false;
    if (!study.tried) prepare(study);
    if (!study.ready) return false;
    touch(study);
    const auto& asset=study.asset;
    double scale = at.scale;
    Vec origin = at.origin;
    double x=at.view.x, y=at.view.y, lens=registration::focal, height=0;
    if (world) {
        // Fit in camera space with a single uniform factor. Restore packet
        // metres first and retain the model's aspect ratio on every axis.
        const auto& lo=asset.minimum;
        const auto& hi=asset.maximum;
        const double span=world_hulls::profiles[at.worldIndex].metres;
        const Vec extent{hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2]};
        if (std::fabs(extent.length()*scale-span)>span*.001) return false;
        if (!(span>0 && at.worldExtent.length()>0)) return false;
        scale*=at.worldExtent.length()/span;
        if (miniature) {
            // Keep reciprocal depth and orientation. Project the eight
            // rotated corners about a local optical axis, then solve for
            // one focal length and principal point in the retail rectangle.
            const auto& b=*miniature;
            const double depth=std::fmax(2.,2/(b.nearQ+b.farQ));
            origin={0,0,-depth};
            scale=.1*depth/extent.length();
            registration::Box bounds;
            for (unsigned i=0;i<8;++i) {
                const Vec corner=at.across*(i&1 ? extent.x : -extent.x)+
                    at.up*(i&2 ? extent.y : -extent.y)+at.forward*(i&4 ? extent.z : -extent.z);
                if (!bounds.project(origin+corner*(scale*.5))) return false;
            }
            const double w=bounds.right-bounds.left,h=bounds.bottom-bounds.top;
            const double zoom=.94*std::fmin(std::fmin(b.right-b.left,paneRight-paneLeft)/w,
                                            std::fmin(b.bottom-b.top,paneBottom-paneTop)/h);
            auto center=[](double mid,double size,double low,double high) {
                return std::fmax(low+size*.5,std::fmin(mid,high-size*.5));
            };
            x=center((b.left+b.right)*.5,w*zoom,paneLeft,paneRight)-
                zoom*((bounds.left+bounds.right)*.5-registration::centerX);
            y=center((b.top+b.bottom)*.5,h*zoom,paneTop,paneBottom)-
                zoom*((bounds.top+bounds.bottom)*.5-registration::centerY);
            lens*=zoom;
            height=h*zoom*OpenGL.WindowHeight/480.;
        }
        origin=origin-(at.across*(lo[0]+hi[0])+at.up*(lo[1]+hi[1])+
                       at.forward*(lo[2]+hi[2]))*(scale*.5);
    } else if (!centerDepth(at,-origin.z)) return false;
    GLfloat matrix[16];
    const double size = scale*at.view.units;
    column(matrix, at.across*size, 0);
    column(matrix+4, at.up*size, 0);
    column(matrix+8, at.forward*size, 0);
    column(matrix+12, origin*at.view.units, 1);

    if (!miniature) height=projectedHeight(asset, at, origin, scale, background);
    if (!(height > 0)) return false;
    Bindings bindings;
    if (miniature) clipTarget();
    if ((at.support&registration::Opening) && !scene::clipOpening()) return false;
    int& previous=study.previous[distant ? 1 : 0];
    const double boundary = asset.threshold * (previous == 0 ? .90 : 1.0);
    const int index = survey ? previous : (height >= boundary ? 0 : 1);
    if (survey) {
        if (index<0 || index>1) return false;
        glColorMask(GL_FALSE,GL_FALSE,GL_FALSE,GL_FALSE);
    } else {
        if (!study.samples[index])
            GlideMsg("Model: drawing %s at %.1f px with %s\n",index ? "far" : "near",height,study.label);
        previous=index;
        ++study.samples[index];
    }

    glDisable(GL_FOG);
    glDisable(GL_LIGHTING);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_BLEND);
    scene::hullOffset(at.biasUnits);
    glDisable(GL_COLOR_SUM);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(survey ? GL_EQUAL : GL_LEQUAL);
    glDepthMask(survey ? GL_FALSE : GL_TRUE);
    glEnable(GL_CULL_FACE);
    // A reflected station frame reverses triangle winding. The shader
    // transforms vertex normals with the same orthogonal frame.
    glFrontFace(world && at.reflected() ? GL_CW : GL_CCW);
    glCullFace(GL_BACK);
    api.use(asset.program);
    api.setVector(asset.lens, float(x), float(y), float(lens));
    api.setMatrix(asset.transform, 1, GL_FALSE, matrix);
    const Level& level = asset.levels[index];
    PartMaps maps;
    for (unsigned i = 0; i < level.count; ++i)
        if (!level.parts[i].material.blend) render(asset, level.parts[i], maps);
    if (survey) return true;
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    for (unsigned i = 0; i < level.count; ++i)
        if (level.parts[i].material.blend) render(asset, level.parts[i], maps);
    return true;
}

bool draw(const registration::Frame& at, const registration::DepthGrid& background, bool distant,
          const registration::Box* miniature) {
    return submit(at,background,distant,false,miniature);
}

// This query is deliberately synchronous and runs only in the opt-in survey.
// It submits the same opaque triangles at the same depth with no framebuffer
// writes. GPU sample counts may include shared edges or multisampling.
int visibleSamples(const registration::Frame& at, const registration::DepthGrid& background) {
    if (!kite.ready || at.hull!=registration::Hull::Kite || kite.previous[1]<0) return -1;
    PFNGLGENQUERIESPROC create;
    PFNGLGETQUERYIVPROC inspect;
    PFNGLBEGINQUERYPROC start;
    PFNGLENDQUERYPROC finish;
    PFNGLGETQUERYOBJECTUIVPROC result;
    PFNGLDELETEQUERIESPROC remove;
    if (!entry(create,"glGenQueries") || !entry(inspect,"glGetQueryiv") ||
        !entry(start,"glBeginQuery") || !entry(finish,"glEndQuery") ||
        !entry(result,"glGetQueryObjectuiv") || !entry(remove,"glDeleteQueries")) return -1;
    GLint active=0, bits=0;
    inspect(GL_SAMPLES_PASSED,GL_CURRENT_QUERY,&active);
    inspect(GL_SAMPLES_PASSED,GL_QUERY_COUNTER_BITS,&bits);
    if (active || bits<=0) return -1;
    GLuint id=0, count=0;
    create(1,&id);
    if (!id) return -1;
    start(GL_SAMPLES_PASSED,id);
    const bool submitted=submit(at,background,true,true);
    finish(GL_SAMPLES_PASSED);
    if (submitted) result(id,GL_QUERY_RESULT,&count);
    remove(1,&id);
    return submitted && count<0x80000000u ? int(count) : -1;
}

void release() {
    retire(kite);
    retire(sable);
    for (auto& study : fleet) retire(study);
    for (auto& study : worldStudies) if (study.tried) retire(study);
    worldPinned=0;
    while (worldResidents) worldRecent[--worldResidents]=nullptr;
    while (residents) recent[--residents] = nullptr;
    gpu = {};
}
} // namespace airframe
