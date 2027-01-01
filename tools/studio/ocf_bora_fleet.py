"""Original Bora lofts from orthographic measurements of the five OCF assemblies.

python -m tools.studio.ocf_bora_fleet [ship ...]   rebuild studies
python -m tools.studio.ocf_bora_fleet --compare     private inspection plate

Stations run aft to bow in probe space. Only overall limits and equipment
envelopes are read at build time. Retail surfaces and textures stay local.
"""

from pathlib import Path
from random import Random
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import ocf_probe as probe
from tools.studio.parts import Kit
from tools.studio.capital import IRON, LIGHT, DARK, OXIDE, GOLD

ROOT = Path(__file__).resolve().parents[2]
FLEET = {
    "bora_carrier": ("BORCARRF.DES", "BORCARRI.OCF"),
    "bora_cruiser": ("BORCRUSF.DES", "BORCRUIS.OCF"),
    "bora_destroyer": ("BORADEST.DES", "BORADEST.OCF"),
    "bora_frigate": ("BORAFRIG.DES", "BORAFRIG.OCF"),
    "bora_minelayer": ("BORMINEL.DES", "BORMINEL.OCF"),
}
PRIVATE = ROOT / ".local/starbase-review"
SHEET = PRIVATE / "wave21b_bora_fleet_compare.png"


def folder(key):
    return ROOT / "assets/studies" / key / "r01"


def pack(spec, directory, stats):
    """Apply the registry's SHP1 budgets and metre scale even for the unlisted minelayer."""
    from tools.glide import model, registry

    reductions = registry._reductions(spec["id"], stats)
    packet = model.encode(spec, directory, stats, half_size_maps=reductions)
    return registry._fit_positions(packet, stats)


def reference(entries, key, textured=False):
    des, ocf = FLEET[key]
    actual = dict(probe.config(entries[des])["MAIN"])["OCF_FILE"][0].upper()
    if actual != ocf:
        raise ValueError(f"{des} references {actual}, expected {ocf}")
    return assembly(entries, actual, textured)


# Alias strings differ across fleets. A type-zero FRIGTWR or beam is structural.
LIVE_PAKS = {
    2: {"FRGTRT", "FRGTRTD", "FRGTRTBA", "FRGTRTBC", "FRGTRTBD"},
    4: {"WGENTR"},
    5: {"SGENTR"},
    9: {"GENRTR"},
    12: {"FRIGTWR"},
}


def assembly(entries, ocf, textured=False):
    parts = probe.assemble(entries, ocf, textured)
    names = {
        key.upper(): Path(file).stem.upper()
        for _, (key, file, *_) in probe.config(entries[ocf])["PAKS"]
    }
    for part in parts.values():
        part["pak"] = names[part["key"]]
    return parts


def live(part):
    return part.get("pak") in LIVE_PAKS.get(
        part.get("fields", {}).get("TYPE", [0])[0], ()
    )


# Some r01 limits were set by removable equipment. Carry those same survey
# planes on tapered navigation aerials away from the mounts, so the existing
# fit leaves *every* structural vertex in place. Axis, root, far and near tip.
AERIALS = {
    "bora_carrier": [
        ("x", (-406, -96, -385), -414.740868, -414.909719),
        ("x", (406, -96, -385), 414.123955, 414.292806),
        ("y", (239, -116, -333), -126.531372, -126.700224),
        ("z", (20, 56, -749), -753.193876, -753.395849),
        ("z", (10, 86, 756), 762.105695, 762.307669),
    ],
    "bora_cruiser": [
        ("x", (-102, -10, -231), -109.718658, -109.887510),
        ("x", (102, -10, -231), 112.031952, 112.200804),
    ],
    "bora_destroyer": [
        ("y", (-144, -102, -80), -110.194960, -110.378429),
        ("z", (14, 47, -470), -477.540937, -477.709789),
    ],
    "bora_frigate": [
        ("z", (19, 6, -304), -308.796933, -308.965784),
        ("z", (15, -8, 306), 312.137099, 312.170735),
    ],
    "bora_minelayer": [
        ("x", (-129, -16, 55), -137.943306, -138.126775),
        ("x", (129, 4, 71), 138.297524, 138.480993),
        ("z", (-27, -6, 322), 330.051590, 331.514605),
    ],
    "galspan_carrier": [
        ("x", (-364, 18, -28), -373.054678, -373.054678),
        ("x", (374, -5, -40), 385.341346, 385.341346),
        ("y", (34, -188, -104), -198.400764, -198.400764),
        ("y", (-10, 57, -423), 67.385580, 67.385580),
    ],
    "galspan_destroyer": [("y", (9, 90, 210), 99.696463, 99.696463)],
    "ibis": [("z", (-28, 36, -352), -369.395721, -369.395721)],
    "galspan_miner": [("y", (-2, 28, 45), 35.237831, 35.237831)],
    "light_freighter": [("y", (0, 5.6, 33), 6.573157, 6.573157)],
    "heavy_freighter": [("y", (1, -13, -43), -16.047336, -16.047336)],
    "tycho_brahe": [("y", (9, 46, -18), 70.4, 70.4)],
    "deliverance": [
        ("z", (32, 1, -306), -308.796933, -308.965784),
        ("z", (16, 0, 304), 312.137099, 312.170735),
    ],
    "star_patrol_capital": [
        ("y", (20, -115, -600), -120.942964, -121.779761),
        ("z", (16, 58, -661), -667.430161, -667.915613),
        ("z", (-1, -21, 663), 670.874402, 671.662376),
    ],
    "valiant_fighter": [("z", (30, 1, -304), -313.588739, -313.524375)],
}


