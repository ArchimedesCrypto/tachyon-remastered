// SPDX-License-Identifier: LGPL-2.1-or-later
// Hidden WGL fixture. stdout carries tightly packed RGB tiles for the private sheet.
#include <windows.h>
#include <GL/gl.h>
#include <cassert>
#include <cstdio>
#include <fcntl.h>
#include <io.h>
#include <vector>
#include "combat_vfx.h"
#include "combat_vfx_keys.h"
#include "fleet_drives.h"

using namespace combat_vfx;
constexpr int W=512, H=224;
#define LOAD(ret,name,...) auto name=reinterpret_cast<ret(APIENTRY*)(__VA_ARGS__)>(wglGetProcAddress(#name)); assert(name)

int family;
void draw(float alpha,float shift=0) {
    glClear(GL_COLOR_BUFFER_BIT);
    glBegin(GL_QUADS);
    for (int i=0;i<4;i++) {
        float s=(i==1 || i==2), t=i>=2;
        if (family==Beam) glColor4f(.43f,.85f,1,alpha);
        else if (family==ShieldHit) glColor4f(.22f,.68f,1,alpha);
        else glColor4f(1,1,1,alpha);
        glTexCoord2f(s+shift,t);
        glVertex2f(2*s-1,2*t-1);
    }
    glEnd();
}

int main() {
    static_assert(sizeof(fleet_drives::hulls)/sizeof(*fleet_drives::hulls)==11,"fleet");
    for (unsigned i=1;i<sizeof(keys)/sizeof(*keys);i++) assert(keys[i-1].tag<keys[i].tag);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,W,H,nullptr,nullptr,nullptr,nullptr);
    assert(window);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR p={sizeof(p),1,PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER};
    p.cColorBits=32;
    p.cAlphaBits=8;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&p),&p));
    HGLRC rc=wglCreateContext(dc);
    assert(wglMakeCurrent(dc,rc));
    std::fprintf(stderr,"%s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    LOAD(GLuint,glCreateShader,GLenum);
    LOAD(void,glShaderSource,GLuint,int,const char**,const int*);
    LOAD(void,glCompileShader,GLuint);
    LOAD(void,glGetShaderiv,GLuint,GLenum,int*);
    LOAD(void,glGetShaderInfoLog,GLuint,int,int*,char*);
    LOAD(GLuint,glCreateProgram);
    LOAD(void,glAttachShader,GLuint,GLuint);
    LOAD(void,glLinkProgram,GLuint);
    LOAD(void,glGetProgramiv,GLuint,GLenum,int*);
    LOAD(void,glUseProgram,GLuint);
    LOAD(int,glGetUniformLocation,GLuint,const char*);
    LOAD(void,glUniform1f,int,float);
    LOAD(void,glUniform1i,int,int);
    GLuint program=glCreateProgram();
    auto compile=[&](GLenum stage,const char* source) {
        GLuint shader=glCreateShader(stage);
        glShaderSource(shader,1,&source,nullptr);
        glCompileShader(shader);
        int ok=0;
        glGetShaderiv(shader,0x8B81,&ok);
        if (!ok) {
            char log[4096]={};
            glGetShaderInfoLog(shader,sizeof(log),nullptr,log);
            std::fprintf(stderr,"%s\n",log);
            return false;
        }
        glAttachShader(program,shader);
        return true;
    };
    if (!compile(0x8B31,vertex) || !compile(0x8B30,fragment)) return 1;
    glLinkProgram(program);
    int ok=0;
    glGetProgramiv(program,0x8B82,&ok);
    assert(ok);
    glUseProgram(program);
    int mode=glGetUniformLocation(program,"effect"), phase=glGetUniformLocation(program,"u");
    int layer=glGetUniformLocation(program,"layer");
    assert(layer>=0);
    assert(mode>=0 && phase>=0 && mode!=phase);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    glDisable(GL_DITHER);
    _setmode(_fileno(stdout),_O_BINARY);
    std::vector<unsigned char> pixels(W*H*3);
    auto energy=[&]() {
        glReadPixels(0,0,W,H,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
        unsigned sum=0;
        for (auto value:pixels) sum+=value;
        assert(glGetError()==GL_NO_ERROR);
        return sum;
    };
    for (int part=1;part<=3;part++) {
        glUniform1i(mode,part==3 ? RocketFlame : ArcSpark);
        glUniform1i(layer,part);
        glUniform1f(phase,.4f);
        draw(1);
        assert(energy());
    }
    glUniform1i(layer,0);
    for (int e=Beam;e<=ArcSpark;e++) {
        family=e;
        glUniform1i(mode,e);
        glUniform1f(phase,.5f);
        glViewport(0,0,W,H);
        draw(0);
        assert(!energy());
        draw(1,1);
        assert(!energy());
        draw(.25f);
        auto low=energy();
        draw(.5f);
        auto high=energy();
        assert(low && high>low*1.6 && high<low*2.2);
        glClear(GL_COLOR_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        glScissor(0,0,W/2,H);
        draw(1);
        assert(energy());
        for (int y=0;y<H;y++) for (int x=W/2;x<W;x++)
            for (int c=0;c<3;c++) assert(!pixels[3*(y*W+x)+c]);
        glDisable(GL_SCISSOR_TEST);
        if (e==PlasmaBall || e==Explosion || e==Shockwave || e==ShieldHit)
            glViewport((W-H)/2,0,H,H);
        for (int i=0;i<3;i++) {
            float u;
            assert(std::scanf("%f",&u)==1 && u>=0 && u<=1);
            glUniform1f(phase,u);
            draw(1);
            assert(energy());
            assert(std::fwrite(pixels.data(),1,pixels.size(),stdout)==pixels.size());
        }
    }
    assert(glGetError()==GL_NO_ERROR);
    std::fprintf(stderr,"8 effects, 24 samples, GL_NO_ERROR\n");
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(rc);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
