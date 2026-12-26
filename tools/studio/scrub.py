"""Audit tracked files without printing matched personal data."""

import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zlib

from tools.probe import blender_path

ROOT = Path(__file__).resolve().parents[2]
RETAIL = {".pff", ".pak", ".pcx", ".bik", ".sbf", ".exe"}
# Keep literal signatures out of the source files scanned by this command.
PRIVATE = (b"/" + b"users/", b"/" + b"home/", b"app" + b"data", b".t3/" + b"worktrees")
WIDE = tuple(token.decode().encode("utf-16le") for token in PRIVATE)


def contents(path):
    data = path.read_bytes()
    if path.suffix.lower() == ".blend":
        if data.startswith(b"\x1f\x8b"):
            return gzip.decompress(data)
        if data.startswith(b"\x28\xb5\x2f\xfd"):
            import zstandard

            with zstandard.ZstdDecompressor().stream_reader(data) as stream:
                return stream.read()
    return data


def findings(relative, data):
    suffix = relative.suffix.lower()
    if ".local" in relative.as_posix().lower().split("/"):
        yield "private directory"
    if suffix in RETAIL:
        yield "retail binary"
    normalized = data.lower().replace(b"\\", b"/")
    if relative.as_posix() in {"tools/lab/session.py", "tools/lab/Dockerfile"}:
        normalized = re.sub(rb"/home[/]pilot\b", b"", normalized)
    if any(token in normalized for token in PRIVATE + WIDE):
        yield "user path"
    asset = relative.parts[0].lower() in {"assets", "art"} or suffix in {
        ".glb",
        ".blend",
    }
    if (
        b"steamapps" + b"/" in normalized
        or b"/" + b"steam/" in normalized
        or b"steamlibrary" + b"/" in normalized
        or b"/" + b"tachyon.pff" in normalized
        or (
            asset
            and b".pff" in normalized
            and re.search(rb"[a-z0-9_-][.]pff\b", normalized)
        )
    ):
        yield "retail path"


def blender(paths, output=None):
    with tempfile.TemporaryDirectory() as tmp:
        report = Path(tmp) / "result.json"
        subprocess.run(
            [
                blender_path(),
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--python-exit-code",
                "1",
                "--python",
                Path(__file__).with_name("_blend_privacy.py"),
                "--",
                report,
                output or "",
                *paths,
            ],
            cwd=tmp,
            stdout=subprocess.DEVNULL,
            check=True,
            timeout=600,
        )
        return json.loads(report.read_text())


def audit(root=ROOT):
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    names = tracked.split(b"\0")[:-1]
    blends = []
    issues = []
    for name in names:
        relative = Path(os.fsdecode(name))
        path = root / relative
        if path.is_symlink() or not path.is_file():
            issues.append((relative, "missing or unsafe file"))
            continue
        try:
            issues.extend(
                (relative, reason) for reason in findings(relative, contents(path))
            )
        except (OSError, EOFError, zlib.error):
            issues.append((relative, "unreadable file"))
            continue
        if path.suffix.lower() == ".blend":
            blends.append(path)
    if blends:
        for path, reasons in zip(blends, blender(blends), strict=True):
            issues.extend((path.relative_to(root), reason) for reason in reasons)
    for path, reason in issues:
        print(f"{path.as_posix()}  {reason}")
    print(
        f"{len(names)} tracked files, {len(blends)} Blender files, {len(issues)} findings"
    )
    return bool(issues)


def clean(path):
    if path.suffix.lower() != ".blend" or path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular .blend file")
    path = path.resolve()
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        candidate = Path(tmp) / "clean.blend"
        if (
            blender([path], candidate)[0]
            or list(findings(Path(path.name), contents(candidate)))
            or blender([candidate])[0]
        ):
            raise ValueError("Unsafe dependencies or paths remain, original retained")
        os.replace(candidate, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("audit")
    commands.add_parser("clean").add_argument("paths", type=Path, nargs="+")
    args = parser.parse_args()
    if args.command == "audit":
        return audit()
    for path in args.paths:
        clean(path)


if __name__ == "__main__":
    raise SystemExit(main())
