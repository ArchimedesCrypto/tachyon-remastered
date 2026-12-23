"""Keep the offline desktop's unmodified save files together across restarts."""

from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile

from .session import ROOT, require, session_name

STORE = ROOT / ".local" / "pilots"
MAGIC = b"Tachyon lab pilots 1\n"
NAMES = (
    ("space.sav",)
    + tuple(f"player0{i}.sav" for i in range(10))
    + tuple(f"tachyon{i}.dat" for i in range(10))
)
LIMIT = 2 * 1024 * 1024
MAX_PACK = (LIMIT + 64) * len(NAMES) + 128
PACK = re.compile(r"([0-9]{8})-([a-f0-9]{16})\.pilot")

# No stream is opened while the pilot is in use. Enumerate the game's ten
# slots, never the Steam directory. Unknown save names stop the transfer.
LOCK = r"""
umask 077
mkdir /tmp/flight-active || { echo 'Quit the game before copying pilots' >&2; exit 1; }
trap 'rmdir /tmp/flight-active' EXIT
timeout 8 wineserver -w || { echo 'Wait for Wine to finish' >&2; exit 1; }
"""
READ = (
    LOCK
    + r"""
test -d /tmp/flight-started || { echo 'Start a pilot first' >&2; exit 1; }
for f in *.[sS][aA][vV] tachyon*.[dD][aA][tT]; do
    test -e "$f" || test -L "$f" || continue
    case "$f" in space.sav|player0[0-9].sav|tachyon[0-9].dat) ;;
        *) echo 'Unknown save slot. Keeping the previous checkpoint.' >&2; exit 1 ;;
    esac
done
for f do
    test ! -L "$f" || { echo 'Unexpected save link' >&2; exit 1; }
    test -e "$f" || continue
    test -f "$f" && test "$(stat -c %h "$f")" -eq 1 || exit 1
    n=$(stat -c %s "$f")
    test "$n" -gt 0 && test "$n" -le 2097152 || { echo 'Invalid save size' >&2; exit 1; }
    printf '%s %s\n' "$f" "$n"
    head -c "$n" "$f"
done
"""
)

# All files are checked in a private staging directory before publication.
# link(2) fails on an occupied destination. Rollback removes only links we
# actually created. The client cannot launch until the lock is released.
WRITE = (
    LOCK
    + r"""
test ! -d /tmp/flight-started || { echo 'Restore into a fresh desktop before first launch' >&2; exit 1; }
for f in *.[sS][aA][vV] tachyon*.[dD][aA][tT]; do
    if test -e "$f" || test -L "$f"; then echo 'A pilot already exists here' >&2; exit 1; fi
done
stage=$(mktemp -d ./pilot.XXXXXXXX)
linked=''
cleanup() {
    for name in $linked; do
        if test "$name" -ef "$stage/$name"; then unlink "$name"; fi
    done
    for item in "$stage"/*; do if test -f "$item"; then unlink "$item"; fi; done
    rmdir "$stage"
    rmdir /tmp/flight-active
}
trap cleanup EXIT
cat > "$stage/transfer"
printf '%s  %s\n' "$1" "$stage/transfer" | sha256sum -c --status
shift
offset=0
while test "$#" -gt 0; do
    name=$1
    case "$name" in space.sav|player0[0-9].sav|tachyon[0-9].dat) ;; *) exit 1 ;; esac
    dd if="$stage/transfer" of="$stage/$name" iflag=skip_bytes,count_bytes skip="$offset" count="$2" status=none
    printf '%s  %s\n' "$3" "$stage/$name" | sha256sum -c --status
    offset=$((offset + $2))
    shift 3
done
test "$offset" -eq "$(stat -c %s "$stage/transfer")"
for file in "$stage"/*.sav "$stage"/*.dat; do
    name=$(basename "$file")
    ln -T "$file" "$name"
    linked="$linked $name"
done
linked=''
"""
)


