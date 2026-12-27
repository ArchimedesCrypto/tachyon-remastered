from importlib.util import find_spec
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zlib

from tools.glide import model, registry
from tools.studio import library
from tests.test_renderer import compile_fixture, HERE


def packet(data):
    return model.HEADER.pack(b"SHP1", len(data), zlib.crc32(data)) + data


def mesh(triangles):
    return (
        model.COUNT.pack(1)
        + model.BATCH.pack(3, 3 * triangles, 1, 0, 0, 0, 1, 1, 1, 1, 0.5, 0.5, 0, 0, 0)
        + b"".join(model.VERTEX.pack(x, y, 0, 0, 0, 1, x, y) for x, y in [(0, 0), (0, 1), (1, 1)])
        + struct.pack("<3I", 0, 1, 2) * triangles
    )


class ShapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.root = Path(folder.name)
        cls.exe = cls.root / ("shape.exe" if os.name == "nt" else "shape")
        compile_fixture(HERE / "renderer" / "shape.cpp", cls.exe)

    def load(self, data, accepted):
        path = self.root / "shape.pack"
        path.write_bytes(data)
        run = subprocess.run(
            [str(self.exe), str(path)], stdout=subprocess.PIPE, cwd=self.root, timeout=15
        )
        self.assertEqual(run.returncode, 0 if accepted else 1)
        return run.stdout.decode().strip()

    def test_checksums_and_limits_are_checked_before_upload(self):
        small = model.META.pack(1, 180) + model.IMAGE.pack(1, 1) + bytes(4)
        body = small + mesh(2) + mesh(1)
        valid = packet(body)
        self.assertEqual(self.load(valid, True), "1 180 2 1")
        for item in (
            b"SHP1",
            valid[:-1],
            valid + b"suffix",
            valid[:-1] + b"X",
            packet(body[:-1]),
            packet(body + b"x"),
            packet(small + mesh(1) * 2),
        ):
            self.load(item, False)
        # Keep CRC and total length correct while changing fields or buffer indices.
        surface = len(small) + 4
        vertex = surface + model.BATCH.size
        indices = vertex + 3 * model.VERTEX.size
        for offset, fmt, value in [
            (0, "I", 17),
            (4, "I", 0),
            (8, "I", 0xFFFFFFFF),
            (12, "I", 0),
            (len(small), "I", 33),
            (surface, "I", 0xFFFFFFFF),
            (surface + 4, "I", 5),
            (surface + 8, "I", 2),
            (surface + 20, "I", 1),
            (surface + 24, "f", float("nan")),
            (surface + 40, "f", 1.01),
            (vertex, "f", float("inf")),
            (vertex + 20, "f", 0.1),
            (vertex + 28, "f", 1e12),
            (indices, "I", 3),
            (indices, "I", 1),
        ]:
            with self.subTest(offset=offset, value=value):
                changed = bytearray(body)
                struct.pack_into("<" + fmt, changed, offset, value)
                self.load(packet(changed), False)

    @unittest.skipUnless(find_spec("PIL"), "Embedded studio maps need Pillow")
    def test_studies_survive_the_32_bit_transport(self):
        with patch.object(library, "CACHE", self.root / "unselected"):
            for key, maps in (("kite", 6), ("relay", 6), ("sable", 7)):
                spec = library.specification(key)
                token, folder, stats = library.selection(spec)
                self.assertEqual(token, "bundled")
                data = model.encode(spec, folder, stats)
                # Full-scale navigation studies exceed the reader's [-32, 32] position range.
                data, unit = registry._fit_positions(data, stats)
                self.assertEqual(unit, 2 if key == "relay" else 1)
                numbers = (
                    maps,
                    spec["levels"][0]["min_height_px"],
                    stats["near"]["triangles"],
                    stats["far"]["triangles"],
                )
                self.assertEqual(self.load(data, True), " ".join(map(str, numbers)))
                stats["near"]["sha256"] = "0" * 64
                with self.assertRaisesRegex(ValueError, "Changed near"):
                    model.encode(spec, folder, stats)
