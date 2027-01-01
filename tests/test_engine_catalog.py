"""Read-only archive reconciliation and x86 header smoke tests."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np

from tests import test_fleet_alignment as fleet
from tests.test_142_model_bounds_and_mfd import packet_levels
from tests.test_fleet_runtime import archive_path
from tools.glide import engine_catalog as cat, registry, world_packs as world
from tools.probe import compiler_environment
from tools.studio import ocf_probe as probe


HEADER = cat.HEADER.read_text()
FLY = dict(kite="ORION", sable="WASP", poseidon="CLAW", pegasus="BLADE",
           phoenix="PHOENIX", archangel="PEGASUS", cutlass="CUTLESS",
           battleaxe="MOHAWK", mace="MACE", claymore="SCARAB", warhammer="WARHAMMR")


def table(name):
    return HEADER.split(" " + name + "[] = {\n")[1].split("\n};")[0].splitlines()


def numbers(s):
    return np.fromstring(s.replace("f", ""), sep=",")


class Header(unittest.TestCase):
    def test_cpp14(self):
        program = r"""
#include "engine_catalog.h"
#include <cassert>
#include <cmath>
using namespace engine_catalog;
int main() {
#ifdef _MSC_VER
    static_assert(sizeof(void*)==4, "Expected x86");
#endif
    static_assert(STUDY_COUNT==156 && SINGLE_STUDY_COUNT+MULTI_PAK_COUNT==156, "coverage");
    assert(!find(nullptr) && !find("") && !find("ORION.") && !find("WASP.PAK.PAK"));
    assert(!find("abcdefghijklmnopqrstuvwxyz0123456789"));
    assert(find("sAbLe")==find("WaSp.pAk"));
    assert(!strcmp(find("BLaDe")->packFile,"LabPegasusHull.pack"));
    assert(!strcmp(find("ORION")->study,"kite"));
    assert(find("ilandbay")->flags & LaunchBayInterior);
    for (int i=0;i<ENTRY_COUNT;++i) {
        const Entry& e=entries[i];
        assert(find(e.pak)==&e);
        assert(!i || strcmp(entries[i-1].pak,e.pak)<0);
        if (e.kind==SingleFlyable || e.kind==SingleWorld) {
            const float* a=e.basis;
            float det=a[0]*(a[4]*a[8]-a[5]*a[7])-a[1]*(a[3]*a[8]-a[5]*a[6])
                     +a[2]*(a[3]*a[7]-a[4]*a[6]);
            assert(det>0 && std::isfinite(det));
        }
    }
    const auto& b=*find("ebeacon");
    assert(fabs(b.basis[4]*5.066666603+b.offset[1]-b.retailMax[1])<.00001);
    for (const auto& a: assemblies) {
        assert(a.count>1 && parts[a.first].parent==-1);
        for (int i=a.first;i<a.first+a.count;++i) {
            assert(i<PART_COUNT && parts[i].parent<i);
            assert(parts[i].pak>=0 && parts[i].pak<ENTRY_COUNT);
        }
    }
}
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "check.cpp").write_text(program)
            env = None
            if os.name == "nt":
                env = compiler_environment()
                cmd = [shutil.which("cl", path=env["PATH"]), "/nologo", "/W4", "/WX", "/EHsc",
                       "/std:c++14", "/I"+str(cat.HEADER.parent), "check.cpp"]
            else:
                cmd = ["c++", "-std=c++14", "-I"+str(cat.HEADER.parent), "check.cpp", "-o", "check.exe"]
            subprocess.run(cmd, env=env, check=True, cwd=path)
            subprocess.run([path / "check.exe"], check=True, cwd=path)


