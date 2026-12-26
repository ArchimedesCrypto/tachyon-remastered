// SPDX-License-Identifier: LGPL-2.1-or-later
// test_resilience.py supplies the GL tokens and the production packet readers.
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cstdio>
#include <cstring>
#include <algorithm>
#include <set>
#include <string>
#include "shape.h"

using GLuint = unsigned;
using GLint = int;
using GLenum = unsigned;
using GLsizei = int;
using GLfloat = float;
using GLboolean = bool;
using PROC = void(*)();
struct { int WindowWidth, WindowHeight; } OpenGL;
#include "tokens.h"

enum Failure { None, NoShader, Compile, Link, Small, Zero, Incomplete, NoStorage };
Failure fault = None;
std::set<GLuint> live;
GLuint serial = 0, target = 0, program = 0;
int width, height, clip[4];
bool scissor = false;

GLuint create() {
    live.insert(++serial);
    return serial;
}
void destroy(GLuint id) {
    if (id) assert(live.erase(id) == 1);
}
void generate(int count, GLuint* ids) {
    while (count--) *ids++ = create();
}
void glGenTextures(int count, GLuint* ids) {
    generate(count, ids);
    if (fault == Zero) {
        destroy(ids[0]);
        ids[0] = 0;
    }
}
bool glIsTexture(GLuint id) { return live.count(id) != 0; }
void glDeleteTextures(int count, const GLuint* ids) {
    while (count--) destroy(*ids++);
}
void bind(GLenum, GLuint id) { target = id; }
void use(GLuint id) { program = id; }
GLuint shader(GLenum) { return create(); }
void status(GLuint, GLenum key, GLint* value) {
    *value = key == GL_COMPILE_STATUS ? fault != Compile : fault != Link;
}
GLenum check(GLenum) { return fault == Incomplete ? 0 : GL_FRAMEBUFFER_COMPLETE; }
int uniform(GLuint, const char*) { return 1; }
void noop(...) {}
void glTexImage2D(int, int, int, int w, int h, int, int, int, const void*) {
    width = fault == NoStorage ? 0 : w;
    height = h;
}
void glGetTexLevelParameteriv(int, int level, int key, int* out) {
    *out = (key == GL_TEXTURE_WIDTH ? width : height) >> level;
}
void glGetIntegerv(int key, int* out) {
    switch (key) {
    case GL_DRAW_FRAMEBUFFER_BINDING: *out = target; break;
    case GL_CURRENT_PROGRAM: *out = program; break;
    case GL_DRAW_BUFFER: *out = GL_BACK; break;
    case GL_DEPTH_FUNC: *out = GL_LESS; break;
    case GL_DEPTH_BITS: *out = 24; break;
    case GL_MAX_TEXTURE_SIZE: *out = fault == Small ? 512 : 8192; break;
    case GL_SCISSOR_BOX: std::memcpy(out, clip, sizeof clip); break;
    default: *out = 0;
    }
}
void glGetBooleanv(int key, bool* out) {
    std::fill_n(out, key == GL_COLOR_WRITEMASK ? 4 : 1, true);
}
bool glIsEnabled(int key) { return key == GL_DEPTH_TEST || (key == GL_SCISSOR_TEST && scissor); }
void glScissor(int x, int y, int w, int h) {
    clip[0] = x; clip[1] = y; clip[2] = w; clip[3] = h;
}
#include "dispatch.h"
#include "scene.cpp"
namespace presentation { Layout active{}; }
#include "rgb.h"
#include "readers.h"

void reset() {
    scene::release();
    scene::release();
    assert(!target && !program && live.empty() && scene::backBuffer());
    assert(!scene::opaqueDepth() && !scene::moveDistant());
}

void contexts() {
    struct Mode { int w, h, margin, low, high; };
    const Mode modes[] = {{640,480,0,236,244}, {1920,1080,240,531,549},
        {2560,1440,320,708,732}, {2880,2160,0,1063,1098}, {3840,2160,480,1063,1098}};
    for (auto failure : {NoStorage, Zero, None}) {
        fault = failure;
        assert(lettering::available() == (failure == None));
        lettering::release();
        lettering::release();
        assert(!lettering::tried && !lettering::face && live.empty());
    }
    for (auto m : modes) {
        OpenGL = {m.w, m.h};
        scissor = true;
        glScissor(m.margin, 0, m.w - 2*m.margin, m.h);
        assert(scene::clipOpening());
        assert(clip[0] == m.margin && clip[2]*3 == m.h*4);
        assert(clip[1] == m.low && clip[3] == m.high-m.low);
        glScissor(0, 0, m.w, m.low);
        assert(!scene::clipOpening());
        scissor = false;
        if (m.w == 3840) {
            assert(!scene::begin(true)); // Current scene cap. Reopen centered.
            reset();
            OpenGL.WindowWidth = 2880;
        }
        for (auto failure : {NoShader, Compile, Link, Small, Zero, Incomplete}) {
            fault = failure;
            assert(!scene::begin(true) && scene::backBuffer());
            fault = None;
            assert(!scene::begin(true)); // failed setup cached until release
            reset();
            assert(scene::begin(true) && target && !scene::begin(false));
            scene::end();
            assert(scene::opaqueDepth() && scene::moveDistant());
            assert(scene::begin(true) && live.size() == 8);
            scene::restore();
            assert(scene::backBuffer());
            ++OpenGL.WindowWidth;
            assert(!scene::begin(false) && !scene::opaqueDepth());
            --OpenGL.WindowWidth;
            assert(scene::begin(false));
            reset(); // focus lost while the near target is still bound
        }
    }
}

unsigned attempt(const char* name, const std::string& magic, const char* group, unsigned slot,
             unsigned w, unsigned h) {
    unsigned ok;
    if (magic == "SHP1") {
        hull::Study study{"fixture", name};
        hull::prepare(study);
        ok = study.ready;
    } else if (magic == "PLT3" || magic == "PLT2") {
        plates::present();
        ok = plates::size;
        assert(plates::enabled() == (ok != 0));
        plates::release();
        plates::release();
    } else if (magic == "CAB1" || magic == "CAB2") {
        auto& bands = magic == "CAB2" ? canopy::full[0] : canopy::front;
        bands.path = name;
        ok = canopy::available(bands, magic == "CAB2");
        assert(ok == canopy::available(bands, magic == "CAB2"));
        canopy::release();
        canopy::release();
        assert(!bands.tried && !bands.texture);
    } else {
        surface::Map map{w,h};
        ok = surface::texture(map, group, magic.c_str(), slot) != 0;
        assert(ok == (surface::texture(map, group, magic.c_str(), slot) != 0));
        surface::release(map);
        surface::release(map);
        assert(!map.tried && !map.texture);
    }
    assert(live.empty());
    return ok;
}

int main(int argc, char** argv) {
    if (argc == 1) {
        contexts();
        return 0;
    }
    assert(argc == 9);
    fault = std::string(argv[8]) == "storage" ? NoStorage : None;
    auto count = attempt(argv[1], argv[2], argv[3], std::stoul(argv[4]),
                         std::stoul(argv[5]), std::stoul(argv[6]));
    return count == std::stoul(argv[7]) ? 0 : 1;
}
