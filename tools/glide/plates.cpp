// SPDX-License-Identifier: LGPL-2.1-or-later
// Independently authored interface and opaque materials. Leave unmatched drawing alone.
#include <cmath>
#include <stdint.h>
#include <stdio.h>
#include <vector>
#include "checksum.h"
#include "GlOgl.h"
#include <GL/glext.h>
#include "GLRender.h"
#include "plates.h"
#include "layout.h"

namespace plates {
namespace {
#pragma pack(push, 1)
struct Record {
    uint32_t id;
    uint64_t tag;
    uint32_t palette;
    uint16_t originalW, originalH;
    uint8_t format, depth, flags, movable;
    int16_t x, y;
    uint16_t w, h, width, height;
    uint32_t crc;
};
struct Binding {
    uint32_t id;
    uint64_t tag;
    uint32_t palette;
    uint16_t w, h;
};
#pragma pack(pop)
static_assert(sizeof(Record) == 40, "plate profile mismatch");
static_assert(sizeof(Binding) == 20, "surface binding mismatch");

struct Plate {
    Record spec;
    GLuint texture;
    bool reported;
};

Plate items[32] = {};
Binding extra[256] = {};
unsigned aliases = 0;
unsigned size = 0;
bool loaded = false;
bool active = false;
unsigned settling = 0;
GLint previous = 0;
bool bound = false;
TTextureStruct* changed = nullptr;
TTextureStruct saved[2];

bool valid(const Record& r) {
    if (!r.id || !r.tag || r.depth != 2 || (r.flags != 3 && r.flags != 1) || r.movable > 1 ||
        r.format > 15 || !r.originalW || !r.originalH || r.originalW > 256 || r.originalH > 256 ||
        !r.width || !r.height || r.width > 4096 || r.height > 4096 ||
        unsigned(r.width) * r.height > 4194304U) return false;
    if (r.flags == 1) {
        if (r.format != 5 || !r.palette || r.movable || r.x || r.y || r.w || r.h) return false;
    } else if (!r.w || !r.h || r.x < 0 || r.y < 0 || r.x + r.w > 640 || r.y + r.h > 480)
        return false;
    for (unsigned i = 0; i < size; ++i)
        if (r.id == items[i].spec.id ||
            (r.tag == items[i].spec.tag && r.palette == items[i].spec.palette)) return false;
    return true;
}

GLuint texture(const Record& r, const std::vector<unsigned char>& pixels) {
    GLuint name = 0;
    glGenTextures(1, &name);
    if (!name) return 0;
    GLint before = 0;
    glGetIntegerv(GL_TEXTURE_BINDING_2D, &before);
    glBindTexture(GL_TEXTURE_2D, name);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    if (r.flags == 1) glTexParameteri(GL_TEXTURE_2D, GL_GENERATE_MIPMAP, GL_TRUE);
    glPushClientAttrib(GL_CLIENT_PIXEL_STORE_BIT);
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    glPixelStorei(GL_UNPACK_ROW_LENGTH, 0);
    glPixelStorei(GL_UNPACK_SKIP_PIXELS, 0);
    glPixelStorei(GL_UNPACK_SKIP_ROWS, 0);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, r.width, r.height, 0, GL_RGBA, GL_UNSIGNED_BYTE,
                 pixels.data());
    glPopClientAttrib();
    GLint width = 0, height = 0;
    glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_WIDTH, &width);
    glGetTexLevelParameteriv(GL_TEXTURE_2D, 0, GL_TEXTURE_HEIGHT, &height);
    if (r.flags == 1) {
        GLint next = 0;
        glGetTexLevelParameteriv(GL_TEXTURE_2D, 1, GL_TEXTURE_WIDTH, &next);
        if (next > 0) glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR);
    }
    glBindTexture(GL_TEXTURE_2D, GLuint(before));
    if (width == r.width && height == r.height) return name;
    glDeleteTextures(1, &name);
    return 0;
}

