"""Restore the installed opening locally. Run python -m tools.intro.restore_intro
--pilot first, then run without flags. Requires OpenCV, NumPy, FFmpeg and the
MSVC/SDK player build environment. Extract the following release under the
main checkout's .local/tools/realesrgan/ (exe and models side by side):
https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip
SHA256 abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d
"""

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

from tachyon.inventory import locate
from tools.intro import build

FPS = 15
FRAMES = 936
SIZE = (2880, 2160)
MODELS = ("realesrgan-x4plus", "realesr-animevideov3")
# Zero-based decode indices and crop centres in retail pixel coordinates.
DETAILS = {
    55: (301, 243),
    205: (410, 202),
    275: (295, 200),
    300: (289, 213),
    430: (485, 106),
    533: (315, 335),
    731: (157, 202),
    780: (322, 175),
    834: (355, 259),
    915: (409, 245),
}


def title_card(index):
    return 37 <= index <= 63 or 872 <= index <= 932


def prefilter(frame, index):
    if title_card(index):
        return frame
    # Smooth small steps across codec block boundaries only. Range gating
    # protects isolated bright points and high-contrast edges.
    smooth = cv2.bilateralFilter(frame, 5, 10, 1.3)
    out = frame.copy()
    for offset in (7, 8):
        out[offset::8] = smooth[offset::8]
        out[:, offset::8] = smooth[:, offset::8]
    return out


def decode(movie, directory, pilot):
    directory.mkdir()
    cap = cv2.VideoCapture(str(movie), cv2.CAP_FFMPEG)
    try:
        if not cap.isOpened() or cap.get(cv2.CAP_PROP_FPS) != FPS:
            raise ValueError(f"Expected {FPS} fps in {movie}")
        for i in range(FRAMES):
            ok, frame = cap.read()
            if not ok or frame.shape != (480, 640, 3):
                raise ValueError(f"Invalid source frame {i}")
            if not pilot or i in DETAILS:
                if not cv2.imwrite(str(directory / f"{i:04}.png"), prefilter(frame, i)):
                    raise OSError(f"Cannot write frame {i}")
        if cap.read()[0]:
            raise ValueError("Unexpected extra frames")
    finally:
        cap.release()


def upscale(exe, inputs, model):
    outputs = inputs.parent / model
    outputs.mkdir()
    subprocess.run(
        [
            exe,
            "-i",
            inputs,
            "-o",
            outputs,
            "-n",
            model,
            "-s",
            "4",
            "-g",
            "0",
            "-t",
            "640",
            "-j",
            "2:1:2",
            "-f",
            "png",
        ],
        cwd=exe.parent,
        check=True,
    )
    if set(p.name for p in outputs.glob("*.png")) != set(
        p.name for p in inputs.glob("*.png")
    ):
        raise ValueError(f"Incomplete {model} output")
    return outputs


def read_frame(directory, index, scale):
    frame = cv2.imread(str(directory / f"{index:04}.png"))
    if frame is None or frame.shape != (480 * scale, 640 * scale, 3):
        raise ValueError(f"Invalid image {directory} frame {index}")
    return frame


def pilot_sheet(inputs, candidates, dest):
    rows = []
    for i, (x, y) in DETAILS.items():
        crops = []
        for folder, scale in [(inputs, 1), *((p, 4) for p in candidates)]:
            frame = read_frame(folder, i, scale)
            crop = frame[
                (y - 34) * scale : (y + 34) * scale, (x - 60) * scale : (x + 60) * scale
            ]
            crops.append(cv2.resize(crop, (480, 272), interpolation=cv2.INTER_CUBIC))
        row = np.hstack(crops)
        for j, label in enumerate(("Input", *MODELS)):
            cv2.putText(
                row, f"{i}  {label}", (j * 480 + 8, 20), 0, 0.5, (180, 245, 255)
            )
        rows.append(row)
    if not cv2.imwrite(str(dest), np.vstack(rows)):
        raise OSError(dest)


