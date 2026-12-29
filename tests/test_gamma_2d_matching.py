"""Read-only retail PCX verification through the x86 material cache and WGL."""
import io
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from tachyon import inventory
from tachyon.archive import Region, directory
from tests.test_2d_screens_16x9 import FIXTURE
from tests.test_presentation import compile_presentation
from tools.glide import rooms, ui_audit


ROOMS = dict(alpha="FRNT_BK", europa="AGT_BK", galspan="GALBK", bora="BOR_BK",
             vegas="HUB_BK", bora_dispatch="BDIS_BK", galspan_dispatch="GDIS_BK",
             quarantine="QUAR_BK")


def write_tiles(archive, target):
    pages = ui_audit.signatures(ui_audit.sources())
    with archive.open("rb") as src, target.open("wb") as output:
        _, entries = directory(Region(src, archive.name, 0, archive.stat().st_size))
        for name, tags in pages.items():
            entry = entries[ROOMS[name] + ".PCX" if name in ROOMS else name]
            page = Image.open(io.BytesIO(entry.read(0, entry.size)))
            for i, tag in enumerate(tags):
                x, y = i % 3 * 256, i // 3 * 256
                tile = page.crop((x, y, min(x+256, 640), min(y+256, 480)))
                output.write(struct.pack("<QIII", tag, *tile.size, name in ROOMS))
                output.write(bytes(page.getpalette()))
                output.write(tile.tobytes())


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class GammaMatching(unittest.TestCase):
    def test_retail(self):
        try:
            archive = inventory.locate() / "Tachyon.pff"
        except FileNotFoundError:
            self.skipTest("Retail PFF unavailable")
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            shutil.copyfile(archive, root / "Tachyon.pff")
            shutil.copyfile(ui_audit.ROOT / "gamma_alias.h", root / "gamma_alias.h")
            (root / "space.sav").write_bytes(bytes(0xdc) + struct.pack("<I", 67))
            write_tiles(archive, root / "tiles.bin")
            # Independent integer reference for every slider value.
            curve = [round(math.sqrt(i*255)-i) for i in range(256)]
            (root / "curves.bin").write_bytes(bytes(
                max(0, i + (-1 if b < 128 else 1) * (abs(2*(64+b//2-128))*d//256))
                for b in range(256) for i, d in enumerate(curve)))
            for slot in (2, 3):
                (root / f"LabRoomWide{slot}.pack").write_bytes(rooms.pack(slot, wide=True))
            with patch.dict(os.environ, {"_CL_": "/std:c++14"}):
                exe = compile_presentation(root, fixture())
            subprocess.run([exe], cwd=root, check=True, timeout=180)


def fixture():
    # Keep the full-column readback and page dispatch of the canvas suite.
    body = FIXTURE.split("        for (auto tag:")[0]
    body = body.replace("static int page;", VERIFY + "\nstatic int page;")
    body = body.replace("for (int width:{3840,2560,1920})", "verify(); for (int width:{3840})")
    body = body.replace("for (bool wide:{false,true})", "for (bool wide:{true})")
    body = body.replace("submit(materials::Key{sheet.tags[i],0,width,256,11},i);",
                        "submit(cached(sheet.tags[i]),i);")
    body = body.replace("template<class Submit>", "static materials::Key cached(uint64_t);\ntemplate<class Submit>")
    body = body.replace("frontend::render(frontend::Screen(i));", r"""
            tiles(frontend::sheets[i],[&](materials::Key k,int n) {
                const auto screen=frontend_screens::submit(k,v,colors,2,true);
                if (n==5) {
                    assert(screen==frontend::Screen(i));
                    frontend::render(screen);
                }
            });
            frontend_screens::present();""")
    return body + EUROPA + FIXTURE[FIXTURE.index('        printf("%s %dx%d'):]


VERIFY = r"""
#include "gamma_alias.h"
static std::map<uint64_t,unsigned> ids;
static materials::Key cached(uint64_t tag) {
    materials::select(ids.at(tag));
    assert(materials::selected().tag==tag);
    return materials::selected();
}
static void verify() {
    FILE* curves=fopen("curves.bin","rb");
    static unsigned char reference[256][256];
    assert(curves && fread(reference,1,sizeof(reference),curves)==sizeof(reference));
    fclose(curves);
    for (int b=0;b<256;++b) {
        unsigned char lut[256];
        gamma_alias::buildLut(b,lut);
        assert(!memcmp(lut,reference[b],256));
    }
    static volatile unsigned slider=0;
    for (int b:{67,128,200,0,32,192,255,67}) {
        const auto start=GetTickCount();
        if (ids.empty()) gamma_alias::refresh();
        else {
            slider=b;
            gamma_alias::slider()=&slider;
            if (b==32) gamma_alias::rebuild(b,"Tachyon.pff");
            materials::select(1);
            assert(materials::selected().tag==deck::alpha[0].tag[0]);
        }
        printf("slider %d rebuild %u ms\n",b,GetTickCount()-start);
        assert(gamma_alias::activeSetting==b);
        FILE* input=fopen("tiles.bin","rb");
        assert(input);
        unsigned matches=0;
        for (unsigned id=1;id<=324;++id) {
            uint64_t tag;
            unsigned w,h,room;
            unsigned char pal[768];
            assert(fread(&tag,8,1,input) && fread(&w,4,1,input) &&
                   fread(&h,4,1,input) && fread(&room,4,1,input) && fread(pal,768,1,input));
            std::vector<unsigned short> words(w*256);
            for (unsigned j=0;j<w*h;++j) {
                int k=fgetc(input);
                assert(k>=0);
                if (!k && room) continue;
                auto c=pal+3*k;
                auto lut=reference[b];
                words[j]=0x8000|((lut[c[0]]>>3)<<10)|((lut[c[1]]>>3)<<5)|(lut[c[2]]>>3);
            }
            if (id==1 && b==67) {
                auto black=words;
                for (auto& word:black) if (!word) word=0x8000;
                materials::upload(id,w,256,11,0,(unsigned char*)black.data(),w*512);
                materials::select(id);
                assert(materials::selected().tag==deck::opaqueWalls[0][0]);
            }
            if (h==224) {
                materials::upload(id,w,256,11,0,(unsigned char*)words.data(),w*h*2);
                materials::select(id);
                assert(materials::selected().tag==tag);
            }
            materials::upload(id,w,256,11,0,(unsigned char*)words.data(),w*512);
            materials::select(id);
            if (materials::selected().tag!=tag)
                fprintf(stderr,"slider %d tile %u expected %llx got %llx\n",b,id,tag,materials::selected().tag);
            assert(materials::selected().tag==tag);
            ids[tag]=id;
            if (room || id%6==1) ++matches;
        }
        assert(matches==94);
        fclose(input);
    }
}
"""

EUROPA = r"""
        check(dc,[] {
            OpenGL.Blend=false;
            for (unsigned i=0;i<deck::Hangar;++i) {
                const auto& r=deck::europa[i];
                quad(r.rect.left,r.rect.top,r.rect.width,r.rect.height);
                for (auto& t:v) t.az=t.bz=t.cz=.25f;
                const auto k=cached(r.tag[0]);
                rooms::observe(k,v,colors,2);
                assert(rooms::draw(k,v,colors,uv,2)==(i==5));
            }
            assert(rooms::frame.active && rooms::frame.layout().slot==3);
            assert(rooms::states[deck::Europa].image.wide.texture);
        });
        assert(rooms::states[deck::Europa].totals.shown);
"""
