"""WGL replay of queued bay shadows, docking cameras and Sol coating selection."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_renderer import INCLUDE


HOST = FIXTURE.split("int main()")[0] + r"""
#include "yard.h"
enum { GR_ORIGIN_UPPER_LEFT };
struct TVertexStruct { float ax,ay,az,bx,by,bz,cx,cy,cz; };
struct { int WindowWidth=640,WindowHeight=480;
         struct { int OriginInformation=GR_ORIGIN_UPPER_LEFT; } State; } Glide;
namespace architecture {
LAUNCH_BAY
}
static bool queued;
static int drains;
static void drain() {
    ++drains;
    if (!queued) return;
    queued=false;
    onFlush(); // Simulate reentry from the Glide triangle path.
    glPushAttrib(GL_ALL_ATTRIB_BITS);
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_ALWAYS);
    glDepthMask(GL_FALSE);
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA);
    glColor4f(0,0,0,.75f);
    glBegin(GL_TRIANGLES);
    glVertex2f(-1,-1); glVertex2f(3,-1); glVertex2f(-1,3);
    glEnd();
    glPopAttrib();
}
int main() {
""" + FIXTURE.split("int main() {")[1].split("    SetEnvironmentVariableA")[0] + r"""
    CHECK(api.load());
    claims().enabled=true;
    drainTriangles=drain;
    glViewport(0,0,2880,2160);
    glClearColor(1,1,1,1);
    static BYTE pixels[2][720*720][3];
    static float depth[720*720];
    for (Context kind:{Shipyard,SingleObject,MainWorld}) {
        for (int shadow=0;shadow<2;++shadow) {
            Registers sceneEvent{};
            sceneEvent.event=Scene;
            observe(sceneEvent);
            glMatrixMode(GL_PROJECTION);
            glLoadIdentity();
            glMatrixMode(GL_MODELVIEW);
            glLoadIdentity();
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            current.context=kind;
            current.object=1;
            current.instance={generation,1,1,{0,0,65},{.8f,0,.6f,0,1,0,-.6f,0,.8f},320,240,480,1,2000};
            strcpy_s(current.name,"ORION.PAK");
            CHECK(replace(current) && pending[0].asset.mesh);
            queued=shadow!=0;
            drains=0;
            onFlush();
            CHECK(drains==(kind==MainWorld ? 0 : 1));
            if (kind==MainWorld) { CHECK(queued==bool(shadow)); queued=false; continue; }
            RenderDrawTriangles();
            glReadPixels(1080,720,720,720,GL_RGB,GL_UNSIGNED_BYTE,pixels[shadow]);
            glReadPixels(1080,720,720,720,GL_DEPTH_COMPONENT,GL_FLOAT,depth);
        }
        if (kind==MainWorld) continue;
        unsigned hull=0,changed=0,background=0;
        for (int j=0;j<720*720;++j) {
            if (depth[j]<1) {
                ++hull;
                changed+=memcmp(pixels[0][j],pixels[1][j],3)!=0;
            } else background+=pixels[1][j][0]<100 && pixels[0][j][0]==255;
        }
        printf("context %d: %u hull pixels, %u overwritten\n",kind,hull,changed);
        CHECK(hull>1000 && background>1000 && !changed);
    }
    unsigned bases=0;
    for (const auto& a:catalog::assemblies) if (a.dockCount) {
        Module m={++bases,1,1,&a,true};
        Instance i={1,1,1,{},{1,0,0,0,1,0,0,0,1}};
        for (int k=0;k<a.dockCount;++k) {
            auto& d=catalog::docks[a.firstDock+k];
            auto at=[&](double distance,double x=0) {
                for (int j=0;j<3;++j) i.pos[j]=float(-d.point[j]-distance*d.outward[j]);
                i.pos[0]-=float(x);
                ++generation;
                return protectedDock(m,i);
            };
            CHECK(!at(16000));
            int extent=!strcmp(a.study,"frontier_starbase") ? 720 :
                       !strcmp(a.study,"sol_starbase") ? 500 : 320;
            double side=!strcmp(a.study,"mystery_starbase") ? 419 : 0;
            for (int z=extent;z>=0;z-=4) CHECK(at(z,side*z/extent));
            for (int x=0;x<=95;++x) CHECK(at(0,x));
            for (int z=0;z<=extent;z+=4) CHECK(at(-z,95));
            CHECK(!at(16000));
            if (!strcmp(a.study,"sol_starbase")) {
                CHECK(!at(680) && at(500) && at(680) && !at(800) && !at(680));
            }
            if (!strcmp(a.study,"ganymede_station") || !strcmp(a.study,"atlantic_casino")) {
                auto& next=catalog::docks[a.firstDock+(k+1)%a.dockCount];
                for (int step=0;step<=100;++step) {
                    for (int j=0;j<3;++j) i.pos[j]=-(d.point[j]*(100-step)+next.point[j]*step)/100;
                    CHECK(protectedDock(m,i));
                }
            }
        }
    }
    CHECK(bases==11);
    materials::Key runway{0x95f1bfc945f77a0cULL,0x1ca01373,128,128,5};
    TVertexStruct v{};
    for (int distance:{250,499,500,501,720,1000,1500}) {
        v.az=v.bz=v.cz=1.f/distance;
        CHECK(architecture::launchBay(runway,&v,1)==yard::Deck);
    }
    CHECK(glGetError()==GL_NO_ERROR);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class ShadowAndCutsceneTests(unittest.TestCase):
    def test_shadow_and_cutscene_lock(self):
        from tools.glide.engine_catalog import FILES
        from tools.glide.registry import pack_study

        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "shadow.exe"
            source = (INCLUDE / "architecture.cpp").read_text()
            launch = source[source.index("yard::Finish launchBay("):source.index("bool draw(")]
            compile_bridge(root, HOST.replace("LAUNCH_BAY", launch), exe)
            (root / FILES["kite"]).write_bytes(pack_study("kite"))
            subprocess.run([exe], check=True, cwd=root, timeout=90)
