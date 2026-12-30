"""Exercise the real SHP1 renderer with synthetic multipart records, without a game process."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from tests.test_engine_bridge import compile_bridge
from tools.studio import tcg_gates_faithful as gates
from tools.glide import registry

FIXTURE = r"""
#include "engine_bridge.cpp"
#include "gate_rig.h"
#pragma comment(lib,"bcrypt")
#pragma comment(lib,"user32")
#pragma comment(lib,"gdi32")
#pragma comment(lib,"opengl32")
void RenderDrawTriangles() {}
namespace presentation {
Layout active{};
WorldView::WorldView(bool,bool) {}
WorldView::~WorldView() {}
}
#define CHECK(x) do { if (!(x)) { printf("failed %d: %s\n",__LINE__,#x); return 1; } } while (0)
using namespace gate_rig;
using engine_bridge::Instance;
static_assert(_MSVC_LANG==201402L,"C++14 required");
static_assert(sizeof(void*)==4,"x86 multipart ABI");
struct Host {
    Word gate[64]{}, center[64]{}, lod[3+34*11]{};
    Host() {
        gate[0x60/4]=Word(gate);
        gate[0xd8/4]=Word(center);
        lod[2]=12;
    }
    bool capture(Kind k,GatePose& pose) {
        return capturePose(k,Word(gate)+0x18,Word(lod+3),Word(lod),pose);
    }
    void angle(int j,int axis,double degrees) {
        lod[4+j*11+axis]=Word(int32_t(round(degrees*(512*65536)/360)));
    }
    void prepare(Kind kind,int frame) {
        // Opening 00..03 then closing 01..03. First closing frame starts
        // from the same endpoint as a sector-loaded resting open gate.
        const float relay[][3]={{},{-60},{-60,-15,-15},{-60,-15,-38.5f},
                                {-60,-15,-15},{-60},{}};
        const float mega[][5]={{},{20,30,0,0,-20},{20,30,40,0,-40},{0,30,40,60,-60},
                               {20,0,40,60,-40},{20,0,0,60,-40},{}};
        gate[0x5c/4]=frame%3 ? 0x425800 : 0x425ba0;
        center[0xe8/4]=frame>0 && frame<=3;
        lod[1]=joints(kind);
        angle(2,2,120); angle(3,2,-120);
        for (int s=0;s<6;++s) {
            int sign=s%2 ? -1 : 1;
            if (kind==Kind::Relay) {
                angle(4+s,0,sign*relay[frame][0]);
                angle(10+2*s,0,sign*relay[frame][1]);
                angle(11+2*s,0,sign*relay[frame][2]);
            } else {
                for (int j=0;j<5;++j)
                    angle(4+s+6*j,j==0 ? 1 : j==4 ? 0 : 2,sign*mega[frame][j]);
            }
        }
    }
};

int occupied(int cx,int radius) {
    std::vector<unsigned char> rgb(3*4*radius*radius);
    glPixelStorei(GL_PACK_ALIGNMENT,1);
    glReadPixels(cx-radius,1080-radius,2*radius,2*radius,GL_RGB,GL_UNSIGNED_BYTE,rgb.data());
    int n=0;
    for (int y=-radius;y<radius;++y) for (int x=-radius;x<radius;++x) {
        int at=3*((y+radius)*2*radius+x+radius);
        if ((x+.5)*(x+.5)+(y+.5)*(y+.5)<radius*radius &&
            (rgb[at] || rgb[at+1] || rgb[at+2])) ++n;
    }
    return n;
}