bool read(FILE* input) {
    if (fseek(input, 0, SEEK_END) != 0) return false;
    const long length = ftell(input);
    if (length < 8 || length > 32 * 1024 * 1024 || fseek(input, 0, SEEK_SET) != 0) return false;
    char magic[4];
    uint32_t count = 0;
    if (fread(magic, 4, 1, input) != 1 || (memcmp(magic, "PLT2", 4) && memcmp(magic, "PLT3", 4)) ||
        fread(&count, 4, 1, input) != 1 || count == 0 || count > 32) return false;
    std::vector<unsigned char> pixels;
    for (unsigned i = 0; i < count; ++i) {
        Record r = {};
        if (fread(&r, sizeof(r), 1, input) != 1 || !valid(r)) return false;
        pixels.resize(unsigned(r.width) * r.height * 4);
        if (fread(pixels.data(), pixels.size(), 1, input) != 1) return false;
        if (transport::checksum(pixels.data(), pixels.size()) != r.crc) {
            GlideMsg("Art: invalid plate checksum, slot %u skipped\n", r.id);
            continue;
        }
        const GLuint name = texture(r, pixels);
        if (name) items[size++] = {r, name, false};
        else GlideMsg("Art: could not upload plate %u\n", r.id);
    }
    if (magic[3] == '3') {
        uint32_t n = 0;
        if (fread(&n,4,1,input)!=1 || n>256 || fread(extra,sizeof(Binding),n,input)!=n) return false;
        for (uint32_t i = 0; i < n; ++i) {
            const Binding& b = extra[i];
            if (!b.id || !b.tag || !b.palette || !b.w || !b.h || b.w>256 || b.h>256) return false;
            for (unsigned j = 0; j < size; ++j) {
                const Record& r = items[j].spec;
                if ((b.id == r.id && r.flags != 1) || (b.tag == r.tag && b.palette == r.palette))
                    return false;
            }
            for (unsigned j = 0; j < i; ++j)
                if (b.tag == extra[j].tag && b.palette == extra[j].palette) return false;
        }
        aliases = n;
    }
    return ftell(input) == length;
}

void clear() {
    for (unsigned i = 0; i < size; ++i) glDeleteTextures(1, &items[i].texture);
    size = 0;
    aliases = 0;
}

// Both triangles must tile the full expected rectangle at flat interface depth.
bool rectangle(const Record& r, const TVertexStruct* tri, float& x, float& y) {
    x = float(r.x);
    y = float(r.y);
    const float xs[] = {tri[0].ax, tri[0].bx, tri[0].cx, tri[1].ax, tri[1].bx, tri[1].cx};
    const float ys[] = {tri[0].ay, tri[0].by, tri[0].cy, tri[1].ay, tri[1].by, tri[1].cy};
    if (r.movable) {
        x = xs[0];
        y = ys[0];
        for (int i = 1; i < 6; ++i) {
            if (xs[i] < x) x = xs[i];
            if (ys[i] < y) y = ys[i];
        }
        if (x < 0 || y < 0 || x >= 640 || y >= 480) return false;
    }
    unsigned corners[2] = {};
    for (int i = 0; i < 6; ++i) {
        const bool right = std::fabs(xs[i] - x - r.w) < 0.01f;
        const bool bottom = std::fabs(ys[i] - y - r.h) < 0.01f;
        if (!(right || std::fabs(xs[i] - x) < 0.01f) ||
            !(bottom || std::fabs(ys[i] - y) < 0.01f)) return false;
        const unsigned bit = 1u << (unsigned(right) + 2 * unsigned(bottom));
        if (corners[i / 3] & bit) return false;
        corners[i / 3] |= bit;
    }
    const unsigned shared = corners[0] & corners[1];
    return shared == 6 || shared == 9;
}
} // namespace

bool enabled() { return presentation::remastered() && active; }

bool requested() {
    static const bool flag = GetFileAttributesA("LabArt.enabled") != INVALID_FILE_ATTRIBUTES;
    return flag;
}

void present() {
    shipyardFrame() = false;
    if (!requested()) return;
    if (!loaded) {
        loaded = true;
        FILE* input = fopen("LabArt.pack", "rb");
        bool ok = false;
        if (input) {
            try { ok = read(input); } catch (...) { ok = false; }
            fclose(input);
        }
        if (!ok) {
            clear();
            GlideMsg("Art: missing or invalid pack, using original images\n");
        }
        GlideMsg("Art: %u plate(s) ready\n", size);
        // A session may start with the study explicitly disabled.
        if (size) settling = 3;
    }
    const bool next = size != 0 && GetFileAttributesA("LabArt.disabled") == INVALID_FILE_ATTRIBUTES;
    if (next != active) {
        active = next;
        settling = 3;
        GlideMsg("Art: %s\n", active ? "on" : "off");
    }
    // The setting changes at the end of a draw, before SwapBuffers. Wait
    // for a full subsequent frame to pass the swap before reporting it.
    if (settling && !--settling) GlideMsg("Art ready: %s\n", active ? "on" : "off");
}

