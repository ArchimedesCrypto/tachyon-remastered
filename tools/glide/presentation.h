// SPDX-License-Identifier: LGPL-2.1-or-later
// A presentation surface for the local OpenGLide build. Input stays with the game.
#pragma once
#include <algorithm>
#include "layout.h"
#include "scene.h"
#include "GLRender.h"
#include "orbit.h"
#include "sky_keys.h"
#include "sable.h"
#include "launchmask.h"

namespace presentation {
Layout active{};
bool widePlate=false;
bool aspectHover=false, flight=false;
static HWND backdrop = nullptr;
static HWND drawable = nullptr;
static const char surfaceClass[] = "LocalGlidePresentation1";

static LRESULT CALLBACK surfaceProc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    if (message == WM_NCHITTEST) return HTTRANSPARENT;
    if (message == WM_MOUSEACTIVATE) return MA_NOACTIVATE;
    return DefWindowProcA(window, message, wp, lp);
}

static Rect display{};
static int preference=-1;
static bool keyHeld=false, buttonHeld=false;

static Rect fit(int screenW,int screenH,int width) {
    const int w=MulDiv(screenH,width,2160), h=MulDiv(screenW,2160,width);
    const int dw=w<screenW ? w : screenW, dh=h<screenH ? h : screenH;
    return {(screenW-dw)/2,(screenH-dh)/2,dw,dh};
}

// A CPU-clipped camera can still have an ordinary full Glide clip. Only
// commit its evidence after WorldView has rejected previews and subviews.
static bool cameraBatch=false, cameraFrame=false;
bool fullFlight() { return active.wide && flight && !cameraFrame; }

// Recognized space textures can arrive in fragments wholly inside the
// cinematic bars. A cockpit or a screen-edge vertex is unnecessary there.
bool worldBatch(const materials::Key& material,const TVertexStruct* v,long count,
                bool multi,bool cockpit,bool& sky) {
    sky=false;
    cameraBatch=false;
    if (!active.wide || !v || count<1 || Glide.WindowWidth!=640 || Glide.WindowHeight!=480 ||
        Glide.State.DepthBufferMode!=GR_DEPTHBUFFER_WBUFFER ||
        (widePlate && !flight && !cockpit)) return false;
    if (!Glide.State.DepthBufferWritting && !multi) {
        if (OpenGL.Texture && ((!OpenGL.Blend &&
            (orbit::identify(material)>=orbit::Night || spaceMap(material) ||
             (cockpit && material.format==5 && material.width==material.height))) ||
            (OpenGL.Blend && sky::identify(material)==sky::Nebula))) {
            sky=dome(v,count,true);
        }
        const bool mask=!OpenGL.Blend && count<=48 &&
            (!OpenGL.Texture || (material.format==5 && material.width==material.height));
        if (count>=2 && (sky ? !flight : mask)) {
            // Match the same zero-depth launch masks as placement::batch.
            sable::Bars bounds;
            for (long i=0;i<count;++i) {
                const auto& t=v[i];
                if (!bounds.add(t.ax,t.ay,t.az) || !bounds.add(t.bx,t.by,t.bz) ||
                    !bounds.add(t.cx,t.cy,t.cz)) return false;
            }
            cameraBatch=bounds.valid();
            sky=sky || cameraBatch || launchmask::opening(OpenGL.Texture,count,bounds.left,
                                                          bounds.top,bounds.right,bounds.bottom);
        }
    }
    if (sky || flight) return false;
    if (cockpit) return v[0].az>0 && v[0].az<1;
    if (multi || OpenGL.Blend || !Glide.State.DepthBufferWritting) return false;
    // A menu can write a constant W, even at different depths per quad.
    // Require perspective within a triangle, not just across the batch.
    bool slope=false;
    float top=480, bottom=0;
    for (long i=0;i<count;++i) {
        const auto& t=v[i];
        if (!(t.az>0 && t.az<1 && t.bz>0 && t.bz<1 && t.cz>0 && t.cz<1)) return false;
        slope|=t.az!=t.bz || t.az!=t.cz;
        top=(std::min)({top,t.ay,t.by,t.cy});
        bottom=(std::max)({bottom,t.ay,t.by,t.cy});
    }
    // An opaque bay can precede the dome. Match the same clipping planes
    // as orbit::Samples, never a constant-depth movie or menu rectangle.
    cameraBatch=slope && (std::abs(top-61)<.125 || std::abs(top-60)<.125) &&
        std::abs(top+bottom-480)<.25;
    return slope;
}