def sockets(kit, parts, paint=DARK, scale=1):
    """Low collars in the child's frame, independent of the hull's CAD fit."""
    kit.group = "Mounting sockets"
    children = [p for p in parts.values() if live(p)]
    anchors = np.array([p["sockets"][p["fields"]["ATTACH"][2]] for p in children])
    for part, at in zip(children, anchors):
        # EDDIE and BORCRUIS have coincident attachments. Leave shared seats bare.
        if np.count_nonzero(np.linalg.norm(anchors - at, axis=1) < 0.01) > 1:
            continue
        # All nine families bolt down along local -Y. The deepest foot
        # extends 0.039 below its attach point. Leave another .041 clear.
        radius = {2: 2.55, 4: 3.2, 5: 2.35, 9: 4.7, 12: 1.05}[part["fields"]["TYPE"][0]]
        pad = Kit(kit.fine)
        pad.drum(paint, (0, -0.16, 0), radius, 0.16, "y", count=12)
        (body,) = pad.bodies.values()
        points = np.array(body.points) @ part["matrix"].T + at
        Kit.raw(
            kit, paint, (points[:, [0, 2, 1]] * [1, -1, 1] / scale).tolist(), body.faces
        )


def finish_hull(kit, key, parts, paint=DARK):
    kit.group = "Navigation aerials"
    for axis, root, far, near in AERIALS.get(key, ()):
        length = (near if kit.fine else far) - root["xyz".index(axis)]
        radius = min(0.8, abs(length) * 0.15)
        kit.lathe(
            IRON,
            root,
            axis,
            [(0, radius), (length, radius * 0.15)],
            count=8,
            loop=False,
        )
    kit.fit(probe.triangles(parts))
    sockets(kit, parts, paint)
    return kit


