"""Real SHP1 packets in a synthetic x86 host. No game process or installation needed."""
from hashlib import sha256
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge


FULL = r"""
    claims().enabled=true;
    auto sceneStart=[]() {
        Registers r{};
        r.event=Scene;
        observe(r);
    };
    auto submit=[&](const char* pak, Word obj, Word model, Context ctx=MainWorld,
                    float cx=320,float focal=320) {
        current={};
        current.context=ctx;
        current.object=obj;
        current.ready=true;
        current.descriptor=77;
        current.instance={generation,obj,model,{0,0,60},{1,0,0,0,1,0,0,0,1},cx,240,focal,1,16000};
        strcpy_s(current.name,pak);
        int old=calls;
        invoke(caller);
        invoke(caller);
        if (calls!=old && calls!=old+30) abort();
        return calls==old;
    };
    glViewport(0,0,2880,2160);
    unsigned singles=0,fly=0;
    GLuint firstProgram=0,firstMap=0;
    PFNGLISVERTEXARRAYPROC isArray;
    PFNGLISBUFFERPROC isBuffer;
    CHECK(entry(isArray,"glIsVertexArray") && entry(isBuffer,"glIsBuffer"));
    GLuint firstArray=0,firstBuffer=0;
    for (auto& e:catalog::entries) if (e.kind<=catalog::SingleWorld) {
        sceneStart();
        if (!strcmp(e.pak,"SAT2.PAK")) { CHECK(!submit(e.pak,42,10)); continue; }
        if (!singles) printf("Checking singles and variants\n");
        CHECK(submit(e.pak,42,10));
        CHECK(submit(e.pak,42,10) && count==1);
        CHECK(replacedThisFrame(e.packFile));
        const auto& m=*pending[0].asset.mesh;
        if (!singles) {
            firstProgram=m.program;
            firstMap=m.maps[1];
            firstArray=m.levels[0].parts[0].array;
            firstBuffer=m.levels[0].parts[0].buffers[0];
        }
        glMatrixMode(GL_MODELVIEW);
        glLoadIdentity();
        glTranslatef(0,0,10000);
        CHECK(m.lod(1,1)==1);
        glLoadIdentity();
        CHECK(m.lod(100000,32)==0);
        onFlush();
        CHECK(drawn==1 && glGetError()==GL_NO_ERROR);
        onSwap();
        if (++singles==32) {
            auto first=cache[0].path;
            auto program=cache[0].mesh.program;
            CHECK(first && program==firstProgram);
            evict(cache[0],false);
            CHECK(!glIsTexture(firstMap) && !isArray(firstArray) && !isBuffer(firstBuffer));
            CHECK(load(first));
        }
        fly+=e.kind==catalog::SingleFlyable;
    }
    CHECK(fly==11 && singles==98);
    for (auto& e:catalog::variants) {
        Asset a{};
        CHECK(single(e,a));
    }
    for (auto& a:catalog::assemblies) {
        auto slot=load(a.packFile);
        CHECK(slot && slot->mesh.program);
    }
    for (auto& slot:cache) CHECK(slot.path);
    // Pin a complete sector, then request a thirty-third study. A queued
    // VAO is never recycled. On swap the least recent slot is reusable.
    sceneStart();
    const catalog::Entry* sector[33]{};
    unsigned n=0;
    for (auto& e:catalog::entries) if (e.kind<=catalog::SingleWorld && n<33) {
        unsigned j=0;
        while (j<n && strcmp(sector[j]->packFile,e.packFile)) ++j;
        if (j==n) sector[n++]=&e;
    }
    CHECK(n==33);
    for (unsigned j=0;j<32;++j) CHECK(submit(sector[j]->pak,10+j,10+j));
    CHECK(count==32 && !submit(sector[32]->pak,42,42));
    auto oldest=pending[0].asset.mesh;
    CHECK(submit(sector[1]->pak,11,11));
    onSwap();
    CHECK(submit(sector[32]->pak,42,42) && pending[0].asset.mesh==oldest);
    onSwap();
    CHECK(submit(sector[0]->pak,10,10));
    onSwap();
    sceneStart();
    // Module names alone never establish ownership.
    CHECK(!submit("BCARMIDB",1,100));
    CHECK(!submit("INODE2",2,103));
    CHECK(!count);
    onSwap();
    for (auto pak:{"ORION","BLADE","PEGASUS","ORION","SABLE"}) {
        Registers r{};
        r.event=Single;
        r.stack[1]=7;
        observe(r);
        r.event=Model;
        r.stack[0]=0x4107f6;
        r.stack[1]=77;
        observe(r);
        CHECK(current.context==SingleObject && current.object==7 && current.descriptor==77);
        glViewport(0,0,2880,2160);
        CHECK(!submit(pak,7,8,SingleObject,48));
        CHECK(!submit(pak,7,8,SingleObject,320,35));
        glEnable(GL_SCISSOR_TEST);
        glScissor(10,10,200,180);
        CHECK(!submit(pak,7,8,SingleObject));
        glDisable(GL_SCISSOR_TEST);
        glViewport(0,0,300,300);
        CHECK(!submit(pak,7,8,SingleObject));
        glViewport(0,0,2880,2160);
        CHECK(!submit("EBEACON",7,8,SingleObject));
        CHECK(submit(pak,7,8,SingleObject) && count==1);
        onSwap();
    }
    CHECK(glGetError()==GL_NO_ERROR);
    shutdown();
    CHECK(glGetError()==GL_NO_ERROR);
    for (auto& slot:cache) CHECK(!slot.mesh.program && !slot.path);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class FullBridgeTests(unittest.TestCase):
    def test_catalog(self):
        from tools.glide.engine_catalog import FILES
        from tools.glide.registry import pack_study

        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "full.exe"
            fixture = FIXTURE.split("    shape::Model model")[0] + FULL
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            compile_bridge(root, fixture, exe)
            self.assertEqual(len(FILES), 156)
            for name, path in FILES.items():
                if os.environ.get("BRIDGE_TEST_PACKS"):
                    shutil.copyfile(Path(os.environ["BRIDGE_TEST_PACKS"]) / path, root / path)
                else:
                    data = pack_study(name)
                    (root / path).write_bytes(data)
            subprocess.run([exe], cwd=root, check=True, timeout=360)
