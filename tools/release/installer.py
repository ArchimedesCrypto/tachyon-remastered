"""Install a flat directory of approved remaster components into a stopped game."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import struct
import tempfile
import zlib

from tools.glide import briefings, cabin, fleet_packs, model, plates, rooms, worlds
from tools.glide import ui_widgets, world_packs
from tools.lab import revisions
from tools.lab.revisions import MAX_COMPONENT

FLAGS = ("LabShape.kite", "LabArt.enabled", "LabWidescreen.enabled")
SETTINGS = "OpenGLid.ini"
STREAMS = {m.FILENAME: (m, magic) for m, magic in zip(
    revisions.STEAM_STREAMS, (b"PRT1", b"ICN1", b"ENC1", b"MED1", b"SYV1", ui_widgets.MAGIC), strict=True)}
FILES = (*revisions.FILES, *revisions.WIDE_FILES.values(), *cabin.WIDE_PACKS, *cabin.WIDE_FULL_PACKS,
         *world_packs.HULL_FILES.values(), *STREAMS, *FLAGS, SETTINGS)

BASELINE = Path(__file__).resolve().parents[2] / "data/baseline.json"
DLL = "Glide2x.dll"
MANIFEST = "tachyon-remastered.manifest.json"
BACKUP = "tachyon-remastered.original"
OFF = "tachyon-remastered.disabled"
PLAYER = "Binkplay.exe"
MOVIE = "LabIntro.mp4"
SKIP = "skipanim.txt"
CD = "TACHYON.CD"
INTRO = {PLAYER, MOVIE}
PROXIES = {"Netsock.dll", "Ibrowse.dll"}
SESSION = "LabMultiplayer.ini"
PACKAGE_FILES = {*FILES, *INTRO, *PROXIES}
STOCK = {DLL, PLAYER, SKIP, CD}
LOCAL_CD = b".\0"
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
            if module is ui_widgets:
                tile = module.SLOTS[slot-1]
                tag, w, h = tile.tag, tile.width * module.SCALE, tile.height * module.SCALE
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
        require(magic == b"SHP1" and 0 < length and len(data) < model.MAX_PAYLOAD, "Bad shape header")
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
        DLL in names
        and names <= PACKAGE_FILES | {MANIFEST}
        and (not names & INTRO or INTRO <= names),
        "Unexpected or missing package file",
    )
    for name in names:
        regular(source / name)
    files = {}
    for name in sorted(names - {MANIFEST}):
        path = source / name
        if name == MOVIE:
            size = path.stat().st_size
            require(16 <= size <= 256 * 1024**2, "Invalid movie size")
            with path.open("rb") as stream:
                length, tag = struct.unpack(">I4s", stream.read(8))
            require(tag == b"ftyp" and 16 <= length <= size, "Invalid MP4 header")
            files[name] = digest(path)
            continue
        maximum = STREAMS[name][0].MAX_BYTES if name in STREAMS else MAX_COMPONENT
        require(0 < path.stat().st_size <= maximum, f"Invalid size for {name}")
        data = path.read_bytes()
        if name == PLAYER or name in PROXIES:
            player = name == PLAYER
            message = "Expected x86 Windows GUI player" if player else f"Expected x86 PE32 DLL for {name}"
            require(len(data) >= 64 and data.startswith(b"MZ"), message)
            pe = struct.unpack_from("<I", data, 60)[0]
            require(
                64 <= pe <= len(data) - 96
                and data[pe : pe + 6] == b"PE\0\0\x4c\x01"
                and struct.unpack_from("<H", data, pe + 22)[0] & 0x2002 == (2 if player else 0x2002)
                and struct.unpack_from("<H", data, pe + 24)[0] == 0x10B
                and (not player or struct.unpack_from("<H", data, pe + 92)[0] == 2),
                message,
            )
        elif name != DLL:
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
        and p.parent not in (game / BACKUP, game / OFF)
        and not p.is_symlink()
        and p.is_file()
    }


def stage_copy(dest, replacement):
    if isinstance(replacement, dict):
        dest.mkdir()
        for name, item in replacement.items():
            stage_copy(dest / name, item)
    elif isinstance(replacement, bytes):
        dest.write_bytes(replacement)
    else:
        source, expected = replacement
        shutil.copyfile(source, dest)
        require(digest(dest) == expected, f"Copy failed for {dest.name}")


def transaction(game, changes):
    """Stage and hash every replacement before the first rename."""
    stage = Path(tempfile.mkdtemp(dir=game))
    undo = []
    try:
        for name, replacement in changes.items():
            if replacement is None:
                continue
            stage_copy(stage / name, replacement)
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
    require(source is None or action == "install", "--source requires install")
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


def present_files(game, reserved):
    present = set()
    if not reserved:
        return present
    folded = {n.lower() for n in reserved}
    for path in game.iterdir():
        if path.name.lower() in folded:
            require(path.name in reserved, "Ambiguous filename casing")
            if path.name not in (BACKUP, OFF):
                regular(path)
            present.add(path.name)
    return present


def check_saved(path, expected):
    if isinstance(expected, dict):
        attributes = getattr(path.lstat(), "st_file_attributes", 0)
        require(
            path.is_dir()
            and not path.is_symlink()
            and not attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT,
            "Unsafe backup directory",
        )
        require(
            {p.name for p in path.iterdir()} == expected.keys(),
            "Unexpected backup files",
        )
        for name, checksum in expected.items():
            check_saved(path / name, checksum)
    else:
        regular(path)
        require(digest(path) == expected, f"Checksum mismatch for {path.name}")


def managed_extras(files):
    """Additional live names owned by the installed optional components."""
    names = PROXIES.intersection(files)
    if names:
        names.add(SESSION)
    if PLAYER in files:
        names.update(INTRO, STOCK - {DLL})
    return names


def installed_layout(files, backup, enabled):
    """Map package and original checksums to their live or saved locations."""
    expected = dict(files)
    if backup is not None:
        expected[BACKUP] = backup
    extras = managed_extras(files)
    if extras:
        require(
            isinstance(backup, dict)
            and backup.keys() <= (extras - {MOVIE}) | {DLL}
            and all(isinstance(v, str) for v in backup.values()),
            "Invalid component backup",
        )
        if enabled and PLAYER in files:
            # Steam 19321 (0x4048D0) skips on any readable skipanim.txt, even empty.
            # It writes NO ANIM itself, then requires a two-byte TACHYON.CD read
            # before looking up ANIM2's tachyon.bik and deleting the skip marker.
            # NUL-pad Steam's single dot without changing the C string path.
            expected[CD] = backup.get(CD)
            if expected[CD] in (None, hashlib.sha256(b".").hexdigest()):
                expected[CD] = hashlib.sha256(LOCAL_CD).hexdigest()
        if not enabled:
            expected[OFF] = {name: expected.pop(name) for name in ({DLL} | extras) & files.keys()}
            expected.update(backup)
    else:
        require(backup is None or isinstance(backup, str), "Invalid driver backup")
        if not enabled:
            expected[OFF] = expected.pop(DLL)
            if backup is not None:
                expected[DLL] = backup
    return expected


def replacements(game, before, after, source, new):
    """Resolve every changed checksum to a verified file or package input."""
    inputs = {}

    def index(path, value):
        if isinstance(value, dict):
            for name, checksum in value.items():
                index(path / name, checksum)
        else:
            inputs[value] = (path, value)

    def resolve(value):
        if isinstance(value, dict):
            return {name: resolve(sha) for name, sha in value.items()}
        return inputs[value]

    index(game, before)
    inputs[hashlib.sha256(LOCAL_CD).hexdigest()] = LOCAL_CD
    if source is not None:
        index(source, new)
    changes = dict.fromkeys(before.keys() - after.keys())
    for name, value in after.items():
        if before.get(name) != value or (source is not None and name in new):
            changes[name] = resolve(value)
    return changes


def apply_action(action, game, source, baseline):
    present = present_files(game, RESERVED)
    installed = MANIFEST in present
    expected = {}
    files = {}
    backup = None
    enabled = False
    extras = set()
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
            and files.keys() <= PACKAGE_FILES
            and (not files.keys() & INTRO or INTRO <= files.keys())
            and all(isinstance(v, str) for v in files.values())
            and isinstance(state["retail"], dict)
            and isinstance(enabled, bool),
            "Invalid installed files",
        )
        extras = managed_extras(files)
        # The companion rewrites its INI during play. Only the saved
        # original is immutable while the proxies are enabled.
        present |= present_files(game, extras - {SESSION} if enabled else extras)
        expected = installed_layout(files, backup, enabled)
        require(
            present == {*expected, MANIFEST}, "Unexpected or missing installation files"
        )
        for name, checksum in expected.items():
            check_saved(game / name, checksum)
    else:
        require(present <= {DLL}, "Unmanaged add-on files. Refusing to overwrite")
    if action == "status":
        return ("enabled" if enabled else "disabled") if installed else "absent"
    if action == "verify":
        require(installed, "No installation")
        current = inventory(game, baseline)
        # Compare retail inventory against the verified originals.
        for name in extras:
            current.pop(name, None)
            if name in backup and name in state["retail"]:
                current[name] = backup[name]
        require(current == state["retail"], "Retail files changed")
        return "verified"

    require(
        action == "install"
        or installed
        and action in {"disable", "enable", "uninstall"},
        "No installation",
    )
    if action == "disable" and not enabled:
        return "disabled"
    if not installed:
        require(source is not None, "First install needs --source")
        state = {"retail": inventory(game, baseline)}
        if DLL in present:
            backup = expected[DLL] = digest(game / DLL)

    new = package(source) if source is not None else files
    if action == "uninstall":
        new = {}
    new_extras = managed_extras(new)
    # Include the mutable INI in the transaction only when rolling back.
    if enabled and SESSION in extras and (action == "disable" or SESSION not in new_extras):
        if SESSION in present_files(game, {SESSION}):
            expected[SESSION] = digest(game / SESSION)
    enabled = action in {"install", "enable"}
    # Older driver-only installs use a single file for BACKUP and OFF.
    # Retain originals for shared components and restore only removed ones.
    originals = dict(backup) if extras else ({DLL: backup} if backup else {})
    added = present_files(game, new_extras - extras)
    require(MOVIE not in added, "Unmanaged intro movie")
    for name in added:
        originals[name] = expected[name] = digest(game / name)
    restored = {name: originals.pop(name) for name in extras - new_extras if name in originals}
    backup = originals if new_extras else originals.get(DLL)
    if new:
        restored.update(installed_layout(new, backup, enabled))
    elif backup is not None:
        restored[DLL] = backup
    changes = replacements(game, expected, restored, source, new)
    if action == "uninstall":
        changes[MANIFEST] = None
    else:
        state.update(files=new, enabled=enabled, backup=backup)
        changes[MANIFEST] = json.dumps(state, sort_keys=True, indent=2).encode()
    transaction(game, changes)
    return "absent" if action == "uninstall" else ("enabled" if enabled else "disabled")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=["status", "install", "enable", "disable", "uninstall", "verify"],
    )
    parser.add_argument("--game-dir", required=True, type=Path)
    parser.add_argument("--source", type=Path)
    args = parser.parse_args(argv)
    try:
        print("Steam 19321", operate(args.action, args.game_dir, args.source))
    except (OSError, ValueError, struct.error, RuntimeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
