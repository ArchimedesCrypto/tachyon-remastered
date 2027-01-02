"""4K hardware replay for the Wave 55 flight paths. No game process or files written."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tests.test_widescreen_subscreens import INCLUDES
from tools.glide import combat_vfx_keys as kit, sources


@unittest.skipUnless(os.name == "nt", "x86 WGL")
class FlightRuntime(unittest.TestCase):
    def test_portal_selectors(self):
        from tools.studio import flight_vfx
        from tools.studio.ocf_probe import retail

        with retail() as entries:
            self.assertEqual(flight_vfx.effect_header(entries), (kit.HERE/"effect_keys.h").read_text())

    def test_gl(self):
        from tools.probe import compiler_environment
        from tools.studio.ocf_probe import retail
        from tests.test_fleet_runtime import archive_path
        from tests.test_format5_gamma_and_effects import palette

        checks = []
        with retail() as entries:
            planes = list(kit.planes(entries["EXPLODE.PAK"]))
            uploads = bytearray()
            for color, alpha in zip(planes[::2], planes[1::2]):
                pair = bytearray(8192)
                pair[::2], pair[1::2] = color[3], alpha[3]
                uploads.extend(pair)
            for stem, count in (("BIGSHOCK", 16), ("SHOCKWAV", 8), ("BLSTSPHR", 8),
                                ("SHIELD2", 60), ("SHIELD3", 60), ("SHIELD4", 92),
                                ("SHIELD6", 60), ("SHIELD7", 60)):
                pal = palette(entries[kit.palette_name(stem)+".PAL"], 128, 256)
                for name, w, h, data, _ in kit.planes(entries[stem+".PAK"]):
                    tag = kit.fnv(data.replace(b"\xff", b"\xfe") if stem.startswith("SHIELD") else data)
                    n = 120 if name.startswith("BLAST") else count
                    checks.append(f"render({{0x{tag:x}ULL,0x{pal:x},{w},{h},5}},{n});")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sources.prepare(root, False)
            setup = (Path(__file__).parent/"renderer/presentation.cpp").read_text().split("static void inspectSwap(HDC dc) {")[0]
            setup = re.sub(r"namespace bolts .*", '#include "bolts.cpp"', setup)
            includes = '#include "aperture.cpp"\n' + INCLUDES
            guard = (kit.HERE/"engine_bridge.cpp").read_text().split("CloudDepth::CloudDepth")[1].split("void onFlush()")[0]
            guard = "namespace engine_bridge { struct { unsigned cloudBatches; } totals;\nCloudDepth::CloudDepth"+guard+"}\n"
            ship = (kit.HERE/"engine_render.h").read_text().split("constexpr char vertex[]=")[1].split(')glsl";')[0]
            band = re.search(r"glDepthRange\(31.*?;", (kit.HERE/"worlds.cpp").read_text())[0]
            fixture = BODY.replace("// cases", "\n".join(checks)).replace("SHIP_VERTEX", ship+')glsl"').replace("DEPTH_BAND", band)
            (root/"flight.cpp").write_text(setup+includes+guard+fixture)
            env = compiler_environment()
            subprocess.run([shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/std:c++14",
                            "/DWIN32", "/D_WINDOWS", "/DCPPDLL", "/I"+str(kit.HERE), "/I"+str(root),
                            "/I"+str(root/"platform/windows"), "flight.cpp"], cwd=root, env=env, check=True, timeout=420)
            subprocess.run([root/"flight.exe", archive_path()], input=uploads, cwd=root, check=True, timeout=300)


BODY = r"""
#include <io.h>
#include <fcntl.h>
static void inspectSwap(HDC) {}
static TVertexStruct v[500];
static TColorStruct c[500];
static TTextureStruct t[500];
struct Energy { int r,g,b; };
static Energy render(materials::Key k,int n,bool fallback=false) {
    fprintf(stderr,"render %016llx n=%d\n",k.tag,n);
    const float q=.02f;
    for(int i=0;i<n;++i) {
        float a=6.2831853f*i/n,b=6.2831853f*(i+1)/n;
        float x=cosf(a),y=sinf(a),u=cosf(b),w=sinf(b);
        v[i]={320,240,q,1,320+90*x,240+90*y,q,1,320+90*u,240+90*w,q,1};
        t[i]={.5f,.5f,0,1,.5f+.5f*x,.5f+.5f*y,0,1,.5f+.5f*u,.5f+.5f*w,0,1};
        c[i]={1,1,1,1,1,1,1,1,1,1,1,1};
    }
    if(n==2) {
        v[0]={230,150,q,1,410,150,q,1,230,330,q,1};
        v[1]={230,330,q,1,410,150,q,1,410,330,q,1};
        t[0]={0,0,0,1,1,0,0,1,0,1,0,1};
        t[1]={0,1,0,1,1,0,0,1,1,1,0,1};
    }
    glClear(GL_COLOR_BUFFER_BIT);
    if(fallback || !aperture::draw(k,v,c,t,n)) {
        assert(driver_effects::begin(k,v,c,t,n));
        aperture::triangles(v,c,t,n);
        driver_effects::end();
    }
    static BYTE pixels[810][810][4];
    glReadPixels(1515,675,810,810,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    Energy result{};
    for(auto& row:pixels) for(auto& p:row) {
        result.r+=p[0]; result.g+=p[1]; result.b+=p[2];
    }
    assert(glGetError()==GL_NO_ERROR && result.r+result.g+result.b>10000);
    if(k.palette==0x5e1ef338) assert(result.b>result.g && result.g>result.r);
    return result;
}

static void depths() {
    auto& api=scene::api;
    GLuint ship=api.program(SHIP_VERTEX,"#version 120\nvoid main(){gl_FragColor=vec4(1,0,0,1);}");
    assert(ship);
    PFNGLGETATTRIBLOCATIONPROC attr;
    assert(scene::entry(attr,"glGetAttribLocation"));
    GLint pos=attr(ship,"position");
    PFNGLVERTEXATTRIB3FPROC point;
    assert(scene::entry(point,"glVertexAttrib3f"));
    auto hull=[&](float d) {
        api.use(ship);
        api.setVector(api.uniform(ship,"lens"),320,240,640);
        glBegin(GL_TRIANGLES);
        point(pos,-d*.1f,-d*.1f,d); point(pos,d*.1f,-d*.1f,d); point(pos,0,d*.1f,d);
        glEnd();
        api.use(0);
    };
    auto sheet=[](float d) {
        glBegin(GL_TRIANGLES);
        glVertex3f(270,190,1/d); glVertex3f(370,190,1/d); glVertex3f(320,290,1/d);
        glEnd();
    };
    auto body=[&](float d) {
        glPushAttrib(GL_ALL_ATTRIB_BITS);
        engine_bridge::CloudDepth fallbackDepth(d>10000,true);
        if(d<=10000) DEPTH_BAND
        glColor3f(0,d<10000 ? 1.f : 0.f,1);
        sheet(d);
        glPopAttrib();
    };
    glDisable(GL_BLEND);
    glDepthMask(GL_TRUE);
    BYTE p[4];
    for(int width:{2880,3840}) for(float d:{200.f,18750.f,32768.f}) for(bool first:{false,true}) {
        glViewport((3840-width)/2,0,width,2160);
        presentation::active.wide=width==3840;
        for(float b:{8505.f,15467.f}) {
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            if(first) hull(d);
            body(b);
            if(!first) hull(d);
            glReadPixels(1920,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
            assert(p[0]==255 && !p[2]);
            engine_bridge::lateFog()=true;
            TVertexStruct fan{0,0,1,1,639,0,1,1,320,240,1,1};
            TVertexStruct split{0,0,1,1,639,0,1,1,0,479,1,1};
            OpenGL.Texture=true;
            assert(presentation::fogSheet({},&fan,1,0));
            assert(presentation::fogSheet({},&split,1,0));
            engine_bridge::mfdScope()=true;
            assert(!presentation::fogSheet({},&split,1,0));
            engine_bridge::mfdScope()=false;
            assert(!presentation::fogSheet({},v,1,0x5b0100));
            glDepthFunc(GL_ALWAYS);
            {
                engine_bridge::CloudDepth guard(true);
                glColor3f(0,0,1); sheet(1);
            }
            glDepthFunc(GL_LEQUAL);
            engine_bridge::lateFog()=false;
            glReadPixels(1920,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
            assert(p[0]==255 && !p[2] && glGetError()==GL_NO_ERROR);
        }
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        body(first ? 8505.f : 15467.f); body(first ? 15467.f : 8505.f);
        glReadPixels(1920,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
        assert(p[1]==255 && p[2]==255);
    }
    api.deleteProgram(ship);
}

static void reflections() {
    auto& api=scene::api;
    GLuint program=api.program(R"glsl(#version 120
varying vec3 eyePosition,eyeNormal;
varying vec2 uv;
void main() {
    gl_Position=gl_Vertex; eyePosition=vec3(0,0,-100);
    eyeNormal=vec3(1,0,0); uv=vec2(0);
}
)glsl",shading::fragment);
    assert(program);
    glDisable(GL_DEPTH_TEST);
    api.use(program);
    shading::SectorUniforms uniforms;
    uniforms.locate(program);
    api.setColor(api.uniform(program,"tint"),.8f,.8f,.8f,1);
    api.setVector(api.uniform(program,"attributes"),1,.12f,1);
    engine_bridge::SectorLight s{};
    s.enabled=true; s.scaleQ16=65536; s.gain=1; s.sun[2]=-1;
    glGenTextures(1,&s.table);
    for(int sector:{0,1,2}) {
        BYTE lut[1024][4]={};
        for(int j=257;j<1024;++j) if(sector) {
            lut[j][sector==1 ? 2 : 0]=143;
            lut[j][1]=54;
        }
        api.activeTexture(GL_TEXTURE0+3);
        glBindTexture(GL_TEXTURE_2D,s.table);
        glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
        glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,1024,1,0,GL_RGBA,GL_UNSIGNED_BYTE,lut);
        for(auto name:{"bora_carrier","heavy_freighter","station"}) {
            uniforms.apply(s,shading::eligibleHull(name));
            glRectf(-1,-1,1,1);
            BYTE p[4];
            glReadPixels(1920,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,p);
            if(!sector || !strcmp(name,"station")) assert(!p[0] && !p[1] && !p[2]);
            else assert(p[sector==1 ? 2 : 0]>p[1] && p[1]>0 && p[0]<=9 && p[2]<=9);
        }
    }
    api.use(0); api.deleteProgram(program); glDeleteTextures(1,&s.table);
}

int main(int argc,char** argv) {
    static_assert(sizeof(void*)==4,"x86");
    _set_error_mode(_OUT_TO_STDERR);
    desktopWidth=3840; desktopHeight=2160;
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(argc==2 && presentation::tryContext(nullptr,3840,child,dc,rc));
    printf("%s\n",glGetString(GL_RENDERER));
    assert(strstr((const char*)glGetString(GL_RENDERER),"RTX 3090"));
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.Blend=true; OpenGL.SrcBlend=GL_SRC_ALPHA; OpenGL.DstBlend=GL_ONE;
    glViewport(480,0,2880,2160);
    glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL);
    glClear(GL_DEPTH_BUFFER_BIT); glDepthMask(GL_FALSE);
    glMatrixMode(GL_PROJECTION); glOrtho(0,640,480,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
    presentation::remastered()=true;
    for(auto s:gate_effects::signatures) if(s.count) {
        materials::Key k{s.tag,s.palette,s.width,s.height,5};
        auto fx=aperture::identify(k,2,true);
        assert(fx.pass && fx.mega==bool(s.mega));
        driver_effects::Binding g{};
        assert(driver_effects::automatic(k,g) && g.mega==fx.mega);
        if(s.ordinal) continue;
        auto a=render(k,2),b=render(k,2,true);
        assert(a.r==b.r && a.g==b.g && a.b==b.b);
        assert(s.mega ? a.r>a.g && a.b>a.g : a.g>a.r && a.b>a.g);
    }
    render({aperture::outer[0],0x9c3414d7,32,32,5},2);
    render({aperture::inner[0],0x9c3414d7,32,32,5},2);
    render({aperture::wall2[0],0xf13837bb,64,64,5},2);
    render({aperture::zap2[0],0xf13837bb,32,64,5},2);
    volatile unsigned slider=67;
    gamma_alias::slider()=&slider;
    gamma_alias::load(67,argv[1],false);
    _setmode(_fileno(stdin),_O_BINARY);
    for(unsigned i=0;i<8;++i) {
        BYTE data[8192];
        assert(fread(data,1,sizeof data,stdin)==sizeof data);
        materials::upload(i+1,64,64,14,0xc55a2b40,data,sizeof data);
        materials::select(i+1);
        assert(materials::selectedPalette().canonical==0x4921afa9);
        auto key=driver_effects::combatKey(materials::current);
        assert(key && fabs(key->u-i/7.f)<1e-5);
    }
    for(auto pair:combat_vfx::ap88) {
        assert(!driver_effects::combatKey({pair.tag,0x4921afa9,64,64,5}));
        assert(!driver_effects::combatKey({pair.tag,1,64,64,14}));
        render({pair.tag,0x4921afa9,64,64,14},2);
    }
    render({0x95cfa067ed4d7559ULL,0xb76be45c,64,64,5},155);
    render({0x42219666d41a10aeULL,0x61883832,16,16,5},155);
    render({0x1b42a17c3442e0c4ULL,0x6c7bec51,16,16,5},2);
    render({0x652d070507b8d578ULL,0x61883832,16,16,5},2);
    render({0x4d7a28b1cbbd6ea7ULL,1,16,16,5},2);
    // cases
    render({0x19ed3aa9f15cb5f6ULL,1,64,64,5},2);
    BYTE line[405][4];
    glReadPixels(1920,1080,405,1,GL_RGBA,GL_UNSIGNED_BYTE,line);
    assert(line[0][0]>=230 && line[60][0]<55 && line[384][0]>=32);
    printf("Far buoy red: center %u, r=.15 %u, ring %u/%.1f\n",
           line[0][0],line[60][0],line[384][0],.14*255);
    depths();
    reflections();
    assert(glGetError()==GL_NO_ERROR);
    puts("4K gate, tunnels, combat, buoy, depth and sector LUT: GL_NO_ERROR");
}
"""
