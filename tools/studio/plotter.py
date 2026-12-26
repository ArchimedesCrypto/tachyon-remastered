"""Draw an orthographic shipyard plan directly from our Blender study geometry.

Project the uppermost surface at each sample. A change of material or
elevation gives a visible line. No game image is needed to author a plate.
"""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from tools.probe import accessor, unpack_glb

from . import library
from .contract import check


# Logical position within the 256 square. Reserve the lower right for the
# live performance gauges and the upper right for the game's mount labels.
CENTER = (79, 131)
PLOT = (144, 185)
SIZE = 1280


def orthographic(doc, blob):
    groups = []
    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        position = primitive["attributes"]["POSITION"]
        xyz = np.asarray(accessor(doc, blob, position, "VEC3"), dtype=np.float32)
        index = np.asarray(accessor(doc, blob, primitive["indices"], "SCALAR")).reshape(-1, 3)
        groups.append((xyz, index, primitive["material"]))
    points = np.vstack([xyz for xyz, _, _ in groups])
    lower, upper = points.min(0), points.max(0)
    span = upper - lower
    check(np.isfinite(points).all() and np.all(span > 0), "Invalid drawing extents")
    scale = min(PLOT[0] / span[0], PLOT[1] / span[2])
    center = (lower + upper) / 2

    # In our glTF profile +Z is the bow and +Y is up. Looking down and
    # facing forward puts the pilot's right at negative X.
    def project(v):
        return np.column_stack(
            (
                CENTER[0] - (v[:, 0] - center[0]) * scale,
                CENTER[1] - (v[:, 2] - center[2]) * scale,
                1 + (v[:, 1] - lower[1]) * scale,
            )
        )

    triangles = np.vstack([project(v)[index] for v, index, _ in groups])
    roles = np.concatenate([np.full(len(index), role, np.int32) for _, index, role in groups])
    anchors = {
        node["name"][7:]: project(np.array([node["translation"]]))[0, :2]
        for node in doc["nodes"]
        if node["name"].startswith("anchor.")
    }
    return triangles, roles, anchors


