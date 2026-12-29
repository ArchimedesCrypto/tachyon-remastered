"""Compile x86 OpenGLide in a private work directory. No changes to the host game."""

from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
from struct import unpack_from
import subprocess
import tempfile

from tools.probe import compiler_environment
from . import extension
from .sources import PINS, ROOT, prepare

DRIVER = "glide2x.dll"
SETTINGS = "OpenGLid.ini"
OUTPUTS = (DRIVER, SETTINGS, "LICENSE")
FLAGS = [
    "/nologo",
    "/EHsc",
    "/MP4",
    "/O2",
    "/W2",
    "/MT",
    "/LD",
    "/DWIN32",
    "/DNDEBUG",
    "/D_WINDOWS",
    "/DCPPDLL",
    "/D_CRT_SECURE_NO_WARNINGS",
    "/I.",
    "/Iplatform/windows",
]
LIBRARIES = [
    "opengl32.lib",
    "glu32.lib",
    "ddraw.lib",
    "user32.lib",
    "winmm.lib",
    "gdi32.lib",
    "advapi32.lib",
    "bcrypt.lib",
]


def check_driver(data):
    if not 256 <= len(data) <= 8_000_000 or data[:2] != b"MZ":
        raise ValueError("Invalid OpenGLide header")
    start = unpack_from("<I", data, 60)[0]
    if (
        start + 26 > len(data)
        or data[start : start + 6] != b"PE\0\0\x4c\x01"
        or not (unpack_from("<H", data, start + 22)[0] & 0x2000)
        or unpack_from("<H", data, start + 24)[0] != 0x10B
    ):
        raise ValueError("Expected an x86 Windows DLL")


def renderer_revision():
    return {**extension.revision(), "impacts.h": digest((extension.HERE / "impacts.h").read_bytes())}


def compile_library(directory):
    extension.integrate(directory)
    shutil.copyfile(extension.HERE / "impacts.h", directory / "impacts.h")
    env = compiler_environment()
    compiler = shutil.which("cl", path=env["PATH"])
    if not compiler:
        raise FileNotFoundError("Install the MSVC x86 compiler and Windows SDK")
    units = sorted(
        [p.name for p in directory.glob("*.cpp") if p.name not in ("gbanner.cpp", "OGLMiscTables.cpp")]
    )
    if "engine_bridge.cpp" not in units:
        raise ValueError("Missing engine bridge translation unit")
    units.extend(
        str(p.relative_to(directory)) for p in sorted((directory / "platform/windows").glob("*.cpp"))
    )
    # The MSVC headers already declare the Glide 2 stdcall exports.
    command = [compiler, *FLAGS, *units, "/Fe:" + DRIVER, "/link", "/Brepro", *LIBRARIES]
    result = subprocess.run(
        command, cwd=directory, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180
    )
    if result.returncode:
        output = result.stdout.decode(errors="replace")
        errors = [line for line in output.splitlines() if "error " in line.lower()]
        raise RuntimeError("\n".join(errors)[:3200] or output[-1600:])
    check_driver((directory / DRIVER).read_bytes())
    return [Path(compiler).name, *command[1:]]


def digest(data):
    return sha256(data).hexdigest()


def build(fetch=False):
    ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        source = Path(work) / "source"
        prepare(source, fetch)
        inputs = renderer_revision()
        command = compile_library(source)
        if inputs != renderer_revision():
            raise ValueError("Renderer sources changed during compilation")
        files = {name: digest((source / name).read_bytes()) for name in OUTPUTS}
        report = {
            "format": 2,
            "sources": PINS,
            "files": files,
            "command": command,
            "extension": inputs,
        }
        info = json.dumps(report, sort_keys=True, indent=2).encode("utf8")
        tag = digest(info)
        target = ROOT / tag
        if not target.exists():
            stage = Path(work) / "ready"
            stage.mkdir()
            for name in OUTPUTS:
                shutil.copyfile(source / name, stage / name)
            (stage / "build.json").write_bytes(info)
            stage.rename(target)
        load_build(tag)
        selected = Path(work) / "selected"
        selected.write_text(tag, encoding="ascii")
        selected.replace(ROOT / "selected")
        return target


