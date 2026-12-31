"""Wave 46-B. Compare the production x86 shaders with the Diag 46 revision in WGL."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_wave44_performance import WORLD_HOST, compile_native
from tests.test_renderer import INCLUDE
from tools.glide import build, sources


def reference(name):
    return subprocess.check_output(
        ["git", "show", "6b45095fdc5d66c10ad1ebe907d5613556969c8d:tools/glide/" + name],
        cwd=INCLUDE, text=True)


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class ShaderPerformance(unittest.TestCase):
    def test_wgl(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources.prepare(root, False)
            # Use the original bridge's GLSL substitutions for the reference jet.
            drive = reference("drive.cpp")
            old = drive[drive.index("struct LiveShader"):drive.index("bool authoritativeReady")]
            for name in ("plasma.h", "yard_shader.h"):
                (root / ("old_" + name)).write_text(reference(name))
            setup = WORLD_HOST[WORLD_HOST.index("int main() {"):WORLD_HOST.index("    effects();")]
            code = HOST + old + BENCH + setup.replace("int main()", "void run(bool full)") + RUN
            exe = compile_native(root, code, str(INCLUDE / "scene.cpp"), "/link", *build.LIBRARIES,
                                 flags=("/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/DNOMINMAX"))
            subprocess.run([exe], cwd=root, check=True, timeout=360)


HOST = r"""
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <io.h>
#include <fcntl.h>
#include "drive.cpp"
#include "architecture.cpp"
OpenGLStruct OpenGL{};
GlideStruct Glide{};
namespace presentation { Layout active{}; }
namespace plates { bool enabled() { return true; } }
namespace airframe { bool available() { return true; } unsigned footprint(bool) { return 0; } }
void GlideMsg(const char* fmt,...) {
    va_list args;
    va_start(args,fmt);
    vprintf(fmt,args);
    va_end(args);
}
using scene::api;
namespace original {
#include "old_yard_shader.h"
#include "old_plasma.h"
"""

BENCH = r"""
PFNGLGENQUERIESPROC gen;
PFNGLBEGINQUERYPROC beginTime;
PFNGLENDQUERYPROC endTime;
PFNGLGETQUERYOBJECTUIVPROC result;
PFNGLDELETEQUERIESPROC removeQueries;

void clear() {
    glDepthMask(GL_TRUE);
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    if (glIsEnabled(GL_BLEND)) glDepthMask(GL_FALSE);
}

template<class Draw> double measure(Draw draw) {
    for (int j=0;j<8;++j) { clear(); draw(); }
    glFinish();
    GLuint queries[31],times[31];
    gen(31,queries);
    for (GLuint q:queries) {
        clear();
        beginTime(GL_TIME_ELAPSED,q);
        draw();
        endTime(GL_TIME_ELAPSED);
    }
    for (int j=0;j<31;++j) result(queries[j],GL_QUERY_RESULT,&times[j]);
    removeQueries(31,queries);
    std::sort(times,times+31);
    assert(times[15]>0);
    return times[15]/1.e6;
}

using Image=std::vector<unsigned char>;
Image read(int w,int h) {
    Image image(w*h*4);
    glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,image.data());
    assert(glGetError()==GL_NO_ERROR);
    return image;
}

void compare(const Image& a,const Image& b,bool jet) {
    double sum=0,other=0,delta=0,aa=0,bb=0,ab=0;
    for (size_t i=0;i<a.size();i+=4) {
        double x=0,y=0;
        for (int k=0;k<3;++k) {
            delta+=std::abs(int(a[i+k])-int(b[i+k]));
            x+=a[i+k]; y+=b[i+k];
        }
        sum+=x; other+=y;
        aa+=x*x; bb+=y*y; ab+=x*y;
    }
    double n=a.size()/4;
    double corr=(ab-sum*other/n)/std::sqrt((aa-sum*sum/n)*(bb-other*other/n));
    double error=delta/(3*n);
    printf(" MAE %.4f corr %.5f energy %.5f\n",error,corr,other/sum);
    assert(sum>0 && other>0 && corr>.99 && error<1.5 && std::abs(other/sum-1)<.02);
    if (jet) assert(delta/sum<.04);
}