def rasterize(triangles, roles, width):
    """Rasterize small faces in similarly sized blocks with a bounded scratch area."""
    check(width in (256, 512, 1280), "Unexpected plot size")
    check(len(roles) == len(triangles) and np.all((roles >= 0) & (roles < 255)), "Unknown pen")
    shape = triangles[:, :, :2] * (width / 256) - 0.5
    lo = np.maximum(np.ceil(shape.min(1)).astype(int), 0)
    hi = np.minimum(np.floor(shape.max(1)).astype(int), width - 1)
    a, b, c = shape.transpose(1, 0, 2)
    u, v = b - a, c - a
    area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    dims = hi - lo + 1
    valid = np.all(dims > 0, axis=1) & (np.abs(area) > 1e-7)
    pixels = np.where(valid, dims[:, 0] * dims[:, 1], 0)
    field = np.zeros(width * width, np.int32)
    for power in range(int(pixels.max()).bit_length()):
        limit = 2**power
        candidates = np.flatnonzero((pixels >= limit) & (pixels < 2 * limit))
        step = max(1, 131072 // limit)
        for start in range(0, len(candidates), step):
            ids = candidates[start : start + step]
            i = ids[:, None]
            j = np.arange(pixels[ids].max())[None, :]
            x = lo[i, 0] + j % dims[i, 0]
            y = lo[i, 1] + j // dims[i, 0]
            dx, dy = x - a[i, 0], y - a[i, 1]
            r = (dx * v[i, 1] - dy * v[i, 0]) / area[i]
            s = (dy * u[i, 0] - dx * u[i, 1]) / area[i]
            keep = (r >= -1e-6) & (s >= -1e-6) & (r + s <= 1.000001) & (j < pixels[i])
            z = (1 - r - s) * triangles[i, 0, 2] + r * triangles[i, 1, 2] + s * triangles[i, 2, 2]
            # Depth first, with a deterministic pen index for coincident faces.
            colour = (
                np.rint(z[keep] * 1024).astype(np.int32) * 256
                + np.broadcast_to(roles[i], keep.shape)[keep]
            )
            np.maximum.at(field, (x + y * width)[keep], colour)
    return field.reshape(width, width)


def strokes(field):
    z = (field >> 8).astype(np.float32) / 1024
    spacing = 256 / len(field)
    silhouette = field > 0
    edges = np.zeros_like(z)
    rim = np.zeros_like(z)
    for axis in (0, 1):
        left, right = (np.roll(field, n, axis) for n in (-1, 1))
        step = (left & 255) != (right & 255)
        slope = np.abs((left >> 8) + (right >> 8) - 2 * (field >> 8)) / (1024 * spacing)
        edges = np.maximum(edges, np.maximum(0.76 * step, np.clip(slope * 0.78 - 0.035, 0, 1)))
        rim = np.maximum(rim, (left > 0) != (right > 0))
    return z, silhouette, edges, rim


def sheet(doc, blob, width=SIZE, *, galspan=False):
    triangles, roles, pins = orthographic(doc, blob)
    z, inside, edge, rim = strokes(rasterize(triangles, roles, width))
    y, x = (np.indices((width, width), dtype=np.float32) + 0.5) * (256 / width)
    rgb = np.zeros((width, width, 4), np.float32)

    def pen(mask, colour):
        nonlocal rgb
        rgb = np.maximum(rgb, np.asarray(mask, np.float32)[..., None] * np.array(colour, np.float32))

    # Plotter grid, labelled by small and large ticks. No static statistics.
    plot = (x > 4) & (x < 154) & (y > 28) & (y < 234)
    dx = np.abs((x - CENTER[0] + 6) % 12 - 6)
    dy = np.abs((y - CENTER[1] + 6) % 12 - 6)
    # Keep Sable's blue-green glass for Bora. GalSpan uses a violet grid
    # behind the green phosphor, with the same reserved space for labels.
    pen(plot, (16, 8, 28, 192) if galspan else (4, 16, 24, 192))
    grid = (54, 35, 78, 227) if galspan else (16, 48, 56, 227)
    pen(plot & ((dx < 0.12) | (dy < 0.12)), grid)
    pen(plot & (dx < 0.47) & (dy < 0.47), (38, 90, 99, 245))
    pen(plot & (dy < 0.22) & (np.abs(x - 79) > 71), (72, 148, 158, 255))
    pen(plot & (dx < 0.22) & (np.abs(y - 131) > 99), (72, 148, 158, 255))
    rgb[inside] = (5, 32, 22, 255) if galspan else (5, 26, 40, 255)
    fill = (27, 108, 74, 255) if galspan else (27, 105, 118, 255)
    pen(inside * (0.28 + z / max(z.max(), 1) * 0.7), fill)
    pen(edge, (57, 221, 137, 255) if galspan else (57, 212, 218, 255))
    pen(rim, (164, 255, 202, 255) if galspan else (154, 251, 241, 255))

    def line(start, end, radius, colour):
        a, b = start
        u, v = end[0] - a, end[1] - b
        f = np.clip(((x - a) * u + (y - b) * v) / max(u * u + v * v, 1e-5), 0, 1)
        d = np.hypot(x - a - f * u, y - b - f * v)
        pen(np.clip((radius - d) * width / 256 + 0.5, 0, 1), colour)

    def dot(p, colour):
        d = np.hypot(x - p[0], y - p[1])
        pen(np.clip(1.25 - 3.5 * np.abs(d - 2.26), 0, 1), colour)
        pen(d < 0.82, colour)

    brass, aqua = (255, 181, 68, 255), (64, 223, 231, 255)
    for sign in (-1, 1):
        for bottom in (-1, 1):
            k = (79 + 75 * sign, 131 + bottom * 103)
            line(k, (k[0] - 7 * sign, k[1]), 0.43, aqua)
            line(k, (k[0], k[1] - 7 * bottom), 0.43, aqua)
    for name in ("muzzle.port", "muzzle.starboard"):
        point = pins[name]
        dot(point, brass)
        line((point[0], point[1] - 2.5), (point[0], 20.5), 0.23, brass)
    line((pins["muzzle.port"][0], 20.5), (178, 20.5), 0.23, brass)
    bay = pins["pilot"]
    dot(bay, aqua)
    line((bay[0] + 2.6, bay[1]), (124, bay[1]), 0.23, aqua)
    line((124, bay[1]), (161, 41), 0.23, aqua)
    line((161, 41), (178, 41), 0.23, aqua)
    return Image.fromarray(np.rint(rgb).clip(0, 255).astype(np.uint8))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=library.FLYABLE)
    parser.add_argument("output", type=Path)
    parser.add_argument("--token", default=library.BUNDLED)
    args = parser.parse_args()
    directory, report = library.audited(library.specification(args.study), args.token)
    data = (directory / "near.glb").read_bytes()
    check(sha256(data).hexdigest() == report["near"]["sha256"], "Study changed after validation")
    plate = sheet(*unpack_glb(data), galspan=args.study in library.GALSPAN)
    with args.output.open("xb") as stream:
        plate.save(stream, "PNG")


if __name__ == "__main__":
    main()
