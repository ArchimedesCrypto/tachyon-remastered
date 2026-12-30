"""Offline measurements of the Tier 1 hulls in glTF metres (+Z bow)."""

from pathlib import Path
from io import BytesIO
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tests.test_renderer import compile_fixture, HERE
from tools.studio import library, ocf_probe
from tools.glide import registry, model, fleet_packs
from tools.probe import unpack_glb

# Each station contains the two remaining axis intervals, in table order.
CAD = {
    "mineral_mining_vessel": (
        [50.457, 46.748, 184.893],
        [
            (-81.353, -17.025, 16.655, -12.999, 16.169),
            (-65.082, -17.062, 16.693, -13.079, 16.169),
            (-48.812, -19.135, 19.075, -18.301, 17.384),
            (-32.541, -25.229, 25.229, -23.374, 23.374),
            (-16.271, -25.229, 25.229, -23.374, 23.374),
            (0.0, -25.229, 25.229, -23.374, 23.374),
            (16.271, -25.229, 25.229, -23.374, 23.374),
            (32.541, -25.229, 25.229, -23.374, 23.374),
            (48.812, -25.229, 25.229, -23.374, 23.374),
            (65.082, -14.525, 14.465, -12.542, 19.43),
            (81.353, -8.746, 8.61, -12.54, 7.535),
        ],
        [
            (-22.201, -18.948, -3.405, -38.534, 51.463),
            (-16.651, -23.374, 8.165, -91.942, 55.085),
            (-11.101, -19.284, 21.628, -92.444, 76.233),
            (-5.55, -16.347, 22.792, -92.139, 92.447),
            (0.0, -14.701, 23.374, -92.422, 92.447),
            (5.55, -16.347, 22.792, -92.139, 92.447),
            (11.101, -19.284, 21.628, -92.447, 74.809),
            (16.651, -23.374, 8.165, -91.942, 55.085),
            (22.201, -18.948, -3.405, -38.534, 51.463),
        ],
    ),
    "sistine_barge": (
        [143.373, 85.854, 211.675],
        [
            (-93.137, -70.0, 70.0, -41.183, -21.236),
            (-74.51, -71.687, 71.687, -42.927, 30.373),
            (-55.882, -70.253, 70.253, -41.236, 30.459),
            (-37.255, -70.0, 70.0, -41.236, 29.812),
            (-18.627, -71.687, 71.687, -42.927, 28.862),
            (0.0, -70.0, 70.0, -41.236, 30.821),
            (18.627, -71.687, 71.687, -42.927, 28.81),
            (37.255, -70.0, 70.0, -41.236, 30.706),
            (54.5, -71.687, 71.687, -42.927, 29.5),
            (74.51, -70.0, 70.0, -41.236, -13.158),
            (93.137, -70.0, 70.0, -41.177, -15.59),
        ],
        [
            (-63.084, -42.927, -15.46, -98.146, 99.346),
            (-47.313, -41.236, -13.158, -105.693, 105.838),
            (-31.542, -41.236, -15.29, -105.838, 99.346),
            (-15.771, -41.236, -13.629, -105.838, 99.346),
            (0.0, -41.236, 41.171, -105.838, 99.346),
            (15.771, -41.236, 41.171, -105.838, 99.346),
            (31.542, -41.236, 42.927, -105.838, 99.346),
            (47.313, -41.236, -13.158, -105.812, 99.346),
            (63.084, -42.927, -15.46, -98.146, 99.346),
        ],
    ),
    "independent_piranha": (
        [6.104, 2.778, 8.275],
        [
            (-3.641, -0.904, 0.904, -1.389, 1.35),
            (-2.913, -2.689, 2.689, -1.389, 0.931),
            (-2.185, -3.037, 3.037, -0.866, 0.732),
            (-1.456, -2.988, 2.988, -0.977, 0.757),
            (-0.728, -2.925, 2.925, -1.132, 0.775),
            (0.0, -2.66, 2.66, -0.65, 0.776),
            (0.728, -1.419, 1.419, -0.637, 0.665),
            (1.456, -1.217, 1.217, -0.693, 0.534),
            (2.185, -1.08, 1.08, -0.82, 0.471),
            (2.913, -0.862, 0.862, -0.836, 0.348),
            (3.641, -0.39, 0.39, -0.758, 0.117),
        ],
        [
            (-2.686, -0.194, -0.002, -2.914, -0.04),
            (-2.014, -0.235, 0.114, -3.102, 0.004),
            (-1.343, -0.409, 0.294, -3.309, 1.221),
            (-0.671, -1.267, 1.267, -4.137, 3.148),
            (0.0, -1.14, 0.783, -3.32, 4.137),
            (0.671, -1.267, 1.267, -4.137, 3.148),
            (1.343, -0.409, 0.294, -3.309, 1.221),
            (2.014, -0.235, 0.114, -3.102, 0.004),
            (2.686, -0.194, -0.002, -2.914, -0.04),
        ],
    ),
    "hajod_barracuda": (
        [8.872, 7.304, 17.92],
        [
            (-7.885, -2.559, 2.559, -2.012, 1.895),
            (-6.308, -4.436, 4.436, -2.176, 3.652),
            (-4.731, -4.436, 4.436, -2.665, 3.652),
            (-3.154, -4.436, 4.436, -2.914, 3.199),
            (-1.577, -3.749, 3.743, -3.157, 2.746),
            (0.0, -3.426, 3.42, -3.652, 2.127),
            (1.577, -2.789, 2.782, -1.841, 1.971),
            (3.154, -2.493, 2.487, -1.841, 1.816),
            (4.731, -1.906, 1.9, -3.449, 1.66),
            (6.308, -1.508, 1.502, -3.449, 1.092),
            (7.885, -0.736, 0.73, -3.026, 0.649),
        ],
        [
            (-3.904, -1.837, 0.452, -6.732, -0.581),
            (-2.928, -2.288, 2.274, -8.474, 2.594),
            (-1.952, -3.642, 3.652, -8.96, 5.567),
            (-0.976, -3.652, 3.652, -8.96, 7.936),
            (0.0, -3.449, 2.127, -7.118, 8.96),
            (0.976, -3.652, 3.652, -8.96, 7.936),
            (1.952, -3.642, 3.652, -8.96, 5.567),
            (2.928, -2.288, 2.274, -8.474, 2.594),
            (3.904, -1.837, 0.452, -6.732, -0.581),
        ],
    ),
}


