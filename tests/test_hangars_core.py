"""Offline room registration, visibility and the production SHP1 parser."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tests.test_renderer import HERE, compile_fixture
from tests.test_ocf_starbases_a import blocked
from tools.glide import model, registry
from tools.probe import accessor, unpack_glb
from tools.studio import contract, ocf_probe
from tools.studio.hangars_core import ROOMS, directory, spec


def triangles(path):
    doc, blob = unpack_glb(path.read_bytes())
    for mesh in doc["meshes"]:
        (p,) = mesh["primitives"]
        pts = np.array(list(accessor(doc, blob, p["attributes"]["POSITION"], "VEC3")))
        indices = np.array(list(accessor(doc, blob, p["indices"], "SCALAR")))
        yield doc["materials"][p["material"]]["name"], pts[indices.reshape(-1, 3)]


def island(deck, bounds):
    a, c, b, d = bounds
    x, z = deck[:, :, 0], deck[:, :, 2]
    inside = (
        (x >= a - 0.0001) & (x <= b + 0.0001) & (z >= c - 0.0001) & (z <= d + 0.0001)
    ).all(1)
    return deck[inside]


def edge_clearances(pad, points):
    # Recover the convex perimeter from exported triangles in CCW XZ order.
    corners = np.unique(pad.reshape(-1, 3)[:, ::2], axis=0)
    x, z = (corners - corners.mean(axis=0)).T
    poly = corners[np.argsort(np.arctan2(z, x))]
    edges = np.roll(poly, -1, axis=0) - poly
    dx, dz = (points[:, None] - poly).transpose(2, 0, 1)
    return (edges[:, 0] * dz - edges[:, 1] * dx) / np.linalg.norm(edges, axis=1)


def hits(tris, eye, ray):
    """Two-sided ray hits and signed normal dot direction, closest first."""
    a, b, c = tris.transpose(1, 0, 2)
    e, f = b - a, c - a
    det = np.cross(e, f) @ ray
    valid = abs(det) > 1e-9
    delta = a - eye

    def ratio(n):
        return np.divide(n, det, out=np.zeros_like(n), where=valid)

    u = ratio(np.cross(f, delta) @ ray)
    v = ratio(np.cross(delta, e) @ ray)
    t = ratio(np.einsum("ij,ij->i", np.cross(e, f), delta))
    mask = valid & (t > 1e-6) & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001)
    return sorted(zip(t[mask], det[mask]))


class Hangars(unittest.TestCase):
    def test_berth_markings(self):
        for name, room in ROOMS.items():
            sockets = np.asarray(room.berths)
            self.assertEqual(sockets.shape, (5, 2))
            np.testing.assert_array_equal(sockets * 65536, np.rint(sockets * 65536))
            for lod in ("near", "far"):
                with self.subTest(name=name, lod=lod):
                    groups = dict(triangles(directory(name) / (lod + ".glb")))
                    full = np.concatenate(list(groups.values()))
                    paint = full[
                        (abs(full[:, :, 1] - room.floor - 0.012) < 1e-6).all(1)
                    ]
                    a, b, c = paint.transpose(1, 0, 2)
                    self.assertTrue((np.cross(b - a, c - a)[:, 1] > 0).all())
                    marks = paint[:, :, ::2]
                    nearest = np.linalg.norm(
                        marks.mean(axis=1)[:, None] - sockets, axis=2
                    ).argmin(axis=1)
                    errors, margins = [], []
                    for i, socket in enumerate(sockets):
                        pad = island(groups["Deck"], room.pads[i])
                        h = edge_clearances(pad, socket[None]).min()
                        self.assertGreater(h, 2)
                        scale = min(1, (h - 2) / 15.639)
                        near = lod == "near"
                        segments, ticks = (12, 72) if near else (5, 24)
                        radii = [119, 122, 299, 304]
                        if near:
                            radii.extend([244, 246, 310, 314])
                        # Two triangles per tick or arc segment. Count all paint,
                        # including any unexpected duplicate or displaced assembly.
                        tris = marks[nearest == i]
                        self.assertEqual(
                            len(tris), 8 * segments * len(radii) + 2 * ticks
                        )
                        pts = np.unique(tris.reshape(-1, 2), axis=0)
                        margins.append(edge_clearances(pad, pts).min())
                        self.assertGreaterEqual(margins[-1], 2 - 1e-5)
                        distances = np.linalg.norm(pts - socket, axis=1)
                        self.assertEqual(
                            len(pts), 8 * (segments + 1) * len(radii) + 4 * ticks
                        )
                        # Fit both rims of every ring independently in world coordinates.
                        for radius in radii:
                            target = radius * 51 / 1024 * scale
                            rim = pts[abs(distances - target) < 0.001]
                            self.assertEqual(len(rim), 8 * (segments + 1))
                            matrix = np.column_stack((2 * rim, np.ones(len(rim))))
                            fit = np.linalg.lstsq(
                                matrix, (rim**2).sum(axis=1), rcond=None
                            )[0]
                            errors.append(np.linalg.norm(fit[:2] - socket))
                            self.assertLess(errors[-1], 0.001)
                    print(
                        name,
                        lod,
                        "max centre error",
                        max(errors),
                        "min edge clearance",
                        min(margins),
                    )

    def test_interiors(self):
        for name, room in ROOMS.items():
            levels = []
            for lod in ("near", "far"):
                with self.subTest(name=name, lod=lod):
                    groups = dict(triangles(directory(name) / (lod + ".glb")))
                    full = np.concatenate(list(groups.values()))
                    levels.append(full)
                    self.assertGreaterEqual(len(full), 40000 if lod == "near" else 4000)
                    np.testing.assert_allclose(full.min((0, 1)), room.low, atol=0.00002)
                    np.testing.assert_allclose(
                        full.max((0, 1)), room.high, atol=0.00002
                    )
                    deck = groups["Deck"]
                    self.assertTrue(np.allclose(deck[:, :, 1], room.floor))
                    self.assertTrue(
                        (
                            np.cross(deck[:, 1] - deck[:, 0], deck[:, 2] - deck[:, 0])[
                                :, 1
                            ]
                            > 0
                        ).all()
                    )
                    eye = np.array(room.probes[0])
                    counted = 0
                    for a, c, b, d in room.pads:
                        pad = island(deck, (a, c, b, d))
                        counted += len(pad)
                        np.testing.assert_allclose(
                            pad.min((0, 1)), [a, room.floor, c], atol=0.00002
                        )
                        np.testing.assert_allclose(
                            pad.max((0, 1)), [b, room.floor, d], atol=0.00002
                        )
                        centre = np.array([(a + b) / 2, room.floor + 5, (c + d) / 2])
                        self.assertAlmostEqual(
                            hits(pad, centre, [0, -1, 0])[0][0], 5, places=4
                        )
                        for dx in (-6, 0, 6):
                            for height in (-3, 7):
                                ray = centre + [dx, height, 0] - eye
                                self.assertGreater(hits(full, eye, ray)[0][0], 1)
                        # Keep a 12 x 15 x 12 volume over each pad centre clear.
                        dx, dy, dz = (full - centre).transpose(2, 0, 1)
                        self.assertIsNone(
                            blocked(
                                full,
                                (dx + 6, 6 - dx, dy + 4.8, 10.2 - dy, dz + 6, 6 - dz),
                            )
                        )
                    self.assertEqual(counted, len(deck))
                    for p in room.probes[1:]:
                        self.assertGreater(
                            hits(full, eye, np.subtract(p, eye))[0][0], 1
                        )
                        self.assertAlmostEqual(
                            hits(deck, p, [0, -1, 0])[0][0], p[1] - room.floor, places=4
                        )
                    for ray in np.vstack((np.eye(3), -np.eye(3))):
                        self.assertLess(hits(full, eye, ray)[0][1], 0)
            if len(levels) == 2:
                for view, score in ocf_probe.scores(*levels, width=512).items():
                    self.assertGreater(score, 0.98, (name, view))

    def test_products(self):
        for name in ROOMS:
            folder = directory(name)
            self.assertEqual(
                {p.name for p in folder.iterdir()},
                {
                    "source.blend",
                    "near.glb",
                    "far.glb",
                    "review.png",
                    "plan.png",
                    "sheet.png",
                    "turnaround.png",
                },
            )
            for path in folder.glob("*.png"):
                with Image.open(path) as plate:
                    self.assertEqual(
                        (plate.size, plate.mode, plate.info), ((3840, 2160), "RGB", {})
                    )
                    # A valid PNG can still show the inside of a support.
                    preview = np.asarray(plate.convert("L").resize((160, 90)))
                    for row in np.split(preview, 2):
                        for tile in np.split(row, 2, axis=1):
                            self.assertGreater(tile.std(), 10, path)

    def test_cpp_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            for name, room in ROOMS.items():
                with self.subTest(name=name):
                    design = root / (name + ".json")
                    design.write_text(json.dumps(spec(name)), encoding="utf-8")
                    data = contract.read_design(design)
                    stats = contract.verify_pair(directory(name), data)
                    packet, unit = registry._fit_positions(
                        model.encode(data, directory(name), stats), stats
                    )
                    self.assertEqual(unit, room.divisor)
                    self.assertLessEqual(len(packet), model.MAX_PAYLOAD)
                    maps = stats["near"]["textures"]
                    offset = model.HEADER.size + model.META.size
                    sizes = []
                    for _ in maps:
                        w, h = model.IMAGE.unpack_from(packet, offset)
                        sizes.append((w, h))
                        offset += model.IMAGE.size + w * h * 4
                    self.assertCountEqual(
                        sizes, [(v["width"], v["height"]) for v in maps.values()]
                    )
                    # Compare every packet coordinate with its exported vertex,
                    # including pad surfaces. No bounding-box recentring allowed.
                    for lod in ("near", "far"):
                        doc, blob = unpack_glb(
                            (directory(name) / (lod + ".glb")).read_bytes()
                        )
                        (count,) = model.COUNT.unpack_from(packet, offset)
                        offset += model.COUNT.size
                        self.assertEqual(count, len(doc["meshes"]))
                        for mesh in doc["meshes"]:
                            vertices, indices, *_ = model.BATCH.unpack_from(
                                packet, offset
                            )
                            offset += model.BATCH.size
                            points = np.frombuffer(
                                packet, "<f4", 8 * vertices, offset
                            ).reshape(-1, 8)
                            pos = mesh["primitives"][0]["attributes"]["POSITION"]
                            np.testing.assert_array_equal(
                                points[:, :3] * unit,
                                list(accessor(doc, blob, pos, "VEC3")),
                            )
                            offset += vertices * model.VERTEX.size + indices * 4
                    self.assertEqual(offset, len(packet))
                    target = root / (name + ".pack")
                    target.write_bytes(packet)
                    output = subprocess.check_output(
                        [exe, target], cwd=root, timeout=30
                    )
                    self.assertEqual(
                        list(map(int, output.split())),
                        [
                            len(maps),
                            data["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )
                    print(name, len(packet), "bytes,", len(maps), "maps, 0 reductions")


if __name__ == "__main__":
    unittest.main()
