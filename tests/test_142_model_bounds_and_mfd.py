"""Measure decoded SHP1 LODs in the retail frame and read back the 4K Target dial."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tests import test_fleet_alignment as fleet
from tests.test_fleet_runtime import CACHE, HERE, INCLUDE, archive_path, mesh, project
from tests.test_world_hulls_runtime import replay
from tools.glide import build, model, registry, sources, world_packs as world
from tools.probe import compiler_environment
from tools.studio import ocf_probe as probe


def packet_levels(packet):
    offset = model.HEADER.size

    def read(layout):
        nonlocal offset
        values = layout.unpack_from(packet, offset)
        offset += layout.size
        return values

    maps, _ = read(model.META)
    for _ in range(maps):
        w, h = read(model.IMAGE)
        offset += 4 * w * h
    for level in ("near", "far"):
        parts = []
        for _ in range(read(model.COUNT)[0]):
            n, count, *_ = read(model.BATCH)
            points = np.frombuffer(packet, "<f4", n * 8, offset).reshape(n, 8)[:, :3]
            offset += model.VERTEX.size * n
            indices = np.frombuffer(packet, "<u4", count, offset)
            offset += model.COUNT.size * count
            parts.append(points[indices])
        yield level, np.concatenate(parts).astype(float)


def bounds(points):
    points = points.reshape(-1, 3)
    return np.r_[np.ptp(points, axis=0), np.linalg.norm(points - fleet.center(points), axis=1).max()]


def audit():
    with tempfile.TemporaryDirectory() as tmp:
        for name, level, ref, aligned, _ in fleet.audit(Path(tmp)):
            yield name, level, bounds(ref), bounds(aligned)
    header = (INCLUDE / "world_keys.h").read_text()
    rows = re.findall(r'\{"(\w+)","[^"]+",(\d+),(-?\d+),([\d.e+-]+)(?:,\{([^}]+)\})?\}', header)
    assert [r[0] for r in rows] == list(world.HULL_FILES)
    spans = {name: float(value) for value, name in
             re.findall(r"\{\d+,([\d.e+-]+),\d+,\{ // (\w+)", header)}
    with probe.retail() as entries:
        for name, unit, index, span, axes in rows:
            # Debris variants have separate, identical exterior meshes.
            if name == "claw_fighter":
                ref = bounds(fleet.retail_hull(entries["CLAW.PAK"])[0])
                assert int(index) == -1
                diagonal = 2 * float(re.search(r'Hull::Poseidon, [^,]+, ([\d.]+)',
                                               (INCLUDE / "fleet_hulls.h").read_text())[1])
            else:
                source = world.SOURCES[name if name in world.SOURCES else world.VARIANTS[name]]
                ref = bounds(world.reference(entries, source))
                diagonal = spans[rows[int(index)][0]]
                np.testing.assert_allclose(diagonal, np.linalg.norm(ref[:3]), rtol=1e-7, err_msg=name)
                assert rows[int(index)][0] == world.VARIANTS.get(name, name)
            factors = np.fromstring(axes, sep=",") if axes else np.ones(3)
            for level, points in packet_levels(registry.pack_study(name)):
                points *= int(unit)
                if level == "near":
                    np.testing.assert_allclose(np.linalg.norm(np.ptp(points, axis=0)), float(span),
                                               rtol=1e-6, err_msg=name)
                points *= diagonal / float(span)
                yield name, level, ref, bounds(points * factors)


@unittest.skipUnless(archive_path(), "Requires a local retail archive")
class ModelBounds(unittest.TestCase):
    def test_all_studies(self):
        seen = set()
        for name, level, ref, after in audit():
            seen.add((name, level))
            with self.subTest(name=name, level=level):
                self.assertTrue(np.isfinite(after).all())
                self.assertGreater(after[3], 0)
                # Flat retail cards have no thickness to match. Their corner
                # radius may exceed that of a circular replacement by sqrt(2).
                axes = ref[:3] > .001 * max(ref[:3])
                ratio = after[:3][axes] / ref[:3][axes]
                if name in fleet.MIN_IOU:
                    calibrated = name in ("kite", "sable")
                    np.testing.assert_allclose(ratio, 1., atol=.002 if calibrated else .10)
                    self.assertAlmostEqual(ratio[2], 1., delta=.001 if calibrated else .007)
                    self.assertAlmostEqual(after[3] / ref[3], 1., delta=.003 if calibrated else .04)
                else:
                    np.testing.assert_allclose(ratio, 1, atol=.101 if level == "near" else .15)
                    # AABB corners are not necessarily occupied on the new mesh.
                    sparse = name in {"mars_billboard", "credit_crystal", "asteroid_brown"}
                    self.assertLess(abs(after[3] / ref[3] - 1), .30 if sparse else .20)
        self.assertEqual(seen, {(name, level) for name in registry.REGISTRY for level in ("near", "far")})
        self.assertEqual(len(seen), 284)


TARGETS = ("training_mine", "training_beacon", "bora_miner", "merc_piranha",
           "heavy_freighter", "relay", "bora_carrier")
STATIONS = (
    "alpha_starbase", "baron_hajod_station", "bora_station", "cassitor_station",
    "colony_station", "frontier_starbase", "galspan_station", "ganymede_station",
    "mad_pirate_station", "mystery_starbase", "sol_starbase", "starbase_tower",
)
PAIRED_TARGETS = (*STATIONS, "inertial_mine", "power_mine", "gun_platform")


@unittest.skipUnless(os.name == "nt" and archive_path() and (CACHE / sources.ARCHIVE.name).exists(),
                     "Requires Windows, cached x86 compiler inputs and local retail archive")
class TargetDial(unittest.TestCase):
    def test_readback(self):
        with tempfile.TemporaryDirectory() as tmp, probe.retail() as entries:
            work = Path(tmp)
            sources.prepare(work, False)
            env = compiler_environment()
            exe = work / "dial.exe"
            (work / "dial.cpp").write_text(FIXTURE, encoding="ascii")
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
                "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
                "/Iplatform/windows", f"/I{INCLUDE}", f"/I{HERE/'renderer'}", "dial.cpp",
                str(INCLUDE/"drive.cpp"), str(INCLUDE/"scene.cpp"), f"/Fe:{exe}", "/link", *build.LIBRARIES,
            ], cwd=work, env=env, check=True, timeout=180)
            (work / "LabShape.kite").touch()
            data = [project(mesh(entries["CLAW.PAK"], 218))]
            names = ["poseidon"]
            for name in (*TARGETS, *PAIRED_TARGETS):
                (work / world.HULL_FILES[name]).write_bytes(registry.pack_study(name))
                packet = replay(entries, name)[4:]
                # A change of inset lens and offset must preserve the fitted bounds.
                count = 2 if name in PAIRED_TARGETS else 1
                names.extend([name] * count)
                data.extend([packet] * count)
            for name in ("bora_frigate", "valiant_fighter"):
                (work / world.HULL_FILES[name]).write_bytes(registry.pack_study(name))
            names.extend(["bora_frigate"] * 2)
            data.extend([replay(entries, "bora_frigate")[4:]] * 2)
            result = subprocess.run([exe], cwd=work, input=b"".join(data), stdout=subprocess.PIPE,
                                    check=True, text=False, timeout=90)
            renderer, *rows = result.stdout.decode().splitlines()
            print(renderer)
            first_bounds = {}
            for index, (name, row) in enumerate(zip(names, rows, strict=True)):
                with self.subTest(name=name, view="small" if index % 2 else "normal"):
                    owner, replaced, x, y, w, h, pixels, escaped, error, radius_milli = map(int, row.split())
                    fill = max(w / (85 * 4.5), h / (75 * 4.5))
                    print(name, row, f"fill={fill:.1%}")
                    self.assertEqual((escaped, error), (0, 0))
                    if name == "bora_frigate":
                        # The Valiant shares both its materials and physical span.
                        self.assertEqual((owner, replaced), (-1, 0))
                        self.assertGreater(pixels, 0)
                        continue
                    self.assertEqual(replaced, int(name != "poseidon"))
                    self.assertGreater(pixels, 500)
                    # A long hull viewed end-on can occupy a small fraction of its sphere.
                    if name in PAIRED_TARGETS or name == "heavy_freighter":
                        self.assertLessEqual(radius_milli, 32431)
                    if name in PAIRED_TARGETS:
                        self.assertEqual(owner, list(world.HULL_FILES).index(name))
                        bounds_px = (x, y, w, h)
                        baseline = first_bounds.setdefault(name, bounds_px)
                        for actual, expected in zip(bounds_px, baseline, strict=True):
                            self.assertAlmostEqual(actual, expected, delta=2)
                    elif name != "heavy_freighter":
                        self.assertTrue(.3 < fill < .95)
                    tolerance = 9 if name in PAIRED_TARGETS else 45
                    self.assertLess(abs(x - (480 + 49.5 * 4.5)), tolerance)
                    self.assertLess(abs(y - (480 - 406.5) * 4.5), tolerance)


FIXTURE = r"""
#include "hull_context.h"
namespace bolts { void release() {} }

