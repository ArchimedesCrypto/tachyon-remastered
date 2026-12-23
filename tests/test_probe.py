import json
import struct
import unittest

from tools.probe import fixture_geometry, unpack_glb


def synthetic_plate(edit=lambda doc: None):
    # Test the narrow export contract without depending on Blender or Windows.
    data = (
        struct.pack("<6f", -0.75, -0.5, -0.125, 0.75, 0.5, 0.125)
        + struct.pack("<6f", 1, 0, 0, 0, 0, 1)
        + struct.pack("<HH", 0, 1) * 24
    )
    doc = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(data)}],
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "ProbePlate", "children": [1, 2], "mesh": 0},
            {"name": "Port", "translation": [-0.5, 0.25, 0.125]},
            {"name": "Forward", "translation": [0, 0, 1]},
        ],
        "meshes": [
            {"primitives": [{"material": 0, "indices": 2, "attributes": {"POSITION": 0, "NORMAL": 1}}]}
        ],
        "materials": [
            {
                "name": "ProbeFinish",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [0.2, 0.55, 0.9, 1],
                    "metallicFactor": 0.55,
                    "roughnessFactor": 0.42,
                },
            }
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": offset, "byteLength": size}
            for offset, size in [(0, 24), (24, 24), (48, 96)]
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "type": "VEC3", "count": 2},
            {"bufferView": 1, "componentType": 5126, "type": "VEC3", "count": 2},
            {"bufferView": 2, "componentType": 5123, "type": "SCALAR", "count": 48},
        ],
    }
    edit(doc)
    desc = json.dumps(doc).encode("ascii")
    desc += b" " * (-len(desc) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(desc) + len(data), len(desc), b"JSON")
        + desc
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


class ExportTests(unittest.TestCase):
    def test_fixture_transfer(self):
        points = fixture_geometry(synthetic_plate())
        self.assertEqual(len(points), 48 * 12)
        self.assertEqual(struct.unpack_from("<3f", points), (-0.75, -0.5, -0.125))

    def test_glb_container(self):
        original = synthetic_plate()
        for malformed in (
            original[:-4],
            original.replace(b"BIN\0", b"CODE"),
            original.replace(b"glTF", b"XXXX"),
        ):
            with self.assertRaises(ValueError):
                unpack_glb(malformed)

    def test_rejects_changed_marker_or_material(self):
        for edit in (
            lambda d: d["nodes"][2].update(translation=[0, 0, -1]),
            lambda d: d["nodes"][0].update(scale=[2, 2, 2]),
            lambda d: d["materials"][0]["pbrMetallicRoughness"].update(roughnessFactor=0.1),
        ):
            with self.assertRaises(ValueError):
                fixture_geometry(synthetic_plate(edit))

    def test_embedded_geometry_only(self):
        for edit in (
            lambda d: d["buffers"][0].update(uri="ignored"),
            lambda d: d["bufferViews"][2].update(byteLength=95),
            lambda d: d["accessors"][1].update(count=300),
            lambda d: d["bufferViews"][0].update(byteOffset=-1),
        ):
            with self.assertRaises(ValueError):
                fixture_geometry(synthetic_plate(edit))

    def test_rejects_bad_index(self):
        with self.assertRaisesRegex(ValueError, "Index"):
            fixture_geometry(synthetic_plate()[:-2] + b"\xff\xff")

    def test_nonfinite_positions_and_invalid_normals(self):
        data = synthetic_plate()
        _, binary = unpack_glb(data)
        for offset, value, message in ((0, float("nan"), "vertex"), (24, 0.0, "normal")):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, message):
                damaged = bytearray(data)
                struct.pack_into("<f", damaged, len(data) - len(binary) + offset, value)
                fixture_geometry(damaged)