void yardBench(int w,int h,bool timing) {
    glViewport(0,0,w,h);
    GLuint ref=api.program(foundry::vertex,original::yard::fragment);
    assert(ref);
    GLint role=api.uniform(ref,"role");
    // The tablet launch includes very dark walls and several UV repeats.
    const float spans[][5]={{0,0,1,1,.8f},{0,0,2.18f,1,.996f},
        {.753f,.064f,.836f,.882f,.776f},{.022f,.801f,3.998f,.988f,.077f},
        {.302f,.453f,.999f,.999f,.071f}};
    const float* uv=spans[0];
    auto quad=[&] {
        glColor3f(uv[4],uv[4],uv[4]);
        glBegin(GL_QUADS);
        glTexCoord2f(uv[0],uv[1]); glVertex3f(0,60,.002f);
        glTexCoord2f(uv[0],uv[3]); glVertex3f(0,420,.002f);
        glTexCoord2f(uv[2],uv[3]); glVertex3f(640,420,.002f);
        glTexCoord2f(uv[2],uv[1]); glVertex3f(640,60,.002f);
        glEnd();
    };
    auto selectShader=[&](int r,bool fast) {
        if (!fast) {
            api.use(ref);
            api.setInt(role,r);
        } else {
            bool hot=r>=6 && r<=9;
            auto& shader=hot ? architecture::launchPrograms[r-6] : architecture::coating;
            assert(hot ? architecture::prepareLaunch(shader,r) : architecture::prepare(shader,yard::fragment));
            glBindTexture(GL_TEXTURE_2D,hot ? architecture::noise : 0);
            api.use(shader.program);
            api.setInt(shader.surface,hot ? 0 : r);
        }
    };
    if (timing) {
        for (int r=6;r<=9;++r) { selectShader(r,true); quad(); }
        selectShader(8,false);
        for (int j=0;j<160;++j) quad();
        glFinish();
        for (int r=6;r<=9;++r) {
            selectShader(r,false);
            double before=measure(quad);
            selectShader(r,true);
            double after=measure(quad);
            printf("yard %d %d %.6f -> %.6f ms (%.2fx)\n",h,r,before,after,before/after);
        }
    } else for (int index=1;index<yard::Count+4;++index) {
        bool launch=index>=yard::Count;
        int r=launch ? index-yard::Count+6 : index;
        if (h!=2160 && (launch || r<6 || r>9)) continue;
        uv=spans[launch ? r-5 : 0];
        selectShader(r,false);
        clear(); quad();
        auto baseline=read(w,h);
        selectShader(r,true);
        clear(); quad();
        printf("%s %d %d",launch ? "launch" : "pixels",h,r);
        compare(baseline,read(w,h),false);
    }
    api.use(0);
    api.deleteProgram(ref);
}

