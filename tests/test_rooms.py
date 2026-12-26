"""Validate room resolution, display alignment and independent failure."""

from contextlib import redirect_stdout
from importlib.util import find_spec
from io import StringIO
from math import hypot, isfinite
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch
from zlib import crc32

from tools.glide import rgb, rooms
from tools.lab import revisions
from tools.studio import (
    bora_dispatch,
    bora_room,
    concourse,
    europa,
    framing,
    galspan_dispatch,
    galspan_room,
    quarantine,
    sightline,
    station_wings,
    vegas_room,
)

GLIDE = Path(rooms.__file__).parent


class ConcourseTests(TestCase):
    def test_room_cli_keeps_aspect_independent_of_width(self):
        from tools.studio import __main__ as studio

        for flags, width, height, aspect in (
            ([], 2880, 2160, "4:3"),
            (["--width", "3840"], 3840, 2880, "4:3"),
            (["--aspect", "16:9"], 3840, 2160, "16:9"),
            (["--aspect", "16:9", "--width", "960"], 960, 540, "16:9"),
        ):

            def render(script, params, *args, **kwargs):
                self.assertEqual(script, "stage.py")
                self.assertEqual(params[1:], [width, 192, "CPU", "alpha", "--aspect", aspect])
                params[0].touch()
                params[0].with_suffix(".blend").touch()

            with (
                self.subTest(flags=flags),
                TemporaryDirectory() as temp,
                patch.object(studio, "ROOT", Path(temp)),
                patch.object(studio, "blender", render),
                patch.object(studio, "png_size", return_value=(width, height)),
                redirect_stdout(StringIO()),
            ):
                self.assertEqual(studio.main(["room", "alpha", *flags]), 0)

    def test_station_aspect_is_independent_of_preview_width(self):
        self.assertEqual(framing.dimensions(None, "4:3"), (2880, 2160))
        self.assertEqual(framing.dimensions(None, "16:9"), (3840, 2160))
        self.assertEqual(framing.dimensions(3840, "4:3"), (3840, 2880))
        self.assertEqual(framing.dimensions(960, "16:9"), (960, 540))
        with self.assertRaises(ValueError):
            framing.dimensions(3840, "auto")
        for aspect, offset in (("4:3", 0), ("16:9", 480)):
            width, height = framing.dimensions(None, aspect)
            lens, shift = framing.camera(aspect)
            for u, v in ((0, 0), (320, 240), (598, 369), (640, 480)):
                x, d, z = concourse.point(u, v, 3.305)
                self.assertAlmostEqual(width / 2 + width * lens * x / (36 * d), offset + 4.5 * u)
                self.assertAlmostEqual(
                    height / 2 + width * (shift - lens * (z - concourse.EYE) / (36 * d)), 4.5 * v
                )

    def test_service_extensions_stay_outside_the_safe_view(self):
        for room in ("alpha", "europa", "bora"):
            kit = sightline.Set()
            station_wings.extend(kit, room)
            self.assertTrue(kit.bodies)
            for body in kit.bodies.values():
                xs = [project(point)[0] for point in body.points]
                for face in body.faces:
                    self.assertTrue(all(xs[i] < 0 for i in face) or all(xs[i] > 640 for i in face), room)

    def test_projection_inverts_the_blender_camera(self):
        # Every interactive monitor is centered on its own logical region.
        for u, v, depth in (
            (32, 228, 4.918),
            (91, 226, 4.918),
            (598, 369, 3.305),
            (508, 358, 3.305),
            (215, 313, 4.42),
            (304, 314, 4.294),
        ):
            x, d, z = concourse.point(u, v, depth)
            self.assertEqual(d, depth)
            self.assertAlmostEqual(320 + x * 464 / d, u)
            self.assertAlmostEqual(206 - (z - 2.55) * 464 / d, v)

    def test_scene_provides_all_nine_live_display_surfaces(self):
        kit = concourse.alpha()
        displays = [body for (_, finish, _), body in kit.bodies.items() if finish == "Screen"]
        self.assertTrue(displays)
        # Nine program-driven displays plus the fixed pressure gauge.
        self.assertEqual(sum(len(body.points) for body in displays), 10 * 8)

    def test_europa_screen_faces_match_the_game_controls(self):
        kit = europa.departures()
        points = [
            vertex
            for (_, finish, _), body in kit.bodies.items()
            if finish == "Screen"
            for vertex in body.points
        ]
        self.assertEqual(len(points), 10 * 8)
        self.assertEqual(len(europa.CABINETS), 10)
        for name, (u, v, d, w, h) in europa.CABINETS.items():
            with self.subTest(screen=name):
                # All four front corners must land on the painted bezel.
                for dx in (-w / 2, w / 2):
                    for dy in (-h / 2, h / 2):
                        x, _, z = concourse.point(u + dx, v + dy, d)
                        self.assertTrue(
                            any(
                                abs(a - x) < 1e-6 and abs(b - d) < 1e-6 and abs(c - z) < 1e-6
                                for a, b, c in points
                            )
                        )
                self.assertTrue(u + w / 2 < 459 or v - h / 2 > 173)
        controls = {
            "News": (262, 19, 60, 63),
            "Settings": (385, 31, 50, 54),
            "Map": (222, 209, 96, 72),
            "Contracts": (353, 285, 91, 85),
            "Pilot": (164, 326, 106, 116),
        }
        for name, (left, top, width, height) in controls.items():
            x, y, _, w, h = europa.CABINETS[name]
            self.assertTrue(left <= x - w / 2 < x + w / 2 <= left + width)
            self.assertTrue(top <= y - h / 2 < y + h / 2 <= top + height)
        # The lift and hangar signs remain aligned with the native doors.
        for (_, u, v, _, _), (x, y, w, h) in zip(
            europa.SIGNS[:2], ((39, 156, 119, 147), (118, 121, 200, 103)), strict=True
        ):
            self.assertTrue(x <= u < x + w and y <= v < y + h)

    def test_live_drawings_share_the_corners_of_the_modeled_glass(self):
        names = {
            "Signal": "Traffic",
            "Scope": "Beacon",
            "Station": "Guidance",
            "File": "Pilot",
            "Board": "Contracts",
            "Options": "Settings",
            "Chart": "Map",
            "News": "News",
        }
        self.assertEqual(panes("alphaPanes"), corners(concourse.SCREENS))
        self.assertEqual(
            {names[name]: quad for name, quad in panes("solPanes").items()}, corners(europa.LENSES)
        )

    def test_modeled_glass_stays_in_the_native_control_regions(self):
        # Alpha's overhead monitors continue a little beyond the edge of the frame.
        for room, quads in (("alpha", panes("alphaPanes")), ("europa", panes("solPanes"))):
            for name, quad in quads.items():
                if (room, name) == ("europa", "Station"):
                    continue  # This passive instrument was lowered to clear the menu.
                with self.subTest(room=room, screen=name):
                    left, top, width, height = region(room, name)
                    for u, v in quad:
                        self.assertTrue(left - 10 <= u <= left + width + 1)
                        self.assertTrue(top - 4 <= v <= top + height + 1)
                    u, v = (sum(axis) / 4 for axis in zip(*quad))
                    self.assertLess(abs(u - left - width / 2), 13)
                    self.assertLess(abs(v - top - height / 2), 13)