// Geometry already arrives projected. Ordinary flight widens its clip
// volume at the original pixel pitch. A cinematic has its own 16:9 crop.
WorldView::WorldView(bool sky,bool spatial) {
    const bool inset=cameraBatch;
    cameraBatch=false;
    if (!active.wide || (!sky && !flight && !spatial) ||
        Glide.State.OriginInformation!=GR_ORIGIN_UPPER_LEFT) return;
    GLint view[4];
    glGetIntegerv(GL_VIEWPORT,view);
    const auto safe=active.safe();
    // Cinematic clips can occupy the full width between symmetric bars.
    // The last edge may be inclusive (one logical pixel plus raster rounding).
    const auto cinematic=[&](const GLint* box) {
        return box[0]<=safe.x+9 && box[0]+box[2]>=safe.x+safe.width-9 &&
               box[1]>9 && box[1]<=365 && std::abs(2*box[1]+box[3]-safe.height)<=6;
    };
    bool masked=cinematic(view);
    if (view[0]<safe.x || view[1]<0 || (!active.coversSafe(view) && !masked)) return;
    // grBufferClear disables scissoring after a clipped clear. The viewport
    // still holds grClipWindow's integer raster edges (1..639 -> 484..3355).
    int left=view[0], right=(std::min)(view[0]+view[2],safe.x+safe.width);
    int bottom=view[1], top=(std::min)(view[1]+view[3],safe.height);
    if (glIsEnabled(GL_SCISSOR_TEST)) {
        GLint clip[4];
        glGetIntegerv(GL_SCISSOR_BOX,clip);
        if (!active.coversSafe(clip) && !cinematic(clip)) return;
        masked|=cinematic(clip);
        left=(std::max)(left,clip[0]);
        right=(std::min)(right,clip[0]+clip[2]);
        bottom=(std::max)(bottom,clip[1]);
        top=(std::min)(top,clip[1]+clip[3]);
    }
    const auto pass=active.full(Pass::Wide);
    // The submitted picture ends at x=1..639, y=61..419. Merely opening
    // the sides cannot recover triangles clipped by the game. Inscribe
    // 16:9 in that picture, using one pitch for sky, hulls and later flushes.
    if (!flight) cameraFrame=inset || (masked && bottom>=int(59*Layout::s));
    glPushAttrib(GL_VIEWPORT_BIT|GL_TRANSFORM_BIT|GL_SCISSOR_BIT);
    if (masked && !cameraFrame) {
        glEnable(GL_SCISSOR_TEST);
        glScissor(0,bottom,pass.viewport.width,top-bottom);
    } else glScissor(0,0,pass.viewport.width,pass.viewport.height);
    glViewport(0,0,pass.viewport.width,pass.viewport.height);
    glMatrixMode(GL_PROJECTION);
    glPushMatrix();
    glLoadIdentity();
    const auto& o=pass.ortho;
    if (cameraFrame) {
        constexpr double half=179.*16/9;
        glOrtho(320-half,320+half,419,61,OpenGL.ZNear,OpenGL.ZFar);
    } else if (sky) glOrtho(1,639,479,1,OpenGL.ZNear,OpenGL.ZFar);
    else glOrtho(o.left,o.right,o.bottom,o.top,OpenGL.ZNear,OpenGL.ZFar);
    glMatrixMode(GL_MODELVIEW);
    expanded=true;
    if (!flight) {
        // Clear the complement of the actual Glide clip once. Stale depth
        // even just inside the nominal safe area can reject the entire dome.
        glPushAttrib(GL_SCISSOR_BIT|GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);
        glDepthMask(GL_TRUE);
        const auto clear=[](int x,int y,int w,int h) {
            glScissor(x,y,w,h);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        };
        clear(0,0,left,safe.height);
        clear(right,0,pass.viewport.width-right,safe.height);
        if (bottom>0) clear(left,0,right-left,bottom);
        if (top<safe.height) clear(left,top,right-left,safe.height-top);
        glPopAttrib();
        flight=widePlate=true;
    }
}
WorldView::~WorldView() {
    if (!expanded) return;
    glMatrixMode(GL_PROJECTION);
    glPopMatrix();
    glPopAttrib();
}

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