@unittest.skipUnless(archive_path(), "Requires local retail archive")
class Retail(unittest.TestCase):
    def test_regenerate(self):
        subprocess.run([sys.executable, "-m", "tools.glide.engine_catalog", "--check"], check=True)

    def test_single_studies(self):
        seen = set()
        maxima = np.zeros(3)
        with probe.retail() as entries:
            for line in table("entries") + table("variants"):
                if ",Single" not in line:
                    continue
                pak, study, pack = re.findall('"([^"]+)"', line)
                self.assertNotIn((pak, study), seen)
                if pak == "SAT2.PAK":
                    self.assertEqual(pack, "Lab_sat2_spy_probe.pack")
                    continue
                seen.add((pak, study))
                self.assertEqual(pack, cat.FILES[study])
                arrays = re.findall(r"\{([^{}]+)\}", line)
                m, offset, low, high = map(numbers, arrays)
                m = m.reshape(3, 3)
                self.assertGreater(np.linalg.det(m), 0)
                _, points = next(packet_levels(registry.pack_study(study)))
                mapped = points @ m.T + offset
                self.assertTrue(np.isfinite(mapped).all())
                angle = 0.
                if pak in world.NPC_HULLS:
                    ref = fleet.retail_hull(entries[pak])[0].reshape(-1, 3)*[-1, 1, 1]
                    np.testing.assert_allclose(m, np.diag(np.linalg.norm(m, axis=0)))
                elif study in FLY or study == "claw_fighter":
                    self.assertEqual(pak, FLY.get(study, "CLAW")+".PAK")
                    ref = fleet.retail_hull(entries[pak])[0].reshape(-1, 3)*[-1, 1, 1]
                    if study in FLY:
                        self.assertIn(",SingleFlyable,", line)
                        axes = np.array(fleet.axes(study, points)) @ m.T
                        angle = abs(fleet.angles(study, axes)-fleet.angles(study, fleet.axes(study, ref))).max()
                elif study in ("independent_piranha", "hajod_barracuda"):
                    source = world.SOURCES[study]
                    self.assertEqual(pak, source)
                    ref = fleet.retail_hull(entries[pak])[0].reshape(-1, 3)*[-1, 1, 1]
                    np.testing.assert_allclose(m, np.diag(np.linalg.norm(m, axis=0)))
                elif study in ("relay", "mega_gate"):
                    from tools.studio.tcg_gates_faithful import assembled_closed_reference
                    self.assertEqual(pak, world.SOURCES[study])
                    ref = assembled_closed_reference(entries, pak).reshape(-1, 3)
                    np.testing.assert_allclose(m, np.eye(3) * (2 if study == "relay" else 4))
                    np.testing.assert_allclose(offset, np.zeros(3))
                    np.testing.assert_allclose([low, high], [ref.min(0), ref.max(0)], atol=1e-6)
                    continue
                else:
                    source = world.SOURCES.get(study) or world.SOURCES[world.VARIANTS[study]]
                    ref = world.reference(entries, source).reshape(-1, 3)
                    if source.endswith(".PAK"):
                        self.assertEqual(pak, source)
                    np.testing.assert_allclose(m, np.diag(np.linalg.norm(m, axis=0)))
                np.testing.assert_allclose([low, high], [ref.min(0), ref.max(0)], atol=1e-6)
                span = np.ptp(ref, axis=0)
                valid = span > span.max()*.001
                ratio = abs(np.ptp(mapped, axis=0)[valid]/span[valid]-1).max()
                pivot = abs(fleet.center(mapped)-fleet.center(ref)).max()
                self.assertLess(angle, .25, study)
                self.assertLess(ratio, .01, study)
                self.assertLess(pivot, .0005, study)
                maxima = np.maximum(maxima, [pivot, ratio, angle])
        self.assertEqual(len(seen), 100)
        self.assertTrue(FLY.keys() <= {study for _, study in seen})
        print("Max centre, relative span and fleet angle errors", maxima)

    def test_ownership_and_offsets(self):
        names = [row.split('"')[1] for row in table("entries")]
        ocfs = [row.split('"')[1] for row in table("ocfs")]
        parts = table("parts")
        with probe.retail() as entries:
            self.assertEqual(ocfs, sorted(k for k in entries if k.endswith(".OCF")))
            masks = dict.fromkeys(names, 0)
            for i, ocf in enumerate(ocfs):
                config = probe.config(entries[ocf])
                keys = {key.upper(): pak.upper() for _, (key, pak, *_) in config["PAKS"]}
                for group, fields in config.items():
                    if group.startswith("PART_"):
                        masks[keys[dict(fields)["PAK"][0].upper()]] |= 1 << i
            for name, row, entry in zip(names, table("owners"), table("entries"), strict=True):
                lo, hi = [int(x, 16) for x in re.findall("0x([0-9a-f]+)", row)]
                self.assertEqual(lo | hi << 64, masks[name], name)
                if "LaunchBay" not in entry and "Single" not in entry:
                    kind = "MultiPartUnique" if masks[name].bit_count() == 1 else "MultiPartShared"
                    self.assertIn(kind, entry)
            seen = set()
            docks = table("docks")
            covered = set()
            for row in table("assemblies"):
                ocf, study, pack = re.findall('"([^"]+)"', row)
                seen.add(study)
                expected_pack = world.HULL_FILES["galspan_carrier" if study == "zeus_carrier" else study]
                self.assertEqual(pack, expected_pack)
                self.assertEqual(ocf, world.SOURCES[world.VARIANTS.get(study, study)])
                first, count = map(int, row.split(",")[3:5])
                data = {**entries, "TRENG.PAK": entries["TRENGN.PAK"]} if ocf == "EDDIE.OCF" else entries
                assembled = world.assemble(data, ocf)
                scale, start, size = row.rstrip("},").rsplit(",", 3)[-3:]
                self.assertAlmostEqual(float(scale.rstrip("f")), next(iter(assembled.values()))["fields"]["SCALE"][0])
                start, size = int(start), int(size)
                if size:
                    covered.add(ocf)
                    expected = []
                    for part in assembled.values():
                        fields = part["fields"]
                        ids = [fields[t][0] for t in ("DOCK", "LAND_DOCK", "LAUNCH_DOCK") if t in fields]
                        if ocf == "MIRVISTA.OCF" and part["key"] == "ILANDBAY.PAK":
                            ids = [1]
                        expected.extend((part["sockets"][k], part["origin"]) for k in ids)
                    self.assertEqual(size, len(expected))
                    for line, (socket, origin) in zip(docks[start:start+size], expected, strict=True):
                        point, outward = map(numbers, re.findall(r"\{([^{}]+)\}", line))
                        np.testing.assert_allclose(point, socket, atol=1e-6)
                        self.assertAlmostEqual(np.linalg.norm(outward), 1)
                        self.assertGreater(np.dot(outward, socket-origin), 0)
                keys = {key.upper(): pak.upper() for _, (key, pak, *_) in probe.config(entries[ocf])["PAKS"]}
                ids = {}
                for j, (key, part) in enumerate(assembled.items()):
                    line = parts[first+j]
                    pak, parent = map(int, line.strip()[1:].split(",")[:2])
                    self.assertEqual(names[pak], keys.get(part["key"], part["key"]))
                    origin, local = map(numbers, re.findall(r"\{([^{}]+)\}", line))
                    np.testing.assert_allclose(origin, part["origin"], atol=1e-9)
                    if "ATTACH" in part["fields"]:
                        base = part["fields"]["ATTACH"][0].upper()
                        self.assertEqual(parent, ids[base])
                        p = assembled[base]
                        np.testing.assert_allclose(p["origin"]+p["matrix"] @ local,
                                                   part["origin"], atol=1e-9)
                    else:
                        self.assertEqual(parent, -1)
                    ids[key] = first+j
                self.assertEqual(len(ids), count)
            self.assertEqual(covered, cat.STARBASES)
            self.assertEqual(len(seen), 50)
            singles = {r.split('"')[3] for r in table("entries")+table("variants") if ",Single" in r}
            self.assertEqual(seen | singles - {"sat2_spy_probe"}, {n for n in registry.BUNDLED_STUDIES.keys() - registry.ROOMS.keys() if world.SOURCES.get(n) not in world.PASSTHROUGH})
