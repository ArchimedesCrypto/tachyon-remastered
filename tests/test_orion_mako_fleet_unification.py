"""Replay aggregate Windows survey bounds in the x86 placement renderer."""
import csv
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, HERE
from tests.test_shading_and_orion_pitch import compile_wgl
from tools.glide import fleet_packs, sources


def survey():
    root = Path(os.environ.get("TACHYON_ORION_SURVEY", HERE.parent / ".local/qa-wave32-orion-survey"))
    for name in ("hangar1", "hangar2", "departure1", "settled1"):
        with (root / (name + ".tsv")).open() as stream:
            rows = list(csv.DictReader(stream, delimiter="\t"))
        palette = "7399935c" if name.startswith("hangar") else "52ce5c3b"
        hull = [r for r in rows if r["palette"] == palette and r["write"] == "1" and r["blend"] == "0"]
        yield f"{name} {len(hull)}"
        for row in hull:
            yield " ".join(row[k] for k in ("material", "palette", "width", "height", "format",
                                            "batches", "triangles", "left", "top", "right", "bottom",
                                            "min_z", "max_z"))


@unittest.skipUnless(os.name == "nt" and (CACHE / sources.ARCHIVE.name).exists(), "Needs WGL and cached headers")
class FleetRecognition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        sources.prepare(cls.work, False)
        (cls.work / "LabShape.kite").touch()
        (cls.work / "LabShape.pack").write_bytes(fleet_packs.pack("kite"))
        (cls.work / "LabSable.pack").write_bytes(fleet_packs.pack("sable"))
        cls.exe = compile_wgl(cls.work, REPLAY, "drive.cpp")

    def test_mako_berth(self):
        subprocess.run([self.exe], cwd=self.work, input=b"0", timeout=45, check=True)

    def test_windows_bounds(self):
        try:
            packet = "\n".join(survey()).encode()
        except FileNotFoundError as error:
            self.skipTest(f"Needs local Orion survey: {error.filename}")
        subprocess.run([self.exe], cwd=self.work, input=b"4\n" + packet, timeout=45, check=True)


