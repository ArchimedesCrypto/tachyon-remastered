"""Restore the installed opening locally. Run python -m tools.intro.restore_intro
--pilot first, then run without flags. Requires OpenCV, NumPy, FFmpeg and the
MSVC/SDK player build environment. Extract the following release under the
main checkout's .local/tools/realesrgan/ (exe and models side by side):
https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-windows.zip
SHA256 abc02804e17982a3be33675e4d471e91ea374e65b70167abc09e31acb412802d

Extract the following release under .local/tools/rife/ (exe alongside rife-v4.6):
https://github.com/nihui/rife-ncnn-vulkan/releases/download/20221029/rife-ncnn-vulkan-20221029-windows.zip
SHA256 d8e4d772d26cd8006ef0ad0bc82eb191b53c68677d1ae2f42506d74cbbbea606
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np

from tachyon.inventory import locate
from tools.intro import build
from tools.studio.cinematics_intro_full import EDITS

FPS = 15
FACTOR = 4
OUTPUT_FPS = FPS * FACTOR
RIFE = "rife-v4.6"
FRAMES = 936
SIZE = build.RESTORED_SIZE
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


def hard_cut(previous, current):
    # Histogram distance alone mistakes exposure jumps (e.g. 301) for edits.
    # Require a structural change too, so the camera can keep moving through it.
    histograms = [
        cv2.calcHist([gray], [0], None, [32], [0, 256]) for gray in (previous, current)
    ]
    if cv2.compareHist(*histograms, cv2.HISTCMP_BHATTACHARYYA) < 0.15:
        return False
    if current.min() == current.max():
        return True
    return cv2.matchTemplate(previous, current, cv2.TM_CCOEFF_NORMED)[0, 0] < 0.35


def shots(frames):
    # The edit list also marks fades and black holds that are too dark for
    # histogram detection. Keep any additional detected cuts inside each edit.
    cuts = set()
    previous = None
    for i, frame in enumerate(frames):
        small = cv2.resize(frame, (160, 120), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        if previous is not None and hard_cut(previous, gray):
            cuts.add(i)
        previous = gray
    print("Detected cuts", sorted(cuts), flush=True)
    for start, end, name in EDITS:
        boundaries = [start, *sorted(i for i in cuts if start < i < end), end]
        for left, right in zip(boundaries, boundaries[1:]):
            yield left, right, name == "black"


def prefilter(frame, index, neighbors=()):
    if title_card(index) or 64 <= index <= 73:
        return frame
    # Range-gate temporal samples per pixel in all three channels. Reject
    # motion and highlights, then smooth repeated texture and block steps.
    total = frame.astype(np.float32)
    norm = 1
    for near in neighbors:
        diff = cv2.absdiff(near, frame).max(axis=2).astype(np.float32)
        weight = np.maximum(1 - diff / 14, 0)[:, :, None] ** 2
        total += near * weight
        norm = norm + weight
    temporal = np.rint(total / norm).astype(np.uint8)
    smooth = cv2.fastNlMeansDenoising(temporal, None, 7, 5, 11)
    smooth = cv2.bilateralFilter(smooth, 5, 24, 1.4)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    stars = (cv2.blur(gray, (11, 11)) < 8) & (gray > 9)
    smooth[stars] = frame[stars]
    return smooth


def write_frame(path, frame):
    if not cv2.imwrite(str(path), frame, [cv2.IMWRITE_PNG_COMPRESSION, 1]):
        raise OSError(path)


def decode(movie, directory, pilot):
    directory.mkdir()
    frames = []
    cap = cv2.VideoCapture(str(movie), cv2.CAP_FFMPEG)
    try:
        if not cap.isOpened() or cap.get(cv2.CAP_PROP_FPS) != FPS:
            raise ValueError(f"Expected {FPS} fps in {movie}")
        for i in range(FRAMES):
            ok, frame = cap.read()
            if not ok or frame.shape != (480, 640, 3):
                raise ValueError(f"Invalid source frame {i}")
            frames.append(frame)
        if cap.read()[0]:
            raise ValueError("Unexpected extra frames")
    finally:
        cap.release()

    segments = list(shots(frames))

    def clean(i, start, end):
        neighbors = [frames[j] for j in (i - 1, i + 1) if start <= j < end]
        write_frame(directory / f"{i:04}.png", prefilter(frames[i], i, neighbors))

    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = [
            pool.submit(clean, i, start, end)
            for start, end, black in segments
            if not black
            for i in range(start, end)
            if not pilot or i in DETAILS
        ]
        for job in jobs:
            job.result()
    return segments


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
    """Retain the original palette and small highlights after denoising."""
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


def interpolate(exe, inputs, outputs, sequence, start, end, black):
    """Map a half-open source shot to exactly four output ticks per frame."""
    count = (end - start) * FACTOR
    print(f"Rendering [{start}, {end})", flush=True)
    if black:
        blank = sequence.parent / "black.png"
        if not blank.exists():
            write_frame(blank, np.zeros((*SIZE[::-1], 3), np.uint8))
        for tick in range(start * FACTOR, end * FACTOR):
            (sequence / f"{tick:08}.png").hardlink_to(blank)
        return

    with tempfile.TemporaryDirectory(dir=sequence.parent) as tmp:
        anchors = Path(tmp) / "anchors"
        motion = Path(tmp) / "motion"
        anchors.mkdir()
        motion.mkdir()

        def prepare(i):
            frame = polish(read_frame(inputs, i, 1), read_frame(outputs, i, 4), i)
            write_frame(anchors / f"{i:04}.png", frame)

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(prepare, range(start, end)))
        if end - start > 1:
            # This release uses t = k * input_count / output_count, then
            # clamps to the final anchor. N*4 gives exact quarter intervals.
            subprocess.run(
                [
                    exe,
                    "-i",
                    anchors,
                    "-o",
                    motion,
                    "-m",
                    RIFE,
                    "-g",
                    "0",
                    "-j",
                    "3:2:4",
                    "-n",
                    str(count),
                ],
                cwd=exe.parent,
                check=True,
            )
        for k in range(count):
            target = sequence / f"{start * FACTOR + k:08}.png"
            if k >= count - FACTOR:
                # Never interpolate the final interval across a cut.
                target.hardlink_to(anchors / f"{end - 1:04}.png")
            else:
                (motion / f"{k + 1:08}.png").rename(target)


def encoder(source, movie, pilot=False):
    frames = OUTPUT_FPS if pilot else FRAMES * FACTOR
    return [
        "ffmpeg",
        "-nostdin",
        "-v",
        "error",
        "-xerror",
        "-framerate",
        str(OUTPUT_FPS),
        "-start_number",
        str(37 * FACTOR if pilot else 0),
        "-i",
        movie.parent / "sequence/%08d.png",
        "-i",
        source,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-t",
        str(frames / OUTPUT_FPS),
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
        "5.2",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-fps_mode",
        "passthrough",
        "-af",
        f"aresample=48000,atrim=end_sample={frames * 48000 // OUTPUT_FPS}",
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


def verify(movie, player, pilot=False):
    frames = OUTPUT_FPS if pilot else FRAMES * FACTOR
    data = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-of", "json", movie], timeout=30
    )
    video, audio = json.loads(data)["streams"]
    for stream in (video, audio):
        if (
            float(stream["start_time"]) != 0
            or float(stream["duration"]) != frames / OUTPUT_FPS
        ):
            raise ValueError("Incorrect stream timing")
    if (
        video["codec_name"],
        video["profile"],
        video["level"],
        video["pix_fmt"],
        video["width"],
        video["height"],
        video["avg_frame_rate"],
        video["r_frame_rate"],
        int(video["nb_frames"]),
    ) != ("h264", "High", 52, "yuv420p", *SIZE, "60/1", "60/1", frames):
        raise ValueError("Unexpected picture format or cadence")
    if (audio["codec_name"], audio["channels"], audio["sample_rate"]) != (
        "aac",
        2,
        "48000",
    ):
        raise ValueError("Expected 48 kHz stereo AAC")
    return build.probe_player(player, movie, [SIZE], frames * 1000 // OUTPUT_FPS)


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


def selected_frames(movie, size, indices):
    # Decode from the beginning, including Bink's inter-frame dependencies.
    # FFmpeg uses the MP4's declared matrix for the RGB conversion.
    select = "+".join(f"eq(n\\,{i})" for i in indices)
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
    return np.frombuffer(raw, np.uint8).reshape(len(indices), size[1], size[0], 3)


def comparison(source, previous, movie, dest):
    # At the half-tick sample the two 15 fps movies still show frame 533.
    samples = [(i, 0, name) for i, name in SHOTS.items()]
    samples.append((533, 2, "Patrol midpoint"))
    samples.sort()
    indices = list(SHOTS)
    originals = selected_frames(source, (640, 480), indices)
    columns = [("Retail 640x480", dict(zip(indices, originals)))]
    if previous.is_file():
        old = selected_frames(previous, SIZE, indices)
        columns.append(("Previous 15 fps", dict(zip(indices, old))))
    ticks = [i * FACTOR + offset for i, offset, _ in samples]
    restored = selected_frames(movie, SIZE, ticks)
    rows = []
    for (index, offset, scene), after in zip(samples, restored):
        x, y = (round(v * SIZE[0] / 640) for v in DETAILS[index])
        tiles = []
        sources = [(name, frames[index]) for name, frames in columns]
        for name, frame in [*sources, ("Clean 60 fps", after)]:
            label = np.full((64, 640, 3), (32, 23, 16), np.uint8)
            detail = "1:1 detail"
            if frame.shape[:2] == (480, 640):
                frame = cv2.resize(frame, SIZE, interpolation=cv2.INTER_CUBIC)
                detail = "4.5x detail"
            for y0, line in [
                (25, f"{name}   /   {detail}"),
                (51, f"{index + offset / FACTOR:g}   {scene}"),
            ]:
                cv2.putText(
                    label,
                    line,
                    (16, y0),
                    cv2.FONT_HERSHEY_DUPLEX,
                    0.65,
                    (245, 231, 210),
                    1,
                    cv2.LINE_AA,
                )
            full = cv2.resize(frame, (640, 480), interpolation=cv2.INTER_AREA)
            crop = frame[y - 176 : y + 176, x - 320 : x + 320]
            tiles.append(
                np.vstack([label, full, np.full((4, 640, 3), 45, np.uint8), crop])
            )
        rows.append(np.hstack(tiles))
    write_frame(dest, np.vstack(rows))


def preflight(source, player, work):
    test = work / "test.mp4"
    subprocess.run(encoder(source, test, pilot=True), check=True)
    print(verify(test, player, pilot=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pilot", action="store_true", help="Compare both models on ten frames"
    )
    args = parser.parse_args()
    local = build.main_root() / ".local"
    exe = local / "tools/realesrgan/realesrgan-ncnn-vulkan.exe"
    rife = local / "tools/rife/rife-ncnn-vulkan.exe"
    for tool in [exe] if args.pilot else [exe, rife]:
        if not tool.is_file():
            parser.error(f"Missing {tool}")
    cv2.setNumThreads(1)
    source = locate() / "tachyon.bik"
    out = local / "cinematics-v2"
    player = build.compile_player(out)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        work = Path(tmp)
        inputs = work / "input"
        segments = decode(source, inputs, args.pilot)
        outputs = upscale(exe, inputs, MODELS[0])
        if args.pilot:
            other = upscale(exe, inputs, MODELS[1])
            pilot_sheet(inputs, [outputs, other], out / "tachyon_intro_pilot.png")
            return
        sequence = work / "sequence"
        sequence.mkdir()
        for start, end, black in segments:
            interpolate(rife, inputs, outputs, sequence, start, end, black)
            if start == 37:
                preflight(source, player, work)
        movie = work / "tachyon_intro_restored_60fps.mp4"
        subprocess.run(encoder(source, movie), check=True)
        print(verify(movie, player))
        sheet = work / "tachyon_intro_60fps_compare.png"
        comparison(source, out / "tachyon_intro_restored.mp4", movie, sheet)
        movie.replace(out / movie.name)
        sheet.replace(out / sheet.name)


if __name__ == "__main__":
    main()
