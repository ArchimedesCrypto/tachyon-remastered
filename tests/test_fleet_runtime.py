"""Read installed 3DPK metadata in memory. Never save retail geometry or pixels."""
from collections import defaultdict
from hashlib import sha256
from importlib.util import find_spec
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest

from tachyon.archive import Region, directory, label, package
from tachyon.inventory import locate
from tests.test_renderer import HERE, INCLUDE, compile_fixture
from tools.glide import build, fleet_packs, media_pack, sources, ui_icons
from tools.lab import revisions
from tools.probe import compiler_environment
from tools.release import installer

# (exterior package, ship definition). PEGASUS is the Archangel.
RETAIL = {
    "poseidon": ("CLAW", "CLAWF"), "pegasus": ("BLADE", "BLADE"),
    "phoenix": ("PHOENIX", "PHOENIX"), "archangel": ("PEGASUS", "PEGASUS"),
    "cutlass": ("CUTLESS", "CUTLASS"), "battleaxe": ("MOHAWK", "MOHAWK"),
    "mace": ("MACE", "MACE"), "claymore": ("SCARAB", "SCARAB"),
    "warhammer": ("WARHAMMR", "WARHAMMR"),
}
CACHE = sources.ROOT / "sources" / sources.REVISION


def archive_path():
    try:
        path = locate() / "TACHYON.PFF"
    except FileNotFoundError:
        return None
    return path if path.is_file() else None


def tags(entry, limit, *, uploads=None):
    """Decode 8-bit PCX runs. Remap reserved colors to nearest ordinary RGB."""
    offset, = entry.fields(60, "I")
    count, = entry.fields(offset, "I")
    offset += 4
    result = {}
    for _ in range(count):
        name, palette, _, w, h, size = entry.fields(offset, "12sHHIII")
        offset += 28
        if palette != 256 or w*h > 65536:
            raise ValueError("Unsupported hull map")
        if not result:
            rgb = list(struct.iter_unpack("BBB", entry.read(offset+size, 768)))

            def nearest(i):
                return min(range(1, limit), key=lambda j: sum((x-y)**2 for x, y in zip(rgb[i], rgb[j])))

            table = bytes(i if i < limit else nearest(i) for i in range(256))
        runs = iter(entry.read(offset, size))
        pixels = bytearray()
        for value in runs:
            if value >= 192:
                pixels.extend([next(runs)] * (value-192))
            else:
                pixels.append(value)
            if len(pixels) > w*h:
                raise ValueError("Oversized hull texture")
        if len(pixels) != w*h:
            raise ValueError("Incomplete hull texture")
        tag = 14695981039346656037
        for value in pixels.translate(table):
            tag = ((tag ^ value) * 1099511628211) & 0xffffffffffffffff
        result[label(name)] = (tag, w, h)
        if uploads is not None:
            uploads[label(name)] = bytes(pixels.translate(table))
        offset += size + 768
    return result


def mesh(entry, limit):
    package(entry, detail=True)
    textures = tags(entry, limit)
    lod, = entry.fields(56, "I")
    block, = entry.fields(lod+4, "I")
    model, = entry.fields(block+12, "I")
    materials, vertices, triangles = entry.fields(model+44, "3I")
    surfaces, points, faces = entry.fields(model+68, "3I")
    result = defaultdict(list)
    for i in range(triangles):
        slot, *indices = entry.fields(model+faces+i*32+4, "4I")
        if slot % 28 or slot >= materials*28:
            raise ValueError("Invalid surface")
        name, flags = entry.fields(model+surfaces+slot, "12s10xH")
        if not label(name) or flags & 0x2000:  # skip glass placeholders and additive exhaust
            continue
        triangle = []
        for offset in indices:
            if offset % 44 or offset >= vertices*44:
                raise ValueError("Invalid vertex")
            x, y, z = entry.fields(model+points+offset, "3i")
            triangle.append((-x/65536, z/65536, -y/65536))
        result[textures[label(name)]].append(triangle)
    return result


def project(groups):
    # Known oblique pose. Feed screen coordinates through stdin only.
    center = [(min(axis)+max(axis))/2 for axis in zip(*(p for ts in groups.values() for t in ts for p in t))]

    def point(p):
        x, y, z = (a-b for a, b in zip(p, center))
        q = 1/(60 + .6*x - .8*z)
        return 320+686.21*(.8*x+.6*z)*q, 240-686.21*y*q, q, 1

    data = bytearray()
    batches = 0
    for key, triangles in groups.items():
        visible = []
        for triangle in triangles:
            a, b, c = map(point, triangle)
            if (b[0]-a[0])*(c[1]-a[1]) > (b[1]-a[1])*(c[0]-a[0]):
                visible.append(struct.pack("<12f", *a, *b, *c))
        if visible:
            data += struct.pack("<QIII", *key, len(visible)) + b"".join(visible)
            batches += 1
    return struct.pack("<I", batches) + data


def retail(path):
    with path.open("rb") as source:
        _, entries = directory(Region(source, path.name, 0, path.stat().st_size))
        for i, (pak, des) in enumerate(RETAIL.values()):
            if entries[des+".DES"].read(0, 4) != b"CBIN":
                raise ValueError("Missing ship definition")
            yield mesh(entries[pak+".PAK"], 218 if i < 4 else 216)


