"""Measure one local game installation, without running any code from it."""

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import re

from .archive import FormatError, Region, directory, image_size, package, sector

APP = "32760"
MANIFEST = f"appmanifest_{APP}.acf"
ORION = ("ORION.PAK", "ORN_VC.PAK", "ORIONGLS.PAK", "ORISHDW.PAK")
VISUALS = frozenset("PAK OCF PAL PCX BMP PSD PIX HUD MNU BDF ANM SEN NWS ITM DES".split())
OBSERVED = VISUALS | {"SPX", "JOB", "MPC"}
MODULES = ("space.exe", "Tachyon.exe", "Hw_d3d.dll", "Hw_3dfx.dll")
BANKS = ("Gameanim.sbf", "Menubgs.sbf", "Solanims.sbf", "Ttfmusic.sbf")


def manifest_location(apps: Path) -> tuple[Path, str] | None:
    """Only use the install directory and build ID from Tachyon's Steam manifest."""
    manifest = apps / MANIFEST
    if not manifest.is_file():
        return None
    text = manifest.read_text(encoding="utf-8-sig", errors="replace")
    fields = dict(re.findall(r'"(appid|installdir|buildid)"\s+"([^"]*)"', text))
    name = fields.get("installdir", "")
    if fields.get("appid") != APP or not name or name in (".", "..") or re.search(r"[/\\:]", name):
        return None
    return apps / "common" / name, fields.get("buildid", "unknown")


def steam_libraries(steam: Path):
    yield steam / "steamapps"
    index = steam / "steamapps" / "libraryfolders.vdf"
    if index.is_file():
        text = index.read_text(encoding="utf-8-sig", errors="replace")
        for raw in re.findall(r'"path"\s+"([^"]+)"', text):
            yield Path(raw.replace("\\\\", "\\")) / "steamapps"


def locate(explicit: Path | None = None) -> Path:
    supplied = explicit or os.environ.get("TACHYON_DIR")
    if supplied:
        root = Path(supplied).expanduser().resolve()
        if (root / "Tachyon.pff").is_file():
            return root
        raise FileNotFoundError("Expected Tachyon.pff in the specified game directory")
    if os.name == "nt":
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                steam = Path(winreg.QueryValueEx(key, "SteamPath")[0])
        except OSError:
            steam = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam"
        for apps in steam_libraries(steam):
            found = manifest_location(apps)
            if found and (found[0] / "Tachyon.pff").is_file():
                return found[0].resolve()
    raise FileNotFoundError("Steam app 32760 not found. Supply --game PATH or set TACHYON_DIR")


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def loose_fingerprint(root: Path, catalog: dict[str, dict]) -> str:
    """Compare known loose resources even when filenames and sizes remain unchanged."""
    # Use paths enumerated by the host. Archive names are never treated as paths.
    files = {p.name.upper(): p for p in root.iterdir() if p.is_file()}
    combined = hashlib.sha256()
    for name, entry in sorted(catalog.items()):
        if "loose_bytes" in entry:
            combined.update(name.encode("ascii") + b"\0")
            combined.update(bytes.fromhex(digest(files[name])))
    return combined.hexdigest()


def module(path: Path) -> dict:
    """Read only the executable header for architecture and memory planning."""
    with path.open("rb") as stream:
        data = Region(stream, path.name, 0, path.stat().st_size)
        if data.read(0, 2) != b"MZ":
            raise FormatError(f"{path.name}: expected a Windows module")
        (position,) = data.fields(60, "I")
        magic, machine, flags = data.fields(position, "4sH16xH")
        if magic != b"PE\0\0":
            raise FormatError(f"{path.name}: missing PE signature")
    return {
        "bytes": data.size,
        "machine": {0x14C: "x86", 0x8664: "x64"}.get(machine, hex(machine)),
        "large_address_aware": bool(flags & 0x20),
        "sha256": digest(path),
    }


def movie(path: Path) -> dict:
    with path.open("rb") as stream:
        data = Region(stream, path.name, 0, path.stat().st_size)
        magic, frames, width, height, rate, scale, audio = data.fields(0, "4s4xI8x4I4xI")
        if magic != b"BIKf" or not all((frames, width, height, rate, scale)):
            raise FormatError(f"{path.name}: unrecognized Bink video header")
    return dict(
        frames=frames,
        width=width,
        height=height,
        fps=[rate, scale],
        seconds=round(frames * scale / rate, 3),
        audio_tracks=audio,
    )


