"""Build 19321 numeric scratch replay, using the production compatibility shaders."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_renderer import INCLUDE
from tools.glide import worlds


HOST = FIXTURE.split("    SetEnvironmentVariableA")[0] + r"""
    CHECK(strstr((const char*)glGetString(GL_RENDERER),"RTX 3090"));
    CHECK(api.load());
    verifiedWorld=claims().enabled=true;
    auto put=[](Word addr,int value) { *(int*)addr=value; };
    static BYTE skyRecord[512];
    put(0x5b9084,Word(skyRecord));
    put(0x564ae4,1); put(0x5b8f48,1);
    presentation::active.wide=true;
    CHECK(!cloudBackground());
    put(Word(skyRecord)+0xdc,1);
    for (auto pcx:{"fogdblu.pcx","fogblue.pcx","foglorng.pcx","fogltgrn.pcx",
                   "fogcyan.pcx","fogred.pcx","foggreen.pcx"}) {
        strcpy_s((char*)skyRecord+0x124,32,pcx);
        CHECK(cloudBackground());
    }
    presentation::active.wide=false;
    CHECK(cloudBackground());
    put(0x564ae4,0); CHECK(!cloudBackground()); put(0x564ae4,1);
    put(0x5b9084,0);
    put(0x55ecb4,-32768);
    put(0x55ed18,0x4b4d70);
    put(0x668f8c,12800);
    put(0x5b2c9c,128); put(0x5b2ca0,128); put(0x6691f4,128);
    *(float*)0x666aec=1.f/65536;
    *(float*)0x55f238=65536;
    *(float*)0x6b082c=320; *(float*)0x6b0830=240;
    put(0x6b0834,320); put(0x666ae4,65536); put(0x666ae8,2000<<16);
    for (int j=0;j<3;++j) {
        ((float*)0x666ac8)[2*j+1]=1;
        ((float*)0x62c100)[4*j]=1;
    }
    static BYTE obj[256],model[256];
    const Word d=Word(obj)+0x18;
    put(d+0x40,Word(model)); put(d+0x30,80<<16);
    strcpy_s((char*)model+0x70,32,"BOUY.PAK");
    static Resident mesh;
    setResolver([](const char*,Asset& a) {
        a={0,{1,0,0,0,1,0,0,0,1},{},&mesh};
        return true;
    });
    auto prepare=[&](Context kind) {
        current={};
        current.context=kind;
        current.descriptor=d;
        current.object=Word(obj);
        capture(d,0);
    };
    auto table=[&](bool storm) {
        int ambient=storm ? 17 : 37;
        int sky[]={128,storm ? 150 : 100,storm ? 200 : 132};
        int key[]={storm ? 255 : 210,storm ? 255 : 210,storm ? 255 : 180};
        put(0x666b00,ambient);
        put(0x55ed18,storm ? 0x4b4df0 : 0x4b4d70);
        for (int k=0;k<3;++k) {
            put(0x669200+4*k,sky[k]); put(0x6691e8+4*k,key[k]);
            for (int j=-256;j<=510;++j) {
                int value=(ambient*sky[k]+j*key[k])>>8;
                *(BYTE*)(0x610880+4*j+2-k)=BYTE((std::max)(4,(std::min)(252,value)));
            }
        }
    };
    table(false);
    prepare(MainWorld);
    Registers q{}; q.event=Queue; q.stack[5]=d;
    CHECK(current.ready && observe(q) && count==1);
    const auto sol=pending[0].sector;
    CHECK(sol.enabled && sol.scaleQ16==65536 && sol.sun[2]==1 && sol.table);
    put(0x6691e8,265);
    *(BYTE*)0x610483=1;
    CHECK(prepareLight(current) && current.instance.sector.directional[0]==265);
    CHECK(current.instance.sector.table==sol.table);
    put(0x5b9084,123);
    CHECK(!prepareLight(current));
    put(0x5b9084,0);
    put(0x55ed18,0x1234);
    CHECK(!prepareLight(current));
    table(true);
    CHECK(prepareLight(current));
    auto halley=current.instance.sector;
    CHECK(halley.table!=sol.table && halley.scaleQ16==12800 && !halley.fog.enabled);
    put(0x668f8c,62259);
    CHECK(prepareLight(current));
    auto flash=current.instance.sector;
    CHECK(flash.table==halley.table);
    put(0x668fc8,1); put(0x668fb8,125<<16); put(0x668fb4,1250<<16);
    put(0x60f874,1); put(0x60f864,40); put(0x60f868,96); put(0x60f86c,144);
    CHECK(prepareLight(current));
    auto fog=current.instance.sector;
    CHECK(fog.fog.enabled && fog.fog.nearEye==125 && fog.fog.farEye==1250);
    auto program=api.program(R"glsl(#version 120
varying vec3 eyePosition,eyeNormal;
varying vec2 uv;
uniform float depth;
void main() {
    gl_Position=gl_Vertex; eyePosition=vec3(0,0,-depth);
    eyeNormal=gl_Normal; uv=vec2(0);
}
)glsl",shading::fragment);
    CHECK(program);
    glViewport(0,0,8,8);
    glDisable(GL_DITHER);
    api.use(program);
    shading::SectorUniforms uniforms;
    uniforms.locate(program);
    api.setColor(api.uniform(program,"tint"),.5f,.5f,.5f,1);
    api.setVector(api.uniform(program,"attributes"),.15f,.62f,1);
    BYTE pixel[4];
    auto sample=[&](const SectorLight& s,bool shadow=false,float depth=80) {
        uniforms.apply(s);
        api.setFloat(api.uniform(program,"depth"),depth);
        glNormal3f(shadow ? 1.f : 0.f,0,shadow ? 0.f : 1.f);
        glRectf(-1,-1,1,1);
        glReadPixels(4,4,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        return .2126*pixel[0]+.7152*pixel[1]+.0722*pixel[2];
    };
    const double studio=sample({}),sun=sample(sol),dark=sample(halley),lit=sample(flash);
    double shade=sample(sol,true);
    printf("Sol %.2f shadow %.2f (%.3f), Halley %.2f (%.3f), flash %.2f (%.3f)\n",
        sun,shade,shade/sun,dark,dark/sun,lit,lit/sun);
    CHECK(dark>.25*sun && dark<.30*sun && lit>sun && shade>.11*sun && shade<.15*sun);
    CHECK(sample(halley,true)>0 && pixel[2]>pixel[1] && pixel[1]>pixel[0]);
    CHECK(sample(halley,false,1300)==dark);
    double farY=sample(fog,false,1300);
    CHECK(pixel[0]==20 && pixel[1]==48 && pixel[2]==72);
    CHECK(fabs(sample(fog,false,687.5f)-(farY+lit)*.5)<1);
    double previous=0;
    put(0x668fc8,0);
    for (int value:{0,67,128,192,255}) {
        put(0x5b2c9c,value);
        CHECK(prepareLight(current));
        double y=sample(current.instance.sector);
        CHECK(y>previous);
        previous=y;
    }
    put(0x6691f4,191); put(0x5b2ca0,255);
    CHECK(prepareLight(current) && sample(current.instance.sector)==lit);
    for (auto kind:{HangarRoom,Shipyard,SingleObject,TargetMfd,JobPreview}) {
        sample(fog);
        prepare(kind);
        CHECK(prepareLight(current) && !current.instance.sector.enabled && sample(current.instance.sector)==studio);
    }
    CHECK(sample(pending[0].sector)==sun);
    count=0;
    onSwap();
    CHECK(!flightLight().enabled);
    api.use(0); api.deleteProgram(program);
    api.activeTexture(GL_TEXTURE0);
    program=api.program(atmosphere::vaultVertex,atmosphere::vaultFragment);
    CHECK(program);
    api.use(program);
    api.setFloat(api.uniform(program,"repeats"),1);
    api.setFloat(api.uniform(program,"blackPoint"),10.155f/255);
    std::vector<BYTE> field(2048*2048*3);
    FILE* input=fopen("sky.rgb","rb");
    CHECK(input && fread(field.data(),1,field.size(),input)==field.size());
    fclose(input);
    glViewport(0,0,2048,2048);
    glBindTexture(GL_TEXTURE_2D,0);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_NEAREST);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGB8,2048,2048,0,GL_RGB,GL_UNSIGNED_BYTE,field.data());
    glColor3f(1,1,1);
    glBegin(GL_QUADS);
    glTexCoord2f(0,0); glVertex2f(-1,-1);
    glTexCoord2f(1,0); glVertex2f(1,-1);
    glTexCoord2f(1,1); glVertex2f(1,1);
    glTexCoord2f(0,1); glVertex2f(-1,1);
    glEnd();
    glReadPixels(0,0,2048,2048,GL_RGB,GL_UNSIGNED_BYTE,field.data());
    FILE* output=fopen("result.rgb","wb");
    CHECK(output && fwrite(field.data(),1,field.size(),output)==field.size());
    fclose(output);
    api.use(0); api.deleteProgram(program);
    shutdown();
    CHECK(glGetError()==GL_NO_ERROR);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "x86 WGL")
