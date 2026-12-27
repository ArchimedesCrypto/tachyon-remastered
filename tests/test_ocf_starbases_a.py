"""Bundled station exports, visual clearance, and the compiled SHP1 reader."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model, registry
from tools.probe import unpack_glb
from tools.studio import library, ocf_probe as probe, scrub
from tools.studio.ocf_starbases_a import STATIONS


# Each plane is positive inside the inset flight corridor. Work in bay-local
# coordinates so the diagonal Bora landing axis is checked at its true angle.
def corridors(name, triangles):
    if name == "sol_starbase":
        x, y, z = triangles.transpose(2, 0, 1)
        yield x + 37.8, 37.1 - x, y + 13.95, 13.6 - y, z - 146, 700 - z
        yield x + 31.8, 31.8 - x, y + 13.5, 13.3 - y, z + 140, 146 - z
    elif name == "bora_station":
        local = (triangles - [-523.130611, 330.004303, -720.027284]) @ probe.rotation(
            (216, 0, 0)
        )
        x, y, z = local.transpose(2, 0, 1)
        yield x + 69, 69 - x, y - 22, 78 - y, z - 160, 720 - z
        yield x + 41, 41 - x, y - 22, 62 - y, z + 29, 160 - z
    else:
        x, y, z = (triangles - [0.005173, 282.192551, -341.095688]).transpose(2, 0, 1)
        width = 35.8 - (y + 9.65) * 0.358
        yield width + x, width - x, y + 9.2, 10.3 - y, z + 500, -145 - z
        yield x + 22, 22 - x, y + 9.2, 10.3 - y, z + 145, -76 - z


def blocked(triangles, planes):
    """Clip potential intersections against all six half spaces, including edges."""
    distances = np.stack(planes, axis=2)
    for idx in np.flatnonzero((distances.max(axis=1) >= 0).all(axis=1)):
        polygon = list(distances[idx])
        for i in range(6):
            result = []
            for a, b in zip(polygon, polygon[1:] + polygon[:1]):
                if (a[i] < 0) != (b[i] < 0):
                    result.append(a + (b - a) * a[i] / (a[i] - b[i]))
                if b[i] >= 0:
                    result.append(b)
            polygon = result
        if polygon:
            return triangles[idx].round(3).tolist()


class Starbases(unittest.TestCase):
    def test_studies(self):
        self.assertEqual(
            set(STATIONS), {"sol_starbase", "bora_station", "galspan_station"}
        )
        sources = []
        for name, (stem, title, count) in STATIONS.items():
            with self.subTest(name=name):
                spec = library.specification(name)
                self.assertEqual((spec["revision"], spec["type"]), ("r01", "station"))
                details = spec["retail"]
                self.assertEqual(
                    (details["assembly"], details["object"], details["parts"]),
                    (stem + ".OCF", title, count),
                )
                folder, stats = library.audited(spec, library.BUNDLED)
                self.assertEqual(
                    {p.name for p in folder.iterdir()},
                    {"near.glb", "far.glb", "source.blend", "review.png"},
                )
                for level, limit in (("near", 120000), ("far", 9000)):
                    info = stats[level]
                    self.assertEqual(
                        set(info["materials"]), set(spec["required_materials"])
                    )
                    self.assertLessEqual(info["batches"], 12)
                    self.assertLessEqual(info["triangles"], limit)
                    glb = folder / (level + ".glb")
                    document, _ = unpack_glb(glb.read_bytes())
                    for material in document["materials"]:
                        pbr = material["pbrMetallicRoughness"]
                        if "baseColorTexture" in pbr:
                            self.assertIn("metallicRoughnessTexture", pbr)
                    tris = probe.glb_triangles(glb)
                    self.assertEqual(len(tris), info["triangles"])
                    for planes in corridors(name, tris):
                        self.assertIsNone(blocked(tris, planes), level)
                    if name == "sol_starbase":
                        self.assertIn("Deck", info["materials"])
                        # The new fittings must also clear the measured lip
                        # and the wider rectangular envelope behind it.
                        x, y, z = tris.transpose(2, 0, 1)
                        for planes in (
                            (x + 38.11, 37.4 - x, y + 14.23, 13.88 - y, z - 146, 700 - z),
                            (x + 33.22, 32.25 - x, y + 14.23, 13.88 - y, z + 202, 145.89 - z),
                        ):
                            self.assertIsNone(blocked(tris, planes), level)
                for path in [
                    library.ROOT / "art" / (name + ".json"),
                    *folder.iterdir(),
                ]:
                    rel = path.relative_to(library.ROOT)
                    self.assertEqual(
                        list(scrub.findings(rel, scrub.contents(path))), [], rel
                    )
                sources.append(folder / "source.blend")
                path = folder / "review.png"
                with Image.open(path, formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(
                        (image.size, image.mode, image.info), ((3840, 2160), "RGB", {})
                    )
                data = path.read_bytes()
                offset = 8
                while offset < len(data):
                    self.assertIn(
                        data[offset + 4 : offset + 8], (b"IHDR", b"IDAT", b"IEND")
                    )
                    offset += int.from_bytes(data[offset : offset + 4], "big") + 12
                self.assertEqual(offset, len(data))
        self.assertEqual(scrub.blender(sources), [[] for _ in STATIONS])

    def test_cpp_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            exe = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", exe)
            for name in STATIONS:
                with self.subTest(name=name):
                    spec = library.specification(name)
                    folder, stats = library.audited(spec, library.BUNDLED)
                    packet, unit = registry._fit_positions(
                        model.encode(spec, folder, stats), stats
                    )
                    self.assertEqual(unit, spec["packet_m_per_unit"])
                    self.assertLess(len(packet), 32 * 1024**2)
                    target = root / "station.pack"
                    target.write_bytes(packet)
                    out = subprocess.check_output([exe, target], cwd=root, timeout=30)
                    self.assertEqual(
                        list(map(int, out.split())),
                        [
                            len(stats["near"]["textures"]),
                            spec["levels"][0]["min_height_px"],
                            stats["near"]["triangles"],
                            stats["far"]["triangles"],
                        ],
                    )

    def test_retail(self):
        try:
            locate()
        except FileNotFoundError:
            self.skipTest("No local retail PFF")
        with probe.retail() as entries:
            for name, (stem, title, count) in STATIONS.items():
                with self.subTest(name=name):
                    spec = library.specification(name)
                    folder = library.location(spec, library.BUNDLED)
                    obj, ocf, *_, declared, found = probe.summary(entries, stem)
                    self.assertEqual(
                        (obj, ocf, declared, found),
                        (title, stem + ".OCF", count, count),
                    )
                    parts = probe.assemble(entries, ocf)
                    self.assertEqual(len(parts), count)
                    (bay,) = [p for p in parts.values() if "DOCK" in p["fields"]]
                    self.assertEqual(bay["fields"]["DOCK"], spec["retail"]["dock"])
                    (marker,) = [
                        p for p in parts.values() if p["fields"]["TYPE"] == [11]
                    ]
                    for key, v in (
                        ("dock.1", marker["origin"]),
                        ("approach.1", marker["sockets"][0]),
                    ):
                        np.testing.assert_allclose(
                            v[[0, 2, 1]] * [1, -1, 1],
                            spec["anchors"][key],
                            atol=1e-5,
                            rtol=0,
                        )
                    ref = probe.triangles(parts)
                    for planes in corridors(name, ref):
                        self.assertIsNone(blocked(ref, planes))
                    for level in ("near", "far"):
                        scores = probe.scores(
                            ref, probe.glb_triangles(folder / (level + ".glb"))
                        )
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(
                            min(scores.values()),
                            {"sol_starbase": 0.97, "bora_station": 0.96, "galspan_station": 0.91}[name],
                            (level, scores),
                        )
