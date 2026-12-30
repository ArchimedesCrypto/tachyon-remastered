"""Projection, per-batch suppression and live drive state in the synthetic x86 host."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge


# Reserve the retail globals before the WGL driver allocates its own memory.
LIVE = FIXTURE.split("    SetEnvironmentVariableA")[0].replace("int main() {", r"""
#pragma comment(linker,"/BASE:0x10000000 /DYNAMICBASE:NO")
int main() {
    CHECK(VirtualAlloc((void*)0x5b0000,65536,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
""") + r"""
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
    CHECK(bases==9 && glGetError()==GL_NO_ERROR);
    drive::release();
    glDeleteLists(empty,1);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class LiveTests(unittest.TestCase):
    def test_live_plumes_and_corridors(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "live.exe"
            from tools.glide.engine_catalog import FILES, FLY
            from tools.glide.registry import pack_study

            compile_bridge(root, LIVE, exe)
            for name in FLY:
                (root / FILES[name]).write_bytes(pack_study(name))
            subprocess.run([exe], check=True, cwd=root, timeout=90)