class HeadquartersTests(TestCase):
    """The GalSpan and Bora sets build without Blender and keep the traced layout."""

    ROOMS = {"galspan": galspan_room, "bora": bora_room}

    def test_headquarters_panes_match_the_traced_glass_and_native_controls(self):
        # Studio cabinet names differ from the emblems on the control strips.
        for name, room in self.ROOMS.items():
            labels = {"File": "Pilot", "Board": "Contracts", "Options": "News", "News": "Map"}
            if name == "galspan":
                labels["Chart"] = "Traffic"
            with self.subTest(room=name):
                glass = panes(name + "Panes")
                self.assertEqual(set(glass), set(labels))
                self.assertEqual({labels[k]: v for k, v in glass.items()}, corners(room.SCREENS))
                for control, quad in glass.items():
                    x, y, w, h = region(name, control)
                    self.assertTrue(all(x <= u <= x + w and y <= v <= y + h for u, v in quad))

    def test_sets_build_with_finite_closed_geometry(self):
        for name, room in self.ROOMS.items():
            with self.subTest(room=name):
                kit = room.headquarters()
                self.assertGreater(len({section for section, _, _ in kit.bodies}), 12)
                for key, body in kit.bodies.items():
                    self.assertTrue(body.points and body.faces, key)
                    self.assertTrue(all(isfinite(axis) for point in body.points for axis in point), key)
                    self.assertTrue(all(0 <= i < len(body.points) for face in body.faces for i in face), key)

    def test_sets_build_the_same_way_every_time(self):
        for name, room in self.ROOMS.items():
            with self.subTest(room=name):
                first, second = room.headquarters().bodies, room.headquarters().bodies
                self.assertEqual(first.keys(), second.keys())
                self.assertTrue(all(first[key].points == second[key].points for key in first))

    def test_dark_glass_lands_on_the_traced_displays(self):
        self.assertEqual(set(galspan_room.SCREENS), {"Map", "Pilot", "News", "Traffic", "Contracts"})
        self.assertEqual(set(bora_room.SCREENS), {"Map", "Pilot", "News", "Contracts"})
        for name, room in self.ROOMS.items():
            glass = [
                project(point)
                for (_, finish, _), body in room.headquarters().bodies.items()
                if finish == "Screen"
                for point in body.points
            ]
            self.assertEqual(len(glass), 8 * len(room.SCREENS))
            for screen, quad in room.SCREENS.items():
                with self.subTest(room=name, screen=screen):
                    for u, v in quad:
                        self.assertTrue(0 <= u <= 640 and 0 <= v <= 480)
                        # A recessed pane may shift by a pixel or two behind its bezel.
                        self.assertLess(min(hypot(u - a, v - b) for a, b in glass), 3)

    def test_sets_reach_past_a_widescreen_frame(self):
        half = 240 * 16 / 9
        for name, room in self.ROOMS.items():
            with self.subTest(room=name):
                frame = [
                    project(point)
                    for body in room.headquarters().bodies.values()
                    for point in body.points
                    if point[1] > 0.5
                ]
                self.assertLess(min(u for u, _ in frame), 320 - half)
                self.assertGreater(max(u for u, _ in frame), 320 + half)

    def test_curved_walls_return_to_the_traced_pixel(self):
        wall = sightline.Barrel((0.3, 7.8), 6.6)
        for u, v in ((-100, 60), (20, 200), (320, 240), (610, 120), (740, 300)):
            with self.subTest(u=u, v=v):
                a, b = project(wall.at(u, v))
                self.assertAlmostEqual(a, u)
                self.assertAlmostEqual(b, v)


class VegasTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kit = vegas_room.casino()

    def test_reserved_glass_matches_the_casino_trace(self):
        centers = {
            "Network": (239, 316),
            "Pilot": (321, 336),
            "Contracts": (394, 356),
            "Settings": (610, 52),
        }
        panes = [
            [project(p) for p in body.points[:4]]
            for (_, finish, _), body in self.kit.bodies.items()
            if finish == "Screen"
        ]
        self.assertEqual(set(centers), set(vegas_room.SCREENS))
        self.assertEqual(len(panes), len(centers))
        for name, (u, v) in centers.items():
            with self.subTest(display=name):
                quad = vegas_room.SCREENS[name]
                x, y = (sum(axis) / 4 for axis in zip(*quad))
                self.assertLess(hypot(x - u, y - v), 1)
                self.assertTrue(
                    any(
                        all(
                            hypot(a - c, b - d) < 0.01
                            for (a, b), (c, d) in zip(face, quad, strict=True)
                        )
                        for face in panes
                    )
                )

    def test_landing_and_ceiling_extend_to_widescreen(self):
        spans = {}
        for (group, _, _), body in self.kit.bodies.items():
            self.assertTrue(all(isfinite(a) for point in body.points for a in point))
            spans.setdefault(group, []).extend(project(p)[0] for p in body.points if p[1] > 0.5)
        half = 240 * 16 / 9
        for group in ("Crown", "Observation ports", "Gallery", "Lower landing"):
            with self.subTest(group=group):
                self.assertLess(min(spans[group]), 320 - half)
                self.assertGreater(max(spans[group]), 320 + half)
        self.assertLess(min(spans["Reel cabinet 1"]), 320 - half)
        self.assertGreater(max(spans["Suspended display 4"]), 640)

    def test_reel_bank_and_chart_stay_on_their_landings(self):
        for group, x, y in (
            ("Reel cabinet 4", 211, 198),
            ("Reel cabinet 5", 237, 187),
            ("Reel cabinet 6", 261, 181),
            ("Reel cabinet 7", 283, 173),
            ("Navigator", 538, 258),
        ):
            finish = "Chart wire" if group == "Navigator" else "Frosted"
            points = [
                project(p)
                for (section, material, _), body in self.kit.bodies.items()
                if section == group and material == finish
                for p in body.points
            ]
            with self.subTest(group=group):
                self.assertTrue(points)
                u, v = (sum(axis) / len(points) for axis in zip(*points))
                self.assertLess(hypot(u - x, v - y), 6)


