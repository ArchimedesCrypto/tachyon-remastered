"""Static room checks. No game or archive needed."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tools.glide import model, registry
from tools.probe import accessor, unpack_glb
from tools.studio import contract, ocf_probe, scrub
from tools.studio.hangars_fringe import ROOMS, STUDIES, design


def triangles(path):
    doc, blob = unpack_glb(path.read_bytes())
    for mesh in doc["meshes"]:
        (part,) = mesh["primitives"]
        v = np.array(list(accessor(doc, blob, part["attributes"]["POSITION"], "VEC3")))
        i = np.array(list(accessor(doc, blob, part["indices"], "SCALAR")))
        yield doc["materials"][part["material"]]["name"], v[i.reshape(-1, 3)]


def intersects(tris, start, end):
    """Two-sided segment test, including edges."""
    direction = np.subtract(end, start)
    a, b, c = tris.transpose(1, 0, 2)
    u, v = b - a, c - a
    p, q = np.cross(direction, v), np.cross(start - a, u)

    def dot(x, y):
        return np.sum(x * y, axis=1)

    det = dot(u, p)
    with np.errstate(divide="ignore", invalid="ignore"):
        x, y, t = dot(start - a, p) / det, dot(direction, q) / det, dot(v, q) / det
        return (abs(det) > 1e-9) & (x >= -1e-7) & (y >= -1e-7) & (x + y <= 1.0000001) & (t >= 0) & (t <= 1)


class FringeHangars(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = {name: contract.verify_pair(STUDIES / name / "r01", design(name)) for name in ROOMS}

    def test_profile_and_bounds(self):
        for name, room in ROOMS.items():
            for level, row in self.stats[name].items():
                with self.subTest(name=name, level=level):
                    low, high = (40000, 95000) if level == "near" else (4000, 9000)
                    self.assertTrue(low <= row["triangles"] <= high)
                    self.assertLessEqual(len(row["textures"]), 16)
                    np.testing.assert_allclose(row["minimum"], room.low, atol=0.00003)
                    np.testing.assert_allclose(row["maximum"], room.high, atol=0.00003)

    def test_shp1_reader_without_reductions(self):
        from tests.test_renderer import HERE, compile_fixture

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for name, stats in self.stats.items():
                with self.subTest(name=name):
                    self.assertEqual(registry._reductions(name, stats), ())
                    packet, unit = registry._fit_positions(
                        model.encode(design(name), STUDIES / name / "r01", stats), stats
                    )
                    self.assertEqual(
                        unit, {"BHANGA": 8, "BHANGB": 4, "MYSTHANG": 16, "FRNTHANG": 16}[ROOMS[name].pak]
                    )
                    self.assertLessEqual(len(packet), 32 * 1024 * 1024)
                    path = root / (name + ".pack")
                    path.write_bytes(packet)
                    result = subprocess.run(
                        [str(reader), path.name],
                        cwd=root,
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    self.assertEqual(
                        list(map(int, result.stdout.split())),
                        [
                            len(stats["near"]["textures"]),
                            180,
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_inward_shell_pad_footprints_and_sightlines(self):
        for name, room in ROOMS.items():
            for level in self.stats[name]:
                with self.subTest(name=name, level=level):
                    batches = dict(triangles(STUDIES / name / "r01" / (level + ".glb")))
                    tris = np.concatenate(list(batches.values()))
                    a, b, c = tris.transpose(1, 0, 2)
                    normals = np.cross(b - a, c - a)
                    for k in range(3):
                        for edge, side in ((room.low, 1), (room.high, -1)):
                            shell = (abs(tris[:, :, k] - edge[k]) < 0.00004).all(axis=1)
                            self.assertEqual(shell.sum(), 2)
                            self.assertTrue((side * normals[shell, k] > 0).all())
                    deck = batches["Landing"]
                    a, b, c = deck.transpose(1, 0, 2)
                    self.assertTrue((np.cross(b - a, c - a)[:, 1] > 0).all())
                    np.testing.assert_allclose(deck[:, :, 1], room.floor, atol=0.00001)
                    for (x, _, z), rect in zip(room.centers, room.pads):
                        # Collect the entire connected island under each anchor.
                        selected = intersects(deck, (x, 2, z), (x, -1, z))
                        self.assertTrue(selected.any())
                        while True:
                            verts = set(map(tuple, deck[selected].reshape(-1, 3)))
                            linked = np.array([any(tuple(v) in verts for v in face) for face in deck])
                            if np.array_equal(linked, selected):
                                break
                            selected = linked
                        xz = deck[selected].reshape(-1, 3)[:, [0, 2]]
                        np.testing.assert_allclose(np.r_[xz.min(0), xz.max(0)], rect, atol=0.00003)
                    eye = np.array(room.socket) + [0, 5, 0]
                    low, high = tris.min(axis=1), tris.max(axis=1)
                    for x, z in (*room.probes, *[(x, z) for x, _, z in room.centers]):
                        self.assertTrue(intersects(deck, (x, 2, z), (x, -1, z)).any())
                        # Conservative clearance box above the painted surface, independent of winding.
                        upper = (x + 4, 12, z + 4)
                        lower = (x - 4, room.floor + 0.05, z - 4)
                        self.assertFalse(((low <= upper) & (high >= lower)).all(axis=1).any())
                        target = (x, 5, z)
                        candidates = (
                            (low <= np.maximum(eye, target)) & (high >= np.minimum(eye, target))
                        ).all(axis=1)
                        self.assertFalse(intersects(tris[candidates], eye, target).any())

    def test_silhouettes_without_enclosing_shell(self):
        for name, room in ROOMS.items():

            def interior(level):
                t = ocf_probe.glb_triangles(STUDIES / name / "r01" / (level + ".glb"))
                return t[(np.ptp(t, axis=1) < np.subtract(room.high, room.low) - 0.001).all(axis=1)]

            for view, score in ocf_probe.scores(interior("near"), interior("far"), width=768).items():
                with self.subTest(name=name, view=view):
                    self.assertGreater(score, 0.94)

    def test_studio_products(self):
        plates = ("review.png", "sheet.png", "turnaround.png", "plan.png")
        for name in ROOMS:
            folder = STUDIES / name / "r01"
            self.assertEqual(
                {p.name for p in folder.iterdir()}, {"source.blend", "near.glb", "far.glb", *plates}
            )
            for key in plates:
                with Image.open(folder / key) as im:
                    self.assertEqual(im.size, (3840, 2160))
                    self.assertEqual(im.mode, "RGB")
                    self.assertFalse(im.info.get("Software"))
                self.assertFalse(list(scrub.findings(Path(key), (folder / key).read_bytes())))