class Yard(Kit):
    def __init__(self, fine, pitch):
        super().__init__(fine)
        self.pitch = pitch
        self.rng = Random(2102)

    def hull(self, name, rows, paint=IRON, cut=0.28, side=1):
        """Station, half breadth, keel, deck, optional offset from centreline."""
        self.group = name
        rings = []
        for z, w, lo, hi, *shift in rows:
            x = shift[0] if shift else 0
            h = (hi - lo) * cut
            u = w * (1 - cut)
            rings.append(
                [
                    (side * (x + a), b, z)
                    for a, b in (
                        (-u, hi),
                        (u, hi),
                        (w, hi - h),
                        (w, lo + h),
                        (u, lo),
                        (-u, lo),
                        (-w, lo + h),
                        (-w, hi - h),
                    )
                ]
            )
        backing = rings
        if self.fine and name in {
            "Aft boom",
            "Forward hull",
            "Catamaran",
            "Engine housing",
            "Main hull",
            "Bow",
            "Swept arms",
            "Tail blades",
            "Magazine",
            "Flank pods",
            "Mine chute",
        }:
            # The centreline and outriggers taper in two axes at once.
            # Subdivide the backing so its diagonals cannot pierce the plates.
            backing = [rings[0]]
            for start, end in zip(rings, rings[1:]):
                for t in np.linspace(0, 1, 13)[1:]:
                    backing.append((1 - t) * np.array(start) + t * np.array(end))
        self.loft(paint if not self.fine else DARK, backing)
        if not self.fine:
            return
        for start, end in zip(rings, rings[1:]):
            for i in range(8):
                base = paint if i not in (3, 4, 5) or paint == GOLD else OXIDE
                self.strakes(np.array([start[i - 1], start[i], end[i - 1], end[i]], float), side, base)

    def strakes(self, points, side, base):
        """Raised cladding with folded edges, access hatches and louvres."""
        a, b, c, d = points
        width = (np.linalg.norm(b - a) + np.linalg.norm(d - c)) / 2
        length = c[2] - a[2]
        nx = max(1, round(width / self.pitch))
        ny = max(1, round(length / (self.pitch * 1.65)))
        for i in range(nx):
            for j in range(ny):

                def patch(left, top, right, bottom):
                    result = []
                    for u, v in ((left, top), (right, top), (right, bottom), (left, bottom)):
                        x, y = (i + u) / nx, (j + v) / ny
                        result.append((a * (1 - x) + b * x) * (1 - y) + (c * (1 - x) + d * x) * y)
                    return np.array(result)

                face = patch(0.012, 0.009, 0.988, 0.991)
                normal = np.cross(face[3] - face[1], face[2] - face[0]) * side
                depth = (
                    normal
                    / np.linalg.norm(normal)
                    * min(self.pitch * 0.024, width * 0.09, length * 0.09)
                )
                roll = self.rng.random()
                paint = (
                    base if roll < 0.76 else (IRON if roll < 0.89 else LIGHT if roll < 0.96 else OXIDE)
                )
                self.loft(
                    paint,
                    [
                        face - depth * 0.35,
                        face + depth * 0.65,
                        patch(0.035, 0.024, 0.965, 0.976) + depth,
                    ],
                )
                if min(width, length) < self.pitch * 0.63:
                    continue
                if roll < 0.14:
                    self.loft(
                        DARK,
                        [
                            patch(0.18, 0.18, 0.82, 0.77) + depth * 0.8,
                            patch(0.18, 0.18, 0.82, 0.77) + depth * 1.3,
                        ],
                    )
                    for n in range(5):
                        y = 0.225 + n * 0.11
                        self.loft(
                            IRON,
                            [
                                patch(0.2, y, 0.8, y + 0.055) + depth * 1.2,
                                patch(0.2, y, 0.8, y + 0.045) + depth * 1.85,
                            ],
                        )
                elif roll < 0.32:
                    self.loft(
                        OXIDE,
                        [
                            patch(0.09, 0.08, 0.91, 0.47) + depth * 0.9,
                            patch(0.12, 0.1, 0.88, 0.45) + depth * 1.7,
                        ],
                    )
                    for n in range(3):
                        x = 0.17 + n * 0.1
                        self.box_on_face(
                            patch(x, 0.17, x + 0.06, 0.22), depth, "Signal" if roll < 0.19 else LIGHT
                        )
                elif roll > 0.92:
                    self.box_on_face(patch(0.08, 0.12, 0.24, 0.88), depth, GOLD)

    def box_on_face(self, face, depth, paint):
        self.loft(paint, [face + depth * 0.85, face + depth * 1.85])

    def drive(self, x, y, z, r, length, squash=1):
        self.group = "Induction bells"
        self.lathe(
            IRON,
            (x, y, z),
            "z",
            [
                (0, r),
                (0.16 * length, 0.98 * r),
                (0.8 * length, 0.72 * r),
                (length, 0.82 * r),
                (length, 0.6 * r),
                (0, 0.8 * r),
            ],
            24,
            squash=squash,
        )
        self.drum("Drive", (x, y, z + 0.15 * length), 0.81 * r, 0.18 * length, count=24, squash=squash)
        self.ring(
            GOLD, (x, y, z + 0.67 * length), 0.92 * r, 0.76 * r, 0.12 * length, count=24, squash=squash
        )
        if self.fine:
            for i in range(4):
                self.ring(
                    DARK,
                    (x, y, z + length * (0.2 + i * 0.09)),
                    r * (1 - i * 0.03),
                    0.8 * r,
                    0.028 * length,
                    squash=squash,
                )

    def bridge(self, x, y, z, w):
        self.group = "Command deck"
        self.box("Glass", (x, y, z), (2 * w, 0.23 * w, w), 0.05 * w)
        self.box(IRON, (x, y + 0.15 * w, z), (2.1 * w, 0.1 * w, 1.08 * w), 0.04 * w)
        for s in (-1, 1):
            self.box("Signal", (x + s * w, y, z - 0.1 * w), (0.1 * w, 0.1 * w, 0.82 * w))
            self.box("Pearl", (x + s * 0.78 * w, y + 0.21 * w, z), (0.15 * w, 0.035 * w, 0.83 * w))
        if self.fine:
            for i in range(-4, 5):
                self.box("Signal", (x + i * 0.21 * w, y, z + 0.51 * w), (0.14 * w, 0.043 * w, 0.04 * w))

    def fittings(self, parts):
        """The destroyer's type-zero survey mast remains part of the hull."""
        for part in parts.values():
            if part["key"] != "BDTOWER" or part["fields"]["TYPE"] != [0]:
                continue
            tris = probe.triangles({0: part})
            low, high = tris.min((0, 1)), tris.max((0, 1))
            dims = high - low
            x, y, z = (high + low) / 2
            self.group = "Sensor mast"
            self.drum(IRON, (x, y - 5, z), 1.3, dims[1] + 10, "y", count=12)
            self.box(LIGHT, (x, y, z), (dims[0], 1.8, dims[2]))
            self.box("Signal", (x, high[1] - 1, z), (2, 2, 2))

    def fit(self, ref):
        """Calibrate both LODs independently to the visible OCF limits."""
        xyz = np.vstack([b.points for b in self.bodies.values()])
        low, high = ref.min((0, 1)), ref.max((0, 1))
        scale = (high - low - 0.002) / np.ptp(xyz, axis=0)
        shift = low + 0.001 - xyz.min(0) * scale
        for b in self.bodies.values():
            v = np.asarray(b.points) * scale + shift
            b.points = (v[:, [0, 2, 1]] * [1, -1, 1]).tolist()
        return self


