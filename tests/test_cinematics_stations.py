"""Verify the public images offline and the private script clocks when installed."""

from pathlib import Path
import struct
import unittest

import numpy as np
from PIL import Image

from tools.studio import cinematics_stations as film, scrub

CLOCKS = {
    "alpha_leave": ("SBNE01LE", 570, 12, 2),
    "alpha_dock": ("SBNE01DO", 450, 15, 3),
    "bora_leave": ("SBBO01LE", 300, 12, 1),
    "bora_dock": ("SBBO01DO", 321, 6, 2),
    "galspan_leave": ("SBGA01LE", 435, 4, 3),
    "galspan_dock": ("SBGA01DO", 276, 10, 2),
    "frontier_leave": ("SBFR01LE", 528, 11, 8),
    "mystery_leave": ("SBMY01LE", 435, 8, 3),
    "sol_dock": ("SBEA01DO", 468, 34, 4),
}


class PublicStudies(unittest.TestCase):
    def test_plates(self):
        self.assertEqual({path.stem for path in film.PACK.glob("*.png")}, set(CLOCKS))
        for key in CLOCKS:
            path = film.PACK / f"{key}.png"
            with self.subTest(key=key), Image.open(path) as image:
                self.assertEqual(
                    (image.size, image.mode, image.info), ((2880, 2160), "RGB", {})
                )
                image.verify()
                data = path.read_bytes()
                offset = 8
                while offset < len(data):
                    size, name = struct.unpack_from(">I4s", data, offset)
                    self.assertIn(name, (b"IHDR", b"IDAT", b"IEND"))
                    offset += size + 12
                self.assertEqual(offset, len(data))
                self.assertEqual(
                    list(scrub.findings(path.relative_to(film.ROOT), data)), []
                )

    def test_sources(self):
        for path in (Path(__file__).resolve(), Path(film.__file__).resolve()):
            self.assertEqual(
                list(scrub.findings(path.relative_to(film.ROOT), path.read_bytes())), []
            )


class RetailTracks(unittest.TestCase):
    def test_scripts(self):
        try:
            film.probe.locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with film.probe.retail() as entries:
            for key, (name, count, moves, cuts) in CLOCKS.items():
                with self.subTest(key=key):
                    self.assertEqual(film.SHOTS[key][0], name)
                    script, parts, socket, basis = film.decode(entries, key)
                    self.assertEqual(len(film.v.rows(script, "FRAME_")), moves)
                    self.assertEqual(len(film.v.rows(script, "CAMERA_FRAME_")), cuts)
                    self.assertAlmostEqual(
                        film.duration(script) * film.FPS, count, places=4
                    )
                    np.testing.assert_allclose(basis.T @ basis, np.eye(3), atol=1e-6)
                    self.assertTrue(np.isfinite(socket).all())
                    self.assertEqual(
                        sum("DOCK" in p["fields"] for p in parts.values()), 1
                    )
                    cue, delay = dict(script["DIALOG"])["PLAY"]
                    self.assertEqual(delay, 0)
                    self.assertEqual(entries[cue.upper()].read(0, 4), b"RIFF")
                    if key == "bora_dock":
                        self.assertEqual(dict(script["FRAME_04"])["PLAYER_THRUST"], [0])
                    width, lo, hi, front, back = film.BAYS[name[2]]
                    for frame in range(count):
                        pos, angles, _, eye, look, lens = film.pose(
                            key, script, frame / film.FPS
                        )
                        self.assertGreater(np.linalg.norm(eye - look), 0.05)
                        self.assertTrue(np.isfinite([pos, angles, eye, look]).all())
                        self.assertGreater(lens, 0)
                        if key == "bora_dock":
                            # Keep the descending Cutlass in shot across the free camera cut.
                            forward = look - eye
                            right = np.cross([0, 1, 0], forward)
                            right /= np.linalg.norm(right)
                            up = np.cross(forward, right)
                            depth = (pos - eye) @ forward
                            self.assertGreater(depth, 0)
                            self.assertLess(abs((pos - eye) @ up) * lens / depth, 6.75)
                        for point in (pos, eye):
                            x, y, z = point
                            if front < -z < back:
                                self.assertTrue(lo < y < hi, (frame, point))
                                limit = 104 if name[2] == "E" and z < -47 else width
                                self.assertTrue(-width < x < limit, (frame, point))
