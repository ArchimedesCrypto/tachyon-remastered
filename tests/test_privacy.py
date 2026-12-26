import gzip
import importlib.util
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools.studio import scrub


class Privacy(unittest.TestCase):
    def test_private_and_retail_paths(self):
        for token in ("Users", "home", "App" + "Data", ".t3/" + "worktrees"):
            for separator in ("/", "\\", "\\\\"):
                data = separator.join(("C:", token, "test")).encode()
                self.assertIn("user path", scrub.findings(Path("file.cpp"), data))
        for path in ("art/recipe.json", "assets/a.bin", "a.glb", "a.blend"):
            for data in (b"TACHYON.PFF", b"SteamApps" + b"/common/game"):
                self.assertIn("retail path", scrub.findings(Path(path), data))
        self.assertFalse(
            list(scrub.findings(Path("docs/setup.md"), b"Check TACHYON.PFF"))
        )

    def test_tracked_private_files(self):
        for suffix in scrub.RETAIL:
            self.assertEqual(
                list(scrub.findings(Path(".local/game" + suffix.upper()), b"")),
                ["private directory", "retail binary"],
            )

    def test_gzip_and_redaction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.blend"
            data = b"C:" + b"\\Users" + b"\\private-name"
            path.write_bytes(gzip.compress(data))
            self.assertEqual(scrub.contents(path), data)
            with (
                patch.object(
                    scrub.subprocess, "check_output", return_value=b"example.blend\0"
                ),
                patch.object(
                    scrub,
                    "blender",
                    return_value=[["unpacked texture", "linked library"]],
                ),
                patch("sys.stdout", new_callable=io.StringIO) as output,
            ):
                self.assertTrue(scrub.audit(Path(tmp)))
                self.assertIn("3 findings", output.getvalue())
                self.assertNotIn("private-name", output.getvalue())

    def test_failed_clean_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.blend"
            path.write_bytes(b"original")
            with patch.object(scrub, "blender", return_value=[["linked library"]]):
                with self.assertRaises(ValueError):
                    scrub.clean(path)
            self.assertEqual(path.read_bytes(), b"original")

    def test_clean_temporary_copy(self):
        try:
            scrub.blender_path()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        if not importlib.util.find_spec("zstandard"):
            self.skipTest("Install zstandard to inspect compressed Blender output")
        original = scrub.ROOT / "assets/studies/kite/r01/source.blend"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(shutil.copyfile(original, Path(tmp) / original.name))
            scrub.clean(path)
            self.assertTrue(scrub.contents(path).startswith(b"BLENDER"))
            self.assertFalse(list(scrub.findings(path, scrub.contents(path))))
            self.assertEqual(list(path.parent.iterdir()), [path])

            # Exercise an actual external dependency. The shortened path must
            # also erase the unused tail of Blender's fixed-size filepath field.
            external = Path(tmp) / ("App" + "Data") / "texture.png"
            external.parent.mkdir()
            script = f"""
import bpy
image = bpy.data.images.new("Test", width=4, height=4)
image.filepath_raw = {str(external)!r}
image.file_format = "PNG"
image.save()
bpy.data.images.remove(image)
image = bpy.data.images.load({str(external)!r})
image.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath={str(path)!r}, compress=True)
"""
            subprocess.run(
                [
                    scrub.blender_path(),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python-expr",
                    script,
                ],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            self.assertEqual(scrub.blender([path]), [["unpacked texture"]])
            scrub.clean(path)
            self.assertNotIn(b"app" + b"data", scrub.contents(path).lower())
            self.assertEqual(scrub.blender([path]), [[]])