def carrier(k):
    k.hull(
        "Hangar spine",
        [
            (-752, 28, 54, 90),
            (-695, 40, 19, 99),
            (-605, 60, 1, 105),
            (-550, 67, -73, 109),
            (-490, 86, -73, 114),
            (-415, 108, -73, 120),
            (-200, 104, -73, 119),
            (-167, 86, -73, 90),
            (-144, 104, -73, 120),
            (51, 104, -73, 120),
            (86, 86, -73, 90),
            (107, 104, -73, 120),
            (300, 104, -73, 120),
            (341, 86, -73, 90),
            (362, 104, -73, 120),
            (465, 108, -74, 124),
            (555, 92, -77, 128),
            (675, 62, -89, 121),
            (722, 41, -68, 114),
            (759, 19, 19, 103),
        ],
        LIGHT,
        0.24,
    )
    for s in (-1, 1):
        k.hull(
            "Aft fins",
            [
                (-720, 3, 40, 81, 85),
                (-678, 55, 21, 98, 137),
                (-610, 55, 12, 104, 137),
                (-592, 91, 5, 101, 95),
                (-550, 30, 20, 88, 36),
            ],
            LIGHT,
            0.17,
            s,
        )
        k.drive(s * 109, 55, -706, 27, 47)
        x = 323 if s > 0 else 340
        k.group = "Propellant reservoirs"
        k.loft(
            OXIDE,
            [
                [
                    (s * x + u * r, -34 + v * r, z)
                    for u, v in (
                        (1, 0),
                        (0.5, 0.866),
                        (-0.5, 0.866),
                        (-1, 0),
                        (-0.5, -0.866),
                        (0.5, -0.866),
                    )
                ]
                for z, r in [(-479, 36), (-451, 62), (516, 62), (550, 36)]
            ],
        )
        for z in range(-438, 522, 64):
            k.ring(IRON, (s * x, -34, z), 61, 52, 5, count=24, squash=0.9)
            if k.fine:
                for j in range(1, 8):
                    k.ring(DARK, (s * x, -34, z + j * 8), 60, 52, 1.7, count=24, squash=0.9)
        k.hull(
            "Outboard keel",
            [(-415, 26, -120, -79, 239), (455, 26, -120, -79, 239), (502, 15, -110, -89, 242)],
            OXIDE,
            0.12,
            s,
        )
        for z in (-364, -110, 144, 398):
            k.hull(
                "Shoulder",
                [(z - 62, 84, 5, 51, 128), (z + 68, 84, 5, 51, 128), (z + 183, 25, 11, 61, 72)],
                IRON,
                0.24,
                s,
            )
            k.hull("Shoulder cap", [(z - 62, 53, 39, 64, 99), (z + 66, 53, 39, 64, 99)], LIGHT, 0.32, s)
            k.group = "Tank jaws"
            k.box(IRON, (s * 202, 46, z), (36, 25, 46), 4)
            for sign in (-1, 1):
                y = -34 + sign * 76
                k.box(IRON, (s * 309, y + sign * 2, z), (170, 23, 50), 4)
                k.box(OXIDE, (s * 391, -34 + sign * 50, z), (34, 62, 48), 5)
                k.box(GOLD, (s * 404, -34 + sign * 56, z), (8, 36, 49), 2)
                k.box("Signal", (s * 408, -34 + sign * 56, z), (3, 3, 35))
            k.beam(IRON, (s * 158, 26, z), (s * 253, -90, z), 53, 37, 4)
            k.box(OXIDE, (s * 233, 21, z), (74, 39, 53), 5)
    k.group = "Launch trench"
    k.box(DARK, (0, 121, 205), (94, 5, 159), 1)
    for s in (-1, 1):
        k.box(GOLD, (s * 44, 124, 205), (5, 2, 154))
        for z in range(134, 260, 15):
            k.box("Signal", (s * 39, 124, z), (2, 2, 6))
        k.box(IRON, (s * 52, 123, 205), (9, 8, 158), 1)
    for z in range(150, 260, 24):
        for s in (-1, 1):
            k.beam(LIGHT, (0, 124, z + 9), (s * 13, 124, z), 3, 2)
    k.bridge(0, 125, 506, 32)