class SectorParity(unittest.TestCase):
    def test_wide_fog(self):
        from tests.test_presentation import compile_presentation

        # Link the actual depth guard with the presentation host's driver stubs.
        guard = (INCLUDE / "engine_bridge.cpp").read_text().split("CloudDepth::CloudDepth", 1)[1]
        fixture = ("namespace engine_bridge { struct { unsigned cloudBatches; } totals;\n"
                   "CloudDepth::CloudDepth" + guard.split("void onFlush()", 1)[0] + "}\n") + r"""
static void inspectSwap(HDC) {}
int main() {
    using namespace presentation;
    desktopWidth=3840; desktopHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    HWND child{}; HGLRC rc{}; HDC dc{};
    assert(tryContext(nullptr,3840,child,dc,rc));
    assert(strstr((const char*)glGetString(GL_RENDERER),"RTX 3090"));
    OpenGL.Texture=true; OpenGL.ZNear=-1; OpenGL.ZFar=1;
    TVertexStruct v[]={{0,0,1,1,639,0,1,1,320,240,1,1},
                       {639,0,1,1,639,479,1,1,320,240,1,1},
                       {639,479,1,1,0,479,1,1,320,240,1,1},
                       {0,479,1,1,0,0,1,1,320,240,1,1}};
    materials::Key key{0xae08e44f2717326eULL,0,256,256,11};
    engine_bridge::twilightView()=true;
    assert(!fogSheet(key,v,4,0x5b0100));
    engine_bridge::mfdScope()=true;
    assert(!fogSheet(key,v,4,0));
    engine_bridge::mfdScope()=false;
    remastered()=false;
    assert(!fogSheet(key,v,4,0));
    remastered()=true;
    TVertexStruct quad[]={{0,0,1,1,639,0,1,1,0,479,1,1},{639,0,1,1,639,479,1,1,0,479,1,1}};
    assert(fogSheet(key,quad,2,0) && !fogSheet({},quad,2,0));
    glDisable(GL_DITHER);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MAG_FILTER,GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_WRAP_T,GL_CLAMP_TO_EDGE);
    BYTE fog[]={0,0,32,255,0,0,128,255};
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,1,2,0,GL_RGBA,GL_UNSIGNED_BYTE,fog);
    for (int h:{2160,1215}) {
        active.height=h;
        const auto box=active.safe();
        int w=active.wideWidth();
        flight=true;
        glDisable(GL_SCISSOR_TEST);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        glEnable(GL_SCISSOR_TEST);
        glScissor(0,h/2,w,1);
        glClearColor(1,0,0,1); glClearDepth(.5);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        glClearDepth(1); glClearColor(0,0,0,0);
        glViewport(box.x,0,box.width,h);
        glScissor(box.x,0,box.width,h);
        glEnable(GL_TEXTURE_2D);
        bool sky=false,sheet=false;
        bool spatial=worldBatch(key,v,4,true,false,sky,nullptr,0,&sheet);
        assert(sky && sheet && !spatial);
        {
            WorldView view(sky,spatial,true);
            engine_bridge::CloudDepth depth(sheet);
            auto point=[](float x,float y) { glTexCoord2f(x/639,y/479); glVertex3f(x,y,1); };
            glBegin(GL_TRIANGLES);
            for (auto& t:v) { point(t.ax,t.ay); point(t.bx,t.by); point(t.cx,t.cy); }
            glEnd();
        }
        GLint state[4];
        glGetIntegerv(GL_VIEWPORT,state); assert(state[0]==box.x && state[2]==box.width);
        glGetIntegerv(GL_SCISSOR_BOX,state); assert(state[0]==box.x && state[2]==box.width);
        std::vector<unsigned> pixels(w*h);
        glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        for (int y=0;y<h;++y) {
            const auto* row=pixels.data()+y*w;
            if (y==h/2) assert((row[0]&0xffffff)==255);
            else assert(((row[0]>>16)&255)>=32);
            for (int x=1;x<w;++x) assert(row[x]==row[0]);
        }
        assert(pixels[0]!=pixels[(h-1)*w] && glGetError()==GL_NO_ERROR);
        printf("Fog %dx%d boundaries %d/%d: zero mismatches, foreground preserved\n",w,h,box.x,w-box.x);
    }
    target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc); presentation::close();
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run([compile_presentation(root, fixture)], cwd=root, check=True, timeout=90)

    def test_sector_and_cobalt(self):
        from PIL import Image
        import numpy as np

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "sector.exe"
            source = HOST.replace('#include "engine_bridge.cpp"', (INCLUDE / "engine_bridge.cpp").read_text())
            source = re.sub(r"0x(?:52|55|56|58|5a|5b|60|61|62|66|6b)[0-9a-f]{4}\b",
                            lambda m: f"(unsigned(host)+{m[0]}-0x520000)", source.replace("constexpr Word", "const Word"))
            compile_bridge(root, '#include "atmosphere.h"\nalignas(16) static unsigned char host[0x1a0000];\n' + source, exe)
            image = Image.open(worlds.ROOT / "cobalt.png").convert("RGB")
            (root / "sky.rgb").write_bytes(image.tobytes())
            subprocess.run([exe], cwd=root, check=True, timeout=60)
            rgb = np.fromfile(root / "result.rgb", np.uint8).reshape(2048, 2048, 3)
            weights = [.2126, .7152, .0722]
            before = (np.asarray(image)[128:-128, 128:-128] @ weights) / 2
            after = rgb[128:-128, 128:-128] @ weights
            print("Cobalt median %.3f -> %.3f, p95 %.3f -> %.3f" % (
                np.median(before), np.median(after), np.percentile(before, 95), np.percentile(after, 95)))
            self.assertLess(abs(np.median(after)-.289), .5)
            self.assertLess(abs(np.percentile(before, 95)-np.percentile(after, 95)), 1)

    def test_vault_driver_tint_and_bypass(self):
        from tests.test_presentation import compile_presentation

        fixture = r"""
