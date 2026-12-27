"""Scene clock and export regression checks. Retail reads are local and optional."""

from itertools import product
from pathlib import Path
import struct
import unittest

import numpy as np
from PIL import Image

from tools.studio import cinematics_v2 as film, scrub


class SceneClocks(unittest.TestCase):
    def test_pause_cut_and_shortest_turn(self):
        rows = [{"TIME": [2], "PAUSE": [0.25], "ROT": [0]}, {"CUT": [45], "TIME": [1], "ROT": [90]}]
        for t, expected in [(1, 315), (2.1, 0), (2.25, 45), (2.75, 67.5), (5, 90)]:
            self.assertEqual(film.track(rows, t, "ROT", [270], True)[0], expected)

    def test_exports(self):
        for prefix in film.PREFIX.values():
            for i in range(1, 5):
                path = film.p.PACK / f"{prefix}_{i}.png"
                with self.subTest(path=path.name), Image.open(path) as image:
                    self.assertEqual((image.size, image.mode, image.info), ((2880, 2160), "RGB", {}))
                    image.verify()
                    data = path.read_bytes()
                    offset = 8
                    while offset < len(data):
                        size, name = struct.unpack_from(">I4s", data, offset)
                        self.assertIn(name, (b"IHDR", b"IDAT", b"IEND"))
                        offset += size + 12
                    self.assertEqual(offset, len(data))
                    self.assertEqual(list(scrub.findings(path.relative_to(film.ROOT), data)), [])

    def test_sources(self):
        for path in (Path(__file__).resolve(), Path(film.__file__).resolve()):
            self.assertEqual(list(scrub.findings(path.relative_to(film.ROOT), path.read_bytes())), [])


class RetailClocks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            film.probe.locate()
        except FileNotFoundError as exc:
            raise unittest.SkipTest(str(exc))
        with film.probe.retail() as entries:
            cls.data = film.decode(entries)

    def test_sbea01le(self):
        sol = self.data["sol"]
        self.assertEqual(dict(sol["DIALOG"])["PLAY"], ["EurpLnch.wav", 0])
        np.testing.assert_allclose(self.data["origin"], [2.52257, -0.06551, 189.74353], atol=0.00001)
        np.testing.assert_allclose(self.data["basis"], np.eye(3))
        frames = film.rows(sol, "CAMERA_FRAME_")
        self.assertEqual([f["TIME"][0] for f in frames], [4, 4, 4, 2, 1])
        self.assertEqual([f["TIME"][0] for f in film.rows(sol, "FRAME_")], [2, 2, 2.75, 3, 5.25])
        for t, expected in [
            (0, [125, -75, -1800]),
            (4, [125, -75, -1800]),
            (6.75, [0, -70, -1850]),
            (9.75, [0, -65, -1800]),
            (12.375, [0, -65, 0]),
            (15, [0, -65, 1800]),
        ]:
            np.testing.assert_allclose(film.ship_pose(sol, t)[0] * 10, expected)
        for t, frame in zip([0, 4, 8, 12, 14], frames):
            np.testing.assert_allclose(film.track(frames, t, "MOVETO", np.zeros(6)), frame["CUT"])

    def test_runway_clearance(self):
        # Enclose every rendered hull pose in one swept box. Even this
        # conservative envelope must miss every station triangle's box.
        hull = film.probe.glb_triangles(film.STUDIES / "kite/r01/near.glb").reshape(-1, 3)
        corners = np.array(list(product(*zip(hull.min(0), hull.max(0)))))
        poses = []
        for i in range(459):
            pos, angles, _ = film.ship_pose(self.data["sol"], i / film.FPS)
            poses.append(corners @ film.probe.rotation(angles).T + pos)
        sweep = np.concatenate(poses)
        station = film.probe.glb_triangles(film.STUDIES / "sol_starbase/r01/near.glb") - self.data["origin"]
        gaps = np.maximum(station.min(1) - sweep.max(0), sweep.min(0) - station.max(1))
        self.assertGreater(gaps.max(1).min(), 0)

    def test_gate_open(self):
        for t, expected in [
            (0, (260, -102, 29)),
            (1, (260, -102, 29)),
            (6, (597, -124, 29)),
            (11, (1285, -180, -2)),
        ]:
            np.testing.assert_allclose(film.track(self.data["gate"], t, "CAMERA_DEST", expected), expected)
        for t, expected in [
            (5.99, (0, 0, 0, 0.1, 0)),
            (6, (0, 0, 0, 0.1, 3)),
            (7.75, (-30, 0, 0, 0.55, 1)),
            (9.75, (-60, 0, 0, 1, 1)),
            (11.75, (-60, -15, -15, 1, 1)),
            (13.75, (-60, -15, -38.5, 1, 1)),
        ]:
            np.testing.assert_allclose(film.gate_pose(self.data, t), expected)

    def test_hyper1(self):
        script = self.data["hyper"]
        for t, z in [(0, 0), (6, 0), (9, 2000), (12, 4000)]:
            np.testing.assert_allclose(film.ship_pose(script, t)[0] * 10, [0, 0, z])
        cam = film.rows(script, "CAMERA_FRAME_")
        self.assertEqual((cam[0]["TIME"], cam[0]["PAUSE"]), ([6.5], [1]))
        self.assertEqual(cam[0]["MOVETO_R"], [298, 200, -9])
        self.assertEqual(cam[1]["END_SCENE"], [1])
