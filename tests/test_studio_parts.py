"""Pure Python construction checks. Only the optional PAK survey needs retail media."""

from collections import Counter
import json
import math
from pathlib import Path
import unittest

from tools.studio import (
    accelerator_ring,
    archangel,
    asteroid_brown,
    asteroid_green,
    asteroid_grey,
    asteroid_ice,
    baronial_shuttle,
    battleaxe,
    bora_carrier,
    bora_cruiser,
    bora_destroyer,
    bora_frigate,
    bora_miner,
    bora_station,
    cargo_crate,
    cargo_medical,
    cassitor_drone,
    claymore,
    colony_station,
    comms_satellite,
    credit_crystal,
    credit_dropoff,
    cutlass,
    galspan_carrier,
    galspan_cruiser,
    galspan_destroyer,
    galspan_miner,
    galspan_station,
    gun_platform,
    haven,
    ibis,
    kite,
    laser_mine,
    light_freighter,
    luxury_liner,
    mace,
    medical_facility,
    mega_gate,
    nav_buoy,
    orbital_shipyard,
    pegasus,
    phoenix,
    poseidon,
    powerup_core,
    relay,
    repair_platform,
    sable,
    science_vessel,
    shuttle_medium,
    singularity_array,
    space_junk,
    space_mine,
    space_torpedo,
    spy_probe,
    star_patrol_capital,
    tern,
    tns_inquirer,
    training_beacon,
    tunnel_asteroid,
    warhammer,
    worker_drone,
)
from tools.studio.parts import Kit

ART = Path(__file__).resolve().parents[1] / "art"
STUDIES = {
    "accelerator_ring": accelerator_ring,
    "archangel": archangel,
    "asteroid_brown": asteroid_brown,
    "asteroid_green": asteroid_green,
    "asteroid_grey": asteroid_grey,
    "asteroid_ice": asteroid_ice,
    "baronial_shuttle": baronial_shuttle,
    "battleaxe": battleaxe,
    "bora_carrier": bora_carrier,
    "bora_cruiser": bora_cruiser,
    "bora_destroyer": bora_destroyer,
    "bora_frigate": bora_frigate,
    "bora_miner": bora_miner,
    "bora_station": bora_station,
    "cargo_crate": cargo_crate,
    "cargo_medical": cargo_medical,
    "cassitor_drone": cassitor_drone,
    "claymore": claymore,
    "colony_station": colony_station,
    "comms_satellite": comms_satellite,
    "credit_crystal": credit_crystal,
    "credit_dropoff": credit_dropoff,
    "cutlass": cutlass,
    "galspan_carrier": galspan_carrier,
    "galspan_cruiser": galspan_cruiser,
    "galspan_destroyer": galspan_destroyer,
    "galspan_miner": galspan_miner,
    "galspan_station": galspan_station,
    "gun_platform": gun_platform,
    "haven": haven,
    "ibis": ibis,
    "kite": kite,
    "laser_mine": laser_mine,
    "light_freighter": light_freighter,
    "luxury_liner": luxury_liner,
    "mace": mace,
    "medical_facility": medical_facility,
    "mega_gate": mega_gate,
    "nav_buoy": nav_buoy,
    "orbital_shipyard": orbital_shipyard,
    "pegasus": pegasus,
    "phoenix": phoenix,
    "poseidon": poseidon,
    "powerup_core": powerup_core,
    "relay": relay,
    "repair_platform": repair_platform,
    "sable": sable,
    "science_vessel": science_vessel,
    "shuttle_medium": shuttle_medium,
    "singularity_array": singularity_array,
    "space_junk": space_junk,
    "space_mine": space_mine,
    "space_torpedo": space_torpedo,
    "spy_probe": spy_probe,
    "star_patrol_capital": star_patrol_capital,
    "tern": tern,
    "tns_inquirer": tns_inquirer,
    "training_beacon": training_beacon,
    "tunnel_asteroid": tunnel_asteroid,
    "warhammer": warhammer,
    "worker_drone": worker_drone,
}


