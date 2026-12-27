// SPDX-License-Identifier: LGPL-2.1-or-later
// A presentation surface for the local OpenGLide build. Input stays with the game.
#pragma once
#include "layout.h"
#include "scene.h"

namespace presentation {
Layout active{};
bool widePlate=false;
static HWND backdrop = nullptr;
static HWND drawable = nullptr;
static const char surfaceClass[] = "LocalGlidePresentation1";

static LRESULT CALLBACK surfaceProc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    if (message == WM_NCHITTEST) return HTTRANSPARENT;
    if (message == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
    return DefWindowProcA(window, message, wp, lp);
}

static Rect display{};

// Context-local entry points. Native presentation needs none of these.
struct Target {
    GLuint buffers[2]{};
    PFNGLBINDFRAMEBUFFERPROC bind{};
    PFNGLDELETEFRAMEBUFFERSPROC deleteFbo{};
    PFNGLDELETERENDERBUFFERSPROC deleteBuffers{};
    PFNGLBLITFRAMEBUFFERPROC blit{};

    bool create(int w, int h) {
        PFNGLGENFRAMEBUFFERSPROC gen;
        PFNGLGENRENDERBUFFERSPROC genBuffers;
        PFNGLBINDRENDERBUFFERPROC bindBuffer;
        PFNGLRENDERBUFFERSTORAGEPROC storage;
        PFNGLFRAMEBUFFERRENDERBUFFERPROC attach;
        PFNGLCHECKFRAMEBUFFERSTATUSPROC check;
        using scene::entry;
        if (!entry(gen,"glGenFramebuffers") || !entry(bind,"glBindFramebuffer") ||
            !entry(deleteFbo,"glDeleteFramebuffers") || !entry(blit,"glBlitFramebuffer") ||
            !entry(genBuffers,"glGenRenderbuffers") || !entry(bindBuffer,"glBindRenderbuffer") ||
            !entry(deleteBuffers,"glDeleteRenderbuffers") || !entry(storage,"glRenderbufferStorage") ||
            !entry(attach,"glFramebufferRenderbuffer") || !entry(check,"glCheckFramebufferStatus"))
            return false;
        GLint limit=0;
        glGetIntegerv(GL_MAX_RENDERBUFFER_SIZE,&limit);
        if (w>limit || h>limit) return false;
        gen(1,&active.framebuffer);
        genBuffers(2,buffers);
        if (!defaultFbo() || !buffers[0] || !buffers[1]) return false;
        bind(GL_FRAMEBUFFER,defaultFbo());
        for (int i=0;i<2;++i) {
            bindBuffer(GL_RENDERBUFFER,buffers[i]);
            storage(GL_RENDERBUFFER,i ? GL_DEPTH_COMPONENT24 : GL_RGBA8,w,h);
            attach(GL_FRAMEBUFFER,i ? GL_DEPTH_ATTACHMENT : GL_COLOR_ATTACHMENT0,
                   GL_RENDERBUFFER,buffers[i]);
        }
        bindBuffer(GL_RENDERBUFFER,0);
        return check(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE && glGetError()==GL_NO_ERROR;
    }

    void release() {
        if (defaultFbo()) {
            bind(GL_FRAMEBUFFER,0);
            deleteFbo(1,&active.framebuffer);
            active.framebuffer=0;
        }
        if (buffers[0] || buffers[1]) deleteBuffers(2,buffers);
        *this={};
    }
};
static Target target;

static void swap(HDC dc) {
    if (!defaultFbo()) {
        SwapBuffers(dc);
        return;
    }
    const auto raster=active.drawable();
    GLint read=0,draw=0;
    glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING,&read);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&draw);
    const bool scissor=glIsEnabled(GL_SCISSOR_TEST);
    if (scissor) glDisable(GL_SCISSOR_TEST);
    target.bind(GL_READ_FRAMEBUFFER,defaultFbo());
    target.bind(GL_DRAW_FRAMEBUFFER,0);
    target.blit(0,0,raster.width,raster.height,0,0,display.width,display.height,
                GL_COLOR_BUFFER_BIT,GL_LINEAR);
    SwapBuffers(dc);
    if (read==draw) target.bind(GL_FRAMEBUFFER,draw);
    else {
        target.bind(GL_READ_FRAMEBUFFER,read);
        target.bind(GL_DRAW_FRAMEBUFFER,draw);
    }
    if (scissor) glEnable(GL_SCISSOR_TEST);
}

static void close() {
    target.release();
    display={};
    active={};
    widePlate=false;
    if (backdrop != nullptr) DestroyWindow(backdrop);
    backdrop = nullptr;
    drawable = nullptr;
    UnregisterClassA(surfaceClass, GetModuleHandleA(nullptr));
}

