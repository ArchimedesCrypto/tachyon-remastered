"""Study 2 primary SEN tracks. Read-only retail inputs, no game process required."""

from pathlib import Path
import subprocess
import tempfile
import unittest

import numpy as np
from PIL import Image

from tachyon.inventory import locate
from tests.test_ocf_starbases_a import blocked
from tests.test_renderer import HERE, compile_fixture
from tests.test_starbase_dock_clearance import candidates, sightline
from tools.glide import model, registry
from tools.studio import library, ocf_probe as probe
from tools.studio.cinematics_stations import BoraArrival
from tools.studio.liberty_starbase import liberty_parts

STATIONS = dict(
    N="alpha_starbase",
    G="galspan_station",
    E="sol_starbase",
    B="bora_station",
    F="frontier_starbase",
    M="mystery_starbase",
    DB="liberty_starbase",
    DG="hellas_starbase",
)


def sector_transform(entries, des):
    bas = probe.config(entries[des["STARBASE"][0] + ".BAS"])
    spx = entries[dict(bas["INGAME"])["BASE_QUADRANT"][0].upper()]
    count, start, num, offset = spx.fields(12, "4I")
    for _ in range(num):
        _, size, index = spx.fields(offset, "HHI")
        if index < count:
            label = spx.read(start + index * 36, 32).split(b"\0")[0].upper()
            if b"STARBASE" in label or b"STAR_BASE" in label:
                origin = np.array(spx.fields(offset + 8, "3i")) / 65536
                heading = spx.fields(offset + 20, "i")[0] * 360 / 512
                return origin, probe.rotation((heading, 0, 0))
        offset += size
    raise AssertionError("Missing sector station")


def samples(entry, dock, transform, first_cut=False):
    """Linear moves with instantaneous cuts, pauses, and held endpoints."""
    bora = entry.name.upper() == "SBBO01DO.SEN"
    cfg = probe.config(BoraArrival(entry) if bora else entry)
    if bora:
        cfg["FRAME_04"] = cfg.pop("BORADOCK.WAV")
    init = dict(cfg["INIT"])
    base, rotation = transform

    def world(point):
        return rotation.T @ (np.array(point[:3]) / 8 - base)

    def local(point):
        return dock["origin"] + dock["matrix"] @ (np.array(point[:3]) / 8)

    boundaries = {0}

    def frames(prefix):
        start = 0
        for key, pairs in cfg.items():
            if not key.startswith(prefix):
                continue
            fields = dict(pairs)
            if first_cut and "CUT" in fields:
                fields["CUT"] = next(v for k, v in pairs if k == "CUT")
            end = start + fields.get("TIME", [0])[0]
            stop = end + fields.get("PAUSE", [0])[0]
            boundaries.update((round(end, 5), round(stop, 5)))
            yield fields, start, end, stop
            start = stop

    player = list(frames("FRAME_"))
    camera = list(frames("CAMERA_FRAME_"))
    assert camera and player
    duration = max(boundaries)
    for hz in (50, 60):
        boundaries.update(round(i / hz, 5) for i in range(int(duration * hz) + 1))

    def track(t, frames, eye):
        if eye:
            point = world(init["CAMERA"])
        elif "PLAYER_POS_W" in init:
            point = world(init["PLAYER_POS_W"])
        else:
            point = local(init.get("PLAYER_POS", [0] * 3))
        for f, start, end, stop in frames:
            if eye:
                assert f.get("ANCHOR", ["NONE"])[0].upper() == "NONE"
                if "CUT" in f:
                    point = world(f["CUT"])
                target = f.get("MOVETO", f.get("MOVE TO"))
                dest = world(target) if target else point
            else:
                if "PLAYER_FORCETO" in f:
                    point = world(f["PLAYER_FORCETO"])
                if "PLAYER_MOVETO_W" in f:
                    dest = world(f["PLAYER_MOVETO_W"])
                elif "PLAYER_MOVETO" in f:
                    dest = local(f["PLAYER_MOVETO"])
                else:
                    dest = point
            weight = min(1, max(0, (t - start) / (end - start))) if end > start else 1
            point = point + (dest - point) * weight
            if t < round(stop, 5):
                break
        return point

    return [
        (t, track(t, camera, True), track(t, player, False)) for t in sorted(boundaries)
    ]


