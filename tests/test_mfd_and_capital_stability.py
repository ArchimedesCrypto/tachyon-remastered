"""In-memory x86 WGL replay. No retail geometry or pixels are written to disk."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, HERE, INCLUDE, archive_path, mesh, project, retail
from tests.test_world_hulls_runtime import replay
from tools.glide import build, registry, sources, world_packs as world
from tools.probe import compiler_environment


def close_pass(entries, name):
    import numpy as np

    source = world.SOURCES[name]
    t = world.reference(entries, source)
    t -= (t.min((0, 1)) + t.max((0, 1))) / 2
    faces, span, marks = world.landmarks(entries, source)
    depth = t[:, :, 2].max() * 13 / 11
    x = 320 * depth / 686.21
    if name == "sol_starbase":
        x, depth = 0, span * 2

    def screen(points):
        q = 1 / (depth - points[:, :, 2])
        u = 320 + 686.21 * (points[:, :, 0] + x) * q
        v = 240 - 686.21 * points[:, :, 1] * q
        return np.stack((u, v, q, np.ones_like(q)), axis=-1).astype("<f4")

    # Keep a sparse set of intact landmarks for the heavily culled frames.
    edges = np.sort(np.linalg.norm(t - np.roll(t, 1, axis=1), axis=2), axis=1)
    signatures = np.rint(edges * 50000 / span).astype(int)
    wanted = {tuple(row[:3]) for row in marks}
    keep = np.array([tuple(row) in wanted for row in signatures])
    u, v, q, _ = screen(t).transpose(2, 0, 1)
    keep &= ((u > 2) & (u < 638) & (v > 2) & (v < 478)).all(1)
    sparse = screen(t[keep])
    assert len(sparse) >= 5
    full = sparse
    if name == "sol_starbase":
        from itertools import combinations
        centers = t[keep].mean(1)

        def area(indices):
            a, b, c = centers[list(indices)]
            return np.linalg.norm(np.cross(b-a, c-a))

        sparse = full[list(max(combinations(range(len(full)), 3), key=area))]
    if name == "bora_carrier":
        assert .49 < (u > 640).mean() < .55
        assert abs(q.max() / q.min() - 12) < .001
        # Simulate clipping splits on edge faces without losing intact marks.
        split = (u > 640).any(1) & (u < 640).any(1)
        a, b = t[split].copy(), t[split].copy()
        a[:, 0] = b[:, 1] = (a[:, 0] + b[:, 1]) / 2
        full = screen(np.concatenate([t[~split], a, b]))
        assert faces < len(full) <= 2 * faces
    return (struct.pack("<IddII", list(world.HULL_FILES).index(name), x, depth,
                        len(full), len(sparse)) + full.tobytes() + sparse.tobytes())


@unittest.skipUnless(os.name == "nt" and archive_path() and (CACHE/sources.ARCHIVE.name).exists(),
                     "Requires Windows, cached x86 inputs and local retail archive")
class Stability(unittest.TestCase):
    def test_x86_wgl(self):
        from tools.studio.ocf_probe import retail as archive
        with tempfile.TemporaryDirectory() as tmp, archive() as entries:
            work = Path(tmp)
            sources.prepare(work, False)
            env = compiler_environment()
            exe = work/"stability.exe"
            (work/"stability.cpp").write_text(FIXTURE, encoding="ascii")
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
                "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
                "/Iplatform/windows", f"/I{INCLUDE}", f"/I{HERE/'renderer'}", "stability.cpp",
                str(INCLUDE/"drive.cpp"), str(INCLUDE/"scene.cpp"), f"/Fe:{exe}", "/link", *build.LIBRARIES,
            ], cwd=work, env=env, check=True, timeout=180)
            (work/"LabShape.kite").touch()
            data = [project(mesh(entries["ORION.PAK"], 218)), project(mesh(entries["WASP.PAK"], 234))]
            data.extend(map(project, retail(archive_path())))
            for name in ("bora_carrier", "alpha_starbase"):
                (work/world.HULL_FILES[name]).write_bytes(registry._pack(name)[0])
                data.append(replay(entries, name)[4:])
            (work/world.HULL_FILES["sol_starbase"]).write_bytes(registry._pack("sol_starbase")[0])
            for name in ("bora_carrier", "alpha_starbase", "sol_starbase"):
                data.append(close_pass(entries, name))
            for name in ("nav_buoy", "bora_miner", "relay", "accelerator_ring", "sol_starbase",
                         "ganymede_station", "asteroid_brown", "training_mine", "merc_piranha", "relay"):
                (work/world.HULL_FILES[name]).write_bytes(registry._pack(name)[0])
                data.append(replay(entries, name))
            subprocess.run([exe], cwd=work, input=b"".join(data), check=True, timeout=90)


FIXTURE = r"""
#include "hull_context.h"
namespace bolts { void release() {} }

