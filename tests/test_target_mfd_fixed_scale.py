"""Exercise Target MFD dispatch, calibrated SHP1 spheres and UI clipping in x86 WGL."""
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_optionb_starbases_shipyard import HOST
from tests.test_renderer import INCLUDE


# Reuse the synthetic 19321 object and OCF layout from the shipyard host.
ASSEMBLY = HOST[HOST.index("        memset(objects"):HOST.index("        for (int pass=")]
SWEEP = r"""
    static int hud[512];
    hud[0x6b4/4]=85;
    hud[0x6b8/4]=75;
    const Word desc=root+0x18;
    presentation::active.wide=true;
    glViewport(0,0,3840,2160);
    glClearColor(0,0,0,0);
    auto begin=[&]() {
        send(MfdEnter,Word(hud),root);
        if (!ownsMfd() || mfd.inset[2]!=85) abort();
    };
    auto close=[&]() {
        send(Flush,0x42ae14);
        send(MfdLeave);
        if (ownsMfd() || glGetError()!=GL_NO_ERROR) abort();
    };
    put(root+0x58,model);
    strcpy_s((char*)model+0x70,32,"UNKNOWN.PAK");
    begin();
    send(Alternate,0x42ae03,desc);
    CHECK(!queue(desc));
    close();
    CHECK(!mfd.ok && mfd.fallback==1 && mfd.rejected==1);
    strcpy_s((char*)model+0x70,32,"DRONE.PAK");
    send(Scene);
    send(Dispatch,0,0,root);
    send(Model,0,desc);
    CHECK(queue(desc) && count==1 && claims().count==1);
    onFlush();
    begin();
    send(Alternate,0x42ae03,desc);
    CHECK(queue(desc) && count==1 && claims().count==1 && miniatureInstance.asset.mesh==pending[0].asset.mesh);
    close();
    onSwap();
    CHECK(!claims().count && !replaced());

    world_hulls::MiniatureHistory history{};
    world_hulls::Group group{};
    unsigned index=0;
    while (index<world_hulls::count && strcmp(world_hulls::profiles[index].label,"bora_miner")) ++index;
    CHECK(index<world_hulls::count);
    group.miniature=true;
    group.owners.words[index/64]|=1ull<<(index%64);
    group.triangles=8;
    group.box={20,390,65,429,.01,.02};
    group.hi={1,2,3};
    group.lo={0,0,0};
    registration::Frame pose{};
    bool oriented=true;
    CHECK(group.fit(pose,&oriented) && !oriented);
    pose.across={0,0,-1};
    pose.forward={1,0,0};
    history.update(pose,true,1);
    for (unsigned frame=2;frame<=121;++frame) {
        CHECK(group.fit(pose,&oriented) && !oriented && history.update(pose,oriented,frame));
        CHECK(pose.forward.x==1 && pose.across.z==-1);
    }
    CHECK(group.fit(pose,&oriented) && !history.update(pose,false,125));
    history.update(pose,true,126);
    ++pose.worldIndex;
    CHECK(!history.update(pose,false,127));
    CHECK(target_mfd::lens(1,2)>0 && std::isfinite(target_mfd::lens(1,2)));

    PFNGLBLITFRAMEBUFFERPROC blit;
    PFNGLGENFRAMEBUFFERSPROC gen;
    PFNGLBINDFRAMEBUFFERPROC bind;
    PFNGLFRAMEBUFFERTEXTURE2DPROC attachTexture;
    CHECK(entry(blit,"glBlitFramebuffer") && entry(gen,"glGenFramebuffers") &&
          entry(bind,"glBindFramebuffer") && entry(attachTexture,"glFramebufferTexture2D"));
    GLuint fbo,texture;
    gen(1,&fbo);
    glGenTextures(1,&texture);
    glBindTexture(GL_TEXTURE_2D,texture);
    glTexImage2D(GL_TEXTURE_2D,0,GL_RGBA8,3840,2160,0,GL_RGBA,GL_UNSIGNED_BYTE,nullptr);
    bind(GL_FRAMEBUFFER,fbo);
    attachTexture(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,texture,0);
    bind(GL_FRAMEBUFFER,0);
    std::vector<unsigned> pixels(3840*2160);
    for (const char* pak:{"DRONE.PAK","EBEACON.PAK","SGPOD.PAK","ORION.PAK","SBASE_N.OCF","GALCARRI.OCF"}) {
        bool cap=!strcmp(pak,"GALCARRI.OCF");
        if (strstr(pak,".OCF")) {
            for (const auto& a:catalog::assemblies) {
                if (strcmp(a.ocf,pak) || !strcmp(a.study,"zeus_carrier")) continue;
""" + ASSEMBLY + r"""
                if (cap) put(root+0xd8,Word(objects[1]));
                break;
            }
        } else strcpy_s((char*)model+0x70,32,pak);
        glClear(GL_COLOR_BUFFER_BIT);
        double maxError=0;
        for (int axis=0;axis<3;++axis) for (int degree=0;degree<360;++degree) {
            double angle=degree*3.141592653589793/180;
            float c=float(cos(angle)),s=float(sin(angle));
            float rotation[9]={};
            int x=(axis+1)%3,y=(axis+2)%3;
            rotation[axis*4]=1;
            rotation[x*4]=rotation[y*4]=c;
            rotation[3*x+y]=s;
            rotation[3*y+x]=-s;
            memcpy((void*)0x62c100,rotation,sizeof rotation);
            begin();
            send(Alternate,cap ? 0x411e44 : strstr(pak,".OCF") ? 0x40bf9c : 0x42ae03,desc);
            CHECK(current.context==TargetMfd && queue(desc));
            if (cap) {
                Word child=Word(objects[1])+0x18;
                send(Alternate,0x411ef8,Word(objects[2])+0x18);
                CHECK(!queue(Word(objects[2])+0x18));
                send(Alternate,0x411ef8,child);
                send(Multipart,0,child);
                CHECK(send(Queue,0,child));
            }
            CHECK(!count && !claims().count && !replaced());
            const auto& i=miniatureInstance;
            const auto& a=i.asset;
            double r2=0;
            for (int corner=0;corner<8;++corner) {
                double v[3]={},p[3]={};
                for (int k=0;k<3;++k) {
                    v[k]=a.offset[k];
                    for (int j=0;j<3;++j)
                        v[k]+=a.axes[j*3+k]*((corner&(1<<j)) ? a.mesh->high[j] : a.mesh->low[j]);
                }
                for (int j=0;j<9;++j) {
                    CHECK(std::abs(i.mat[j]-rotation[j])<1e-5);
                    p[j%3]+=i.mat[j]*v[j/3];
                }
                r2=(std::max)(r2,p[0]*p[0]+p[1]*p[1]+p[2]*p[2]);
            }
            double diameter=2*i.focal*sqrt(r2/(i.pos[2]*i.pos[2]-r2));
            maxError=(std::max)(maxError,std::abs(diameter-64.86));
            CHECK(i.cx==49.5 && i.cy==406.5 && maxError<.0001);
            close();
        }
        for (int h:{1080,1440,2160}) {
            const int w=h*16/9;
            bind(GL_DRAW_FRAMEBUFFER,fbo);
            blit(0,0,3840,2160,0,0,w,h,GL_COLOR_BUFFER_BIT,GL_NEAREST);
            bind(GL_READ_FRAMEBUFFER,fbo);
            glReadPixels(0,0,w,h,GL_RGBA,GL_UNSIGNED_BYTE,pixels.data());
            bind(GL_FRAMEBUFFER,0);
            unsigned lit=0,escaped=0;
            for (int y=0;y<h;++y) for (int x=0;x<w;++x) if (pixels[y*w+x]&0xffffff) {
                ++lit;
                if (x<w/8+7*h/480 || x>=w/8+92*h/480 || y<36*h/480 || y>=111*h/480) ++escaped;
            }
            printf("%s %dp pixels=%u escaped=%u max_error=%.8f\n",pak,h,lit,escaped,maxError);
            CHECK(lit>100 && !escaped && glGetError()==GL_NO_ERROR);
        }
    }
    CHECK(mfd.ok==6481);
    shutdown();
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 WGL")
class TargetMfd(unittest.TestCase):
    def test_fixed_scale(self):
        from tools.glide.engine_catalog import FILES
        from tools.glide.registry import pack_study

        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "target.exe"
            fixture = (FIXTURE.split("    shape::Model model")[0] +
                       HOST.split("    glViewport")[0] + SWEEP)
            for key, data in (("IMAGE", b"synthetic image\0"), ("NOP", b"\x90"*5), ("CALL", b"\xe8\x0b\0\0\0")):
                fixture = fixture.replace(key + "_HASH", sha256(data).hexdigest())
            bridge = (INCLUDE / "engine_bridge.cpp").read_text()
            fixture = fixture.replace('#include "engine_bridge.cpp"', bridge + '\n#include "world_hulls.h"')
            fixture = fixture.replace("constexpr Word first=", "const Word first=")
            fixture = fixture.replace("constexpr Word yardFirst=", "const Word yardFirst=")
            fixture = re.sub(r"0x(?:52|55|58|62|66|6b)[0-9a-f]{4}\b",
                             lambda m: f"(unsigned(hostData)+{m[0]}-0x520000)", fixture)
            fixture = "alignas(16) static unsigned char hostData[0x1a0000];\n" + fixture
            compile_bridge(root, fixture, exe)
            for name in ("bora_miner", "training_beacon", "training_mine", "kite", "alpha_starbase", "galspan_carrier"):
                path = FILES[name]
                if os.environ.get("BRIDGE_TEST_PACKS"):
                    shutil.copyfile(Path(os.environ["BRIDGE_TEST_PACKS"]) / path, root / path)
                else:
                    (root / path).write_bytes(pack_study(name))
            subprocess.run([exe], cwd=root, check=True, timeout=360)
