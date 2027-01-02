"""Offline ray and texture checks against Study 54-B's measured pad frames."""

from io import BytesIO
import unittest

import numpy as np
from PIL import Image

from tools.probe import accessor, unpack_glb
from tools.studio import library
from tools.studio.ocf_probe import rotation


# GLB-to-assembly scale, followed by GLB origin of each PAK, OCF angles
# and bay flag. Derived from the survey, independent of the CAD recipes.
FRAMES = {
    "cassitor_station": (
        (160.000001, 159.775281, 156.350836),
        [
            ((-3.80984376, -9.4131757, -10.540788), (45, 0, 0), False),
            ((3.30386629, -9.41347061, -10.54096895), (315, 0, 0), False),
            ((3.29541625, -9.41420217, 10.5406905), (45, 0, 0), False),
            ((-3.81843824, -9.41390716, 10.54054226), (315, 0, 0), False),
        ],
    ),
    "medical_facility": (
        (158.442455, 158.292322, 161.409195),
        [
            ((0.0311009, -0.00636695, -0.01864592), (0, 0, 0), False),
            ((0.0313534, -0.00655818, -0.01864592), (0, 0, 180), False),
            ((-6.36639634, -0.00695321, -0.0188088), (270, 180, 0), False),
        ],
    ),
    "halley_research": (
        (159.564593, 160.004367, 159.66185),
        [
            ((-0.03992092, 0.01061252, 0.03725648), (0, 0, 0), False),
            ((-0.03967018, 0.01042331, 0.03725648), (0, 0, 180), False),
        ],
    ),
    "mad_pirate_station": (
        (158.752096, 159.948832, 160.025474),
        [
            ((0.32222557, 3.99750998, 10.01506106), (0, 0, 270), False),
            ((0.01636907, -0.53931064, 10.8037899), (0, 0, 180), False),
            ((-0.31919367, -5.32105269, 13.0674294), (0, 0, 180), False),
            ((0.32204823, -3.99755877, 10.01497725), (0, 0, 270), False),
            ((0.3218951, -4.09556014, -9.39321732), (0, 0, 90), False),
            ((0.32166356, 4.09525032, -9.39342561), (0, 0, 90), False),
            ((0.01639175, -0.52452673, -8.35384788), (0, 0, 180), False),
        ],
    ),
    "redship_casino": (
        (159.386122, 160.000003, 160.014682),
        [
            ((-0.7383222, -0.84360575, -3.76891859), (0, 0, 0), False),
            ((11.19791444, -0.8416345, -6.21831454), (0, 0, 0), False),
        ],
    ),
    "baron_hajod_station": (
        (159.372202, 159.904935, 161.113733),
        [
            ((1.47019683, 3.30937252, -6.43198405), (0, 0, 0), False),
            ((4.78988775, 3.09020487, -7.55828182), (180, 0, 0), True),
            ((1.47021328, 3.09028961, 0.14847376), (0, 0, 0), True),
            ((-2.9838119, -7.03210378, -10.24449787), (0, 0, 0), False),
        ],
    ),
    "orbital_shipyard": (
        (159.743504, 159.98746, 159.966291),
        [
            ((-0.01001551, -1.95164301, -3.01410495), (0, 0, 0), False),
        ],
    ),
}


