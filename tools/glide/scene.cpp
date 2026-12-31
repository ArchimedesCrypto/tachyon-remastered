// SPDX-License-Identifier: LGPL-2.1-or-later
#include <stdint.h>
#include <utility>
#include "scene.h"
#include "layout.h"
#include "launchmask.h"

namespace scene {
Api api = {};

bool Api::load() {
    // A failed lookup must never leave a partially usable shader API.
    if (setMatrix) return true;
    const bool ready = entry(genFramebuffers, "glGenFramebuffers") &&
           entry(bindFramebuffer, "glBindFramebuffer") &&
           entry(attach, "glFramebufferTexture2D") &&
           entry(check, "glCheckFramebufferStatus") &&
           entry(deleteFramebuffers, "glDeleteFramebuffers") &&
           entry(activeTexture, "glActiveTexture") &&
           entry(createShader, "glCreateShader") &&
           entry(shaderSource, "glShaderSource") &&
           entry(compileShader, "glCompileShader") &&
           entry(getShader, "glGetShaderiv") &&
           entry(shaderInfo, "glGetShaderInfoLog") &&
           entry(deleteShader, "glDeleteShader") &&
           entry(createProgram, "glCreateProgram") &&
           entry(attachShader, "glAttachShader") &&
           entry(link, "glLinkProgram") &&
           entry(getProgram, "glGetProgramiv") &&
           entry(programInfo, "glGetProgramInfoLog") &&
           entry(use, "glUseProgram") &&
           entry(deleteProgram, "glDeleteProgram") &&
           entry(uniform, "glGetUniformLocation") &&
           entry(setInt, "glUniform1i") &&
           entry(setFloat, "glUniform1f") &&
           entry(setVector, "glUniform3f") &&
           entry(setColor, "glUniform4f") &&
           entry(setMatrix, "glUniformMatrix4fv");
    if (!ready) *this = {};
    return ready;
}

GLuint Api::shader(GLenum type, const char* source) const {
    const GLuint id = createShader(type);
    if (!id) return 0;
    shaderSource(id, 1, &source, nullptr);
    compileShader(id);
    GLint ok = 0;
    getShader(id, GL_COMPILE_STATUS, &ok);
    if (ok) return id;
    char message[256] = {};
    shaderInfo(id, 255, nullptr, message);
    GlideMsg("Scene: shader failed %.240s\n", message);
    deleteShader(id);
    return 0;
}

GLuint Api::program(const char* vertex, const char* fragment) const {
    const GLuint vert = shader(GL_VERTEX_SHADER, vertex);
    if (!vert) return 0;
    const GLuint frag = shader(GL_FRAGMENT_SHADER, fragment);
    GLuint id = frag ? createProgram() : 0;
    if (id) {
        attachShader(id, vert);
        attachShader(id, frag);
        link(id);
        GLint ok = 0;
        getProgram(id, GL_LINK_STATUS, &ok);
        if (!ok) {
            char message[256] = {};
            programInfo(id, 255, nullptr, message);
            GlideMsg("Scene: link failed %.240s\n", message);
            deleteProgram(id);
            id = 0;
        }
    }
    deleteShader(vert);
    if (frag) deleteShader(frag);
    return id;
}

namespace {
const char* passVertex = R"glsl(#version 120
varying vec2 uv;
void main() {
    gl_Position = gl_Vertex;
    uv = gl_Vertex.xy * 0.5 + 0.5;
}
)glsl";

const char* passFragment = R"glsl(#version 120
uniform sampler2D surface;
uniform sampler2D distanceMap;
varying vec2 uv;
void main() {
    float d = texture2D(distanceMap, uv).r;
    if (d >= 1.0) discard;
    gl_FragDepth = d;
    gl_FragColor = texture2D(surface, uv);
}
)glsl";

struct Layer {
    GLuint target = 0, images[2] = {}, transfer = 0;
    GLsizei width = 0, height = 0;
    GLenum compare = GL_LESS;
    GLboolean write[4] = {};
    bool tried = false, ready = false;
};
// A split Mako may surround world draws that use both ordinary targets.
// Allocate the third target only when all three are needed simultaneously.
Layer layers[3];
bool bound=false;

void attachment(const Layer& layer, int index, GLenum point, GLint format, GLenum channels) {
    glBindTexture(GL_TEXTURE_2D, layer.images[index]);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glTexImage2D(GL_TEXTURE_2D, 0, format, layer.width, layer.height, 0,
                 channels, index == 0 ? GL_UNSIGNED_BYTE : GL_UNSIGNED_INT, nullptr);
    api.attach(GL_DRAW_FRAMEBUFFER, point, GL_TEXTURE_2D, layer.images[index], 0);
}

