"""Pure Python construction checks. No Blender install or media files required."""

from collections import Counter
import json
import math
from pathlib import Path
import unittest

from tools.studio import (
    archangel,
    asteroid_brown,
    asteroid_green,
    battleaxe,
    bora_carrier,
    bora_cruiser,
    bora_destroyer,
    bora_frigate,
    bora_miner,
    cargo_crate,
    claymore,
    cutlass,
    galspan_carrier,
    galspan_cruiser,
    galspan_destroyer,
    galspan_miner,
    haven,
    ibis,
    kite,
    mace,
    nav_buoy,
    pegasus,
    phoenix,
    poseidon,
    relay,
    sable,
    science_vessel,
    tern,
    warhammer,
)
from tools.studio.parts import Kit

ART = Path(__file__).resolve().parents[1] / "art"
STUDIES = {
    "archangel": archangel,
    "asteroid_brown": asteroid_brown,
    "asteroid_green": asteroid_green,
    "battleaxe": battleaxe,
    "bora_carrier": bora_carrier,
    "bora_cruiser": bora_cruiser,
    "bora_destroyer": bora_destroyer,
    "bora_frigate": bora_frigate,
    "bora_miner": bora_miner,
    "cargo_crate": cargo_crate,
    "claymore": claymore,
    "cutlass": cutlass,
    "galspan_carrier": galspan_carrier,
    "galspan_cruiser": galspan_cruiser,
    "galspan_destroyer": galspan_destroyer,
    "galspan_miner": galspan_miner,
    "haven": haven,
    "ibis": ibis,
    "kite": kite,
    "mace": mace,
    "nav_buoy": nav_buoy,
    "pegasus": pegasus,
    "phoenix": phoenix,
    "poseidon": poseidon,
    "relay": relay,
    "sable": sable,
    "science_vessel": science_vessel,
    "tern": tern,
    "warhammer": warhammer,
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
                    points = [p for body in kit.bodies.values() for p in body.points]
                    if meta["type"] in {"beacon", "cargo", "asteroid"}:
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

    def test_damaged_loft_is_refused(self):
        with self.assertRaisesRegex(ValueError, "loft"):
            Kit(False).loft("Ink", [[(0, 0, 0)] * 4, [(0, 0, 0)] * 3])
