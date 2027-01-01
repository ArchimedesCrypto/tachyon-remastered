"""Sol paint and static hull clearance, including the exported glTF buffers."""

from io import BytesIO
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tools.glide import registry
from tools.probe import accessor, unpack_glb
from tools.studio import (
    library,
    mineral_mining_vessel_v2 as mineral,
    ocf_bora_fleet as bora,
    ocf_civilian_capitals as civilian,
    ocf_galspan_fleet as galspan,
    ocf_industrial_stations as industrial,
    ocf_patrol_shuttles as patrol,
    ocf_probe as probe,
)


def pixels(doc, blob, texture):
    image = doc["images"][doc["textures"][texture["index"]]["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    offset = view.get("byteOffset", 0)
    with Image.open(BytesIO(blob[offset : offset + view["byteLength"]])) as im:
        return np.asarray(im.convert("RGB"))


class SolPaint(unittest.TestCase):
    def test_packed_maps(self):
        expected = {
            "Ceramic": ((174, 179, 184), 0.62, 0.12),
            "Titanium": ((120, 127, 135), 0.52, 0.55),
            "Brass": ((181, 137, 49), 0.49, 0.68),
            "Deck": ((56, 68, 76), 0.66, 0.24),
            "Lagoon": ((54, 67, 130), 0.26, 0.40),
        }
        for level in ("near", "far"):
            doc, blob = unpack_glb(
                (bora.folder("sol_starbase") / (level + ".glb")).read_bytes()
            )
            materials = {m["name"]: m["pbrMetallicRoughness"] for m in doc["materials"]}
            self.assertEqual(
                {k for k, v in materials.items() if "metallicRoughnessTexture" in v},
                set(expected),
            )
            for role, (color, rough, metal) in expected.items():
                with self.subTest(level=level, role=role):
                    pbr = materials[role]
                    paint = pixels(doc, blob, pbr["baseColorTexture"])
                    median = np.median(paint, axis=(0, 1))
                    np.testing.assert_allclose(median, color, atol=2)
                    if role == "Deck":
                        self.assertGreaterEqual(median[2] - median[0], 16)
                        np.testing.assert_array_equal(paint[-8, 8], (32, 46, 59))
                    if role == "Titanium":
                        np.testing.assert_array_equal(paint[-8, 8], (132, 128, 128))
                    mr = pixels(doc, blob, pbr["metallicRoughnessTexture"])[:, :, 1:]
                    self.assertTrue((np.ptp(mr, axis=(0, 1)) > 10).all())
                    factors = [
                        pbr.get(name + "Factor", 1)
                        for name in ("roughness", "metallic")
                    ]
                    np.testing.assert_allclose(
                        np.median(mr, axis=(0, 1)) * factors / 255,
                        (rough, metal),
                        atol=0.01,
                    )
            ink = materials["Ink"]
            np.testing.assert_allclose(
                [ink["metallicFactor"], ink["roughnessFactor"]], (0.42, 0.58)
            )
            for role, color in (("Ink", (12, 20, 28)), ("Drive", (248, 248, 248))):
                linear = np.array(materials[role]["baseColorFactor"][:3])
                np.testing.assert_allclose(
                    255 * (1.055 * linear ** (1 / 2.4) - 0.055), color, atol=1
                )


def collision_limits(entry):
    """Use the referenced collision vertices, which are already in game axes."""
    (block,) = entry.fields(72, "I")
    _, _, nv, nf, _, vertices, faces, _ = entry.fields(block, "8I")
    xyz = np.frombuffer(entry.read(block + vertices, nv * 12), "<f4").reshape(-1, 3)
    offsets = np.frombuffer(entry.read(block + faces, nf * 72), "<u4").reshape(-1, 18)[
        :, :3
    ]
    points = xyz[offsets // 12].reshape(-1, 3)
    return points.min(0), points.max(0)


def hulls(entries):
    for fleet in (bora, galspan, civilian, patrol):
        for key, (_, source, *_) in fleet.FLEET.items():
            if source.endswith(".OCF"):
                parts = fleet.reference(entries, key)
                yield key, parts, lambda fine: fleet.build(key, parts, fine)
    parts = bora.assembly(entries, "GENMINEL.OCF")
    yield (
        "minelayer_vessel",
        parts,
        lambda fine: industrial.hull("minelayer_vessel", parts, fine, 10),
    )
    yield mineral.NAME, bora.assembly(entries, "GENMINET.OCF"), mineral.assemble


class Hulls(unittest.TestCase):
    def test_socket_filter(self):
        tower = {"pak": "FRIGTWR", "fields": {"TYPE": [0]}}
        self.assertFalse(bora.live(tower))
        tower["fields"]["TYPE"] = [12]
        self.assertTrue(bora.live(tower))
        self.assertFalse(bora.live(dict(tower, pak="NON_TARGET")))

    def test_static_exports(self):
        # Original six r01 limits and reviewed triangle counts after detaching
        # the children. Catch a stale LOD even without a local archive.
        # fmt: off
        expected = {
            "galspan_carrier": ((-373.109955, -198.477402, -658.244202, 385.423462, 67.440865, 662.362976), (52392, 3980)),
            "galspan_cruiser": ((-360.853912, -159.436295, -653.010193, 361.565643, 152.990631, 651.954956), (47504, 3388)),
            "galspan_destroyer": ((-212.601227, -110.369423, -493.390442, 215.060699, 99.751747, 483.403961), (52600, 3432)),
            "ibis": ((-113.043159, -80.82859, -369.394714, 112.174019, 73.045876, 358.499603), (52208, 2588)),
            "galspan_miner": ((-77.133049, -60.54311, -242.999008, 77.235023, 35.262714, 245.8013), (42048, 2188)),
            "bora_carrier": ((-414.739868, -126.530373, -753.192871, 414.122955, 128.790878, 762.104675), (92116, 6040)),
            "bora_cruiser": ((-109.717659, -224.776154, -736.4021, 112.030952, 216.560074, 729.371338), (42856, 2784)),
            "bora_destroyer": ((-240.477097, -110.193962, -477.539948, 243.306702, 97.846939, 475.293213), (57052, 2284)),
            "bora_frigate": ((-213.617905, -83.904976, -308.795929, 211.718735, 111.448967, 312.136108), (49116, 2028)),
            "bora_minelayer": ((-137.942307, -96.309212, -326.296509, 138.296524, 69.652138, 330.050598), (44860, 2060)),
            "haven": ((-69.999001, -80.033012, -292.555267, 69.999001, 75.012123, 290.13089), (35908, 3652)),
            "science_vessel": ((-60.998993, -118.056213, -211.709305, 60.999023, 88.523277, 214.945999), (29440, 2772)),
            "luxury_liner": ((-63.950245, -171.379425, -312.799011, 64.17588, 188.079056, 239.550171), (52372, 3508)),
            "light_freighter": ((-23.61652, -13.218226, -48.091354, 23.811472, 6.572157, 40.285259), (25284, 2972)),
            "heavy_freighter": ((-25.080624, -16.046337, -108.617203, 25.08013, 19.007107, 108.172882), (34328, 3272)),
            "tycho_brahe": ((-61.961006, -71.88871, -232.831223, 61.962669, 70.3899, 225.239258), (51620, 3156)),
            "deliverance": ((-213.617905, -83.904976, -308.795929, 211.718735, 111.448967, 312.136108), (47072, 4380)),
            "star_patrol_capital": ((-172.504913, -121.779709, -667.915588, 177.215668, 125.956955, 671.662354), (110392, 5862)),
            "valiant_fighter": ((-213.618851, -83.90593, -313.851685, 211.719681, 111.449921, 309.826843), (74860, 4144)),
            "armon_patroli": ((-61.961971, -24.625988, -170.826309, 61.965771, 54.035046, 170.826309), (74944, 3612)),
            "minelayer_vessel": ((-4.002635, -6.16234, -22.569805, 4.133508, 6.162344, 23.280142), (3872, 1160)),
            "mineral_mining_vessel": ((-25.229, -23.374001, -92.446503, 25.229, 23.374001, 92.446503), (93936, 7736)),
        }
        # fmt: on
        for key, (limits, counts) in expected.items():
            with self.subTest(key=key):
                spec = library.specification(key)
                _, stats = library.audited(spec, library.BUNDLED)
                self.assertEqual(registry._reductions(key, stats), ())
                for level, count in zip(("near", "far"), counts):
                    info = stats[level]
                    self.assertEqual(info["triangles"], count)
                    np.testing.assert_allclose(
                        np.r_[info["minimum"], info["maximum"]],
                        limits,
                        atol=0.00001,
                        rtol=0,
                    )

    def test_mount_clearance(self):
        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        seen = set()
        instances = 0
        with probe.retail() as entries:
            for key, parts, build in hulls(entries):
                children = [
                    p
                    for p in parts.values()
                    if p["fields"]["TYPE"][0] in (2, 4, 5, 9, 12)
                ]
                self.assertTrue(children and all(map(bora.live, children)))
                seen.update(p["pak"] for p in children)
                instances += len(children)
                for level in ("near", "far"):
                    with self.subTest(key=key, level=level):
                        kit = build(level == "near")
                        groups = {name for name, _, _ in kit.bodies}
                        self.assertFalse(
                            groups & {"Point defence", "Generators", "Field emitters"}
                        )
                        self.assertIn("Mounting sockets", groups)
                        doc, blob = unpack_glb(
                            (bora.folder(key) / (level + ".glb")).read_bytes()
                        )
                        exported = {
                            tuple(xyz)
                            for mesh in doc["meshes"]
                            for p in mesh["primitives"]
                            for xyz in accessor(
                                doc, blob, p["attributes"]["POSITION"], "VEC3"
                            )
                        }
                        # Each collar and aerial is a two-ring solid. Test the
                        # entire convex hull against every child, including neighbours.
                        for (group, _, _), body in kit.bodies.items():
                            if group not in ("Mounting sockets", "Navigation aerials"):
                                continue
                            xyz = np.array(body.points, dtype="f")[:, [0, 2, 1]] * [
                                1,
                                1,
                                -1,
                            ]
                            self.assertTrue(set(map(tuple, xyz)) <= exported, group)
                            if key == "minelayer_vessel":
                                xyz *= 10
                            if key == mineral.NAME:
                                ref = probe.triangles(parts)
                                xyz += (ref.min((0, 1)) + ref.max((0, 1))) / 2
                            solids = xyz.reshape(-1, 2 * len(body.faces[0]), 3)
                            for part in children:
                                low, high = collision_limits(
                                    entries[part["pak"] + ".PAK"]
                                )
                                local = (solids - part["origin"]) @ np.linalg.inv(
                                    part["matrix"]
                                ).T
                                overlap = (local.min(1) < high) & (local.max(1) > low)
                                self.assertFalse(
                                    overlap.all(1).any(), (part["key"], group)
                                )
        self.assertEqual(instances, 416)
        self.assertEqual(seen, set().union(*bora.LIVE_PAKS.values()))