class StarbaseCutscenes(unittest.TestCase):
    def test_campaign(self):
        try:
            locate()
        except FileNotFoundError:
            self.skipTest("No local retail archive")
        with probe.retail() as entries:
            for key, name in STATIONS.items():
                des = dict(probe.config(entries["SBASE_" + key + ".DES"])["MAIN"])
                parts = (
                    liberty_parts(entries)
                    if key == "DB"
                    else probe.assemble(entries, des["OCF_FILE"][0])
                )
                (dock,) = [part for part in parts.values() if "DOCK" in part["fields"]]
                ref = probe.triangles(parts)
                transform = sector_transform(entries, des)
                tracks = {}
                for binding in ("UNDOCK_SCENE", "DOCK_SCENE"):
                    scene = des[binding][0].upper()
                    tracks[scene] = samples(entries[scene], dock, transform)
                    if scene == "SBDB01DO.SEN":
                        tracks["Liberty first CUT"] = samples(
                            entries[scene], dock, transform, True
                        )
                spec = library.specification(name)
                folder = library.location(spec, library.BUNDLED)
                near = probe.glb_triangles(folder / "near.glb")
                # Packet divisor cancels when fitting both levels to near bounds.
                scale = np.ptp(ref, (0, 1)) / np.ptp(near, (0, 1))
                offset = ref.min((0, 1)) - near.min((0, 1)) * scale
                for level, mesh in (
                    ("near", near),
                    ("far", probe.glb_triangles(folder / "far.glb")),
                ):
                    tri = mesh * scale + offset
                    for scene, rays in tracks.items():
                        with self.subTest(scene=scene, lod=level):
                            points = np.array([r[1:] for r in rays]).reshape(-1, 3)
                            select = candidates(
                                candidates(tri)(points.min(0), points.max(0))
                            )
                            for t, eye, pos in rays:
                                self.assertFalse(
                                    sightline(select(eye, pos), eye, pos), (t, eye, pos)
                                )
                    if key in ("N", "G"):
                        continue
                    with self.subTest(name=name, lod=level):
                        scores = probe.scores(
                            ref, mesh * spec.get("ocf_units_per_m", 1)
                        )
                        self.assertGreater(min(scores.values()), 0.95, scores)
                        if key not in ("DB", "DG"):
                            continue
                        self.assertEqual(len(parts), 39 if key == "DB" else 40)
                        self.assertEqual(set(spec["placements"]), set(parts))
                        local = (tri - dock["origin"]) @ dock["matrix"]
                        low, high = (
                            spec["docking"][field]
                            for field in ("throat_min", "throat_max")
                        )
                        planes = [
                            d
                            for i in range(3)
                            for d in (local[:, :, i] - low[i], high[i] - local[:, :, i])
                        ]
                        self.assertIsNone(blocked(local, planes))

    def test_disputed_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            reader = Path(tmp) / "shape.exe"
            compile_fixture(HERE / "renderer" / "shape.cpp", reader)
            for key in ("DB", "DG"):
                spec = library.specification(STATIONS[key])
                folder, stats = library.audited(spec, library.BUNDLED)
                self.assertTrue((folder / "source.blend").is_file())
                for label in ("review", "sheet", "turnaround", "plan"):
                    with Image.open(folder / (label + ".png")) as image:
                        self.assertEqual(
                            (image.size, image.mode, image.info),
                            ((3840, 2160), "RGB", {}),
                        )
                        image.verify()
                packet, _ = registry._fit_positions(
                    model.encode(spec, folder, stats), stats
                )
                self.assertLessEqual(len(packet), 32 * 1024**2)
                path = Path(tmp) / "station.shp"
                path.write_bytes(packet)
                out = subprocess.check_output([reader, path], timeout=30)
                self.assertEqual(
                    list(map(int, out.split())),
                    [
                        len(stats["near"]["textures"]),
                        spec["levels"][0]["min_height_px"],
                        stats["near"]["triangles"],
                        stats["far"]["triangles"],
                    ],
                )
