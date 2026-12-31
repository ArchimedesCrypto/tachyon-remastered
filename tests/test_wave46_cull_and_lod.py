"""Count real x86 WGL submissions and compare synthetic 4K frames."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge


PROBE = r"""
#include <windows.h>
#include <GL/gl.h>
static unsigned submissions;
static GLsizei lastIndices;
static void recordDraw(GLenum mode,GLsizei n,GLenum type,const void* indices) {
    ++submissions;
    lastIndices=n;
    glDrawElements(mode,n,type,indices);
}
#define glDrawElements recordDraw
""" + FIXTURE.split("    SetEnvironmentVariableA")[0] + r"""
#undef glDrawElements
    // Let onSwap advance the real frame clock without installing any hooks.
    code=(BYTE*)VirtualAlloc(nullptr,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
    CHECK(code);
    presentation::active.wide=true;
    presentation::WorldView view(false,true);
    glViewport(0,0,3840,2160);
    shape::Model model{};
    model.threshold=180;
    shape::Part part{};
    part.surface.indices=6;
    part.surface.emission[0]=2;
    part.surface.tint[0]=part.surface.tint[3]=1;
    part.vertices={{{-1,-1,0}},{{1,-1,0}},{{0,1,-1}}};
    for (auto& v:part.vertices) v.normal[2]=-1;
    part.indices={0,1,2,0,1,2};
    model.levels[0].parts.push_back(part);
    part.surface.indices=3;
    part.indices.resize(3);
    model.levels[1].parts.push_back(part);
    static Resident mesh;
    CHECK(mesh.upload(model));
    Instance i={1,42,8,{0,0,10},{1,0,0,0,1,0,0,0,1},320,240,180,1,100};
    i.asset={0,{1,0,0,0,1,0,0,0,1},{},&mesh};
    auto submit=[&](Context kind=MainWorld) {
        submissions=lastIndices=0;
        if (!admit(i,kind)) return false;
        onFlush();
        bool ok=drawn==1 && replaced();
        onSwap();
        return ok && !glGetError();
    };
    char expected[16]{};
    CHECK(GetEnvironmentVariableA("EXPECTED_LOD_SCALE",expected,sizeof expected));
    const float scale=float(atof(expected));
    CHECK(lodScale()==scale);
    // Height = 2*focal/(10-1) logical pixels, hence exactly focal
    // pixels at 2160p. Use fresh identities to measure initial selection.
    for (int height:{1080,1215,1440,2160}) {
        glViewport(0,0,height*16/9,height);
        for (float size:{179.f,181.f}) {
            ++i.objectPtr;
            i.focal=size*scale;
            CHECK(submit() && submissions==1 && lastIndices==(size<180 ? 3 : 6));
        }
    }
    // Near holds down to 158.4, Far up to 201.6.
    const struct { float size; int indices; } steps[]={
        {161,6},{182,6},{178,6},{159,6},{158,3},{179,3},{181,3},{201,3},{202,6}
    };
    for (auto step:steps) {
        i.focal=step.size*scale;
        CHECK(submit() && submissions==1 && lastIndices==step.indices);
    }
    onSwap();
    i.focal=179*scale;
    CHECK(submit() && lastIndices==3);
    printf("scale %.2f: four resolutions, hysteresis and idle expiry passed\n",scale);
    if (scale!=1) { mesh.release(); shutdown(); return 0; }

    i.focal=180;
    for (auto axis:{0,1,2}) for (float sign:{-1.f,1.f}) {
        if (axis==2 && sign>0) continue;
        i.pos[axis]=sign*40;
        CHECK(submit() && !submissions);
        i.pos[axis]=axis==2 ? 10.f : 0.f;
    }
    CHECK(totals.culledOffscreen==5);
    printf("Five offscreen boxes, zero draws and GL errors\n");
    auto pixels=[] {
        std::vector<unsigned> out(3840*2160);
        glReadPixels(0,0,3840,2160,GL_RGBA,GL_UNSIGNED_BYTE,out.data());
        return out;
    };
    auto compare=[&] {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        draw(i,true);
        auto baseline=pixels();
        if (std::none_of(baseline.begin(),baseline.end(),[](unsigned p){return p&0xffffff;})) return false;
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        return submit() && submissions==1 && pixels()==baseline && !glGetError();
    };
    ++i.objectPtr;
    i.focal=240;
    i.pos[0]=18; // center beyond the right edge of the widened projection
    CHECK(compare());
    i.pos[0]=19.5f; // wholly outside, but still in the 8% guard band
    CHECK(submit() && submissions==1);
    i.pos[0]=0;
    i.pos[2]=1.5f;
    CHECK(compare());
    i.pos[0]=40;
    CHECK(submit() && submissions==1 && lastIndices==6);
    i.pos[2]=10;
    i.pos[0]=500;
    i.focal=10;
    CHECK(submit(SingleObject) && submissions==1);
    CHECK(submit(Shipyard) && submissions==1 && lastIndices==6);
    submissions=0;
    target_mfd::render(i);
    CHECK(submissions==1 && lastIndices==6 && !glGetError());
    CHECK(totals.culledOffscreen==5);
    // A culled hull still reaches the independent drive pass.
    i.propulsion={0,1,129,210,false,true};
    CHECK(submit(Assembly) && !submissions && totals.culledOffscreen==6);
    CHECK(totals.hulls==1 && totals.emitters>0);
    i.propulsion={};
    i.pos[0]=0;
    glEnable(GL_BLEND);
    glEnable(GL_FRAMEBUFFER_SRGB);
    glDepthMask(GL_FALSE);
    glDepthFunc(GL_GREATER);
    glFrontFace(GL_CCW);
    api.activeTexture(GL_TEXTURE2);
    CHECK(submit() && submissions==1);
    auto state=[](GLenum key) { GLint v; glGetIntegerv(key,&v); return v; };
    CHECK(glIsEnabled(GL_BLEND) && glIsEnabled(GL_FRAMEBUFFER_SRGB));
    CHECK(!glIsEnabled(GL_CLIP_PLANE0) && !glIsEnabled(GL_CLIP_PLANE1));
    CHECK(state(GL_DEPTH_WRITEMASK)==0 && state(GL_DEPTH_FUNC)==GL_GREATER);
    CHECK(state(GL_FRONT_FACE)==GL_CCW && state(GL_ACTIVE_TEXTURE)==GL_TEXTURE2);
    CHECK(!state(GL_CURRENT_PROGRAM) && !state(GL_VERTEX_ARRAY_BINDING) && !glGetError());
    printf("4K edge and near-plane frames bit-identical, preview exclusions passed\n");
    mesh.release();
    shutdown();
    return 0;
}
"""


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class Wave46(unittest.TestCase):
    def test_culling_and_lod(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            exe = root / "cull.exe"
            compile_bridge(root, PROBE, exe)
            for value, expected in ((None, 1), ("1.5", 1.5), ("0.1", .5), ("4", 3), ("1.5x", 1)):
                with self.subTest(scale=value):
                    env = dict(os.environ, EXPECTED_LOD_SCALE=str(expected))
                    env.pop("TACHYON_LOD_SCALE", None)
                    if value is not None:
                        env["TACHYON_LOD_SCALE"] = value
                    subprocess.run([exe], cwd=root, env=env, check=True, timeout=60)