def cruiser(k):
    k.hull(
        "Aft citadel",
        [(-605, 57, -130, 114), (-470, 59, -133, 114), (-350, 47, -101, 126), (-301, 47, -89, 121)],
        IRON,
        0.36,
    )
    k.hull(
        "Furnace belt",
        [
            (-604, 87, -42, 41),
            (-548, 92, -51, 48),
            (-453, 89, -48, 48),
            (-345, 75, -44, 49),
            (-292, 90, -42, 44),
        ],
        OXIDE,
    )
    k.hull("Skeg", [(-736, 16, -173, -170), (-651, 33, -157, -137), (-578, 44, -140, -112)], LIGHT)
    for s in (-1, 1):
        for y in (0, 105):
            k.hull(
                "Shield vanes",
                [
                    (-667, 4, y - 4, y + 4, 79),
                    (-600, 14, y - 15, y + 2, 49),
                    (-567, 27, y - 25, y + 4, 58),
                ],
                IRON,
                0.24,
                s,
            )
    for y in (-64, 1, 66):
        k.drive(2, y, -684, 32, 86)
    for z in (-461, -408, -355, -302):
        k.hull(
            "Coolant covers", [(z, 18, 99, 135), (z + 18, 20, 100, 141), (z + 42, 20, 96, 130)], OXIDE
        )
    k.hull(
        "Reactor",
        [
            (-316, 53, -85, 108),
            (-247, 83, -152, 150),
            (-159, 83, -142, 141),
            (-96, 80, -133, 150),
            (-9, 65, -81, 118),
            (76, 57, -77, 73),
        ],
        IRON,
        0.35,
    )
    k.hull(
        "Waist",
        [
            (-345, 74, -26, 4),
            (-292, 105, -41, 26),
            (-145, 105, -41, 27),
            (-36, 81, -72, 15),
            (83, 62, -81, 16),
        ],
        OXIDE,
        0.14,
    )
    k.hull(
        "Fore galleries",
        [
            (62, 57, -80, 28),
            (101, 73, -137, 23),
            (320, 73, -137, 23),
            (371, 66, -97, 18),
            (410, 57, -90, 11),
        ],
        OXIDE,
        0.18,
    )
    k.hull("Dorsal conduit", [(32, 39, -12, 77), (215, 39, -10, 72), (402, 37, -12, 73)], IRON)
    k.hull("Spinal rail", [(201, 17, 52, 94), (411, 17, 52, 95)], LIGHT)
    for s in (-1, 1):
        for z, base in [(-207, -204), (180, -224)]:
            k.hull(
                "Split keel",
                [
                    (z - 78, 15, -97, -70, 40),
                    (z, 18, base, -76, 38),
                    (z + 43, 18, base, -86, 38),
                    (z + 47, 14, -119, -85, 38),
                ],
                GOLD,
                0.44,
                s,
            )
    k.hull(
        "Bridge block",
        [
            (399, 59, -100, 101),
            (448, 69, -104, 114),
            (547, 63, -86, 111),
            (584, 58, -86, 105),
            (680, 36, -43, 61),
            (729, 23, 4, 30),
        ],
        IRON,
        0.38,
    )
    k.hull(
        "Fore blade",
        [(571, 5, -83, -40), (636, 6, -123, -42), (654, 5, -123, -41), (697, 4, -28, -14)],
        GOLD,
    )
    for z, y in ((555, 111), (-111, 150)):
        k.group = "Sensor spires"
        k.drum(IRON, (0, y + 32, z), 3, 66, "y", count=12)
        k.box(LIGHT, (0, y + 26, z), (44, 4, 5))
        k.box("Signal", (0, y + 64, z), (3, 5, 3))
    k.bridge(0, 111, 504, 26)


