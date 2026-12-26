import io
from pathlib import Path
from struct import pack_into
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from tools.glide import build, extension, sources, typeface


def library():
    data = bytearray(256)
    data[:2] = b"MZ"
    pack_into("<I", data, 60, 128)
    data[128:134] = b"PE\0\0\x4c\x01"
    pack_into("<HH", data, 150, 0x2000, 0x10B)
    return bytes(data)


class FlightFontTests(unittest.TestCase):
    @unittest.skipUnless((typeface.CACHE / typeface.FACE.name).is_file(), "Font cache not populated")
    def test_type_mask_has_padding_at_all_supported_cells(self):
        data = typeface.FACE.read(typeface.CACHE, False)
        mask, bounds = typeface.rasterize(data)
        self.assertEqual((mask.size, mask.mode, len(bounds)), ((1024, 512), "L", 128))
        for n, box in enumerate(bounds):
            if not 33 <= n <= 126:
                self.assertEqual(box, (0, 0, 0, 0))
            else:
                self.assertTrue(2 <= box[0] < box[2] <= 62)
                self.assertTrue(2 <= box[1] < box[3] <= 62)
        self.assertLess(bounds[ord("A")][1], typeface.BASELINE)
        self.assertGreater(bounds[ord("g")][3], typeface.BASELINE)
        self.assertNotEqual(bounds[ord("1")], bounds[ord("8")])


def archive(extra=None, link=False):
    items = [
        "LICENSE",
        "OpenGLid.ini",
        "Glide.cpp",
        "platform/windows/window.cpp",
        "../away.h",
        "other.sh",
    ]
    if extra:
        items.append(extra)
    out = io.BytesIO()
    with tarfile.open(mode="w:gz", fileobj=out) as stream:
        for name in items:
            item = tarfile.TarInfo(f"openglide-{sources.REVISION}/{name}")
            if link and extra == name:
                item.type = tarfile.SYMTYPE
                item.linkname = "../away.h"
            item.size = 2
            stream.addfile(item, io.BytesIO(b"OK"))
    return out.getvalue()


class GlideTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_sources_stay_offline_until_requested_and_are_always_checked(self):
        data = b"expected"
        item = sources.Source("GL/one.h", "https://example.invalid", len(data), build.digest(data))
        with patch("tools.glide.sources.urlopen") as fetch:
            with self.assertRaisesRegex(FileNotFoundError, "--fetch"):
                item.read(self.root, False)
            fetch.assert_not_called()
            fetch.return_value = io.BytesIO(data + b"x")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                item.read(self.root, True)
            self.assertFalse((self.root / item.name).exists())
            fetch.return_value = io.BytesIO(data)
            self.assertEqual(item.read(self.root, True), data)
            self.assertEqual(item.read(self.root, False), data)
            (self.root / item.name).write_bytes(b"tampered")
            with self.assertRaisesRegex(ValueError, "mismatch"):
                item.read(self.root, True)
            self.assertEqual(fetch.call_count, 2)

    def test_unpack_allowlist_and_regular_files(self):
        sources.unpack(archive(), self.root / "stage")
        self.assertFalse((self.root / "away.h").exists())
        self.assertFalse((self.root / "stage" / "other.sh").exists())
        self.assertEqual((self.root / "stage" / "Glide.cpp").read_bytes(), b"OK")
        with self.assertRaisesRegex(ValueError, "Unexpected source"):
            sources.unpack(archive("glide.cpp"), self.root / "case")
        with self.assertRaisesRegex(ValueError, "Unexpected source"):
            sources.unpack(archive("bad.h", True), self.root / "links")

    def test_x86_driver_and_config(self):
        build.check_driver(library())
        for bad in (
            b"",
            library()[:150],
            library().replace(b"\x4c\x01", b"\x64\x86"),
            library().replace(b"\x00\x20", b"\x00\x00"),
        ):
            with self.assertRaises(ValueError):
                build.check_driver(bad)
        ini = b"[Options]\r\nInitFullScreen=0\r\n"
        self.assertIn(b"InitFullScreen=1\r\nResolution=2880.0\r\n", build.settings(ini, True))
        self.assertIn(b"Resolution=0.0", build.settings(ini, False))
        with self.assertRaises(ValueError):
            build.settings(ini + b"Resolution=3", False)

    def test_submissions_use_the_current_triangles_blend_state(self):
        start = "void RenderDrawTriangles( void )"
        state = "if ( OpenGL.Blend ) glEnable( GL_BLEND ); else glDisable( GL_BLEND );"
        checks = "placement::collectLight(); placement::batch();"
        end = "// Alpha Fix"
        extension.verify_triangle_order(start + state + checks + end)
        for wrong in (
            checks + state + end,
            state + end + checks,
            state + checks,
            checks + end,
            checks + state + checks + end,
        ):
            with self.assertRaisesRegex(ValueError, "blend order"):
                extension.verify_triangle_order(start + wrong)

    def test_integration_requires_an_unambiguous_pinned_source(self):
        self.assertEqual(extension.substitute("start end", "end", "new"), "start new")
        for text in ("start", "start end end"):
            with self.assertRaisesRegex(ValueError, "Unexpected OpenGLide"):
                extension.substitute(text, "end", "new")

    def test_sampler_patch_keeps_upload_and_selection_outside_cache_guard(self):
        cache = sources.ROOT / "sources" / sources.REVISION
        if not (cache / sources.ARCHIVE.name).is_file():
            self.skipTest("OpenGLide cache not populated")
        stage = self.root / "source"
        sources.unpack(sources.ARCHIVE.read(cache, False), stage)
        extension.integrate(stage)
        source = (stage / "PGTexture.cpp").read_text("latin1")
        body = source.split("bool PGTexture::MakeReady( void )", 1)[1]
        upload, updates = body.split("if (record &&", 1)
        guarded, after = updates.split("    }\n    materials::select(texNum);", 1)
        self.assertIn("if (record)", upload)
        self.assertIn("materials::upload(", upload)
        self.assertIn("record->sampling.update(", guarded)
        for name in ("WRAP_S", "WRAP_T", "MIN_FILTER", "MAG_FILTER"):
            self.assertEqual(upload.count("GL_TEXTURE_" + name), 2)
            self.assertEqual(guarded.count("GL_TEXTURE_" + name), 2)
        self.assertTrue(after.lstrip().startswith("return use_two_textures;"))

    def test_combat_shader_is_a_verified_build_input(self):
        header = self.root / "impacts.h"
        with patch.object(extension, "HERE", self.root), patch.object(extension, "revision", return_value={}):
            with self.assertRaises(FileNotFoundError):
                build.renderer_revision()
            header.write_bytes(b"shader source")
            inputs = build.renderer_revision()
            self.assertEqual(inputs["impacts.h"], build.digest(header.read_bytes()))
            header.write_bytes(b"changed")
            self.assertNotEqual(inputs, build.renderer_revision())

    def test_staging_and_failure_preserve_selected_build(self):
        def prepare(path, fetch):
            path.mkdir()
            (path / build.SETTINGS).write_bytes(b"test")
            (path / "LICENSE").write_bytes(b"example")

        def compile_ok(path):
            (path / build.DRIVER).write_bytes(library())
            return ["example"]

        with (
            patch.object(build, "ROOT", self.root),
            patch.object(build, "prepare", prepare),
            patch.object(build, "compile_library", side_effect=compile_ok) as compiler,
        ):
            folder = build.build()
            self.assertEqual(build.build(), folder)
            compiler.side_effect = RuntimeError("unit")
            with self.assertRaises(RuntimeError):
                build.build()
            self.assertEqual(build.load_build()[build.DRIVER], library())
            self.assertEqual(build.load_build(playback=True)[build.DRIVER], library())
            self.assertEqual(build.promote(), folder.name)
            self.assertEqual(build.promote(), folder.name)
            with patch.object(extension, "revision", return_value={}):
                with self.assertRaisesRegex(ValueError, "Rebuild"):
                    build.load_build()
                self.assertEqual(build.load_build(playback=True)[build.DRIVER], library())
                with self.assertRaisesRegex(ValueError, "Rebuild"):
                    build.promote()
            shader = folder / "playback-inputs/impacts.h"
            self.assertEqual(shader.read_bytes(), (extension.HERE / "impacts.h").read_bytes())
            shader.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Rebuild"):
                build.load_build(playback=True)
            shader.write_bytes((extension.HERE / "impacts.h").read_bytes())
            (folder / "playback-inputs/extension.py").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Rebuild"):
                build.load_build(playback=True)
            with self.assertRaises(ValueError):
                build.load_build("../other")
            (folder / build.DRIVER).write_bytes(library() + b"changed")
            with self.assertRaisesRegex(ValueError, "contents"):
                build.load_build()
            (folder / "build.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "record"):
                build.load_build()
