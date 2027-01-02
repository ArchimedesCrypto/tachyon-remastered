"""Check the shipped pane swatches and both distance levels independently of Blender."""

import unittest

import numpy as np

from tests.test_pad_corners_specialty import bitmap
from tools.probe import accessor, unpack_glb
from tools.studio import library


# Number of Glass vertices on the lit swatch in near and far. The medical
# kit's far mesh has only communications equipment. Mystery includes a wreck.
PANES = {
    "sol_starbase": (48, 48),
    "bora_station": (60, 60),
    "galspan_station": (56, 56),
    "frontier_starbase": (5784, 24),
    "mystery_starbase": (8364, 296),
    "colony_station": (3380, 740),
    "medical_facility": (4064, 0),
    "cassitor_station": (376, 136),
    "atlantic_casino": (4334, 660),
    "ganymede_station": (3146, 432),
    "baron_hajod_station": (6714, 800),
    "halley_research": (2112, 308),
}


def exports(studies):
    for name in studies:
        folder = library.location(library.specification(name), library.BUNDLED)
        for level in ("near", "far"):
            doc, blob = unpack_glb((folder / f"{level}.glb").read_bytes())
            glass = next(m for m in doc["materials"] if m["name"] == "Glass")
            yield name, level, doc, blob, glass


def linear(code):
    srgb = np.array(list(bytes.fromhex(code))) / 255
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


class StationGlass(unittest.TestCase):
    def test_habitat_panes(self):
        for name, level, doc, blob, glass in exports(PANES):
            with self.subTest(name=name, level=level):
                code, metal, rough, alpha = "80acda", 0.04, 0.22, 0.92
                light = (0.028, 0.050, 0.109)
                if name == "sol_starbase":
                    code, metal, rough, alpha = "bcc4c0", 0.03, 0.24, 0.90
                    light = (0.025, 0.028, 0.030)
                elif name == "halley_research":
                    light = (0.017, 0.035, 0.074)
                pbr = glass["pbrMetallicRoughness"]
                self.assertEqual(glass["alphaMode"], "BLEND")
                np.testing.assert_allclose(
                    pbr["baseColorFactor"], [*linear(code), alpha]
                )
                self.assertNotIn(
                    "KHR_materials_emissive_strength", glass.get("extensions", {})
                )
                np.testing.assert_allclose(glass["emissiveFactor"], light)
                mr = pbr.get("metallicRoughnessTexture")
                if mr:
                    g, b = bitmap(doc, blob, mr)[0, 0, 1:] / 255
                    np.testing.assert_allclose([b, g], [metal, rough], atol=0.5 / 255)
                else:
                    self.assertAlmostEqual(pbr["metallicFactor"], metal)
                    self.assertAlmostEqual(pbr["roughnessFactor"], rough)

                mesh = next(m for m in doc["meshes"] if m["name"] == level + ".Glass")
                (prim,) = mesh["primitives"]
                coords = prim["attributes"]["TEXCOORD_0"]
                u = np.array(accessor(doc, blob, coords, "VEC2"))[:, 0]
                count = PANES[name][level == "far"]
                for slot in (pbr.get("baseColorTexture"), glass.get("emissiveTexture")):
                    if slot is None:
                        self.assertEqual(len(u), count)
                        continue
                    mask = bitmap(doc, blob, slot)[0]
                    samples = mask[(u * len(mask)).astype(int)]
                    lit = np.all(samples == 255, axis=1)
                    self.assertEqual(lit.sum(), count)
                    if name == "mystery_starbase":
                        self.assertFalse(samples[~lit].any())
                    indices = np.array(accessor(doc, blob, prim["indices"], "SCALAR"))
                    self.assertFalse(
                        np.ptp(lit[indices].astype(int).reshape(-1, 3), axis=1).any()
                    )

    def test_untouched_glass(self):
        exceptions = {
            "alpha_starbase": ("8a7a58", 0.16, (0, 0, 0)),
            "orbital_shipyard": ("184154", 0.88, (0, 0, 0)),
            "singularity_array": ("184154", 0.88, (0, 0, 0)),
            **dict.fromkeys(
                (
                    "liberty_starbase",
                    "hellas_starbase",
                    "mira_vista_shipyard",
                    "redship_casino",
                    "mad_pirate_station",
                    "starbase_tower",
                ),
                ("101923", 0.95, (0.004, 0.008, 0.012)),
            ),
        }
        for name, level, _, _, glass in exports(exceptions):
            with self.subTest(name=name, level=level):
                code, alpha, light = exceptions[name]
                pbr = glass["pbrMetallicRoughness"]
                np.testing.assert_allclose(
                    pbr["baseColorFactor"], [*linear(code), alpha]
                )
                np.testing.assert_allclose(glass.get("emissiveFactor", [0] * 3), light)

    def test_no_white_mr_maps(self):
        for name, level, doc, blob, _ in exports(PANES):
            for mat in doc["materials"]:
                slot = mat["pbrMetallicRoughness"].get("metallicRoughnessTexture")
                if slot:
                    with self.subTest(name=name, level=level, material=mat["name"]):
                        channels = bitmap(doc, blob, slot)[:, :, 1:]
                        self.assertTrue(np.all(np.ptp(channels, axis=(0, 1)) > 0))
