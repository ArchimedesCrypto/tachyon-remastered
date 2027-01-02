"""Offline Study 54-B probes against the delivered meshes and embedded maps."""

from io import BytesIO
import unittest

import numpy as np
from PIL import Image

from tools.probe import accessor, unpack_glb
from tools.studio import library


# Frozen near-derived game units per metre and PAK origins in GLB space.
# Both LODs use this fit. The two bays face opposite directions.
FRAMES = {
    "mira_vista_shipyard": (
        (159.776613, 159.790349, 159.999999),
        [(True, -1, (0.00350760, -1.87481219, -2.63093629))],
    ),
    "ganymede_station": (
        (160.147635, 159.896252, 160.226216),
        [
            (True, -1, (0.001703117, -8.75673625, -7.46092031)),
            (True, 1, (0.001434810, -8.75675009, 0.28859934)),
            (False, 1, (-4.66293709, -7.88422384, -8.30182059)),
        ],
    ),
    "atlantic_casino": (
        (159.681697, 159.920052, 160.210916),
        [
            (True, -1, (0.001703110, -10.8361929, -7.46182747)),
            (True, 1, (0.001434020, -10.8362067, 0.28843226)),
            (False, 1, (-5.82535579, -9.79470467, -9.14713324)),
        ],
    ),
}


def targets(bay):
    # Independent measured overlap centers, with a sample one unit inside
    # each free end. B's longitudinal arms extend away from the T junction.
    if bay:
        height = 35.31818
        rows = [
            ((-82.145, 82.123), (-172.269, 88.043), 31.06, (-137.75, 53.52)),
            ((-135.590, 135.567), (-44.660, -39.567), 99.58, (-72.60, -11.62)),
        ]
    else:
        height = 31.867462
        rows = [
            ((-23.301, 23.213), (-48.077, 47.733), 1, (-31.75, 31.53)),
            ((-48.325, 48.141), (-1.242, 1.233), 32.6, (-14.35, 14.24)),
        ]
    for xs, zs, end_x, ends in rows:
        for x in xs:
            for z, end_z in zip(zs, ends):
                yield (
                    (x, height, z),
                    (np.copysign(end_x, x), height, z),
                    (x, height, end_z),
                )


def exported(path):
    doc, blob = unpack_glb(path.read_bytes())
    positions, coords, materials = [], [], []
    for mesh in doc["meshes"]:
        (p,) = mesh["primitives"]
        indices = np.array(list(accessor(doc, blob, p["indices"], "SCALAR"))).reshape(
            -1, 3
        )
        for key, kind, dest in (
            ("POSITION", "VEC3", positions),
            ("TEXCOORD_0", "VEC2", coords),
        ):
            data = accessor(doc, blob, p["attributes"][key], kind)
            dest.append(np.array(list(data))[indices])
        materials.append(np.full(len(indices), p["material"]))

    def texture(slot):
        image = doc["images"][doc["textures"][slot["index"]]["source"]]
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        with Image.open(BytesIO(blob[start : start + view["byteLength"]])) as im:
            return np.array(im.convert("RGB")) / 255

    maps = {}
    for index, mat in enumerate(doc["materials"]):
        if mat["name"] == "Ink":
            pbr = mat["pbrMetallicRoughness"]
            maps[index] = (
                texture(mat["emissiveTexture"]),
                mat["emissiveFactor"],
                texture(pbr["metallicRoughnessTexture"]),
            )
    return (
        np.concatenate(positions),
        np.concatenate(coords),
        np.concatenate(materials),
        maps,
    )


def first_hit(tris, eye, point):
    """Two-sided Möller–Trumbore intersection and barycentric weights."""
    a, b, c = tris.transpose(1, 0, 2)
    d = np.subtract(point, eye)
    e, f = b - a, c - a
    p = np.cross(d, f)
    q = np.cross(eye - a, e)

    def dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    det = dot(e, p)
    det[abs(det) < 1e-9] = np.nan
    u, v, t = dot(eye - a, p) / det, (q @ d) / det, dot(f, q) / det
    hits = np.flatnonzero((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0))
    if not len(hits):
        raise AssertionError("No deck at measured point")
    i = hits[np.argmin(t[hits])]
    if np.count_nonzero(abs(t[hits] - t[i]) < 1e-7) > 1:
        raise AssertionError("Coincident surfaces at measured point")
    return i, np.array([1 - u[i] - v[i], u[i], v[i]])


class SolPadCorners(unittest.TestCase):
    def check_paint(self, tris, ids, uv, materials, maps, point, lit):
        for eye in ((0, 75, 290), np.add(point, [0, 16, 0])):
            i, weights = first_hit(tris, eye, point)
            np.testing.assert_allclose(weights @ tris[i], point, atol=0.005)
            a, b, c = tris[i]
            self.assertGreater(np.cross(b - a, c - a)[1], 0)
            j = ids[i]
            self.assertIn(materials[j], maps)
            light, factor, finish = maps[materials[j]]
            st = weights @ uv[j]

            def sample(image):
                x, y = (st * image.shape[1::-1]).astype(int)
                return image[y, x]

            rgb = sample(light)
            linear = np.where(
                rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4
            )
            expected = (0.018, 0.95, 0.012) if lit else (0, 0, 0)
            np.testing.assert_allclose(linear * factor, expected, atol=0.015)
            np.testing.assert_allclose(sample(finish)[1:], (0.7, 0), atol=0.005)

    def test_visible_emissive_strokes(self):
        for level in ("near", "far"):
            elbows = bays = 0
            for name, (scale, frames) in FRAMES.items():
                folder = library.location(library.specification(name), library.BUNDLED)
                xyz, uv, materials, maps = exported(folder / (level + ".glb"))
                for bay, sign, origin in frames:
                    local = (xyz - origin) * scale * [sign, 1, sign]
                    # Broad phase encloses all rays and both stroke sets.
                    keep = (
                        (local.min(1) <= [150, 76, 291])
                        & (local.max(1) >= [-150, 30, -180])
                    ).all(1)
                    tris = local[keep]
                    ids = np.flatnonzero(keep)
                    for center, arm_x, arm_z in targets(bay):
                        elbows += 1
                        bays += int(bay)
                        # Reject filled rectangles as well as missing arms.
                        inside = np.mean([arm_x, arm_z], axis=0)
                        for point, lit in (
                            (center, True),
                            (arm_x, True),
                            (arm_z, True),
                            (inside, False),
                        ):
                            with self.subTest(
                                name=name, level=level, sign=sign, point=point
                            ):
                                self.check_paint(
                                    tris, ids, uv, materials, maps, point, lit
                                )
            self.assertEqual((elbows, bays), (56, 40))