class DispatchTests(TestCase):
    """Both dispatch halls and the quarantine dock keep the traced layout."""

    BUILDERS = {
        "bora_dispatch": (bora_dispatch, bora_dispatch.dispatch),
        "galspan_dispatch": (galspan_dispatch, galspan_dispatch.dispatch),
        "quarantine": (quarantine, quarantine.dock),
    }
    DISPLAYS = {
        "bora_dispatch": {"Map", "Network", "News", "Pilot", "Contracts"},
        "galspan_dispatch": {"Contracts", "Pilot", "Network", "News"},
        "quarantine": {"News", "Contracts", "Pilot", "Map", "Network"},
    }
    # Middle of each display in the original 640 by 480 rooms
    CENTERS = {
        "bora_dispatch": {
            "Map": (327, 279),
            "Network": (401, 261),
            "News": (315, 189),
            "Pilot": (31, 176),
            "Contracts": (603, 202),
        },
        "galspan_dispatch": {
            "Contracts": (171, 307),
            "Pilot": (261, 335),
            "Network": (292, 75),
            "News": (570, 321),
        },
        "quarantine": {
            "News": (424, 102),
            "Contracts": (433, 223),
            "Pilot": (302, 226),
            "Map": (180, 306),
            "Network": (39, 383),
        },
    }

    @classmethod
    def setUpClass(cls):
        cls.kits = {name: build() for name, (_, build) in cls.BUILDERS.items()}

    def test_sets_build_with_finite_closed_geometry(self):
        for name, kit in self.kits.items():
            with self.subTest(room=name):
                self.assertGreater(len({section for section, _, _ in kit.bodies}), 12)
                for key, body in kit.bodies.items():
                    self.assertTrue(body.points and body.faces, key)
                    self.assertTrue(all(isfinite(axis) for point in body.points for axis in point), key)
                    self.assertTrue(all(0 <= i < len(body.points) for face in body.faces for i in face), key)

    def test_sets_build_the_same_way_every_time(self):
        for name, (_, build) in self.BUILDERS.items():
            with self.subTest(room=name):
                first, second = self.kits[name].bodies, build().bodies
                self.assertEqual(first.keys(), second.keys())
                self.assertTrue(all(first[key].points == second[key].points for key in first))

    def test_dark_glass_lands_on_the_traced_displays(self):
        for name, (room, _) in self.BUILDERS.items():
            self.assertEqual(set(room.SCREENS), self.DISPLAYS[name])
            glass = [
                project(point)
                for (_, finish, _), body in self.kits[name].bodies.items()
                if finish == "Screen"
                for point in body.points
            ]
            self.assertEqual(len(glass), 8 * len(room.SCREENS))
            for screen, quad in room.SCREENS.items():
                with self.subTest(room=name, screen=screen):
                    for u, v in quad:
                        self.assertTrue(0 <= u <= 640 and 0 <= v <= 480)
                        self.assertLess(min(hypot(u - a, v - b) for a, b in glass), 3)
                    u, v = (sum(axis) / 4 for axis in zip(*quad))
                    a, b = self.CENTERS[name][screen]
                    self.assertLess(hypot(u - a, v - b), 6)

    def test_sets_reach_past_a_widescreen_frame(self):
        half = 240 * 16 / 9
        for name, kit in self.kits.items():
            with self.subTest(room=name):
                frame = [project(p) for body in kit.bodies.values() for p in body.points if p[1] > 0.5]
                self.assertLess(min(u for u, _ in frame), 320 - half)
                self.assertGreater(max(u for u, _ in frame), 320 + half)

    def test_rooms_are_registered_with_the_stage_and_the_command(self):
        studio = Path(sightline.__file__).parent
        stage = (studio / "stage.py").read_text("utf8")
        command = (studio / "__main__.py").read_text("utf8")
        for name, (_, build) in self.BUILDERS.items():
            with self.subTest(room=name):
                self.assertIn(f'"{name}": ({name}.{build.__name__}, ', stage)
                self.assertIn(f'"{name}"', command)


