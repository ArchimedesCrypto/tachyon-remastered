"""Estimate focal length from independent frame summaries, without a reference mesh."""

from dataclasses import dataclass
from itertools import combinations
import math
import statistics

from .session import require
from .survey import parse

LANDMARKS = ("7e477c88ce53bda3", "b7777635340881c3", "eb6837404713fdaa")
PALETTES = {"4d118319", "031d2a4e", "a6e066fb"}
LIMITS = dict(zip(LANDMARKS, (1, 2, 1)))


@dataclass(frozen=True)
class Fit:
    count: int
    focal: float
    individual: tuple
    lengths: tuple
    deviation: tuple


def observation(rows):
    """Reject repeated, flat or clipped regions. Each position is a bounds estimate."""
    found = {}
    palettes = set()
    for row in rows:
        tag = row["material"]
        if tag not in LANDMARKS or row["palette"] not in PALETTES:
            continue
        if tag in found or (row["format"], row["depth"], row["write"], row["blend"]) != (5, 2, 1, 0):
            return None
        if row["batches"] > LIMITS[tag] or row["triangles"] < 2:
            return None
        palettes.add(row["palette"])
        left, top, right, bottom, q0, q1 = (
            row[k] for k in ("left", "top", "right", "bottom", "min_z", "max_z")
        )
        if not (
            1.125 < left < right < 638.875
            and 1.125 < top < bottom < 478.875
            and right - left > 0.1
            and bottom - top > 0.1
            and 0.0001 < q0 <= q1 < min(1, q0 * 1.7)
        ):
            return None
        distance = 0.5 * (1 / q0 + 1 / q1)
        found[tag] = (
            (0.5 * (left + right) - 320) * distance,
            (240 - 0.5 * (top + bottom)) * distance,
            distance,
        )
    if len(palettes) != 1 or len(found) != 3:
        return None
    return tuple(found[tag] for tag in LANDMARKS)


def fit(observations):
    """Fit common f² by minimizing changes in the three squared distances across views."""
    frames = list(dict.fromkeys(obs for obs in observations if obs is not None))
    require(len(frames) >= 3, "Need three or more complete views")
    parts = []
    for i, j in combinations(range(3), 2):
        square, axial = [], []
        for obs in frames:
            x, y, z = (a - b for a, b in zip(obs[i], obs[j]))
            square.append(x * x + y * y)
            axial.append(z * z)
        avg_s, avg_a = statistics.fmean(square), statistics.fmean(axial)
        den = sum((v - avg_a) ** 2 for v in axial)
        num = -sum((s - avg_s) * (a - avg_a) for s, a in zip(square, axial))
        require(
            den > 1e-9 and 0 < num / den < 10000**2, "Insufficient motion or inconsistent observations"
        )
        parts.append((num, den, square, axial))
    f2 = sum(p[0] for p in parts) / sum(p[1] for p in parts)
    scales, lengths, deviation = [], [], []
    for num, den, square, axial in parts:
        scales.append(math.sqrt(num / den))
        distances = [math.sqrt(s / f2 + a) for s, a in zip(square, axial)]
        avg = statistics.fmean(distances)
        require(avg > 0, "Degenerate calibration")
        lengths.append(avg)
        deviation.append(max(abs(d / avg - 1) for d in distances))
    return Fit(len(frames), math.sqrt(f2), tuple(scales), tuple(lengths), tuple(deviation))


def calibrate(paths):
    observations = []
    for path in paths:
        require(path.suffix == ".tsv" and path.stat().st_size <= 256_000, "Use a frame survey")
        observations.append(observation(parse(path.read_text("ascii"))))
    return fit(observations)
