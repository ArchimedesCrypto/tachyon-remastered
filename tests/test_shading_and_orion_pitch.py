"""Compare Orion landmarks in memory and exercise the SHP1 path on native WGL."""

import math
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, Region, archive_path, directory, mesh
from tests.test_renderer import INCLUDE, compile_fixture
from tools.glide import build, fleet_packs, sources
from tools.probe import accessor, compiler_environment, unpack_glb


def center(points):
    return tuple((min(axis) + max(axis)) / 2 for axis in zip(*points))


def endpoints(points):
    # The probe tip and both main nozzle rims are the longitudinal extrema.
    low, high = min(p[2] for p in points), max(p[2] for p in points)
    return (center([p for p in points if p[2] > high - .01]),
            center([p for p in points if p[2] < low + .01]))


PITCH = r"""
#include <cassert>
#include <cstdio>
#include <initializer_list>
#include "drive.h"
using namespace registration;

int main() {
    Vec nose, drivePatch, pod, tip, tail;
    for (auto v : {&nose, &drivePatch, &pod, &tip, &tail})
        assert(scanf("%lf%lf%lf",&v->x,&v->y,&v->z)==3);
    Frame pose{};
    assert(orient(nose,drivePatch,pod,false,pose));
    auto aligned=drive::modelFrame(pose);
    for (int side : {-1,1}) {
        Vec mouth=aligned.world(side*.375,.02,-6.75);
        assert((mouth-drive::cluster(pose).nozzles[side>0].mouth).length()<1e-8);
    }
    auto axis=aligned.world(tip.x,tip.y,tip.z)-aligned.world(tail.x,tail.y,tail.z);
    printf("%.9f %.9f\n",axis.y,axis.z);
}
"""


WGL = r"""
#include <cassert>
#include "airframe.cpp"
#include "drive.cpp"
#include "layout.h"
OpenGLStruct OpenGL{};
GlideStruct Glide{};
void GlideMsg(const char*,...) {}
namespace presentation { Layout active{}; bool widePlate=false; }
using namespace registration;
using namespace airframe;

int main() {
    static_assert(sizeof(void*)==4,"x86 Glide");
    constexpr int W=1024,H=768;
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,W,H,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt);
    fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.cColorBits=32;
    fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context) && scene::api.load());
    printf("WGL %s / %s\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
    OpenGL.WindowWidth=W;
    OpenGL.WindowHeight=H;
    glViewport(0,0,W,H);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    static DepthGrid empty;
    Frame pose{{0,0,-21},{1,0,0},{0,1,0},{0,0,1},1,0,0};
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    assert(draw(pose,empty) && kite.samples[0]);
    assert(glGetError()==GL_NO_ERROR);

    // Check the actual submitted matrix, including the socket pivot.
    PFNGLGETUNIFORMFVPROC get;
    assert(scene::entry(get,"glGetUniformfv"));
    GLfloat transform[16];
    get(kite.asset.program,kite.asset.transform,transform);
    auto point=[&](int i,double side) {
        return transform[i]*side*.375 + transform[i+4]*.02 - transform[i+8]*6.75 + transform[i+12];
    };
    for (int side : {-1,1}) {
        Vec mouth{point(0,side),point(1,side),point(2,side)};
        assert((mouth-drive::cluster(pose).nozzles[side>0].mouth).length()<1e-5);
    }
    assert(std::fabs(transform[9]-drive::modelFrame(pose).forward.y*1.08656)<1e-6);

    // Compare every nozzle against the actual matrix on both sides of
    // the LOD switch. Check the linked plasma uniforms after the last bell.
    for (bool mako : {false,true}) {
        auto& study=mako ? airframe::sable : kite;
        for (int level : {0,1}) {
            Frame view{{0,0,level ? -500. : -21.},{-1,0,0},{0,1,0},{0,0,-1},
                       mako ? .485 : .7,0,0,{},mako ? Hull::Sable : Hull::Kite};
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            assert(draw(view,empty) && study.previous[0]==level);
            get(study.asset.program,study.asset.transform,transform);
            const auto engines=drive::cluster(view);
            assert(engines.count==(mako ? 3 : 2));
            for (unsigned i=0;i<engines.count;++i) {
                const Vec p=mako ? Vec{(int(i)-1)*.62928,.1652,-6.32}
                                 : Vec{i ? .375 : -.375,.02,-6.75};
                auto row=[&](int k) {
                    return transform[k]*p.x+transform[k+4]*p.y+transform[k+8]*p.z+transform[k+12];
                };
                assert((Vec{row(0),row(1),row(2)}-engines.nozzles[i].mouth).length()<3e-5);
            }
            for (auto pass : {drive::Halo,drive::Jet}) {
                assert(drive::draw(view,pass,.55));
                GLfloat xyz[3], radius;
                get(drive::program,drive::source,xyz);
                const auto& last=engines.nozzles[engines.count-1];
                assert((Vec{xyz[0],xyz[1],xyz[2]}-last.mouth).length()<3e-5);
                get(drive::program,drive::bore,&radius);
                assert(std::fabs(radius-last.bore)<1e-6);
                get(drive::program,drive::axis,xyz);
                const Vec aft{xyz[0],xyz[1],xyz[2]};
                assert(std::fabs(aft.length()-1)<1e-6);
                assert((aft+Vec{transform[8],transform[9],transform[10]}*
                        (1/(mako ? .60488 : 1.08656))).length()<.0001);
                assert(glGetError()==GL_NO_ERROR);
            }
        }
    }
    // The closest tracked Mako rear zoom from registration.cpp.
    const double z=1/std::sqrt(1+.17*.17);
    Frame rear{{0,.22,-6.1},{-1,0,0},{0,z,.17*z},{0,.17*z,-z},.485,0,RearZoom|Chase,{},Hull::Sable};
    assert(draw(rear,empty) && drive::draw(rear,drive::Halo,.55) && drive::draw(rear,drive::Jet,.55));
    rear.origin.z=-5.96;
    assert(!draw(rear,empty));
    drive::release();

    // The same box crossing the eye is legal for scenery only.
    pose.origin.z=-2;
    assert(!projectedHeight(kite.asset,pose,pose.origin,1,empty));
    pose.hull=Hull::World;
    pose.worldExtent={14,3,18};
    assert(projectedHeight(kite.asset,pose,pose.origin,1,empty)>H);

    // Probe three untextured materials through the production uniforms.
    auto& asset=kite.asset;
    scene::api.use(asset.program);
    GLfloat matrix[]={1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,-10,1};
    scene::api.setMatrix(asset.transform,1,GL_FALSE,matrix);
    shape::Part triangle{};
    triangle.surface.indices=3;
    triangle.surface.tint[3]=1;
    triangle.surface.roughness=.45f;
    triangle.surface.metallic=1;
    triangle.vertices={{{-1,-1,0},{-.66f,.72f,.33f},{}},{{1,-1,0},{-.66f,.72f,.33f},{}},{{0,1,0},{-.66f,.72f,.33f},{}}};
    triangle.indices={0,1,2};
    Part part{};
    assert(uploadPart(asset,part,triangle));
    PartMaps maps;
    unsigned char rgb[4];
    auto sample=[&]() {
        glClearColor(1,0,1,1);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        render(asset,part,maps);
        glReadPixels(W/2,H/2,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
        assert(glGetError()==GL_NO_ERROR);
    };
    sample();
    assert(rgb[0]<21 && rgb[1]<21 && rgb[2]<21);
    part.material.metallic=0;
    for (int i=0;i<3;++i) part.material.tint[i]=1;
    sample();
    assert(rgb[0]>191 && rgb[1]>191 && rgb[2]>191);
    for (int i=0;i<3;++i) part.material.tint[i]=0;
    part.material.emission[2]=3;
    sample();
    assert(rgb[0]<65 && rgb[1]<65 && rgb[2]>240);
    gpu.freeArrays(1,&part.array);
    gpu.freeBuffers(2,part.buffers);
    scene::api.use(0);
    airframe::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
"""


