// Original, 32-bit desktop OpenGL smoke test. No game files or visible UI.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <GL/gl.h>
#include <cstdio>
#include <cstdint>
static_assert(sizeof(void*)==4,"Match the retail client");
int main() {
    WNDCLASSA wc={};
    wc.lpfnWndProc=DefWindowProcA;
    wc.hInstance=GetModuleHandleA(nullptr);
    wc.style=CS_OWNDC;
    wc.lpszClassName="ProjectOffscreenProbe1";
    if (!RegisterClassA(&wc)) return 2;
    HWND window=CreateWindowExA(0,wc.lpszClassName,"OpenGL smoke test",WS_POPUP,0,0,
                               96,96,nullptr,nullptr,wc.hInstance,nullptr);
    if (!window) return 3;
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR p={};
    p.nSize=sizeof(p);
    p.nVersion=1;
    p.dwFlags=PFD_DRAW_TO_WINDOW|PFD_DOUBLEBUFFER|PFD_SUPPORT_OPENGL;
    p.iPixelType=PFD_TYPE_RGBA;
    p.cColorBits=32; p.cDepthBits=24;
    const int index=ChoosePixelFormat(dc,&p);
    if (!index || !SetPixelFormat(dc,index,&p)) return 4;
    HGLRC ctx=wglCreateContext(dc);
    if (!ctx || !wglMakeCurrent(dc,ctx)) return 5;
    const auto* renderer=glGetString(GL_RENDERER);
    const auto* version=glGetString(GL_VERSION);
    if (!renderer || !version) return 6;
    std::printf("Renderer: %s\nVersion: %s\n",renderer,version);
    glDrawBuffer(GL_BACK);
    glReadBuffer(GL_BACK);
    glViewport(0,0,96,96);
    glClearColor(0,0,0,1);
    glClear(GL_COLOR_BUFFER_BIT);
    glColor3f(.25f,.75f,1.f);
    glBegin(GL_TRIANGLES);
    glVertex2f(-.8f,-.8f);
    glVertex2f(.8f,-.8f);
    glVertex2f(0,.8f);
    glEnd();
    GLubyte center[4]={},outside[4]={};
    glReadPixels(48,48,1,1,GL_RGBA,GL_UNSIGNED_BYTE,center);
    glReadPixels(3,90,1,1,GL_RGBA,GL_UNSIGNED_BYTE,outside);
    bool ok=glGetError()==GL_NO_ERROR && center[0]>=62 && center[0]<=66 &&
            center[1]>=189 && center[1]<=193 && center[2]==255 &&
            outside[0]==0 && outside[1]==0 && outside[2]==0;
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(ctx);
    ReleaseDC(window,dc);
    DestroyWindow(window);
    UnregisterClassA(wc.lpszClassName,wc.hInstance);
    std::printf("x86 colour and background: %s\n",ok ? "pass" : "failed");
    return ok ? 0 : 7;
}
