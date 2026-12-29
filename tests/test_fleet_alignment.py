"""Read-only flyable alignment audit. Keep the decoded triangles in memory."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np

from tests.test_fleet_runtime import RETAIL, archive_path, mesh, project
from tests.test_renderer import INCLUDE, compile_fixture
from tools.glide import fleet_packs, model
from tools.studio import ocf_probe as probe


# Replay the same oblique, backface-culled draw as the WGL integration test.
# The first two ships use region centers instead of triangle fingerprints.
FIXTURE = r"""
#include <cassert>
#include <cstdio>
#include <initializer_list>
#include <vector>
#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif
#include "drive.h"
#include "fleet_hulls.h"
using namespace registration;

template<class T> T readValue() {
    T v;
    assert(fread(&v,sizeof(v),1,stdin)==1);
    return v;
}
void report(const Frame& p) {
    for (auto v : {p.origin,p.across,p.up,p.forward})
        printf("%.12g %.12g %.12g ",v.x,v.y,v.z);
    printf("%.12g\n",p.scale);
}
struct Triangle { float ax,ay,az,aw,bx,by,bz,bw,cx,cy,cz,cw; };

int main() {
#ifdef _WIN32
    _setmode(_fileno(stdin),_O_BINARY);
#endif
    for (bool mako : {false,true}) {
        Candidate c{};
        c.palette=mako ? sable::berth : 0x4d118319;
        c.batches=mako ? 14 : 28;
        c.envelope.add(255,195,1./74);
        c.envelope.add(385,285,1./52);
        c.envelope.points=1020;
        for (auto r : {&c.nose,&c.drive,&c.pod,&c.brace,&c.post}) {
            Vec v=readValue<Vec>();
            double q=1/(60-v.z);
            for (int i=0;i<3;++i) for (int s : {-1,1})
                r->add(320+v.x*focal*q+s,240-v.y*focal*q+s,q);
            r->batches=1;
        }
        Frame p{};
        if (mako) {
            c.envelope.q0=1./65;
            c.envelope.q1=1./55;
            assert(sable::fit(c,0x3fff,false,p));
        } else {
            assert(c.fit(p));
        }
        const auto at=drive::modelFrame(p);
        const auto engines=drive::cluster(p);
        assert(engines.count==(mako ? 3 : 2));
        for (unsigned i=0;i<engines.count;++i) {
            const Vec mouth=mako ? at.world((int(i)-1)*.62928,.1652,-6.32)
                                 : at.world(i ? .375 : -.375,.02,-6.75);
            assert((mouth-engines.nozzles[i].mouth).length()<1e-8);
        }
        report(at);
    }
    for (auto& profile : fleet::profiles) {
        fleet::Group g{};
        unsigned n=readValue<unsigned>();
        while (n--) {
            materials::Key key{readValue<uint64_t>(),1,readValue<unsigned>(),readValue<unsigned>(),5};
            auto s=fleet::identify(key);
            std::vector<Triangle> batch(readValue<unsigned>());
            assert(fread(batch.data(),sizeof(Triangle),batch.size(),stdin)==batch.size());
            assert(s && g.add(*s,1,batch.data(),long(batch.size())));
        }
        Frame p{};
        assert(g.fit(p) && p.hull==profile.hull);
        report(fleet::study(p));
    }
}
"""


def center(points):
    return (points.min(0) + points.max(0)) / 2


def retail_hull(entry):
    # Match the opaque exterior pass and Glide's horizontal convention.
    v, _, f, slots, materials = probe.model(entry, None)[0][0]
    opaque = np.array([bool(name) and not flags & 0x2000 for name, _, _, flags in materials])
    triangles = v[f] * [-1, 1, 1]
    groups = {name: center(triangles[slots == j].reshape(-1, 3))
              for j, (name, *_) in enumerate(materials) if (slots == j).any()}
    return triangles[opaque[slots]], groups


def frames(work):
    source = work / "alignment.cpp"
    source.write_text(FIXTURE)
    exe = work / ("alignment.exe" if os.name == "nt" else "alignment")
    compile_fixture(source, exe)
    with probe.retail() as entries:
        patches = {tag: center(np.array(t).reshape(-1, 3))
                   for (tag, _, _), t in mesh(entries["ORION.PAK"], 218).items()}
        orion = [patches[k] for k in (0x7e477c88ce53bda3, 0xb7777635340881c3, 0xeb6837404713fdaa,
                                     0xff0bd792818904d0, 0x567074d460099229)]
        _, patches = retail_hull(entries["WASP.PAK"])
        mako = [patches[k] for k in (b"OPHELMH.PCX", b"OENGSQUH.PCX", b"ODRKGRDH.PCX",
                                     b"OCPITH.PCX", b"OMIDENGH.PCX")]
        data = np.array(orion + mako, dtype="<f8").tobytes()
        for i, (pak, _) in enumerate(RETAIL.values()):
            data += project(mesh(entries[pak + ".PAK"], 218 if i < 4 else 216))
    result = subprocess.run([exe], input=data, capture_output=True, check=True, timeout=15)
    return np.fromstring(result.stdout.decode(), sep=" ").reshape(11, 13)


def packet_levels(name):
    packet = fleet_packs.pack(name)
    offset = model.HEADER.size

    def read(layout):
        nonlocal offset
        result = layout.unpack_from(packet, offset)
        offset += layout.size
        return result

    maps, _ = read(model.META)
    for _ in range(maps):
        w, h = read(model.IMAGE)
        offset += 4 * w * h
    for level in ("near", "far"):
        parts = []
        for _ in range(read(model.COUNT)[0]):
            n, count, *_ = read(model.BATCH)
            points = np.frombuffer(packet, "<f4", n * 8, offset).reshape(n, 8)[:, :3]
            offset += model.VERTEX.size * n
            indices = np.frombuffer(packet, "<u4", count, offset)
            offset += model.COUNT.size * count
            parts.append(points[indices.reshape(-1, 3)])
        triangles = np.concatenate(parts).astype(float)
        path = INCLUDE.parents[1] / "assets/studies" / name / "r01" / (level + ".glb")
        np.testing.assert_array_equal(triangles, probe.glb_triangles(path))
        yield level, triangles


def axes(name, triangles):
    points = triangles.reshape(-1, 3)
    x, _, z = points.T
    tail = center(points[z < z.min() + .01])
    nose = center(points[z > z.max() - .01])
    if name == "sable":
        # The stock chin gun ends in a triangle. Its bounding rectangle
        # misses the muzzle centroid. Count each rim position only once.
        nose = np.unique(points[z > z.max() - .01], axis=0).mean(0)
    if name == "kite":
        # The crescent tips have unequal heights and reach. Use the twin rims.
        rims = points[z < z.min() + .01]
        beam = center(rims[rims[:, 0] > 0]) - center(rims[rims[:, 0] < 0])
    else:
        beam = center(points[x > x.max() - .01]) - center(points[x < x.min() + .01])
    return beam, nose - tail


def angles(name, vectors):
    beam, chord = vectors
    # The beam defines heading even with an offset cockpit or staggered
    # forward guns. Orion instead has a centered probe and swept tips.
    return np.degrees([np.arctan2(beam[1], beam[0]), np.arctan2(chord[1], chord[2]),
                       np.arctan2(chord[0], chord[2]) if name == "kite" else np.arctan2(-beam[2], beam[0])])


def audit(work):
    poses = frames(work)
    packages = dict(kite="ORION", sable="WASP", **{k: v[0] for k, v in RETAIL.items()})
    oblique = np.array([[.8, 0, .6], [0, 1, 0], [-.6, 0, .8]])
    with probe.retail() as entries:
        for (name, pak), pose in zip(packages.items(), poses, strict=True):
            ref, _ = retail_hull(entries[pak + ".PAK"])
            origin = pose[:3] + [0, 0, 60]
            rotation = pose[3:12].reshape(3, 3).T
            if name in RETAIL:
                ref -= center(ref.reshape(-1, 3))
                origin = oblique.T @ origin
                rotation = oblique.T @ rotation
            target = angles(name, axes(name, ref))
            for level, tris in packet_levels(name):
                aligned = tris @ rotation.T * pose[-1] + origin
                error = angles(name, [rotation @ v for v in axes(name, tris)]) - target
                yield name, level, ref, aligned, error


# Lower bounds for the two orthographic projections, with no independent
# recentering or rescaling. Both LODs must clear the same floors.
MIN_IOU = {
    "kite": (.71, .83), "sable": (.83, .88), "poseidon": (.79, .81),
    "pegasus": (.37, .48), "phoenix": (.77, .80), "archangel": (.65, .70),
    "cutlass": (.77, .75), "battleaxe": (.69, .84), "mace": (.78, .86),
    "claymore": (.74, .81), "warhammer": (.68, .70),
}


def centroid(tris):
    a, b, c = tris.transpose(1, 0, 2)
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return np.average(tris.mean(1), axis=0, weights=areas)


class FleetAlignment(unittest.TestCase):
    @unittest.skipUnless(archive_path(), "Requires local retail archive")
    def test_registered_hulls(self):
        checked = set()
        with tempfile.TemporaryDirectory() as tmp:
            for name, level, ref, aligned, error in audit(Path(tmp)):
                with self.subTest(ship=name, level=level):
                    checked.add((name, level))
                    self.assertLess(abs(error).max(), .25, f"roll, pitch, yaw {error}")
                    length = np.ptp(ref[:, :, 2])
                    ratio = np.ptp(aligned[:, :, 2]) / length
                    calibrated = name in ("kite", "sable")
                    self.assertAlmostEqual(ratio, 1., delta=.001 if calibrated else .007)
                    if calibrated:
                        shift = center(aligned.reshape(-1, 3)) - center(ref.reshape(-1, 3))
                        self.assertLess(np.linalg.norm(shift) / length, .001)
                    distance = np.linalg.norm(centroid(aligned) - centroid(ref))
                    self.assertLess(distance / length, .02 if calibrated else .04)
                    for direction, floor in zip(((0, 0, 1), (1, 0, 0)), MIN_IOU[name]):
                        camera = probe.frame(np.concatenate([ref, aligned]), direction)
                        a, b = (probe.mask(t, camera, 512) for t in (ref, aligned))
                        self.assertGreater((a & b).sum() / (a | b).sum(), floor, direction)
        self.assertEqual(checked, {(k, level) for k in MIN_IOU for level in ("near", "far")})