RenderStruct OGLRender{};
#undef near
#include "worlds.cpp"
static void inspectSwap(HDC) {}
int main() {
    using namespace presentation;
    desktopWidth=3840; desktopHeight=2160;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    HWND child{}; HGLRC rc{}; HDC dc{};
    assert(tryContext(nullptr,3840,child,dc,rc));
    assert(scene::api.load());
    glViewport(0,0,256,256);
    glClear(GL_DEPTH_BUFFER_BIT);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    TVertexStruct v[]={{1,1,0,1,639,1,0,1,1,479,0,1},
                       {1,479,0,1,639,1,0,1,639,479,0,1}};
    TTextureStruct uv[]={{.1f,.1f,0,1,.6f,.1f,0,1,.1f,.6f,0,1},
                         {.1f,.6f,0,1,.6f,.1f,0,1,.6f,.6f,0,1}};
    auto draw=[&](float tint) {
        TColorStruct row{tint,tint,tint,1,tint,tint,tint,1,tint,tint,tint,1};
        TColorStruct colors[]={row,row};
        return worlds::draw({0x8fad4fb62ad6388bULL,0x854a299a,128,128,5},v,uv,2,colors);
    };
    auto energy=[&](float tint) {
        glClear(GL_COLOR_BUFFER_BIT);
        assert(draw(tint));
        std::vector<BYTE> rgb(256*256*3);
        glReadPixels(0,0,256,256,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
        unsigned total=0;
        for (auto b:rgb) total+=b;
        return total;
    };
    SetEnvironmentVariableA("TACHYON_SKY",nullptr);
    auto white=energy(1),half=energy(.5f);
    assert(white && half>.46*white && half<.54*white);
    SetEnvironmentVariableA("TACHYON_SKY","0");
    assert(!draw(1));
    SetEnvironmentVariableA("TACHYON_SKY",nullptr);
    remastered()=false;
    assert(!draw(1) && glGetError()==GL_NO_ERROR);
    worlds::release(); scene::release(); target.release();
    assert(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    ReleaseDC(child,dc); presentation::close();
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = compile_presentation(root, fixture)
            (root / "LabWorld12.pack").write_bytes(worlds.pack(12, worlds.ROOT / "cobalt.png"))
            subprocess.run([exe], cwd=root, check=True, timeout=90)
