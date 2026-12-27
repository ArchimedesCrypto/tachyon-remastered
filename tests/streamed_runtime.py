"""Exercise tagged plate packs against the integrated x86 OpenGLide sources."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest.mock import patch
from zlib import crc32

from PIL import Image, ImageChops

from tests.test_renderer import compile_fixture
from tools.glide import extension, sources
from tools.glide.tagged_plates import HEADER, ENTRY


def check_draw(case, module, name, magic, slots, *, visible=None):
    cache = sources.ROOT / "sources" / sources.REVISION
    if not (cache / sources.ARCHIVE.name).exists():
        case.skipTest("OpenGLide cache not populated")
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        stage = root / "driver"
        sources.unpack(sources.ARCHIVE.read(cache, False), stage)
        extension.integrate(stage)
        bridge = (stage / "GLRender.cpp").read_text("latin1")
        case.assertLess(bridge.index(f"{name}_plates::draw("), bridge.index("glDrawArrays("))
        case.assertIn(f"{name}_plates::release();", (stage / "materials.cpp").read_text("utf8"))
        for header in sources.HEADERS:
            path = stage / header.name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(header.read(cache, False))
        exe = root / "test.exe"
        flags = f'/DWIN32 /D_WINDOWS /DCPPDLL /O2 /I"{stage}" /I"{stage}/platform/windows"'
        with patch.dict(os.environ, {"CL": flags}):
            compile_fixture(Path(__file__).parent / f"renderer/{name}_draw.cpp", exe)
        (root / "valid.pack").write_bytes(module.pack())
        for slot in slots:
            path = module.SLOTS[slot - 1][0]
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(module.ROOT / path, root / path)
        Image.new("RGBA", module.SLOTS[1][2], (255, 0, 0, 128)).save(root / module.SLOTS[1][0])
        packet = module.pack(root)
        (root / "short.pack").write_bytes(packet[:-1])
        bad = bytearray(packet)
        bad[HEADER.size] ^= 1
        (root / "table.pack").write_bytes(bad)
        pos = HEADER.size + ENTRY.size * len(slots)
        HEADER.pack_into(bad, 0, magic, len(slots), crc32(bad[HEADER.size:pos]))
        (root / "stale.pack").write_bytes(bad)
        bad = bytearray(packet)
        for slot in slots:
            if slot != 2:
                bad[pos] ^= 1
            width, height = module.SLOTS[slot - 1][2]
            pos += width * height * 4
        (root / "pixel.pack").write_bytes(bad)
        print(subprocess.check_output([exe], cwd=root, timeout=45).decode().strip())
        for slot, (path, _, size) in enumerate(module.SLOTS, 1):
            with Image.open(module.ROOT / path) as image:
                if visible:
                    image = visible(path, image)
                expected = image.resize(size, Image.Resampling.LANCZOS).convert("RGB")
            actual = Image.frombytes("RGB", size, (root / f"{slot}.rgb").read_bytes(),
                                     "raw", "RGB", 0, -1)
            for _, error in ImageChops.difference(expected, actual).getextrema():
                case.assertLessEqual(error, 1, path)
