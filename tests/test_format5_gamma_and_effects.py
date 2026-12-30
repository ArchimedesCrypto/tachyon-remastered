"""Read-only P8 metadata reconciliation and x86 production shader readback."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tests.test_fleet_runtime import archive_path
from tests.test_presentation import compile_presentation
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

    @unittest.skipUnless(os.name == "nt" and archive_path(), "requires retail archive and x86 WGL")
    def test_upload_and_render(self):
        with retail() as entries:
            checks = "\n".join(cases(entries))
        with tempfile.TemporaryDirectory() as work, patch.dict(os.environ, {"_CL_": "/std:c++14"}):
            root = Path(work)
            exe = compile_presentation(root, INCLUDES + BODY.replace("// checks", checks))
            subprocess.run([exe, archive_path()], cwd=root, check=True, timeout=180)


BODY = r"""
#include "yard.h"
#include "aurora.h"
#include "impacts.h"
#include <array>
#include <string>
static void inspectSwap(HDC) {}
static int layers,alternate;
static void effect(materials::Key k,aperture::Pass pass,double phase) {
    auto fx=aperture::identify(k,phase>=0 ? 552 : 2,true);
    assert(fx.pass==pass);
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
    assert(api.load());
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
    unsigned index=0;
    for (unsigned b:{67,128,0,255}) {
        slider=b;
        gamma_alias::load(b,argv[1],false);
        unsigned p=0,tiles=0,bodies=0;
        layers=alternate=0;
        auto check=[&](std::array<unsigned,4> hashes) {
            const unsigned char plane[64]={};
            materials::upload(1,8,8,5,hashes[index],plane,sizeof(plane));
            materials::select(1);
            p=materials::selected().palette;
            assert(p==hashes[1]);
        };
        // checks
        assert(tiles==12 && bodies==17 && layers==48 && alternate==24);
        printf("brightness %u hangar %u bodies %u tunnel %d alternate %d\n",b,tiles,bodies,layers,alternate);
        ++index;
    }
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
}
"""