class ConstructionTests(unittest.TestCase):
    def test_study_envelopes_and_materials(self):
        for key, model in STUDIES.items():
            meta = json.loads((ART / (key + ".json")).read_text(encoding="utf-8"))
            levels = []
            for i, level in enumerate(meta["levels"]):
                with self.subTest(key=key, level=level["id"]):
                    kit = model.build(i == 0)
                    finishes = {finish for _, finish, _ in kit.bodies}
                    self.assertTrue(set(meta["required_materials"]) <= finishes)
                    if meta["type"] == "scenery-study":
                        for name, body in kit.bodies.items():
                            for axis in zip(*body.points):
                                self.assertTrue(min(axis) < 0 < max(axis), name)
                    points = [p for body in kit.bodies.values() for p in body.points]
                    if meta["type"] in {"beacon", "cargo", "asteroid", "station", "structure"} or key in {
                        "cassitor_drone", "star_patrol_capital",
                        "spy_probe", "tns_inquirer",
                        "light_freighter", "baronial_shuttle",
                        "accelerator_ring",
                    }:
                        for name, body in kit.bodies.items():
                            for axis in zip(*body.points):
                                self.assertTrue(min(axis) < 0 < max(axis), name)
                    self.assertTrue(all(math.isfinite(v) for point in points for v in point))
                    x, y, z = (max(v) - min(v) for v in zip(*points))
                    levels.append((x, z, y))
                    for width, limit in zip(levels[-1], meta["bounds_m"]):
                        self.assertLessEqual(width, limit)
                    count = sum(len(f) - 2 for body in kit.bodies.values() for f in body.faces)
                    self.assertLessEqual(count, level["triangles"])
                    with self.subTest(level=level["id"]):
                        self.check_shells(kit)
            for a, b in zip(*levels):
                self.assertLess(abs(a - b) / a, 0.05)

    def test_pak_fighter_construction(self):
        from tachyon.inventory import locate
        from tools.studio import ocf_probe, pak_pirate_fighters as fighters

        try:
            locate()
        except FileNotFoundError as exc:
            self.skipTest(str(exc))
        with ocf_probe.retail() as entries:
            for name, stem in fighters.FIGHTERS.items():
                spec = json.loads((ART / (name + ".json")).read_text(encoding="utf-8"))
                ref = ocf_probe.triangles(fighters.reference(entries, stem))
                profiles = fighters.measure(ref, stem)
                sizes = []
                for level in spec["levels"]:
                    with self.subTest(key=name, level=level["id"]):
                        kit = fighters.Fighter(level["id"] == "near").ship(profiles, stem)
                        self.assertEqual(set(spec["required_materials"]), {k[1] for k in kit.bodies})
                        points = [p for body in kit.bodies.values() for p in body.points]
                        self.assertTrue(all(math.isfinite(v) for p in points for v in p))
                        x, y, z = (max(v) - min(v) for v in zip(*points))
                        sizes.append((x, z, y))
                        for width, limit in zip(sizes[-1], spec["bounds_m"]):
                            self.assertLessEqual(width, limit)
                        count = sum(len(f) - 2 for body in kit.bodies.values() for f in body.faces)
                        self.assertLessEqual(count, level["triangles"])
                        self.check_shells(kit)
                for a, b in zip(*sizes):
                    self.assertLess(abs(a - b) / a, 0.05)

    def test_merc_patrol_construction(self):
        from tools.studio import pak_merc_patrol_fighters as fighters

        for name in fighters.FIGHTERS:
            spec = json.loads((ART / (name + ".json")).read_text(encoding="utf-8"))
            sizes = []
            for level in spec["levels"]:
                with self.subTest(key=name, level=level["id"]):
                    kit = fighters.Craft(level["id"] == "near").build(name)
                    self.assertEqual(set(spec["required_materials"]), {k[1] for k in kit.bodies})
                    points = [p for body in kit.bodies.values() for p in body.points]
                    self.assertTrue(all(math.isfinite(v) for p in points for v in p))
                    x, y, z = (max(v) - min(v) for v in zip(*points))
                    sizes.append((x, z, y))
                    for width, limit in zip(sizes[-1], spec["bounds_m"]):
                        self.assertLessEqual(width, limit)
                    count = sum(len(f) - 2 for body in kit.bodies.values() for f in body.faces)
                    self.assertLessEqual(count, level["triangles"])
                    self.check_shells(kit)
            for a, b in zip(*sizes):
                self.assertLess(abs(a - b) / a, 0.05)

    def check_shells(self, kit):
        for name, body in kit.bodies.items():
            with self.subTest(name=name):
                edges = Counter()
                seen = set()
                for face in body.faces:
                    coords = tuple(sorted(body.points[i] for i in face))
                    self.assertGreaterEqual(len(face), 3)
                    self.assertEqual(len(set(coords)), len(face))
                    self.assertNotIn(coords, seen)
                    seen.add(coords)
                    for a, b in zip(face, face[1:] + face[:1]):
                        edges[tuple(sorted((a, b)))] += 1
                self.assertEqual(set(edges.values()), {2})

    def test_shipyard_berth_clearance(self):
        # Allow a diagonal separating plane for the braces across the corners
        # of the 60 m square approach. The berth runs along the full Y axis.
        normals = [(x, z) for x in (-1, 0, 1) for z in (-1, 0, 1) if x or z]
        for fine in (True, False):
            for name, body in orbital_shipyard.build(fine).bodies.items():
                with self.subTest(fine=fine, assembly=name):
                    for face in body.faces:
                        points = [body.points[i] for i in face]
                        self.assertTrue(
                            any(
                                min(u * x + v * z for x, _, z in points) >= 30 * (abs(u) + abs(v))
                                for u, v in normals
                            ),
                            points,
                        )

    def test_transit_clearance(self):
        # Project whole faces along the radial direction. A plate across a
        # flight path can obstruct it even with all its vertices outside.
        for model, radius in ((mega_gate, 45), (accelerator_ring, 13.5), (tunnel_asteroid, 18.5)):
            with self.subTest(model=model.__name__):
                self.check_corridor(model, radius)

    def check_corridor(self, model, clearance):
        for fine in (True, False):
            for name, body in model.build(fine).bodies.items():
                with self.subTest(fine=fine, assembly=name):
                    for face in body.faces:
                        points = [body.points[i] for i in face]
                        u, _, v = map(sum, zip(*points))
                        radius = math.hypot(u, v)
                        self.assertGreater(radius, 0)
                        self.assertGreaterEqual(
                            min(x * u + z * v for x, _, z in points), clearance * radius
                        )

    def test_combat_store_bodies_straddle_origin(self):
        for key in ("space_torpedo", "space_mine", "powerup_core"):
            for fine in (True, False):
                for name, body in STUDIES[key].build(fine).bodies.items():
                    with self.subTest(key=key, fine=fine, body=name):
                        for axis in zip(*body.points):
                            self.assertLess(min(axis), 0)
                            self.assertGreater(max(axis), 0)

    def test_damaged_loft_is_refused(self):
        with self.assertRaisesRegex(ValueError, "loft"):
            Kit(False).loft("Ink", [[(0, 0, 0)] * 4, [(0, 0, 0)] * 3])
