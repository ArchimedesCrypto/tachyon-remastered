"""Wide cockpit packets and the driver's 16:9 pass.

On Windows run python -m tests.test_wide_cockpit_runtime --preview for private 4K composites.
"""

from hashlib import sha256
from importlib.util import find_spec
from io import BytesIO
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tarfile import TarFile
import tempfile
from unittest import TestCase, main, skipUnless
from unittest.mock import Mock, patch
from zlib import crc32

from tests.test_renderer import HERE, INCLUDE, compile_fixture
from tools.glide import budget, cabin, rooms, typeface
from tools.lab import revisions, session
from tools.probe import compiler_environment

ROOT = HERE.parent
PREVIEW = ROOT / ".local/wide-cockpit-preview"
CAB1 = {
    "LabCabin.pack": (cabin.SOURCE, "2f01b1ea220696b7ce2755e43d419198b3a81b9bbf62a6a47b82d593b5a894af"),
    "LabSableCabin.pack": (cabin.SABLE, "bb149ef33bf8c8d2c29fb371e08f5614ae561a6fe83823effb4c5003f7571a27"),
}
# Recorded from the packer before the wide formats existed.
CAB2 = {
    "LabPhoenixCabin.pack": "76f61c9ba89cc0f282420f0d0143656822dab8bb038ad562ba3ea325ce4ea518",
    "LabMaceCabin.pack": "9f3bd53285848b538afed1ae762748bfd83e7e3c4d144e5a91da50dbbbcbb198",
    "LabWarhammerCabin.pack": "cdbfed439e22289c7a1891e1c7e27bc155a0a948f0864c1370b2b2d25e2dea2f",
    "LabPoseidonCabin.pack": "cbb0d4123728b7258c5bb0aabf96e14f26944b00b23fb92106d5b976904e44ce",
    "LabPegasusCabin.pack": "2caed0c8263c8c2ebc792cb4bfccc391f4c3fbcff19466fa20944d9283d77c4c",
    "LabArchangelCabin.pack": "fc0be50dc466c6ede0e74f1adedfbd716da5b3b1e842491a0bf187941b8cd417",
    "LabCutlassCabin.pack": "8c478b72544c128d5ea92c4dfc01f16df81d78fe65870669ce6fefd31f583611",
    "LabBattleaxeCabin.pack": "c24b3d429f78383ea3a11332fd1a7c3c526b101fa0500a174076a56f99b1f866",
    "LabClaymoreCabin.pack": "ffe64c89936204bbb10967bb48140dfe5777df9db8e35a60f501c797eecbdf6e",
}


ROSTER = (
    ("ORN_VC", "ORION", "CORN65"), ("WASPCPIT", "WASP", "OCPGLAS"),
    ("PHOXCPIT", "PHOENIX", "OCPGLAS"), ("MACECPIT", "MACE", "IGLASFNT"),
    ("WHCPIT", "WARHAMMR", "IREFFRNT"), ("CLAW_VC", "CLAW", "DCLAWVC4"),
    ("BL_CPIT", "BLADE", "KBLGLASS"), ("PEGAS_VC", "PEGASUS", "CPGLASS"),
    ("CUT_CAN", "CUTLESS", "IREF02"), ("MHCPIT", "MOHAWK", "IGBTSIDH"),
    ("SCB_C", "SCARAB", "ITOPGLSH"),
)


def project(points, faces, dx, dy):
    """Clip each camera-space triangle before dividing by depth."""
    import math
    import numpy as np

    focal = 320 / math.tan(math.radians(25))
    x, y, z = points.T
    homogeneous = np.column_stack((focal*x + (319.5+dx)*z, -focal*y + (239.5+dy)*z, z))
    for face in faces:
        poly = list(homogeneous[face])
        for axis, limit, sign in ((0, 1, 1), (0, 639, -1), (1, 1, 1), (1, 479, -1)):
            if not poly:
                break
            clipped = []
            a = poly[-1]
            da = sign * (a[axis] - limit*a[2])
            for b in poly:
                db = sign * (b[axis] - limit*b[2])
                if (da < 0) != (db < 0):
                    clipped.append(a + (b-a)*(da/(da-db)))
                if db >= 0:
                    clipped.append(b)
                a, da = b, db
            poly = clipped
        projected = [(*v[:2]/v[2], 1/v[2]) for v in poly if v[2] > 0]
        for i in range(2, len(projected)):
            a, b, c = projected[0], projected[i-1], projected[i]
            # OpenGLide W-buffer, PrecisionFix off. Only A triggers the
            # whole-triangle clamp, so B and C can retain depths above 1.
            depth = (1, 1, 1) if a[2] > 1 else (a[2], b[2], c[2])
            yield (*a[:2], *b[:2], *c[:2], *depth)


