"""Wave 44 x86 performance checks in private WGL hosts. No game process."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.test_engine_bridge import FIXTURE, compile_bridge
from tests.test_renderer import HERE, INCLUDE
from tools.glide import build, sources
from tools.glide.engine_catalog import FILES
from tools.probe import compiler_environment


CRC = r"""
#include "checksum.h"
#include <windows.h>
#include <cstdio>
#include <vector>
#include <cassert>
static_assert(sizeof(void*)==4,"x86 only");
uint32_t reference(const uint8_t* data,size_t n) {
    uint32_t r=~0U;
    for (size_t j=0;j<n;++j) {
        r^=data[j];
        for (int bit=0;bit<8;++bit) r=(r>>1)^((r&1) ? 0xedb88320U : 0U);
    }
    return ~r;
}
int main(int argc,char** argv) {
    assert(argc==147);
    std::vector<uint8_t> bytes(32*1024*1024+12);
    for (unsigned j=0;j<bytes.size();++j) bytes[j]=uint8_t(j*137+(j>>8));
    assert(transport::checksum(nullptr,0)==0);
    assert(transport::checksum((const uint8_t*)"123456789",9)==0xcbf43926U);
    for (unsigned offset=0;offset<8;++offset) {
        auto p=bytes.data()+offset;
        for (unsigned n=0;n<=257;++n) assert(reference(p,n)==transport::checksum(p,n));
        unsigned n=2*1024*1024+offset;
        assert(reference(p,n)==transport::checksum(p,n));
    }
    LARGE_INTEGER rate,a,b,c;
    QueryPerformanceFrequency(&rate);
    long long slow=0,fast=0,total=0;
    for (int j=1;j<argc;++j) {
        FILE* f=fopen(argv[j],"rb");
        assert(f);
        uint32_t h[3];
        assert(fread(h,sizeof h,1,f)==1 && !memcmp(h,"SHP1",4) && h[1]<=bytes.size());
        assert(fread(bytes.data(),1,h[1],f)==h[1] && fgetc(f)==EOF);
        fclose(f);
        QueryPerformanceCounter(&a);
        auto expected=reference(bytes.data(),h[1]);
        QueryPerformanceCounter(&b);
        auto actual=transport::checksum(bytes.data(),h[1]);
        QueryPerformanceCounter(&c);
        assert(expected==actual && actual==h[2]);
        slow+=b.QuadPart-a.QuadPart;
        fast+=c.QuadPart-b.QuadPart;
        total+=h[1];
    }
    const double ms=1000./rate.QuadPart;
    printf("MSVC x86 /O2: %d packets, %lld bytes, bitwise %.3f ms (%.2f MiB/s), "
           "slicing-by-8 %.3f ms (%.2f MiB/s), %.2fx\n",argc-1,total,
           slow*ms,total/1048576./(slow*ms*.001),fast*ms,total/1048576./(fast*ms*.001),double(slow)/fast);
    assert(fast>0 && slow>fast);
}
"""


def compile_native(work, code, *extra, flags=()):
    env = compiler_environment()
    source = work / "check.cpp"
    source.write_text(code)
    exe = work / "check.exe"
    subprocess.run([shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/O2", "/std:c++14",
                    "/EHsc", "/W2", "/D_CRT_SECURE_NO_WARNINGS", "/I.", "/Iplatform/windows",
                    f"/I{INCLUDE}", f"/I{HERE / 'renderer'}", *flags, f"/Fe:{exe}", str(source), *extra],
                   cwd=work, env=env, check=True, timeout=180)
    return exe


@unittest.skipUnless(os.name == "nt", "requires x86 MSVC and WGL")
class Wave44(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        cls.root = Path(cls.temp.name)
        cls.packs = Path(os.environ.get("BRIDGE_TEST_PACKS", cls.root))
        if "BRIDGE_TEST_PACKS" not in os.environ:
            from tools.glide.registry import pack_study
            for name, path in FILES.items():
                (cls.root / path).write_bytes(pack_study(name))

    def test_crc(self):
        self.assertEqual(len(FILES), 146)
        exe = compile_native(self.root, CRC)
        subprocess.run([exe, *FILES.values()], cwd=self.packs, check=True, timeout=240)

    def test_residents_and_pixels(self):
        exe = self.root / "residents.exe"
        compile_bridge(self.root, FIXTURE.split("    SetEnvironmentVariableA")[0] + CACHE, exe)
        if self.root != self.packs:
            for path in FILES.values():
                shutil.copyfile(self.packs / path, self.root / path)
        subprocess.run([exe], cwd=self.root, check=True, timeout=240)

    def test_placement_protected_dock(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            sources.prepare(work, False)
            (work / "LabShape.kite").touch()
            exe = compile_native(work, PLACEMENT,
                                 *(str(INCLUDE / f) for f in ("bolts.cpp", "drive.cpp", "scene.cpp")),
                                 "/link", *build.LIBRARIES,
                                 flags=("/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/DNOMINMAX"))
            subprocess.run([exe], cwd=work, check=True, timeout=60)


# Reuse the legacy replay's actual driver stubs, WGL setup and depth format.
WORLD_HOST = (HERE / "renderer/world_runtime.cpp").read_text()
PLACEMENT = WORLD_HOST.split("static void effects()")[0] + WORLD_HOST[
    WORLD_HOST.index("int main() {"):WORLD_HOST.index("    effects();")
].replace("0,0,2880,2160", "0,0,3840,2160") + r"""
    // Glide retains its 2880-wide safe area on the physical 4K drawable.
    presentation::active.wide=true;
    glEnable(GL_DEPTH_TEST);
    glDepthFunc(GL_LEQUAL);
    auto& claims=engine_bridge::claims();
    auto& stats=cadence::performance();
    TVertexStruct v[]={{200,120,.02f,1,440,120,.02f,1,200,360,.02f,1}};
    auto owner=[](world_hulls::Mask& mask,const char* label) {
        for (unsigned i=0;i<world_hulls::count;++i) {
            if (strcmp(world_hulls::profiles[i].label,label)) continue;
            mask.words[i/64]|=uint64_t(1)<<(i%64);
            return world_hulls::profiles[i].path;
        }
        abort();
    };
    auto material=[](world_hulls::Mask mask) {
        for (const auto& s:world_hulls::surfaces)
            if (!memcmp(s.owners.words,mask.words,sizeof(mask.words))) {
                materials::Key key{s.tag,123,s.width,s.height,5};
                assert(world_hulls::identify(key)==&s && !world_hulls::stationKit(mask));
                return key;
            }
        abort();
    };
    world_hulls::Mask mask{};
    const auto sol=owner(mask,"sol_starbase");
    const auto single=material(mask);
    owner(mask,"starbase_tower");
    const auto shared=material(mask);
    auto submit=[&](materials::Key key,bool expectStage) {
        placement::batch(key,v,1,true);
        GLint target;
        glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING,&target);
        if ((target!=0)!=expectStage || placement::staged!=expectStage)
            fprintf(stderr,"tag=%llx target=%d staged=%d expected=%d\n",key.tag,target,placement::staged,expectStage);
        assert((target!=0)==expectStage && placement::staged==expectStage);
        // The host issues the original retail draw between batch and end.
        glColor3ub(255,0,0);
        glRecti(200,120,440,360);
        placement::end();
        placement::flush();
        assert(!glGetError());
    };
    claims.enabled=true;
    claims.protectDock(sol);
    assert(!claims.count && !engine_bridge::replacedThisFrame(sol));
    auto replay=[&](materials::Key key,int groups) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        for (int j=0;j<groups;++j) submit(key,false);
        unsigned char pixel[4]{};
        glReadPixels(1920,1080,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
        assert(pixel[0]==255 && !pixel[1] && !pixel[2] && !glGetError());
    };
    replay(single,409);
    claims.paths[claims.count++]="LabArchangelHull.pack";
    replay(shared,338);
    assert(stats.legacySkippedBridgeOwned==747 && !stats.legacyStaged && !stats.legacyRestored);
    stats.report(stdout);

    // An upload with even one unsupported owner cannot bypass staging.
    auto mixed=*world_hulls::identify(shared);
    const auto legacy=owner(mixed.owners,"asteroid_mover");
    assert(!placement::bridgeOwnsWorld(mixed));
    claims.paths[claims.count++]=legacy;
    assert(placement::bridgeOwnsWorld(mixed));
    claims={};
    claims.enabled=true;
    submit(shared,false); // Both complete assemblies are catalog-managed.
    claims.paths[claims.count++]=sol;
    submit(single,false);
    claims.enabled=false;
    submit(single,true);
    submit(shared,true);
    assert(stats.legacyStaged==2 && stats.legacyRestored==2);
    claims.enabled=true;
    presentation::remastered()=false;
    submit(single,false);
    assert(stats.legacySkippedBridgeOwned==749 && stats.legacyStaged==2 && stats.legacyRestored==2);
    stats.report(stdout);
    placement::release();
}
"""


CACHE = r"""
    auto& stats=cadence::performance();
    // A recycled definition can switch in either direction without a scene reset.
    char descriptor[64]{};
    const auto& assemblyRow=catalog::assemblies[0];
    auto lookup=[&] { return lookupAssembly(1,Word(descriptor),2,assemblyRow.count); };
    strcpy_s(descriptor+0x14,32,"UNKNOWN.OCF");
    CHECK(!lookup() && !lookup());
    strcpy_s(descriptor+0x14,32,assemblyRow.ocf);
    CHECK(lookup()==&assemblyRow && lookup()==&assemblyRow);
    descriptor[0x14]='?';
    CHECK(!lookup());
    const catalog::Entry* packs[42]{};
    unsigned used=0;
    for (auto& e:catalog::entries) if (e.kind<=catalog::SingleWorld && used<42) {
        unsigned j=0;
        while (j<used && strcmp(packs[j]->packFile,e.packFile)) ++j;
        if (j==used) packs[used++]=&e;
    }
    CHECK(used==42);
    uint64_t bytes=0;
    for (unsigned j=0;j<32;++j) {
        auto* slot=load(packs[j]->packFile);
        CHECK(slot && slot->bytes && slot->mesh.program==cache[0].mesh.program);
        bytes+=slot->bytes;
    }
    CHECK(stats.residentCount==32 && stats.residentGpuBytes==bytes && stats.evictions==0);
    CHECK(stats.misses==32 && stats.shaderCompiles==1);
    for (auto& slot:cache) slot.pinned=true;
    CHECK(!load(packs[32]->packFile) && stats.pinnedExhausted==1 && !stats.evictions);
    for (auto& slot:cache) slot.pinned=false;
    CHECK(stats.readMs>0 && stats.crcMs>0 && stats.parseMs>0 && stats.uploadMs>0 && stats.maxLoadMs>0);
    Slot* targets[8];
    for (int j=0;j<8;++j) {
        targets[j]=load(packs[32+j]->packFile,true);
        CHECK(targets[j] && targets[j]->mesh.program==cache[0].mesh.program);
    }
    const auto warm=stats;
    for (int pass=0;pass<10;++pass) for (int j=0;j<8;++j) {
        CHECK(load(packs[32+j]->packFile,true)==targets[j]);
        CHECK(load(packs[j]->packFile,true)==&cache[j]);
    }
    CHECK(stats.mfdHits==80 && stats.mfdSharedHits==80 && stats.mfdMisses==8 && !stats.mfdEvictions);
    CHECK(stats.readMs==warm.readMs && stats.crcMs==warm.crcMs && stats.uploadMs==warm.uploadMs);
    CHECK(stats.shaderCompiles==1 && claims().count==0);
    stats.report(stdout);

    presentation::active.wide=true;
    presentation::WorldView view(false,true);
    glViewport(0,0,3840,2160);
    glEnable(GL_FRAMEBUFFER_SRGB);
    Instance pair[2]{};
    for (int j=0;j<2;++j) {
        auto& i=pair[j];
        i.objectPtr=i.modelPtr=j+1;
        i.cx=320; i.cy=240; i.focal=320;
        i.nearZ=1+j; i.farZ=500;
        i.mat[0]=i.mat[4]=i.mat[8]=1;
        i.pos[0]=j ? 12.f : -12.f;
        i.pos[2]=40;
        CHECK(single(*packs[j ? 7 : 2],i.asset));
        i.propulsion={unsigned(j),1,129,210,j==1,true};
    }
    auto pixels=[] {
        std::vector<unsigned> out(3840*2160);
        glReadPixels(0,0,3840,2160,GL_RGBA,GL_UNSIGNED_BYTE,out.data());
        return out;
    };
    for (bool jets:{false,true}) {
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        for (const auto& i:pair) {
            if (jets) { CHECK(drive::drawAuthoritative(i)); }
            else draw(i);
        }
        auto baseline=pixels();
        auto lit=std::count_if(baseline.begin(),baseline.end(),[](unsigned p){return p&0xffffff;});
        CHECK(lit>100);
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
        if (jets) {
            drive::AuthoritativeBatch batch;
            for (const auto& i:pair) CHECK(batch.submit(i));
        } else {
            BatchScope batch(pair[0]);
            for (const auto& i:pair) batch.submit(i);
        }
        CHECK(baseline==pixels() && glIsEnabled(GL_FRAMEBUFFER_SRGB) && glGetError()==GL_NO_ERROR);
        printf("4K %s: %d lit pixels, zero differences\n",jets ? "thrusters" : "meshes",int(lit));
    }

    // Render the same calibrated study first as a private target, then shared.
    auto& e=*packs[32];
    auto target=pair[0];
    CHECK(single(e,target.asset,true) && target_mfd::fit(target));
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    target_mfd::render(target);
    auto preview=pixels();
    CHECK(std::any_of(preview.begin(),preview.end(),[](unsigned p){return p&0xffffff;}));
    auto mainSlot=load(e.packFile);
    CHECK(mainSlot && stats.evictions==1);
    target=pair[0];
    CHECK(single(e,target.asset,true) && target.asset.mesh==&mainSlot->mesh && target_mfd::fit(target));
    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT);
    target_mfd::render(target);
    CHECK(preview==pixels() && !glGetError());
    printf("4K Target MFD: private and shared pixels identical\n");

    // Isolate the byte cap with free slots and two independent pins.
    shutdown();
    CHECK(!staging.capacity() && !meshProgram.owner);
    context=wglGetCurrentContext();
    auto* a=load(packs[0]->packFile);
    auto* b=load(packs[1]->packFile);
    auto* c=load(packs[2]->packFile);
    CHECK(a && b && c);
    a->pinned=true;
    b->mfdPinned=true;
    auto* d=load(packs[3]->packFile,false,1);
    CHECK(d && !c->path && a->path && b->path && stats.evictions==1);
    CHECK(stats.residentCount==3 && stats.residentGpuBytes==a->bytes+b->bytes+d->bytes);
    CHECK(stats.shaderCompiles==1);
    stats.report(stdout);
    PFNGLISPROGRAMPROC isProgram;
    CHECK(entry(isProgram,"glIsProgram"));
    GLuint program=d->mesh.program;
    CHECK(isProgram(program));
    auto rc=context;
    drive::release();
    shutdown();
    CHECK(!isProgram(program) && !glGetError() && !stats.residentCount && !stats.residentGpuBytes);
    CHECK(wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    context=wglCreateContext(dc);
    CHECK(context && wglMakeCurrent(dc,context));
    CHECK(load(packs[0]->packFile) && load(packs[1]->packFile));
    CHECK(stats.shaderCompiles==1 && meshProgram.owner==context);
    rc=context;
    shutdown();
    CHECK(!glGetError() && wglMakeCurrent(nullptr,nullptr) && wglDeleteContext(rc));
    return 0;
}
"""