template<class T> T readValue() {
    T value;
    assert(fread(&value,sizeof(T),1,stdin)==1);
    return value;
}

constexpr int width=3840,height=2160;
int main() {
    static_assert(sizeof(void*)==4,"x86 required");
    _setmode(_fileno(stdin),_O_BINARY); setbuf(stdout,nullptr);
    HWND window=CreateWindowA("STATIC","",WS_POPUP,0,0,width,height,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(window);
    PIXELFORMATDESCRIPTOR fmt{};
    fmt.nSize=sizeof(fmt); fmt.nVersion=1;
    fmt.dwFlags=PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL|PFD_DOUBLEBUFFER;
    fmt.iPixelType=PFD_TYPE_RGBA; fmt.cColorBits=32; fmt.cDepthBits=24;
    assert(SetPixelFormat(dc,ChoosePixelFormat(dc,&fmt),&fmt));
    HGLRC context=wglCreateContext(dc);
    assert(context && wglMakeCurrent(dc,context) && scene::api.load());
    printf("x86 WGL %s\n",glGetString(GL_RENDERER));
    Glide.WindowWidth=640; Glide.WindowHeight=480;
    Glide.State.OriginInformation=GR_ORIGIN_UPPER_LEFT;
    Glide.State.DepthBufferMode=GR_DEPTHBUFFER_WBUFFER;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Texture=true;
    presentation::active.wide=true; OpenGL.WindowWidth=2880; OpenGL.WindowHeight=height;
    glViewport(480,0,2880,height);
    glMatrixMode(GL_PROJECTION);
    glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW);
    glEnable(GL_DEPTH_TEST);
    auto& clip=Glide.State;
    clip.ClipMinX=0; clip.ClipMaxX=145;
    clip.ClipMinY=345; clip.ClipMaxY=475;
    for (int target=0;!feof(stdin);++target) {
        unsigned batches;
        if (!fread(&batches,sizeof(batches),1,stdin)) break;
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::replaced;
        while (batches--) {
            materials::Key key{readValue<uint64_t>(),0x4d118319,readValue<unsigned>(),readValue<unsigned>(),5};
            std::vector<TVertexStruct> v(readValue<unsigned>());
            assert(fread(v.data(),sizeof(TVertexStruct),v.size(),stdin)==v.size());
            // Alternate tiny, off-centre observations and normal retail views.
            const float scale=target%2 ? .045f : .25f;
            for (auto& t:v) {
                for (auto p:{&t.ax,&t.bx,&t.cx}) *p=(target%2 ? 28 : 50)+(*p-320)*scale;
                for (auto p:{&t.ay,&t.by,&t.cy}) *p=(target%2 ? 389 : 407)+(*p-240)*scale;
            }
            assert(placement::targetMfd(v.data(),long(v.size())));
            placement::batch(key,v.data(),long(v.size()),true);
            glColor3ub(255,255,255);
            glBegin(GL_TRIANGLES);
            for (const auto& t:v) {
                glVertex2f(t.ax,t.ay); glVertex2f(t.bx,t.by); glVertex2f(t.cx,t.cy);
            }
            glEnd();
            placement::end();
            assert(!glIsEnabled(GL_SCISSOR_TEST));
        }
        registration::Frame pose{};
        const auto& group=placement::scenery;
        int owner=group.fit(pose) ? int(pose.worldIndex) : -1;
        if (group.box.valid() && group.box.right-group.box.left<1 && owner>=0) {
            auto exterior=group;
            exterior.miniature=false;
            assert(!exterior.fit(pose));
            auto fragment=group;
            fragment.triangles=2;
            assert(!fragment.fit(pose));
        }
        placement::present();
        printf("%d %u ",owner,unsigned(placement::replaced-before));
        std::vector<unsigned> pixels(width*height);
        glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
        int left=width,right=0,low=height,high=0,lit=0,escaped=0;
        double radius=0;
        for (int i=0;i<width*height;++i) if (pixels[i]&0xffffff) {
            ++lit;
            const int x=i%width,y=i/width;
            if (x<left) left=x;
            if (x>right) right=x;
            if (y<low) low=y;
            if (y>high) high=y;
            const double u=(x+.5-480)/4.5,v=480-(y+.5)/4.5;
            radius=std::fmax(radius,std::hypot(u-49.5,v-406.5));
            if (u<7 || u>92 || v<369 || v>444) ++escaped;
        }
        printf("%d %d %d %d %d %d %u %d\n",(left+right)/2,(low+high)/2,
               right-left+1,high-low+1,lit,escaped,glGetError(),int(radius*1000+.5));
    }
    placement::release();
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
"""


if __name__ == "__main__":
    for name, level, ref, after in audit():
        print(name, level, *ref, *after)
