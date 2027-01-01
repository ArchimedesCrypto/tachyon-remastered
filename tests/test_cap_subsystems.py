"""Native-frame kit validation. Retail measurements live only for this process."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tools.glide import model
from tools.studio import library, ocf_probe as probe, scrub
from tools.studio.cap_subsystems import ALL, STUDIES, specification


def collision(entry):
    (offset,) = entry.fields(72, "I")
    assert offset and entry.fields(40, "I")[0] & 1
    _, _, nv, nf, _, v, f, _ = entry.fields(offset, "8I")
    points = np.frombuffer(entry.read(offset + v, nv * 12), "<f4").reshape(-1, 3)
    indices = np.frombuffer(entry.read(offset + f, nf * 72), "<u4").reshape(-1, 18)[
        :, :3
    ]
    assert not (indices % 12).any()
    return points[indices // 12].astype(float)


def surface(source, target, span):
    """Appendix C samples. A nearest vertex bounds the exact triangle search."""
    from scipy.spatial import cKDTree
    from trimesh.triangles import closest_point

    samples = np.unique(np.vstack((source.reshape(-1, 3), source.mean(1))), axis=0)
    limit = cKDTree(target.reshape(-1, 3)).query(samples)[0] + 1e-7
    lo, hi = target.min(1), target.max(1)
    distances = np.full(len(samples), np.inf)
    step = max(1, 200000 // len(target))
    for start in range(0, len(samples), step):
        p = samples[start : start + step, None, :]
        r = limit[start : start + step, None, None]
        i, j = np.where(((lo <= p + r) & (hi >= p - r)).all(2))
        q = p[i, 0]
        delta = closest_point(target[j], q) - q
        np.minimum.at(distances, start + i, np.linalg.norm(delta, axis=1))
    return np.percentile(distances, [50, 90, 100]) * 100 / span


class Subsystems(unittest.TestCase):
    def test_finishes(self):
        from tools.probe import unpack_glb
        from tools.studio.cap_subsystems import PALETTE, LAMP, OPTIC

        for name in ALL:
            folder = library.location(specification(name), library.BUNDLED)
            for lod in ("near", "far"):
                with self.subTest(name=name, lod=lod):
                    doc, _ = unpack_glb((folder / (lod + ".glb")).read_bytes())
                    for mat in doc["materials"]:
                        key = mat["name"]
                        pbr = mat["pbrMetallicRoughness"]
                        code, metal, rough = PALETTE[key]
                        self.assertAlmostEqual(pbr["metallicFactor"], metal)
                        self.assertAlmostEqual(pbr["roughnessFactor"], rough)
                        if "baseColorTexture" not in pbr:
                            srgb = np.array(list(bytes.fromhex(code))) / 255
                            linear = np.where(
                                srgb <= 0.04045,
                                srgb / 12.92,
                                ((srgb + 0.055) / 1.055) ** 2.4,
                            )
                            np.testing.assert_allclose(
                                pbr["baseColorFactor"][:3], linear, atol=1e-6
                            )
                        self.assertEqual(
                            any(mat.get("emissiveFactor", [])), key in (LAMP, OPTIC)
                        )

    def test_shp1(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            for name, meta in ALL.items():
                with self.subTest(name=name):
                    spec = specification(name)
                    folder, stats = library.audited(spec, library.BUNDLED)
                    self.assertTrue(meta["origin_preserved"])
                    self.assertEqual(meta["blender_units_per_game_unit"], 1)
                    for lod, minimum in [("near", 4000), ("far", 400)]:
                        audit = stats[lod]
                        self.assertGreaterEqual(audit["triangles"], minimum)
                        np.testing.assert_allclose(
                            audit["minimum"] + audit["maximum"],
                            meta["bounds"],
                            rtol=0,
                            atol=1 / 65536,
                        )
                    packet = model.encode(spec, folder, stats)
                    self.assertLessEqual(len(packet), 16 * 1024**2)
                    count, _ = model.META.unpack_from(packet, model.HEADER.size)
                    offset = model.HEADER.size + model.META.size
                    dimensions = []
                    for _ in range(count):
                        w, h = model.IMAGE.unpack_from(packet, offset)
                        dimensions.append((w, h))
                        offset += model.IMAGE.size + w * h * 4
                    self.assertEqual(
                        sorted(dimensions),
                        sorted(
                            (m["width"], m["height"])
                            for m in stats["near"]["textures"].values()
                        ),
                    )
                    path = root / "study.pack"
                    path.write_bytes(packet)
                    result = subprocess.check_output([exe, path], cwd=root, timeout=30)
                    self.assertEqual(
                        list(map(int, result.split())),
                        [
                            count,
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_reviews_and_silhouettes(self):
        sources = []
        for name in ALL:
            with self.subTest(name=name):
                folder = library.location(specification(name), library.BUNDLED)
                sources.append(folder / "source.blend")
                for view in ("review", "sheet", "turnaround", "plan"):
                    with Image.open(folder / (view + ".png"), formats=["PNG"]) as image:
                        self.assertEqual(
                            (image.size, image.mode, image.info),
                            ((3840, 2160), "RGB", {}),
                        )
                        image.verify()
                scores = probe.scores(
                    *(
                        probe.glb_triangles(folder / (lod + ".glb"))
                        for lod in ("near", "far")
                    )
                )
                self.assertGreaterEqual(min(scores.values()), 0.96, scores)
                print(f"{name} minimum silhouette IoU {min(scores.values()):.4f}")
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])

    def test_rest_pose(self):
        from collections import Counter
        from tools.probe import unpack_glb
        from tools.studio.cap_subsystems import instances

        require_archive(self)
        sockets = {}
        for name, meta in STUDIES.items():
            folder = library.location(specification(name), library.BUNDLED)
            for lod in ("near", "far"):
                doc, _ = unpack_glb((folder / (lod + ".glb")).read_bytes())
                anchors = {
                    node["name"]: node.get("translation", [0, 0, 0])
                    for node in doc["nodes"]
                }
                self.assertEqual(anchors["anchor.pivot"], [0, 0, 0])
                for i, expected in enumerate(meta["sockets"]):
                    actual = anchors[f"anchor.socket.{i}"]
                    np.testing.assert_array_equal(actual, expected)
                    sockets[meta["reference"], lod, i] = actual
        with probe.retail() as entries:
            targets = list(instances(entries))
        self.assertEqual(len({(t["ocf"], t["index"]) for t in targets}), 444)
        self.assertEqual(
            Counter(t["reference"] for t in targets),
            {m["reference"]: m["instances"] for m in STUDIES.values()},
        )
        for t in targets:
            for lod in ("near", "far"):
                socket = sockets[t["reference"], lod, t["attach"][2]]
                point = t["origin"] + t["matrix"] @ socket
                np.testing.assert_allclose(
                    point, t["parent_socket"], atol=1 / 65536, rtol=0
                )

    def test_surfaces(self):
        require_archive(self)
        with probe.retail() as entries:
            for name, meta in ALL.items():
                entry = entries[meta["reference"]]
                meshes, sockets, _ = probe.model(entry, {})
                np.testing.assert_array_equal(
                    sockets.reshape(-1, 3), np.array(meta["sockets"]).reshape(-1, 3)
                )
                visual = np.concatenate([v[f] for v, _, f, *_ in meshes if len(f)])
                np.testing.assert_array_equal(
                    np.r_[visual.min((0, 1)), visual.max((0, 1))], meta["bounds"]
                )
                hit = collision(entry)
                span = np.ptp(visual.reshape(-1, 3), 0).max()
                folder = library.location(specification(name), library.BUNDLED)
                for lod in ("near", "far"):
                    with self.subTest(name=name, lod=lod):
                        art = probe.glb_triangles(folder / (lod + ".glb"))
                        for label, source, target in [
                            ("hit to art", hit, art),
                            ("art to hit", art, hit),
                            ("visual to art", visual, art),
                            ("art to visual", art, visual),
                        ]:
                            p50, p90, worst = surface(source, target, span)
                            print(
                                f"{name} {lod} {label} p50/p90/max {p50:.3f}/{p90:.3f}/{worst:.3f}%"
                            )
                            # SAT2 extends three visible receiver panels well outside
                            # the central collision bus. Still measure the full reverse error.
                            if name == "sat2_spy_probe" and label == "art to hit":
                                self.assertLess(worst, 35)
                                continue
                            self.assertLessEqual(p90, 3, label)
                            self.assertLessEqual(worst, 8, label)
                        for direction in (
                            *np.eye(3),
                            *-np.eye(3),
                            (1, 1, 1),
                            (-1, 1, -1),
                        ):
                            # Trace the center of the collision block from both sides.
                            center = (hit.min((0, 1)) + hit.max((0, 1))) / 2
                            if intersects(hit, center, direction):
                                self.assertTrue(
                                    intersects(art, center, direction), direction
                                )


def require_archive(test):
    from tachyon.inventory import locate

    try:
        locate()
    except FileNotFoundError:
        test.skipTest("No local retail PFF")


def intersects(tris, center, direction):
    """Two-sided line through the envelope from outside its bounding sphere."""
    direction = np.array(direction, dtype=float)
    origin = center - 100 * direction
    a, b, c = tris.transpose(1, 0, 2)
    p = np.cross(direction, c - a)
    q = np.cross(origin - a, b - a)

    def dot(u, v):
        return np.sum(u * v, axis=1)

    det = dot(b - a, p)
    with np.errstate(divide="ignore", invalid="ignore"):
        u = dot(origin - a, p) / det
        v = dot(direction, q) / det
        t = dot(c - a, q) / det
        return np.any((abs(det) > 1e-10) & (t > 0) & (u >= 0) & (v >= 0) & (u + v <= 1))
