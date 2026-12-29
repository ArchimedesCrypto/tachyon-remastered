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
            for name in ("mira_vista_shipyard", "ganymede_station", "atlantic_casino"):
                data.append(replay(entries, name, by_module=True))
            data.append(replay(entries, "atlantic_casino", source="SHIPYRD3.OCF", by_module=True))
            # The logical flight camera can reverse handedness. Cull in
            # screen space after transforming the complete retail assembly.
            for name, origin, up, forward in (
                ("mira_vista_shipyard", (-560, 115, -2800), (0, 1, 0), (-.825, 0, -.565)),
                ("ganymede_station", (-300, 780, -2350), (0, .875, .484), (-.428, -.437, .791)),
            ):
                across = np.cross(forward, up)
                across /= np.linalg.norm(across)
                up = np.array(up) / np.linalg.norm(up)
                axes = np.array([across, up, np.cross(up, across)])
                data.append(np.array([origin, *axes], "<f8").tobytes())
                # Keep the deck and landing bays at full detail, the hub
                # at middle detail and the smaller modules at far detail.
                levels = {path.upper(): 2 for _, (_, path, *_) in
                          probe.config(entries[world_packs.SOURCES[name]])["PAKS"]
                          if entries[path.upper()].fields(44, "I")[0] >= 3}
                levels["INODE2.PAK"] = 1
                levels.pop("ILANDBAY.PAK")
                levels.pop("ILPLTFR2.PAK", None)
                data.append(replay(entries, name, by_module=True, view=(axes, origin), levels=levels))
            packet = b"".join(data)
            for setting in ("0", "1"):
                if setting == "1":
                    (work/"LabOrion.trace").touch()
                subprocess.run([exe], cwd=work, input=packet, check=True, timeout=90,
                               env={**os.environ, "TACHYON_STATION_TRACE": setting})