def polish(source, neural, index):
    """Retain the original palette and small highlights without temporal filtering."""
    size = (2560, 1920)
    low = cv2.resize(neural, (640, 480), interpolation=cv2.INTER_AREA)
    delta = cv2.subtract(source, low, dtype=cv2.CV_32F)
    correction = cv2.GaussianBlur(delta, (0, 0), 1.25)
    corrected = cv2.add(neural, cv2.resize(correction, size), dtype=cv2.CV_8U)
    base = cv2.resize(source, size, interpolation=cv2.INTER_CUBIC)
    # Real-ESRGAN can turn dim stars into bright coloured flecks. In sparse
    # fields give most of the weight to the original point spread instead.
    gray = cv2.cvtColor(source, cv2.COLOR_BGR2GRAY)
    sky = np.clip((8.0 - cv2.blur(gray, (11, 11)).astype(np.float32)) / 6, 0, 1)
    weight = 0.13 + 0.67 * sky
    if title_card(index) or 64 <= index <= 73:
        # Include the end of the NovaLogic dissolve over the star field.
        # Protect tiny legal marks, and keep the source's intentional soft
        # focus in the first frames. Never threshold the luminous strokes.
        weight[185:300, 60:580] = 0.12 if index >= 44 else 0.65
        if index <= 73:
            weight[229:243, 477:490] = 1
        else:
            weight[242:285, 550:570] = 1
        blur = cv2.GaussianBlur(corrected, (5, 5), 1.1)
        sharp = cv2.addWeighted(corrected, 1.22, blur, -0.22, 0)
        # Bound edge enhancement by the adjacent intensities to avoid halos.
        corrected = cv2.max(
            cv2.erode(corrected, None), cv2.min(sharp, cv2.dilate(corrected, None))
        )
    weight = cv2.resize(weight, size)
    result = cv2.blendLinear(base, corrected, weight, 1 - weight)
    if 44 <= index <= 73:
        # The ident has thin echo lines next to the main strokes. Remove
        # sub-pixel ridges only within the wordmark, sparing the small type.
        logo = result[210 * 4 : 245 * 4, 160 * 4 : 477 * 4]
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        clean = cv2.morphologyEx(logo, cv2.MORPH_OPEN, kernel)
        strength = min(1.0, (74 - index) / 9)
        logo[:] = cv2.addWeighted(clean, strength, logo, 1 - strength, 0)
    if title_card(index):
        text = result[185 * 4 : 286 * 4, 60 * 4 : 570 * 4]
        text[:] = cv2.medianBlur(text, 3)
    # Limit invented highlights to the local source envelope. A shared
    # ceiling avoids tinting neutral edges and keeps fades frame-specific.
    peak = cv2.dilate(source.max(axis=2), np.ones((5, 5), np.uint8))
    ceiling = cv2.add(peak, 4)
    if not 37 <= index <= 43:
        ceiling[peak <= 2] = 0
    result = cv2.resize(result, SIZE, interpolation=cv2.INTER_CUBIC)
    return cv2.min(result, cv2.cvtColor(cv2.resize(ceiling, SIZE), cv2.COLOR_GRAY2BGR))


def encoder(source, movie):
    width, height = SIZE
    return [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{width}x{height}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        source,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        "scale=out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-profile:v",
        "high",
        "-level:v",
        "5.1",
        "-crf",
        "14",
        "-pix_fmt",
        "yuv420p",
        "-fps_mode",
        "passthrough",
        "-af",
        f"aresample=48000,atrim=end_sample={FRAMES * 48000 // FPS}",
        "-ac",
        "2",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-movflags",
        "+faststart",
        movie,
    ]


def encode(source, inputs, outputs, movie):
    with subprocess.Popen(encoder(source, movie), stdin=subprocess.PIPE) as process:
        with process.stdin:
            for i in range(FRAMES):
                frame = polish(read_frame(inputs, i, 1), read_frame(outputs, i, 4), i)
                process.stdin.write(memoryview(frame))
                if (i + 1) % 60 == 0:
                    print(f"Encoded {i + 1}/{FRAMES}", flush=True)
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, process.args)


def verify(movie, player):
    data = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie], timeout=30
    )
    video, audio = json.loads(data)["streams"]
    for stream in (video, audio):
        if (
            float(stream["start_time"]) != 0
            or float(stream["duration"]) != FRAMES / FPS
        ):
            raise ValueError("Incorrect stream timing")
    if (
        video["codec_name"],
        video["pix_fmt"],
        video["width"],
        video["height"],
        video["avg_frame_rate"],
        video["r_frame_rate"],
        int(video["nb_frames"]),
    ) != ("h264", "yuv420p", *SIZE, "15/1", "15/1", FRAMES):
        raise ValueError("Unexpected picture format or cadence")
    if (audio["codec_name"], audio["channels"], audio["sample_rate"]) != (
        "aac",
        2,
        "48000",
    ):
        raise ValueError("Expected 48 kHz stereo AAC")
    return build.probe_player(player, movie, [SIZE])


