"""Offline delivery checks and optional local Sol sector and assembly probes."""

import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from tachyon.archive import sector
from tachyon.inventory import locate
from tools.glide import registry
from tools.studio import (
    library,
    ocf_probe as probe,
    ocf_sol_extra_stations as sol,
    scrub,
)


EXPECTED = {
    "ganymede_station": ("GANYMEDE", "GANYMEDF.DES", 146, "GANYILPLTFR2"),
    "mira_vista_shipyard": ("MIRVISTA", "MIRVISTF.DES", 227, "ILANDBAY.PAK"),
}


class SolStations(unittest.TestCase):
    def test_cpp_packets(self):
        # Exercise the production packer and compiled reader before release wiring.
        with patch.dict(registry.REGISTRY, dict.fromkeys(EXPECTED, "structure")):
            rows = registry.verify_all(EXPECTED)
        self.assertEqual([r.name for r in rows], list(EXPECTED))
        for row in rows:
            with self.subTest(study=row.name):
                self.assertLess(row.size, 32 * 1024**2)
                self.assertEqual(row.reduced, ())
                self.assertEqual(row.metres_per_unit, 1)
                self.assertLessEqual(row.batches, 12)
                self.assertGreater(row.near, row.far)

    def test_art_and_privacy(self):
        self.assertEqual(sol.STATIONS, {n: v[0] for n, v in EXPECTED.items()})
        sources = []
        for name, (stem, *_) in EXPECTED.items():
            with self.subTest(study=name):
                spec = library.specification(name)
                self.assertEqual(spec["revision"], "r01")
                self.assertEqual(spec["reference"], stem + ".OCF")
                self.assertEqual(spec["ocf_units_per_m"], sol.SCALE)
                folder = library.location(spec, library.BUNDLED)
                sources.append(folder / "source.blend")
                with Image.open(folder / "review.png", formats=["PNG"]) as image:
                    image.load()
                    self.assertEqual(image.size, (3840, 2160))
                    self.assertEqual(image.mode, "RGB")
                    self.assertFalse(image.info)
                paths = [
                    folder / f
                    for f in ("source.blend", "near.glb", "far.glb", "review.png")
                ]
                for path in paths + [library.ROOT / "art" / (name + ".json")]:
                    self.assertEqual(
                        list(
                            scrub.findings(
                                path.relative_to(library.ROOT), scrub.contents(path)
                            )
                        ),
                        [],
                        path.name,
                    )
        self.assertEqual(scrub.blender(sources), [[] for _ in sources])

    def local_retail(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        return probe.retail()

    def test_sol_descriptors(self):
        with self.local_retail() as entries:
            for name, (stem, descriptor, *_) in EXPECTED.items():
                main = dict(probe.config(entries[descriptor])["MAIN"])
                self.assertEqual(main["OBJECT_NAME"][0].lower(), name)
                self.assertEqual(main["OCF_FILE"][0].upper(), stem + ".OCF")
                sectors = {
                    n
                    for n, e in entries.items()
                    if n.startswith("EARTH")
                    and n.endswith(".SPX")
                    and name.upper() in sector(e)[0]
                }
                self.assertEqual(
                    sectors,
                    {"EARTH01.SPX", "EARTH04.SPX"}
                    if stem == "GANYMEDE"
                    else {"EARTH02.SPX"},
                )
            images = probe.config(entries["EARTH08.BDF"])["IMAGES"]
            self.assertIn(
                "VENUS.PAK", {args[0].upper() for key, args in images if key == "IMAGE"}
            )
            self.assertEqual(
                sector(entries["EARTH08.SPX"])[0],
                {"HYPER_GATE", "ROID_MED_GREEN", "ROID_MED_GREEN2"},
            )

    def test_exported_views_and_docks(self):
        with self.local_retail() as entries:
            for name, (stem, _, count, dock) in EXPECTED.items():
                spec = library.specification(name)
                parts = probe.assemble(entries, stem + ".OCF")
                self.assertEqual(len(parts), count)
                self.assertEqual(len(list(sol.measure(parts))), count)
                origins = [p["origin"] for p in parts.values() if p["key"] == dock]
                self.assertEqual(len(origins), 1)
                x, y, z = spec["anchors"]["dock.main"]
                np.testing.assert_allclose(
                    np.array([x, z, -y]) * sol.SCALE, origins[0], atol=1e-4
                )
                ref = probe.triangles(parts)
                folder = library.location(spec, library.BUNDLED)
                for level in ("near", "far"):
                    with self.subTest(study=name, level=level):
                        candidate = (
                            probe.glb_triangles(folder / (level + ".glb")) * sol.SCALE
                        )
                        scores = probe.scores(ref, candidate, width=2048)
                        self.assertEqual(set(scores), {"hero", "front", "side", "top"})
                        self.assertGreaterEqual(min(scores.values()), 0.90, scores)
