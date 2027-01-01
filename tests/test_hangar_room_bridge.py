"""Exercise build 19321 room dispatch against a private synthetic address space."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_renderer import INCLUDE
from tools.glide import model, registry


ROOM = r"""
    claims().enabled=true;
    glViewport(0,0,2880,2160);
    glEnable(GL_SCISSOR_TEST);
    glScissor(120,80,2500,1800);
    *reinterpret_cast<float*>(0x666aec)=1.f/65536;
    *reinterpret_cast<float*>(0x55f238)=65536;
    *reinterpret_cast<float*>(0x6b082c)=318;
    *reinterpret_cast<float*>(0x6b0830)=238;
    *reinterpret_cast<int*>(0x6b0834)=420;
    *reinterpret_cast<int*>(0x666ae4)=65536;
    *reinterpret_cast<int*>(0x666ae8)=1024*65536;
    for (int j=0;j<3;++j) reinterpret_cast<float*>(0x62c100)[4*j]=1;
    char* bas=reinterpret_cast<char*>(0x587a44);
    strcpy_s(bas,16,"HUBHANG.PAK");
    static char pak[160];
    auto queue=[&](Event event,Word address,Word desc,const char* name) {
        *reinterpret_cast<Word*>(desc+0x40)=Word(pak);
        *reinterpret_cast<int*>(desc+0x30)=60*65536;
        strcpy_s(pak+0x70,32,name);
        Registers r{};
        r.event=event;
        r.stack[0]=address;
        r.stack[1]=desc;
        observe(r);
        r.event=Basis;
        r.edi=desc;
        observe(r);
        r.event=Queue;
        r.stack[5]=desc;
        return observe(r);
    };
    const auto room=[](const char* name) { return catalog::findRoom(name); };
    CHECK(_countof(catalog::hangarRooms)==8 && !room("HANGER.PAK") && !room("HUBHANG"));
    for (const auto& entry:catalog::hangarRooms) {
        CHECK(room(entry.pak)==&entry && catalog::find(entry.pak)->kind==catalog::LaunchBay);
    }
    CHECK(forceDockProtect);
    SetEnvironmentVariableA("TACHYON_FORCE_DOCK_PROTECT","1");
    configureDocks();
    CHECK(forceDockProtect);
    SetEnvironmentVariableA("TACHYON_FORCE_DOCK_PROTECT",nullptr);
    SetEnvironmentVariableA("TACHYON_CERTIFIED_DOCK_4K","0");
    configureDocks();
    CHECK(forceDockProtect);
    SetEnvironmentVariableA("TACHYON_CERTIFIED_DOCK_4K",nullptr);
    configureDocks();
    CHECK(!forceDockProtect);
    unsigned certified=0;
    for (const auto& a:catalog::assemblies) {
        bool clear=!strncmp(a.ocf,"SBASE_",6);
        CHECK(clear==catalog::certifiedDock(a));
        if (a.dockCount) {
            CHECK(useDockGuard(a)!=clear);
            forceDockProtect=true;
            CHECK(useDockGuard(a));
            forceDockProtect=false;
        }
        certified+=clear;
    }
    CHECK(certified==8);
    CHECK(!queue(Alternate,0x4860d5,roomDescriptor,bas));
    CHECK(!queue(Model,0x4860d5,roomDescriptor+0x50,bas));
    CHECK(!queue(Model,0x4860fb,roomDescriptor,bas));
    CHECK(!queue(Alternate,0x486119,roomDescriptor,bas));
    CHECK(!queue(Model,0x4860d5,roomDescriptor,"AGTHANG.PAK"));
    CHECK(!queue(Model,0x4860d5,roomDescriptor,"ORION.PAK"));
    CHECK(!count && !reasons.loadFail);
    for (int j=0;j<2;++j) CHECK(!queue(Model,0x4860d5,roomDescriptor,bas));
    CHECK(!count && reasons.loadFail==2 && failureCount==1);
    const char* path=room(bas)->packFile;
    CHECK(CopyFileA("bad.pack",path,true));
    CHECK(!queue(Model,0x4860d5,roomDescriptor,bas) && !count);
    CHECK(CopyFileA("valid.pack",path,false));
    glEnable(0xffffffffu); // unrelated GL_INVALID_ENUM left by an earlier draw
    CHECK(queue(Model,0x4860d5,roomDescriptor,"hubhang.pak"));
    CHECK(count==1 && contexts[0]==HangarRoom && totals.hangarRooms==1);
    CHECK(pending[0].focal==420 && pending[0].cx==318 && pending[0].pos[2]==60);
    CHECK(pending[0].asset.axes[4]==4 && pending[0].asset.mesh && glGetError()==GL_NO_ERROR);
    CHECK(!queue(Model,0x4860fb,roomDescriptor+0x50,bas));
    for (Word j=0;j<5;++j) {
        const Word desc=yardFirst+j*yardStride;
        *reinterpret_cast<Word*>(desc-0x118)=1;
        CHECK(queue(Alternate,0x486119,desc,"ORION.PAK"));
        CHECK(contexts[j+1]==Shipyard && pending[j+1].objectPtr==desc-0x118);
    }
    CHECK(count==6 && !drawn);
    onFlush();
    CHECK(drawn==6 && totals.shipyard==5 && glGetError()==GL_NO_ERROR);
    GLint box[4];
    glGetIntegerv(GL_SCISSOR_BOX,box);
    CHECK(glIsEnabled(GL_SCISSOR_TEST) && box[0]==120 && box[1]==80 && box[2]==2500 && box[3]==1800);
    onSwap();
    // Actual room packets, looking forward from inside each bay. Seed the
    // wings with the old menu colour and stale near depth before each pass.
    for (const auto& entry:catalog::hangarRooms) {
        strcpy_s(bas,16,entry.pak);
        for (int width:{1620,2160,3840}) {
            auto& layout=presentation::active;
            layout.wide=width!=1620;
            layout.height=width==3840 ? 2160 : 1215;
            const auto safe=layout.safe();
            glDisable(GL_SCISSOR_TEST);
            glClearColor(0,1,0,1); glClearDepth(0);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            glViewport(safe.x,0,safe.width,safe.height);
            glScissor(safe.x,0,safe.width,safe.height);
            glEnable(GL_SCISSOR_TEST);
            glClearDepth(1);
            glClear(GL_DEPTH_BUFFER_BIT);
            // The presentation swap normally consumes this flag. Require
            // fresh evidence for the brightness pass from every room packet.
            presentation::roomSubmitted()=false;
            CHECK(queue(Model,0x4860d5,roomDescriptor,bas));
            pending[0].pos[2]=0;
            for (Word j=0;j<5;++j) {
                CHECK(queue(Alternate,0x486119,yardFirst+j*yardStride,"ORION.PAK"));
                pending[j+1].pos[0]=float(int(j)-2)*15;
            }
            onFlush();
            CHECK(drawn==6 && presentation::roomSubmitted() && glGetError()==GL_NO_ERROR);
            glGetIntegerv(GL_VIEWPORT,box);
            CHECK(box[0]==safe.x && box[2]==safe.width && box[3]==safe.height);
            glGetIntegerv(GL_SCISSOR_BOX,box);
            CHECK(box[0]==safe.x && box[2]==safe.width);
            for (int x:{width/12,width/2,width-width/12}) {
                std::vector<unsigned char> pixels(4*safe.height);
                glReadPixels(x,0,1,safe.height,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
                int lit=0;
                for (int y=0;y<safe.height;++y) {
                    const auto p=&pixels[y*4];
                    lit+=p[0]+p[2]>8;
                }
                printf("%s %d x=%d lit=%d\n",bas,width,x,lit);
                CHECK(lit>safe.height/8);
            }
            onSwap();
        }
    }
    cutsceneBudget=2;
    const Word player=roomDescriptor+0x200;
    *reinterpret_cast<Word*>(0x5b3300)=player;
    Registers r{};
    r.event=Scene;
    observe(r);
    r.event=Dispatch;
    r.eax=player;
    observe(r);
    CHECK(queue(Model,0x4107f6,player+0x18,"ORION.PAK"));
    onFlush();
    CHECK(playerView.draw.triangles && playerView.draw.level>=0);
    onSwap();
    CHECK(cutsceneBudget==1);
    shutdown();
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class HangarRoomBridge(unittest.TestCase):
    def test_room_and_slots(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "room.exe"
            fixture = FIXTURE.split("    shape::Model model")[0] + ROOM
            source = (INCLUDE / "engine_bridge.cpp").read_text()
            fixture = fixture.replace('#include "engine_bridge.cpp"', source)
            # Relocate game globals without reserving fixed addresses under ASLR.
            fixture = fixture.replace("constexpr Word roomDescriptor", "const Word roomDescriptor")
            fixture = fixture.replace("constexpr Word yardFirst", "const Word yardFirst")
            fixture = fixture.replace("constexpr Word first=yardFirst", "const Word first=yardFirst")
            fixture = re.sub(r"0x(?:55|56|58|5b|62|66|6b)[0-9a-f]{4}\b",
                             lambda m: f"(unsigned(host)+{m[0]}-0x550000)", fixture)
            fixture = "alignas(16) static unsigned char host[0x170000];\n" + fixture
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            compile_bridge(root, fixture, exe)
            data = model.pack("kite")[1]
            for name, pak in registry.ROOMS.items():
                path = "valid.pack" if pak == "HUBHANG.PAK" else f"Lab_{name}.pack"
                (root / path).write_bytes(registry.pack_study(name))
            (root / "LabShape.pack").write_bytes(data)
            (root / "bad.pack").write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
            subprocess.run([exe], cwd=root, check=True, timeout=60)
            log = (root / "OpenGLid.log").read_text()
            self.assertEqual(log.count("Bridge load failure:"), 2)
            self.assertIn("stage=open", log)
            self.assertIn("stage=crc", log)
            self.assertIn("staleGlError=0x500", log)
            self.assertIn("Bridge retry success:", log)
            self.assertIn("hangarRooms=25", log)
            self.assertEqual(log.count("Cutscene:"), 1)
            self.assertIn("dispatch=1 category=0 accepted=1 suppressed=1 fallback=0 culled=0", log)
