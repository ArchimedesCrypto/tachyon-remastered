"""CPU-only station regressions. Keep projected retail triangles in memory."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import INCLUDE, archive_path
from tests.test_world_hulls_runtime import replay
from tools.glide import world_packs
from tools.probe import compiler_environment
from tools.studio import ocf_probe


@unittest.skipUnless(os.name == "nt" and archive_path(), "Requires Windows and local retail archive")
class StationCoverage(unittest.TestCase):
    def test_current_frame(self):
        import numpy as np
        with tempfile.TemporaryDirectory() as tmp, ocf_probe.retail() as entries:
            work = Path(tmp)
            (work / "station.cpp").write_text(CPU)
            env = compiler_environment()
            exe = work / "station.exe"
            subprocess.run([shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/std:c++17",
                            f"/I{INCLUDE}", "station.cpp", f"/Fe:{exe}"], cwd=work, env=env, check=True, timeout=120)
            data = []
            for name, origin, up, forward in (
                ("ganymede_station", (-293, 780.5, -2304.8), (0, .876, .483), (-.428, -.436, .792)),
                ("mira_vista_shipyard", (-1500, 115, -3300), (0, 1, 0), (-.825, 0, -.565)),
            ):
                across = np.cross(forward, up)
                across /= np.linalg.norm(across)
                up = np.array(up) / np.linalg.norm(up)
                axes = np.array([across, up, np.cross(up, across)])
                parts = ocf_probe.config(entries[world_packs.SOURCES[name]])["PAKS"]
                levels = {path.upper(): 1 for _, (_, path, *_) in parts if entries[path.upper()].fields(44, "I")[0] >= 3}
                levels.pop("ILANDBAY.PAK", None)
                levels.pop("ILPLTFR2.PAK", None)
                if name == "mira_vista_shipyard":
                    levels.update({"INODE2.PAK": 2, "IHABMAIN.PAK": 2, "ICOMTWR.PAK": 2})
                data.append(replay(entries, name, by_module=True, view=(axes, origin), levels=levels))
            subprocess.run([exe], cwd=work, check=True, input=b"".join(data), timeout=30)


CPU = r"""
#include <cassert>
#include <cstdio>
#include <io.h>
#include <fcntl.h>
unsigned GetEnvironmentVariableA(const char*,char*,unsigned) { return 0; }
struct TVertexStruct { float ax,ay,az,aw,bx,by,bz,bw,cx,cy,cz,cw; };
struct { bool Texture,Blend; } OpenGL;
struct { struct { bool DepthBufferWritting; int DepthBufferMode; } State; } Glide;
constexpr int GR_DEPTHBUFFER_WBUFFER=1;
unsigned messages=0;
void GlideMsg(const char*,...) { ++messages; }
#include "station_trace.h"
using namespace world_hulls;

template<class T> T readOne() {
    T t;
    assert(fread(&t,sizeof t,1,stdin)==1);
    return t;
}

// Remove only the staged evidence near two missing probes, holding the
// pose fixed. The original stride both passes and fails this same view.
void clipped(Group group,const Station& kit,const Frame& pose) {
    const auto span=geometry[kit.index].span;
    assert(group.samples.size()==group.triangles);
    std::vector<Vec> kept;
    for (const auto& p:group.samples) {
        auto touches=[&](unsigned i) {
            const auto a=kit.anchors[i];
            const auto q=pose.origin+(pose.across*a.x+pose.up*a.y+pose.forward*a.z)*(.01*span);
            return (p-q).length()<.055*span;
        };
        if (!touches(6) && !touches(12)) kept.push_back(p);
    }
    group.samples=kept;
    Group::Coverage full;
    assert(group.exterior(kit,pose,{},full) && full.hits==12 && full.visible==14);
    unsigned passes=0;
    for (unsigned phase=0;phase<8;++phase) {
        group.samples.clear();
        for (size_t i=phase;i<kept.size();i+=8) group.samples.push_back(kept[i]);
        Group::Coverage sparse;
        passes+=group.exterior(kit,pose,{},sparse);
    }
    assert(passes>0 && passes<8);
}