def project(point):
    x, y, z = point
    return 320 + 464 * x / y, 206 - 464 * (z - 2.55) / y


def corners(quads):
    return {name: tuple((float(u), float(v)) for u, v in quad) for name, quad in quads.items()}


def panes(table):
    source = (GLIDE / "rooms.cpp").read_text("utf8")
    body = source.split(f"constexpr Pane {table}[]={{", 1)[1].split("\n};", 1)[0]
    result = {}
    for name, quad in re.findall(r"\{deck::(\w+),\{(.*)\}\},", body):
        points = re.findall(r"\{(-?[\d.]+),(-?[\d.]+)\}", quad)
        result[name] = tuple((float(u), float(v)) for u, v in points)
    return result


def region(room, name):
    source = (GLIDE / "deck.h").read_text("utf8")
    body = source.split(f"constexpr RegionKey {room}[]", 1)[1].split("\n};", 1)[0]
    match = re.search(rf"// {name}\n\s*\{{\{{(\d+),(\d+),(\d+),(\d+)\}}", body)
    return tuple(map(int, match.groups()))


@skipUnless(find_spec("PIL"), "Install Pillow to check room renders")
class RoomPacketTests(TestCase):
    EXTRA = {
        "vegas": (vegas_room, "vegasPanes"),
        "bora_dispatch": (bora_dispatch, "boraDispatchPanes"),
        "galspan_dispatch": (galspan_dispatch, "galSpanDispatchPanes"),
        "quarantine": (quarantine, "quarantinePanes"),
    }

    def test_room_panes_follow_retail_control_strips(self):
        labels = {
            "News": "Network", "File": "Pilot", "Board": "Contracts", "Chart": "Map",
        }
        for name, (model, table) in self.EXTRA.items():
            with self.subTest(room=name):
                labels["Options"] = "Settings" if name == "vegas" else "News"
                glass = panes(table)
                self.assertEqual({labels[k]: v for k, v in glass.items()}, corners(model.SCREENS))
                for control, quad in glass.items():
                    x, y, w, h = region(name, control)
                    u, v = (sum(axis) / 4 for axis in zip(*quad))
                    self.assertTrue(x <= u < x + w and y <= v < y + h)

    def test_room_slots_and_independent_staging(self):
        names = ("alpha", "chart", "europa", "galspan", "bora", *self.EXTRA)
        self.assertEqual(rooms.ROOMS, {i: (name, 2880, 2160) for i, name in enumerate(names, 1)})
        for missing in range(4, 10):
            def pack(slot, *, wide=False):
                if slot == missing:
                    raise FileNotFoundError()
                return bytes([slot])

            with patch.object(rooms, "pack", pack), redirect_stdout(StringIO()):
                self.assertEqual(dict(rooms.available()), {i: pack(i) for i in rooms.ROOMS if i != missing})
                self.assertEqual(
                    dict(rooms.available(wide=True)),
                    {i: pack(i, wide=True) for i in rooms.WIDE_ROOMS if i != missing},
                )

    def test_wide_displays_align_to_the_pixel(self):
        from PIL import Image, ImageChops, ImageStat

        for room, panes_by_name in (
            ("alpha", concourse.SCREENS),
            ("europa", europa.LENSES),
            ("galspan", galspan_room.SCREENS),
            ("bora", bora_room.SCREENS),
            *((name, model.SCREENS) for name, (model, _) in self.EXTRA.items()),
        ):
            path = rooms.ROOT / (room + ".png")
            with Image.open(path) as centered, Image.open(path.parent / "wide" / path.name) as wide:
                reference = centered.convert("L")
                plate = wide.convert("L")
            for name, quad in panes_by_name.items():
                with self.subTest(room=room, screen=name):
                    # Include the bezel around each dark glass pane, even at the top edge.
                    x, y = zip(*quad)
                    left, right = max(1, round(min(x) * 4.5) - 40), min(2879, round(max(x) * 4.5) + 40)
                    top, bottom = max(1, round(min(y) * 4.5) - 40), min(2159, round(max(y) * 4.5) + 40)
                    bezel = reference.crop((left, top, right, bottom))

                    def error(dx, dy):
                        box = (left + dx, top + dy, right + dx, bottom + dy)
                        return ImageStat.Stat(ImageChops.difference(bezel, plate.crop(box))).mean[0]

                    aligned = error(480, 0)
                    for dx, dy in ((479, 0), (481, 0), (480, -1), (480, 1)):
                        self.assertLess(aligned, error(dx, dy))

    def test_wide_plates_and_center_registration(self):
        from PIL import Image, ImageChops, ImageStat

        for name in ("alpha", "europa", "galspan", "bora", "chart", *self.EXTRA):
            with self.subTest(room=name):
                path = rooms.ROOT / "wide" / (name + ".png")
                with Image.open(path) as wide, Image.open(rooms.ROOT / path.name) as reference:
                    self.assertEqual(wide.size, (3840, 2160))
                    self.assertEqual(wide.mode, "RGB")
                    self.assertFalse(wide.is_animated)
                    for start in (0, 3360):
                        band = wide.crop((start, 0, start + 480, 2160))
                        self.assertGreater(ImageStat.Stat(band.convert("L")).stddev[0], 5)
                    delta = ImageChops.difference(reference, wide.crop((480, 0, 3360, 2160)))
                    if name == "chart":
                        self.assertIsNone(delta.getbbox())
                    else:
                        # Allow Cycles noise, reflections and spill from the new service lamps.
                        self.assertLess(max(ImageStat.Stat(delta).mean), 5)

    def test_wide_packets_only_bind_verified_slots(self):
        self.assertEqual(
            {i: spec[0] for i, spec in rooms.WIDE_ROOMS.items()},
            {1: "alpha", 2: "chart", 3: "europa", 4: "galspan", 5: "bora", **dict(enumerate(self.EXTRA, 6))},
        )
        with self.assertRaises(KeyError):
            rooms.pack(10, wide=True)
        for slot in rooms.WIDE_ROOMS:
            packet = rooms.pack(slot, wide=True)
            payload = memoryview(packet)[rgb.HEADER.size :]
            self.assertEqual(len(payload), 3840 * 2160 * 3)
            self.assertEqual(rgb.HEADER.unpack_from(packet), (b"BAY2", slot, 3840, 2160, crc32(payload)))
            self.assertLess(len(packet), revisions.MAX_COMPONENT)

    def test_wide_packets_reject_missing_corrupt_centered_and_alpha_sources(self):
        from PIL import Image

        with TemporaryDirectory() as temp, patch.object(rooms, "ROOT", Path(temp)):
            folder = Path(temp) / "wide"
            folder.mkdir()
            path = folder / "alpha.png"
            with redirect_stdout(StringIO()):
                self.assertEqual(list(rooms.available(wide=True)), [])
                path.write_bytes(b"incomplete")
                self.assertEqual(list(rooms.available(wide=True)), [])
                Image.new("RGB", (2880, 2160)).save(path)
                self.assertEqual(list(rooms.available(wide=True)), [])
                Image.new("RGBA", (3840, 2160)).save(path)
                self.assertEqual(list(rooms.available(wide=True)), [])
                Image.new("RGB", (3840, 2160)).save(folder / "chart.png")
                self.assertEqual([i for i, _ in rooms.available(wide=True)], [2])
                self.assertEqual(list(rooms.available()), [])

    def test_production_packets_fit_in_the_transfer(self):
        for slot, (name, w, h) in rooms.ROOMS.items():
            with self.subTest(room=name):
                packet = rooms.pack(slot)
                key = rgb.HEADER.unpack_from(packet)
                self.assertEqual(key[:4], (b"BAY1", slot, 2880, 2160))
                self.assertEqual(len(packet), rgb.HEADER.size + 3 * w * h)
                self.assertEqual(crc32(memoryview(packet)[rgb.HEADER.size :]), key[4])
                self.assertLess(len(packet), revisions.MAX_COMPONENT)
                self.assertIn(f"LabRoom{slot}.pack", revisions.FILES)

    def test_missing_damaged_and_incompatible_files_fall_back(self):
        from PIL import Image

        with TemporaryDirectory() as temp, patch.object(rooms, "ROOT", Path(temp)):
            with redirect_stdout(StringIO()) as output:
                path = Path(temp) / "alpha.png"
                self.assertEqual(list(rooms.available()), [])
                path.write_bytes(b"incomplete")
                self.assertEqual(list(rooms.available()), [])
                Image.new("RGB", (1440, 1080)).save(path)
                self.assertEqual(list(rooms.available()), [])
                Image.new("RGBA", (2880, 2160)).save(path)
                self.assertEqual(list(rooms.available()), [])
            self.assertEqual(output.getvalue().count("Skipping room study alpha"), 4)


