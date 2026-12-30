"""Synthetic x86 host and hidden compatibility-profile WGL surface."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_renderer import compile_fixture, INCLUDE
from tools.glide.sources import ROOT, REVISION, HEADERS


def compile_bridge(root, fixture, exe):
    # Link the driver shader loader without requiring the rest of Glide.
    for header in HEADERS:
        path = root / header.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(header.read(ROOT / "sources" / REVISION, False))
    (root / "GlOgl.h").write_text("#include <cstdio>\n#define GlideMsg printf\n")
    loader = (INCLUDE / "scene.cpp").read_text().split("namespace scene {", 1)[1].split("namespace {", 1)[0]
    src = root / "bridge.cpp"
    fixture += '\n#include "drive.cpp"\nnamespace scene { bool backBuffer(){return true;} bool clipOpening(){return true;} }\n'
    src.write_text(fixture + "\nnamespace scene {" + loader + "}\n")
    old = os.environ.get("CL")
    try:
        os.environ["CL"] = f'/O2 /I"{root}"'
        compile_fixture(src, exe)
    finally:
        if old is None:
            os.environ.pop("CL", None)
        else:
            os.environ["CL"] = old


FIXTURE = r"""
#include "engine_bridge.cpp"
static void (*drainTriangles)();
void RenderDrawTriangles() { if (drainTriangles) drainTriangles(); }
#pragma comment(linker,"/STACK:65536")
#pragma comment(lib,"bcrypt")
#pragma comment(lib,"user32")
#pragma comment(lib,"gdi32")
#pragma comment(lib,"opengl32")
#define CHECK(x) do { if (!(x)) { printf("failed %d: %s\n",__LINE__,#x); return 1; } } while (0)
namespace presentation {
Layout active{};
WorldView::WorldView(bool,bool) {
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(active.wide ? Layout::L : 0,active.wide ? Layout::R : 640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
}
WorldView::~WorldView() {}
}
using namespace engine_bridge;

static int calls;
static void __cdecl stock(int a,int b,int c,int d,int e) {
    calls += a+b+c+d+e;
}
static unsigned before[9],after[9];
static void invoke(void* entry) {
    unsigned short cw=0x077f, observed=0;
    float value=0;
    __asm {
        pushad
        fldcw cw
        fld1
        mov eax,entry
        mov ecx,123
        mov edx,456
        stc
        pushfd
        pop before[32]
        mov before[0],eax
        mov before[4],ecx
        mov before[8],edx
        mov before[12],ebx
        mov before[16],esp
        mov before[20],ebp
        mov before[24],esi
        mov before[28],edi
        call eax
        mov after[0],eax
        mov after[4],ecx
        mov after[8],edx
        mov after[12],ebx
        mov after[16],esp
        mov after[20],ebp
        mov after[24],esi
        mov after[28],edi
        pushfd
        pop after[32]
        fnstcw observed
        fstp value
        fninit
        popad
    }
    if (value!=1 || observed!=cw) abort();
}

int main() {
    HWND h=CreateWindowA("STATIC","",WS_POPUP,0,0,3840,2160,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(h);
    PIXELFORMATDESCRIPTOR pf={sizeof(pf),1,PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL,PFD_TYPE_RGBA,32};
    pf.cDepthBits=24;
    CHECK(SetPixelFormat(dc,ChoosePixelFormat(dc,&pf),&pf));
    context=wglCreateContext(dc);
    CHECK(wglMakeCurrent(dc,context));
    printf("%s\n",glGetString(GL_RENDERER));
    SetEnvironmentVariableA("TACHYON_ENGINE_BRIDGE","1");
    const BYTE image[]="synthetic image";
    CHECK(compatible(0x400000,image,sizeof image,"IMAGE_HASH"));
    CHECK(!compatible(0x400000,image,sizeof image,pin));
    CHECK(!compatible(0x400000,image,sizeof image,steamPin));
    CHECK(!compatible(0x500000,image,sizeof image,"IMAGE_HASH"));
    const CodeSpan syntheticSpan[]={{Word(image),sizeof image,"IMAGE_HASH"}};
    CHECK(matchesCodeSpans(syntheticSpan,1));
    const CodeSpan badSpan[]={{Word(image),sizeof image,pin}};
    CHECK(!matchesCodeSpans(badSpan,1));
    SetEnvironmentVariableA("TACHYON_ENGINE_BRIDGE","0");
    CHECK(!compatible(0x400000,image,sizeof image,"IMAGE_HASH"));
    init();
    CHECK(!installed);
    SetEnvironmentVariableA("TACHYON_ENGINE_BRIDGE",nullptr);
    CHECK(!verified());
    remove("OpenGLid.log");
    init();
    {
        File log(fopen("OpenGLid.log","r"),fclose);
        char line[256]{};
        CHECK(log && fgets(line,sizeof line,log.get()) && strstr(line,"Bridge init: verified failed"));
    }
    remove("OpenGLid.log");
    BYTE* mem=(BYTE*)VirtualAlloc(nullptr,4096,MEM_COMMIT|MEM_RESERVE,PAGE_EXECUTE_READWRITE);
    CHECK(mem);
    memset(mem,0x90,4096);
    for (unsigned j=0;j<_countof(sites);j++) {
        sites[j]={Word(mem+j*32),5,"NOP_HASH"};
    }
    BYTE* stub=mem+Queue*32;
    branch(stub,Word(stub+16),0xe8);
    BYTE* caller=mem+512;
    for (BYTE j=0;j<5;j++) { caller[2+2*j]=0x6a; caller[3+2*j]=5-j; }
    caller[0]=0x6a; caller[1]=77;
    branch(caller+12,Word(stub));
    const BYTE cleanup[]={0x8d,0x64,0x24,24,0xc3};
    memcpy(stub+5,cleanup,sizeof cleanup);
    branch(stub+16,Word(stock));
    sites[Queue].digest="CALL_HASH";
    BYTE original[4096];
    memcpy(original,mem,4096);
    mem[0]++;
    CHECK(!attach() && !installed);
    mem[0]--;
    owner=GetCurrentThreadId();
    CHECK(attach());
    invoke(caller);
    CHECK(calls==15 && before[4]==after[4]);

    shape::Model model{};
    shape::Part part{};
    part.surface.indices=3;
    part.surface.emission[0]=2;
    part.surface.tint[0]=part.surface.tint[3]=1;
    part.vertices={{{-2,-2,0}},{{2,-2,0}},{{0,2,-5}}};
    for (auto& v:part.vertices) v.normal[2]=-1;
    part.indices={0,1,2};
    model.levels[0].parts.push_back(part);
    static Resident mesh;
    CHECK(mesh.upload(model));
    setResolver([](const char* name,Asset& a) {
        a={0,{1,0,0,0,1,0,0,0,1},{},&mesh};
        return catalog::find(name)!=nullptr;
    });
    Instance sample={1,42,8,{0,0,4},{1,0,0,0,1,0,0,0,1},320,240,180,1,100};
    CHECK(resolveModel("orion.pak",sample.asset));
    Asset unknown{};
    CHECK(!resolveModel("unknown.pak",unknown));
    Instance invalid=sample;
    invalid.mat[2]=NAN;
    CHECK(!admit(invalid,MainWorld));
    setResolver([](const char*,Asset& a) {
        a={0,{1,0,0,0,1,0,0,0,1},{},&mesh};
        return true;
    });
    current.descriptor=77;
    current.ready=true;
    current.instance=sample;
    strcpy_s(current.name,"ORION.PAK");
    invoke(caller);
    CHECK(calls==30 && !count);
    claims().enabled=true;
    for (bool wide:{false,true}) {
        presentation::active.wide=wide;
        glViewport(0,0,320,240);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        current={};
        current.context=MainWorld;
        current.instance=sample;
        strcpy_s(current.name,"ORION.PAK");
        current.ready=true;
        current.descriptor=77;
        int old=calls;
        for (int j=0;j<4;j++) {
            invoke(caller);
            CHECK(!memcmp(before,after,sizeof before));
        }
        CHECK(calls==old && count==1);
        current.decided=false;
        current.instance.objectPtr++;
        invoke(caller);
        CHECK(count==2 && calls==old);
        onFlush();
        onFlush();
        CHECK(drawn==2 && replaced());
        GLubyte pixel[4];
        auto center=[&]() { glReadPixels(160,120,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel); };
        center();
        CHECK(pixel[0]>200);
        glEnable(GL_DEPTH_TEST);
        for (float q:{.1f,.95f}) {
            glColor3f(0,1,0);
            glBegin(GL_TRIANGLES);
            glVertex3f(0,480,q); glVertex3f(640,480,q); glVertex3f(320,0,q);
            glEnd();
            center();
            CHECK(pixel[q<.5f ? 0 : 1]>200);
        }
        CHECK(glGetError()==GL_NO_ERROR);
        onSwap();
        CHECK(!replaced());
    }
    // Project a vertical edge at logical x=360. Sample both adjacent
    // pixels against the retail 480-line pitch, including pillarboxing.
    mesh.release();
    part.vertices={{{0,-2,0}},{{2,0,0}},{{0,2,0}}};
    for (auto& v:part.vertices) v.normal[2]=-1;
    model.levels[0].parts[0]=part;
    CHECK(mesh.upload(model));
    sample.pos[0]=1;
    sample.focal=160;
    for (int height:{1080,1440,2160}) for (bool wide:{false,true}) {
        presentation::active.wide=wide;
        presentation::WorldView projection(false,true);
        int width=height*16/9, viewWidth=wide ? width : height*4/3;
        glViewport((width-viewWidth)/2,0,viewWidth,height);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        draw(sample);
        GLubyte pixels[8];
        glReadPixels(width/2+height/12-1,height/2,2,1,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
        CHECK(pixels[0]==0 && pixels[4]>200);
        CHECK(glGetError()==GL_NO_ERROR);
    }
    mesh.release();
    shutdown();
    CHECK(!memcmp(mem,original,4096));
    invoke(caller);
    CHECK(calls==45);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires MSVC x86 and WGL")
class EngineBridgeTests(unittest.TestCase):
    def test_bridge(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "bridge.exe"
            fixture = FIXTURE
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            compile_bridge(root, fixture, exe)
            subprocess.run([exe], cwd=root, check=True, timeout=45)
