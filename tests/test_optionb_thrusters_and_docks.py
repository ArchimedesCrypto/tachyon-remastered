"""Projection, per-batch suppression and live drive state in the synthetic x86 host."""
import os
import re
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_renderer import INCLUDE


LIVE = FIXTURE.split("    SetEnvironmentVariableA")[0] + r"""
    CHECK(api.load());
    claims().enabled=true;
    static GLuint empty=glGenLists(1);
    glNewList(empty,GL_COMPILE);
    glEndList();
    setResolver([](const char* name,Asset& a) {
        const auto& e=*catalog::find(name);
        a.list=empty;
        for (int j=0;j<9;j++) a.axes[j]=e.basis[3*(j%3)+j/3];
        memcpy(a.offset,e.offset,sizeof a.offset);
        return true;
    });
    static BYTE ship[320],material[28];
    Word obj=Word(ship);
    auto put=[](Word addr,Word value) { *(Word*)addr=value; };
    put(obj+0x70,0x4634e0);
    put(obj+0x5c,0x462fd0);
    put(obj+0x60,obj);
    put(obj+0x2c,180);
    CHECK(!snapshot(obj,obj+8,0).valid && !snapshot(1,25,0).valid);
    for (Word k:{0x70u,0x5cu,0x60u}) {
        Word saved=read<Word>(obj+k);
        put(obj+k,0);
        CHECK(!snapshot(obj,obj+0x18,0).valid);
        put(obj+k,saved);
    }
    Registers q{};
    q.event=Queue;
    q.stack[5]=obj+0x18;
    q.ebx=Word(material);
    auto begin=[&](const char* name,Context kind) {
        Registers sceneEvent{};
        sceneEvent.event=Scene;
        observe(sceneEvent);
        current.context=kind;
        current.object=obj;
        current.descriptor=q.stack[5];
        current.ready=true;
        current.instance={generation,obj,1,{0,0,40},{0,0,1,0,1,0,-1,0,0},309,232,480,1,2000};
        strcpy_s(current.name,name);
    };
    for (auto name:{"BOUY","bouy.pak"}) {
        begin(name,MainWorld);
        const Word hull=totals.suppressed,drive=totals.npcPreserved,glow=totals.buoyPreserved;
        put(q.ebx+0x16,8);
        for (auto face:{"BOUYSIDE.PCX","BOUYMTL.PCX","PIECE.PCX"}) {
            strcpy_s((char*)material,22,face);
            CHECK(observe(q));
        }
        // Embedded 64x64 plane after 4AFD9B and 4AF741..61. The texture
        // pointer is relocated by the loader, independent of the flags.
        static BYTE texture[96];
        const BYTE loaded[28]={'B','C','N','W','H','T','_','H','.','P','C','X',0,6,6,0xfe,
                               0,0,0,0,0,0,0x48,0x40,0,0,0,0};
        memcpy(material,loaded,sizeof loaded);
        put(q.ebx+0x10,Word(texture));
        put(Word(texture)+0x34,0x10102048);
        CHECK(!observe(q) && current.accepted && current.decided && count==1);
        CHECK(totals.suppressed==hull+3 && totals.npcPreserved==drive && totals.buoyPreserved==glow+1);
        CHECK(!totals.npcPreserved);
        material[15]=253; CHECK(!buoyCard(current,q.ebx)); material[15]=254;
        material[23]=0; CHECK(!buoyCard(current,q.ebx)); material[23]=0x40;
        memcpy(material,"bcnwht_h.pcx",12);
        CHECK(buoyCard(current,q.ebx) && !buoyCard(current,1));
        material[8]='X'; CHECK(!buoyCard(current,q.ebx));
        material[8]=0; material[15]=255;
        CHECK(buoyCard(current,q.ebx));
        memcpy(material,loaded,sizeof loaded);
        put(q.ebx+0x10,Word(texture));
        for (auto kind:{TargetMfd,JobPreview,Shipyard,SingleObject,HangarRoom}) {
            current.context=kind;
            CHECK(!buoyCard(current,q.ebx));
        }
        current.context=MainWorld;
        for (auto other:{"WALLBOUY","EBEACON","PIRATE"}) {
            strcpy_s(current.name,other);
            CHECK(!buoyCard(current,q.ebx));
        }
    }
    printf("buoyPreserved=%u npcPreserved=%u\n",totals.buoyPreserved,totals.npcPreserved);
    memset(material,0,sizeof material);
    strcpy_s((char*)material,22,"OGLOWM");
    put(obj+0x70,0);
    for (auto name:{"PIRATE","PIR2","SHUTTLE","BARSHUT","SOLSHUT","GCRYSTAL"}) {
        begin(name,MainWorld);
        material[23]=0;
        CHECK(observe(q));
        material[23]=0x29;
        CHECK(observe(q)==!strcmp(name,"GCRYSTAL"));
        material[23]=0;
        CHECK(observe(q) && count==1);
    }
    CHECK(totals.npcPreserved==5);
    for (auto name:{"HVYFRJET.PAK","LTFRTJET.PAK","GMFTST1.PAK"}) CHECK(catalog::find(name)->flags&catalog::RetailDrive);
    glViewport(0,0,640,480);
    static BYTE pixels[480][640][3];
    put(0x5b3300,obj);
    put(obj+0x70,0x42e3b0);
    put(obj+0x5c,0x452e40);
    CHECK(!snapshot(obj,obj+0x18,0).valid);
    put(0x5b00b8,0x452d10);
    put(0x5b1ee0,1025);
    CHECK(!snapshot(obj,obj+0x18,0).valid);
    put(0x5b1ee0,1024);
    put(0x5b9094,1);
    CHECK(snapshot(obj,obj+0x18,0).boost);
    put(0x5b9094,0);
    unsigned sockets=0;
    for (bool player:{false,true})
    for (const auto& e:catalog::entries) if (e.kind==catalog::SingleFlyable) {
        unsigned normal=0;
        int right=0;
        put(0x5b3300,0);
        put(obj+0x70,player ? 0x452d10 : 0);
        put(obj+0x5c,player ? 0x452e40 : 0x462fd0);
        begin(e.pak,MainWorld);
        material[23]=0x20;
        for (auto name:{"DCLAWE.PCX","DCLAWG","DCLAWF","OGLOWH","OTHRUSTH"}) {
            strcpy_s((char*)material,22,name);
            CHECK(!observe(q) && current.accepted);
        }
        strcpy_s((char*)material,22,"OIRING");
        CHECK(observe(q));
        strcpy_s((char*)material,22,"OGLOWH");
        material[23]=0;
        CHECK(observe(q));
        put(0x5b3300,player ? obj : 0);
        for (int mode=0;mode<6;++mode) {
            begin(e.pak,mode==3 ? Shipyard : MainWorld);
            put(obj+0x70,player ? (mode==2 ? 0x42e3b0 : 0x452d10) : 0x4634e0);
            put(0x5b1ee0,mode==1 ? 1024 : 0);
            put(0x5b1ee8,mode==2);
            put(obj+0x100,mode==0 || mode==2 ? 0 : 129);
            ship[0xc1]=mode==1 ? 127 : mode==2 ? 255 : mode==4 ? 128 : 0;
            put(obj+0xd4,mode==0 || mode==2 ? 0 : 129);
            material[23]=0x29;
            CHECK(observe(q) && count==1);
            auto i=pending[0];
            if (mode!=3) {
                CHECK(i.propulsion.valid && i.propulsion.boost==(mode==2));
                CHECK(i.propulsion.intensity==180);
                CHECK(!strcmp(fleet_drives::hulls[i.propulsion.hullId].name,e.study));
            } else CHECK(!i.propulsion.valid);
            // Flush must use only the queued snapshot.
            ship[0xc1]=0;
            put(obj+0xd4,0);
            put(obj+0x100,0);
            put(0x5b1ee8,0);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            glEnable(GL_FRAMEBUFFER_SRGB);
            unsigned old=totals.emitters;
            onFlush();
            CHECK(glIsEnabled(GL_FRAMEBUFFER_SRGB));
            glDisable(GL_FRAMEBUFFER_SRGB);
            GLboolean writes;
            glGetBooleanv(GL_DEPTH_WRITEMASK,&writes);
            CHECK(writes && !glIsEnabled(GL_CLIP_PLANE0) && !glIsEnabled(GL_CLIP_PLANE1));
            glReadPixels(0,0,640,480,GL_RGB,GL_UNSIGNED_BYTE,pixels);
            unsigned energy=0;
            int end=0;
            for (auto& row:pixels) for (int x=0;x<640;++x) {
                energy+=row[x][0]+row[x][1]+row[x][2];
                if (row[x][0]>10 && x>end) end=x;
            }
            CHECK(glGetError()==GL_NO_ERROR);
            if (!mode || mode==3) { CHECK(!energy && totals.emitters==old); continue; }
            auto c=drive::authoritativeCluster(i);
            CHECK(energy && c.count && totals.emitters==old+c.count);
            CHECK(std::abs(c.aft.length()-1)<1e-6);
            if (mode==1) {
                normal=energy;
                right=end;
                sockets+=c.count;
                if (!strcmp(e.pak,"MACE.PAK")) CHECK(c.count==3);
                if (!strcmp(e.pak,"ORION.PAK")) {
                    registration::Vec expected[]={
                        {-0.425923,0.091605,-6.859611},
                        {0.379752,0.096024,-6.861462},
                        {-0.744390,-0.385011,-6.336994},
                        {0.705825,-0.377058,-6.340325},
                    };
                    CHECK(c.count==4);
                    for (int k=0;k<4;k++) {
                        auto v=c.nozzles[k].mouth;
                        registration::Vec pak={-v.z-40,v.y,-v.x};
                        CHECK((pak-expected[k]).length()<.00001);
                    }
                }
            } else if (mode==2) CHECK(energy>normal && end>right);
            presentation::WorldView view(false,true);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            i.nearZ=80;
            CHECK(!drive::drawAuthoritative(i));
            i.nearZ=1; i.farZ=10;
            CHECK(!drive::drawAuthoritative(i));
            i.farZ=2000;
            glClearDepth(0);
            glClear(GL_DEPTH_BUFFER_BIT);
            CHECK(drive::drawAuthoritative(i)==c.count);
            glReadPixels(0,0,640,480,GL_RGB,GL_UNSIGNED_BYTE,pixels);
            for (auto& row:pixels) for (auto& rgb:row) CHECK(!rgb[0]);
            glClearDepth(1);
        }
    }
    CHECK(sockets==78 && totals.boost==22 && totals.hulls==88);
    put(0x5b3300,0);
    put(obj+0x70,0x4634e0);
    put(obj+0x5c,0x462fd0);
    begin("ORION.PAK",MainWorld);
    auto create=api.createShader;
    api.createShader=nullptr;
    CHECK(!observe(q) && current.accepted && !pending[0].propulsion.valid);
    api.createShader=create;
    glViewport(0,0,2880,2160);
    begin("ORION.PAK",SingleObject);
    put(obj+0xd4,100);
    CHECK(observe(q) && pending[0].propulsion.valid);
    unsigned beforeExternal=totals.emitters;
    onFlush();
    CHECK(totals.emitters==beforeExternal+4);
    // Repeat with the real depth-writing packets at the 2160-line world
    // viewport. Compare a rear-quarter view with and without the drive.
    setResolver(nullptr);
    glViewport(0,0,2880,2160);
    static BYTE crop[1080][1440][3];
    for (const auto& e:catalog::entries) if (e.kind==catalog::SingleFlyable) {
        unsigned long long last=0;
        for (int mode=0;mode<3;++mode) {
            begin(e.pak,MainWorld);
            float pose[]={.8f,0,.6f,0,1,0,-.6f,0,.8f};
            memcpy(current.instance.mat,pose,sizeof pose);
            current.instance.pos[2]=65;
            ship[0xc1]=mode==0 ? 0 : mode==1 ? 127 : 255;
            put(obj+0xd4,mode==0 ? 0 : mode==1 ? 129 : 255);
            CHECK(observe(q) && pending[0].asset.mesh);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            onFlush();
            glReadPixels(720,540,1440,1080,GL_RGB,GL_UNSIGNED_BYTE,crop);
            unsigned long long sum=0;
            for (auto& row:crop) for (auto& rgb:row) sum+=rgb[0]+rgb[1]+rgb[2];
            if (sum<=last) printf("%s mode %d\n",e.pak,mode);
            CHECK(sum>last && glGetError()==GL_NO_ERROR);
            last=sum;
        }
    }
    // Exercise actual replacement packets at 4K. The unpowered frame is
    // the silhouette mask. Count only light outside that mask.
    glViewport(0,0,3840,2160);
    static BYTE frame[2160][3840][3],idle[2160][3840][3];
    auto sample=[&](int mode,unsigned long long& energy,int& end) {
        glReadPixels(0,0,3840,2160,GL_RGB,GL_UNSIGNED_BYTE,frame);
        if (!mode) memcpy(idle,frame,sizeof idle);
        energy=0; end=0;
        for (int y=0;y<2160;++y) for (int x=0;x<3840;++x) {
            auto mask=idle[y][x], rgb=frame[y][x];
            if (mask[0] || mask[1] || mask[2]) continue;
            int value=rgb[0]+rgb[1]+rgb[2];
            energy+=value;
            if (value>12 && x>end) end=x;
        }
        GLboolean writes;
        glGetBooleanv(GL_DEPTH_WRITEMASK,&writes);
        return writes && !glIsEnabled(GL_CLIP_PLANE0) && !glIsEnabled(GL_CLIP_PLANE1)
            && glGetError()==GL_NO_ERROR;
    };
    auto unpin=[]() {
        for (auto& slot:cache) slot.pinned=false;
        claims().count=0;
    };
    unpin();
    struct Case { const char *ship,*material; };
    for (auto test:{Case{"DART","OTHRUSTH"},Case{"TANK","ICTHR01H"},Case{"PIRATE","HJET"},
                    Case{"CORVUS","DCORVE01"},Case{"TERMITE","ITHRH.PCX"},
                    Case{"SHUTTLE","OGLOWM"},Case{"SOLPATRL","THST1_00"}}) {
        auto name=test.ship;
        auto e=catalog::find(name);
        unsigned long long last=0;
        int right=0;
        bool termite=!strcmp(name,"TERMITE");
        strcpy_s((char*)material,22,test.material);
        put(Word(material)+0x16,termite ? 8 : 0x2000);
        for (int mode=0;mode<4;++mode) {
            begin(name,MainWorld);
            current.instance.pos[2]=(e->retailMax[2]-e->retailMin[2])*3.4f;
            ship[0xc1]=mode==3 ? 255 : 0;
            put(obj+0xd4,mode==0 ? 0 : mode==1 ? 42 : 130);
            CHECK(observe(q) && current.owner==DriveOwner::Authoritative);
            CHECK(pending[0].propulsion.boost==(mode==3));
            auto cluster=drive::authoritativeCluster(pending[0]);
            CHECK(cluster.count && count==1);
            if (!strcmp(name,"CORVUS") || !strcmp(name,"SOLPATRL")) CHECK(cluster.count==6);
            unsigned emitted=npcTotals.emitters;
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            onFlush();
            CHECK(npcTotals.emitters==emitted+(mode ? cluster.count : 0));
            unsigned long long energy;
            int end;
            CHECK(sample(mode,energy,end));
            printf("%s %d energy %llu end %d\n",name,mode,energy,end);
            CHECK(!mode || (energy>last && end>right));
            last=energy; right=end;
        }
        begin(name,MainWorld);
        put(obj+0xd4,131);
        CHECK(!observe(q) && current.owner==DriveOwner::RetailFallback);
        if (termite) {
            strcpy_s((char*)material,22,"FGLOWGRN.PCX");
            CHECK(!observe(q));
        }
        strcpy_s((char*)material,22,"OIRING00.PCX");
        CHECK(observe(q));
        onFlush();
    }

    // Real assembly resolution with a direct root, a thruster callback,
    // and another direct root refresh. +D4 holds a pointer throughout.
    static BYTE root[320],jet[320],def[400],ocf[64],parts[50][128];
    Word r=Word(root), j=Word(jet);
    put(r+0x70,0x411d80); put(j+0x70,0x411e00);
    put(r+0x8c,Word(def)); put(j+0x8c,Word(def));
    put(Word(def)+0x154,Word(ocf));
    put(Word(ocf),50); put(Word(ocf)+4,Word(parts));
    strcpy_s((char*)ocf+0x14,32,"GALCARRI.OCF");
    put(r+0xe0,Word(parts)); put(j+0xe0,Word(parts[1]));
    put(j+0xd4,r); put(Word(parts),1); put(Word(parts[1]),2);
    put(Word(parts[1])+0x44,1);
    const catalog::Assembly* carrier=nullptr;
    for (auto& a:catalog::assemblies) if (!strcmp(a.study,"galspan_carrier")) carrier=&a;
    CHECK(carrier);
    auto rootName=catalog::entries[catalog::parts[carrier->first].pak].pak;
    auto part=[&](bool child) {
        current={};
        current.context=MainWorld;
        current.object=child ? j : r;
        current.descriptor=q.stack[5]=current.object+0x18;
        current.ready=true;
        current.instance={generation,current.object,child ? 2u : 1u,{0,0,4300},
            {0,0,1,0,1,0,-1,0,0},309,232,480,1,9000};
        strcpy_s(current.name,child ? "GCARTRS.PAK" : rootName);
        return observe(q);
    };
    strcpy_s((char*)material,22,"EFRGJET");
    put(Word(material)+0x16,0x2000);
    unsigned long long previous=0;
    for (int mode=0;mode<3;++mode) {
        begin(rootName,MainWorld);
        CHECK(part(false));
        put(j+0x2c,mode==0 ? 189 : mode==1 ? 190 : 252);
        unsigned roots=npcTotals.capitalRoots;
        CHECK(part(true)==(mode!=0));
        put(j+0x2c,190);
        CHECK(part(true)==(mode!=0));
        CHECK(part(false) && tracked==1 && count==1 && npcTotals.capitalRoots==roots+1);
        CHECK(read<Word>(j+0xd4)==r && pending[0].propulsion.valid==(mode!=0));
        if (mode) CHECK(pending[0].propulsion.intensity==(mode==1 ? 190 : 252));
        unsigned emitted=npcTotals.emitters;
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        onFlush();
        CHECK(npcTotals.emitters==emitted+(mode ? 6 : 0));
        unsigned long long energy;
        int end;
        CHECK(sample(mode,energy,end));
        printf("GALCARRI %d energy %llu end %d\n",mode,energy,end);
        CHECK(!mode || energy>previous);
        previous=energy;
    }
    for (auto tag:npc_drives::materials) {
        strcpy_s((char*)material,22,tag);
        CHECK(propulsionMaterial(Word(material),false));
        put(Word(material)+0x16,8);
        CHECK(!propulsionMaterial(Word(material),false));
        put(Word(material)+0x16,0x2000);
    }
    CHECK(npcTotals.eligible==npcTotals.authoritative+npcTotals.retailFallback);
    unsigned nonUnit=0;
    for (auto& a:catalog::assemblies) if (a.rootScale!=1) {
        if (strcmp(a.study,"zeus_carrier") && strcmp(a.study,"tern")) ++nonUnit;
        Instance i={1,obj,1,{},{1,0,0,0,1,0,0,0,1}};
        Module m={obj,1,1,&a,true,false};
        assemblyScale(i,m);
        CHECK(i.mat[0]==1);
        m.scaled=true;
        for (float& v:i.mat) v*=a.rootScale;
        assemblyScale(i,m);
        CHECK(i.mat[0]==1 && i.mat[4]==1 && i.mat[8]==1);
    }
    CHECK(nonUnit==20);
    unsigned bases=0;
    for (auto& a:catalog::assemblies) if (a.dockCount) {
        ++bases;
        Module m={obj,1,1,&a,true};
        for (int k=0;k<a.dockCount;++k) {
            auto& dock=catalog::docks[a.firstDock+k];
            Instance i={1,obj,1,{},{1,0,0,0,1,0,0,0,1}};
            double norm=0;
            for (int j=0;j<3;++j) {
                i.pos[j]=-dock.point[j];
                norm+=dock.outward[j]*dock.outward[j];
            }
            CHECK(std::abs(norm-1)<1e-5 && protectedDock(m,i));
        }
    }
    CHECK(bases==11 && glGetError()==GL_NO_ERROR);
    drive::release();
    glDeleteLists(empty,1);
    return 0;
}
"""