def load_build(tag=None, *, playback=False):
    """Only a deliberately promoted desktop build can use archived project inputs."""
    if playback:
        if tag is not None:
            raise ValueError("Playback requires a promoted renderer")
        if (ROOT / "playback").exists():
            tag = (ROOT / "playback").read_text("ascii")
        else:
            playback = False
    if tag is None:
        if not (ROOT / "selected").is_file():
            raise FileNotFoundError("First run python -m tools.glide build --fetch")
        tag = (ROOT / "selected").read_text("ascii")
    if not re.fullmatch("[a-f0-9]{64}", tag):
        raise ValueError("Invalid renderer selection")
    folder = ROOT / tag
    info = (folder / "build.json").read_bytes()
    if digest(info) != tag:
        raise ValueError("Changed build record")
    record = json.loads(info)
    if playback:
        snapshot = folder / "playback-inputs"
        expected = {p.name: digest(p.read_bytes()) for p in snapshot.iterdir() if p.is_file()}
        if not {"extension.py", "presentation.h"} <= expected.keys():
            raise ValueError("Incomplete playback source snapshot")
    else:
        expected = renderer_revision()
    if record.get("format") != 2 or record.get("sources") != PINS or record.get("extension") != expected:
        raise ValueError("Rebuild with the pinned OpenGLide inputs")
    outputs = {name: (folder / name).read_bytes() for name in OUTPUTS}
    if record.get("files") != {name: digest(data) for name, data in outputs.items()}:
        raise ValueError("OpenGLide build contents have changed")
    check_driver(outputs[DRIVER])
    return outputs


def promote():
    """Freeze the verified driver for interactive sessions across development builds."""
    tag = (ROOT / "selected").read_text("ascii")
    load_build(tag)
    target = ROOT / tag / "playback-inputs"
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        stage = Path(work) / "inputs"
        stage.mkdir()
        for name in renderer_revision():
            shutil.copyfile(extension.HERE / name, stage / name)
        if not target.exists():
            stage.rename(target)
        load_build(tag)
        if {p.name: digest(p.read_bytes()) for p in target.iterdir()} != renderer_revision():
            raise ValueError("Playback snapshot differs from the selected source")
        choice = Path(work) / "playback"
        choice.write_text(tag, encoding="ascii")
        choice.replace(ROOT / "playback")
    return tag


def settings(template, uhd):
    text = template.decode("ascii").replace("\r\n", "\n")
    if text.count("InitFullScreen=0") != 1 or "Resolution=" in text:
        raise ValueError("Unexpected OpenGLide settings")
    output = 2880 if uhd else 0
    text = text.replace("InitFullScreen=0", f"InitFullScreen=1\nResolution={output}.0")
    return text.replace("\n", "\r\n").encode("ascii")


def steam():
    """Stream one packet at a time. Publish only a fully validated private package."""
    from tools.lab import revisions
    from tools.release import installer
    from . import budget, cabin, rooms, world_packs, registry

    def components():
        template = load_build()[SETTINGS]
        yield from revisions.artwork(False, streamed_views=True)
        for slot, name in revisions.WIDE_FILES.items():
            yield name, rooms.pack(slot, wide=True)
        for name in cabin.wide_names():
            yield name, cabin.pack_named(name)
        for name, (module, _) in installer.STREAMS.items():
            packet = module.pack()
            if len(packet) != module.MAX_BYTES or module.HEADER.unpack_from(packet)[1] != len(module.SLOTS):
                raise ValueError(f"Incomplete Steam stream {name}")
            yield name, packet
            del packet
        for study, name in world_packs.HULL_FILES.items():
            yield name, registry.pack_study(study)
        for name in installer.FLAGS:
            yield name, b"enabled\n"
        yield SETTINGS, settings(template, True)

    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        stage = Path(tmp)/"steam"
        stage.mkdir()
        for name, data in components():
            with (stage/name).open("xb") as stream:
                stream.write(data)
            del data
        files = installer.package(stage)
        for width in (2880, 3840):
            print(width, "attachments, total, free", *budget.steam(stage, width))
        manifest = json.dumps({"files": files}, sort_keys=True, indent=2).encode()
        (stage/installer.MANIFEST).write_bytes(manifest)
        target = ROOT/("steam-" + digest(manifest))
        if not target.exists():
            stage.rename(target)
        if installer.package(target) != files:
            raise ValueError("Staged Steam package changed")
        return target
