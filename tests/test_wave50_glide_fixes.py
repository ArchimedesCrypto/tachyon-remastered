"""Wave 50-B runtime contracts in private x86 hosts. No game process."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_optionb_starbases_shipyard import HOST
from tests.test_presentation import compile_presentation
from tests.test_renderer import INCLUDE
from tests.test_shipyard_polish import UI
from tools.glide import briefings, portraits, registry, world_packs
from tools.studio import ocf_probe


class Catalog(unittest.TestCase):
    def test_rooms_and_stations(self):
        header = (INCLUDE / "engine_catalog.h").read_text()
        self.assertEqual(len(world_packs.HANGARS), 8)
        for name, pak in world_packs.HANGARS.items():
            scale = world_packs.dimensions(name)[0] / registry.room_spec(name)["retail"]["m_per_unit"]
            self.assertIn(f'{{"{pak}","Lab_{name}.pack",{scale:g}}}', header)
        for code in "E N G B F M DB DG".split():
            self.assertIn(f'{{"SBASE_{code}.OCF",true}}', header)
            self.assertRegex(header, rf'"SBASE_{code}\.OCF","\w+","Lab_\w+.pack"')
        self.assertEqual(len(world_packs.SUBSYSTEMS), 9)
        for pak, study in world_packs.SUBSYSTEMS.items():
            self.assertIn(f'{{"{pak}.PAK","Lab_cap_{study}.pack"}}', header)
        self.assertIn('"SAT2.PAK","sat2_spy_probe","Lab_sat2_spy_probe.pack"', header)

    def test_both_palette_modes(self):
        try:
            with ocf_probe.retail() as entries:
                pairs = list(portraits.remapped(entries))
        except FileNotFoundError:
            self.skipTest("Local archive unavailable")
        keys = (INCLUDE / "portrait_keys.h").read_text()
        matches = re.findall(r"0x([0-9a-f]{16})ULL, (\d+)}", keys)
        slots = {int(k, 16): int(s) for k, s in matches}
        self.assertEqual(len(slots), len(matches))
        self.assertEqual(len({slot for slot, _, _ in pairs}), 120)
        for slot, default, masked in pairs:
            self.assertEqual((slots[default], slots[masked]), (slot, slot))
        self.assertEqual(slots[0x1db09f4f1269db25], 2)


BRIDGE = HOST.split("    for (const auto& a:catalog::assemblies)")[0] + r"""
    logicalView=[] { return true; };
    glEnable(GL_SCISSOR_TEST);
    glScissor(10,20,2700,2000);
    put(0x5a67c0,38); put(0x5a67c4,10); put(0x5a67c8,295); put(0x5a67cc,160);
    put(0x5635c4,model); put(0x5878c0,model); put(0x5878b0,60<<16);
    *(float*)0x6b082c=166;
    *(float*)0x6b0830=85;
    auto job=[&](Word caller,Word window,const char* pak,Word arg=0) {
        strcpy_s((char*)model+0x70,32,pak);
        Registers r{};
        r.event=Alternate;
        r.stack[0]=0x46dff7; r.stack[1]=0x587880; r.stack[2]=arg;
        r.stack[15]=caller; r.stack[16]=0x583420; r.stack[17]=window;
        observe(r);
        return queue(0x587880);
    };
    for (Word ret:{0x4410cf,0x448c2f,0x473dfc,0x47f5b1,0x489d71})
        CHECK(!job(ret,0x552160,"ORION.PAK"));
    CHECK(!job(0x479091,0x55227c,"ORION.PAK"));
    CHECK(!job(0x479091,0x552160,"ORION.PAK",1));
    for (auto pak:{"BORANEWS","GAL_NEWS","AGTLOGO","FRGTRT","SAT2"})
        CHECK(!job(0x479091,0x552160,pak));
    CHECK(job(0x479091,0x552160,"ORION.PAK"));
    CHECK(!send(Queue,0,0x587884));
    put(0x5878c0,0); CHECK(!send(Queue,0,0x587880)); put(0x5878c0,model);
    CHECK(current.instance.pos[2]==60 && current.instance.cx==166 && current.instance.focal==320);
    CHECK(jobClip[0]==171 && jobClip[1]==1440 && !count);
    send(Flush);
    CHECK(!totals.jobs);
    send(JobReturn); send(JobReturn);
    CHECK(totals.jobs==1 && !count && !current.accepted);
    put(0x5a67c0,350); put(0x5a67c4,100); put(0x5a67c8,606); put(0x5a67cc,261);
    *(float*)0x6b082c=478; *(float*)0x6b0830=180;
    CHECK(job(0x479f4c,0x55227c,"SGPOD.PAK"));
    send(JobReturn);
    GLint box[4]; glGetIntegerv(GL_SCISSOR_BOX,box);
    CHECK(totals.jobs==2 && box[0]==10 && box[2]==2700 && glGetError()==GL_NO_ERROR);
    CHECK(!sectorLight().enabled);
    put(0x55ecac,32768); put(0x666b00,37);
    put(0x6691e8,210); put(0x6691ec,210); put(0x6691f0,180);
    auto light=sectorLight();
    CHECK(light.enabled && light.sun[2]==-1 && light.ambient==1 && light.rgb[0]==2.1f);
    Word child=Word(objects[1]),part=Word(parts[1]),d=child+0x18;
    put(child+0x70,0x412a30); put(child+0xd4,root); put(child+0xe0,part);
    put(root+0xe0,Word(parts)); put(child+0x8c,Word(def)); put(root+0x8c,Word(def));
    put(Word(def)+0x154,Word(ocf)); put(Word(ocf),2); put(Word(ocf)+4,Word(parts));
    put(part,model); put(part+0x44,1); put(d+0x40,model);
    put(d+0x28,65537); put(d+0x30,100<<16);
    strcpy_s((char*)model+0x70,32,"FRGTRT.PAK");
    auto childDraw=[&]() {
        send(Dispatch,0,0,child); send(Model,0x4107f6,d);
        return queue(d);
    };
    send(Scene); CHECK(!childDraw());
    put(part+0x34,0x22); CHECK(!childDraw());
    put(part+0x34,2); put(d,4); CHECK(!childDraw() && !count);
    CHECK(CopyFileA("LabShape.pack","Lab_cap_turret_single.pack",true));
    CHECK(childDraw() && childDraw() && count==1);
    CHECK(!memcmp(pending[0].mat,basis,sizeof basis) && pending[0].pos[0]*65536==65537);
    CHECK(!pending[0].asset.offset[0] && pending[0].asset.axes[4]==1);
    send(Scene);
    for(int k=0;k<6;++k) ((float*)0x62c100)[k]=-basis[k];
    CHECK(childDraw() && count==1 && pending[0].mat[1]==-1);
    send(Scene); send(Flush);
    CHECK(!count && glGetError()==GL_NO_ERROR);
    shutdown();
    return 0;
}
"""

SHADERS = r"""
    auto& gl=scene::api;
    assert(gl.load());
    auto tile=[] {
        glBegin(GL_QUADS);
        glVertex2f(0,0); glVertex2f(640,0); glVertex2f(640,480); glVertex2f(0,480);
        glEnd();
    };
    glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_SCISSOR_TEST);
    glViewport(0,0,128,128);
    auto program=gl.program(R"glsl(#version 120
varying vec3 eyeNormal,eyePosition;
varying vec2 uv;
void main(){gl_Position=ftransform();eyeNormal=gl_Normal;eyePosition=vec3(0,0,-1);uv=vec2(0);}
)glsl",shading::fragment);
    assert(program);
    gl.use(program);
    gl.setVector(gl.uniform(program,"attributes"),.12f,.62f,1);
    auto decode=[](float x){return powf((x/255+.055f)/1.055f,2.4f);};
    gl.setColor(gl.uniform(program,"tint"),decode(174),decode(179),decode(184),1);
    gl.setColor(gl.uniform(program,"sectorColor"),2.1f,2.1f,1.8f,1);
    auto sample=[&](bool sol,bool shadow){
        float len=sqrtf(.76f*.76f+.61f*.61f+.24f*.24f);
        gl.setColor(gl.uniform(program,"sectorSun"),-.76f/len,.61f/len,.24f/len,sol ? 1.f : 0.f);
        if (shadow) glNormal3f(.80f,.55f,.15f); else glNormal3f(-.76f,.61f,.24f);
        tile();
        unsigned char rgb[4];
        glReadPixels(64,64,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
        return int(rgb[1]);
    };
    const auto ship=sample(false,true),lit=sample(true,false),shade=sample(true,true);
    printf("Sol lit %d shadow %d, compatibility shadow %d\n",lit,shade,ship);
    assert(lit>=155 && lit<=159 && shade>=18 && shade<=22 && ship==sample(false,true));
    gl.use(0);gl.deleteProgram(program);
    for (int specialized=0;specialized<2;++specialized) {
        std::string fragment=yard::fragment;
        if (specialized) fragment.insert(fragment.find('\n')+1,"#define LAUNCH_ROLE 7\n");
        program=gl.program(R"glsl(#version 120
varying vec3 chart,ray,illum;
void main(){gl_Position=ftransform();ray=vec3(gl_Vertex.xy,1);
chart=vec3(gl_Vertex.xy/vec2(640,480),1);illum=vec3(.75);}
)glsl",fragment.c_str());
        assert(program);gl.use(program);
        if (!specialized) gl.setInt(gl.uniform(program,"role"),7);
        tile();
        std::vector<unsigned char> pixels(128*128*4);
        glReadPixels(0,0,128,128,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        int sum=0;
        for (size_t j=0;j<pixels.size();j+=4) sum+=pixels[j+2]-pixels[j];
        printf("Deck B-R %.2f\n",2.*sum/(128*128));
        assert(2*sum>=16*128*128);
        gl.use(0); gl.deleteProgram(program);
    }
    assert(glGetError()==GL_NO_ERROR);
"""

PANELS = r"""
    for (unsigned n:{7u,15u,23u}) {
        terminal_screens::reset();
        const auto& sheet=terminal_screens::sheets[n];
        for (int i=0;i<6;++i) {
            const unsigned width=i%3==2 ? 128 : 256;
            quad(256*(i%3),256*(i/3),width,i<3 ? 256 : 224,.67f,.4f+.1f*i);
            assert(submit({sheet.tags[i],0,width,256,11}));
        }
        assert(terminal_screens::textScreen());
        glyph();
        auto coords=[](float w,float h) {
            uv[0]={0,0,0,1,w,0,0,1,0,h,0,1};
            uv[1]={0,h,0,1,w,0,0,1,w,h,0,1};
        };
        for (auto& b:terminal_screens::controls) {
            unsigned w=b.width==13 ? 16 : 256,h=b.height==16 ? 16 : 32;
            int span=b.left==584 ? 56 : b.width;
            quad(b.left,b.top,span,b.height,.9f,150.f/255);
            coords(float(span)/w,float(b.height)/h);
            for (auto tag:b.tags[sheet.theme]) assert(submit({tag,0,w,h,11}));
            uv[0].as=.1f;
            assert(!submit({b.tags[sheet.theme][0],0,w,h,11}));
        }
        quad(350,100,256,161);
        coords(1,161.f/256);
        for (auto tag:{0xd5c55308aea623a0ULL,0xff45364a15796c71ULL,0x5b573b133e562c68ULL,
                       0x0cf628289d29331dULL,0x84f23743832db770ULL})
            assert(submit({tag,0,256,256,11}));
    }
    quad(492,20,128,128,1,128.f/255);
    uv[0]={0,0,0,1,1,0,0,1,0,1,0,1};
    uv[1]={0,1,0,1,1,0,0,1,1,1,0,1};
    const materials::Key face{0x1db09f4f1269db25ULL,0,128,128,11};
    auto speak=[&]{return comm_portraits::draw(face,v,2,colors,uv,true);};
    glClearColor(.1f,.1f,.1f,1); glClear(GL_COLOR_BUFFER_BIT);
    assert(speak() && comm_portraits::radio);
    // A flat source separates transmission noise from painted features.
    // The fixed-function fallback must add 128 to the destination exactly.
    auto radioProgram=comm_portraits::radio;
    {
        station::Draw saved;
        assert(comm_portraits::cache.bind(2,"LabPortraits.pack","PRT1"));
        std::vector<unsigned char> white(512*512*4,255);
        glTexSubImage2D(GL_TEXTURE_2D,0,0,0,512,512,GL_RGBA,GL_UNSIGNED_BYTE,white.data());
    }
    for (int fallback=0;fallback<2;++fallback) {
        if (fallback) comm_portraits::radio=0;
        glClear(GL_COLOR_BUFFER_BIT);
        assert(speak());
        unsigned char pixels[32*32];
        glReadPixels(2966,1766,32,32,GL_RED,GL_UNSIGNED_BYTE,pixels);
        int low=255,high=0;
        for (int p:pixels) { if (p<low) low=p; if (p>high) high=p; }
        if (fallback) assert(low>=152 && high<=155);
        else assert(low>=135 && high<=155 && high-low>4);
    }
    comm_portraits::radio=radioProgram;
    colors[1].ca=1; assert(!speak());
    const auto& counts=comm_portraits::counts;
    assert(counts.matched==4 && counts.shown==3 && counts.grain==2 && counts.fallback==2);
    for (int j=0;j<240;++j) comm_portraits::present();
    comm_portraits::release();
    contracts::release();
"""


@unittest.skipUnless(os.name == "nt", "x86 WGL")
class Live(unittest.TestCase):
    def test_job_and_children(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = FIXTURE.split("    shape::Model model")[0] + BRIDGE
            fixture = fixture.replace('#include "engine_bridge.cpp"', (INCLUDE / "engine_bridge.cpp").read_text())
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            fixture = fixture.replace("constexpr Word", "const Word")
            fixture = re.sub(r"0x(?:52|55|56|58|5a|62|66|6b)[0-9a-f]{4}\b",
                             lambda m: f"(unsigned(host)+{m[0]}-0x520000)", fixture)
            fixture = "alignas(16) static unsigned char host[0x1a0000];\n" + fixture
            exe = root / "bridge.exe"
            compile_bridge(root, fixture, exe)
            for name, pak in (("kite", "LabShape.pack"), ("training_mine", "Lab_training_mine.pack")):
                (root / pak).write_bytes(registry.pack_study(name))
            subprocess.run([exe], cwd=root, check=True, timeout=60)

    def test_panels_and_shaders(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture = ('#include <string>\n#include "shading.h"\n#include "yard_shader.h"\n'
                       '#include "comm_portraits.cpp"\n' + UI.split("    ui_icons::warm();")[0] +
                       PANELS + SHADERS + "    lettering::release();\n" + UI.split("    lettering::release();")[1])
            exe = compile_presentation(root, fixture)
            (root / "LabPortraits.pack").write_bytes(portraits.pack())
            (root / "LabBrief11.pack").write_bytes(dict(briefings.available())[11])
            subprocess.run([exe], cwd=root, check=True, timeout=90)
            log = (root / "OpenGLid.log").read_text()
            self.assertEqual(log.count("Portraits: matched=4 shown=3 fallback=2 grain=2"), 2)