def sections(triangles, axis, stations):
    """Intersect triangle edges, including edges ending exactly on a station."""
    a = triangles.reshape(-1, 3)
    b = np.roll(triangles, 1, axis=1).reshape(-1, 3)
    edges = a[:, axis] != b[:, axis]
    a, b = a[edges], b[edges]
    lower = np.minimum(a[:, axis], b[:, axis])
    upper = np.maximum(a[:, axis], b[:, axis])
    for at, *limits in stations:
        crossing = (lower <= at) & (upper >= at)
        start = a[crossing]
        delta = b[crossing] - start
        points = start + delta * ((at - start[:, axis]) / delta[:, axis])[:, None]
        for i, (lo, hi) in zip({2: (0, 1), 0: (1, 2)}[axis], np.reshape(limits, (2, 2)), strict=True):
            low, high = points[:, i].min(), points[:, i].max()
            yield (
                max(abs(low - lo), abs(high - hi), abs(high - low - (hi - lo))) / (hi - lo),
                (axis, at, i, lo, hi, low, high),
            )


class VesselTests(unittest.TestCase):
    def test_envelopes(self):
        for name, (size, longitudinal, spanwise) in CAD.items():
            folder = library.location(library.specification(name), library.BUNDLED)
            pair = []
            worst = 0
            for lod in ("near", "far"):
                triangles = ocf_probe.glb_triangles(folder / (lod + ".glb"))
                pair.append(triangles)
                with self.subTest(name=name, lod=lod):
                    for sign in (1, -1):
                        np.testing.assert_allclose(
                            (sign * triangles).max((0, 1)), np.array(size) / 2, atol=0.002
                        )
                    errors = [*sections(triangles, 2, longitudinal), *sections(triangles, 0, spanwise)]
                    worst = max(worst, max(errors)[0])
                    self.assertLessEqual(max(errors)[0], 0.12, max(errors))
            scores = ocf_probe.scores(*pair, width=2048)
            print(
                name,
                "maximum section error",
                round(worst, 5),
                "minimum IoU",
                round(min(scores.values()), 5),
            )
            self.assertGreaterEqual(min(scores.values()), 0.97, (name, scores))

    def test_paint(self):
        for name in CAD:
            folder = library.location(library.specification(name), library.BUNDLED)
            for lod in ("near", "far"):
                with self.subTest(name=name, lod=lod):
                    doc, blob = unpack_glb((folder / (lod + ".glb")).read_bytes())
                    for mat in doc["materials"]:
                        self.assertNotIn("normalTexture", mat)
                        self.assertNotIn("occlusionTexture", mat)
                        if mat["name"] not in ("Ceramic", "Titanium", "Ochre"):
                            continue
                        pbr = mat["pbrMetallicRoughness"]
                        for slot, size in [("baseColorTexture", 1024), ("metallicRoughnessTexture", 512)]:
                            tex = doc["textures"][pbr[slot]["index"]]
                            image = doc["images"][tex["source"]]
                            view = doc["bufferViews"][image["bufferView"]]
                            off = view.get("byteOffset", 0)
                            with Image.open(BytesIO(blob[off : off + view["byteLength"]])) as im:
                                self.assertEqual(im.size, (size, size))
                                for low, high in im.getextrema()[1:3]:
                                    self.assertLess(low, high)

    def test_packets(self):
        with tempfile.TemporaryDirectory() as work:
            reader = Path(work) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for name in CAD:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    folder, stats = library.audited(spec, library.BUNDLED)
                    self.assertEqual(registry._reductions(name, stats), ())
                    packet = model.encode(spec, folder, stats)
                    self.assertLessEqual(len(packet), 32 * 1024**2)
                    fleet_packs.verify(packet, spec, stats)
                    fitted, unit = registry._fit_positions(packet, stats)
                    path = Path(work) / "study.shp"
                    path.write_bytes(fitted)
                    result = subprocess.check_output([reader, path], timeout=30)
                    self.assertEqual(
                        list(map(int, result.split())),
                        [
                            len(stats["near"]["textures"]),
                            165,
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )
                    print(name, len(packet), unit, result.decode().strip())

    def test_plates(self):
        for name in CAD:
            folder = library.location(library.specification(name), library.BUNDLED)
            self.assertTrue((folder / "source.blend").is_file())
            for plate, size in [
                ("review", (3840, 2160)),
                ("catalog", (490, 375)),
                ("loadout", (780, 1195)),
                ("plan", (1280, 1280)),
            ]:
                with Image.open(folder / (plate + ".png")) as im:
                    im.load()
                    self.assertEqual(im.size, size)
                    self.assertFalse(im.text)
                    self.assertEqual(im.mode, "RGBA" if plate in ("catalog", "loadout") else "RGB")