def destroyer(k):
    k.hull(
        "Aft boom",
        [
            (-472, 28, 26, 55),
            (-390, 43, 15, 55),
            (-350, 45, -32, 55),
            (-127, 56, -32, 56),
            (-4, 64, -32, 56),
            (108, 51, -43, 55),
        ],
        IRON,
        0.36,
    )
    k.hull(
        "Crown",
        [
            (-321, 15, 45, 59),
            (-300, 15, 44, 71),
            (-203, 17, 45, 71),
            (-194, 18, 45, 62),
            (111, 22, 40, 62),
            (219, 24, 43, 71),
            (335, 20, 41, 61),
        ],
        OXIDE,
    )
    k.hull(
        "Forward hull",
        [
            (60, 47, -39, 55),
            (174, 70, -43, 55),
            (302, 80, -41, 55),
            (351, 49, -54, 55),
            (367, 68, -52, 61),
            (411, 68, -30, 54),
            (469, 40, -8, 23),
            (475, 34, 9, 13),
        ],
        IRON,
        0.4,
    )
    k.hull(
        "Ventral fin",
        [
            (-82, 24, -32, -30),
            (46, 25, -88, -22),
            (335, 26, -106, -19),
            (373, 26, -53, -18),
            (425, 23, -22, -16),
        ],
        OXIDE,
    )
    for s in (-1, 1):
        k.hull(
            "Catamaran",
            [
                (-207, 23, -14, 6, 95),
                (-45, 39, -22, 15, 111),
                (14, 37, -16, 17, 118),
                (106, 61, -67, 17, 143),
                (346, 61, -67, 17, 143),
                (438, 30, -57, -30, 130),
            ],
            IRON,
            0.19,
            s,
        )
        k.hull(
            "Engine housing",
            [
                (-74, 28, -91, -39, 120),
                (35, 34, -94, -34, 121),
                (305, 34, -94, -34, 121),
                (350, 53, -96, -34, 150),
                (430, 32, -83, -44, 130),
            ],
            OXIDE,
            0.33,
            s,
        )
        k.hull(
            "Shoulder bands",
            [(15, 45, -44, 14, 69), (44, 57, -51, 17, 71), (106, 58, -51, 17, 71)],
            LIGHT,
            0.12,
            s,
        )
        k.hull(
            "Forward yoke",
            [(180, 55, -29, 17, 68), (228, 59, -32, 22, 70), (253, 51, -34, 19, 70)],
            LIGHT,
            0.17,
            s,
        )
        k.hull(
            "Winglet",
            [(128, 27, -62, -50, 215), (169, 27, -62, -50, 215), (202, 8, -61, -51, 201)],
            GOLD,
            0.23,
            s,
        )
        k.drive(s * 119, -65, -127, 38, 66, 0.88)
        k.hull(
            "Exhaust collar",
            [(-91, 35, -98, -32, 119), (-86, 50, -109, -22, 119), (-72, 36, -98, -32, 119)],
            IRON,
            0.4,
            s,
        )
        k.hull("Yoke fairing", [(185, 38, 5, 29, 85), (235, 38, 5, 29, 85)], IRON, 0.34, s)
    k.hull("Signal platform", [(-21, 18, 54, 71), (57, 18, 54, 71)], IRON)
    k.bridge(0, 64, 307, 17)


def frigate(k):
    k.hull("Tail rail", [(-307, 30, -9, 10), (-74, 34, -20, 23), (-22, 35, -19, 20)], OXIDE)
    k.hull(
        "Main hull",
        [
            (-37, 53, -22, 13),
            (11, 68, -32, 34),
            (76, 72, -50, 36),
            (146, 74, -50, 32),
            (181, 64, -45, 25),
            (207, 54, -15, 20),
        ],
        IRON,
        0.45,
    )
    k.hull(
        "Bow",
        [
            (185, 44, -21, 23),
            (224, 55, -27, 24),
            (241, 54, -26, 29),
            (278, 41, -19, 27),
            (309, 29, -10, -6),
        ],
        IRON,
        0.36,
    )
    k.hull(
        "Pilot house",
        [(10, 5, 26, 41, 20), (22, 5, 26, 71, 20), (99, 5, 27, 71, 20), (114, 7, 26, 33, 20)],
        OXIDE,
    )
    k.bridge(20, 62, 63, 14)
    k.box(IRON, (20, 75, 58), (9, 19, 11))
    k.group = "Antenna"
    k.drum(LIGHT, (20, 87, 58), 1.2, 48, "y", count=12)
    k.box(IRON, (20, 83, 58), (13, 5, 5))
    for s in (-1, 1):
        k.hull(
            "Tail blades",
            [
                (-306, 12, -12, 14, 27),
                (-239, 18, -15, 17, 33),
                (-224, 6, -8, 11, 25),
                (-211, 21, -16, 19, 34),
                (-74, 33, -20, 23, 46),
            ],
            IRON,
            0.36,
            s,
        )
        k.hull(
            "Swept arms",
            [
                (-53, 15, -26, 0, 99),
                (-29, 32, -31, 2, 96),
                (10, 25, -28, 7, 91),
                (110, 24, -24, 17, 93),
                (150, 33, -25, 3, 106),
                (246, 10, -17, -3, 86),
            ],
            IRON,
            0.32,
            s,
        )
        k.hull(
            "Shoulder",
            [
                (-16, 15, -21, -10, 135),
                (3, 22, -24, -12, 140),
                (125, 22, -22, -12, 140),
                (144, 18, -24, -6, 145),
            ],
            LIGHT,
            0.36,
            s,
        )
        k.group = "Sloped armour"
        k.loft(
            IRON,
            [
                [(s * x, y, z) for x, y in ((86, 22), (99, 14), (159, -21), (155, -24), (86, -12))]
                for z in (0, 126)
            ],
        )
        if k.fine:
            k.strakes(
                np.array([(s * x, y, z) for z in (0, 126) for x, y in ((99, 14), (159, -21))]), s, IRON
            )
        k.hull(
            "Outrigger",
            [
                (-64, 29, -70, -40, 160),
                (1, 32, -78, -40, 162),
                (141, 15, -58, -35, 159),
                (160, 7, -54, -36, 159),
            ],
            OXIDE,
            0.3,
            s,
        )
        k.hull(
            "Thrust link",
            [(-34, 5, -51, -24, 159), (4, 6, -47, -16, 159), (144, 5, -43, -18, 159)],
            GOLD,
            0.15,
            s,
        )
        k.drive(s * 160, -54, -128, 47, 64, 0.58)
        k.hull(
            "Thrust collar",
            [(-76, 41, -78, -30, 160), (-72, 52, -84, -24, 160), (-65, 42, -78, -30, 160)],
            IRON,
            0.44,
            s,
        )