def compile_wgl(work, code, *extra_sources):
    env = compiler_environment()
    source = work / "study.cpp"
    source.write_text(code)
    exe = work / "study.exe"
    subprocess.run([
        shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
        "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
        "/Iplatform/windows", f"/I{INCLUDE}", f"/I{Path(__file__).parent / 'renderer'}",
        str(source), str(INCLUDE/"scene.cpp"), *(str(INCLUDE / name) for name in extra_sources),
        f"/Fe:{exe}", "/link", *build.LIBRARIES,
    ], cwd=work, env=env, check=True, timeout=120)
    return exe


class ShadingAndOrionTests(unittest.TestCase):
    def test_pitch_and_sockets(self):
        path = archive_path()
        if not path:
            self.skipTest("Requires local retail archive")
        with path.open("rb") as stream:
            _, entries = directory(Region(stream, path.name, 0, path.stat().st_size))
            groups = mesh(entries["ORION.PAK"], 218)
        regions = {tag: [p for tri in tris for p in tri] for (tag, _, _), tris in groups.items()}
        nose, drive, pod = (center(regions[tag]) for tag in
                            (0x7e477c88ce53bda3, 0xb7777635340881c3, 0xeb6837404713fdaa))
        bow, aft = endpoints([p for group in regions.values() for p in group])
        target = math.degrees(math.atan2(bow[1]-aft[1], bow[2]-aft[2]))
        doc, blob = unpack_glb((INCLUDE.parents[1]/"assets/studies/kite/r01/near.glb").read_bytes())
        points = [p for obj in doc["meshes"] for prim in obj["primitives"]
                  for p in accessor(doc, blob, prim["attributes"]["POSITION"], "VEC3")]
        for sign in (-1, 1):
            mouth = center([p for p in points if p[2] < -6.749 and sign*p[0] > 0])
            self.assertLess(math.dist(mouth, (sign*.375, .02, -6.75)), .001)
        values = " ".join(str(x) for v in (nose, drive, pod, *endpoints(points)) for x in v)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"pitch.cpp"
            source.write_text(PITCH)
            exe = source.with_suffix(".exe")
            compile_fixture(source, exe)
            result = subprocess.run([exe], input=values, text=True, capture_output=True, check=True, timeout=10)
        pitch = math.degrees(math.atan2(*map(float, result.stdout.split())))
        self.assertLess(abs(pitch-target), .5)

    @unittest.skipUnless(os.name == "nt" and (CACHE/sources.ARCHIVE.name).exists(), "Needs WGL and cached headers")
    def test_native_shading_and_world_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            sources.prepare(work, False)
            (work/"LabShape.pack").write_bytes(fleet_packs.pack("kite"))
            (work/"LabSable.pack").write_bytes(fleet_packs.pack("sable"))
            exe = compile_wgl(work, WGL)
            subprocess.run([exe], cwd=work, check=True, timeout=30)
