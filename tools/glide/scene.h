// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "GlOgl.h"
#include <GL/glext.h>

// Only entry points exported by the active, public Windows OpenGL context.
namespace scene {
inline void hullOffset(GLfloat units) {
    // The original launch pass uses a constant depth offset shared with the
    // deck. Keep its units on the model and drive, independent of the slope
    // of the new triangles. Never carry the setting into a different draw.
    if (units!=0) {
        glEnable(GL_POLYGON_OFFSET_FILL);
        glPolygonOffset(0,units);
    } else glDisable(GL_POLYGON_OFFSET_FILL);
}

template<typename T>
bool entry(T& value, const char* name) {
    PROC address = wglGetProcAddress(name);
    const uintptr_t n = reinterpret_cast<uintptr_t>(address);
    if (n <= 3 || n == ~uintptr_t(0)) return false;
    value = reinterpret_cast<T>(address);
    return true;
}

struct Api {
    PFNGLGENFRAMEBUFFERSPROC genFramebuffers;
    PFNGLBINDFRAMEBUFFERPROC bindFramebuffer;
    PFNGLFRAMEBUFFERTEXTURE2DPROC attach;
    PFNGLCHECKFRAMEBUFFERSTATUSPROC check;
    PFNGLDELETEFRAMEBUFFERSPROC deleteFramebuffers;
    PFNGLACTIVETEXTUREPROC activeTexture;
    PFNGLCREATESHADERPROC createShader;
    PFNGLSHADERSOURCEPROC shaderSource;
    PFNGLCOMPILESHADERPROC compileShader;
    PFNGLGETSHADERIVPROC getShader;
    PFNGLGETSHADERINFOLOGPROC shaderInfo;
    PFNGLDELETESHADERPROC deleteShader;
    PFNGLCREATEPROGRAMPROC createProgram;
    PFNGLATTACHSHADERPROC attachShader;
    PFNGLLINKPROGRAMPROC link;
    PFNGLGETPROGRAMIVPROC getProgram;
    PFNGLGETPROGRAMINFOLOGPROC programInfo;
    PFNGLUSEPROGRAMPROC use;
    PFNGLDELETEPROGRAMPROC deleteProgram;
    PFNGLGETUNIFORMLOCATIONPROC uniform;
    PFNGLUNIFORM1IPROC setInt;
    PFNGLUNIFORM1FPROC setFloat;
    PFNGLUNIFORM3FPROC setVector;
    PFNGLUNIFORM4FPROC setColor;
    PFNGLUNIFORMMATRIX4FVPROC setMatrix;

    bool load();
    GLuint shader(GLenum type, const char* source) const;
    GLuint program(const char* vertex, const char* fragment) const;
};
extern Api api;

// Stage only candidate opaque draws. No scene image is ever transferred to the CPU.
bool begin(bool first, bool distant=false);
// Suspend a staged opaque group on the idle distant target.
bool moveDistant();
// Return a previously suspended opaque layer without allocating again.
void exchangeLayers();
// Keep the forward Mako brace separate from both world targets.
bool parkBrace();
void resumeBrace();
// Replacement shaders require the fixed-function default back buffer.
bool backBuffer();
bool opaqueDepth();
// Caller restores all scissor state after the current draw.
bool clipOpening();
void end();
void restore(bool distant=false);
void restoreRegion(double left,double top,double right,double bottom);
void release();
} // namespace scene