class SocketTests(unittest.TestCase):
    def test_both_lods(self):
        import numpy as np
        from tools.glide import npc_drives as drives

        total = 0
        for name in sorted(drives.BELLS.keys() | drives.OVERRIDES.keys()):
            unit = drives.registry.metres_per_unit(drives.world.packet_bounds(name))
            sockets = list(drives.sockets(name))
            total += len(sockets)
            self.assertTrue(0 < len(sockets) <= 8)
            self.assertEqual(len({s[:2] for s in sockets}), len(sockets))
            for level in ("near", "far"):
                triangles = np.concatenate([v for _, v in drives.geometry(name, level)]) / unit
                for x, y, z, dx, dy, dz, radius, idle, travel in sockets:
                    self.assertEqual((dx, dy, dz), (0, 0, -1))
                    self.assertTrue(0 < radius < idle < travel)
                    self.assertLess(z, drives.aft_surface(triangles, x, y), (name, level))
        print(f"{total} clear NPC sockets on both LODs")

    def test_retail_calibration(self):
        import numpy as np
        from tests.test_fleet_runtime import archive_path
        from tools.glide import npc_drives as drives

        if not archive_path():
            self.skipTest("Requires local retail archive")
        with drives.probe.retail() as entries:
            header = Path(drives.__file__).with_suffix(".h").read_text("ascii")
            self.assertEqual(header, drives.generate(entries))
            self.assertIn(header, drives.catalog.HEADER.read_text("ascii"))
            pak = "DART.PAK"
            basis, offset, bounds, _ = drives.catalog.calibrate(entries, "merc_dart", pak)
            self.assertAlmostEqual(bounds[0, 2], -4.1723, places=4)
            self.assertAlmostEqual(bounds[1, 2]-bounds[0, 2], 8.3343, places=4)
            self.assertAlmostEqual(basis[2, 2], 1., delta=.001)
            cards = []
            for v, _, f, ids, mats in drives.probe.model(entries[pak], None)[0]:
                cards.extend(v[face] for face, slot in zip(f, ids) if mats[slot][3] & 0x2000)
            self.assertEqual(len(cards), 16)
            for level in ("near", "far"):
                hull = np.concatenate([v for _, v in drives.geometry("merc_dart", level)]) @ basis.T + offset
                blocked = sum(drives.aft_surface(hull, x, y) < z
                              for x, y, z in np.mean(cards, axis=1))
                self.assertEqual(blocked, 0, level)


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class LiveTests(unittest.TestCase):
    def test_live_plumes_and_corridors(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "live.exe"
            from tools.glide.engine_catalog import FILES, FLY
            from tools.glide.registry import pack_study

            # ASLR can place a DLL on the retail global page. Relocate
            # the page in both the synthetic writes and bridge reads.
            fixture = LIVE.replace('#include "engine_bridge.cpp"', (INCLUDE / "engine_bridge.cpp").read_text())
            fixture = re.sub(r"0x5b[0-9a-f]{4}\b", lambda m: f"(unsigned(globalsPage)+{m[0]}-0x5b0000)", fixture)
            compile_bridge(root, "alignas(16) static unsigned char globalsPage[65536];\n" + fixture, exe)
            for name in [*FLY, "merc_dart", "bora_leviathan", "void_pirate", "merc_corvus",
                         "bora_dagger", "shuttle_medium", "star_patrol_enforcer", "galspan_carrier"]:
                (root / FILES[name]).write_bytes(pack_study(name))
            subprocess.run([exe], check=True, cwd=root, timeout=90)
