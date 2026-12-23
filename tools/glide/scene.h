// SPDX-License-Identifier: LGPL-2.1-or-later
#pragma once
#include "GlOgl.h"
#include <GL/glext.h>

// Only entry points exported by the active, public Windows OpenGL context.
namespace scene {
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
bool begin(bool first);
bool opaqueDepth();
void end();
void restore();
void release();
} // namespace scene