def minelayer(k):
    k.hull(
        "Magazine",
        [
            (-104, 44, -37, 20),
            (-55, 71, -26, 38),
            (38, 77, -26, 54),
            (124, 80, -26, 41),
            (156, 70, -26, 34),
        ],
        IRON,
        0.45,
    )
    k.hull(
        "Mine chute",
        [(-105, 42, -35, -16), (-50, 43, -96, -13), (77, 41, -87, -17), (98, 43, -53, -26)],
        OXIDE,
        0.31,
    )
    k.hull(
        "Bow",
        [
            (152, 70, -26, 34),
            (192, 69, -16, 27),
            (244, 61, -16, 23),
            (288, 49, -17, 14),
            (303, 45, -26, 7),
            (325, 40, -8, -4),
        ],
        IRON,
        0.25,
    )
    k.hull("Stern", [(-283, 48, -26, 18), (-218, 46, -26, 23), (-88, 63, -26, 22)], OXIDE)
    k.hull(
        "Mine ejector",
        [(-285, 28, -33, -14), (-251, 53, -83, -14), (-219, 46, -88, -16), (-198, 44, -27, -16)],
        IRON,
    )
    k.hull("Dorsal rudder", [(-300, 6, 28, 59), (-288, 6, 28, 59), (-252, 7, 23, 29)], GOLD)
    k.hull(
        "Conning tower", [(-30, 20, 31, 47), (7, 22, 33, 66), (30, 22, 37, 66), (71, 20, 32, 52)], OXIDE
    )
    k.bridge(0, 66, 18, 16)
    for s in (-1, 1):
        k.hull(
            "Stern wings",
            [
                (-326, 16, 20, 33, 32),
                (-300, 19, 7, 34, 33),
                (-238, 26, 6, 34, 28),
                (-228, 18, 5, 21, 27),
            ],
            LIGHT,
            0.24,
            s,
        )
        k.drive(s * 40, -8, -314, 17, 50)
        k.hull(
            "Flank pods",
            [
                (-145, 16, 14, 19, 71),
                (-75, 30, -21, 19, 85),
                (-39, 29, -26, 19, 99),
                (55, 27, -26, 19, 106),
                (101, 20, -22, 13, 105),
            ],
            GOLD,
            0.18,
            s,
        )
        k.hull(
            "Flank insets",
            [
                (-106, 10, -12, 10, 99),
                (-43, 13, -17, 11, 117),
                (51, 8, -17, 11, 125),
                (72, 7, -14, 9, 124),
            ],
            OXIDE,
            0.19,
            s,
        )
        k.drum(IRON, (s * 39, 17, -102), 7, 227, count=18)
        k.group = "Cradle tines"
        for z in (-210, -180, -150, -120, 110, 140, 170):
            k.beam(IRON, (s * 34, -20, z), (s * 46, -42, z), 7, 7)
            k.beam(OXIDE, (s * 46, -42, z), (s * 25, -76, z), 6, 6)
            k.box(GOLD, (s * 24, -77, z), (13, 5, 6))


def build(key, parts, fine):
    shape, pitch = {
        "bora_carrier": (carrier, 48),
        "bora_cruiser": (cruiser, 35),
        "bora_destroyer": (destroyer, 27),
        "bora_frigate": (frigate, 18),
        "bora_minelayer": (minelayer, 17),
    }[key]
    k = Yard(fine, pitch)
    shape(k)
    k.fittings(parts)
    return finish_hull(k, key, parts)


def dress(paints):
    from tools.studio.capital import dress_armour, lamp

    dress_armour(paints, 2102)
    lamp(paints["Drive"], "54ffab", 5)
    lamp(paints["Signal"], "ffc572", 4)