void driveBench() {
    assert(original::prepareLive() && drive::authoritativeReady() && drive::prepare());
    glViewport(0,0,3840,2160);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    for (bool timing:{true,false})
    for (int d:{12,30,80}) for (auto pass:{drive::Halo,drive::Jet}) {
        Image baseline;
        double before=0;
        for (bool fast:{false,true}) {
            auto setup=[&](const auto& s) {
                api.use(s.program);
                api.setVector(s.lens,320,240,686.21f);
                api.setVector(s.limits,1,300,0);
                api.setVector(s.axis,0,0,1);
                api.setVector(s.source,0,0,-float(d));
                api.setVector(s.settings,5,.85f,float(pass));
                api.setFloat(s.bore,1);
            };
            if (fast) setup(drive::live);
            else setup(original::live);
            drive::Bounds b;
            bool jet=pass==drive::Jet;
            if (fast) {
                if (jet) b.jet({0,0,-double(d)},{0,0,1},5,2.1,320,240,686.21,1);
                else b.include({0,0,-double(d)},5.2,320,240,686.21,1);
            } else {
                double r=jet ? 2.1 : 5.2;
                double z=686.21*r/(d-r-(jet ? 5 : 0));
                b={320-z,240-z,320+z,240+z};
            }
            auto draw=[&] { b.emit(false,true); };
            if (timing) {
                if (d==12 && !jet && !fast) {
                    for (int j=0;j<640;++j) draw();
                    glFinish();
                }
                if (!fast) before=measure(draw);
                else printf("drive %d %s %.6f -> %.6f ms\n",d,jet ? "jet" : "halo",before,measure(draw));
                continue;
            }
            clear(); draw();
            if (!fast) {
                baseline=read(3840,2160);
            } else {
                printf("pixels %d %s",d,jet ? "jet" : "halo");
                compare(baseline,read(3840,2160),true);
            }
        }
    }
    api.use(0);
    api.deleteProgram(original::live.program);
    original::live={};
}
"""

RUN = r"""
    assert(scene::entry(gen,"glGenQueries") && scene::entry(beginTime,"glBeginQuery") &&
           scene::entry(endTime,"glEndQuery") && scene::entry(result,"glGetQueryObjectuiv") &&
           scene::entry(removeQueries,"glDeleteQueries"));
    GLuint fbo,tex[2];
    api.genFramebuffers(1,&fbo);
    api.bindFramebuffer(GL_FRAMEBUFFER,fbo);
    glGenTextures(2,tex);
    for (int i=0;i<2;++i) {
        glBindTexture(GL_TEXTURE_2D,tex[i]);
        glTexImage2D(GL_TEXTURE_2D,0,i ? GL_DEPTH_COMPONENT24 : GL_RGBA8,3840,2160,0,
                     i ? GL_DEPTH_COMPONENT : GL_RGBA,GL_UNSIGNED_INT,nullptr);
        api.attach(GL_FRAMEBUFFER,i ? GL_DEPTH_ATTACHMENT : GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tex[i],0);
    }
    assert(api.check(GL_FRAMEBUFFER)==GL_FRAMEBUFFER_COMPLETE);
    glBindTexture(GL_TEXTURE_2D,0);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,640,420,60,-1,0);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    if (full) {
        // Keep CPU readbacks outside the sustained GPU timing run.
        yardBench(3840,2160,true);
        yardBench(1920,1080,true);
        driveBench();
        glDepthMask(GL_TRUE);
        glDisable(GL_BLEND);
        yardBench(3840,2160,false);
        yardBench(1920,1080,false);
    } else {
        assert(architecture::prepareLaunch(architecture::launchPrograms[2],8));
        assert(drive::authoritativeReady() && drive::prepare());
    }
    // Paint over non-default state, including another active texture.
    GLuint sentinel[2];
    glGenTextures(2,sentinel);
    glBindTexture(GL_TEXTURE_2D,sentinel[0]);
    api.activeTexture(GL_TEXTURE1);
    glBindTexture(GL_TEXTURE_2D,sentinel[1]);
    glEnable(GL_BLEND);
    glEnable(GL_FOG);
    glEnable(GL_ALPHA_TEST);
    glEnable(GL_LIGHTING);
    auto& bay=architecture::launchPrograms[2];
    api.use(drive::program);
    TVertexStruct v={0,60,.002f,1,640,60,.002f,1,0,420,.002f,1};
    TTextureStruct uv={0,0,0,1,1,0,0,1,0,1,0,1};
    TColorStruct c={1,1,1,1,1,1,1,1,1,1,1,1};
    architecture::paint(bay,8,&v,&c,&uv,1,architecture::noise);
    GLint value;
    glGetIntegerv(GL_CURRENT_PROGRAM,&value);
    assert(GLuint(value)==drive::program);
    api.use(0);
    glGetIntegerv(GL_ACTIVE_TEXTURE,&value);
    assert(value==GL_TEXTURE1);
    glGetIntegerv(GL_TEXTURE_BINDING_2D,&value);
    assert(GLuint(value)==sentinel[1]);
    api.activeTexture(GL_TEXTURE0);
    glGetIntegerv(GL_TEXTURE_BINDING_2D,&value);
    assert(GLuint(value)==sentinel[0]);
    assert(glIsEnabled(GL_BLEND) && glIsEnabled(GL_ALPHA_TEST) &&
           glIsEnabled(GL_FOG) && glIsEnabled(GL_LIGHTING));
    glDeleteTextures(2,sentinel);
    GLuint noise=architecture::noise;
    assert(glIsTexture(noise));
    architecture::release();
    drive::release();
    assert(!glIsTexture(noise) && !drive::live.program && !drive::program);
    api.deleteFramebuffers(1,&fbo);
    glDeleteTextures(2,tex);
    assert(glGetError()==GL_NO_ERROR);
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(context));
    ReleaseDC(window,dc);
    DestroyWindow(window);
    api={};
}
int main() {
    setbuf(stdout,nullptr);
    Image pixels(256*256*4);
    LARGE_INTEGER rate,a,b;
    QueryPerformanceFrequency(&rate);
    QueryPerformanceCounter(&a);
    for (int i=0;i<20;++i) architecture::bakeNoise(pixels.data());
    QueryPerformanceCounter(&b);
    printf("CPU lattice %.4f ms\n",50.*(b.QuadPart-a.QuadPart)/rate.QuadPart);
    run(true);
    run(false);
}
"""