def driver_tags(name):
    return {int(tag, 16) for tag in re.findall(r"0x([\da-f]+)ULL\b", (INCLUDE/name).read_text(), re.I)}


class FleetRuntime(unittest.TestCase):
    def test_staging_and_disjoint_keys(self):
        self.assertEqual(list(RETAIL), list(fleet_packs.HULL_FILES))
        cpp = (INCLUDE/"airframe.cpp").read_text()
        for name in fleet_packs.HULL_FILES.values():
            self.assertIn(name, revisions.FILES)
            self.assertIn(name, cpp)
        existing = {tag for _, tag, _ in media_pack.SLOTS} | {media_pack.FINA_CLEAR}
        existing.update(tag for _, tag, _ in ui_icons.SLOTS)
        for table in ("deck", "map_keys", "terminal_keys", "frontend_keys", "sky_keys", "portrait_keys",
                      "encyclopedia_keys"):
            existing.update(driver_tags(table+".h"))
        self.assertEqual(len(existing), 1822)
        self.assertFalse(existing & driver_tags("fleet_hulls.h"))
        existing.update(driver_tags("sable.h"))
        existing.update(int(row.split(",")[1], 16) for row in
                        (INCLUDE.parents[1]/"art/surface-bindings.csv").read_text().splitlines()[1:])
        for i, group in enumerate(self.groups()):
            unique = {key[0] for key, mask in group.items() if mask == 1 << i}
            self.assertGreaterEqual(len(unique), 3)
            self.assertFalse(existing & unique)
            existing.update(unique)

    def groups(self):
        rows = re.findall(r"\{0x(\w+)ULL,(\d+),(\d+),0x(\w+)\}", (INCLUDE/"fleet_hulls.h").read_text())
        keys = {(int(tag, 16), int(w), int(h)): int(mask, 16) for tag, w, h, mask in rows}
        self.assertEqual(len(keys), len(rows))
        return [{k: m for k, m in keys.items() if m & (1 << i)} for i in range(len(RETAIL))]

    def test_retail_signatures(self):
        path = archive_path()
        if not path:
            self.skipTest("No local retail archive")
        with path.open("rb") as source:
            _, entries = directory(Region(source, path.name, 0, path.stat().st_size))
            orion = set(mesh(entries["ORION.PAK"], 218))
            mako = set(mesh(entries["WASP.PAK"], 234))
            self.assertIn("ORION.DES", entries)
            self.assertIn("WASPF.DES", entries)
            self.assertFalse(orion & mako)
        for i, (expected, actual) in enumerate(zip(self.groups(), retail(path), strict=True)):
            self.assertEqual(set(expected), set(actual))
            identifiers = {key for key, mask in expected.items() if mask == 1 << i}
            self.assertFalse(identifiers & (orion | mako))
            # The common engine surface belongs to Orion as well as two GalSpan hulls.
            self.assertEqual(set(actual) & orion, {(0xb7777635340881c3, 32, 32)} if i < 2 else set())

    @unittest.skipUnless(find_spec("PIL"), "Embedded maps require Pillow")
    def test_packets_and_native_draws(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            reader = work/("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE/"renderer/shape.cpp", reader)
            for study, name in fleet_packs.HULL_FILES.items():
                with self.subTest(study=study):
                    packet = fleet_packs.pack(study)
                    self.assertLessEqual(len(packet), revisions.MAX_COMPONENT)
                    installer.check_pack(name, memoryview(packet))
                    (work/name).write_bytes(packet)
                    del packet
                    # The reader flips the final byte and verifies rejection after each valid load.
                    subprocess.run([reader, name], cwd=work, capture_output=True, check=True, timeout=30)
            if os.name == "nt" and (CACHE/sources.ARCHIVE.name).exists():
                self.draw(work)

    def draw(self, work):
        for name, study in (("LabShape.pack", "kite"), ("LabSable.pack", "sable")):
            (work/name).write_bytes(fleet_packs.pack(study))
        sources.prepare(work, False)
        env = compiler_environment()
        exe = work/"fixture.exe"
        subprocess.run([
            shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
            "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
            "/Iplatform/windows", f"/I{INCLUDE}", str(HERE/"renderer/fleet_runtime.cpp"),
            str(INCLUDE/"drive.cpp"), str(INCLUDE/"scene.cpp"), f"/Fe:{exe}", "/link", *build.LIBRARIES,
        ], cwd=work, env=env, check=True, timeout=120)
        (work/"LabShape.kite").touch()
        path = archive_path()
        args = [exe, "replay"] if path else [exe]
        data = b"".join(map(project, retail(path))) if path else None
        subprocess.run(args, input=data, cwd=work, check=True, timeout=90)

    @unittest.skipUnless(os.name == "nt" and (CACHE/sources.ARCHIVE.name).exists(), "Requires cached x86 build inputs")
    def test_x86_driver(self):
        subprocess.run([sys.executable, "-m", "tools.glide", "build"], check=True, timeout=240)
        dll = build.load_build()[build.DRIVER]
        build.check_driver(dll)
        print("Verified x86 Glide2x.dll SHA-256", sha256(dll).hexdigest())
