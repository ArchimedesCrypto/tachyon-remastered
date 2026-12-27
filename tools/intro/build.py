"""Build the x86 launcher helper and stage the local movie into a release directory."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from tools.probe import compiler_environment

HERE = Path(__file__).resolve().parent
RESTORED_SIZE = (2880, 2160)
PLAYER_SIZES = (RESTORED_SIZE, (2560, 1920), (1440, 1080))


def main_root():
    if not shutil.which("git"):
        return HERE.parents[1]
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=HERE,
        capture_output=True,
        text=True,
    )
    return HERE.parents[1] if common.returncode else Path(common.stdout.strip()).parent


def find_movie():
    if override := os.environ.get("TACHYON_INTRO_MP4"):
        return Path(override).resolve()
    roots = (HERE.parents[1], main_root())
    for name in (
        "tachyon_intro_restored_60fps.mp4",
        "tachyon_intro_restored.mp4",
        "tachyon_intro_remaster.mp4",
    ):
        for root in roots:
            movie = root / ".local/cinematics-v2" / name
            if movie.is_file():
                return movie
    return movie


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


def probe_player(player, movie, sizes=PLAYER_SIZES, duration_ms=62400):
    probe = subprocess.run(
        [player, "--probe", movie.resolve()], capture_output=True, text=True, timeout=20
    )
    result = probe.stdout.strip()
    if probe.returncode or result not in {
        f"OK duration_ms={duration_ms} video={w}x{h} audio=1" for w, h in sizes
    }:
        raise ValueError(f"Unexpected Media Foundation result: {result}")
    return result


def stage_movie(player, source):
    # Preserve the restoration's AAC bitstream. Legacy fpcm needs trimming
    # and conversion because MFPlay may silently drop it.
    audio = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=codec_name,channels,duration",
                "-of",
                "json",
                source,
            ],
            timeout=20,
        )
    )["streams"]
    if not audio:
        raise ValueError("Intro has no audio")
    copy_audio = (
        audio[0]["codec_name"] == "aac"
        and audio[0]["channels"] == 2
        and audio[0].get("duration") == "62.400000"
    )
    audio_args = (
        ["-c:a", "copy"]
        if copy_audio
        else [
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
        ]
    )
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
                *audio_args,
                "-movflags",
                "+faststart",
                movie,
            ],
            check=True,
            timeout=180,
        )
        result = probe_player(player, movie)
        movie.replace(target)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--movie", "--source", type=Path, default=find_movie())
    args = parser.parse_args()
    print(stage_movie(compile_player(args.directory), args.movie))


if __name__ == "__main__":
    main()