bool setup(Layer& layer) {
    if (!api.load()) return false;
    GLint maxSize = 0, depth = 0, samples = 0, active = 0, target = 0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE, &maxSize);
    glGetIntegerv(GL_DEPTH_BITS, &depth);
    glGetIntegerv(GL_SAMPLES, &samples);
    glGetIntegerv(GL_CURRENT_PROGRAM, &active);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &target);
    layer.width = presentation::physicalWidth(OpenGL.WindowWidth);
    layer.height = GLsizei(OpenGL.WindowHeight);
    GlideMsg("Scene: client %dx%d depth=%d samples=%d\n", layer.width, layer.height, depth, samples);
    if (GLuint(target) != presentation::defaultFbo() || active || samples > 1 || (depth != 16 && depth != 24 && depth != 32) ||
        layer.width <= 0 || layer.height <= 0 || layer.width > maxSize || layer.height > maxSize ||
        layer.width > presentation::active.drawable().width || layer.height > presentation::active.height) return false;
    layer.transfer = api.program(passVertex, passFragment);
    if (!layer.transfer) return false;
    const GLint color = api.uniform(layer.transfer, "surface");
    const GLint distance = api.uniform(layer.transfer, "distanceMap");
    if (color < 0 || distance < 0) return false;
    api.use(layer.transfer);
    api.setInt(color, 0);
    api.setInt(distance, 1);
    api.use(0);

    api.genFramebuffers(1, &layer.target);
    glGenTextures(2, layer.images);
    if (!layer.target || !layer.images[0] || !layer.images[1]) return false;
    GLint before = 0;
    glGetIntegerv(GL_TEXTURE_BINDING_2D, &before);
    api.bindFramebuffer(GL_DRAW_FRAMEBUFFER, layer.target);
    glDrawBuffer(GL_COLOR_ATTACHMENT0);
    attachment(layer,0, GL_COLOR_ATTACHMENT0, GL_RGBA8, GL_RGBA);
    attachment(layer,1, GL_DEPTH_ATTACHMENT, depth == 16 ? GL_DEPTH_COMPONENT16 :
               depth == 24 ? GL_DEPTH_COMPONENT24 : GL_DEPTH_COMPONENT32, GL_DEPTH_COMPONENT);
    glBindTexture(GL_TEXTURE_2D, before);
    const GLenum status = api.check(GL_DRAW_FRAMEBUFFER);
    api.bindFramebuffer(GL_DRAW_FRAMEBUFFER, presentation::defaultFbo());
    return status == GL_FRAMEBUFFER_COMPLETE;
}
} // namespace

static bool available(Layer& layer) {
    if (bound) return false;
    if (!layer.tried) {
        layer.tried = true;
        layer.ready = setup(layer);
        GlideMsg("Scene: %s\n", layer.ready ? "opaque layer ready" : "unsupported, passing through");
    }
    return layer.ready && presentation::physicalWidth(OpenGL.WindowWidth)==layer.width && OpenGL.WindowHeight==layer.height;
}

void exchangeLayers() { std::swap(layers[0],layers[1]); }

bool parkBrace() {
    // Borrow the idle distant target first. moveDistant can still acquire
    // its own target if two world groups overlap during this interval.
    if (!layers[2].ready && layers[1].ready) std::swap(layers[1],layers[2]);
    if (!available(layers[2])) return false;
    std::swap(layers[0],layers[2]);
    return true;
}
void resumeBrace() {
    std::swap(layers[0],layers[2]);
    if (!layers[1].ready) std::swap(layers[1],layers[2]);
}

bool moveDistant() {
    if (!layers[0].ready || !available(layers[1])) return false;
    exchangeLayers();
    return true;
}

static bool mainBuffer(GLint target, GLint buffer) {
    const GLuint fbo = presentation::defaultFbo();
    return GLuint(target) == fbo && buffer == (fbo ? GL_COLOR_ATTACHMENT0 : GL_BACK);
}

bool begin(bool first, bool distant) {
    Layer& layer=layers[distant ? 1 : 0];
    if (!available(layer)) return false;
    GLint target = 0, buffer = 0, func = 0;
    GLboolean write[4] = {}, depth = 0;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &target);
    glGetIntegerv(GL_DRAW_BUFFER, &buffer);
    glGetIntegerv(GL_DEPTH_FUNC, &func);
    glGetBooleanv(GL_COLOR_WRITEMASK, write);
    glGetBooleanv(GL_DEPTH_WRITEMASK, &depth);
    if (!mainBuffer(target, buffer) || !depth || !glIsEnabled(GL_DEPTH_TEST) ||
        !write[0] || !write[1] || !write[2] || (func != GL_LESS && func != GL_LEQUAL) ||
        glIsEnabled(GL_STENCIL_TEST)) return false;
    if (first) {
        layer.compare = func;
        for (int i = 0; i < 4; ++i) layer.write[i] = write[i];
    } else if (layer.compare != func || layer.write[3] != write[3]) return false;
    api.bindFramebuffer(GL_DRAW_FRAMEBUFFER, layer.target);
    bound = true;
    if (first) {
        glPushAttrib(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT | GL_SCISSOR_BIT);
        glDisable(GL_SCISSOR_TEST);
        glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
        glClearColor(0, 0, 0, 0);
        glClearDepth(1.0);
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
        glPopAttrib();
    }
    return true;
}