@skipUnless(find_spec("PIL") and find_spec("numpy"), "Install Pillow and NumPy to render star charts")
class ChartStudyTests(TestCase):
    def test_wide_chart_preserves_all_center_pixels(self):
        from tools.studio import atlas

        wide = atlas.build(1280, "16:9")
        self.assertEqual(wide.size, (1280, 720))
        self.assertEqual(wide.crop((160, 0, 1120, 720)).tobytes(), atlas.build(960).tobytes())

    def test_repeatable_chart_with_margin_for_live_labels(self):
        from tools.studio import atlas

        self.assertEqual(len(atlas.CLOUDS), 7)
        candidate = atlas.build(640)
        self.assertEqual(candidate.size, (640, 480))
        self.assertEqual(candidate.mode, "RGB")
        self.assertEqual(candidate.tobytes(), atlas.build(640).tobytes())
        self.assertEqual(candidate.getpixel((52, 420)), (9, 4, 22))
        for x, y, *_ in atlas.CLOUDS:
            box = candidate.crop((x - 55, y - 55, x + 55, y + 55))
            self.assertTrue(any(hi - lo > 85 for lo, hi in box.getextrema()))
        with self.assertRaises(ValueError):
            atlas.build(641)

    def test_painted_clouds_stay_on_the_sectors_served_by_the_game(self):
        from tools.studio import atlas

        source = (GLIDE / "map_keys.h").read_text("utf8")
        table = source.split("constexpr Cloud clouds[]={", 1)[1].split("};", 1)[0]
        boxes = [tuple(map(int, m)) for m in re.findall(r"\{(\d+),(\d+),(\d+),(\d+)\}", table)]
        self.assertEqual(len(boxes), 7)
        for left, top, width, height in boxes:
            middle = left + width / 2, top + height / 2
            self.assertTrue(
                any(abs(x - middle[0]) < 6 and abs(y - middle[1]) < 6 for x, y, *_ in atlas.CLOUDS)
            )