def records(raw: bytes) -> dict[str, bytes]:
    """Decode the transfer envelope only. Save payloads remain opaque."""
    require(len(raw) <= MAX_PACK, "Pilot transfer is too large")
    stream = BytesIO(raw)
    items = {}
    previous = -1
    while stream.tell() < len(raw):
        header = re.fullmatch(rb"([a-z0-9.]+) ([1-9][0-9]{0,6})\n", stream.readline(64))
        require(header, "Unreadable pilot entry")
        name = header[1].decode("ascii")
        require(name in NAMES and NAMES.index(name) > previous, "Unknown, unordered or duplicate save")
        previous = NAMES.index(name)
        size = int(header[2])
        require(size <= LIMIT, "Save file exceeds the transfer limit")
        data = stream.read(size)
        require(len(data) == size, "Incomplete pilot entry")
        items[name] = data
    require(not items or "space.sav" in items, "Missing pilot index")
    return items


def folder(name: str) -> Path:
    prefix = "ttf-lab-"
    require(name.startswith(prefix) and name == session_name(name[len(prefix) :]), "Invalid desktop")
    destination = STORE / name
    for directory in (STORE.parent, STORE, destination):
        require(
            not directory.is_symlink() and directory.resolve() == directory.absolute(),
            "The local pilot folder must not be redirected",
        )
    return destination


def entries(name: str):
    directory = folder(name)
    paths = sorted(directory.glob("*.pilot"))
    require(all(PACK.fullmatch(p.name) for p in paths), "Unexpected checkpoint name")
    return paths


def load(name: str, number: int | None = None):
    paths = entries(name)
    if number is not None:
        paths = [p for p in paths if int(p.name[:8]) == number]
        require(len(paths) == 1, "Unknown or ambiguous pilot checkpoint")
    if not paths:
        return None
    path = paths[-1]
    require(
        not path.is_symlink() and path.is_file() and path.stat().st_size <= MAX_PACK,
        "Invalid pilot checkpoint file",
    )
    data = path.read_bytes()
    require(data.startswith(MAGIC) and len(data) >= len(MAGIC) + 32, "Unknown pilot checkpoint")
    raw = data[len(MAGIC) + 32 :]
    digest = sha256(raw)
    require(
        digest.digest() == data[len(MAGIC) : len(MAGIC) + 32]
        and digest.hexdigest()[:16] == path.stem[9:],
        "Pilot checkpoint failed verification",
    )
    return path, records(raw)


def validate_slots(items):
    saves = {i for i in range(10) if f"player0{i}.sav" in items}
    profiles = {i for i in range(10) if f"tachyon{i}.dat" in items}
    # A name entered on the pilot screen creates the .dat on quit. The
    # corresponding player file appears only when that pilot begins playing.
    require(profiles and saves <= profiles, "Every campaign save needs its matching pilot profile")


def checkpoint(desk):
    raw = desk.run("sh", "-ec", READ, "checkpoint", *NAMES, binary=True)
    items = records(raw)
    if len(items) < 2:
        return None
    validate_slots(items)
    last = load(desk.name)
    if last and last[1] == items:
        return last[0]
    index = 1 if not last else int(last[0].name[:8]) + 1
    require(index <= 99999999, "Pilot history is full")
    directory = folder(desk.name)
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    digest = sha256(raw)
    path = directory / f"{index:08d}-{digest.hexdigest()[:16]}.pilot"
    # Same-volume hard-link publication cannot replace a concurrent save.
    with NamedTemporaryFile(dir=directory, prefix="writing-", delete=False) as out:
        temp = Path(out.name)
        try:
            out.write(MAGIC + digest.digest() + raw)
            out.flush()
            os.fsync(out.fileno())
            out.close()
            os.link(temp, path)
        finally:
            out.close()
            temp.unlink(missing_ok=True)
    return path


def restore(desk, source=None, number=None):
    """Populate only an empty desktop. Never merge, edit or overwrite slots."""
    pack = load(desk.name if source is None else session_name(source), number)
    if not pack:
        return None
    path, items = pack
    validate_slots(items)
    payload = b"".join(items.values())
    args = []
    for name, data in items.items():
        args.extend((name, str(len(data)), sha256(data).hexdigest()))
    desk.run("sh", "-ec", WRITE, "restore", sha256(payload).hexdigest(), *args, input_data=payload)
    return path