template<class T> T readValue() {
    T value;
    assert(fread(&value,sizeof(T),1,stdin)==1);
    return value;
}

constexpr int width=3840,height=2160;
static void miniature(bool world) {
    auto& clip=Glide.State;
    clip.ClipMinX=0; clip.ClipMaxX=145;
    clip.ClipMinY=345; clip.ClipMaxY=475;
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    unsigned n=readValue<unsigned>();
    assert(n);
    const auto before=placement::replaced;
    for (unsigned i=0;i<n;++i) {
        materials::Key key{readValue<uint64_t>(),0x4d118319,readValue<unsigned>(),readValue<unsigned>(),5};
        std::vector<TVertexStruct> v(readValue<unsigned>());
        assert(fread(v.data(),sizeof(TVertexStruct),v.size(),stdin)==v.size());
        for (auto& t:v) {
            for (auto p:{&t.ax,&t.bx,&t.cx}) *p=55+(*p-320)*.25f;
            for (auto p:{&t.ay,&t.by,&t.cy}) *p=415+(*p-240)*.25f;
        }
        assert(placement::targetMfd(v.data(),long(v.size())));
        const auto saved=v.back().cx;
        v.back().cx=171;
        assert(!placement::targetMfd(v.data(),long(v.size())));
        v.back().cx=saved;
        clip.ClipMaxX=640; clip.ClipMinY=0; clip.ClipMaxY=480;
        assert(!placement::targetMfd(v.data(),long(v.size())));
        clip.ClipMaxX=145; clip.ClipMinY=345; clip.ClipMaxY=475;
        placement::batch(key,v.data(),long(v.size()),true);
        if (world) assert(placement::staged && placement::scenery.miniature);
        else assert(!placement::staged && !placement::candidate.batches &&
               !placement::scenery.triangles && !placement::exterior.palette);
        // Leave scissor off so any bleed is visible in the readback.
        glColor3ub(255,255,255);
        glBegin(GL_TRIANGLES);
        for (const auto& t:v) {
            glVertex2f(t.ax,t.ay); glVertex2f(t.bx,t.by); glVertex2f(t.cx,t.cy);
        }
        glEnd();
        placement::end();
    }
    placement::present();
    assert(before+unsigned(world)==placement::replaced);
    std::vector<unsigned> pixels(width*height);
    glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
    unsigned lit=0;
    for (int i=0;i<width*height;++i) if (pixels[i]&0xffffff) {
        ++lit;
        const double x=(i%width+.5-480)/4.5, y=480-(i/width+.5)/4.5;
        if (world) assert(x>=7 && x<=92 && y>=369 && y<=444);
        assert(x>=0 && x<=145 && y>=345 && y<=475);
    }
    assert(lit>100 && glGetError()==GL_NO_ERROR);
}

