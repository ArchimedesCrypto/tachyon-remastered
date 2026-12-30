"""Read-only P8 metadata reconciliation and x86 production shader readback."""
from io import BytesIO
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.test_fleet_runtime import archive_path
from tests.test_renderer import HERE, compile_fixture
from tools.glide import sources
from tests.test_widescreen_subscreens import INCLUDES
from tools.glide import combat_vfx_keys as vfx, engine_catalog, world_packs
from tools.studio.ocf_probe import retail


BODIES = ("JUPITERH IO CALLISTO GANYMEDE EUROPA VENUS LUNA EARTH PURP2 PURP1 PURP4 "
          "SPACE05 BLUGLD5 BLUGLD1 BLUGLD6 BLUGLD9 BLUGLD2").split()
LEVELS = (67, 128, 0, 255)


def palette(entry, level, gain):
    delta = level // 2 - 64
    colors = entry.read(entry.size - 768, 768)
    result = 0
    for i in range(0, 768, 3):
        word = 255
        for c in colors[i:i+3]:
            v = c * gain // 256
            d = (round((255*v)**.5) - v) * abs(delta) // 128
            word = word * 256 + max(0, v + (d if delta >= 0 else -d))
        result = (((result << 5) | (result >> 27)) + word) & 0xffffffff
    return result


def cases(entries):
    orbit = (world_packs.HERE / "orbit.h").read_text()
    yard = (world_packs.HERE / "yard.h").read_text().split("set_8d1717b3[]={")[1].split("};")[0]
    for stem in BODIES + "AGTHANG HUBHANG AGTBAY IHUBBAY GATE_WAY GATE_FLR WRPTUBE WRPTUBE2 WRPSTAR MOVEROID STARGATE".split():
        pal = entries[stem + ".PAL"]
        gain = 200 if stem.endswith("HANG") else 256
        hashes = [palette(pal, b, gain) for b in LEVELS]
        if stem == "AGTHANG":
            assert hashes[:2] == [0x8c82832e, 0x8d1717b3]
        if stem == "AGTBAY":
            assert hashes[:2] == [0xadfa4014, 0x1ca01373]
        values = ",".join(hex(h) for h in hashes)
        yield f"check({{{values}}});"
        if stem in BODIES:
            tag, size, kind = re.search(rf"0x(\w+)ULL,0x{hashes[1]:08x},(\d+),(\w+)", orbit).groups()
            assert (int(tag, 16), int(size), int(size)) in {
                key for _, key in world_packs.textures(entries[stem+".PAK"], pal)}
            yield f"assert(orbit::identify({{0x{tag}ULL,p,{size},{size},5}})==orbit::{kind}); ++bodies;"
        elif stem == "AGTHANG":
            for _, w, h, data, _ in vfx.planes(entries[stem+".PAK"]):
                tag = vfx.fnv(data)
                if f"0x{tag:016x}ULL" in yard:
                    yield f"assert(yard::identify({{0x{tag:x}ULL,p,{w},{h},5}},2)!=yard::None); ++tiles;"
        elif stem in ("WRPTUBE", "WRPTUBE2", "WRPSTAR", "GATE_WAY", "GATE_FLR"):
            for name, w, h, data, _ in vfx.planes(entries[stem+".PAK"]):
                role = next(role for prefix, role in (
                    ("WRPTB", "Wake"), ("WLIN", "Tunnel"), ("WRPT2", "Tunnel"), ("WZAP", "Wake"),
                    ("SPECSTR", "Mote"), ("MISTY", "Veil"), ("GFLARE", "Beacon"), ("FLARE", "Glint")
                ) if name.startswith(prefix))
                phase = -1
                if stem == "WRPTUBE2":
                    phase = (int(name[-2:]) - (w == 32)) / (16 if w == 64 else 8)
                yield f"effect({{0x{vfx.fnv(data):x}ULL,p,{w},{h},5}},aperture::{role},{phase});"


