"""Check the shipped Orion paint at both distances, independent of Blender or retail media."""

from importlib.util import find_spec
from io import BytesIO
import unittest

from tools.probe import accessor, unpack_glb
from tools.studio import kite, library


@unittest.skipUnless(find_spec("PIL"), "Embedded maps need Pillow")
class KitePolishTests(unittest.TestCase):
    def test_weathered_enamel_mean(self):
        from PIL import Image, ImageStat

        folder = library.location(library.specification("kite"), library.BUNDLED)
        for level in ("near", "far"):
            with self.subTest(level=level):
                doc, blob = unpack_glb((folder / f"{level}.glb").read_bytes())
                image = next(i for i in doc["images"] if i["name"] == "Lagoon base")
                view = doc["bufferViews"][image["bufferView"]]
                start = view.get("byteOffset", 0)
                with Image.open(BytesIO(blob[start : start + view["byteLength"]])) as paint:
                    stats = ImageStat.Stat(paint.convert("RGB"))
                    self.assertEqual(tuple(map(round, stats.mean)), (38, 74, 87))
                    self.assertGreater(min(stats.stddev), 0)

    def test_outward_crests_on_both_shoulders(self):
        from PIL import Image

        folder = library.location(library.specification("kite"), library.BUNDLED)
        for level in ("near", "far"):
            doc, blob = unpack_glb((folder / f"{level}.glb").read_bytes())
            mesh = next(m for m in doc["meshes"] if m["name"] == f"{level}.Ceramic")
            primitive = mesh["primitives"][0]
            material = doc["materials"][primitive["material"]]
            texture = material["pbrMetallicRoughness"]["baseColorTexture"]["index"]
            image = doc["images"][doc["textures"][texture]["source"]]
            view = doc["bufferViews"][image["bufferView"]]
            start = view["byteOffset"]
            paint = Image.open(BytesIO(blob[start : start + view["byteLength"]])).convert("RGB")
            self.assertEqual(paint.size, (512, 512))
            attributes = primitive["attributes"]
            vertices = accessor(doc, blob, attributes["POSITION"], "VEC3")
            coords = accessor(doc, blob, attributes["TEXCOORD_0"], "VEC2")
            repeat = kite.TILING["Ceramic"]

            def pixel(x, y):
                return paint.getpixel((int(x * repeat % 1 * 512), int(-y * repeat % 1 * 512)))

            for side in (-1, 1):
                with self.subTest(level=level, side=side):
                    x, y = side * kite.HATCH_X, kite.HATCH_Y
                    # Dorsal vertices use Blender XY projected to glTF XZ, with V inverted.
                    lid = [
                        (a, c, u, v)
                        for (a, _, c), (u, v) in zip(vertices, coords)
                        if (a - x) ** 2 + (c + y) ** 2 < 0.26**2
                        and abs(u - a * repeat) < 1e-5
                        and abs(v - (1 + c * repeat)) < 1e-5
                    ]
                    self.assertGreaterEqual(len(lid), 12)
                    # Petrol crown and outward foot on a charcoal surround.
                    for offset in (0, 0.21):
                        r, g, b = pixel(x + side * offset, y + 0.03)
                        self.assertTrue(45 < b < 130)
                        self.assertGreater(b, g)
                        self.assertGreater(g, r)
                    self.assertLess(max(pixel(x - side * 0.21, y + 0.03)), 45)
                    self.assertLess(max(pixel(x, y + 0.24)), 45)
                    for dy in (-0.33, 0.33):
                        self.assertLess(max(pixel(x, y + dy)), 45)
