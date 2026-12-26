import re
import unittest

from tools.glide import ui_audit as audit


class MenuStates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = audit.sources()

    def changed(self, file, before, after):
        self.assertIn(before, self.src[file])
        return self.src | {file: self.src[file].replace(before, after, 1)}

    def test_screen_identity(self):
        pages = audit.signatures(self.src)
        self.assertEqual(len({keys[0] for keys in pages.values()}), 54)
        self.assertEqual(len({key for keys in pages.values() for key in keys}), 322)
        self.assertEqual(
            [
                i
                for i, pair in enumerate(zip(pages["MULTI2.PCX"], pages["MP_IPX.PCX"]))
                if pair[0] == pair[1]
            ],
            [1, 4],
        )

    def test_cross_family_collision_and_missing_tile(self):
        room = re.search(r"0x\w+ULL", self.src["deck.h"])[0]
        page = re.search(r"0x\w+ULL", self.src["terminal_keys.h"])[0]
        for replacement in (room, ""):
            with self.subTest(replacement=replacement), self.assertRaises(ValueError):
                audit.signatures(self.changed("terminal_keys.h", page, replacement))

    def test_safe_projection_and_approved_clips(self):
        rows = audit.geometry(self.src)
        self.assertEqual({raw for _, raw, clipped, *_ in rows if raw != clipped}, audit.BLEED)
        self.assertIn(
            (
                "map_keys.h",
                (514, 423, 654, 452),
                (514, 423, 640, 452),
                (2313, 1903.5, 2880, 2034),
                (2793, 1903.5, 3360, 2034),
            ),
            rows,
        )
        self.assertIn(
            (
                "alpha/Board",
                (466, 320, 551, 398),
                (466, 320, 551, 398),
                (2097, 1440, 2479.5, 1791),
                (2577, 1440, 2959.5, 1791),
            ),
            rows,
        )

    def test_reject_new_overflow_empty_and_misplaced_panes(self):
        for edit in (
            ("map_keys.h", "514,423,140", "515,423,140"),
            ("frontend_screens.cpp", "76,30,565", "76,30,76"),
            ("terminal_screens.cpp", "x+96,134", "x+151,134"),
            ("terminal_screens.cpp", "b.right()<=640", "b.right()<=641"),
            ("rooms.cpp", "20,-4", "20,-5"),
            ("layout.h", "wide ? 480", "wide ? 481"),
        ):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                audit.geometry(self.changed(*edit))

    def test_documented_edges_match_source(self):
        path = audit.ROOT.parents[1] / "docs/menu-states.md"
        doc = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", doc):
            self.assertNotIn(":", target)
            self.assertFalse(target.startswith("/"))
            self.assertTrue((path.parent / target.split("#")[0]).exists(), target)
        rows = doc.split("## Coordinate appendix")[1].split("|---|---|---|---|")[1]
        documented = [
            tuple(audit.numbers(s) for s in row.split("|")[2:5])
            for row in rows.splitlines()
            if row.startswith("|")
        ]
        expected = {
            tuple(boxes)
            for name, _, *boxes in audit.geometry(self.src)
            if "Panes/" not in name and name not in ("tab", "body", "exitTab", "exitBody")
        }
        self.assertEqual(set(documented), expected)

    def test_text_contrast(self):
        self.assertAlmostEqual(audit.contrast((0, 0, 0), (1, 1, 1)), 21)
        ratios = audit.palettes(self.src)
        self.assertEqual(len(ratios), 9)
        self.assertGreaterEqual(min(min(pair) for pair in ratios.values()), 4.5)
        for edit in (
            ("terminal.h", ".9,.62,1", "0,0,0"),
            ("station.h", ".96,.61,.17", ".03,.02,.01"),
            ("lettering.cpp", ".8,.94,.78", "0,0,0"),
        ):
            with self.subTest(edit=edit), self.assertRaisesRegex(ValueError, "contrast"):
                audit.palettes(self.changed(*edit))

    def test_ascii_sampling(self):
        audit.atlas(self.src)
        for edit in (
            ("lettering.cpp", "code>126", "code>125"),
            ("lettering.cpp", "64*(id%16)+m[0]-1", "64*(id%16)+m[0]-3"),
            ("glyphs.h", '"X_"', '"X\u00a9"'),
        ):
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                audit.atlas(self.changed(*edit))

    def test_ink_bounds(self):
        cache = audit.typeface.CACHE
        if (cache / audit.typeface.FACE.name).is_file():
            self.assertGreaterEqual(audit.atlas(self.src, cache), 2)
        # Exercise the metric validator even on a checkout without a font cache.
        bounds = [(0, 0, 0, 0)] * 33 + [(2, 2, 62, 62)] * 94 + [(0, 0, 0, 0)]
        self.assertEqual(audit.padding((1024, 512), bounds), 2)
        bounds[126] = (2, 1, 62, 62)
        with self.assertRaisesRegex(ValueError, "126"):
            audit.padding((1024, 512), bounds)