REPLAY = r"""
#include "hull_context.h"
namespace bolts { void release() {} }

static void drawYard() {
    const materials::Key yard{0xfc9aed9ac7d12a16ULL,0xadfa4014,128,64,5};
    assert(world_hulls::identify(yard) && !fleet::identify(yard) && !placement::orionSurface(yard));
    assert(!sable::surfaceBit(yard) && !sable::detailBit(yard));
    TVertexStruct wall{1,140,.0073f,1,7,169,.0074f,1,1,169,.0073f,1};
    placement::batch(yard,&wall,1,true);
    assert(!placement::candidate.batches && placement::scenery.triangles==1 && !placement::rejected);
    glColor3ub(0,255,0);
    glRecti(35,5,55,25);
    placement::end();
}

static void mako() {
    for (bool mixed:{false,true}) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const unsigned before=placement::replaced;
        auto send=[&](unsigned i,unsigned palette) {
            const auto& p=sable::patches[i];
            const Vec b{0,.134,-62.9852};
            const Vec a=b+Vec{0,0,6.28};
            const Vec v=i==0 || i==8 ? a : i==2 ? b+Vec{0,-1.42,4.10} : b;
            const float q=float(-1/v.z),y=float(240-focal*v.y*q);
            TVertexStruct t{319,y-1,q,1,321,y+1,q,1,321,y-1,q,1};
            if (i==1) t={255,195,1.f/65,1,385,285,1.f/55,1,300,240,1.f/60,1};
            std::vector<TVertexStruct> triangles(i==1 ? 310 : 2,t);
            placement::batch({p.tag,palette,p.w,p.h,5},triangles.data(),long(triangles.size()),true);
            placement::end();
        };
        constexpr unsigned source=0x12345678;
        send(0,source); send(1,source);
        drawYard();
        for (unsigned i=0;i<14;++i) send(i,source+unsigned(mixed && i==8));
        placement::flush();
        assert(placement::replaced==before+!mixed);
        if (!mixed) assert(placement::live.hull==Hull::Sable && placement::fitted==1);
        placement::present();
    }
}

int main() {
    static_assert(sizeof(void*)==4,"requires x86");
    setbuf(stdout,nullptr);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,640,480,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt); fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA; fmt.cColorBits=32; fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context) && scene::api.load());
    printf("x86 WGL %s\n",glGetString(GL_RENDERER));
    Glide.WindowWidth=OpenGL.WindowWidth=640; Glide.WindowHeight=OpenGL.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    glViewport(0,0,640,480);
    glMatrixMode(GL_PROJECTION); glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW); glEnable(GL_DEPTH_TEST);
    unsigned frames;
    assert(scanf("%u",&frames)==1);
    if (!frames) mako();
    for (unsigned frame=0;frame<frames;++frame) {
        char name[32];
        unsigned rows;
        assert(scanf("%31s%u",name,&rows)==2);
        std::vector<Batch> hull;
        for (unsigned i=0;i<rows;++i) {
            materials::Key k{};
            unsigned parts,n;
            float x,y,r,b,q,z;
            assert(scanf("%llx%x%u%u%d%u%u%f%f%f%f%f%f",&k.tag,&k.palette,&k.width,&k.height,
                         &k.format,&parts,&n,&x,&y,&r,&b,&q,&z)==13);
            // The solver consumes extrema and counts. The survey aggregates
            // both drive draws, so partition their count and preserve the union.
            assert(parts && n>=parts);
            TVertexStruct t{x,y,q,1,r,b,z,1,x,b,q,1};
            while (parts) {
                hull.push_back({k,std::vector<TVertexStruct>(n/parts,t)});
                n-=n/parts;
                --parts;
            }
        }
        for (bool remap:{false,true}) {
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            plates::shipyardFrame()=remap && frame<2;
            const unsigned before=placement::replaced;
            bool prefix=true;
            auto send=[&](const Batch& batch) {
                auto key=batch.key;
                if (remap) key.palette=0x12345678;
                placement::batch(key,batch.triangles.data(),long(batch.triangles.size()),true);
                assert(placement::staged && placement::candidateSourcePalette==key.palette);
                glColor3ub(155,82,33);
                if (prefix) glRecti(65,5,85,25);
                else glRecti(5,5,25,25);
                placement::end();
            };
            for (unsigned i=0;i<2+frame%2;++i) send(hull.at(i));
            drawYard();
            prefix=false;
            for (const auto& batch:hull) send(batch);
            const auto& c=placement::candidate;
            assert(c.batches==hull.size());
            Frame expected{};
            assert(orient(c.nose.estimate(),c.drive.estimate(),c.pod.estimate(),false,expected));
            expected.unbank(8.892+.157);
            printf("%s palette=%08x batches=%u points=%u\n",name,placement::candidateSourcePalette,
                   c.batches,c.envelope.points);
            placement::flush();
            const auto& pose=placement::live;
            assert(placement::fitted==1 && placement::replaced==before+1 && pose.hull==Hull::Kite);
            assert((pose.origin-expected.origin).length()<1.e-6 && (pose.up-expected.up).length()<1.e-6 &&
                   (pose.forward-expected.forward).length()<1.e-6 && fabs(pose.scale-expected.scale)<1.e-6);
            unsigned char pixel[4]{};
            glReadPixels(15,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            assert(!pixel[0] && !pixel[1] && !pixel[2]);
            glReadPixels(45,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            assert(pixel[1]==255);
            glReadPixels(75,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
            assert(pixel[0]==155 && pixel[1]==82 && pixel[2]==33);
            placement::present();
            assert(glGetError()==GL_NO_ERROR);
        }
    }
    placement::release();
    wglMakeCurrent(nullptr,nullptr); wglDeleteContext(context);
    ReleaseDC(window,dc); DestroyWindow(window);
}
"""
