// SPDX-License-Identifier: LGPL-2.1-or-later
// A presentation surface for the local OpenGLide build. Input stays with the game.
#pragma once

namespace presentation {
static HWND backdrop = nullptr;
static HWND drawable = nullptr;
static const char surfaceClass[] = "LocalGlidePresentation1";

static LRESULT CALLBACK surfaceProc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    if (message == WM_NCHITTEST) return HTTRANSPARENT;
    if (message == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
    return DefWindowProcA(window, message, wp, lp);
}

static void close() {
    if (backdrop != nullptr) DestroyWindow(backdrop);
    backdrop = nullptr;
    drawable = nullptr;
    UnregisterClassA(surfaceClass, GetModuleHandleA(nullptr));
}

static HWND open(HWND owner, int width, int height) {
    if (width != 2880 || height != 2160 ||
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
    drawable = CreateWindowExA(WS_EX_NOACTIVATE, surfaceClass, "Glide viewport",
        WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS, 480, 0, width, height,
        backdrop, nullptr, wc.hInstance, nullptr);
    if (!drawable) {
        close();
        return nullptr;
    }
    ShowWindow(backdrop, SW_SHOWNOACTIVATE);
    UpdateWindow(backdrop);
    RECT rect = {};
    if (!GetWindowRect(drawable, &rect) || rect.left != 480 || rect.top != 0 ||
        rect.right != 3360 || rect.bottom != 2160) {
        close();
        return nullptr;
    }
    GlideMsg("Presentation: 2880x2160+480+0\n");
    return drawable;
}
} // namespace presentation
