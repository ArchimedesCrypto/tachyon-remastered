"""Independent packet, finish, landing and silhouette checks for the two stations."""

from io import BytesIO
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from tools.glide import model, registry
from tools.probe import accessor, unpack_glb
from tools.studio import library, ocf_probe as probe, ocf_wave55_bases_b as bases, scrub


def directory(name):
    return library.location(bases.design(name), library.BUNDLED)


def pixels(doc, data, slot):
    image = doc["images"][doc["textures"][slot["index"]]["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(BytesIO(data[start : start + view["byteLength"]])) as bitmap:
        return np.array(bitmap.convert("RGB"))


def guidance(doc, data):
    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            if doc["materials"][p["material"]]["name"] == "Signal":
                points = np.array(
                    list(accessor(doc, data, p["attributes"]["POSITION"], "VEC3"))
                )
                indices = np.array(list(accessor(doc, data, p["indices"], "SCALAR")))
                yield points[indices.reshape(-1, 3)] * bases.SCALE


def heights(triangles, x, z):
    """Intersect a vertical line with triangle interiors, including shared seams."""
    a, b, c = triangles.transpose(1, 0, 2)
    u, v = b - a, c - a
    dx, dz = x - a[:, 0], z - a[:, 2]
    det = u[:, 0] * v[:, 2] - u[:, 2] * v[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (dx * v[:, 2] - dz * v[:, 0]) / det
        t = (dz * u[:, 0] - dx * u[:, 2]) / det
        hit = (abs(det) > 1e-9) & (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1.000001)
    return a[hit, 1] + s[hit] * u[hit, 1] + t[hit] * v[hit, 1]


class Wave55Bases(unittest.TestCase):
    def test_packets(self):
        # Standalone design injection only. Exercise both packaging entry points.
        with (
            patch.object(library, "specification", bases.design),
            patch.dict(
                registry.BUNDLED_STUDIES, dict.fromkeys(bases.STATIONS, "structure")
            ),
        ):
            rows = registry.verify_all(bases.STATIONS)
            self.assertEqual([r.name for r in rows], list(bases.STATIONS))
            for row in rows:
                with self.subTest(name=row.name):
                    _, packet = model.pack(row.name, library.BUNDLED)
                    self.assertEqual(len(packet), row.size)
                    self.assertLess(row.size, 32 * 1024**2)
                    self.assertEqual(row.reduced, ())
                    self.assertLessEqual(row.near, 120000)
                    self.assertLessEqual(row.far, 9000)
                    _, stats = library.audited(bases.design(row.name), library.BUNDLED)
                    for level in stats.values():
                        self.assertLessEqual(level["batches"], 32)
                        self.assertLessEqual(len(level["textures"]), 16)

    def test_plates_and_dependencies(self):
        sources = []
        for name in bases.STATIONS:
            folder = directory(name)
            sources.append(folder / "source.blend")
            for plate in ("review", "plan", "sheet", "turnaround"):
                with Image.open(folder / (plate + ".png"), formats=["PNG"]) as img:
                    img.load()
                    self.assertEqual(img.size, (3840, 2160))
                    self.assertEqual(img.mode, "RGB")
                    self.assertFalse(img.info)
        self.assertEqual(scrub.blender(sources), [[], []])

    def test_finishes_and_landing_marks(self):
        for name, stem in bases.STATIONS.items():
            research = stem == "GRSRCH1"
            for level in ("near", "far"):
                with self.subTest(name=name, level=level):
                    path = directory(name) / (level + ".glb")
                    doc, data = unpack_glb(path.read_bytes())
                    mats = {m["name"]: m for m in doc["materials"]}
                    wear = []
                    for key, mat in mats.items():
                        pbr = mat["pbrMetallicRoughness"]
                        if "metallicRoughnessTexture" in pbr:
                            mr = pixels(doc, data, pbr["metallicRoughnessTexture"])
                            self.assertTrue(
                                (np.ptp(mr[:, :, 1:], axis=(0, 1)) > 5).all(), key
                            )
                            wear.append(key)
                    self.assertCountEqual(wear, ["Titanium", "Ceramic", "Brass"])
                    lamp = mats["Signal"]
                    rgb = pixels(doc, data, lamp["emissiveTexture"])
                    np.testing.assert_allclose(
                        rgb.mean((0, 1)),
                        [188, 204, 212] if research else [252, 208, 44],
                        atol=1,
                    )
                    self.assertGreater(min(lamp["emissiveFactor"]), 0)
                    signal = np.concatenate(list(guidance(doc, data)))
                    up = (
                        np.cross(
                            signal[:, 1] - signal[:, 0], signal[:, 2] - signal[:, 0]
                        )[:, 1]
                        > 0
                    )
                    tops = signal[up].mean(1)[:, 1]
                    if research:
                        glass = mats["Glass"]["pbrMetallicRoughness"]["baseColorFactor"]
                        np.testing.assert_allclose(
                            255 * (1.055 * np.array(glass[:3]) ** (1 / 2.4) - 0.055),
                            [128, 172, 218],
                            atol=0.01,
                        )
                        self.assertEqual(sum(abs(tops - 141.869) < 0.002), 24 * 2)
                        hull = probe.glb_triangles(path) * bases.SCALE
                        for x, z in ((0, 0), (32, 0), (-32, 0), (0, 32), (0, -32)):
                            self.assertAlmostEqual(
                                141.85 - max(heights(hull, x, z)), 283.29, delta=0.1
                            )
                    else:
                        for y in (-1642.724, -1642.619):
                            self.assertEqual(sum(abs(tops - y) < 0.002), 8 * 4)
                            self.assertEqual(sum(abs(tops - y - 1.735) < 0.002), 12 * 2)
                    if "PAD_CORNERS_CSV" in os.environ:
                        marks = list(
                            bases.markings(Path(os.environ["PAD_CORNERS_CSV"]), stem)
                        )
                        self.assertEqual(len(marks), 24 if research else 40)
                        for (x, y, z), (w, d), stroke in marks:
                            samples = [(x, z)]
                            if stroke:
                                u, v, a, b = stroke
                                samples.extend(
                                    [(x + u * (w - a), z), (x, z + v * (d - b))]
                                )
                            for px, pz in samples:
                                self.assertAlmostEqual(
                                    max(heights(signal, px, pz)), y, delta=0.001
                                )

    def test_in_memory_silhouettes(self):
        try:
            probe.locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        for name, count in (("independence_base", 137), ("galspan_research", 40)):
            frames, ref = bases.survey(name)
            self.assertEqual(len(frames), count)
            for level in ("near", "far"):
                with self.subTest(name=name, level=level):
                    candidate = (
                        probe.glb_triangles(directory(name) / (level + ".glb"))
                        * bases.SCALE
                    )
                    scores = probe.scores(ref, candidate, width=2048)
                    self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                    self.assertGreaterEqual(min(scores.values()), 0.9, scores)
