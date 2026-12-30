"""Retail-calibrated runway profiles and continuous approach clearance."""

from pathlib import Path
import os
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from tachyon.inventory import locate
from tests.test_ocf_starbases_a import blocked
from tests.test_renderer import HERE, compile_fixture
from tools.glide import model, registry
from tools.studio import cinematics_stations as cinema
from tools.studio import library, ocf_probe as probe
from tools.studio.starbase_docks import bays, STATIONS

# In socket space, +Z is outward. Extents below are independent of the
# generated mesh. Heights bound the swept fuselage, not just a ray.
LAND = (-313.603, 322.925, 50, 0.45, 40)
LIMITS = {
    "sol_starbase": (-483.727, -10.334, 27, -14, 13.8),
    "mira_vista_shipyard": LAND,
    "ganymede_station": LAND,
    "atlantic_casino": LAND,
    "alpha_starbase": (-292.126, -54.469, 50, -17.7, 24),
    "bora_station": (-364.083, 12.703, 38, -28, 0),
    "galspan_station": (-344.478, -5.444, 20, -1.55, 18),
    "frontier_starbase": (-260.697, -23.04, 50, -19.5, 23),
    "mystery_starbase": (-547.91, -30.009, 50, -25.7, 40),
}


def corridors(name, local):
    start, _, width, low, high = LIMITS[name]
    x, y, z = local.transpose(2, 0, 1)

    def box(back, front, top):
        return x + width, width - x, y - low, top - y, z - back, front - z

    yield box(start + 0.001, max(1200, z.max() + 1), high)
    if name == "galspan_station":
        width = 21
        yield box(-245, 900, 18)
    if name == "sol_starbase":
        yield box(-450, -48, 22)
        yield x, 95 - x, y + 14, 12 - y, z + 270, -115 - z
        yield x - 37, 95 - x, y + 18, 12 - y, z + 270, -115 - z
    if name == "bora_station":
        yield box(-202, 900, 27)


def pavement(tris, stations, ceiling, skip_markers=False):
    """Intersect the centre plane, then cast down onto the actual pavement."""
    x = tris[:, :, 0]
    tri = tris[(x.min(1) <= 0) & (x.max(1) > 0)]
    other = np.roll(tri, 1, axis=1)
    cross = (tri[:, :, 0] > 0) != (other[:, :, 0] > 0)
    a, b = tri[cross], other[cross]
    lines = (a + (b - a) * (a[:, 0] / (a[:, 0] - b[:, 0]))[:, None]).reshape(-1, 2, 3)
    dy, dz = np.diff(lines, axis=1)[:, 0, 1:].T
    # Short raised marker bars on the retail Bora apron are separate from its slope.
    lines = lines[(abs(dz) > 1e-6) & (abs(dy) < 0.05 * abs(dz))]
    if skip_markers:
        lines = lines[np.ptp(lines[:, :, 2], axis=1) > 9]
    a, b = lines.transpose(1, 0, 2)
    t = (stations[:, None] - a[:, 2]) / (b[:, 2] - a[:, 2])
    heights = a[:, 1] + t * (b[:, 1] - a[:, 1])
    return np.where((t >= 0) & (t <= 1) & (heights < ceiling), heights, -np.inf).max(1)


def sightline(tri, a, b):
    """Two-sided segment/triangle test, with the camera and ship as endpoints."""
    v, e, f = tri.transpose(1, 0, 2)
    e, f = e - v, f - v
    d = b - a
    p = np.cross(d, f)
    q = np.cross(a - v, e)

    def dot(x, y):
        return np.einsum("ij,ij->i", x, y)

    det = dot(e, p)
    valid = abs(det) > 1e-9
    det[~valid] = 1
    u, w, t = dot(a - v, p) / det, (q @ d) / det, dot(f, q) / det
    return np.any(valid & (u >= 0) & (w >= 0) & (u + w <= 1) & (t >= 0) & (t <= 1))