def bitmap(doc, blob, slot):
    image = doc["images"][doc["textures"][slot["index"]]["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    with Image.open(BytesIO(blob[start : start + view["byteLength"]])) as pixels:
        return np.asarray(pixels.convert("RGB"))


def surfaces(doc, blob):
    triangles, coords, materials = [], [], []
    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        attr = primitive["attributes"]
        indices = np.array(accessor(doc, blob, primitive["indices"], "SCALAR")).reshape(
            -1, 3
        )
        triangles.append(
            np.array(accessor(doc, blob, attr["POSITION"], "VEC3"))[indices]
        )
        coords.append(
            np.array(accessor(doc, blob, attr["TEXCOORD_0"], "VEC2"))[indices]
        )
        materials.extend([primitive["material"]] * len(indices))
    return np.concatenate(triangles), np.concatenate(coords), np.array(materials)


def first_hit(triangles, start, end):
    """Nearest two-sided segment hit. Check front winding separately."""
    start = np.asarray(start)
    direction = end - start
    a, b, c = triangles.transpose(1, 0, 2)
    p = np.cross(direction, c - a)
    q = np.cross(start - a, b - a)
    det = np.sum((b - a) * p, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        u = np.sum((start - a) * p, axis=1) / det
        v = (q @ direction) / det
        t = np.sum((c - a) * q, axis=1) / det
        valid = (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)
    if not valid.any():
        raise AssertionError(f"No deck below {start}")
    i = np.argmin(np.where(valid, t, np.inf))
    return i, start + direction * t[i], (1 - u[i] - v[i], u[i], v[i]), det[i]


def elbows(bay):
    # Survey centres and points just inside both arm ends, in PAK units.
    if bay:
        fields = [
            ((-82.145, 82.123), (-172.269, 88.043), 49, 33),
            ((-135.590, 135.567), (-44.660, -39.567), 34, -26),
        ]
    else:
        fields = [
            ((-23.301, 23.213), (-48.077, 47.733), 21, 15),
            ((-48.325, 48.141), (-1.242, 1.233), 14, -12),
        ]
    for xs, zs, dx, dz in fields:
        for x in xs:
            for z in zs:
                yield [
                    (x, z),
                    (x - np.sign(x) * dx, z),
                    (x, z - np.sign(z - np.mean(zs)) * dz),
                ]


class PadCorners(unittest.TestCase):
    def test_halley_lights(self):
        path = library.location(
            library.specification("halley_research"), library.BUNDLED
        )
        for level, budget in (("near", 4.2), ("far", 0.025)):
            doc, blob = unpack_glb((path / (level + ".glb")).read_bytes())
            triangles, _, materials = surfaces(doc, blob)
            lamp_area = 0
            for i, mat in enumerate(doc["materials"]):
                name = mat["name"]
                if name not in ("Drive", "Signal", "Ceramic"):
                    continue
                with self.subTest(level=level, material=name):
                    # Ceramic has sparse windows. Only the two lamp maps cover
                    # entire faces, so count their surface area in square metres.
                    if name != "Ceramic":
                        a, b, c = triangles[materials == i].transpose(1, 0, 2)
                        lamp_area += (
                            np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2
                        )
                    rgb = bitmap(doc, blob, mat["emissiveTexture"]) / 255
                    linear = np.where(
                        rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4
                    )
                    ext = mat.get("extensions", {}).get(
                        "KHR_materials_emissive_strength", {}
                    )
                    light = (
                        linear * mat["emissiveFactor"] * ext.get("emissiveStrength", 1)
                    )
                    peak = (light @ [0.2126, 0.7152, 0.0722]).max()
                    self.assertGreater(peak, 0)
                    self.assertLess(peak, 0.35 if name == "Ceramic" else 0.1)
            self.assertLess(lamp_area, budget, level)

    def test_guidance(self):
        for level in ("near", "far"):
            green = approaches = 0
            for name, (scale, frames) in FRAMES.items():
                path = library.location(library.specification(name), library.BUNDLED)
                doc, blob = unpack_glb((path / (level + ".glb")).read_bytes())
                triangles, uv, materials = surfaces(doc, blob)
                ink = next(
                    i for i, m in enumerate(doc["materials"]) if m["name"] == "Ink"
                )
                mat = doc["materials"][ink]
                self.assertEqual(mat.get("alphaMode", "OPAQUE"), "OPAQUE")
                emission = bitmap(doc, blob, mat["emissiveTexture"])
                mr = bitmap(
                    doc, blob, mat["pbrMetallicRoughness"]["metallicRoughnessTexture"]
                )
                amber = name == "orbital_shipyard"
                for origin, angles, bay in frames:
                    local = (triangles - origin) * scale @ rotation(angles)
                    # Retain every triangle intersecting the entire approach volume.
                    keep = (
                        (local.max(axis=1) >= [-155, 15, -190])
                        & (local.min(axis=1) <= [155, 76, 291])
                    ).all(axis=1)
                    ids = np.flatnonzero(keep)
                    tiles = local[keep]
                    for samples in elbows(bay):
                        with self.subTest(
                            name=name, level=level, origin=origin, bend=samples[0]
                        ):
                            for x, z in samples:
                                y = 35.318 if bay else 31.867
                                i, hit, weights, det = first_hit(
                                    tiles, [x, y + 16, z], [x, y - 16, z]
                                )
                                self.assertGreater(det, 0)
                                self.assertEqual(materials[ids[i]], ink)
                                u, v = weights @ uv[ids[i]] % 1
                                g, b = mr[int(v * len(mr)), int(u * mr.shape[1]), 1:]
                                self.assertAlmostEqual(g / 255, 0.7, delta=0.01)
                                self.assertEqual(b, 0)
                                rgb = emission[
                                    int(v * len(emission)), int(u * emission.shape[1])
                                ]
                                light = ((rgb / 255 + 0.055) / 1.055) ** 2.4 * mat[
                                    "emissiveFactor"
                                ]
                                expected = (
                                    (0.95, 0.46, 0.008)
                                    if amber
                                    else (0.018, 0.95, 0.012)
                                )
                                np.testing.assert_allclose(light, expected, atol=0.02)
                                if bay:
                                    self.assertAlmostEqual(hit[1], y, delta=0.02)
                                    eye = np.array([0, 75, 290])
                                    _, seen, _, _ = first_hit(
                                        tiles, eye, hit + (hit - eye) * 0.01
                                    )
                                    np.testing.assert_allclose(seen, hit, atol=0.001)
                            # The inside of the L stays unlit, even where two
                            # mirrored bends join across a chart seam.
                            x, z = samples[1][0], samples[2][1]
                            i, _, weights, _ = first_hit(
                                tiles, [x, y + 16, z], [x, y - 16, z]
                            )
                            self.assertEqual(materials[ids[i]], ink)
                            u, v = weights @ uv[ids[i]] % 1
                            self.assertFalse(
                                emission[
                                    int(v * len(emission)), int(u * emission.shape[1])
                                ].any()
                            )
                            green += not amber
                            approaches += bay
            self.assertEqual((green, approaches), (176, 16))

    def test_painted_metal(self):
        for name in (*FRAMES, "minelayer_vessel", "starbase_tower"):
            path = library.location(library.specification(name), library.BUNDLED)
            for level in ("near", "far"):
                doc, blob = unpack_glb((path / (level + ".glb")).read_bytes())
                for mat in doc["materials"]:
                    with self.subTest(name=name, level=level, material=mat["name"]):
                        slot = mat["pbrMetallicRoughness"].get(
                            "metallicRoughnessTexture"
                        )
                        if mat["name"] in ("Ochre", "Vermilion"):
                            self.assertIsNotNone(slot)
                        if slot:
                            channels = bitmap(doc, blob, slot)[:, :, 1:]
                            self.assertTrue(np.all(np.ptp(channels, axis=(0, 1)) > 0))