// Use the measured pose and distribute evidence as in frame 22565.
// Ten broad modules, two thin ones, two genuinely missing.
void phases(const Group::Alternate& alt,const Landmarks& marks,const Frame& pose) {
    const auto& kit=*alt.kit;
    const auto span=geometry[kit.index].span;
    Surface s{};
    s.owners.words[kit.index/64]=uint64_t(1)<<(kit.index%64);
    station_trace::Trace trace;
    for (auto& seen:trace.seen) seen=(1u<<trace.outcomes)-1;
    trace.present(1);
    assert(trace.complete);
    for (unsigned phase=0;phase<8;++phase) {
        Group group;
        auto add=[&](unsigned index,unsigned count) {
            const auto a=kit.anchors[index];
            const auto p=pose.origin+(pose.across*a.x+pose.up*a.y+pose.forward*a.z)*(.01*span);
            const float q=float(-1/p.z),x=float(centerX+focal*q*p.x),y=float(centerY-focal*q*p.y);
            TVertexStruct t{x-1,y,q,1,x+1,y,q,1,x,y+1,q,1};
            s.tag=index+1;
            for (unsigned j=0;j<count;++j) assert(group.add(s,&t,1));
        };
        for (unsigned i=0;i<24;++i) if ((0x850e1e>>i)&1) add(i,8);
        add(1,phase);
        assert(!group.stationFit(alt,marks,{}).valid);
        add(7,1);
        assert(!group.stationFit(alt,marks,{}).valid);
        add(1,7);
        add(22,1);
        Group::StationFit other;
        const auto fit=group.stationFit(alt,marks,{},&other);
        assert(fit.valid && fit.coverage.hits==12 && fit.coverage.visible==14);
        assert(!group.stationFit(alt,marks,group.samples).valid);
        trace.inspect(group,alt,marks,fit,other);
        auto& stream=trace.streams[&kit-stations];
        assert(stream.candidate.strideMask==(phase ? 0x850e1e : fit.coverage.mask));
        trace.finish(group,trace.Submit,"pass",1,0);
        trace.present(30000+phase);
        assert(stream.last.draws==1);
    }
    const auto before=messages;
    trace.present(30008);
    assert(messages==before+2);
    auto& stream=trace.streams[&kit-stations];
    stream.lines=trace.lineLimit;
    Group late;
    late.owners=s.owners; late.triangles=100;
    trace.finish(late,trace.Reject,"pass",0,0);
    trace.present(30009);
    assert(messages==before+2);
}

int main() {
    _setmode(_fileno(stdin),_O_BINARY);
    for (int yard=0;yard<2;++yard) {
        const auto index=readOne<unsigned>(),n=readOne<unsigned>();
        Group group,casino;
        const Station* atlantic=nullptr;
        for (const auto& kit:stations)
            if (!std::strcmp(profiles[kit.index].label,"atlantic_casino")) atlantic=&kit;
        assert(atlantic);
        for (unsigned j=0;j<n;++j) {
            materials::Key key{readOne<uint64_t>(),1,readOne<unsigned>(),readOne<unsigned>(),5};
            std::vector<TVertexStruct> v(readOne<unsigned>());
            assert(fread(v.data(),sizeof(TVertexStruct),v.size(),stdin)==v.size());
            const auto* s=identify(key);
            if (s && s->owners.has(index)) assert(group.add(*s,v.data(),long(v.size())));
            if (s && s->owners.has(atlantic->index)) assert(casino.add(*s,v.data(),long(v.size())));
        }
        const auto* marks=group.landmarks(index);
        assert(marks);
        bool checked=false;
        for (const auto& alt:group.alternate) if (alt.kit->index==index) {
            checked=true;
            const auto fit=group.stationFit(alt,*marks,{});
            assert(fit.valid && fit.pose.reflected());
            assert(!group.stationFit(alt,*marks,group.samples).valid);
            if (yard) {
                assert(fit.medium && fit.secondary>=4);
                assert((fit.pose.origin-Vec{-1500,115,-3300}).length()<10);
                assert((fit.pose.up-Vec{0,1,0}).length()<.005);
                auto shared=group;
                shared.preferred=int(index);
                shared.owners.words[atlantic->index/64]|=uint64_t(1)<<(atlantic->index%64);
                assert(!shared.stationFit(alt,*marks,{}).valid);
                auto missing=alt;
                missing.medium={};
                assert(!group.stationFit(missing,*marks,{}).valid);
            } else {
                clipped(group,*alt.kit,fit.pose);
                phases(alt,*marks,fit.pose);
            }
        }
        assert(checked);
        if (!yard) {
            const auto* shared=casino.landmarks(atlantic->index);
            assert(shared && casino.triangles>100);
            for (const auto& alt:casino.alternate) if (alt.kit==atlantic)
                assert(!casino.stationFit(alt,*shared,{}).valid);
        }
    }
}
"""