void end() {
    if (!bound) return;
    api.bindFramebuffer(GL_DRAW_FRAMEBUFFER, presentation::defaultFbo());
    bound = false;
}

bool backBuffer() {
    if (bound) return false;
    GLint target = 0, buffer = 0, program = 0;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &target);
    glGetIntegerv(GL_DRAW_BUFFER, &buffer);
    if (!mainBuffer(target, buffer)) return false;
    glGetIntegerv(GL_CURRENT_PROGRAM, &program);
    return !program;
}

// Ordinary opaque triangles already participate in the same hardware depth
// test as the selected hull. Do not use this path for alpha, stencil, masks,
// multisampling, a different target, or a changed depth convention.
bool opaqueDepth() {
    const Layer& layer=layers[0];
    if (!layer.ready || bound || presentation::physicalWidth(OpenGL.WindowWidth)!=layer.width ||
        OpenGL.WindowHeight!=layer.height || !glIsEnabled(GL_DEPTH_TEST) ||
        glIsEnabled(GL_STENCIL_TEST) || glIsEnabled(GL_BLEND) ||
        glIsEnabled(GL_COLOR_LOGIC_OP)) return false;
    GLint target=0, buffer=0, compare=0, current=0;
    GLboolean write[4]={}, depth=0;
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&target);
    glGetIntegerv(GL_DRAW_BUFFER,&buffer);
    glGetIntegerv(GL_DEPTH_FUNC,&compare);
    glGetIntegerv(GL_CURRENT_PROGRAM,&current);
    glGetBooleanv(GL_COLOR_WRITEMASK,write);
    glGetBooleanv(GL_DEPTH_WRITEMASK,&depth);
    return mainBuffer(target, buffer) && !current && compare==GLint(layer.compare) &&
           depth && write[0] && write[1] && write[2] && write[3]==layer.write[3];
}

bool clipOpening() {
    // grClipWindow already maps the logical opening onto a narrow
    // viewport. Convert logical coordinates using the full drawable.
    const GLint view[]={presentation::offset(),0,GLint(OpenGL.WindowWidth),GLint(OpenGL.WindowHeight)};
    GLint rect[4]{};
    glGetIntegerv(glIsEnabled(GL_SCISSOR_TEST) ? GL_SCISSOR_BOX : GL_VIEWPORT,rect);
    if (!launchmask::intersect(view,rect)) return false;
    glEnable(GL_SCISSOR_TEST);
    glScissor(rect[0],rect[1],rect[2],rect[3]);
    return true;
}

static void transfer(bool distant,const presentation::Rect* rect) {
    const Layer& layer=layers[distant ? 1 : 0];
    if (!layer.ready) return;
    end();
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glViewport(0, 0, layer.width, layer.height);
    if (rect) {
        glEnable(GL_SCISSOR_TEST);
        glScissor(rect->x,rect->y,rect->width,rect->height);
    } else glDisable(GL_SCISSOR_TEST);
    glDisable(GL_CULL_FACE);
    glDisable(GL_BLEND);
    glDisable(GL_ALPHA_TEST);
    glDisable(GL_POLYGON_OFFSET_FILL);
    glDisable(GL_DITHER);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
    glDepthFunc(layer.compare);
    glColorMask(layer.write[0], layer.write[1], layer.write[2], layer.write[3]);
    api.activeTexture(GL_TEXTURE0);
    glBindTexture(GL_TEXTURE_2D, layer.images[0]);
    api.activeTexture(GL_TEXTURE1);
    glBindTexture(GL_TEXTURE_2D, layer.images[1]);
    api.use(layer.transfer);
    glBegin(GL_TRIANGLE_STRIP);
    glVertex2f(-1, -1);
    glVertex2f( 1, -1);
    glVertex2f(-1,  1);
    glVertex2f( 1,  1);
    glEnd();
    api.use(0);
    glPopAttrib();
}

void restore(bool distant) { transfer(distant,nullptr); }

void restoreRegion(double left,double top,double right,double bottom) {
    const auto r=presentation::active.clip(left,top,right,bottom,presentation::Origin::UpperLeft);
    transfer(false,&r.viewport);
}

void release() {
    end();
    for (auto& layer : layers) {
        if (layer.target) api.deleteFramebuffers(1, &layer.target);
        if (layer.images[0] || layer.images[1]) glDeleteTextures(2, layer.images);
        if (layer.transfer) api.deleteProgram(layer.transfer);
        layer = {};
    }
    api = {};
}
} // namespace scene