def palette_hash(rgb, brightness):
    delta = brightness//2 - 64
    lut = [i + (-1 if delta < 0 else 1)*((round((255*i)**.5)-i)*abs(delta)//128)
           for i in range(256)]
    value = 0
    for r, g, b in zip(*[iter(rgb)]*3):
        word = 0xff000000 | lut[r] << 16 | lut[g] << 8 | lut[b]
        value = (((value << 5) | (value >> 27)) + word) & 0xffffffff
    return value


def retail_batches(entries, ship, brightness, sway):
    from tools.glide.combat_vfx_keys import planes, fnv
    from tools.glide.world_packs import textures
    from tools.studio.ocf_probe import model

    cabin_name, hull, window = ROSTER[ship]
    entry = entries[cabin_name + ".PAK"]
    camera = model(entries[hull + ".PAK"], {})[1][0]
    keys = {name: (fnv(data), w, h, palette_hash(rgb, brightness))
            for name, w, h, data, rgb in planes(entry)}
    # Also exercise the reserved-colour remaps seen in the Orion survey.
    if sway:
        for name, (tag, w, h) in sorted(textures(entry, per_texture=True)):
            name = name.decode().split(".")[0]
            old = keys[name]
            if tag != old[0]:
                keys[name] = tag, w, h, old[3]
    batches = []
    # Queue order is stable within a priority. Only delayed opaque and
    # Orion's 0x2108 window wait for priority 2, including across meshes.
    for vertices, _, faces, ids, materials in model(entry, {})[0]:
        for i, (name, alpha, _, flags) in enumerate(materials):
            name = name.decode().split(".")[0]
            shift = (.46, -34.06) if sway else (0, 0)
            mesh = list(project(vertices-camera, faces[ids == i], *shift))
            # Above-roof panes clip entirely in a level view. Inject their
            # real triangles from a raised view to exercise reordered panes.
            if not mesh and alpha and name != window:
                mesh = list(project(vertices-camera, faces[ids == i], 0, 80))
            if mesh:
                phase = 3 if name == "OCPITPAN" else 2 if name == window else int(bool(alpha))
                priority = {0x0008: 1, 0x3108: 1, 0x0808: 2, 0x2108: 2}[flags]
                batches.append((priority, (phase, name, keys[name], mesh)))
    return [batch for _, batch in sorted(batches, key=lambda pair: pair[0])]


def wide_mace(path, image=None):
    """A stand-in with solid wings, so this works before a ship has its wide render."""
    from PIL import Image

    plate = Image.new("RGBA", (3840, 2160), (70, 80, 90, 255))
    plate.paste(image or cabin.inspect(cabin.MACE), (480, 0))
    plate.save(path, compress_level=1)
    return plate


@skipUnless(find_spec("PIL"), "Install Pillow to pack cockpit renders")
class WidePackets(TestCase):
    def test_centered_packets_are_unchanged(self):
        for path, digest in CAB1.values():
            self.assertEqual(sha256(cabin.pack(path)).hexdigest(), digest)
        self.assertEqual(CAB2.keys(), cabin.FULL_PACKS.keys())
        for name, path in cabin.FULL_PACKS.items():
            with self.subTest(name):
                self.assertEqual(sha256(cabin.pack_full(path)).hexdigest(), CAB2[name])

    def test_cab3_round_trip(self):
        from PIL import Image

        self.assertEqual(cabin.pack_wide(), cabin.pack_named("LabCabinWide.pack"))
        for name, path in cabin.WIDE_PACKS.items():
            with self.subTest(name):
                packet = cabin.pack_named(name)
                pixels = packet[cabin.HEADER.size :]
                self.assertEqual(
                    cabin.HEADER.unpack_from(packet), (b"CAB3", 3840, 2160, 216, 1404, crc32(pixels))
                )
                self.assertEqual(len(pixels), 14_929_920)
                with Image.open(path) as image:
                    roof, deck = image.crop((0, 0, 3840, 216)), image.crop((0, 1404, 3840, 2160))
                    self.assertEqual(pixels, roof.tobytes() + deck.tobytes())

    def test_cab4_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forward.png"
            plate = wide_mace(path)
            packet = cabin.pack_wide_full(path, cabin.MACE)
            pixels = packet[cabin.HEADER.size :]
            self.assertEqual(
                cabin.HEADER.unpack_from(packet), (b"CAB4", 3840, 2160, 0, 2160, crc32(pixels))
            )
            self.assertEqual(pixels, plate.tobytes())
            self.assertLess(len(packet), revisions.MAX_COMPONENT)
            # The centered columns still have to agree with the original openings.
            for point, color, error in (
                ((1920, 1080), (255, 0, 0, 1), "open window"),
                ((1920, 1980), (90, 80, 70, 254), "gap"),
            ):
                damaged = plate.copy()
                damaged.putpixel(point, color)
                damaged.save(path, compress_level=1)
                with self.assertRaisesRegex(ValueError, error):
                    cabin.pack_wide_full(path, cabin.MACE)

    def test_formats_refuse_each_other(self):
        for call in (cabin.pack, cabin.inspect):
            with self.assertRaisesRegex(ValueError, "2880 by 2160"):
                call(cabin.wide(cabin.SOURCE))
        for call in (cabin.pack_wide, lambda path: cabin.pack_wide_full(path, cabin.MACE)):
            with self.assertRaisesRegex(ValueError, "3840 by 2160"):
                call(cabin.SOURCE)

    def test_every_wide_render_on_disk_packs(self):
        names = cabin.wide_names()
        self.assertLessEqual(cabin.WIDE_PACKS.keys(), set(names))
        for name in names:
            with self.subTest(name):
                packet = cabin.pack_named(name)
                magic = b"CAB3" if name in cabin.WIDE_PACKS else b"CAB4"
                self.assertEqual(packet[:4], magic)
                self.assertEqual(cabin.HEADER.unpack_from(packet)[-1], crc32(packet[24:]))


class RetailCockpits(TestCase):
    @skipUnless(find_spec("numpy"), "Retail projection requires NumPy")
    def test_projected_depths(self):
        from tools.studio.ocf_probe import model, retail

        # Camera 0, level and pitched replay, plus all four corners of
        # Drift::fit's XY envelope. Values are after the first-vertex clamp.
        ranges = (
            (1, 1), (1, 1), (.804093, 1.192681), (.369186, 1.109069),
            (.726700, 1.228393), (.739158, 1), (.594501, 1.038721),
            (.437449, 1.104601), (.903982, 1.733802), (1, 1), (.505913, 1.279001),
        )
        shifts = [(0, 0), (.46, -34.06)] + [
            (x, y) for x in (-48.75, 48.75) for y in (-34.75, 34.75)
        ]
        self.assertEqual(len(ranges), len(ROSTER))
        try:
            with retail() as entries:
                for (ship, hull, _), (low, high) in zip(ROSTER, ranges):
                    with self.subTest(ship):
                        camera = model(entries[hull + ".PAK"], {})[1][0]
                        depths = [z for vertices, _, faces, _, _ in model(entries[ship + ".PAK"], {})[0]
                                  for shift in shifts for tri in project(vertices-camera, faces, *shift)
                                  for z in tri[6:]]
                        self.assertAlmostEqual(min(depths), low, places=6)
                        self.assertAlmostEqual(max(depths), high, places=6)
        except FileNotFoundError as exc:
            self.skipTest(str(exc))

    @skipUnless(find_spec("numpy"), "Retail mesh inspection requires NumPy")
    def test_material_inventory(self):
        from tools.glide.world_packs import textures
        from tools.studio.ocf_probe import retail

        table = (INCLUDE / "pillars.h").read_text("utf8")
        try:
            with retail() as entries:
                for index, (ship, _, window) in enumerate(ROSTER):
                    with self.subTest(ship):
                        rows = [line for line in table.splitlines()
                                if line.startswith("    {" + str(index) + ",0x")]
                        entry = entries[ship + ".PAK"]
                        for name, (tag, w, h) in textures(entry, per_texture=True):
                            name = name.decode().split(".")[0]
                            self.assertTrue(any(
                                line.endswith("// " + name) and f"0x{tag:016x}ULL" in line
                                and f",{w},{h}," in line and (",Glazing," in line) == (name == window)
                                for line in rows
                            ), (ship, name, hex(tag)))
        except FileNotFoundError as exc:
            self.skipTest(str(exc))


class WideStaging(TestCase):
    def test_registry_matches_the_driver(self):
        self.assertEqual(len(cabin.WIDE_FULL_PACKS), 9)
        table = (INCLUDE / "pillars.h").read_text("utf8")
        pairs = dict(re.findall(r'\{"(Lab\w+\.pack)","(Lab\w+\.pack)"', table))
        self.assertEqual(pairs.keys(), cabin.FULL_PACKS.keys())
        for name, centered in cabin.FULL_PACKS.items():
            self.assertEqual(cabin.WIDE_FULL_PACKS[pairs[name]], centered.parent / "wide/forward.png")
        driver = (INCLUDE / "canopy.cpp").read_text("utf8")
        for name in cabin.WIDE_PACKS:
            self.assertIn(f'"{name}"', driver)
        self.assertNotRegex(driver, r"OpenGL\.Z(?:Near|Far)")

    def test_absent_renders_are_skipped(self):
        with tempfile.TemporaryDirectory() as directory:
            present = Path(directory) / "forward.png"
            present.touch()
            absent = Path(directory) / "absent.png"
            registry = {name: absent for name in cabin.WIDE_FULL_PACKS}
            with patch.object(cabin, "WIDE_FULL_PACKS", registry):
                self.assertEqual(cabin.wide_names(), tuple(cabin.WIDE_PACKS))
                registry["LabMaceCabinWide.pack"] = present
                self.assertEqual(cabin.wide_names(), (*cabin.WIDE_PACKS, "LabMaceCabinWide.pack"))
                self.assertEqual(revisions.files(True)[-1], "LabMaceCabinWide.pack")
                self.assertEqual(revisions.files(False), revisions.FILES)

    def test_refresh_is_opt_in(self):
        self.assertFalse([name for name in revisions.FILES if "Wide" in name])
        records = [(name, b"center") for name in revisions.FILES]
        with (
            patch.object(rooms, "pack", return_value=b"room"),
            patch.object(cabin, "pack_named", side_effect=str.encode) as pack,
        ):
            revisions.bundle(records)
            pack.assert_not_called()
            data, _ = revisions.bundle(records, widescreen=True)
        with TarFile(fileobj=BytesIO(data)) as archive:
            self.assertEqual(tuple(archive.getnames()), revisions.files(True))
            for name in cabin.wide_names():
                self.assertEqual(archive.extractfile(name).read(), name.encode())

    def test_new_desktop_keeps_centered_cockpit_for_an_invalid_render(self):
        desk = Mock()

        def pack(name):
            if name == "LabCabinWide.pack":
                raise ValueError("invalid image")
            return b"wide"

        with patch.object(cabin, "pack_named", pack), patch("builtins.print"):
            session.Desktop.stage_wide_cabins(desk)
        staged = [call.args[-1].split()[-1] for call in desk.run.call_args_list]
        self.assertEqual(staged, list(cabin.wide_names()[1:]))

    def test_address_space_with_every_wide_cockpit(self):
        sizes = {name: 1 for name in revisions.FILES}
        banded, whole = 24 + 4 * 2880 * 972, revisions.FULL_CABIN_SIZE
        sizes |= {name: banded for name in CAB1} | {name: whole for name in cabin.FULL_PACKS}
        sizes |= {f"LabWideRoom{i}.pack": 1 for i in rooms.WIDE_ROOMS}
        _, before, _ = budget.budget(sizes, 1, 3840)
        wide = {name: 24 + 4 * 3840 * 972 for name in cabin.WIDE_PACKS}
        wide |= {name: 24 + 4 * 3840 * 2160 for name in cabin.WIDE_FULL_PACKS}
        _, after, _ = budget.budget(sizes | wide, 1, 3840)
        # One cockpit is retained, with a second while a new ship loads.
        self.assertEqual(after, before - 2 * banded - 9 * whole + 2 * (24 + 4 * 3840 * 2160))
        with self.assertRaises(ValueError):
            budget.budget({k: v for k, v in (sizes | wide).items() if "WideRoom" not in k}, 1, 2880)


@skipUnless(find_spec("PIL"), "Install Pillow to pack cockpit renders")
class WideDriver(TestCase):
    """Compile and run the production canopy.cpp."""

    @classmethod
    def setUpClass(cls):
        work = tempfile.TemporaryDirectory()
        cls.addClassCleanup(work.cleanup)
        cls.root = Path(work.name)
        shutil.copyfile(INCLUDE / "canopy.cpp", cls.root / "canopy.cpp")
        shutil.copyfile(HERE / "renderer/cockpit.h", cls.root / "cockpit.h")
        for name in ("scene.h", "GLRender.h"):
            (cls.root / name).touch()
        fixture = cls.root / "main.cpp"
        # The shared recording fixture predates pack residency across masked
        # views. Replace its two centered-pack expectations with pass-through
        # checks while keeping the original state and texture assertions.
        source = (HERE / "renderer/cockpit.cpp").read_text()
        masked = "check(0,std::atoi(argv[3]) ? 2880 : 0);"
        assert source.count(masked) == 2
        fixture.write_text(source.replace(masked, """
            {
                const auto texture=canopy::wideFront.texture;
                check(0,0);
                assert(canopy::wideFront.texture==texture);
                if (texture) assert(glIsTexture(texture) && !canopy::front.tried);
            }
        """))
        cls.exe = cls.root / ("cockpit.exe" if os.name == "nt" else "cockpit")
        with patch.dict(os.environ, {"CL": "/O2"}):
            compile_fixture(fixture, cls.exe)
        plate = cls.root / "wide.png"
        wide_mace(plate)
        cls.centered = {
            "LabCabin.pack": cabin.pack(),
            "LabSableCabin.pack": cabin.pack(cabin.SABLE),
            "LabMaceCabin.pack": cabin.pack_full(cabin.MACE),
        }
        cls.wide = {
            **{name: cabin.pack_named(name) for name in cabin.WIDE_PACKS},
            "LabMaceCabinWide.pack": cabin.pack_wide_full(plate, cabin.MACE),
        }

    def setUp(self):
        for name, data in (self.centered | self.wide).items():
            (self.root / name).write_bytes(data)

    def fly(self, *widths, wide=True, reject=0):
        run = subprocess.run(
            [str(self.exe), str(int(wide)), str(reject), *map(str, widths)],
            cwd=self.root, capture_output=True, timeout=60,
        )
        self.assertEqual(run.returncode, 0, (run.stdout + run.stderr).decode(errors="replace"))
        return run.stdout.decode()

    def test_wide_cockpits_cover_the_drawable_and_restore_the_safe_area(self):
        log = self.fly(3840, 3840, 3840)
        for name in self.wide:
            self.assertIn(f"forward image ready ({name})", log)

    def test_centered_mode_never_opens_a_wide_packet(self):
        self.fly(2880, 2880, 2880, wide=False)

    def test_missing_packets_fall_back_one_at_a_time(self):
        for i, name in enumerate(self.wide):
            with self.subTest(name):
                self.setUp()
                (self.root / name).unlink()
                widths = [3840] * 3
                widths[i] = 2880
                self.assertIn(f"centered, no valid wide image ({name})", self.fly(*widths))

    def test_damaged_packets_fall_back(self):
        centered = dict(zip(self.wide, self.centered.values(), strict=True))
        for kind, damage in {
            "pixel": lambda data, _: data[:24] + bytes([data[24] ^ 1]) + data[25:],
            "checksum": lambda data, _: data[:20] + bytes([data[20] ^ 1]) + data[21:],
            "width": lambda data, _: data[:4] + bytes([data[4] ^ 1]) + data[5:],
            "row": lambda data, _: data[:12] + bytes([data[12] ^ 1]) + data[13:],
            "truncated": lambda data, _: data[:-1],
            "trailing": lambda data, _: data + b"x",
            "empty": lambda data, _: b"",
            "centered bytes": lambda _, original: original,
        }.items():
            with self.subTest(kind):
                for name, data in self.wide.items():
                    (self.root / name).write_bytes(damage(data, centered[name]))
                self.fly(2880, 2880, 2880)

    def test_failed_upload_falls_back(self):
        self.fly(2880, 2880, 2880, reject=3840)
        self.fly(0, 0, 0, reject=2880)

    def test_wide_packet_stands_alone_and_no_packet_keeps_the_game(self):
        for name in self.wide:
            (self.root / name).unlink()
        (self.root / "LabCabin.pack").write_bytes(b"CAB1")
        self.fly(0, 2880, 2880)


GLOGL = """#pragma once
#define NOMINMAX
#include <windows.h>
#include <GL/gl.h>
#include <cstdarg>
#include <cstdlib>
#undef near
#undef far
#define GR_DEPTHBUFFER_WBUFFER 2
#define GR_ORIGIN_UPPER_LEFT 0
struct OpenGLState { int WindowWidth, WindowHeight; bool Texture, Blend; };
extern OpenGLState OpenGL;
struct GlideStruct {
    int WindowWidth=640, WindowHeight=480;
    struct { int DepthBufferMode=2, OriginInformation=0; bool DepthBufferWritting=true; } State;
};
extern GlideStruct Glide;
void GlideMsg(const char*,...);
"""
GLRENDER = """#pragma once
struct TColorStruct { float ar,ag,ab,aa,br,bg,bb,ba,cr,cg,cb,ca; };
struct TVertexStruct { float ax,ay,az,aw,bx,by,bz,bw,cx,cy,cz,cw; };
struct TTextureStruct { float as,at,aq,aoow,bs,bt,bq,boow,cs,ct,cq,coow; };
struct RenderStruct { TColorStruct* TColor; };
extern RenderStruct OGLRender;
"""


def previews():
    from PIL import Image, ImageChops

    from tools.glide.sources import HEADERS, REVISION, ROOT as CACHE

    env = compiler_environment()
    PREVIEW.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for header in HEADERS:
            path = work / header.name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(header.read(CACHE / "sources" / REVISION, False))
        (work / "GlOgl.h").write_text(GLOGL, encoding="ascii")
        (work / "GLRender.h").write_text(GLRENDER, encoding="ascii")
        typeface.embed(work)
        for name, (path, _) in CAB1.items():
            (work / name).write_bytes(cabin.pack(path))
        for name in cabin.WIDE_PACKS:
            (work / name).write_bytes(cabin.pack_named(name))
        exe = work / "preview.exe"
        subprocess.run(
            [
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/std:c++17", "/EHsc", "/O2", "/W2",
                "/D_CRT_SECURE_NO_WARNINGS", f"/I{work}", f"/I{INCLUDE}",
                str(HERE / "renderer/cockpit_preview.cpp"),
                *(str(INCLUDE / name) for name in ("canopy.cpp", "scene.cpp", "dials.cpp", "lettering.cpp")),
                f"/Fe{exe}", "opengl32.lib", "gdi32.lib", "user32.lib",
            ],
            env=env, cwd=work, check=True, timeout=120,
        )

        def render(ship, wide, instruments):
            subprocess.run([str(exe), "frame", *(str(int(v)) for v in (ship, wide, instruments))],
                           cwd=work, check=True, timeout=60)
            raw = (work / "frame.raw").read_bytes()
            return Image.frombytes("RGB", (3840, 2160), raw, "raw", "RGB", 0, -1)

        for ship, (name, path) in enumerate(zip(("orion", "mako"), cabin.WIDE_PACKS.values())):
            full, bare = render(ship, True, True), render(ship, True, False)
            centered = render(ship, False, True).crop((0, 0, 2880, 2160))
            full.save(PREVIEW / f"{name}-wide-3840x2160.png")
            centered.save(PREVIEW / f"{name}-centered-2880x2160.png")
            # All instruments stay in the safe area, at the pixels of the centered mode.
            box = ImageChops.difference(full, bare).getbbox()
            print(name, "instruments", box)
            assert 480 <= box[0] < box[2] <= 3360 and box[3] <= 2160
            hud = ImageChops.difference(centered, render(ship, False, False).crop((0, 0, 2880, 2160)))
            assert hud.getbbox() == (box[0] - 480, box[1], box[2] - 480, box[3])
            # Opaque cabin pixels reproduce the render across the joints, without scaling or a dim edge.
            with Image.open(path) as source:
                solid = source.getchannel("A").point(lambda value: 255 * (value == 255))
                change = ImageChops.difference(bare, source.convert("RGB"))
            change.paste((0, 0, 0), mask=ImageChops.invert(solid))
            print(name, "largest cabin error", change.getextrema())
            assert max(high for _, high in change.getextrema()) <= 2
            for x in (0, 3360):
                assert bare.crop((x, 216, x + 480, 1404)).getbbox() is None


if __name__ == "__main__":
    if sys.argv[1:] == ["--preview"]:
        previews()
    else:
        main()
