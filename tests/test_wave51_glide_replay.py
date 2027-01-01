"""Replay the 19321 post-flush fog fan and linked capital callbacks on WGL."""
from hashlib import sha256
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_optionb_starbases_shipyard import HOST
from tests.test_renderer import INCLUDE
from tests.test_target_mfd_fixed_scale import ASSEMBLY
from tools.glide import registry, world_packs


REPLAY = HOST.split("    glViewport")[0] + r"""
    presentation::active.wide=true;
    presentation::active.height=1215;
    glViewport(0,0,2160,1215);
    forceDockProtect=false;
    for (auto name:{"SBASE_M.OCF","LUXLINER.OCF","GALCARRI.OCF"}) {
        send(Scene);
        for (const auto& a:catalog::assemblies) {
            if (strcmp(a.ocf,name)) continue;
            bool cap=strcmp(name,"SBASE_M.OCF")!=0;
""" + ASSEMBLY + r"""
            const Word desc=root+0x18;
            if (cap) {
                put(root+0x70,0x411d80);
                for (int k=1;k<a.count;++k) put(Word(objects[k-1])+0xd8,Word(objects[k]));
                static int hud[512];
                hud[0x6b4/4]=85; hud[0x6b8/4]=75;
                glClearColor(0,0,0,1);
                glClear(GL_COLOR_BUFFER_BIT);
                send(MfdEnter,Word(hud),root);
                send(Alternate,0x411e44,desc);
                CHECK(queue(desc) && mfd.count==a.count-1 && !reasons.partInvalid);
                for (int k=1;k<a.count;++k) {
                    const Word d=Word(objects[k])+0x18;
                    send(Alternate,0x411ef8,d);
                    CHECK(queue(d));
                }
                send(Flush,0x42ae14);
                send(MfdLeave);
                CHECK(!mfd.rejected && !mfd.fallback && !count);
                const auto inset=presentation::active.clip(7,369,92,444,presentation::Origin::UpperLeft).viewport;
                std::vector<unsigned> preview(inset.width*inset.height);
                glReadPixels(inset.x,inset.y,inset.width,inset.height,GL_RGBA,GL_UNSIGNED_BYTE,preview.data());
                CHECK(std::count_if(preview.begin(),preview.end(),[](unsigned p){ return (p&0xffffff)!=0; })>100);
                if (strcmp(name,"GALCARRI.OCF")) break;
                send(Dispatch,0,0,root); send(Model,0x4107f6,desc);
                CHECK(queue(desc) && count==1 && contexts[0]==Assembly);
                int k=0;
                for (const auto& kit:catalog::subsystems) {
                    ++k;
                    Word obj=Word(objects[k]), d=obj+0x18;
                    put(obj+0x70,0x412a30);
                    put(Word(parts[k])+0x34,2);
                    strcpy_s((char*)models[k]+0x70,32,kit.pak);
                    put(d+0x28,k*65536+1); put(d+0x30,120<<16);
                    send(Dispatch,0,0,obj); send(Model,0x4107f6,d);
                    CHECK(queue(d) && count==k+1 && totals.subsystems==k);
                    CHECK(children[k].root==root && children[k].index==k);
                    CHECK(!strcmp(pending[k].asset.study,kit.pak));
                    CHECK(pending[k].pos[0]*65536==k*65536+1 && pending[k].pos[2]==120);
                    CHECK(!memcmp(pending[k].mat,(void*)0x62c100,sizeof basis));
                }
                onFlush();
                const Word target=Word(objects[1]);
                send(MfdEnter,Word(hud),target);
                send(Alternate,0x42ae03,target+0x18);
                CHECK(queue(target+0x18) && miniatureInstance.asset.mesh==pending[1].asset.mesh);
                send(Flush,0x42ae14);
                send(MfdLeave);
                CHECK(drawn==10 && !reasons.partInvalid && glGetError()==GL_NO_ERROR);
                break;
            }
            // QA frame 1538 lens and player position, looking back toward the bay.
            put(0x666ae4,8192); put(0x666ae8,1500<<16); put(0x6b0834,687);
            float facing[]={-1,0,0,0,1,0,0,0,-1};
            memcpy((void*)0x62c100,facing,sizeof facing);
            put(root+0x40,46<<16); put(root+0x44,Word(-312*65536)); put(root+0x48,1604<<16);
            glClearColor(0,0,0,1); glClearDepth(1);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            send(Dispatch,0,0,root); send(Model,0x4107f6,desc);
            CHECK(queue(desc) && twilightView());
            onFlush();
            auto readFrame=[] {
                std::vector<unsigned> pixels(2160*1215);
                glReadPixels(0,0,2160,1215,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
                return pixels;
            };
            auto station=readFrame();
            const Word ship=Word(objects[400]);
            put(ship+0x58,Word(models[400]));
            strcpy_s((char*)models[400]+0x70,32,"orion.pak");
            put(ship+0x40,Word(int(-1.56473*65536)));
            put(ship+0x44,Word(int(3.48503*65536)));
            put(ship+0x48,Word(int(120.368*65536)));
            send(Dispatch,0,0,ship); send(Model,0x4107f6,ship+0x18);
            CHECK(queue(ship+0x18) && count==2);
            onFlush();
            auto scene=readFrame();
            struct Tri { float ax,ay,az,bx,by,bz,cx,cy,cz; };
            Tri fan[]={{0,0,1.f,639,0,1.f,320,240,1.f},{639,0,1.f,639,479,1.f,320,240,1.f},
                       {639,479,1.f,0,479,1.f,320,240,1.f},{0,479,1.f,0,0,1.f,320,240,1.f}};
            CHECK(twilightFan(fan,4));
            fan[0].cx=300; CHECK(!twilightFan(fan,4)); fan[0].cx=320;
            glEnable(GL_DEPTH_TEST);
            glDepthFunc(GL_LEQUAL);
            glMatrixMode(GL_MODELVIEW); glLoadIdentity();
            glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrtho(0,639,479,0,-1,0);
            {
                CloudDepth guard(twilightFan(fan,4));
                glColor3ub(0,0,8);
                glBegin(GL_TRIANGLES);
                for (auto& t:fan) {
                    glVertex3fv(&t.ax); glVertex3fv(&t.bx); glVertex3fv(&t.cx);
                }
                glEnd();
            }
            CHECK(glIsEnabled(GL_DEPTH_TEST));
            auto result=readFrame();
            int base=0,orion=0,sky=0;
            for (size_t i=0;i<scene.size();++i) {
                if (scene[i]&0xffff) {
                    CHECK(scene[i]==result[i]);
                    if (station[i]==scene[i]) ++base; else ++orion;
                } else if ((result[i]&0xffffff)==0x080000) ++sky;
            }
            printf("SBASE_M=%d ORION=%d fog=%d\n",base,orion,sky);
            CHECK(base>1000 && orion>100 && sky>1000);
            // With stock depth restored the same sheet obscures the scene.
            glBegin(GL_TRIANGLES);
            for (auto& t:fan) {
                glVertex3fv(&t.ax); glVertex3fv(&t.bx); glVertex3fv(&t.cx);
            }
            glEnd();
            auto blind=readFrame();
            CHECK(std::all_of(blind.begin(),blind.end(),[](unsigned p){ return (p&0xffffff)==0x080000; }));
            break;
        }
    }
    CHECK(!twilightView() && mfd.ok==3 && totals.subsystems==9);
    static BYTE background[512];
    put(0x5b9084,Word(background));
    put(Word(background)+0xdc,1);
    strcpy_s((char*)background+0x124,32,"FOGDBLU.PCX");
    send(Scene); CHECK(twilightView());
    put(0x666ae8,18750<<16);
    send(Scene); CHECK(!twilightView());
    shutdown();
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class Replay(unittest.TestCase):
    def test_twilight_and_capitals(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "replay.exe"
            fixture = FIXTURE.split("    shape::Model model")[0] + REPLAY
            fixture = fixture.replace('#include "engine_bridge.cpp"', (INCLUDE / "engine_bridge.cpp").read_text())
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            fixture = fixture.replace("constexpr Word", "const Word")
            fixture = re.sub(r"0x(?:52|55|56|58|5a|5b|62|66|6b)[0-9a-f]{4}\b",
                             lambda m: f"(unsigned(host)+{m[0]}-0x520000)", fixture)
            fixture = "alignas(16) static unsigned char host[0x1a0000];\n" + fixture
            compile_bridge(root, fixture, exe)
            for name in ("mystery_starbase", "luxury_liner", "galspan_carrier", "kite"):
                path = "LabShape.pack" if name == "kite" else f"Lab_{name}.pack"
                (root / path).write_bytes(registry.pack_study(name))
            for name in world_packs.SUBSYSTEMS.values():
                (root / f"Lab_cap_{name}.pack").write_bytes(registry.pack_study(f"cap_{name}"))
            subprocess.run([exe], cwd=root, check=True, timeout=90)
            log = (root / "OpenGLid.log").read_text()
            self.assertIn("subsystems=9 cloudBatches=1", log)
            self.assertIn("mfd_rejected=0", log)
            self.assertIn("partInvalid=0", log)