void release() {
    shipyardFrame() = false;
    end();
    clear();
    loaded = false;
    active = false;
    settling = 0;
}

static Plate* lookup(const materials::Key& key, int depth, bool blend) {
    if (!enabled()) return nullptr;
    // GSHP_BTN rows 150..224 are the selected button for ANY hull. Older
    // LabArt packs attach a Mako portrait to that button in the first bay.
    if (key.format == 11 && key.tag == 0x7d84d8571c07a525ULL) return nullptr;
    // Miniatures reuse flight materials, including the Orion copper aliases.
    // Leave their own paint intact, including during placement classification.
    if (key.format == 5 && shipyardFrame()) return nullptr;
    unsigned alias = 0;
    if (!blend && key.format == 5) {
        for (unsigned j = 0; j < aliases; ++j) {
            const Binding& b = extra[j];
            if (b.tag == key.tag && b.palette == key.palette && b.w == key.width && b.h == key.height) {
                alias = b.id;
                break;
            }
        }
    }
    for (unsigned i = 0; i < size; ++i) {
        Plate& plate = items[i];
        const Record& r = plate.spec;
        const bool primary = r.tag == key.tag && r.palette == key.palette &&
            key.width == r.originalW && key.height == r.originalH;
        if ((!primary && alias != r.id) || key.format != r.format || depth != r.depth ||
            blend != (r.flags == 3)) continue;
        return &plate;
    }
    return nullptr;
}

bool mapped(const materials::Key& key) {
    return lookup(key, 2, false) != nullptr;
}

void begin(const materials::Key& key, const TVertexStruct* tri, TTextureStruct* uv,
           long count, int depth, bool write, bool blend) {
    if (!active || count < 1 || !write || !tri || !uv ||
        Glide.WindowWidth != 640 || Glide.WindowHeight != 480 || bound) return;
    if (Plate* match = lookup(key, depth, blend)) {
        Plate& plate = *match;
        const Record& r = plate.spec;
        if (r.flags == 1) {
            for (long j = 0; j < count; ++j) {
                const auto& t = tri[j];
                if (!(t.az > 0 && t.az < 1 && t.bz > 0 && t.bz < 1 && t.cz > 0 && t.cz < 1)) return;
            }
            if (!glIsTexture(plate.texture)) return;
            glGetIntegerv(GL_TEXTURE_BINDING_2D, &previous);
            glBindTexture(GL_TEXTURE_2D, plate.texture);
            bound = true;
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, OpenGL.SClampMode);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, OpenGL.TClampMode);
            if (!plate.reported) {
                GlideMsg("Art: drawing surface %u (%ux%u)\n", r.id, unsigned(r.width), unsigned(r.height));
                plate.reported = true;
            }
            return;
        }
        if (count != 2) return;
        for (int j = 0; j < 2; ++j)
            if (tri[j].az != 0 || tri[j].bz != 0 || tri[j].cz != 0) return;
        float left, top;
        if (!rectangle(r, tri, left, top) || !glIsTexture(plate.texture)) return;

        glGetIntegerv(GL_TEXTURE_BINDING_2D, &previous);
        glBindTexture(GL_TEXTURE_2D, plate.texture);
        bound = true;
        changed = uv;
        for (int j = 0; j < 2; ++j) {
            saved[j] = uv[j];
            const TVertexStruct& t = tri[j];
            uv[j] = {(t.ax-left)/r.w, (t.ay-top)/r.h, 0, 1,
                     (t.bx-left)/r.w, (t.by-top)/r.h, 0, 1,
                     (t.cx-left)/r.w, (t.cy-top)/r.h, 0, 1};
        }
        if (!plate.reported) {
            GlideMsg("Art: drawing plate %u (%ux%u)\n", r.id, unsigned(r.width), unsigned(r.height));
            plate.reported = true;
        }
        return;
    }
}

void end() {
    if (!bound) return;
    glBindTexture(GL_TEXTURE_2D, GLuint(previous));
    bound = false;
    if (!changed) return;
    changed[0] = saved[0];
    changed[1] = saved[1];
    changed = nullptr;
}
} // namespace plates