def render(key, parts, retail=False):
    import bpy
    from tools.studio import picture

    scene = bpy.context.scene
    # Hidden far objects retain their metre-scale world matrices. Exclude
    # them from the inspection camera and the lighting rig after exporting.
    if not retail:
        for obj in list(bpy.data.collections["far"].objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    span = max(np.ptp(probe.triangles(parts), axis=(0, 1)))
    for obj in scene.objects:
        if obj.parent is None:
            obj.scale *= 18 / span
    bpy.context.view_layer.update()
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for card in prefs.devices:
        card.use = card.type == "OPTIX"
    if not any(card.use for card in prefs.devices):
        raise RuntimeError("OptiX unavailable")
    scene.cycles.device = "GPU"
    scene.cycles.samples = 16 if retail else 128
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.max_bounces = 5
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = (1536, 864) if retail else (3840, 2160)
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(PRIVATE / (key + ".png") if retail else folder(key) / "review.png")
    scene.view_settings.view_transform = "Filmic"
    scene.view_settings.look = "Medium High Contrast"
    picture.environment(scene)
    picture.camera(scene, "broadside")
    bpy.ops.render.render(write_still=True)


def author_ship(key, parts):
    import bpy
    from tools.studio import author, contract

    design = contract.read_design(ROOT / "art" / (key + ".json"))
    pitch = max(design["bounds_m"]) / 9
    author.make_source(
        design,
        lambda fine: build(key, parts, fine),
        {m: 1 / pitch for m in design["required_materials"]},
        dress,
    )
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder(key) / "source.blend"), compress=True)
    for level in ("far", "near"):
        author.export_level(design, level, folder(key) / (level + ".glb"))


def generate(key, mode):
    import subprocess
    from PIL import Image
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            scrub.blender_path(),
            "-b",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            __file__,
            "--",
            key,
            mode,
        ],
        check=True,
    )
    if mode != "compare":
        scrub.clean(folder(key) / "source.blend")
        if mode != "draft":
            path = folder(key) / "review.png"
            with Image.open(path) as image:
                clean = image.convert("RGB")
            clean.info.clear()
            clean.save(path)


def compare():
    """Pair transient textured OCF previews with the finished 4K reviews."""
    from PIL import Image, ImageDraw, ImageFont

    width, height = 1536, 864
    canvas = Image.new("RGB", (2 * width, 132 + len(FLEET) * (height + 96)), "#0a101a")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, value, size, color="#c5d5e4"):
        font = ImageFont.truetype("arial.ttf", size)
        draw.text((x, y), value, font=font, fill=color)

    label(32, 33, "DECODED RETAIL .OCF", 49, "#edc68f")
    label(width + 32, 33, "4K REMASTER", 49, "#91d7ee")
    with probe.retail() as entries:
        for i, key in enumerate(FLEET):
            y = 132 + i * (height + 96)
            ref = probe.triangles(reference(entries, key))
            scores = probe.scores(ref, probe.glb_triangles(folder(key) / "near.glb"))
            mean = sum(scores.values()) / len(scores)
            print(key, scores, mean, flush=True)
            draw.rectangle((0, y, width * 2, y + 95), fill="#192738")
            label(32, y + 22, key.replace("_", " ").upper(), 41)
            for j, (view, score) in enumerate(scores.items()):
                label(760 + j * 450, y + 27, f"{view.upper()}   {score:.6f}", 35)
            label(2600, y + 27, f"MEAN   {mean:.6f}", 35, "#92ecc2")
            for x, path in [(0, PRIVATE / (key + ".png")), (width, folder(key) / "review.png")]:
                with Image.open(path) as image:
                    canvas.paste(
                        image.convert("RGB").resize((width, height), Image.Resampling.LANCZOS),
                        (x, y + 96),
                    )
    canvas.save(SHEET)


if __name__ == "__main__":
    if "--" in sys.argv:
        key, mode = sys.argv[-2:]
        with probe.retail() as entries:
            reference_parts = reference(entries, key, mode == "compare")
        if mode == "compare":
            probe.preview(reference_parts)
            render(key, reference_parts, True)
        else:
            author_ship(key, reference_parts)
            if mode != "draft":
                render(key, reference_parts)
    else:
        import argparse

        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--compare", action="store_true")
        parser.add_argument("--draft", action="store_true")
        parser.add_argument("ships", nargs="*")
        args = parser.parse_args()
        if args.compare and args.ships:
            parser.error("--compare includes the entire fleet")
        for key in args.ships or FLEET:
            if key not in FLEET:
                parser.error(key)
            generate(key, "compare" if args.compare else "draft" if args.draft else "build")
        if args.compare:
            compare()
