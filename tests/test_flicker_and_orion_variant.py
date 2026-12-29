"""Exercise real plate bindings and the SHP1 scratch layer in an x86 WGL context."""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, HERE, INCLUDE, archive_path, driver_tags, mesh, project, tags
from tests.test_world_hulls_runtime import replay
from tests.test_mfd_and_capital_stability import close_pass
from tools.glide import build, fleet_packs, plates, registry, sources, world_packs
from tools.probe import compiler_environment
from tools.studio.ocf_probe import retail


@unittest.skipUnless(os.name == "nt" and archive_path(), "Requires a local retail archive")
class HullContinuity(unittest.TestCase):
    def test_orion_signatures(self):
        with retail() as entries:
            orion = set(tags(entries["ORION.PAK"], 218).values())
            self.assertTrue(orion.isdisjoint(tags(entries["WASP.PAK"], 234).values()))
            keys = {tag for tag, _, _ in orion}
            self.assertTrue(keys.isdisjoint(driver_tags("world_keys.h") | driver_tags("sable.h")))
            self.assertEqual(keys & driver_tags("fleet_hulls.h"), {0xb7777635340881c3})
            self.assertEqual(len(keys & driver_tags("registration.h")), 8)

    @unittest.skipUnless((CACHE/sources.ARCHIVE.name).exists(), "Requires cached Glide headers")
    def test_wgl_continuity(self):
        with tempfile.TemporaryDirectory() as tmp, retail() as entries:
            work = Path(tmp)
            sources.prepare(work, False)
            # Use the actual plate resolver in place of the shared fixture's no-art stub.
            header = (HERE/"renderer/hull_context.h").read_text()
            start = header.index("namespace plates {")
            end = header.index("namespace canopy {", start)
            (work/"replay.cpp").write_text(header[:start] + header[end:] + FIXTURE)
            env = compiler_environment()
            exe = work/"replay.exe"
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
                "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
                "/Iplatform/windows", f"/I{INCLUDE}", "replay.cpp", str(INCLUDE/"drive.cpp"),
                str(INCLUDE/"plates.cpp"), str(INCLUDE/"scene.cpp"), f"/Fe:{exe}", "/link", *build.LIBRARIES,
            ], cwd=work, env=env, check=True, timeout=180)
            (work/"LabShape.kite").touch()
            (work/"LabArt.enabled").touch()
            (work/"LabShape.pack").write_bytes(fleet_packs.pack("kite"))
            (work/"LabArt.pack").write_bytes(plates.pack(plates.bindings(plates.ASSETS.parent/"art/surface-bindings.csv")))
            data = [project(mesh(entries["ORION.PAK"], 218))]
            for name in ("sol_starbase", "bora_miner"):
                (work/world_packs.HULL_FILES[name]).write_bytes(registry.pack_study(name))
                data.append(replay(entries, name)[4:])
            data.append(close_pass(entries, "sol_starbase"))
            name = "mira_vista_shipyard"
            (work/world_packs.HULL_FILES[name]).write_bytes(registry.pack_study(name))
            data.append(replay(entries, name))
            # ILANDBAY alone used to contain every isolated Mira Vista mark.
            from tools.studio import ocf_probe as probe
            import numpy as np
            parts = probe.assemble(entries, world_packs.SOURCES[name])
            t = probe.triangles(parts)
            bay = probe.triangles({k: p for k, p in parts.items() if p["key"] == "ILANDBAY.PAK"})
            x, y, z = (bay-(t.min((0, 1))+t.max((0, 1)))/2).transpose(2, 0, 1)
            depth = np.linalg.norm(np.ptp(t, axis=(0, 1)))*2.6
            q = 1/(depth+.6*x-.8*z)
            projected = np.stack((320+686.21*(.8*x+.6*z)*q, 240-686.21*y*q, q, np.ones_like(q)), -1)
            data.append(struct.pack("<dI", depth, len(bay))+projected.astype("<f4").tobytes())
            for name in ("mira_vista_shipyard", "atlantic_casino", "ganymede_station"):
                (work/world_packs.HULL_FILES[name]).write_bytes(registry.pack_study(name))
                data.append(replay(entries, name))
            subprocess.run([exe], cwd=work, input=b"".join(data), check=True, timeout=90)