class Recognition(unittest.TestCase):
    def test_catalog(self):
        header = engine_catalog.HEADER.read_text()
        self.assertNotIn("MOVEROID.PAK", header)
        self.assertIn("MOVEROID.PAK", world_packs.PASSTHROUGH)
        self.assertIn("SINGLE_FLYABLE_COUNT = 11;", header)
        for pak, hull in [("GALSHUTT.PAK", "shuttle_medium"), ("BORASHUT.PAK", "shuttle_medium"),
                          ("SUSANB.PAK", "warhammer")]:
            self.assertRegex(header, rf'"{pak}","{hull}","[^"]+",SingleWorld,16,')
        carriers = [s.split(',"Lab_')[1] for s in header.splitlines() if '{"GALCARRI.OCF",' in s]
        self.assertEqual(len(carriers), 2)
        self.assertTrue(carriers[0].startswith('galspan_carrier.pack"'))
        self.assertEqual(*carriers)

    @unittest.skipUnless(archive_path(), "requires retail archive")
    def test_explosion_plane_collisions(self):
        from PIL import Image

        header = (world_packs.HERE / "aperture.h").read_text()
        embers = header.split("embers[] = {")[1].split("};")[0]
        tags = {int(tag, 16): 32 for tag in re.findall(r"0x([0-9a-f]+)ULL", embers)}
        for tag, size in re.findall(r"{0x([0-9a-f]+)ULL,0x[0-9a-f]+,(128|64),", header):
            tags[int(tag, 16)] = int(size)
        self.assertEqual(len(tags), 89)

        def planes(entry):
            if entry.name.upper().endswith(".PAK"):
                yield from vfx.planes(entry)
            elif entry.name.upper().endswith((".PCX", ".PAL", ".BMP", ".PSD")):
                if entry.read(0, 8) == b"PACK Res":  # SPACE.PCX is a resource marker
                    return
                with Image.open(BytesIO(entry.read(0, entry.size))) as image:
                    if image.width == image.height and image.width in (32, 64, 128):
                        yield entry.name, *image.size, image.tobytes(), None

        matches = []
        with retail() as entries:
            self.assertEqual(len(entries), 8134)
            for filename, entry in entries.items():
                for name, w, h, data, _ in planes(entry):
                    if w == h and w in (32, 64, 128):
                        tag = vfx.fnv(data)
                        if tags.get(tag) == w:
                            matches.append((filename, name, tag))
        # Runtime tags need not occur verbatim in the source archive.
        self.assertEqual(matches, [("FIRE.PAK", "FIRE01", 0x95cfa067ed4d7559)])

    @unittest.skipUnless(os.name == "nt" and archive_path(), "requires retail archive and x86 WGL")
    def test_upload_and_render(self):
        with retail() as entries:
            checks = "\n".join(cases(entries))
        with tempfile.TemporaryDirectory() as work, patch.dict(os.environ, {"_CL_": "/std:c++14"}):
            root = Path(work)
            sources.prepare(root, False)
            setup = (HERE / "renderer/presentation.cpp").read_text().split("static void inspectSwap(HDC dc) {")[0]
            setup = setup.replace("bool plates::enabled() { return true; }", '#include "plates.cpp"')
            setup = re.sub(r"namespace bolts .*", '#include "bolts.cpp"', setup)
            includes = re.sub(r"namespace plates .*", '#include "aperture.cpp"', INCLUDES)
            fixture = root / "exercise.cpp"
            fixture.write_text(setup + includes + BODY.replace("// checks", checks))
            exe = root / "exercise.exe"
            flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{root}" /I"{root}/platform/windows"'
            with patch.dict(os.environ, {"CL": flags}):
                compile_fixture(fixture, exe)
            (root / "LabArt.enabled").touch()
            subprocess.run([exe, archive_path()], cwd=root, check=True, timeout=180)


