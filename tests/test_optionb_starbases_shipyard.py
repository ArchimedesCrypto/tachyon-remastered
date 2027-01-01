"""Exercise the pinned x86 layouts without starting the game."""
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_renderer import INCLUDE


HOST = r"""
    claims().enabled=true;
    CHECK(active() && claimsStations());
    auto put=[](Word address,Word value){ *(Word*)address=value; };
    *(float*)0x666aec=1.f/65536;
    *(float*)0x55f238=65536;
    *(float*)0x6b082c=320;
    *(float*)0x6b0830=240;
    put(0x6b0834,320);
    put(0x666ae4,65536);
    put(0x666ae8,16000<<16);
    put(0x666ab0,10<<16);
    // Camera yaw -90 degrees. Object roll +90 degrees.
    float cam[]={-1,0,0,1,0,1};
    memcpy((void*)0x666ac8,cam,sizeof cam);
    ((float*)0x52cbe4)[128]=1;
    float basis[]={0,1,0,0,0,-1,-1,0,0};
    memcpy((void*)0x62c100,basis,sizeof basis);
    auto send=[](Event event,Word ret=0,Word desc=0,Word obj=0){
        Registers r{};
        r.event=event;
        r.eax=obj;
        r.edi=r.stack[1]=r.stack[5]=desc;
        r.stack[0]=ret;
        return observe(r);
    };
    auto queue=[&](Word d){
        send(Basis,0,d);
        bool first=send(Queue,0,d);
        if (first!=send(Queue,0,d)) abort();
        return first;
    };
    static BYTE objects[512][256],models[512][160],parts[512][128],def[512],ocf[128];
    Word root=Word(objects),model=Word(models);
    glViewport(0,0,2880,2160);
    for (const auto& a:catalog::assemblies) {
        bool cap=!strcmp(a.ocf,"GALCARRI.OCF");
        if (!cap && strncmp(a.ocf,"SBASE_",6) && strcmp(a.ocf,"MIRVISTA.OCF") &&
            strcmp(a.ocf,"GANYMEDE.OCF") && strcmp(a.ocf,"ATLCITY.OCF")) continue;
        memset(objects,0,sizeof objects);
        strcpy_s((char*)def,32,!strcmp(a.study,"zeus_carrier") ? "ZEUS.DES" : "GALCARRI.DES");
        put(Word(def)+(cap ? 0x154 : 0x94),Word(ocf));
        put(Word(ocf),a.count);
        put(Word(ocf)+4,Word(parts));
        strcpy_s((char*)ocf+0x14,32,a.ocf);
        strcpy_s((char*)ocf+0x40,32,"GANYMEDE");
        put(root+0x34,6010<<16);
        put(root+0x54,128<<16);
        for (int k=0;k<a.count;++k) {
            Word obj=Word(objects[k]),part=Word(parts[k]),m=Word(models[k]);
            put(obj+0x70,cap ? (k ? 0x411dc0 : 0x411e30) : (k ? 0x40acb0 : 0x40ac80));
            put(obj+0x8c,Word(def));
            put(obj+(cap ? 0xe0 : 0xd4),part);
            put(obj+(cap ? 0xd4 : 0xdc),k ? root : 0);
            put(part,m);
            put(part+0x44,k);
            put(obj+0x58,m);
            put(obj+0x48,(k ? 3000 : 6000)<<16);
            strcpy_s((char*)m+0x70,32,catalog::entries[catalog::parts[a.first+k].pak].pak);
        }
        CHECK(cap || a.dockCount);
        put(root+0x18,16);
        put(root+0x1c,Word(65536*a.rootScale));
        for (int j=0;j<9;++j) ((float*)0x62c100)[j]=basis[j]*a.rootScale;
        for (int pass=0;pass<(cap ? 3 : 7);++pass) {
            send(Scene);
            bool close=!cap && (pass==2 || pass==3 || pass==6);
            float pos[]={0,0,6000};
            if (!cap && pass>=2) {
                const auto& dock=catalog::docks[a.firstDock];
                float lim=512;
                for (const auto& e:envelopes) if (!strcmp(e.study,a.study)) lim=float(e.axial);
                float depth[]={0,0,0,lim+80,lim+200,lim+80,lim-40};
                if (!strcmp(a.study,"ganymede_station") || !strcmp(a.study,"atlantic_casino")) {
                    depth[4]=2500; depth[5]=2400;
                }
                for (int j=0;j<3;++j) {
                    pos[j]=0;
                    for (int k=0;k<3;++k)
                        pos[j]-=basis[3*k+j]*(dock.point[k]+depth[pass]*dock.outward[k]);
                    put(root+0x40+4*j,Word(int(pos[j]*65536)));
                }
                // Invert the camera yaw for a child-first corridor entry.
                put(root+0x34,Word(int((10+pos[2])*65536)));
                put(root+0x38,Word(int(pos[1]*65536)));
                put(root+0x3c,Word(int(-pos[0]*65536)));
            }
            put(root+(cap ? 0xd4 : 0xdc),pass ? root : 0);
            for (int k=pass==1 || pass==6 ? 1 : 0;k<a.count;++k) {
                Word obj=Word(objects[k]),d=obj+0x18;
                send(Dispatch,0,0,cap && pass==1 ? root : obj);
                send(cap ? Alternate : Model,0,d);
                CHECK(queue(d)==!close);
                if (close) {
                    CHECK(!count && !replacedThisFrame(a.packFile));
                    CHECK(claims().protectedCount==1 && claims().dockProtected(a.packFile));
                    continue;
                }
                if (!strcmp(current.name,"GCARTRS.PAK")) {
                    BYTE mat[28]={};
                    Registers batch{};
                    batch.event=Queue;
                    batch.stack[5]=d;
                    batch.ebx=Word(mat);
                    mat[23]=0x21;
                    CHECK(!observe(batch));
                    mat[23]=1;
                    CHECK(observe(batch));
                }
                CHECK(count==1 && pending[0].objectPtr==root && replacedThisFrame(a.packFile));
            }
            if (close) {
                onFlush();
                CHECK(!drawn);
                onSwap();
                CHECK(!claims().protectedCount);
                continue;
            }
            for (int j=0;j<3;++j) CHECK(std::abs(pending[0].pos[j]-pos[j])<.01);
            for (int j=0;j<9;++j) CHECK(std::abs(pending[0].mat[j]-basis[j])<.00001);
            onFlush();
            CHECK(drawn==1 && glGetError()==GL_NO_ERROR);
            onSwap();
        }
        send(Scene);
        // A singular root must leave the entire view in retail.
        put(root+0x18,16);
        put(root+0x1c,0);
        memset((void*)0x62c100,0,sizeof basis);
        for (int k=0;k<2;++k) {
            Word obj=Word(objects[k]);
            send(Dispatch,0,0,obj);
            send(Model,0,obj+0x18);
            CHECK(!queue(obj+0x18) && !count);
            memcpy((void*)0x62c100,basis,sizeof basis);
        }
        onSwap();
        send(Scene);
        put(Word(parts),0);
        send(Dispatch,0,0,root);
        send(Model,0,root+0x18);
        CHECK(!queue(root+0x18) && !count);
        onSwap();
    }
    unsigned flyables=0;
    for (auto& e:catalog::entries) if (e.kind==catalog::SingleFlyable) {
        ++flyables;
        strcpy_s((char*)model+0x70,32,e.pak);
        for (int k=0;k<5;++k) {
            Word d=0x587b7c+k*0x1b4;
            put(d-0x118,0);
            CHECK(!shipyardDescriptor(d));
            put(d-0x118,1);
            put(d+0x40,model);
            put(d+0x30,60<<16);
            put(d,k ? 4 : 0);
            for (int j=0;j<9;++j) ((float*)0x62c100)[j]=j%4 ? 9.f : 1.f;
            for (Word ret:{0x4860d5,0x4860fb,0x48348d}) {
                send(ret==0x48348d ? Alternate : Model,ret,d);
                CHECK(!queue(d));
            }
            send(Alternate,0x486119,d);
            CHECK(current.context==Shipyard && current.object==d-0x118);
            if (k) CHECK(queue(d));
            else {
                Registers r{};
                r.event=Multipart;
                r.edi=d;
                r.esi=Word(parts);
                put(r.esi+0x10,0x40);
                observe(r);
                CHECK(send(Queue,0,d));
            }
            CHECK(count==unsigned(k+1));
            for (int j=0;j<9;++j) CHECK(pending[k].mat[j]==(j%4 ? 0 : 1));
        }
        presentation::active.wide=true;
        glEnable(GL_SCISSOR_TEST);
        glScissor(800,300,1400,1200);
        onFlush();
        CHECK(drawn==5 && glGetError()==GL_NO_ERROR);
        GLint box[4];
        glGetIntegerv(GL_VIEWPORT,box);
        CHECK(!box[0] && box[2]==2880);
        glGetIntegerv(GL_SCISSOR_BOX,box);
        CHECK(box[0]==800 && box[2]==1400);
        onSwap();
    }
    CHECK(totals.npcPreserved>0);
    CHECK(flyables==11 && totals.shipyard==55 && totals.assemblies==50);
    CHECK(!shipyardDescriptor(0x587b7d) && !shipyardDescriptor(0x587b7c+5*0x1b4));
    shutdown();
    CHECK(!active() && !claimsStations());
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class HierarchyTests(unittest.TestCase):
    def test_objects_and_slots(self):
        from tools.glide.engine_catalog import FILES, FLY
        from tools.glide.registry import pack_study

        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "hierarchy.exe"
            fixture = FIXTURE.split("    shape::Model model")[0] + HOST
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            # ASLR or the WGL driver can already occupy the retail globals.
            # Relocate the six data pages together in this synthetic host.
            bridge = (INCLUDE / "engine_bridge.cpp").read_text()
            fixture = fixture.replace('#include "engine_bridge.cpp"', bridge)
            fixture = fixture.replace("constexpr Word first=", "const Word first=")
            fixture = fixture.replace("constexpr Word yardFirst=", "const Word yardFirst=")
            fixture = re.sub(r"0x(?:52|55|58|62|66|6b)[0-9a-f]{4}\b",
                             lambda m: f"(unsigned(hostData)+{m[0]}-0x520000)", fixture)
            fixture = "alignas(16) static unsigned char hostData[0x1a0000];\n" + fixture
            compile_bridge(root, fixture, exe)
            for name in [*FLY, "mira_vista_shipyard", "ganymede_station", "atlantic_casino",
                         "sol_starbase", "bora_station", "galspan_station", "frontier_starbase",
                         "mystery_starbase", "alpha_starbase", "liberty_starbase", "hellas_starbase", "galspan_carrier", "zeus_carrier"]:
                path = FILES[name]
                if os.environ.get("BRIDGE_TEST_PACKS"):
                    shutil.copyfile(Path(os.environ["BRIDGE_TEST_PACKS"]) / path, root / path)
                else:
                    (root / path).write_bytes(pack_study(name))
            subprocess.run([exe], cwd=root, check=True, timeout=360)
            log = (root / "OpenGLid.log").read_text()
            self.assertEqual(log.count("Bridge summary:"), 1)
            self.assertIn("assemblies=50 shipyard=55", log)