static void resolve(HDC dc) {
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

// Change only presentation resources between frames. Glide's 2880-wide
// LFB, logical input window, texture objects and WGL context stay alive.
static bool toggle() {
    if (!drawable || OpenGL.WindowWidth!=2880 || OpenGL.WindowHeight!=2160) return false;
    const Layout old=active;
    const int width=old.wide ? 2880 : 3840;
    const auto next=fit(GetSystemMetrics(SM_CXSCREEN),GetSystemMetrics(SM_CYSCREEN),width);
    Target pending{};
    active={!old.wide,0};
    const bool scaled=next.width!=width || next.height!=2160;
    GLint limit=0;
    glGetIntegerv(GL_MAX_TEXTURE_SIZE,&limit);
    if (limit<width || (scaled && !pending.create(width,2160)) ||
        !SetWindowPos(drawable,nullptr,next.x,next.y,next.width,next.height,SWP_NOZORDER|SWP_NOACTIVATE)) {
        pending.release();
        active=old;
        if (defaultFbo()) target.bind(GL_FRAMEBUFFER,defaultFbo());
        return false;
    }
    const Layout replacement=active;
    active=old;
    const auto api=scene::api;
    scene::release();
    scene::api=api;
    target.release();
    target=pending;
    active=replacement;
    if (defaultFbo()) target.bind(GL_FRAMEBUFFER,defaultFbo());
    display=next;
    const int dx=offset()-old.safe().x;
    GLint v[4],s[4];
    glGetIntegerv(GL_VIEWPORT,v);
    glGetIntegerv(GL_SCISSOR_BOX,s);
    glViewport(v[0]+dx,v[1],v[2],v[3]);
    glScissor(s[0]+dx,s[1],s[2],s[3]);
    preference=int(active.wide);
    GlideMsg("Presentation aspect: %s\n",active.wide ? "16:9 widescreen" : "4:3 classic");
    return true;
}

static void input(bool chord,bool click,bool focused) {
    const bool change=(chord && !keyHeld) || (aspectHover && click && !buttonHeld);
    keyHeld=chord;
    buttonHeld=click;
    aspectHover=false;
    if (focused && change && !toggle()) GlideMsg("Presentation: aspect switch unavailable\n");
}

static void swap(HDC dc) {
    resolve(dc);
    cameraBatch=cameraFrame=flight=false;
    if (!drawable) return;
    DWORD process=0;
    GetWindowThreadProcessId(GetForegroundWindow(),&process);
    input((GetAsyncKeyState(VK_CONTROL)&GetAsyncKeyState('W')&0x8000)!=0,
          (GetAsyncKeyState(VK_LBUTTON)&0x8000)!=0,process==GetCurrentProcessId());
}

static void close() {
    cameraBatch=cameraFrame=flight=aspectHover=keyHeld=buttonHeld=false;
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
    display=fit(screenW,screenH,width);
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

static decltype(&CreateThread) driverCreateThread = nullptr;

static HANDLE WINAPI paddedDriverThread(
    LPSECURITY_ATTRIBUTES attrs, SIZE_T stack, LPTHREAD_START_ROUTINE start,
    LPVOID param, DWORD flags, LPDWORD tid) {
    constexpr SIZE_T floor = 2u * 1024u * 1024u;
    if (stack < floor) {
        stack = floor;
        flags |= STACK_SIZE_PARAM_IS_A_RESERVATION;
    }
    auto fn = driverCreateThread ? driverCreateThread : &CreateThread;
    return fn(attrs, stack, start, param, flags, tid);
}

static bool hostNeedsDriverStack() {
    auto* base = reinterpret_cast<const BYTE*>(GetModuleHandleA(nullptr));
    if (!base) return false;
    auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return false;
    auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return false;
    return nt->OptionalHeader.SizeOfStackReserve < 1024u * 1024u;
}

static void patchModuleCreateThread(HMODULE mod) {
    if (!mod) return;
    auto* base = reinterpret_cast<BYTE*>(mod);
    auto* dos = reinterpret_cast<const IMAGE_DOS_HEADER*>(base);
    if (dos->e_magic != IMAGE_DOS_SIGNATURE) return;
    auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS*>(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return;
    if (nt->OptionalHeader.NumberOfRvaAndSizes <= IMAGE_DIRECTORY_ENTRY_IMPORT) return;
    const auto dir = nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT];
    if (!dir.VirtualAddress) return;
    auto* imp = reinterpret_cast<const IMAGE_IMPORT_DESCRIPTOR*>(base + dir.VirtualAddress);
    const ULONG_PTR target = reinterpret_cast<ULONG_PTR>(&paddedDriverThread);
    for (; imp->Name; ++imp) {
        const char* dll = reinterpret_cast<const char*>(base + imp->Name);
        if (lstrcmpiA(dll, "KERNEL32.dll") != 0 && lstrcmpiA(dll, "KERNELBASE.dll") != 0) continue;
        if (!imp->OriginalFirstThunk || !imp->FirstThunk) continue;
        auto* oft = reinterpret_cast<const IMAGE_THUNK_DATA*>(base + imp->OriginalFirstThunk);
        auto* iat = reinterpret_cast<IMAGE_THUNK_DATA*>(base + imp->FirstThunk);
        for (; oft->u1.AddressOfData && iat->u1.Function; ++oft, ++iat) {
            if (IMAGE_SNAP_BY_ORDINAL(oft->u1.Ordinal)) continue;
            auto* byName = reinterpret_cast<const IMAGE_IMPORT_BY_NAME*>(base + oft->u1.AddressOfData);
            if (lstrcmpA(reinterpret_cast<const char*>(byName->Name), "CreateThread") != 0) continue;
            if (iat->u1.Function == target) return;
            DWORD oldProt = 0;
            if (VirtualProtect(&iat->u1.Function, sizeof(iat->u1.Function), PAGE_READWRITE, &oldProt)) {
                if (!driverCreateThread) {
                    driverCreateThread = reinterpret_cast<decltype(&CreateThread)>(iat->u1.Function);
                }
                iat->u1.Function = target;
                VirtualProtect(&iat->u1.Function, sizeof(iat->u1.Function), oldProt, &oldProt);
            }
            return;
        }
    }
}

// Legacy x86 hosts like space.exe declare a 64 KiB PE stack reserve, which causes
// modern OpenGL ICD worker threads (e.g. nvoglv32.dll) to hit STATUS_STACK_OVERFLOW.
static void guardDriverStack() {
    if (!hostNeedsDriverStack()) return;
    static const char* const icds[] = {
        "nvoglv32.dll", "atioglxx.dll", "ig7icd32.dll", "ig8icd32.dll",
        "ig9icd32.dll", "ig11icd32.dll", "igxelpicd32.dll", "opengl32.dll",
    };
    for (const char* name : icds) patchModuleCreateThread(GetModuleHandleA(name));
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
    guardDriverStack();
    const int id=candidate ? ChoosePixelFormat(candidate,&format) : 0;
    guardDriverStack();
    const BOOL pixelOk=id && SetPixelFormat(candidate,id,&format);
    guardDriverStack();
    HGLRC rc=pixelOk ? wglCreateContext(candidate) : nullptr;
    guardDriverStack();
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
    return (preference>=0 ? preference!=0 : flags!=INVALID_FILE_ATTRIBUTES && !(flags&FILE_ATTRIBUTE_DIRECTORY)) &&
           tryContext(owner,3840,window,dc,context);
}
} // namespace presentation