FIXTURE = r"""
namespace bolts { void release() {} }
template<class T> T readValue() {
    T value;
    assert(fread(&value,sizeof(T),1,stdin)==1);
    return value;
}

static void windowsFlight(const std::vector<Batch>& batches) {
    constexpr unsigned windows=0x52ce5c3b, flight=0x4d118319;
    const materials::Key nose{0x7e477c88ce53bda3ULL,windows,16,32,5};
    const materials::Key motor{0xb7777635340881c3ULL,windows,32,32,5};
    TVertexStruct t{30,360,.02f,1,50,360,.02f,1,30,380,.02f,1};
    auto send=[&](materials::Key k) {
        placement::batch(k,&t,1,true);
        placement::end();
    };
    const auto before=placement::replaced;
    for (auto k:{materials::Key{nose.tag,0,16,32,5},
                 materials::Key{nose.tag,windows,32,16,5},
                 materials::Key{nose.tag,windows,16,32,11},
                 materials::Key{1,windows,16,32,5},
                 materials::Key{0xeb18788d1ed4c0abULL,windows,16,16,5}}) {
        send(k);
        assert(!placement::candidate.batches && !placement::staged);
    }
    for (const auto& part:canopy::parts) {
        send({part.tag,windows,part.width,part.height,5});
        assert(!placement::candidate.batches);
    }
    for (auto tag:{0x2bf3e6d51ff9ed13ULL,0xf6ddca9943f41eabULL})
        assert(placement::flightKey({tag,windows,16,16,5},1,true).palette==flight);
    for (unsigned palette:{0x7399935cu,windows+1}) {
        plates::shipyardFrame()=true;
        send({nose.tag,palette,16,32,5});
        assert(placement::candidate.batches==1 && placement::candidateSourcePalette==palette);
        placement::present();
        plates::shipyardFrame()=false;
    }
    canopy::inCockpit=true;
    send(nose);
    canopy::inCockpit=false;
    assert(!placement::candidate.batches && !placement::staged);
    placement::present();

    // The shared engine alone cannot identify a fighter. The fleet
    // material can arrive before or after it on the same raw palette.
    const materials::Key fleetKey{0x57d6a27ff3a02014ULL,windows,64,16,5};
    for (bool first:{true,false}) {
        send(first ? motor : fleetKey);
        send(first ? fleetKey : motor);
        assert(!placement::candidate.batches && placement::exterior.palette==windows &&
               placement::exterior.owners==1 && placement::exterior.envelope.points==6);
        placement::present();
    }
    send(motor);
    send({fleetKey.tag,flight,64,16,5});
    assert(!placement::exterior.palette);
    placement::present();
    // Distinct flight uploads cannot donate landmarks to one another.
    for (bool windowsFirst:{true,false}) {
        send({nose.tag,windowsFirst ? windows : flight,16,32,5});
        assert(placement::candidate.batches==1);
        send({motor.tag,windowsFirst ? flight : windows,32,32,5});
        assert(placement::rejected && !placement::candidate.batches && !placement::staged);
        placement::present();
    }
    assert(placement::replaced==before);

    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    unsigned staged=0;
    for (const auto& b:batches) {
        auto k=b.key;
        // Two canonical bindings were absent from the Windows survey.
        if (k.tag==0x1dede9ff6a2433dfULL || k.tag==0xeb18788d1ed4c0abULL) continue;
        k.palette=windows;
        placement::batch(k,b.triangles.data(),long(b.triangles.size()),true);
        assert(k.palette==windows && !plates::mapped(k));
        assert(placement::staged && placement::candidate.palette==flight);
        placement::end();
        ++staged;
    }
    assert(placement::candidate.batches==staged);
    placement::flush();
    assert(placement::replaced==before+1 && placement::live.hull==Hull::Kite &&
           placement::livePalette==flight);

    // Exercise the actual effect path with synthetic points at the fitted
    // drive. The alternate campaign halo and malformed passes stay retail.
    OpenGL.Blend=true;
    Glide.State.DepthBufferWritting=false;
    const auto src=OpenGL.SrcBlend, dst=OpenGL.DstBlend;
    OpenGL.SrcBlend=GL_SRC_ALPHA;
    OpenGL.DstBlend=GL_ONE;
    const auto& pose=placement::live;
    auto light=[&](uint64_t tag,unsigned size,long n,double length) {
        materials::Key key{tag,windows,size,size,5};
        const Vec a=drive::reference(pose), b=a+pose.across*1.4, c=a-pose.forward*length;
        auto x=[](Vec p) { return float(centerX-focal*p.x/p.z); };
        auto y=[](Vec p) { return float(centerY+focal*p.y/p.z); };
        TVertexStruct tri{x(a),y(a),float(-1/a.z),1,x(b),y(b),float(-1/b.z),1,
                          x(c),y(c),float(-1/c.z),1};
        std::vector<TVertexStruct> v(n,tri);
        const TColorStruct white{1,1,1,1,1,1,1,1,1,1,1,1};
        std::vector<TColorStruct> colors(n,white);
        return placement::effect(key,v.data(),colors.data(),n);
    };
    assert(!light(0x3a4c1538bcc4cddeULL,64,16,1));
    assert(!light(0x79babb1c74271c2eULL,32,16,1));
    assert(!light(0x79babb1c74271c2eULL,64,15,1));
    assert(light(0x79babb1c74271c2eULL,64,16,1));
    assert(light(0x36b58b65c19a3e25ULL,32,24,1));
    assert(!light(0x8d91e5450354201cULL,64,32,1));
    assert(light(0x8d91e5450354201cULL,64,32,5));
    OpenGL.SrcBlend=src;
    OpenGL.DstBlend=dst;
    Glide.State.DepthBufferWritting=true;
    OpenGL.Blend=false;
    placement::present();
    placement::present();

    // Delay the nose until after two distant relay surfaces and the
    // Windows dust pair. A second frame omits it despite a recent lock.
    const bool tracing=GetFileAttributesA("LabOrion.trace")!=INVALID_FILE_ATTRIBUTES;
    for (unsigned trial=0;trial<3;++trial) {
        const bool complete=trial==0, overlap=trial==2;
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto drawn=placement::replaced, restored=placement::restored;
        auto submit=[&](const Batch& b) {
            auto k=b.key;
            k.palette=windows;
            placement::batch(k,b.triangles.data(),long(b.triangles.size()),true);
            placement::end();
        };
        auto late=[&](uint64_t tag) {
            return tag==nose.tag || tag==0xc3dfa748604f1401ULL || tag==0xc5aff3a0c8907177ULL ||
                   tag==0x78fc2876d4907f3bULL || tag==0x5e8d0d20f063ceadULL;
        };
        for (const auto& b:batches)
            if (!late(b.key.tag) && b.key.tag!=0x1dede9ff6a2433dfULL &&
                b.key.tag!=0xeb18788d1ed4c0abULL) submit(b);
        const auto prefix=placement::candidate.batches;
        t.az=t.bz=t.cz=.00022f;
        send({0x980fb6d3514b59beULL,0x1b961449,16,8,5});
        send({0xd83d683bde53aca3ULL,0x1b961449,16,4,5});
        assert(placement::orionGaps==orion::Relay && !placement::scenery.triangles);
        t.az=t.bz=t.cz=overlap ? float(placement::candidate.envelope.q0) : .07f;
        OpenGL.Blend=true;
        OpenGL.SrcBlend=GL_SRC_ALPHA;
        OpenGL.DstBlend=GL_ONE;
        Glide.State.DepthBufferWritting=false;
        placement::batch({0x2ea1c6c1a6015fe8ULL,0xac0bebf8,8,32,5},&t,1,false);
        placement::end();
        Glide.State.DepthBufferWritting=true;
        if (!overlap) {
            OpenGL.DstBlend=GL_ONE_MINUS_SRC_ALPHA;
            placement::batch({0xcd59fa684440955bULL,0,16,16,11},&t,1,false);
            placement::end();
        }
        OpenGL.Blend=false;
        OpenGL.SrcBlend=src;
        OpenGL.DstBlend=dst;
        if (overlap) {
            assert(placement::rejected && !placement::candidate.batches);
            if (tracing) assert(placement::orionTrace.tag==0x2ea1c6c1a6015fe8ULL);
        } else {
            assert(placement::orionGaps==7 && placement::candidate.batches==prefix);
            for (const auto& b:batches)
                if (late(b.key.tag) && (complete || b.key.tag!=nose.tag)) submit(b);
        }
        placement::present();
        assert(placement::replaced==drawn+unsigned(complete) &&
               placement::restored==restored+unsigned(!complete) && !placement::orionGaps);
    }
    assert(bool(placement::orionTrace.records)==tracing);
    assert(glGetError()==GL_NO_ERROR);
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
    if (orion) windowsFlight(batches);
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


// Preserve OCF part order rather than collecting a whole sector by texture.
// Neither half of the station may commit before the intervening object.
static void interrupted(bool independent) {
    const unsigned index=readValue<unsigned>();
    const auto& g=world_hulls::geometry[index];
    std::vector<Batch> batches(readValue<unsigned>());
    unsigned faces=0;
    for (auto& b:batches) {
        b.key={readValue<uint64_t>(),123,readValue<unsigned>(),readValue<unsigned>(),5};
        b.triangles.resize(readValue<unsigned>());
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),b.triangles.size(),stdin)==b.triangles.size());
        faces+=unsigned(b.triangles.size());
    }
    materials::Key interloper{},second{};
    for (const auto& s:world_hulls::surfaces) {
        world_hulls::Group probe;
        probe.owners=s.owners;
        if (probe.resolve()<0) continue;
        const char* name=world_hulls::profiles[probe.resolve()].label;
        if (!strcmp(name,"bora_miner")) interloper={s.tag,123,s.width,s.height,5};
        if (!strcmp(name,"relay")) second={s.tag,123,s.width,s.height,5};
        if (interloper.tag && second.tag) break;
    }
    assert(interloper.tag && second.tag);
    // Test exact repeats, a second verified instance whose projected
    // rectangle overlaps the first, and hard boundaries while suspended.
    enum { Repeat=8, Neighbor, Hard, Secondary };
    for (int frame=0;frame<=(independent ? 1 : Secondary);++frame) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const unsigned before=placement::replaced,bridges=placement::stationStats.bridged;
        unsigned seen=0;
        bool gap=false;
        auto send=[&](double offset) {
            for (unsigned i=0;i<batches.size();++i) {
                auto& b=batches[frame%2 ? batches.size()-1-i : i];
                auto v=b.triangles;
                if (frame==Secondary) {
                    // Remove the entire primary fingerprint, as when the
                    // relevant platform is culled or its LOD changes.
                    v.erase(std::remove_if(v.begin(),v.end(),[&](const TVertexStruct& t) {
                        world_hulls::Landmarks m;
                        m.observe(g,m.camera(t.ax,t.ay,t.az),m.camera(t.bx,t.by,t.bz),m.camera(t.cx,t.cy,t.cz));
                        return m.matched!=0;
                    }),v.end());
                }
                if (!independent && frame<Repeat) {
                    // Near the logged depth, reject faces crossing the legacy
                    // frustum instead of feeding invisible triangles to the fit.
                    auto project=[&](float& x,float& y,float& q) {
                        const double k=1/(1-(2.6*g.span-3222.4)*q);
                        x=float(320+(x-320+offset*focal*q)*k);
                        y=float(240+(y-240)*k);
                        q=float(q*k);
                        return world_hulls::Group::interior(x,y);
                    };
                    unsigned kept=0;
                    for (auto t:v) if (project(t.ax,t.ay,t.az) && project(t.bx,t.by,t.bz) && project(t.cx,t.cy,t.cz))
                        v[kept++]=t;
                    v.resize(kept);
                }
                if (v.empty()) continue;
                const auto* surface=world_hulls::identify(b.key);
                if (independent && (!surface || !surface->owners.has(index))) continue;
                assert(surface && surface->owners.has(index));
                if (frame>=Repeat || independent) for (auto& t:v) {
                    t.ax+=float(offset*focal*t.az); t.bx+=float(offset*focal*t.bz); t.cx+=float(offset*focal*t.cz);
                }
                auto stage=[&](TVertexStruct* first,unsigned n) {
                    placement::batch(b.key,first,n,true);
                    glColor3ub(255,0,0); glRecti(0,0,25,25);
                    placement::end();
                    seen+=n;
                };
                const unsigned split=frame%3 ? (g.repeated ? 2277 : 289) : faces/2;
                if (independent || gap || seen+v.size()<split) {
                    stage(v.data(),unsigned(v.size()));
                    continue;
                }
                const unsigned prefix=split-seen;
                stage(v.data(),prefix);
                gap=true;
                TVertexStruct other{30,30,.01f,1,50,30,.01f,1,30,50,.01f,1};
                placement::batch(interloper,&other,1,true);
                glColor3ub(0,255,0); glRecti(30,30,50,50);
                placement::end();
                if (frame==4) {
                    // A freighter material missing from the world table
                    // stays visible and must not drain the parked station.
                    std::vector<TVertexStruct> detail(28,other);
                    materials::Key unknown{0x123456789abcdef0ULL,123,16,8,5};
                    placement::batch(unknown,detail.data(),long(detail.size()),true);
                    assert(scene::backBuffer() && placement::scenery.triangles==1);
                    assert(placement::stationPass.unstaged.size()==2);
                    glColor3ub(255,255,0); glRecti(75,75,90,90);
                    placement::end();
                    OpenGL.Texture=false;
                    placement::batch({},&other,1,false);
                    assert(scene::backBuffer() && placement::scenery.triangles==1);
                    placement::end();
                    OpenGL.Texture=true;
                    placement::batch(second,&other,1,true);
                    glColor3ub(0,0,255); glRecti(55,55,70,70);
                    placement::end();
                }
                assert(placement::parkedStation.triangles==seen);
                if (frame==Hard) placement::flush();
                if (prefix<v.size()) stage(v.data()+prefix,unsigned(v.size())-prefix);
            }
        };
        send((frame-4)*.004*g.span);
        if (frame==Repeat || frame==Neighbor) {
            placement::flush();
            send(((frame-4)*.004+(frame==Neighbor ? .24 : 0))*g.span);
        }
        if (frame==Secondary) {
            Frame pose{};
            assert(!placement::scenery.fit(pose) || !pose.worldExtent.z || pose.worldExtent.z!=g.span);
        }
        placement::present();
        unsigned char stock[4]{},other[4]{};
        glReadPixels(15,465,1,1,GL_RGBA,GL_UNSIGNED_BYTE,stock);
        glReadPixels(40,440,1,1,GL_RGBA,GL_UNSIGNED_BYTE,other);
        printf("parts %s frame=%d faces=%u draws=%u stock=%u other=%u\n",
               independent ? "independent" : world_hulls::profiles[index].label,frame,seen,
               placement::replaced-before,stock[0],other[1]);
        assert(seen && !placement::parkedStation.triangles);
        const bool fallback=independent || frame==Hard;
        assert(placement::replaced==before+(fallback ? 0 : frame==Neighbor ? 2 : 1));
        assert(stock[0]==(fallback ? 255 : 0));
        assert(independent || other[1]==255);
        if (frame==4) {
            glReadPixels(60,420,1,1,GL_RGBA,GL_UNSIGNED_BYTE,other);
            assert(other[2]==255);
            glReadPixels(80,400,1,1,GL_RGBA,GL_UNSIGNED_BYTE,other);
            assert(other[0]==255 && other[1]==255);
        }
        assert(placement::stationStats.bridged==bridges+!fallback);
        assert(glGetError()==GL_NO_ERROR);
    }
}

static void reflectedStation() {
    const auto origin=readValue<Vec>(),across=readValue<Vec>(),up=readValue<Vec>(),forward=readValue<Vec>();
    const unsigned index=readValue<unsigned>();
    const auto& g=world_hulls::geometry[index];
    std::vector<Batch> batches(readValue<unsigned>());
    for (auto& b:batches) {
        b.key={readValue<uint64_t>(),123,readValue<unsigned>(),readValue<unsigned>(),5};
        b.triangles.resize(readValue<unsigned>());
        assert(fread(b.triangles.data(),sizeof(TVertexStruct),b.triangles.size(),stdin)==b.triangles.size());
    }
    for (int frame=0;frame<8;++frame) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        const auto before=placement::stationStats.drawn;
        const double dx=3*(frame-4);
        for (unsigned i=0;i<batches.size();++i) {
            const auto& b=batches[frame%2 ? batches.size()-1-i : i];
            auto v=b.triangles;
            for (auto& t:v) {
                t.ax+=float(dx*focal*t.az); t.bx+=float(dx*focal*t.bz); t.cx+=float(dx*focal*t.cz);
            }
            placement::batch(b.key,v.data(),long(v.size()),true);
            glColor3ub(255,0,0); glRecti(0,0,25,25);
            placement::end();
        }
        const auto& group=placement::scenery;
        const auto* marks=group.landmarks(index);
        assert(marks);
        bool checked=false;
        for (const auto& alt:group.alternate) if (alt.kit->index==index) {
            checked=true;
            const auto fit=group.stationFit(alt,*marks,{});
            const auto& pose=fit.pose;
            printf("reflected %s frame=%d faces=%u matched=%u/%u rigid=%u/%u hits=%u/%u valid=%d error=%.3f up=%.3f\n",
                   world_hulls::profiles[index].label,frame,group.triangles,marks->matched,alt.matched,
                   fit.primary,fit.secondary,fit.coverage.hits,fit.coverage.visible,int(fit.valid),
                   (pose.origin-origin-Vec{dx,0,0}).length(),(pose.up-up).length());
            assert(fit.valid && (pose.origin-origin-Vec{dx,0,0}).length()<.002*g.span);
            assert((pose.up-up).length()<.005 && (pose.across-across).length()<.005 &&
                   (pose.forward-forward).length()<.005);
            if (frame==0) {
                // Straddling the bounding sphere is safe only with positive
                // clearance for both the retail box and the packet corners.
                auto test=pose;
                const auto& kit=*alt.kit;
                const auto h=kit.half;
                const double reach=std::fabs(test.across.z)*h.x+std::fabs(test.up.z)*h.y+
                                   std::fabs(test.forward.z)*h.z;
                test.origin.z=-reach-1.1;
                assert(kit.clears(test,g.span));
                test.origin.z=-reach-.9;
                assert(!kit.clears(test,g.span));
                test.hull=Hull::World;
                test.origin={0,0,-20};
                test.across={-1,0,0}; test.up={0,1,0}; test.forward={0,0,1};
                Asset packet{};
                for (int axis=0;axis<3;++axis) {
                    packet.minimum[axis]=-5;
                    packet.maximum[axis]=5;
                }
                packet.maximum[2]=18.9f;
                assert(projectedHeight(packet,test,test.origin,1,{})>0);
                packet.maximum[2]=19.1f;
                assert(projectedHeight(packet,test,test.origin,1,{})==0);
            }
            // The same geometry on the live layer still vetoes replacement.
            assert(!group.stationFit(alt,*marks,group.samples).valid);
            if (g.repeated) {
                assert(!fit.primary && fit.secondary>=4);
            } else {
                // Keep only top-deck marks. Either normal fits the plane,
                // but only one predicts the surrounding modules.
                world_hulls::Landmarks deck;
                for (unsigned j=0;j<marks->matched;++j) {
                    auto& m=marks->matches[j];
                    if (g.marks[m.mark].y==g.marks[2].y) deck.matches[deck.matched++]=m;
                }
                Frame wrong{};
                assert(deck.rigid(wrong,g)>=4 && (wrong.up-up).length()>1.9);
                const auto verified=group.stationFit(alt,deck,{});
                assert(verified.valid && (verified.pose.up-up).length()<.005);
                auto ambiguous=group;
                for (const auto& a:alt.kit->anchors)
                    ambiguous.samples.push_back(wrong.origin+
                        (wrong.across*a.x+wrong.up*a.y+wrong.forward*a.z)*(.01*g.span));
                assert(!ambiguous.stationFit(alt,deck,{}).valid);
            }
        }
        assert(checked);
        placement::present();
        GLint winding=0;
        glGetIntegerv(GL_FRONT_FACE,&winding);
        assert(placement::stationStats.drawn==before+1 && winding==GL_CCW && glGetError()==GL_NO_ERROR);
    }
}

int main() {
    static_assert(sizeof(void*)==4,"requires x86");
    {
        station_trace::Trace trace;
        TVertexStruct sample{330,220,.25f,1,310,260,.25f,1,300,270,0,1};
        trace.batch({},&sample,1,true,true,false,17,29);
        const auto& e=trace.events.front();
        assert(e.active==17 && e.parked==29);
        assert((e.center-world_hulls::Landmarks::camera(320,240,.25)).length()<1.e-8);
    }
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
    for (unsigned i=0;i<4;++i) interrupted(i==3);
    reflectedStation(); reflectedStation();
    const auto& trace=placement::stationTrace;
    assert(trace.events.empty() && !trace.skipped);
    for (unsigned seen:trace.seen)
        assert(bool(seen & (1u<<4))==station_trace::requested());
    placement::release(); plates::release();
    assert(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr); wglDeleteContext(context);
    ReleaseDC(window,dc); DestroyWindow(window);
    return failures ? 1 : 0;
}
"""