int main() {
    HWND h=CreateWindowA("STATIC","",WS_POPUP,0,0,3840,2160,nullptr,nullptr,nullptr,nullptr);
    HDC dc=GetDC(h);
    PIXELFORMATDESCRIPTOR pf={sizeof(pf),1,PFD_DRAW_TO_WINDOW|PFD_SUPPORT_OPENGL,PFD_TYPE_RGBA,32};
    pf.cDepthBits=24;
    CHECK(SetPixelFormat(dc,ChoosePixelFormat(dc,&pf),&pf));
    HGLRC rc=wglCreateContext(dc);
    CHECK(wglMakeCurrent(dc,rc));
    printf("%s\n",glGetString(GL_RENDERER));
    glViewport(0,0,3840,2160);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0,640,360,0,-1,0);
    glMatrixMode(GL_MODELVIEW);
    CHECK(classify("ACLRNG.PAK")==Kind::None && classify(nullptr)==Kind::None);
    CHECK(classify("stargate.pak")==Kind::Relay && classify("MEGAGATE.PAK")==Kind::Mega);
    for (Kind k:{Kind::Relay,Kind::Mega}) {
        bool relay=k==Kind::Relay;
        Host host;
        GatePose pose{},closed{},opened{};
        host.prepare(k,0);
        CHECK(host.capture(k,closed));
        CHECK(!capturePose(k,0,0,0,pose));
        CHECK(!capturePose(k,0x12345000,0x2345600c,0x23456000,pose));
        host.lod[1]--;
        CHECK(!host.capture(k,pose) && pose.kind==Kind::None);
        host.lod[1]++;
        host.lod[2]++;
        CHECK(!host.capture(k,pose));
        host.lod[2]--;
        host.gate[0x60/4]++;
        CHECK(!host.capture(k,pose));
        host.gate[0x60/4]--;
        const char* path=relay ? "Lab_relay.pack" : "Lab_mega_gate.pack";
        FILE* file=fopen(path,"rb");
        CHECK(file);
        fseek(file,0,SEEK_END);
        std::vector<uint8_t> bytes(ftell(file));
        rewind(file);
        CHECK(fread(bytes.data(),1,bytes.size(),file)==bytes.size());
        fclose(file);
        shape::Model model{};
        engine_bridge::Resident mesh;
        CHECK(shape::parse(bytes.data(),bytes.size(),model) && mesh.upload(model));
        Instance i{};
        i.objectPtr=i.modelPtr=1;
        i.asset.mesh=&mesh;
        i.mat[0]=i.mat[4]=i.mat[8]=1;
        i.asset.axes[0]=i.asset.axes[4]=i.asset.axes[8]=relay ? 2.f : 4.f;
        i.pos[2]=10000;
        i.focal=relay ? 30000.f : 12000.f;
        i.nearZ=1; i.farZ=20000; i.cy=180; i.cx=160;
        int radius=relay ? 450 : 360;
        CHECK(!draw(pose,i));
        mesh.levels[1].parts[0].material.indices++;
        CHECK(!compatible(closed,i));
        mesh.levels[1].parts[0].material.indices--;
        for (unsigned lod:{0u,1u}) {
            mesh.threshold=lod ? 4096 : 1;
            int pixels[7]{};
            for (int f=0;f<7;f++) {
                host.prepare(k,f);
                CHECK(host.capture(k,pose));
                CHECK(pose.state==unsigned(f>0 && f<=3));
                CHECK(pose.callback==(f%3 ? 0x425800u : 0x425ba0u));
                if (f==3) opened=pose;
                if (f==2) {
                    int axis=relay ? 0 : 1;
                    CHECK(pose.angles[4][axis]==-pose.angles[5][axis]);
                    CHECK(fabs(pose.angles[4][axis]*detail::radians-(relay ? -60 : 20)*3.14159265/180)<1e-6);
                    detail::Matrix a[34],b[34];
                    detail::transforms(pose,a);
                    auto changed=pose;
                    changed.angles[relay ? 10 : 4][axis]=0;
                    detail::transforms(changed,b);
                    CHECK(memcmp(&a[10],&b[10],sizeof(a[10])));
                    CHECK(!memcmp(&a[11],&b[11],sizeof(a[11])));
                }
                glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
                CHECK(draw(pose,i));
                pixels[f]=occupied(960,radius);
                CHECK(glGetError()==GL_NO_ERROR);
            }
            printf("%s LOD %u bore",path,lod);
            for (int n:pixels) printf(" %d",n);
            puts("");
            CHECK(pixels[0]>10000 && pixels[3]==0 && pixels[6]==pixels[0]);
            CHECK(pixels[2]!=pixels[0] && pixels[4]!=pixels[0]);
            GatePose start{};
            host.prepare(k,1);
            CHECK(host.capture(k,start));
            host.prepare(k,2);
            CHECK(host.capture(k,pose));
            for (int j=0;j<34;++j) for (int axis=0;axis<3;++axis)
                pose.angles[j][axis]=(pose.angles[j][axis]+start.angles[j][axis])/2;
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            CHECK(draw(pose,i));
            int tween=occupied(960,radius);
            CHECK(tween!=pixels[2] && tween!=pixels[1]);
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
            CHECK(draw(closed,i));
            i.cx=480;
            CHECK(draw(opened,i));
            CHECK(occupied(960,radius)==pixels[0] && occupied(2880,radius)==0);
            CHECK(occupied(2880,850)>10000);
            i.cx=160;
        }
        detail::Matrix endpoint[34]{};
        detail::transforms(opened,endpoint);
        FILE* result=fopen(relay ? "relay.bin" : "mega_gate.bin","wb");
        CHECK(result && fwrite(endpoint,sizeof(endpoint),1,result)==1);
        fclose(result);
        mesh.release();
    }
    CHECK(glGetError()==GL_NO_ERROR);
    wglMakeCurrent(nullptr,nullptr);
    wglDeleteContext(rc);
    ReleaseDC(h,dc);
    DestroyWindow(h);
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires MSVC x86 and WGL")
class GateArticulation(unittest.TestCase):
    def test_multipart(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / "gates.exe"
            with patch.dict(os.environ, {"_CL_": "/std:c++14"}):
                compile_bridge(root, FIXTURE, exe)
            for key in ("relay", "mega_gate"):
                (root / f"Lab_{key}.pack").write_bytes(registry.pack_study(key))
            subprocess.run([exe], cwd=root, check=True, timeout=60)
            # Compare every live joint that owns geometry against the independent
            # Blender open-pose authoring transforms, including reflected houses.
            for key, unit in (("relay", 2), ("mega_gate", 4)):
                mats = np.fromfile(root / f"{key}.bin", dtype="<f4").reshape(34, 4, 4)
                actions = gates.mechanisms(key)
                for name, _, _ in gates.build(key, False).bodies:
                    mount, group = name.split()
                    turn = gates.mounting(key, int(mount[0]) - 1, 1 if mount[1] == "A" else -1)
                    expected = turn @ actions.get(group, np.eye(4)) @ np.linalg.inv(turn)
                    expected[:3, 3] /= unit
                    np.testing.assert_allclose(
                        mats[gates.joint_index(name)].T, expected, atol=2e-5, err_msg=name
                    )
