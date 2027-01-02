"""Decode both shipped LODs independently of the near-only SHP1 image table."""

from io import BytesIO
import unittest

from PIL import Image, ImageStat

from tools.probe import unpack_glb
from tools.studio import library


# Wave 54-C scope excludes the five industrial studies assigned to 54-B2.
EXPECTED = {
    "bora_station": "Brass Ceramic Deck Ochre Pearl Titanium",
    "galspan_station": "Ceramic Deck Lagoon Pearl Titanium",
    "relay": "Titanium",
    "kite": "Titanium",
    "battleaxe": "Brass Ceramic Ochre Titanium",
    "sol_shuttle_exile": "Hull Navy",
    **dict.fromkeys(("archangel", "pegasus", "phoenix", "poseidon"), "Ceramic Lagoon Titanium"),
    **dict.fromkeys(("claymore", "warhammer"), "Brass Ceramic Ochre Titanium Vermilion"),
    **dict.fromkeys(("comms_satellite", "spy_probe", "tns_inquirer"), "Ochre"),
    **{
        f"debris_{kind}_{i}": "Ore Stone" if kind == "rock" else "Brass Titanium"
        for kind, count in (("hull", 3), ("rock", 2), ("shard", 4), ("small", 2))
        for i in range(1, count + 1)
    },
}


class PackedWearTests(unittest.TestCase):
    def test_both_channels_vary(self):
        for name, roles in EXPECTED.items():
            required = set(roles.split())
            folder = library.location(library.specification(name), library.BUNDLED)
            for level in ("near", "far"):
                with self.subTest(study=name, level=level):
                    doc, blob = unpack_glb((folder / f"{level}.glb").read_bytes())
                    found = set()
                    for material in doc["materials"]:
                        role = material["name"]
                        pbr = material["pbrMetallicRoughness"]
                        texture = pbr.get("metallicRoughnessTexture")
                        if texture is None:
                            continue
                        found.add(role)
                        image = doc["images"][doc["textures"][texture["index"]]["source"]]
                        view = doc["bufferViews"][image["bufferView"]]
                        start = view.get("byteOffset", 0)
                        with Image.open(BytesIO(blob[start : start + view["byteLength"]])) as pixels:
                            stats = ImageStat.Stat(pixels)
                        for channel, factor in ((1, "roughnessFactor"), (2, "metallicFactor")):
                            low, high = stats.extrema[channel]
                            scale = pbr.get(factor, 1)
                            self.assertGreater((high - low) * scale, 0, (role, factor))
                        if role in required:
                            rough = stats.mean[1] * pbr.get("roughnessFactor", 1) / 255
                            metal = stats.mean[2] * pbr.get("metallicFactor", 1) / 255
                            self.assertTrue(0.25 < rough < 0.9, (role, rough))
                            if role in {"Titanium", "Brass"}:
                                self.assertTrue(0.4 < metal < 0.85, (role, metal))
                            elif role in {"Deck", "Ore"}:
                                self.assertTrue(0.2 < metal < 0.6, (role, metal))
                            else:
                                self.assertLess(metal, 0.25, (role, metal))
                    self.assertEqual(required - found, set())
