"""Bounded low-latency streams over the local Docker CLI. No screen or sound recordings."""

from collections import deque
from contextlib import suppress
from dataclasses import dataclass
import struct
import subprocess
from threading import Event, Lock, Thread
from time import monotonic

from tools.lab.session import Desktop, UHD, UHD_VIEW, require

HEADER = struct.Struct("<III")
SIZES = {(640, 480), UHD_VIEW, UHD}
RATE = 44_100
CHANNELS = 2
CHUNK = 2048 * CHANNELS * 2
VIDEO = """
mkdir /tmp/flight-view || { echo 'A viewer is already attached' >&2; exit 1; }
trap 'rmdir /tmp/flight-view' EXIT
flight-view
"""
SOUND = """
parec --device=flight.monitor --latency-msec=20 --raw --format=s16le --rate=44100 --channels=2 </dev/null &
monitor=$!
trap 'kill "$monitor" 2>/dev/null || true; wait "$monitor" || true' EXIT
read -r stop || true
"""


@dataclass(frozen=True)
class Frame:
    width: int
    height: int
    jpeg: bytes


def receive(stream):
    header = stream.read(HEADER.size)
    if not header:
        raise EOFError("The viewer bridge stopped")
    require(len(header) == HEADER.size, "Truncated frame header")
    size, width, height = HEADER.unpack(header)
    if size == width == height == 0:
        return None
    require((width, height) in SIZES and 4 <= size <= 32 * 1024 * 1024, "Unexpected frame header")
    data = stream.read(size)
    require(len(data) == size and data[:2] == b"\xff\xd8" and data[-2:] == b"\xff\xd9", "Invalid frame")
    return Frame(width, height, data)


def start_child(desk, script):
    require(desk.id and desk.viewer, "Start a local --viewer desktop first")
    return subprocess.Popen(
        [*desk.docker, "exec", "-i", desk.id, "sh", "-ec", script],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=None,
    )


def close_child(proc):
    if proc is None:
        return
    with suppress(OSError, ValueError):
        proc.stdin.close()
    try:
        proc.wait(timeout=3)
    except subprocess.TimeoutExpired:
        # The subprocess is our local pipe. This never stops the client in Wine.
        proc.terminate()
        proc.wait(timeout=3)
    proc.stdout.close()


class Bridge:
    def __init__(self, desk: Desktop, *, audio=True, fps=60):
        require(desk.id and desk.viewer, "Start a local --viewer desktop first")
        require(1 <= fps <= 120, "Choose a stream rate between 1 and 120")
        self.desk = desk
        self.wide = desk.wide_active is True
        self.audio = audio
        self.interval = 1.0 / fps
        self.images = deque(maxlen=1)
        self.samples = deque(maxlen=6)
        self.received = 0
        self.stopped = Event()
        self.closed = Event()
        self.lock = Lock()
        self.workers = []
        self.errors = deque()
        self.video = None
        self.sound = None

    def __enter__(self):
        try:
            script = "export FLIGHT_WIDE=1\n" + VIDEO if self.wide else VIDEO
            self.video = start_child(self.desk, script)
            self.start(self._frames)
            if self.audio:
                self.sound = start_child(self.desk, SOUND)
                self.start(self._samples)
            return self
        except BaseException:
            self.close()
            raise

    def __exit__(self, *_):
        self.close()

    def start(self, fn):
        thread = Thread(target=self._guard, args=(fn,), daemon=True)
        thread.start()
        self.workers.append(thread)

    def _guard(self, fn):
        try:
            fn()
        except (EOFError, OSError, ValueError, RuntimeError) as exc:
            if not self.stopped.is_set():
                self.errors.append(str(exc))
                self.closed.set()

    def send(self, line):
        require(line.isascii() and 0 < len(line) < 80 and line.isprintable(), "Invalid viewer command")
        with self.lock:
            if self.stopped.is_set():
                return
            self.video.stdin.write(line.encode("ascii") + b"\n")
            self.video.stdin.flush()

    def _frames(self):
        while not self.stopped.is_set():
            t0 = monotonic()
            self.send("frame")
            if self.stopped.is_set():
                break
            frame = receive(self.video.stdout)
            if frame is None:
                self.closed.set()
                return
            require(
                ((frame.width, frame.height) == UHD) == self.wide,
                "Viewer capture mode mismatch. Rebuild the lab viewer image.",
            )
            self.images.append(frame)
            self.stopped.wait(max(0, self.interval - (monotonic() - t0)))

    def _samples(self):
        while not self.stopped.is_set():
            samples = self.sound.stdout.read(CHUNK)
            if len(samples) != CHUNK:
                raise EOFError("The virtual audio output stopped")
            self.received += 1
            self.samples.append(samples)

    def check(self):
        if self.errors:
            raise RuntimeError(self.errors[0])
        return not self.closed.is_set()

    def close(self):
        if self.stopped.is_set():
            return
        with self.lock:
            self.stopped.set()
            if self.video:
                with suppress(OSError, ValueError):
                    self.video.stdin.write(b"reset\nclose\n")
                    self.video.stdin.flush()
        # Stop the monitor before the video pipe, also on an early window close.
        if self.sound:
            with suppress(OSError, ValueError):
                self.sound.stdin.write(b"close\n")
                self.sound.stdin.flush()
        for worker in self.workers:
            worker.join(timeout=1)
        close_child(self.sound)
        close_child(self.video)
        self.images.clear()
        self.samples.clear()
