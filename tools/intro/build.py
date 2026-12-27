"""Build the x86 launcher helper and stage the local movie into a release directory."""

import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from tools.probe import compiler_environment

HERE = Path(__file__).resolve().parent


def find_movie():
    if override := os.environ.get("TACHYON_INTRO_MP4"):
        return Path(override).resolve()
    relative = Path(".local/cinematics-v2/tachyon_intro_remaster.mp4")
    local = HERE.parents[1] / relative
    if local.is_file():
        return local
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=HERE,
        capture_output=True,
        text=True,
    )
    return local if common.returncode else Path(common.stdout.strip()).parent / relative


def compile_player(directory):
    env = compiler_environment()
    compiler = shutil.which("cl", path=env["PATH"])
    if not compiler:
        raise FileNotFoundError("Install the MSVC x86 compiler and Windows SDK")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory.resolve() / "Binkplay.exe"
    with tempfile.TemporaryDirectory() as work:
        subprocess.run(
            [
                compiler,
                "/nologo",
                "/std:c++17",
                "/EHsc",
                "/O2",
                "/MT",
                "/W4",
                "/DUNICODE",
                "/D_UNICODE",
                str(HERE / "binkplay_shim.cpp"),
                "/Fe:" + str(target),
                "/link",
                "/Brepro",
                "/SUBSYSTEM:WINDOWS",
                "/MACHINE:X86",
                "user32.lib",
                "gdi32.lib",
                "shell32.lib",
                "ole32.lib",
                "mfuuid.lib",
            ],
            env=env,
            cwd=work,
            check=True,
            timeout=120,
        )
    return target


def stage_movie(player, source):
    # MFPlay may silently drop MP4 fpcm. Keep the original 1872 frames and
    # timestamps, trim the 33 ms audio overhang, and encode stereo AAC-LC.
    target = player.with_name("LabIntro.mp4")
    with tempfile.TemporaryDirectory(dir=player.parent) as work:
        movie = Path(work) / target.name
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-i",
                source,
                "-map",
                "0:v:0",
                "-map",
                "0:a:0",
                "-c:v",
                "copy",
                "-af",
                "atrim=end=62.4",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "aac",
                "-b:a",
                "320k",
                "-movflags",
                "+faststart",
                movie,
            ],
            check=True,
            timeout=180,
        )
        probe = subprocess.run(
            [player, "--probe", movie.resolve()],
            capture_output=True,
            text=True,
            timeout=20,
        )
        result = probe.stdout.strip()
        if probe.returncode or result != "OK duration_ms=62400 video=1440x1080 audio=1":
            raise ValueError(f"Unexpected Media Foundation result: {result}")
        movie.replace(target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--movie", type=Path, default=find_movie())
    args = parser.parse_args()
    print(stage_movie(compile_player(args.directory), args.movie))


if __name__ == "__main__":
    main()