@dataclass
class Inventory:
    summary: dict
    references: dict[str, list[str]]
    catalog: dict[str, dict]


def scan_archive(path: Path) -> Inventory:
    """Use the base PFF as a reproducible reference. Never assume loose file priority."""
    loose = {
        p.name.upper(): p.stat().st_size
        for p in path.parent.iterdir()
        if p.suffix[1:].upper() in OBSERVED and p.is_file()
    }
    counts, overlays, versions, image_counts, sides = (Counter() for _ in range(5))
    refs = defaultdict(list)
    models = {}
    catalog = {}
    entities = 0
    with path.open("rb") as stream:
        stride, entries = directory(Region(stream, path.name, 0, path.stat().st_size))
        for name, entry in sorted(entries.items()):
            ext = name.rsplit(".", 1)[1] if "." in name else "(none)"
            counts[ext] += 1
            if ext not in OBSERVED:
                continue
            item = {"base_bytes": entry.size}
            if name in loose:
                overlays[ext] += 1
                item["loose_bytes"] = loose[name]
            if ext == "SPX":
                labels, number = sector(entry)
                entities += number
                for key in sorted(labels):
                    refs[key].append(name)
                item.update(type_count=len(labels), entities=number)
            elif ext == "PAK":
                info, sizes = package(entry, detail=name in ORION)
                versions[info["version"]] += 1
                sides.update(sizes)
                models[name] = info
                item.update(info)
            elif ext == "PCX":
                dims = image_size(entry)
                if dims:
                    item["width"], item["height"] = dims
                    image_counts["standard_headers"] += 1
                    if dims == (640, 480):
                        image_counts["640x480"] += 1
                else:
                    image_counts["other_headers"] += 1
            catalog[name] = item

    summary = {
        "archive": {
            "bytes": path.stat().st_size,
            "sha256": digest(path),
            "directory_stride": stride,
            "entries": len(entries),
            "by_extension": dict(counts),
        },
        "possible_overrides_by_extension": dict(overlays),
        "unmatched_loose_count": len(loose.keys() - entries.keys()),
        "packages": {
            "versions": dict(versions),
            "v2003_collision": sum(bool(p.get("collision")) for p in models.values()),
            "v2003_animation": sum(bool(p.get("animation")) for p in models.values()),
            "v2003_textures": sum(sides.values()),
            "longest_side_up_to_64": sum(v for k, v in sides.items() if k <= 64),
            "longest_side_over_256": sum(v for k, v in sides.items() if k > 256),
            "max_side": max(sides, default=0),
        },
        "pcx": dict(image_counts),
        "sectors": {
            "type_names": len(refs),
            "file_type_pairs": sum(map(len, refs.values())),
            "entity_records": entities,
            "hypergate_files": len(refs.get("HYPER_GATE", [])),
        },
        "orion_candidates": {n: catalog[n] for n in ORION if n in catalog},
        "pilot_names": {
            name: catalog[name]
            for name in ("ORION.DES", "ORIONAGT.DES", "ORION.HUD", "MAKOAGT.DES", "MAKO.HUD")
            if name in catalog
        },
    }
    return Inventory(summary, dict(refs), catalog)


def scan(root: Path) -> Inventory:
    inventory = scan_archive(root / "Tachyon.pff")
    manifest = manifest_location(root.parent.parent) if root.parent.name.lower() == "common" else None
    inventory.summary["steam_build"] = (
        manifest[1] if manifest and manifest[0].resolve() == root.resolve() else None
    )
    inventory.summary["modules"] = {
        name: module(root / name) for name in MODULES if (root / name).is_file()
    }
    clip = root / "tachyon.bik"
    inventory.summary["loose_movie"] = movie(clip) if clip.is_file() else None
    if clip.is_file():
        inventory.catalog[clip.name.upper()] = {"loose_bytes": clip.stat().st_size}
    banks = {}
    for name in BANKS:
        path = root / name
        if not path.is_file():
            continue
        with path.open("rb") as stream:
            data = Region(stream, name, 0, path.stat().st_size)
            signature, start, count = data.fields(0, "4s12xII")
            if signature != b"SBF0" or start != 24:
                raise FormatError(f"{name}: unknown bank layout")
            data.require(start, count * 32)
            banks[name] = {"loose_bytes": data.size, "directory_entries": count}
            inventory.catalog[name.upper()] = banks[name]
    inventory.summary["banks"] = banks
    inventory.summary["tracked_loose_sha256"] = loose_fingerprint(root, inventory.catalog)
    return inventory
