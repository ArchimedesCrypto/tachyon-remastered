"""Wave 22E offline clocks and publishable image checks."""

from pathlib import Path
import struct
import unittest

import numpy as np
from PIL import Image

from tools.studio import cinematics_regions as film, scrub


class RegionalExports(unittest.TestCase):
    def test_clean_plates(self):
        names = {
            "sol_intro",
            "exile_megagate_1",
            "exile_megagate_2",
            "hub_intro",
            "bora_intro",
            "galspan_intro",
            "frontier_intro",
            "mystery_intro",
        }
        self.assertEqual(
            names, {name for beats in film.BEATS.values() for name in beats}
        )
        for name in names:
            path = film.PACK / (name + ".png")
            with self.subTest(name=name), Image.open(path) as im:
                self.assertEqual((im.size, im.mode, im.info), ((2880, 2160), "RGB", {}))
                im.verify()
                data = path.read_bytes()
                offset = 8
                while offset < len(data):
                    size, chunk = struct.unpack_from(">I4s", data, offset)
                    self.assertIn(chunk, (b"IHDR", b"IDAT", b"IEND"))
                    offset += 12 + size
                self.assertEqual(offset, len(data))
                self.assertEqual(
                    list(scrub.findings(path.relative_to(film.ROOT), data)), []
                )

    def test_sources(self):
        for path in (Path(__file__).resolve(), Path(film.__file__).resolve()):
            self.assertEqual(
                list(scrub.findings(path.relative_to(film.ROOT), path.read_bytes())), []
            )

    def test_mixed_camera_rows(self):
        script = {
            "INIT": [],
            "CAMERA_FRAME_00": [
                ("CUT", [1, 2, 3, 350, 0, 0]),
                ("TIME", [1]),
                ("PAUSE", [1]),
            ],
            "CAMERA_FRAME_01": [
                ("MOVETO", [5, 4, 1]),
                ("AIM", [10, 0, 0]),
                ("TIME", [2]),
            ],
        }
        np.testing.assert_allclose(film.camera(script, 1.5)[0], [1, 2, 3])
        np.testing.assert_allclose(film.camera(script, 3), [[3, 3, 2], [360, 0, 0]])


class RegionalScripts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            film.probe.locate()
        except FileNotFoundError as exc:
            raise unittest.SkipTest(str(exc))
        with film.probe.retail() as entries:
            cls.data = film.decode(entries)

    def test_clocks(self):
        expected = {
            "SOL_INT1": (54, 55.95),
            "EARTH01": (19, 20.1),
            "EARTH05": (142.1, 144.5),
            "EARTH06A": (16, 16.5),
            "NEU_INT1": (63, 63),
            "BOR_INT1": (42.5, 44),
            "GAL_INT1": (35.5, 90),
            "FRO_INT1": (40, 58),
            "MYS_INT1": (36, 37.5),
        }
        for key, times in expected.items():
            for prefix, seconds in zip(("CAMERA_FRAME_", "FRAME_"), times):
                with self.subTest(key=key, prefix=prefix):
                    rows = film.v.rows(self.data[key], prefix)
                    self.assertAlmostEqual(
                        sum(
                            r.get("TIME", [0])[0] + r.get("PAUSE", [0])[0] for r in rows
                        ),
                        seconds,
                        places=4,
                    )

    def test_hero_cameras(self):
        for key, expected in zip(
            film.REGIONS,
            [
                [-215, -18, 2793],
                [-17220.64, 7794.55, -64995.05],
                [-26521.37, -5.48, -15307.83],
                [-26486.81, 2365.7, 20980.46],
                [-953.08, -12273.54, 27553.38],
                [10154.54, 7568.66, -41149.5],
            ],
        ):
            name, t, *_ = film.REGIONS[key]
            np.testing.assert_allclose(
                film.camera(self.data[name], t)[0], expected, atol=0.01
            )
        np.testing.assert_allclose(
            film.actor(self.data["SOL_INT1"], 3.4),
            [[-360, -20, 3100], [-115, -4.5, 10]],
        )
        self.assertEqual(
            dict(self.data["EARTH05"]["INIT"])["SOLSHUTTLE_SET"], ["RUN_AI"]
        )

    def test_actor_channels(self):
        story = self.data["EARTH05"]
        self.assertEqual(film.actor(story, 120, "SOLSHUTTLE"), (None, None))
        position, angles = film.actor(story, 1)
        np.testing.assert_allclose(position, [16202.85, 0, -20183.55])
        self.assertIsNone(angles)
        np.testing.assert_allclose(
            film.actor(story, 35, "IMPOSTER")[0], [-7341.25, -9028.36, -10782.01]
        )
        np.testing.assert_allclose(
            film.actor(self.data["SOL_INT1"], 1, "MAKO03")[0], [239, -97, -1779]
        )

    def test_open(self):
        np.testing.assert_allclose(
            [film.vortex_scale(t) for t in (5, 6, 9, 12, 14)], [0, 0.1, 1.05, 2, 2]
        )
        for t, expected in [
            (6, [0] * 5),
            (8, [20, 30, 0, 0, -20]),
            (10, [20, 30, 40, 0, -40]),
            (12, [0, 30, 40, 60, -60]),
        ]:
            np.testing.assert_allclose(film.joints(self.data["gate"], t), expected)