FIXTURE = r"""
namespace bolts { void release() {} }
template<class T> T readValue() {
    T value;
    assert(fread(&value,sizeof(T),1,stdin)==1);
    return value;
}

static unsigned exercise(bool orion) {
    std::vector<Batch> batches(readValue<unsigned>());
    Batch* tail=nullptr;
    for (auto& b:batches) {
        b.key={readValue<uint64_t>(),0x4d118319,readValue<unsigned>(),readValue<unsigned>(),5};
        b.triangles.resize(readValue<unsigned>());
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),b.triangles.size(),stdin)==b.triangles.size());
        if (!orion || b.key.tag==0x7e477c88ce53bda3ULL) tail=&b;
    }
    assert(tail);
    unsigned failures=0;
    auto send=[&](Batch& b,bool fragment) {
        auto* v=b.triangles.data();
        long n=fragment ? 1 : long(b.triangles.size());
        placement::batch(b.key,v,n,true);
        if (fragment) {
            // A stock-layer witness outside the SHP1 silhouette. Sample the
            // actual copper nose binding, including its alias and palette.
            TTextureStruct uv{};
            if (orion) {
                assert(plates::mapped(b.key));
                plates::begin(b.key,v,&uv,1,2,true,false);
                glEnable(GL_TEXTURE_2D);
                glTexCoord2f(.5f,.5f);
                glColor3ub(255,255,255);
            } else glColor3ub(255,0,0);
            glRecti(5,5,25,25);
            glDisable(GL_TEXTURE_2D);
            plates::end();
        }
        placement::end();
    };
    for (unsigned i=0;i<4;++i) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        unsigned drawn=placement::replaced,restores=placement::restored;
        if (i!=2) for (auto& b:batches) send(b,false);
        if (i==1) placement::flush();
        if (i==1 || i==2) send(*tail,true);
        placement::present();
        unsigned char rgb[4]{};
        glReadPixels(15,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
        printf("orion=%d frame=%u drawn=%u restored=%u witness=%u,%u,%u\n",orion,i,
               placement::replaced-drawn,placement::restored-restores,rgb[0],rgb[1],rgb[2]);
        if (placement::replaced!=drawn+1 || placement::restored!=restores || rgb[0]) ++failures;
        assert(glGetError()==GL_NO_ERROR);
    }
    if (orion) {
        assert(placement::history.locks.size()==1);
        Vec start=placement::history.locks.front().pose.origin;
        for (unsigned i=1;i<=16;++i) {
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            unsigned before=placement::replaced;
            for (auto& b:batches) {
                if (b.key.tag!=tail->key.tag && b.key.tag!=0xb7777635340881c3ULL) continue;
                for (auto& t:b.triangles) {
                    t.ax+=float(.1*focal*t.az);
                    t.bx+=float(.1*focal*t.bz);
                    t.cx+=float(.1*focal*t.cz);
                }
                send(b,false);
            }
            placement::present();
            assert(placement::replaced==before+1 && glGetError()==GL_NO_ERROR);
            assert(std::fabs(placement::history.locks.front().pose.origin.x-start.x-.1*i)<.01);
        }
    }
    placement::present();
    // No stale submission after an absent frame, even for a mapped skin.
    const unsigned restores=placement::restored;
    send(*tail,true);
    placement::present();
    assert(placement::restored==restores+1 && glGetError()==GL_NO_ERROR);
    return failures;
}

static void clippedStation() {
    const unsigned index=readValue<unsigned>();
    const double x=readValue<double>(), depth=readValue<double>();
    std::vector<TVertexStruct> full(readValue<unsigned>()), sparse(readValue<unsigned>());
    for (auto v:{&full,&sparse}) assert(fread(v->data(),sizeof(TVertexStruct),v->size(),stdin)==v->size());
    materials::Key key{};
    for (const auto& s:world_hulls::surfaces) {
        world_hulls::Group group;
        group.owners=s.owners;
        if (group.resolve()==int(index)) key={s.tag,123,s.width,s.height,5};
    }
    assert(key.tag && sparse.size()>=2);
    for (unsigned i=0;i<=16;++i) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const unsigned before=placement::replaced, restores=placement::restored;
        auto v=i ? sparse : full;
        if (i) v.resize(2);
        for (auto& t:v) {
            t.ax+=float(i*.001*depth*focal*t.az);
            t.bx+=float(i*.001*depth*focal*t.bz);
            t.cx+=float(i*.001*depth*focal*t.cz);
            placement::batch(key,&t,1,true);
            placement::end();
            TVertexStruct sprite{40,40,.01f,1,60,40,.01f,1,40,60,.01f,1};
            TVertexStruct sprites[12];
            for (auto& s:sprites) s=sprite;
            OpenGL.Blend=true;
            Glide.State.DepthBufferWritting=false;
            placement::batch({},sprites,12,false);
            assert(scene::backBuffer());
            placement::end();
            Glide.State.DepthBufferWritting=true;
            OpenGL.Blend=false;
        }
        placement::present();
        assert(placement::replaced==before+1 && placement::restored==restores);
        assert(placement::history.locks.size()==1 && glGetError()==GL_NO_ERROR);
        assert(std::fabs(placement::history.locks.front().pose.origin.x-x-i*.001*depth)<.0001*depth);
    }
    // A complete rigid hub can be visible from inside the launch volume.
    // The staged runway must survive, even if a previous exterior was drawn.
    const auto before=placement::replaced, restores=placement::restored;
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    for (auto& t:full) {
        auto approach=[&](float& x,float& y,float& q) {
            const double ratio=1/(1-(depth-1050)*q);
            x=float(320+(x-320)*ratio); y=float(240+(y-240)*ratio); q=float(q*ratio);
        };
        approach(t.ax,t.ay,t.az); approach(t.bx,t.by,t.bz); approach(t.cx,t.cy,t.cz);
    }
    placement::batch(key,full.data(),long(full.size()),true);
    glColor3ub(255,0,0); glRecti(0,0,640,480);
    placement::end();
    Frame inside{};
    assert(placement::scenery.fit(inside) && std::fabs(inside.origin.z+1050)<1);
    placement::present();
    unsigned char rgb[4]{};
    glReadPixels(15,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
    assert(placement::replaced==before && placement::restored==restores+1 && rgb[0]==255);
}

static void shipyardPan() {
    const unsigned index=readValue<unsigned>();
    std::vector<Batch> batches(readValue<unsigned>());
    for (auto& b:batches) {
        b.key={readValue<uint64_t>(),123,readValue<unsigned>(),readValue<unsigned>(),5};
        b.triangles.resize(readValue<unsigned>());
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),b.triangles.size(),stdin)==b.triangles.size());
    }
    const double depth=readValue<double>();
    std::vector<TVertexStruct> bay(readValue<unsigned>());
    assert(fread(bay.data(),sizeof(TVertexStruct),bay.size(),stdin)==bay.size());
    // Alternate draw order and move the left wing through the clip boundary.
    // End with just the shared bay, then add a yard-specific material.
    const materials::Key bayKey{0x248b4f9a48c7c427ULL,123,128,128,5};
    for (int frame=0;frame<=11;++frame) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::replaced, restores=placement::restored;
        const bool partial=frame>=10;
        const double dx=partial ? 0 : (frame-9)*30*depth/focal;
        if (partial) {
            placement::batch(bayKey,bay.data(),long(bay.size()),true);
            glColor3ub(255,0,0); glRecti(0,0,640,480);
            placement::end();
        }
        for (unsigned i=0;i<batches.size();++i) {
            if (frame==10) break;
            const auto& b=batches[frame%2 ? batches.size()-1-i : i];
            if (partial) {
                world_hulls::Group probe;
                probe.owners=world_hulls::identify(b.key)->owners;
                if (probe.resolve()!=int(index)) continue;
            }
            auto v=b.triangles;
            if (partial) v.resize(1);
            for (auto& t:v) {
                t.ax+=float(dx*focal*t.az);
                t.bx+=float(dx*focal*t.bz);
                t.cx+=float(dx*focal*t.cz);
            }
            placement::batch(b.key,v.data(),long(v.size()),true);
            glColor3ub(255,0,0); glRecti(0,0,640,480);
            placement::end();
            if (partial) break;
        }
        Frame pose{};
        const auto& group=placement::scenery;
        assert(group.resolve()==(frame==10 ? -1 : int(index)));
        assert(group.fit(pose)==!partial);
        if (!partial) {
            assert(pose.worldIndex==index && (pose.origin-Vec{dx,0,-depth}).length()<4);
            assert(std::fabs(pose.across.x-.8)<.003 && pose.up.y>.999);
        }
        placement::present();
        unsigned char rgb[4]{};
        glReadPixels(620,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,rgb);
        assert(placement::replaced==before+!partial && placement::restored==restores+partial);
        assert(rgb[0]==(partial ? 255 : 0) && glGetError()==GL_NO_ERROR);
    }
}

static void splitStation() {
    const unsigned index=readValue<unsigned>();
    const auto& g=world_hulls::geometry[index];
    std::vector<Batch> batches(readValue<unsigned>());
    for (auto& b:batches) {
        b.key={readValue<uint64_t>(),123,readValue<unsigned>(),readValue<unsigned>(),5};
        b.triangles.resize(readValue<unsigned>());
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),b.triangles.size(),stdin)==b.triangles.size());
    }
    const double depth=2.6*g.span;
    enum { Full, Prefix, Repeat, Sparse, Duplicate, Lost, Reacquire, Remap, Displaced, NearFull, NearSparse };
    for (int frame=Full;frame<=(g.repeated ? NearSparse : Displaced);++frame) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::replaced,restores=placement::restored;
        // Rotate in screen space and truck the camera between observations.
        // At this depth the yawed yard's near packet bounds project to
        // ~6483 px at 2160p. Exercise both a valid and a partial close view.
        const bool close=frame>=NearFull;
        const double angle=close ? 0 : .04*frame,dx=close ? 0 : (frame-3)*.035*g.span;
        const double distance=close ? .58228*g.span : depth;
        auto send=[&](const Batch& b,bool sparse,bool fragment=false,bool unknown=false) {
            auto key=b.key;
            if (frame%2) key.palette=456;
            if (unknown) key.tag=1;
            std::vector<TVertexStruct> v;
            for (auto t:b.triangles) {
                auto move=[&](float& x,float& y,float& q) {
                    double ratio=1/(1-(depth-distance)*q);
                    double a=(x-320)*ratio,c=(240-y)*ratio;
                    q=float(q*ratio);
                    x=float(320+a*cos(angle)-c*sin(angle)+dx*focal*q);
                    y=float(240-a*sin(angle)-c*cos(angle));
                    return world_hulls::Group::interior(x,y);
                };
                if (!move(t.ax,t.ay,t.az) || !move(t.bx,t.by,t.bz) || !move(t.cx,t.cy,t.cz)) continue;
                if (sparse || frame==Displaced) {
                    // Preserve the landmark solution but remove the rest of
                    // the structure or move it to a different camera pose.
                    world_hulls::Landmarks probe;
                    probe.observe(g,probe.camera(t.ax,t.ay,t.az),probe.camera(t.bx,t.by,t.bz),
                                  probe.camera(t.cx,t.cy,t.cz));
                    if (!probe.matched) {
                        if (sparse && !v.empty()) continue;
                        if (frame==Displaced) {
                            t.ay+=float(.29*g.span*focal*t.az);
                            t.by+=float(.29*g.span*focal*t.bz);
                            t.cy+=float(.29*g.span*focal*t.cz);
                        }
                    }
                }
                v.push_back(t);
                if (fragment) break;
            }
            if (v.empty()) return;
            placement::batch(key,v.data(),long(v.size()),true);
            if (!unknown) { glColor3ub(255,0,0); glRecti(0,0,640,480); }
            placement::end();
        };
        if (frame==Prefix) { send(batches.front(),false,true); placement::flush(); }
        // An unrecognized index remap left the stock assembly on the live buffer.
        if (frame==Remap) for (const auto& b:batches) send(b,false,false,true);
        for (unsigned i=0;i<batches.size();++i) {
            const auto& b=batches[frame%2 ? batches.size()-1-i : i];
            send(b,frame==Sparse || frame==NearSparse);
            if (frame==Duplicate) send(b,false);
        }
        Frame pose{};
        const auto& group=placement::scenery;
        assert(group.fit(pose) && pose.worldIndex==index);
        assert((pose.origin-Vec{dx,0,-distance}).length()<.002*g.span);
        assert(std::fabs(pose.up.x+sin(angle))<.005);
        if (frame==Repeat) {
            placement::flush();
            for (const auto& b:batches) send(b,false);
            placement::flush();
            send(batches.back(),false,true);
        }
        if (frame==Lost) {
            // A fragment on a new frame must not replay the preceding pose.
            placement::present();
            assert(placement::replaced==before+1);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            send(batches.front(),false,true);
        }
        placement::present();
        unsigned char pixel[4]{};
        glReadPixels(15,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        printf("%s frame=%d draws=%u restores=%u witness=%u\n",world_hulls::profiles[index].label,
               frame,placement::replaced-before,placement::restored-restores,pixel[0]);
        const bool stock=frame==Prefix || frame==Sparse || frame==Lost ||
                         frame==Remap || frame==Displaced || frame==NearSparse;
        assert(placement::replaced==before+(!stock || frame==Lost));
        assert(placement::restored==restores+stock+(frame==Prefix));
        assert(pixel[0]==(stock ? 255 : 0));
        if (!stock) {
            std::vector<unsigned> pixels(640*480);
            glReadPixels(0,0,640,480,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
            unsigned lit=0;
            for (auto color:pixels) if (color&0xffffff) ++lit;
            assert(lit>100);
        }
        assert(glGetError()==GL_NO_ERROR);
    }
}

int main() {
    static_assert(sizeof(void*)==4,"requires x86");
    _setmode(_fileno(stdin),_O_BINARY); setbuf(stdout,nullptr);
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
    OpenGL.SClampMode=OpenGL.TClampMode=GL_REPEAT;
    glViewport(0,0,640,480);
    glMatrixMode(GL_PROJECTION); glOrtho(0,640,480,0,-1,1);
    glMatrixMode(GL_MODELVIEW); glEnable(GL_DEPTH_TEST);
    plates::present();
    assert(plates::enabled());
    unsigned failures=exercise(true);
    failures+=exercise(false);
    failures+=exercise(false);
    clippedStation();
    shipyardPan();
    for (unsigned i=0;i<3;++i) splitStation();
    placement::release(); plates::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr); wglDeleteContext(context);
    ReleaseDC(window,dc); DestroyWindow(window);
    return failures ? 1 : 0;
}
"""
