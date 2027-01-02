"""Check the visible surface in each shipped GLB against Study 54-B measurements."""

from io import BytesIO
from pathlib import Path
import unittest

import numpy as np
from PIL import Image

from tools.probe import accessor, unpack_glb

STUDIES = Path(__file__).resolve().parents[1] / "assets/studies"

# Independent A1 X/Z anchors from pad_corners.csv, yaw, replacement deck Y
# (excluding the old raised Signal proxies). Other elbows are offsets from A1.
ALPHA = [
    (-8.54147366, 8.58500420, 90, 2.2002),
    (-8.54147366, 4.38211418, 90, 2.2002),
    (-4.93600599, -12.70893179, 90, 2.1624),
    (-2.72318568, -16.37709745, 0, 2.1624),
    (-2.44329529, -9.32085759, 180, 2.1624),
    (2.45001332, -16.37729750, 0, 2.1618),
    (2.72990371, -9.32105764, 180, 2.1618),
    (4.93842352, -12.98927185, 270, 2.1624),
    (-23.02974204, -1.73695215, 225, 0.1164),
    (-25.97051675, 9.77204032, 180, 0.1158),
    (-20.34089464, -0.06128723, 225, -1.2048),
    (-24.11332700, 14.24227421, 180, -1.2048),
    (22.53078163, 1.47472431, 270, 1.7838),
    (14.28099771, -3.37129487, 180, 1.7838),
    (16.40177355, -7.72936557, 0, 1.7838),
    (20.88312514, -3.37129487, 180, 1.7838),
    (23.00390099, -7.72936557, 0, 1.7838),
    (27.77136206, -5.69031859, 270, 1.7838),
]
MYSTERY = [
    (-6.86595875, 10.27490074, 135, -0.99780214),
    (7.10189330, 10.06865661, 225, -0.99780214),
    (-12.43967372, 10.20561145, 117, 0.28215691),
]
ELBOWS = np.array([
    (-23.301450, 47.732535), (23.212888, -48.077406),
    (-23.301432, -48.077406), (23.212870, 47.732535),
    (-48.324854, 1.232907), (48.141222, -1.241815),
    (-48.324854, -1.241815), (48.141222, 1.232907),
])


def exported(path):
    doc, blob = unpack_glb(path.read_bytes())
    triangles, charts, materials = [], [], []
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            indices = np.array(accessor(doc, blob, prim["indices"], "SCALAR")).reshape(-1, 3)
            attr = prim["attributes"]
            triangles.append(np.array(accessor(doc, blob, attr["POSITION"], "VEC3"))[indices])
            charts.append(np.array(accessor(doc, blob, attr["TEXCOORD_0"], "VEC2"))[indices])
            materials.extend([prim["material"]] * len(indices))
    textures = {}
    for mat in doc["materials"]:
        if mat["name"] in ("Pad", "Cyan Pad"):
            image = doc["textures"][mat["emissiveTexture"]["index"]]["source"]
            view = doc["bufferViews"][doc["images"][image]["bufferView"]]
            start = view.get("byteOffset", 0)
            with Image.open(BytesIO(blob[start:start + view["byteLength"]])) as pixels:
                textures[mat["name"]] = np.asarray(pixels.convert("RGB")) / 255
    return (np.concatenate(triangles), np.concatenate(charts),
            np.array(materials), doc["materials"], textures)


class PadCorners(unittest.TestCase):
    def check_level(self, path, pads, scale):
        tri, uv, ids, materials, textures = exported(path)
        low, high = tri.min(1), tri.max(1)
        counts = [0, 0]
        for x, z, yaw, height in pads:
            cyan = pads is MYSTERY and x < -12
            name = "Cyan Pad" if cyan else "Pad"
            angle = np.deg2rad(yaw)
            c, s = np.cos(angle), np.sin(angle)
            transform = np.array([[c, -s], [s, c]]) / scale
            center = [x, z] - ELBOWS[0] @ transform
            # Keep all finishes within the study's +/-16 unit ray band.
            origin = np.array([center[0], height, center[1]])
            radius = np.array([0.5, 0.1, 0.5])
            nearby = np.where(((high >= origin - radius) & (low <= origin + radius)).all(1))[0]
            a, b, d = tri[nearby, :, ::2].transpose(1, 0, 2)
            matrix = np.stack((b - a, d - a), axis=2)
            valid = abs(np.linalg.det(matrix)) > 1e-12
            inverse = np.linalg.inv(matrix[valid])
            faces = nearby[valid]
            for i, elbow in enumerate(ELBOWS):
                # Sample both arms well beyond their overlap and the unlit
                # inside corner, so solid rectangles cannot pass.
                u, v = -np.sign(elbow)
                if i >= 4:
                    v = -v
                for offset in [(0, 0), (13 * u, 0), (0, 12 * v), (10 * u, 10 * v)]:
                    point = center + (elbow + offset) @ transform
                    w = np.einsum("nij,nj->ni", inverse, point - a[valid])
                    weights = np.column_stack((1 - w.sum(1), w))
                    hits = (weights >= -1e-8).all(1)
                    indices = faces[hits]
                    y = (weights[hits] * tri[indices, :, 1]).sum(1)
                    self.assertTrue(len(y), (path, x, i))
                    self.assertAlmostEqual(y.max(), height, places=5)
                    self.assertEqual(np.count_nonzero(abs(y - height) < 1e-5), 1)
                    face = indices[y.argmax()]
                    mat = materials[ids[face]]
                    self.assertEqual(mat["name"], name)
                    self.assertEqual(mat.get("alphaMode", "OPAQUE"), "OPAQUE")
                    pbr = mat["pbrMetallicRoughness"]
                    self.assertEqual(pbr["metallicFactor"], 0)
                    self.assertAlmostEqual(pbr["roughnessFactor"], 0.7)
                    tex = textures[name]
                    coord = weights[hits][y.argmax()] @ uv[face]
                    rgb = tex[tuple((coord[::-1] * tex.shape[:2]).astype(int))]
                    linear = np.where(rgb < 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
                    strength = mat.get("extensions", {}).get("KHR_materials_emissive_strength", {})
                    light = linear * mat["emissiveFactor"] * strength.get("emissiveStrength", 1)
                    if all(offset):
                        self.assertLess(max(light), 0.01)
                    else:
                        expected = (0.01, 0.76, 0.95) if cyan else (0.018, 0.95, 0.012)
                        np.testing.assert_allclose(light, expected, atol=0.01)
                counts[int(cyan)] += 1
        return counts

    def test_both_lods(self):
        for name, pads, scale, expected in (
            ("alpha_starbase", ALPHA, [166.610195, 166.548892], [144, 0]),
            ("mystery_starbase", MYSTERY, [159.983541, 160], [16, 8]),
        ):
            for level in ("near", "far"):
                with self.subTest(study=name, level=level):
                    path = STUDIES / name / "r01" / (level + ".glb")
                    self.assertEqual(self.check_level(path, pads, scale), expected)