SHOTS = {
    55: "NovaLogic presents",
    275: "Bridge console",
    300: "Crewman",
    430: "Station and Earth",
    533: "Patrol fighters",
    780: "Refinery attack",
    834: "Impact",
    915: "Tachyon: The Fringe",
}


def selected_frames(movie, size):
    # Decode from the beginning, including Bink's inter-frame dependencies.
    # FFmpeg uses the MP4's declared matrix for the RGB conversion.
    select = "+".join(f"eq(n\\,{i})" for i in SHOTS)
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-i",
            movie,
            "-an",
            "-vf",
            "select=" + select,
            "-fps_mode",
            "passthrough",
            "-pix_fmt",
            "bgr24",
            "-f",
            "rawvideo",
            "pipe:1",
        ]
    )
    return np.frombuffer(raw, np.uint8).reshape(len(SHOTS), size[1], size[0], 3)


def comparison(source, movie, dest):
    originals = selected_frames(source, (640, 480))
    restored = selected_frames(movie, SIZE)
    rows = []
    for (index, scene), before, after in zip(SHOTS.items(), originals, restored):
        # Same field of view on both sides. The right inset is 1:1 in the PNG.
        x, y = (round(v * SIZE[0] / 640) for v in DETAILS[index])
        x = min(max(x, 480), SIZE[0] - 480)
        crops = []
        for frame in (cv2.resize(before, SIZE, interpolation=cv2.INTER_CUBIC), after):
            full = cv2.resize(frame, (960, 720), interpolation=cv2.INTER_AREA)
            crop = frame[y - 216 : y + 216, x - 480 : x + 480]
            crops.append(np.vstack([full, np.full((4, 960, 3), 45, np.uint8), crop]))
        label = np.full((72, 1932, 3), (32, 23, 16), np.uint8)
        for offset, text in [
            (20, f"{index:03}   {scene}    /    Retail 640x480"),
            (992, "4K Neural Restored    /    2880x2160    /    Detail 1:1"),
        ]:
            cv2.putText(
                label,
                text,
                (offset, 47),
                cv2.FONT_HERSHEY_DUPLEX,
                0.92,
                (245, 231, 210),
                1,
                cv2.LINE_AA,
            )
        divider = np.full((1156, 12, 3), (32, 23, 16), np.uint8)
        rows.extend([label, np.hstack([crops[0], divider, crops[1]])])
    if not cv2.imwrite(str(dest), np.vstack(rows)):
        raise OSError(dest)


def preflight(source, player, work):
    test = work / "test.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-i",
            source,
            "-t",
            "1",
            "-vf",
            f"scale={SIZE[0]}:{SIZE[1]}",
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level:v",
            "5.1",
            "-crf",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-ar",
            "48000",
            "-c:a",
            "aac",
            "-b:a",
            "320k",
            "-movflags",
            "+faststart",
            test,
        ],
        check=True,
    )
    print(build.probe_player(player, test, [SIZE], 1000))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pilot", action="store_true", help="Compare both models on ten frames"
    )
    args = parser.parse_args()
    local = build.main_root() / ".local"
    exe = local / "tools/realesrgan/realesrgan-ncnn-vulkan.exe"
    if not exe.is_file():
        parser.error(f"Install Real-ESRGAN at {exe}")
    source = locate() / "tachyon.bik"
    out = local / "cinematics-v2"
    player = build.compile_player(out)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        preflight(source, player, work)
        inputs = work / "input"
        decode(source, inputs, args.pilot)
        outputs = upscale(exe, inputs, MODELS[0])
        if args.pilot:
            other = upscale(exe, inputs, MODELS[1])
            pilot_sheet(inputs, [outputs, other], out / "tachyon_intro_pilot.png")
            return
        movie = work / "tachyon_intro_restored.mp4"
        encode(source, inputs, outputs, movie)
        print(verify(movie, player))
        sheet = work / "tachyon_intro_restored_compare.png"
        comparison(source, movie, sheet)
        movie.replace(out / movie.name)
        sheet.replace(out / sheet.name)


if __name__ == "__main__":
    main()
