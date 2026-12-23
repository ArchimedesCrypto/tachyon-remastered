import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from tools.studio import library as lib
from tools.studio.__main__ import main


class RevisionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.cache = Path(folder.name)
        setting = patch.object(lib, "CACHE", self.cache)
        setting.start()
        self.addCleanup(setting.stop)
        self.spec = lib.specification("relay")
        self.bundled = lib.location(self.spec, lib.BUNDLED)
        self.pointer = self.cache / "relay" / "selection.json"

    def copy_example(self, script, params, log, **kwargs):
        output = params[1]
        for name in ("source.blend", "near.glb", "far.glb"):
            shutil.copyfile(self.bundled / name, output / name)

    def test_uv_repeat_changes_only_the_requested_recipe(self):
        with patch.object(lib, "blender", side_effect=self.copy_example) as author:
            token, folder, stats = lib.build(self.spec, repeats=["Titanium=.58", "Ceramic=.43"])
        rates = {"Titanium": 0.58, "Ceramic": 0.43}
        self.assertEqual(json.loads(author.call_args.args[1][-1]), rates)
        self.assertEqual(json.loads((folder / "record.json").read_text())["repeat_overrides"], rates)
        self.assertEqual(lib.audited(self.spec, token), (folder, stats))
        self.assertFalse(self.pointer.exists())

    def test_tiling_optional_materials_must_exist_in_both_assemblies(self):
        from tools.studio import relay, sable
        from tools.studio.parts import finish_set

        tiles = lib.tiling(["Lagoon=.42"])
        self.assertIn("Lagoon", finish_set([relay.build(True), relay.build(False)], tiles))
        with self.assertRaisesRegex(ValueError, "Level 1 has no finish Lagoon"):
            finish_set([relay.build(False), sable.build(False)], tiles)

    def test_bad_repeat_never_builds_or_selects(self):
        with patch.object(lib, "blender") as author:
            for values in (
                ["Unknown=.7"],
                ["Glass=1"],
                ["Ceramic=0"],
                ["Titanium=nan"],
                ["Titanium=.1", "Titanium=.2"],
                ["Lagoon=inf"],
                ["Lagoon"],
            ):
                with self.subTest(values=values), self.assertRaises(ValueError):
                    lib.build(self.spec, repeats=values)
            with self.assertRaisesRegex(ValueError, "manual"):
                lib.build(self.spec, source=self.bundled / "source.blend", repeats=["Titanium=.4"])
        author.assert_not_called()
        self.assertFalse(self.pointer.exists())

    def test_exact_model_pack_does_not_change_selection_or_fall_back(self):
        from tools.glide import model

        with patch.object(lib, "blender", side_effect=self.copy_example):
            token, folder, _ = lib.build(self.spec)
        with patch.object(lib, "selection", side_effect=AssertionError("implicit fallback")):
            ident, data = model.pack("relay", token)
            self.assertEqual(ident, token)
            self.assertTrue(data.startswith(b"SHP1"))
            (folder / "far.glb").write_bytes(b"broken")
            with self.assertRaises(ValueError):
                model.pack("relay", token)
            self.assertFalse(self.pointer.exists())

    def test_damage_falls_back_and_reselect_repairs_pointer(self):
        with patch.object(lib, "blender", side_effect=self.copy_example):
            first, _, stats = lib.build(self.spec)
            second, later, _ = lib.build(self.spec)
        self.assertEqual(stats["near"]["batches"], 9)
        self.assertFalse(self.pointer.exists())
        lib.select(self.spec, first)
        lib.select(self.spec, second)
        lib.select(self.spec, second)
        self.assertEqual(json.loads(self.pointer.read_text()), [second, first])
        (later / "near.glb").write_bytes(b"damaged candidate")
        with patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(lib.selection(self.spec)[0], first)
            self.assertIn(second, err.getvalue())
            lib.select(self.spec, first)
        self.assertEqual(json.loads(self.pointer.read_text()), [first])
        with self.assertRaises(lib.AssetError):
            lib.select(self.spec, second)
        self.assertEqual(lib.selection(self.spec)[0], first)
        lib.select(self.spec, lib.BUNDLED)
        self.assertEqual(lib.selection(self.spec)[0], lib.BUNDLED)

    def test_edited_content_and_failed_activation_preserve_choice(self):
        with patch.object(lib, "blender", side_effect=self.copy_example):
            token, folder, _ = lib.build(self.spec)
        with patch("tools.studio.library.os.replace", side_effect=PermissionError("busy")):
            with self.assertRaises(PermissionError):
                lib.select(self.spec, token)
        self.assertFalse(self.pointer.exists())
        self.assertFalse(list(self.pointer.parent.glob("*.tmp")))
        record = folder / "record.json"
        meta = json.loads(record.read_text(encoding="utf-8"))
        meta["models"]["near"]["sha256"] = "different"
        record.write_text(json.dumps(meta), encoding="utf-8")
        with self.assertRaisesRegex(lib.AssetError, "rebuild"):
            lib.audited(self.spec, token)

    def test_failed_build_leaves_no_candidate(self):
        with patch.object(lib, "blender", return_value=None):
            with self.assertRaisesRegex(lib.AssetError, "source"):
                lib.build(self.spec)
        self.assertEqual(list((self.cache / "relay").iterdir()), [])

    def test_corrupt_selection_and_bad_arguments(self):
        self.pointer.parent.mkdir()
        self.pointer.write_text("[", encoding="utf-8")
        with patch("sys.stderr", io.StringIO()):
            self.assertEqual(lib.selection(self.spec)[0], lib.BUNDLED)
            self.assertEqual(main(["select", "relay", "../file"]), 1)
            self.assertEqual(main(["build", "../file"]), 1)
            self.assertEqual(main(["check", "unknown"]), 1)
        with self.assertRaises(lib.AssetError):
            lib.location(self.spec, "C:/test")
