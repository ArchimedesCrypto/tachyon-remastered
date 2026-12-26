// SPDX-License-Identifier: LGPL-2.1-or-later
// A presentation surface for the local OpenGLide build. Input stays with the game.
#pragma once
#include "layout.h"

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

static void close() {
    active={};
    widePlate=false;
    if (backdrop != nullptr) DestroyWindow(backdrop);
    backdrop = nullptr;
    drawable = nullptr;
    UnregisterClassA(surfaceClass, GetModuleHandleA(nullptr));
}

static HWND open(HWND owner, int width, int height) {
    if ((width != 2880 && width != 3840) || height != 2160 ||
        GetSystemMetrics(SM_CXSCREEN) != 3840 || GetSystemMetrics(SM_CYSCREEN) != 2160) {
        return nullptr;
    }
    WNDCLASSA wc = {};
    wc.style = CS_OWNDC;
    wc.hInstance = GetModuleHandleA(nullptr);
    wc.lpfnWndProc = surfaceProc;
    wc.lpszClassName = surfaceClass;
    wc.hbrBackground = static_cast<HBRUSH>(GetStockObject(BLACK_BRUSH));
    if (!RegisterClassA(&wc)) return nullptr;

    // The black backing window covers the logical client and both pillarboxes.
    // A child drawable keeps the original raster, scissor and LFB coordinates.
    const DWORD flags = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE;
    backdrop = CreateWindowExA(flags, surfaceClass, "Glide presentation",
        WS_POPUP | WS_CLIPCHILDREN | WS_CLIPSIBLINGS, 0, 0, 3840, 2160,
        owner, nullptr, wc.hInstance, nullptr);
    if (!backdrop) {
        close();
        return nullptr;
    }
    const int left=(3840-width)/2;
    drawable = CreateWindowExA(WS_EX_NOACTIVATE, surfaceClass, "Glide viewport",
        WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS, left, 0, width, height,
        backdrop, nullptr, wc.hInstance, nullptr);
    if (!drawable) {
        close();
        return nullptr;
    }
    ShowWindow(backdrop, SW_SHOWNOACTIVATE);
    UpdateWindow(backdrop);
    RECT rect = {};
    if (!GetWindowRect(drawable, &rect) || rect.left != left || rect.top != 0 ||
        rect.right != left+width || rect.bottom != 2160) {
        close();
        return nullptr;
    }
    active.wide=width==3840;
    return drawable;
}
// Try the actual child and context before Glide initializes its GL state.
static bool tryWide(HWND owner, HWND& window, HDC& dc, HGLRC& context) {
    const DWORD flags=GetFileAttributesA("LabWidescreen.enabled");
    if (flags==INVALID_FILE_ATTRIBUTES || (flags&FILE_ATTRIBUTE_DIRECTORY)) return false;
    HWND child=open(owner,3840,2160);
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
        GLint texture=0, viewport[2]={}, depth=0;
        glGetIntegerv(GL_MAX_TEXTURE_SIZE,&texture);
        glGetIntegerv(GL_MAX_VIEWPORT_DIMS,viewport);
        glGetIntegerv(GL_DEPTH_BITS,&depth);
        if (texture>=3840 && viewport[0]>=3840 && viewport[1]>=2160 && depth>=16) {
            if (depth>16) UserConfig.PrecisionFix=false;
            window=child;
            dc=candidate;
            context=rc;
            GlideMsg("Presentation: 3840x2160+0+0\n");
            return true;
        }
        wglMakeCurrent(nullptr,nullptr);
    }
    if (rc) wglDeleteContext(rc);
    if (candidate) ReleaseDC(child,candidate);
    close();
    return false;
}
} // namespace presentation
