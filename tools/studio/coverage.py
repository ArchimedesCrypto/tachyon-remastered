"""Estimate projected texel coverage from the checked, original study exports.

Group only by the embedded map actually sampled. Use no installed game data.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from math import isfinite

import numpy as np

from tools.probe import accessor, unpack_glb
from .contract import check
from . import library

# The same logical lens as registration.h, with 4:3 content in a UHD display.
FOCAL = 686.21
VIEWS = {
    "bow": (0, 0, 1),
    "aft": (0, 0, -1),
    "profile": (1, 0, 0),
    "plan": (0, 1, 0),
    "orbit": (0.64, 0.47, 0.79),
}


@dataclass(frozen=True)
class Surface:
    maps: tuple[str, ...]
    points: np.ndarray
    coords: np.ndarray


def export_surfaces(path, audit):
    """Read only the two checked exports. Their mesh transforms are baked."""
    raw = path.read_bytes()
    check(
        len(raw) == audit["bytes"] and sha256(raw).hexdigest() == audit["sha256"],
        f"Export changed since validation: {path.name}",
    )
    doc, blob = unpack_glb(raw)
    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        material = doc["materials"][primitive["material"]]
        pbr = material["pbrMetallicRoughness"]
        names = set()
        for owner, key in (
            (pbr, "baseColorTexture"),
            (pbr, "metallicRoughnessTexture"),
            (material, "emissiveTexture"),
        ):
            if key in owner:
                tex = doc["textures"][owner[key]["index"]]
                names.add(doc["images"][tex["source"]]["name"])
        if not names:
            continue
        attrs = primitive["attributes"]
        pos = np.asarray(accessor(doc, blob, attrs["POSITION"], "VEC3"), dtype=float)
        uv = np.asarray(accessor(doc, blob, attrs["TEXCOORD_0"], "VEC2"), dtype=float)
        tri = np.asarray(accessor(doc, blob, primitive["indices"], "SCALAR"), dtype=int).reshape(-1, 3)
        yield Surface(tuple(sorted(names)), pos[tri], uv[tri])


def camera(axis):
    """Three orthogonal columns, screen right, up and toward the eye."""
    eye = np.asarray(axis, dtype=float)
    check(
        eye.shape == (3,) and np.isfinite(eye).all() and np.linalg.norm(eye) > 1e-8,
        "Invalid viewing direction",
    )
    eye = eye / np.linalg.norm(eye)
    up = [0, 1, 0] if abs(eye[1]) < 0.99 else [0, 0, -1]
    right = np.cross(up, eye)
    right /= np.linalg.norm(right)
    return np.column_stack((right, np.cross(eye, right), eye))


def frame(corners, height, focal):
    """Find the camera range that gives the projected box its requested height."""
    check(isfinite(height) and height > 0 and isfinite(focal) and focal > 0, "Invalid preview scale")
    low = max(0.0, corners[:, 2].max()) + 1e-6
    high = low + max(1.0, 2 * focal * np.max(np.abs(corners[:, 1])) / height)
    for _ in range(48):
        mid = (low + high) / 2
        h = np.ptp(focal * corners[:, 1] / (mid - corners[:, 2]))
        if h > height:
            low = mid
        else:
            high = mid
    check(abs(h - height) < 1e-4, "Cannot frame this box")
    return high


def determinant(q):
    return q[:, 0, 0] * q[:, 1, 1] - q[:, 0, 1] * q[:, 1, 0]


def density(points, uv, range_, focal, size):
    """Projected area and least-resolved texel direction per front face.

    Differentiate the perspective divide at the 3D centroid. The inverse
    screen derivative times the UV derivative is a 2x2 pixel-to-texel map.
    Its smaller singular value detects stretches even on skewed triangles.
    """
    depth = range_ - points[:, :, 2]
    check(np.isfinite(depth).all() and (depth > 0).all(), "Lens crosses geometry")
    image = points[:, :, :2] * (focal / depth[:, :, None])
    area = 0.5 * determinant(image[:, 1:] - image[:, :1])
    front = area > 1.0e-8
    p = points[front]
    c = p.mean(axis=1)
    d = (range_ - c[:, 2])[:, None, None]
    edge = p[:, 1:] - p[:, :1]
    screen = (edge[:, :, :2] + c[:, None, :2] * edge[:, :, 2:] / d) * (focal / d)
    texel = (uv[front, 1:] - uv[front, :1]) * np.asarray(size)
    # Explicit batched inverse. Collapsed UVs are legitimate zero-density
    # samples and remain in area totals.
    inv = screen[:, ::-1, ::-1].transpose(0, 2, 1).copy()
    inv[:, 0, 1] *= -1
    inv[:, 1, 0] *= -1
    rate = (inv @ texel) / determinant(screen)[:, None, None]
    trace = np.sum(rate * rate, axis=(1, 2))
    det = np.abs(determinant(rate))
    largest = np.sqrt(0.5 * (trace + np.sqrt(np.maximum(0, trace * trace - 4 * det * det))))
    least = np.divide(det, largest, out=np.zeros_like(det), where=largest > 0)
    check(np.isfinite(least).all(), "Invalid texel footprint")
    return area[front], least


def summarize(area, least):
    """Return a density floor for 95 percent of the projected area."""
    if not len(area):
        return None
    check((area > 0).all() and (least >= 0).all(), "Invalid coverage sample")
    rank = least.argsort(kind="stable")
    weights = area[rank].cumsum()
    total = weights[-1]

    def value(fraction):
        return float(least[rank[np.searchsorted(weights, total * fraction)]])

    return {
        "area_px2": round(float(total), 3),
        "p05_texels_px": round(value(0.05), 5),
        "median_texels_px": round(value(0.5), 5),
        "below_one_pct": round(100 * float(area[least < 1.0 - 1e-8].sum() / total), 3),
        "collapsed_pct": round(100 * float(area[least < 1e-8].sum() / total), 3),
    }


def study(spec, token=library.BUNDLED, display=2160):
    """Measure at the switch, then at a close inspection framing."""
    check(display in (480, 1080, 1440, 2160), "Select a supported 4:3 viewport height")
    directory, stats = library.audited(spec, token)
    textures = stats["near"]["textures"]
    box = np.asarray(
        list(
            product(
                *zip(
                    np.minimum(stats["near"]["minimum"], stats["far"]["minimum"]),
                    np.maximum(stats["near"]["maximum"], stats["far"]["maximum"]),
                )
            )
        ),
        dtype=float,
    )
    focal = FOCAL * display / 480
    switch = spec["levels"][0]["min_height_px"]
    report = []
    for level in ("near", "far"):
        surfaces = list(export_surfaces(directory / (level + ".glb"), stats[level]))
        for view, direction in VIEWS.items():
            basis = camera(direction)
            hull = box @ basis
            rotated = [(s, s.points @ basis) for s in surfaces]
            # Keep the whole box inside a 90 percent wide, 80 percent high
            # window at close range. This is a sizing test, not a pose fit.
            close = max(
                frame(hull[:, [1, 0, 2]], display * 1.2, focal), frame(hull, display * 0.8, focal)
            )
            origins = [("switch", frame(hull, switch, focal))]
            if level == "near":
                origins.append(("close", close))
            for framing, depth in origins:
                data = {}
                for s, points in rotated:
                    for name in s.maps:
                        tex = textures[name]
                        pair = density(points, s.coords, depth, focal, (tex["width"], tex["height"]))
                        data.setdefault(name, []).append(pair)
                span = np.ptp(hull[:, :2] * focal / (depth - hull[:, 2:]), axis=0)
                for name in sorted(data):
                    values = summarize(*(np.concatenate(arr) for arr in zip(*data[name])))
                    if values is None:
                        continue
                    info = textures[name]
                    report.append(
                        {
                            "level": level,
                            "view": view,
                            "framing": framing,
                            "width_px": round(float(span[0]), 1),
                            "height_px": round(float(span[1]), 1),
                            "texture": name,
                            "size": [info["width"], info["height"]],
                            **values,
                        }
                    )
    return {
        "study": spec["id"],
        "revision": spec["revision"],
        "token": token,
        "display_height": display,
        "lens": FOCAL,
        "exports": {level: row["sha256"] for level, row in stats.items()},
        "samples": report,
    }


def describe(report):
    """Print worst view for each level, framing and map. Include light grids."""
    yield (
        f"{report['study']} {report['revision']} / {report['token']}   "
        f"{report['display_height']} px high   front faces, no occlusion"
    )
    yield "Level   Test    Map                  Size      View     P05 tex/px    Area <1"
    groups = {}
    for row in report["samples"]:
        key = (row["level"], row["framing"], row["texture"])
        if key not in groups or groups[key]["p05_texels_px"] > row["p05_texels_px"]:
            groups[key] = row
    for (level, framing, name), row in groups.items():
        size = "x".join(map(str, row["size"]))
        yield (
            f"{level:<7} {framing:<7} {name:<20} {size:<9} {row['view']:<8} "
            f"{row['p05_texels_px']:9.3f} {row['below_one_pct']:10.2f}%"
        )