static void capital(bool station,bool sol=false) {
    const unsigned index=readValue<unsigned>();
    const double x=readValue<double>(), depth=readValue<double>();
    std::vector<TVertexStruct> full(readValue<unsigned>()), sparse(readValue<unsigned>());
    for (auto v:{&full,&sparse}) assert(fread(v->data(),sizeof(TVertexStruct),v->size(),stdin)==v->size());
    const auto& g=world_hulls::geometry[index];
    materials::Key key{}, unique{};
    for (const auto& s:world_hulls::surfaces) {
        world_hulls::Group probe;
        probe.owners=s.owners;
        if (!s.owners.has(index)) continue;
        if (probe.resolve()==int(index)) unique={s.tag,123,s.width,s.height,5};
        if (!key.tag && (probe.resolve()<0)==station) key={s.tag,123,s.width,s.height,5};
    }
    assert(key.tag && unique.tag);
    for (unsigned frame=0;frame<8;++frame) {
        auto v=frame%2 ? sparse : full;
        const double dx=(int(frame)-4)*depth*.001;
        for (auto& t:v) {
            t.ax+=float(focal*dx*t.az);
            t.bx+=float(focal*dx*t.bz);
            t.cx+=float(focal*dx*t.cz);
        }
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::replaced, restored=placement::restored;
        for (unsigned i=0;i<v.size();) {
            unsigned n=i ? 1000 : 2;
            if (n>v.size()-i) n=unsigned(v.size()-i);
            placement::batch(key,v.data()+i,n,true);
            glColor3ub(255,0,0); glRecti(0,0,640,480);
            placement::end();
            i+=n;
            if (i==2) {
                TVertexStruct sprite{40,40,.01f,1,60,40,.01f,1,40,60,.01f,1};
                OpenGL.Blend=true;
                Glide.State.DepthBufferWritting=false;
                placement::batch({},&sprite,1,false);
                assert(scene::backBuffer() && placement::scenery.triangles==2);
                placement::end();
                Glide.State.DepthBufferWritting=true;
                OpenGL.Blend=false;
            }
        }
        auto& group=placement::scenery;
        assert(group.triangles==v.size());
        if (sol) {
            assert(group.resolve()<0);
            if (frame%2) {
                Frame ambiguous{};
                assert(!group.fit(ambiguous));
            }
            placement::batch(unique,v.data(),1,true);
            placement::end();
            assert(group.resolve()==int(index));
            if (frame%2) {
                assert(group.matched==3);
                auto inconsistent=group;
                inconsistent.matches[0].camera.x+=.1*g.span;
                Frame invalid{};
                assert(!inconsistent.fit(invalid));
            }
        } else if (station) {
            assert(group.resolve()<0 && (group.hi-group.lo).length()<.65*g.span);
            // A late, unambiguous texture must keep earlier landmarks.
            if (frame%2) {
                placement::batch(unique,v.data(),1,true);
                placement::end();
                assert(group.resolve()==int(index) && group.matched>=4);
            }
        } else {
            if (!(frame%2)) {
                assert(group.triangles>g.faces && group.box.right==640);
                assert(std::fabs(group.box.nearQ/group.box.farQ-12)<.001);
            }
            assert(group.matched>=5);
            group.matches[frame%group.matched].camera.x+=g.span*.1;
            auto invalid=group;
            Frame rejected{};
            invalid.nearest=41*invalid.farthest;
            assert(!invalid.fit(rejected));
            invalid=group;
            invalid.triangles=2*g.faces+1;
            assert(!invalid.fit(rejected));
            assert(!invalid.point(0,0,0) && !invalid.point(NAN,0,1) && !invalid.point(0,0,INFINITY));
        }
        Frame pose{};
        assert(group.fit(pose) && pose.worldIndex==index);
        assert((pose.origin-Vec{x+dx,0,-depth}).length()<.002*g.span);
        assert(pose.across.x>.999 && pose.up.y>.999 && pose.forward.z>.999);
        placement::present();
        assert(placement::replaced==before+1 && placement::restored==restored);
        assert(worldStudies[index].ready && worldStudies[index].previous[0]==0);
        std::vector<float> z(width*height);
        glReadPixels(0,0,width,height,GL_DEPTH_COMPONENT,GL_FLOAT,z.data());
        unsigned drawn=0;
        for (float d:z) if (d<1) ++drawn;
        assert(drawn>100 && drawn<z.size() && glGetError()==GL_NO_ERROR);
    }
    printf("%s 8/8 close frames replaced\n",world_hulls::profiles[index].label);
}

