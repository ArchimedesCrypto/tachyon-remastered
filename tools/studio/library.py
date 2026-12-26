"""Local, versioned review selections. No operation writes to the game or approved art."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import uuid4

from tools.probe import blender_path
from .contract import AssetError, check, read_design, text_id, verify_pair

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parents[1]
CACHE = ROOT / ".local" / "studio" / "revisions"
BUNDLED = "bundled"
GALSPAN = ("kite", "poseidon", "pegasus", "phoenix", "archangel")
BORA = ("sable", "cutlass", "battleaxe", "mace", "claymore", "warhammer")
FLYABLE = GALSPAN + BORA


def stamp():
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + "-" + uuid4().hex[:8]


def specification(key):
    check(text_id(key), "Use a study identifier")
    spec = read_design(ROOT / "art" / (key + ".json"))
    check(spec["id"] == key, "Design ID does not match its filename")
    return spec


def location(spec, token):
    key = spec["id"]
    if token == BUNDLED:
        return ROOT / "assets" / "studies" / key / spec["revision"]
    check(
        isinstance(token, str) and re.fullmatch(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{8}", token),
        "Use a revision reported by build or the word bundled",
    )
    return CACHE / key / token


def audited(spec, token):
    directory = location(spec, token)
    stats = verify_pair(directory, spec)
    if token != BUNDLED:
        record = json.loads((directory / "record.json").read_text(encoding="utf-8"))
        check(
            record["id"] == spec["id"]
            and record["revision"] == spec["revision"]
            and record["token"] == token
            and record["models"] == stats,
            f"{spec['id']} {token}: rebuild the edited export before use",
        )
    return directory, stats


def selection(spec):
    """Resolve the last working selection, falling back to the distributed study."""
    path = CACHE / spec["id"] / "selection.json"
    order = []
    if path.exists():
        try:
            history = json.loads(path.read_text(encoding="utf-8"))
            check(
                isinstance(history, list) and all(isinstance(t, str) for t in history),
                "bad selection history",
            )
            order = history[:8]
        except (OSError, ValueError) as exc:
            print(f"Selection ignored: {exc}", file=sys.stderr)
    for token in [*order, BUNDLED]:
        try:
            directory, stats = audited(spec, token)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            if token == BUNDLED:
                raise AssetError(f"{spec['id']}: bundled copy unavailable ({exc})") from exc
            print(f"Skipping {token}: {exc}", file=sys.stderr)
            continue
        return token, directory, stats


def select(spec, token):
    """Validate first. Replace a small pointer atomically, with one working predecessor."""
    directory, _ = audited(spec, token)
    previous = selection(spec)[0]
    root = CACHE / spec["id"]
    root.mkdir(parents=True, exist_ok=True)
    pointer = root / "selection.json"
    if token == previous and pointer.is_file():
        try:
            if json.loads(pointer.read_text(encoding="utf-8"))[0] == token:
                return directory
        except (ValueError, TypeError, KeyError, IndexError):
            pass
    tmp = root / ("." + stamp() + ".tmp")
    try:
        with tmp.open("x", encoding="utf-8") as handle:
            json.dump(list(dict.fromkeys((token, previous))), handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, pointer)
    finally:
        tmp.unlink(missing_ok=True)
    return directory


def blender(script, params, log, *, path=None, source=None, timeout=240):
    args = [str(blender_path(path)), "--background", "--factory-startup", "--disable-autoexec"]
    if source:
        check(
            source.is_file() and source.suffix.lower() == ".blend", "Expected an editable .blend source"
        )
        args.append(str(source.resolve()))
    args.extend(["--python-exit-code", "1", "--python", str(TOOLS / script), "--", *map(str, params)])
    with log.open("xb") as out:
        result = subprocess.run(
            args, cwd=log.parent, stdout=out, stderr=subprocess.STDOUT, timeout=timeout
        )
    if result.returncode:
        tail = log.read_text(encoding="utf-8", errors="replace").splitlines()[-14:]
        raise AssetError("Blender failed\n" + "\n".join(tail))


def tiling(overrides):
    """Validate UV repeats per metre and resolve each material once."""
    tiles = {}
    for entry in overrides:
        key, _, value = entry.partition("=")
        check(key not in tiles, f"Duplicate scale for {key}")
        # These paints have authored, repeating UV0 maps. Applying this to
        # a solid color makes the controls appear to work without any effect.
        check(
            key in {"Ceramic", "Lagoon", "Titanium", "Brass", "Ochre", "Vermilion", "Drive", "Signal"},
            f"{key} has no tiled finish",
        )
        rate = float(value)
        check(0.01 <= rate <= 16, f"{key}: choose 0.01 to 16 tiles per metre")
        tiles[key] = rate
    return tiles


def build(spec, *, source=None, path=None, repeats=()):
    check(not (source and repeats), "Edit UVs in Blender when using a manual source")
    tiles = tiling(repeats)
    key = spec["id"]
    root = CACHE / key
    root.mkdir(parents=True, exist_ok=True)
    token = stamp()
    dest = location(spec, token)
    with tempfile.TemporaryDirectory(prefix="review-", dir=root) as stage:
        tmp = Path(stage)
        blender(
            "author.py",
            [
                ROOT / "art" / (key + ".json"),
                tmp,
                "export" if source else "create",
                json.dumps(tiles, sort_keys=True),
            ],
            tmp / "export.log",
            path=path,
            source=source,
        )
        check((tmp / "source.blend").is_file(), "Missing editable Blender source")
        stats = verify_pair(tmp, spec)
        record = {
            "id": key,
            "revision": spec["revision"],
            "design": spec,
            "token": token,
            "models": stats,
            "source": "manual Blender edit" if source else "procedural recipe",
            "repeat_overrides": tiles,
            "review": "pending",
            "flight": "untested",
        }
        (tmp / "record.json").write_text(
            json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        # Rename the finished folder on this volume. An earlier failure cannot affect the current study.
        tmp.rename(dest)
    return token, dest, stats