BODY = r"""
#include "yard.h"
#include "aurora.h"
#include "impacts.h"
#include <array>
#include <string>
static void inspectSwap(HDC) {}
static int layers,alternate;
static DWORD tick=1000;
static int motes;
static void toggleQ() {
    presentation::input(false,false,true,false,tick,true,true);
    presentation::input(false,false,true,false,tick+1,false,false);
    tick+=250;
}

static void exercise(materials::Key k,aperture::Pass pass,bool wrapped=false) {
    using namespace aperture;
    const bool corridor=pass==Tunnel || pass==Wake;
    const int cols=wrapped ? 23 : corridor ? 19 : 1;
    const int rows=wrapped ? 12 : corridor ? 2 : 1;
    const int n=2*cols*rows+(wrapped ? rows : 0); // 552 -> 564, or 76 for WRPTUBE
    std::vector<TVertexStruct> v;
    std::vector<TTextureStruct> uv;
    TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1};
    std::vector<TColorStruct> c(n,white);
    for (int j=0;j<rows;++j) for (int i=0;i<cols;++i) {
        const float x=288+64.f*i/cols,y=208+64.f*j/rows;
        const float r=x+64.f/cols,b=y+64.f/rows;
        const float u=(wrapped ? 3.f : 1.f)/cols,t=(wrapped ? 2.f : 1.f)/rows;
        const float s=i*u,a=j*t-(wrapped ? 1.f : 0.f);
        if (wrapped && i==cols-1) {
            // Clip the last column halfway across each pair. The first
            // triangle becomes a quad and the second remains a triangle.
            const float m=(x+r)*.5f,h=(y+b)*.5f,q=s+u*.5f,z=a+t*.5f;
            v.push_back({x,y,.25f,1,m,y,.25f,1,m,h,.25f,1});
            v.push_back({x,y,.25f,1,m,h,.25f,1,x,b,.25f,1});
            v.push_back({x,b,.25f,1,m,h,.25f,1,m,b,.25f,1});
            uv.push_back({s,a,0,1,q,a,0,1,q,z,0,1});
            uv.push_back({s,a,0,1,q,z,0,1,s,a+t,0,1});
            uv.push_back({s,a+t,0,1,q,z,0,1,q,a+t,0,1});
            continue;
        }
        v.push_back({x,y,.25f,1,r,y,.25f,1,x,b,.25f,1});
        v.push_back({x,b,.25f,1,r,y,.25f,1,r,b,.25f,1});
        uv.push_back({s,a,0,1,s+u,a,0,1,s,a+t,0,1});
        uv.push_back({s,a+t,0,1,s+u,a,0,1,s+u,a+t,0,1});
    }
    assert(v.size()==n && uv.size()==n && !airframe::available() && plates::enabled());
    assert(identify(k,n,true,false,PaletteSource::Live).pass==pass);
    if (wrapped) {
        assert(light::survey(k) && identify(k,1024,true).pass==pass);
        assert(!identify(k,1025,true).pass);
    }
    auto direct=[&]() { return draw(k,v.data(),c.data(),uv.data(),n); };
    auto defer=[&]() { return hold(k,v.data(),c.data(),uv.data(),n); };
    auto rejectBoth=[&]() { assert(!direct() && !defer() && !hasTunnel()); };
    k.tag^=1; rejectBoth(); k.tag^=1;
    auto palette=k.palette;
    k.palette=0; rejectBoth(); k.palette=palette;
    ++k.width; rejectBoth(); --k.width;
    k.format=4; rejectBoth(); k.format=5;
    Glide.State.DepthBufferWritting=true; rejectBoth(); Glide.State.DepthBufferWritting=false;
    OpenGL.DstBlend=GL_ZERO; rejectBoth(); OpenGL.DstBlend=GL_ONE;
    auto saved=uv.back();
    uv.back().ct=-4; rejectBoth(); uv.back()=saved;
    toggleQ(); assert(!plates::enabled()); rejectBoth(); toggleQ();
    const int width=presentation::active.drawable().width;
    const int left=width/2-144;
    glViewport((width-2880)/2,0,2880,2160);
    glScissor(left,936,288,288);
    glEnable(GL_SCISSOR_TEST);
    auto pixels=[&]() {
        GLint program=-1,src=0,dst=0,view[4],mode=0;
        GLboolean write=GL_TRUE;
        glGetIntegerv(GL_CURRENT_PROGRAM,&program);
        glGetIntegerv(GL_BLEND_SRC,&src);
        glGetIntegerv(GL_BLEND_DST,&dst);
        glGetIntegerv(GL_VIEWPORT,view);
        glGetIntegerv(GL_MATRIX_MODE,&mode);
        glGetBooleanv(GL_DEPTH_WRITEMASK,&write);
        assert(!program && !write && src==GL_SRC_ALPHA && dst==GL_ONE && mode==GL_MODELVIEW);
        assert(view[0]==(width-2880)/2 && !view[1] && view[2]==2880 && view[3]==2160);
        assert(glIsEnabled(GL_BLEND) && glIsEnabled(GL_DEPTH_TEST) && glIsEnabled(GL_SCISSOR_TEST));
        static unsigned char rgba[288][288][4];
        glReadPixels(left,936,288,288,GL_RGBA,GL_UNSIGNED_BYTE,rgba);
        unsigned sum=0;
        for (int y=0;y<288;++y) for (int x=0;x<288;++x) {
            const auto p=rgba[y][x];
            const int rgb=p[0]+p[1]+p[2];
            if (radialLight(pass) && hypot(x-143.5,y-143.5)>145) assert(!rgb);
            sum+=rgb;
        }
        assert(sum && glGetError()==GL_NO_ERROR);
        return sum;
    };
    glClear(GL_COLOR_BUFFER_BIT);
    endFrame();
    assert(direct() && paintedTunnel()==corridor);
    const auto sum=pixels();
    glClear(GL_COLOR_BUFFER_BIT);
    if (canHold(pass)) {
        assert(defer() && hasTunnel()==corridor);
        finish();
        assert(!hasTunnel() && pixels()==sum);
    } else assert(!defer()); // explosions retain immediate ordering
    glDisable(GL_SCISSOR_TEST);
}

static void explosions(unsigned level) {
    using namespace aperture;
    // Runtime-only charts have no known raw palette. Exercise a noncanonical
    // nonzero fingerprint at 67 and the measured one at neutral brightness.
    auto check=[&](uint64_t tag,unsigned palette,unsigned size,Pass pass) {
        if (level==67) palette=pass==Stream ? 0xc9992c3a : palette^0x01010101;
        exercise({tag,palette,size,size,5},pass);
    };
    for (auto key:transients)
        if (key.pass>=Blast && key.pass<=Stream)
            check(key.tag,key.palette,key.extent,key.pass);
    for (auto tag:embers) check(tag,0x4921afa9,32,Cinder);
}

static void effect(materials::Key k,aperture::Pass pass,double phase) {
    auto fx=aperture::identify(k,phase>=0 ? 552 : 2,true);
    assert(fx.pass==pass);
    if (pass==aperture::Mote) ++motes;
    if (pass==aperture::Tunnel || pass==aperture::Wake || pass==aperture::Mote)
        exercise(k,pass,fx.wrappedTunnel);
    if (phase>=0) {
        assert(fx.wrappedTunnel);
        assert(fabs(fx.phase-6.28318530718*phase)<.00001);
        ++alternate;
    } else if (pass==aperture::Tunnel || pass==aperture::Wake) ++layers;
    if (pass==aperture::Veil || pass==aperture::Beacon) {
        driver_effects::Binding g;
        assert(driver_effects::automatic(k,g));
        assert(g.effect==(pass==aperture::Veil ? gate_effects::Vortex : gate_effects::Flare));
    }
}
static void readback(aperture::Pass pass) {
    glViewport(0,0,256,256);
    glClearColor(0,0,0,0);
    glClear(GL_COLOR_BUFFER_BIT);
    glColor4f(1,1,1,1);
    glBegin(GL_TRIANGLE_STRIP);
    for (int y:{0,1}) for (int x:{0,1}) {
        glTexCoord4f(float(x),float(y),0,1);
        glVertex2i(2*x-1,2*y-1);
    }
    glEnd();
    static unsigned char pixels[256][256][4];
    glReadPixels(0,0,256,256,GL_RGBA,GL_UNSIGNED_BYTE,pixels);
    int peak=0,sum=0,n=0;
    for (int y=0;y<256;++y) for (int x=0;x<256;++x) {
        const int value=pixels[y][x][2];
        peak=(std::max)(peak,value);
        double r=hypot(x-127.5,y-127.5)/128;
        if (r>.84 && r<.94) { sum+=value; ++n; }
    }
    printf("blue peak %d rim %.2f\n",peak,double(sum)/n);
    assert(glGetError()==GL_NO_ERROR && peak>0);
    if (pass==aperture::Drift) assert(peak<=14);
    else if (pass==aperture::Tunnel || pass==aperture::Wake) assert(peak>10);
    else assert(peak>30 && sum<45*n);
}
int main(int argc,char** argv) {
    static_assert(sizeof(void*)==4,"x86");
    _set_error_mode(_OUT_TO_STDERR);
    desktopWidth=3840; desktopHeight=2160;
    HWND child{}; HDC dc{}; HGLRC rc{};
    assert(argc==2 && presentation::tryContext(nullptr,3840,child,dc,rc));
    printf("%s\n",glGetString(GL_RENDERER));
    auto& api=scene::api;
    assert(!api.programInfo && !airframe::available());
    plates::active=true;
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    OpenGL.WindowWidth=2880; OpenGL.WindowHeight=2160;
    OpenGL.Blend=true; OpenGL.SrcBlend=GL_SRC_ALPHA; OpenGL.DstBlend=GL_ONE;
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    // A dark slider collapses low channels. Neither source may win.
    gamma_alias::Palettes collisions;
    uint8_t rgb[768]={},lut[256];
    gamma_alias::buildLut(0,lut);
    gamma_alias::indexPalette(collisions,rgb,lut);
    assert(collisions.size()==1 && collisions.begin()->second);
    rgb[0]=1;
    gamma_alias::indexPalette(collisions,rgb,lut);
    assert(collisions.size()==1 && !collisions.begin()->second);
    volatile unsigned slider=67;
    gamma_alias::slider()=&slider;
    for (int width:{3840,2880}) {
        if (width==2880) assert(presentation::toggle());
        assert(presentation::active.drawable().width==width);
        glDepthMask(GL_TRUE);
        glClear(GL_DEPTH_BUFFER_BIT);
        glDepthMask(GL_FALSE);
        unsigned index=0;
        for (unsigned b:{67,128,0,255}) {
            slider=b;
            gamma_alias::load(b,argv[1],false);
            unsigned p=0,tiles=0,bodies=0;
            motes=layers=alternate=0;
            auto check=[&](std::array<unsigned,4> hashes) {
                const unsigned char plane[64]={};
                materials::upload(1,8,8,5,hashes[index],plane,sizeof(plane));
                materials::select(1);
                p=materials::selected().palette;
                assert(p==hashes[1]);
            };
            // checks
            assert(tiles==12 && bodies==17 && layers==48 && alternate==24 && motes==1);
            if (b==67 || b==128) explosions(b);
            printf("brightness %u hangar %u bodies %u tunnel %d alternate %d\n",b,tiles,bodies,layers,alternate);
            ++index;
        }
        assert(aperture::hits(aperture::Mote)==8);
        assert(aperture::hits(aperture::Tunnel)+aperture::hits(aperture::Wake)==576);
        assert(aperture::hits(aperture::Cinder)==166);
        aperture::release();
    }
    glDisable(GL_DEPTH_TEST);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glMatrixMode(GL_MODELVIEW);
    gate_effects::Locations u;
    auto gate=gate_effects::prepare(api,u);
    assert(gate);
    api.use(gate);
    api.setInt(u.effect,gate_effects::Vortex);
    api.setVector(u.gateColor,.035f,.65f,1.f);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE);
    readback(aperture::Veil);
    std::string frag=std::string(impacts::common)+impacts::radial+aurora::fragmentBody;
    auto optical=api.program(aurora::vertex,frag.c_str());
    assert(optical);
    api.use(optical);
    glBlendFunc(GL_ONE,GL_ONE);
    for (auto pass:{aperture::Veil,aperture::Drift,aperture::Tunnel,aperture::Wake}) {
        api.setColor(api.uniform(optical,"optic"),float(pass),0,0,0);
        readback(pass);
    }
    api.use(0);
    api.deleteProgram(optical);
    api.deleteProgram(gate);
    scene::release();
    presentation::target.release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(rc);
    ReleaseDC(child,dc);
    presentation::close();
}
"""
