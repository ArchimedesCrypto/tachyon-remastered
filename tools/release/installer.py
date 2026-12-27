"""Install a flat directory of approved renderer components into a stopped game."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import zlib

from tools.glide import briefings, cabin, fleet_packs, plates, rooms, worlds
from tools.glide import shipyard_views, world_packs
from tools.lab import revisions
from tools.lab.revisions import MAX_COMPONENT

FLAGS = ("LabShape.kite", "LabArt.enabled", "LabWidescreen.enabled")
SETTINGS = "OpenGLid.ini"
STREAMS = {m.FILENAME: (m, magic) for m, magic in zip(
    revisions.STREAMS, (b"PRT1", b"ICN1", b"ENC1", b"MED1"), strict=True)}
STREAMS[shipyard_views.FILENAME] = (shipyard_views, b"SYV1")
FILES = (*revisions.FILES, *revisions.WIDE_FILES.values(), *cabin.WIDE_PACKS, *cabin.WIDE_FULL_PACKS,
         *world_packs.HULL_FILES.values(), *STREAMS, *FLAGS, SETTINGS)

BASELINE = Path(__file__).resolve().parents[2] / "data/baseline.json"
DLL = "Glide2x.dll"
MANIFEST = "tachyon-remastered.manifest.json"
BACKUP = "tachyon-remastered.original"
OFF = "tachyon-remastered.disabled"
RESERVED = {*FILES, MANIFEST, BACKUP, OFF}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_plates(data):
    magic, count = plates.HEADER.unpack_from(data)
    require(magic in (b"PLT2", b"PLT3") and 1 <= count <= 32, "Bad plate header")
    offset = plates.HEADER.size
    for _ in range(count):
        w, h, checksum = plates.ENTRY.unpack_from(data, offset)[-3:]
        offset += plates.ENTRY.size
        end = offset + 4 * w * h
        require(
            offset < end <= len(data) and zlib.crc32(data[offset:end]) == checksum,
            "Bad plate payload",
        )
        offset = end
    if magic == b"PLT3":
        (aliases,) = struct.unpack_from("<I", data, offset)
        require(1 <= aliases <= 256, "Bad alias count")
        offset += 4 + aliases * plates.ALIAS.size
    require(offset == len(data), "Bad plate length")


def check_stream(name, data):
    module, expected = STREAMS[name]
    magic, count, checksum = module.HEADER.unpack_from(data)
    require(magic == expected and count <= len(module.SLOTS), "Invalid stream header")
    start = module.HEADER.size
    offset = start + count * module.ENTRY.size
    require(zlib.crc32(data[start:offset]) == checksum, "Invalid stream index")
    previous = 0
    for row in module.ENTRY.iter_unpack(data[start:offset]):
        slot, crc = row[-2:]
        require(previous < slot <= len(module.SLOTS), "Invalid stream slot")
        previous = slot
        if module is revisions.portraits:
            w = h = module.SIZE
        else:
            _, tag, (w, h) = module.SLOTS[slot-1]
            require(tag == row[0], "Invalid stream tag")
        end = offset + 4*w*h
        require(end <= len(data) and zlib.crc32(data[offset:end]) == crc, "Invalid stream pixels")
        offset = end
    require(offset == len(data), "Unexpected stream size")


def check_pack(name, data):
    if name == SETTINGS:
        # Only the pinned OpenGLide template with the UHD settings patch.
        return require(hashlib.sha256(data).hexdigest() ==
                       "f53ab42de805bc5ea6afa10c8eb80b443b9dafa6c030c0ae5589d86aa36d4391",
                       "Unexpected driver settings")
    if name in FLAGS:
        return require(data == b"enabled\n", "Invalid activation file")
    if name in STREAMS:
        return check_stream(name, data)
    if name == "LabArt.pack":
        return check_plates(data)
    if name in ("LabShape.pack", "LabSable.pack", *fleet_packs.HULL_FILES.values(), *world_packs.HULL_FILES.values()):
        magic, length, checksum = struct.unpack_from("<4sII", data)
        payload = data[12:]
        require(magic == b"SHP1" and length > 0, "Bad shape header")
    elif name in (*cabin.FULL_PACKS, *cabin.WIDE_PACKS, *cabin.WIDE_FULL_PACKS) or name in ("LabCabin.pack", "LabSableCabin.pack"):
        magic, w, h, top, bottom, checksum = cabin.HEADER.unpack_from(data)
        wide = name in cabin.WIDE_FULL_PACKS or name in cabin.WIDE_PACKS
        full = name in cabin.FULL_PACKS or name in cabin.WIDE_FULL_PACKS
        layout = (b"CAB2", 0, cabin.HEIGHT) if full else (b"CAB1", cabin.ABOVE, cabin.BELOW)
        if wide:
            layout = (b"CAB4", 0, cabin.HEIGHT) if full else (b"CAB3", cabin.ABOVE, cabin.BELOW)
        require(
            (w, h) == (cabin.WIDE_WIDTH if wide else cabin.WIDTH, cabin.HEIGHT) and (magic, top, bottom) == layout,
            "Bad cabin header",
        )
        payload = data[cabin.HEADER.size :]
        length = 4 * w * (h if full else top + h - bottom)
    else:
        magic, index, w, h, checksum = struct.unpack_from("<4s4I", data)
        tables = {
            b"BAY1": ("Room", rooms.ROOMS),
            b"BAY2": ("RoomWide", rooms.WIDE_ROOMS),
            b"ART1": ("Brief", briefings.PICTURES),
            b"SKY1": ("World", worlds.MAPS),
        }
        require(magic in tables, "Unknown RGB pack")
        kind, specs = tables[magic]
        require(
            name == f"Lab{kind}{index}.pack"
            and index in specs
            and specs[index][1:] == (w, h),
            "Bad RGB header",
        )
        payload = data[20:]
        length = 3 * w * h
    require(
        len(payload) == length and zlib.crc32(payload) == checksum, f"Corrupt {name}"
    )


def regular(path):
    require(
        not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1,
        f"Unsafe file {path.name}",
    )


def package(source):
    names = {p.name for p in source.iterdir()}
    require(
        DLL in names and names <= {*FILES, MANIFEST},
        "Unexpected or missing package file",
    )
    for name in names:
        regular(source / name)
    files = {}
    for name in sorted(names - {MANIFEST}):
        path = source / name
        maximum = STREAMS[name][0].MAX_BYTES if name in STREAMS else MAX_COMPONENT
        require(0 < path.stat().st_size <= maximum, f"Invalid size for {name}")
        data = path.read_bytes()
        if name != DLL:
            check_pack(name, memoryview(data))
        else:
            require(data.startswith(b"MZ"), "Invalid driver")
        files[name] = hashlib.sha256(data).hexdigest()
    if MANIFEST in names:
        require(
            json.loads((source / MANIFEST).read_bytes()) == {"files": files},
            "Package checksum mismatch",
        )
    return files


def inventory(game, baseline):
    # Cover loose resources as well as modules and banks, excluding mutable settings.
    extensions = set(baseline["archive"]["by_extension"]) - {"CFG", "(none)"}
    extensions.update({"EXE", "DLL", "PFF", "BIK", "SBF", "CD", "ASI", "M3D"})
    return {
        p.relative_to(game).as_posix(): digest(p)
        for p in game.rglob("*")
        if p.suffix[1:].upper() in extensions
        and p != game / DLL
        and not p.is_symlink()
        and p.is_file()
    }


def transaction(game, changes):
    """Stage and hash every replacement before the first rename."""
    stage = Path(tempfile.mkdtemp(dir=game))
    undo = []
    try:
        for name, replacement in changes.items():
            if replacement is None:
                continue
            dest = stage / name
            if isinstance(replacement, bytes):
                dest.write_bytes(replacement)
            else:
                source, expected = replacement
                shutil.copyfile(source, dest)
                require(digest(dest) == expected, f"Copy failed for {name}")
        for name, replacement in changes.items():
            target = game / name
            previous = stage / ("old-" + name)
            if target.exists():
                os.replace(target, previous)
                undo.append((previous, target))
            if replacement is not None:
                os.replace(stage / name, target)
                undo.append((target, stage / name))
    except BaseException:
        try:
            for source, target in reversed(undo):
                os.replace(source, target)
        except OSError as exc:
            raise RuntimeError(
                f"Rollback incomplete. Preserve recovery files in {stage}"
            ) from exc
        shutil.rmtree(stage)
        raise
    shutil.rmtree(stage)


def operate(action, game, source=None):
    require(game.is_dir() and not game.is_symlink(), "Expected a game directory")
    baseline = json.loads(BASELINE.read_bytes())
    archive = game / "TACHYON.PFF"
    regular(archive)
    require(
        baseline["steam_build"] == "19321"
        and digest(archive) == baseline["archive"]["sha256"],
        "Unsupported archive. Expected Steam build 19321",
    )
    if action in {"status", "verify"}:
        return apply_action(action, game, source, baseline)
    lock = game / ".tachyon-remastered.lock"
    lock.mkdir()
    try:
        return apply_action(action, game, source, baseline)
    finally:
        lock.rmdir()


def apply_action(action, game, source, baseline):
    present = set()
    for path in game.iterdir():
        if path.name.lower() in {n.lower() for n in RESERVED}:
            require(path.name in RESERVED, "Ambiguous filename casing")
            regular(path)
            present.add(path.name)
    installed = MANIFEST in present
    files = {}
    backup = None
    enabled = False
    if installed:
        state = json.loads((game / MANIFEST).read_bytes())
        require(
            isinstance(state, dict)
            and set(state) == {"files", "backup", "enabled", "retail"},
            "Invalid installation manifest",
        )
        files, backup, enabled = state["files"], state["backup"], state["enabled"]
        require(
            isinstance(files, dict)
            and DLL in files
            and files.keys() <= set(FILES)
            and isinstance(enabled, bool),
            "Invalid installed files",
        )
        expected = dict(files)
        if not enabled:
            expected[OFF] = expected.pop(DLL)
            if backup is not None:
                expected[DLL] = backup
        if backup is not None:
            expected[BACKUP] = backup
        require(
            present == {*expected, MANIFEST}, "Unexpected or missing installation files"
        )
        for name, checksum in expected.items():
            require(digest(game / name) == checksum, f"Checksum mismatch for {name}")
    else:
        require(present <= {DLL}, "Unmanaged add-on files. Refusing to overwrite")
    if action == "status":
        return ("enabled" if enabled else "disabled") if installed else "absent"
    if action == "verify":
        require(installed, "No installation")
        require(inventory(game, baseline) == state["retail"], "Retail files changed")
        return "verified"
    changes = {}
    if action == "install":
        if not installed:
            require(source is not None, "First install needs --source")
            if DLL in present:
                backup = digest(game / DLL)
                changes[BACKUP] = (game / DLL, backup)
            state = {"backup": backup, "retail": inventory(game, baseline)}
        if source is not None:
            new = package(source)
            changes.update(dict.fromkeys(files.keys() - new.keys()))
            changes.update(
                {name: (source / name, checksum) for name, checksum in new.items()}
            )
            files = new
        elif not enabled:
            changes[DLL] = (game / OFF, files[DLL])
        if OFF in present:
            changes[OFF] = None
        enabled = True
    else:
        require(installed and action in {"disable", "uninstall"}, "No installation")
        if action == "disable":
            if not enabled:
                return "disabled"
            changes[OFF] = (game / DLL, files[DLL])
            enabled = False
        else:
            changes = dict.fromkeys(present)
        changes[DLL] = (game / BACKUP, backup) if backup is not None else None
    if action != "uninstall":
        state.update(files=files, enabled=enabled)
        changes[MANIFEST] = json.dumps(state, sort_keys=True, indent=2).encode()
    transaction(game, changes)
    return "absent" if action == "uninstall" else ("enabled" if enabled else "disabled")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["status", "install", "disable", "uninstall", "verify"]
    )
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args(argv)
    try:
        require(
            args.source is None or args.action == "install", "--source requires install"
        )
        print("Steam 19321", operate(args.action, args.game_dir, args.source))
    except (OSError, ValueError, struct.error, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
