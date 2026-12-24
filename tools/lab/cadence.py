"""Measure the interval between two successive completed Glide draws in the offline lab."""

from dataclasses import asdict, dataclass
import json
import math
import re
import secrets
from statistics import median

from .session import CAPTURES, require


@dataclass(frozen=True)
class Memory:
    working: int
    peak: int
    committed: int
    available: int
    space: int


@dataclass(frozen=True)
class Sample:
    frequency: int
    start: Memory
    end: Memory
    intervals: tuple[tuple[int, int], ...]

    def summary(self):
        times = sorted(ticks * 1000 / self.frequency for ticks, _ in self.intervals)
        states = {state for _, state in self.intervals}
        count = len(times)
        return {
            "frames": count,
            "art": "mixed" if len(states) != 1 else ("on" if 1 in states else "off"),
            "seconds": round(sum(times) / 1000, 4),
            "fps": round(1000 * count / sum(times), 2),
            "median_ms": round(median(times), 3),
            "p95_ms": round(times[math.ceil(0.95 * count) - 1], 3),
            "p99_ms": round(times[math.ceil(0.99 * count) - 1], 3),
            "max_ms": round(times[-1], 3),
            "over_50_ms": sum(t > 50 for t in times),
            "over_100_ms": sum(t > 100 for t in times),
            "working_mib": round(self.end.working / 2**20, 2) or None,
            "committed_mib": round(self.end.committed / 2**20, 2) or None,
            "available_mib": round(self.end.available / 2**20, 2) if self.end.space else None,
        }


def parse(report, frames):
    """Reject partial or out-of-order data. Never import unstructured game log lines."""
    require(
        30 <= frames <= 3600 and report.isascii() and len(report) <= 128_000, "Invalid cadence sample"
    )
    lines = report.splitlines()
    if lines == ["failed\treset"]:
        raise ValueError("Renderer reset during the measurement")
    if lines == ["failed\tclock"]:
        raise ValueError("No usable performance clock")
    require(len(lines) == frames + 3, "Incomplete cadence sample")

    def numbers(line, label, count):
        fields = line.split("\t")
        require(len(fields) == count + 1 and fields[0] == label, "Unexpected cadence record")
        require(all(re.fullmatch("[0-9]{1,18}", field) for field in fields[1:]), "Invalid cadence value")
        return tuple(int(v) for v in fields[1:])

    def memory(line, label):
        m = Memory(*numbers(line, label, 5))
        require(
            m.available <= m.space and max(asdict(m).values()) <= 2**32, "Unexpected x86 memory size"
        )
        return m

    count, clock = numbers(lines[0], "cadence-1", 2)
    require(count == frames and 0 < clock <= 10**12, "Unexpected timing header")
    first = memory(lines[1], "start")
    last = memory(lines[2], "end")
    intervals = []
    for i, line in enumerate(lines[3:], 1):
        ticks, state = numbers(line, str(i), 2)
        require(0 < ticks <= clock * 600 and state in (0, 1), "Invalid frame interval")
        intervals.append((ticks, state))
    return Sample(clock, first, last, tuple(intervals))


REQUEST = """
set -C
test -f LabSurvey.enabled && test -d /tmp/flight-started ||
    { echo 'Start with --glide --survey and launch first' >&2; exit 1; }
mkdir /tmp/cadence-reader
name=LabCadence-$1
owned=no
cleanup() {
    if test "$owned" = yes && test -f "$name.pending"; then
        if test "$name.pending" -ef LabCadence.request; then unlink LabCadence.request; fi
        unlink "$name.pending"
    fi
    rmdir /tmp/cadence-reader
}
trap cleanup EXIT
trap 'exit 124' HUP INT TERM
test ! -e LabCadence.request && test ! -e "$name.ready" && test ! -e "$name.writing"
test ! -e "$name.pending"
printf '%s %s' "$1" "$2" > "$name.pending"
owned=yes
ln "$name.pending" LabCadence.request
until test -f "$name.ready"; do sleep 0.1; done
head -c 128001 "$name.ready"
unlink "$name.ready"
"""


def capture(desktop, title, frames=240):
    require(re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", title), "Use a short lowercase timing label")
    require(type(frames) is int and 30 <= frames <= 3600, "Choose 30 to 3600 intervals")
    folder = CAPTURES / desktop.name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (title + ".cadence.json")
    require(not path.exists(), "Choose a new timing label")
    token = secrets.token_hex(8)
    wait = max(60, frames // 2 + 15)
    report = desktop.run(
        "timeout", str(wait), "sh", "-ec", REQUEST, "cadence", token, str(frames), timeout=wait + 10
    )
    sample = parse(report, frames)
    data = {"version": 1, "summary": sample.summary(), **asdict(sample)}
    with path.open("x", encoding="ascii", newline="") as stream:
        json.dump(data, stream, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
    return path, data["summary"]