def trajectory(entries, name, arrival):
    """Use the studio's estimated world registration and linear SEN timing."""
    shots = dict(cinema.SHOTS)
    for key, stem in (("mystery", "SBMY01DO"), ("frontier", "SBFR01DO")):
        shots[key + "_dock"] = (stem, *shots[key + "_leave"][1:])
    shots["sol_leave"] = (
        "SBEA01LE",
        "sol_starbase",
        "kite",
        0,
        (0, 0, 0),
        0,
        (0, 0, 0),
        46,
    )
    suffix = "_dock" if arrival else "_leave"
    key = next(
        (k for k, v in shots.items() if v[1] == name and k.endswith(suffix)), None
    )
    if key:
        with patch.dict(cinema.SHOTS, shots):
            script, *_ = cinema.decode(entries, key)
    else:
        # LAND_DOCK stations have no individual SHOTS registration. Exercise
        # both sockets with the generic DOCK-relative scripts, facing inward
        # and staged 12 units above the pavement origin.
        assert LIMITS[name] == LAND
        script = probe.config(entries["SB01DOCK.SEN" if arrival else "SB01LEAV.SEN"])
    frames = cinema.v.rows(script, "FRAME_")
    cameras = cinema.v.rows(script, "CAMERA_FRAME_")
    if key == "sol_dock":
        assert len(frames) == 34
    # pose expects a TIME even on pause-only camera rows.
    for group, row in script.items():
        if group.startswith("CAMERA_FRAME_") and "TIME" not in dict(row):
            script[group] = [*row, ("TIME", dict(row).get("PAUSE", [0]))]

    def times(rows):
        t = 0
        yield t
        for row in rows:
            for field in ("TIME", "PAUSE"):
                t += row.get(field, [0])[0]
                yield t

    moves = sorted(set(times(frames)))
    cuts = sorted(set(times(cameras)))
    samples = sorted(
        set(
            cuts
            + [t - 1e-6 for t in cuts[1:]]
            + list(np.arange(0, cuts[-1], 1 / cinema.FPS))
        )
    )
    init = dict(script["INIT"])

    def pose(t):
        if key:
            pos, _, _, eye, *_ = cinema.pose(key, script, t)
            return pos, eye
        pos = cinema.v.track(frames, t, "PLAYER_MOVETO", init["PLAYER_POS"]) / 10
        eye = cinema.v.orbit(cinema.v.track(cameras, t, "MOVETO_R", init["CAMERA"]))
        return tuple(v * [-1, 1, -1] + [0, 12, 0] for v in (pos, eye))

    with patch.dict(cinema.SHOTS, shots):
        path = np.array([pose(t)[0] for t in moves])
        rays = [(t, *pose(t)) for t in samples]
    return path, rays, shots[key][2] if key else "kite"


def candidates(tri):
    lo, hi = tri.min(1), tri.max(1)

    def select(a, b, radius=0):
        lower, upper = np.minimum(a, b) - radius, np.maximum(a, b) + radius
        mask = (hi[:, 2] >= lower[2]) & (lo[:, 2] <= upper[2])
        for i in (0, 1):
            mask &= (hi[:, i] >= lower[i]) & (lo[:, i] <= upper[i])
        return tri[mask]

    return select


def check_path(case, local, reference, name, arrival, trajectory_data):
    path, rays, ship = trajectory_data
    # Cull distant station modules once for the whole shot.
    bounds = np.vstack([path, *(ray[1:] for ray in rays)])
    # Cover the horizontal half-diagonal even while yawing across the apron.
    width, _, length = library.specification(ship)["bounds_m"]
    span = np.hypot(width, length) / 2
    # GalSpan stages the 4.2-unit-tall Pegasus under a low entrance lintel.
    radius = np.array([span, 4 if name == "galspan_station" else 6, span])
    lower, upper = bounds.min(0) - radius, bounds.max(0) + radius
    select = candidates(candidates(local)(lower, upper))
    stock = candidates(candidates(reference)(lower, upper))
    # Enclose each continuous move in a padded box. The runway profiles
    # separately guard wing clearance along the main approach.
    for a, b in zip(path, path[1:]):
        tri = select(a, b, radius)
        lo, hi = np.minimum(a, b) - radius, np.maximum(a, b) + radius
        planes = tuple(
            d
            for axis in range(3)
            for d in (tri[:, :, axis] - lo[axis], hi[axis] - tri[:, :, axis])
        )
        case.assertIsNone(blocked(tri, planes), (a, b))
    for t, pos, eye in rays:
        if sightline(select(eye, pos), eye, pos):
            # Alpha and Frontier stage the arrival camera behind the outer
            # shell for part of a shot. Only accept reference occlusion.
            case.assertTrue(
                arrival
                and name in ("alpha_starbase", "frontier_starbase")
                and sightline(stock(eye, pos), eye, pos),
                (t, eye, pos),
            )