static HWND open(HWND owner, int width, int height) {
    const int screenW=GetSystemMetrics(SM_CXSCREEN), screenH=GetSystemMetrics(SM_CYSCREEN);
    if ((width!=2880 && width!=3840) || height!=2160 || screenW<640 || screenH<480)
        return nullptr;
    const int w=MulDiv(screenH,width,height), h=MulDiv(screenW,height,width);
    display.width=w<screenW ? w : screenW;
    display.height=h<screenH ? h : screenH;
    display.x=(screenW-display.width)/2;
    display.y=(screenH-display.height)/2;
    WNDCLASSA wc = {};
    wc.style = CS_OWNDC;
    wc.hInstance = GetModuleHandleA(nullptr);
    wc.lpfnWndProc = surfaceProc;
    wc.lpszClassName = surfaceClass;
    wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    if (!RegisterClassA(&wc)) return nullptr;

    // The black backing window covers the logical client and both pillarboxes.
    // Only the final resolve uses the child dimensions.
    const DWORD flags = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE;
    backdrop = CreateWindowExA(flags, surfaceClass, "Glide presentation",
        WS_POPUP | WS_CLIPCHILDREN | WS_CLIPSIBLINGS, 0, 0, screenW, screenH,
        owner, nullptr, wc.hInstance, nullptr);
    if (!backdrop) {
        close();
        return nullptr;
    }
    drawable = CreateWindowExA(WS_EX_NOACTIVATE, surfaceClass, "Glide viewport",
        WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS,
        display.x, display.y, display.width, display.height,
        backdrop, nullptr, wc.hInstance, nullptr);
    if (!drawable) {
        close();
        return nullptr;
    }
    ShowWindow(backdrop, SW_SHOWNOACTIVATE);
    UpdateWindow(backdrop);
    RECT rect = {};
    if (!GetWindowRect(drawable, &rect) || rect.left != display.x || rect.top != display.y ||
        rect.right != display.x+display.width || rect.bottom != display.y+display.height) {
        close();
        return nullptr;
    }
    active.wide=width==3840;
    return drawable;
}
static bool initializeTarget() {
    const auto raster=active.drawable();
    const bool scaled=display.width!=raster.width || display.height!=raster.height;
    if (!scaled && !active.wide) return true;
    GLint texture=0, viewport[2]={}, depth=0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE,&texture);
    glGetIntegerv(GL_MAX_VIEWPORT_DIMS,viewport);
    glGetIntegerv(GL_DEPTH_BITS,&depth);
    if (texture>=raster.width && viewport[0]>=raster.width && viewport[1]>=raster.height &&
        depth>=16 && (!scaled || target.create(raster.width,raster.height))) {
        if (scaled) {
            glViewport(0,0,raster.width,raster.height);
            glScissor(0,0,raster.width,raster.height);
        }
        return true;
    }
    target.release();
    if (active.wide) return false; // Retry the safe raster in a fresh context.
    // Glide derives clips, scratch allocation and LFB stride after InitWindow.
    GlideMsg("Presentation: supersampling unavailable, using native 4:3 raster (GL %x)\n",glGetError());
    OpenGL.WindowWidth=display.width;
    OpenGL.WindowHeight=display.height;
    return true;
}

static bool tryContext(HWND owner, int width, HWND& window, HDC& dc, HGLRC& context) {
    HWND child=open(owner,width,2160);
    if (!child) return false;
    HDC candidate=GetDC(child);
    PIXELFORMATDESCRIPTOR format={};
    format.nSize=sizeof(format);
    format.nVersion=1;
    format.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    format.iPixelType=PFD_TYPE_RGBA;
    format.cColorBits=format.cDepthBits=candidate ? GetDeviceCaps(candidate,BITSPIXEL) : 0;
    const int id=candidate ? ChoosePixelFormat(candidate,&format) : 0;
    HGLRC rc=id && SetPixelFormat(candidate,id,&format) ? wglCreateContext(candidate) : nullptr;
    if (rc && wglMakeCurrent(candidate,rc)) {
        if (initializeTarget()) {
            GLint depth=0;
            glGetIntegerv(GL_DEPTH_BITS,&depth);
            if (depth>16) UserConfig.PrecisionFix=false;
            window=child;
            dc=candidate;
            context=rc;
            GlideMsg("Presentation: %dx%d+%d+%d\n",display.width,display.height,display.x,display.y);
            return true;
        }
        wglMakeCurrent(nullptr,nullptr);
    }
    if (rc) wglDeleteContext(rc);
    if (candidate) ReleaseDC(child,candidate);
    close();
    return false;
}

static bool tryWide(HWND owner, HWND& window, HDC& dc, HGLRC& context) {
    const DWORD flags=GetFileAttributesA("LabWidescreen.enabled");
    return flags!=INVALID_FILE_ATTRIBUTES && !(flags&FILE_ATTRIBUTE_DIRECTORY) &&
           tryContext(owner,3840,window,dc,context);
}
} // namespace presentation