static void flight(unsigned number) {
    const unsigned index=readValue<unsigned>();
    const auto& profile=world_hulls::profiles[index];
    std::vector<Batch> batches(readValue<unsigned>());
    Box box;
    for (auto& b:batches) {
        b.key={readValue<uint64_t>(),123,readValue<unsigned>(),readValue<unsigned>(),5};
        b.triangles.resize(readValue<unsigned>());
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),b.triangles.size(),stdin)==b.triangles.size());
        for (auto& t:b.triangles) {
            box.add(t.ax,t.ay,t.az); box.add(t.bx,t.by,t.bz); box.add(t.cx,t.cy,t.cz);
        }
    }
    const bool inset=number<3, rings=number==3;
    const unsigned instances=rings ? 32 : 1;
    canopy::inCockpit=inset;
    const double scale=60/std::fmax(box.right-box.left,box.bottom-box.top);
    for (auto& b:batches) {
        std::vector<TVertexStruct> live;
        for (unsigned i=0;i<instances;++i) for (auto t:b.triangles) {
            auto transform=[&](float& x,float& y,float& q) {
                if (inset) {
                    x=float(50+scale*(x-(box.left+box.right)/2));
                    y=float(406+scale*(y-(box.top+box.bottom)/2));
                } else if (rings) {
                    const double newQ=1/(1./q+80*i);
                    x=float(320+(x-320)*newQ/q);
                    y=float(240+(y-240)*newQ/q);
                    q=float(newQ);
                }
            };
            transform(t.ax,t.ay,t.az); transform(t.bx,t.by,t.bz); transform(t.cx,t.cy,t.cz);
            live.push_back(t);
        }
        b.triangles.swap(live);
    }
    auto render=[&](bool partial,bool expect) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::replaced, restored=placement::restored;
        const auto held=placement::worldStats.held;
        bool submitted=false;
        for (auto& b:batches) {
            auto* v=b.triangles.data();
            long n=long(b.triangles.size());
            if (partial) {
                assert(world_hulls::identify(b.key)->owners.has(index));
                n=1;
            }
            if (inset) assert(placement::targetMfd(v,n)==canopy::inCockpit);
            placement::batch(b.key,v,n,true);
            assert(placement::staged);
            glColor3ub(255,0,0);
            glRecti(0,0,640,480);
            placement::end();
            submitted=true;
            if (partial) break;
        }
        assert(submitted);
        placement::present();
        if (placement::replaced!=before+(expect ? instances : 0))
            printf("partial=%d instances drawn=%u restored=%u expected=%d\n",int(partial),
                   placement::replaced-before,placement::restored-restored,int(expect));
        assert(placement::replaced==before+(expect ? instances : 0));
        assert(placement::restored==restored+!expect);
        assert(placement::worldStats.held==held+unsigned(partial && expect));
        assert(!glIsEnabled(GL_SCISSOR_TEST) && glGetError()==GL_NO_ERROR);
        unsigned pixel=0;
        glReadPixels(500,20,1,1,GL_RGBA,GL_UNSIGNED_BYTE,&pixel);
        assert((pixel&0xffffff)==(expect ? 0 : 255));
        if (expect && (inset || partial)) {
            std::vector<unsigned> rgb(width*height);
            glReadPixels(0,0,width,height,GL_RGBA,GL_UNSIGNED_BYTE,rgb.data());
            unsigned lit=0;
            for (int i=0;i<width*height;++i) if (rgb[i]&0xffffff) {
                ++lit;
                if (inset) {
                    const double x=(i%width+.5-480)/4.5,y=480-(i/width+.5)/4.5;
                    assert(x>=7 && x<=92 && y>=369 && y<=444);
                    // Normalized projection uses the inset, independent of
                    // the 60-unit input silhouette used to identify the pass.
                    assert(x>=10 && x<=89 && y>=372 && y<=441);
                }
            }
            assert(lit>100);
        }
    };
    printf("Flight %s instances=%u inset=%d\n",profile.label,instances,int(inset));
    render(false,true);
    canopy::inCockpit=false;
    if (!rings) {
        if (inset) {
            // No previous world pose may be borrowed from the target camera.
            render(true,false);
            return;
        }
        // The Ganymede kit shares its platform with Atlantic. One triangle
        // must restore immediately, even after a complete wide exterior.
        const bool sharedStation=!std::strcmp(profile.label,"ganymede_station");
        for (unsigned i=0;i<10;++i) render(true,!sharedStation);
        render(true,false);
        render(false,true);
        placement::present();
        render(true,false);
        printf("%s %u held frames, clean expiration and reacquisition\n",profile.label,sharedStation ? 0 : 10);
    }
}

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
    for (int i=0;i<13;++i) miniature(i>=11);
    printf("13 miniatures, zero pixels outside MFD\n");
    Glide.State.ClipMaxX=640; Glide.State.ClipMinY=0; Glide.State.ClipMaxY=480;
    capital(false);
    capital(true);
    capital(true,true);
    for (unsigned i=0;i<10;++i) flight(i);
    placement::release();
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(context);
    ReleaseDC(window,dc);
    DestroyWindow(window);
}
"""