class StarbaseDocks(unittest.TestCase):
    def test_runways(self):
        try:
            locate()
        except FileNotFoundError:
            self.skipTest("Retail archive not installed")
        self.assertEqual(set(STATIONS), set(LIMITS))
        with probe.retail() as entries:
            for name, stem in STATIONS.items():
                parts = probe.assemble(entries, stem + ".OCF")
                ref = probe.triangles(parts)
                folder = library.location(library.specification(name), library.BUNDLED)
                near = probe.glb_triangles(folder / "near.glb")
                # engine_catalog applies a single near-derived transform to both LODs.
                # The packet divisor cancels between position and calibrated scale.
                scale = np.ptp(ref.reshape(-1, 3), 0) / np.ptp(near.reshape(-1, 3), 0)
                offset = ref.min((0, 1)) - near.min((0, 1)) * scale
                docks = list(bays(parts))
                self.assertEqual(
                    len(docks), 2 if stem in ("GANYMEDE", "ATLCITY") else 1
                )
                paths = {a: trajectory(entries, name, a) for a in (True, False)}
                start, end, _, low, _ = LIMITS[name]
                stations = np.linspace(start + 0.03, end - 0.03, 37)
                for lod, mesh in (
                    ("near", near),
                    ("far", probe.glb_triangles(folder / "far.glb")),
                ):
                    tri = mesh * scale + offset
                    with self.subTest(name=name, lod=lod):
                        scores = probe.scores(ref, tri)
                        self.assertGreaterEqual(
                            min(scores.values()),
                            0.91 if name == "sol_starbase" else 0.9,
                            scores,
                        )
                    for origin, basis in docks:
                        with self.subTest(name=name, lod=lod, socket=origin):
                            local = (tri - origin) @ basis
                            for planes in corridors(name, local):
                                self.assertIsNone(blocked(local, planes))
                            for arrival, data in paths.items():
                                with self.subTest(arrival=arrival):
                                    check_path(
                                        self,
                                        local,
                                        (ref - origin) @ basis,
                                        name,
                                        arrival,
                                        data,
                                    )
                            expected = pavement(
                                (ref - origin) @ basis,
                                stations,
                                low + 1,
                                stem == "SBASE_B",
                            )
                            self.assertTrue(
                                np.isfinite(expected).all(),
                                stations[~np.isfinite(expected)],
                            )
                            for lane in (-12, 0, 12):
                                actual = pavement(
                                    local - [lane, 0, 0], stations, low + 1
                                )
                                err = abs(actual - expected)
                                i = np.argmax(err)
                                self.assertLess(
                                    err[i],
                                    0.05,
                                    (lane, stations[i], actual[i], expected[i]),
                                )
                            for index in (0, -1):
                                end_z = start if index == 0 else end
                                edge = local.reshape(-1, 3)
                                edge = edge[(abs(edge[:, 1] - expected[index]) < 0.05)]
                                self.assertLess(abs(edge[:, 2] - end_z).min(), 0.05)

    def test_packets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reader = root / ("shape.exe" if os.name == "nt" else "shape")
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for name in STATIONS:
                with self.subTest(name=name):
                    _, data = model.pack(name, library.BUNDLED)
                    self.assertLess(len(data), 32 * 1024**2)
                    _, stats = library.audited(
                        library.specification(name), library.BUNDLED
                    )
                    packet, _ = registry._fit_positions(data, stats)
                    self.assertLess(len(packet), 32 * 1024**2)
                    (root / "study.pack").write_bytes(packet)
                    run = subprocess.run(
                        [str(reader), "study.pack"],
                        cwd=root,
                        check=True,
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    self.assertEqual(
                        list(map(int, run.stdout.split()))[-2:],
                        [stats[k]["triangles"] for k in ("near", "far")],
                    )
