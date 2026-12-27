"""Original GalSpan hulls from orthographic measurements of the five OCF assemblies.

python -m tools.studio.ocf_galspan_fleet [ship ...]   rebuild studies
python -m tools.studio.ocf_galspan_fleet --draft      rebuild models without the 4K plate
python -m tools.studio.ocf_galspan_fleet --compare    private inspection plate

Stations run aft to bow in probe space. Only overall limits and equipment
envelopes are read at build time. Retail surfaces and textures stay local.
"""

from pathlib import Path
from random import Random
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import ocf_probe as probe
from tools.studio.ocf_bora_fleet import PRIVATE, ROOT, folder, pack, render
from tools.studio.parts import Kit

HULL = "Ceramic"
ALLOY = "Titanium"
WHITE = "Pearl"
BLUE = "Lagoon"
DARK = "Ink"
# The carrier's record is GALCARRI.DES. The archive has no GALCARRF entry.
FLEET = {
    "galspan_carrier": ("GALCARRI.DES", "GALCARRI.OCF"),
    "galspan_cruiser": ("GALCRUSF.DES", "GALCRUIS.OCF"),
    "galspan_destroyer": ("GALDESTF.DES", "GALDEST.OCF"),
    "ibis": ("GALFRIG.DES", "GALFRIG.OCF"),
    "galspan_miner": ("GALMINE.DES", "GALMINE.OCF"),
}
SHEET = PRIVATE / "wave21c_galspan_fleet_compare.png"
__all__ = ["FLEET", "PRIVATE", "ROOT", "folder", "pack", "reference"]


def reference(entries, key, textured=False):
    des, ocf = FLEET[key]
    actual = dict(probe.config(entries[des])["MAIN"])["OCF_FILE"][0].upper()
    if actual != ocf:
        raise ValueError(f"{des} references {actual}, expected {ocf}")
    return probe.assemble(entries, actual, textured)


class Slip(Kit):
    """Faceted corporate hulls under folded cladding, laid out from one centreline."""

    def __init__(self, fine, pitch):
        super().__init__(fine)
        self.pitch = pitch
        self.rng = Random(2103)
        self.cx = 0

    def clad(self, name, rings, paint=HULL, belly=ALLOY, ends=True, bands=()):
        """A closed skin of any section, plated in the near model. Bands carry the livery."""
        self.group = name
        rings = np.array(rings, float)
        if not self.fine:
            self.loft(paint, rings.tolist())
            for i in bands:
                strip = []
                for ring in rings:
                    a, b = ring[i], ring[(i + 1) % len(ring)]
                    out = (a + b) / 2 - ring.mean(0)
                    out *= self.pitch * 0.024 / np.linalg.norm(out)
                    strip.append([(a - out), (b - out), (b + out), (a + out)])
                self.loft(BLUE, np.array(strip).tolist())
            return
        backing = [rings[0]]
        for a, b in zip(rings, rings[1:]):
            # Warped spans need intermediate frames so no diagonal pierces a plate.
            u, v = np.roll(a, -1, 0) - a, np.roll(b, -1, 0) - b
            warp = np.abs(np.einsum("ij,ij->i", np.cross(u, v), b - a)).max()
            size = np.linalg.norm(b - a, axis=1).max() * self.pitch**2
            steps = 12 if warp > 0.012 * size else 1
            backing.extend((1 - t) * a + t * b for t in np.linspace(0, 1, steps + 1)[1:])
        # Hold the dark core below the cladding so it only shows in the seams.
        core = []
        for ring in backing:
            inward = ring.mean(0) - ring
            reach = np.maximum(np.linalg.norm(inward, axis=1, keepdims=True), 1e-9)
            core.append((ring + inward * np.minimum(0.25, self.pitch * 0.07 / reach)).tolist())
        self.loft(DARK, core)
        for a, b in zip(rings, rings[1:]):
            heart = (a.mean(0) + b.mean(0)) / 2
            for i in range(len(a)):
                j = (i + 1) % len(a)
                quad = np.array([a[i], a[j], b[i], b[j]])
                if i in bands:
                    self.plates(quad, heart, BLUE, BLUE)
                else:
                    self.plates(quad, heart, paint, belly)
        if ends:
            for ring, inner in ((rings[0], rings[1]), (rings[-1], rings[-2])):
                middle = ring.mean(0)
                away = middle - inner.mean(0)
                away *= self.pitch * 0.03 / np.linalg.norm(away)
                face = middle + (ring - middle) * 0.93
                self.loft(ALLOY, [(face - away * 0.4).tolist(), (face + away).tolist()])

    def form(self, name, rows, paint=HULL, s=1, x=0, bands=(), **options):
        """Rows are z, then height and half breadth pairs from deck to keel.

        Band n lies between levels n and n + 1 on both sides. Band -1 is the deck.
        """
        offsets = x if isinstance(x, (list, tuple)) else [x] * len(rows)
        rings = []
        for (z, *pairs), shift in zip(rows, offsets):
            level = list(zip(pairs[::2], pairs[1::2]))
            at = self.cx + s * shift
            rings.append(
                [(at + w, y, z) for y, w in level] + [(at - w, y, z) for y, w in reversed(level)]
            )
        n = len(rings[0])
        both = {j for i in bands for j in ((n - 1,) if i < 0 else (i, n - 2 - i))}
        self.clad(name, rings, paint, bands=sorted(both), **options)

    def flank(self, name, rows, paint=HULL, s=1, **options):
        """Rows are z and an explicit outline. Mirroring keeps the point order."""
        self.clad(
            name,
            [[(self.cx + s * x, y, z) for x, y in line] for z, line in rows],
            paint,
            **options,
        )

    def span(self, name, rows, paint=HULL, s=1, lip=0.18, **options):
        """Outboard stations: x, aft, fore, underside, deck. Edges fold by lip."""
        rings = []
        for x, aft, fore, low, high in rows:
            h, d = (high - low) * lip, min((high - low) * lip, (fore - aft) * 0.2)
            x = self.cx + s * x
            rings.append(
                [
                    (x, high, aft + d),
                    (x, high, fore - d),
                    (x, high - h, fore),
                    (x, low + h, fore),
                    (x, low, fore - d),
                    (x, low, aft + d),
                    (x, low + h, aft),
                    (x, high - h, aft),
                ]
            )
        self.clad(name, rings, paint, **options)

    def web(self, name, outline, width, paint=ALLOY):
        """An upright profile in z and y, extruded across the ship."""
        self.group = name
        self.loft(paint, [[(self.cx + w, y, z) for z, y in outline] for w in (-width, width)])

    def pier(self, name, rows, paint=ALLOY, z=0, t=1):
        """A tapered post. Rows are height, half breadth, near edge and far edge."""
        self.group = name
        self.loft(
            paint,
            [
                [(self.cx + x * w, y, z + t * d) for x, d in ((-1, a), (1, a), (1, b), (-1, b))]
                for y, w, a, b in rows
            ],
        )

    def plates(self, points, heart, paint, belly):
        """Raised cladding with folded edges, livery, louvres and crew windows."""
        a, b, c, d = points
        width = (np.linalg.norm(b - a) + np.linalg.norm(d - c)) / 2
        length = (np.linalg.norm(c - a) + np.linalg.norm(d - b)) / 2
        if min(width, length) < self.pitch * 0.02:
            return
        nx = max(1, round(width / self.pitch))
        ny = max(1, round(length / (self.pitch * 1.7)))
        for i in range(nx):
            for j in range(ny):

                def patch(left, top, right, bottom):
                    result = []
                    for u, v in ((left, top), (right, top), (right, bottom), (left, bottom)):
                        x, y = (i + u) / nx, (j + v) / ny
                        result.append((a * (1 - x) + b * x) * (1 - y) + (c * (1 - x) + d * x) * y)
                    return np.array(result)

                face = patch(0.014, 0.01, 0.986, 0.99)
                normal = np.cross(face[3] - face[1], face[2] - face[0])
                area = np.linalg.norm(normal)
                if area < 1e-6 * self.pitch**2:
                    continue
                normal /= area
                if normal @ (face.mean(0) - heart) < 0:
                    normal = -normal
                depth = normal * min(self.pitch * 0.024, width * 0.09, length * 0.09)
                roll = self.rng.random()
                base = belly if normal[1] < -0.3 else paint
                if roll < 0.9 or base == BLUE:
                    coat = base
                elif roll < 0.96:
                    coat = HULL if base == ALLOY else ALLOY
                else:
                    coat = WHITE
                self.loft(
                    coat,
                    [
                        face - depth * 0.35,
                        face + depth * 0.65,
                        patch(0.04, 0.028, 0.96, 0.972) + depth,
                    ],
                )
                if min(width / nx, length / ny) < self.pitch * 0.55:
                    continue

                def tile(finish, box, low=0.85, high=1.8):
                    self.loft(finish, [patch(*box) + depth * low, patch(*box) + depth * high])

                if roll < 0.12:
                    # Flush louvre bank.
                    tile(DARK, (0.17, 0.18, 0.83, 0.74), 0.8, 1.25)
                    for n in range(4):
                        y = 0.23 + n * 0.125
                        tile(ALLOY, (0.2, y, 0.8, y + 0.06), 1.1, 1.8)
                elif roll < 0.27:
                    # Folded service cover with a cyan livery bar.
                    self.loft(
                        HULL if coat != HULL else ALLOY,
                        [
                            patch(0.1, 0.08, 0.9, 0.56) + depth * 0.9,
                            patch(0.14, 0.1, 0.86, 0.54) + depth * 1.8,
                        ],
                    )
                    tile(WHITE if coat == BLUE else BLUE, (0.1, 0.64, 0.9, 0.72))
                elif roll < 0.36 and abs(normal[1]) < 0.8:
                    # Crew deck windows on the hull sides.
                    tile(DARK, (0.08, 0.4, 0.92, 0.6), 0.85, 1.3)
                    for n in range(4):
                        x = 0.13 + n * 0.21
                        tile("Signal", (x, 0.45, x + 0.12, 0.55), 1.2, 1.6)
                elif roll < 0.48:
                    tile(WHITE, (0.09, 0.1, 0.17, 0.9))
                elif roll < 0.6:
                    tile(coat, (0.3, 0.12, 0.88, 0.46), 0.9, 1.7)
                    tile(DARK, (0.12, 0.12, 0.2, 0.46), 0.9, 1.2)

    def slot(self, x, y, z, w, h, length):
        """Rectangular ion drive with a stepped throat, exhausting towards -z."""
        self.group = "Ion drives"
        x += self.cx

        def ring(u, v, at):
            c = min(u, v) * 0.3
            corners = [(u - c, v), (u, v - c), (u, c - v), (u - c, -v)]
            corners += [(-i, -j) for i, j in corners]
            return [(x + i, y + j, at) for i, j in corners]

        w, h = w / 2, h / 2
        self.loft(
            ALLOY,
            [
                ring(w, h, z + length),
                ring(w, h, z + length * 0.3),
                ring(w * 0.93, h * 0.93, z),
                ring(w * 0.8, h * 0.74, z),
                ring(w * 0.8, h * 0.74, z + length),
            ],
            loop=True,
        )
        self.loft("Drive", [ring(w * 0.81, h * 0.76, z + length * t) for t in (0.36, 0.6)])
        if self.fine:
            for t in (0.4, 0.55, 0.7):
                self.loft(
                    BLUE if t == 0.55 else DARK,
                    [ring(w * 1.02, h * 1.03, z + length * v) for v in (t, t + 0.07)],
                )
            for i in range(1, 5):
                at = x - w * 0.8 + i * w * 0.32
                self.box(DARK, (at, y, z + length * 0.24), (w * 0.035, h * 1.48, length * 0.18))

    def bell(self, x, y, z, r, length):
        """Round auxiliary thruster."""
        self.group = "Ion drives"
        x += self.cx
        self.lathe(
            ALLOY,
            (x, y, z),
            "z",
            [(0, 0.92 * r), (0.4 * length, r), (length, r), (length, 0.72 * r), (0, 0.76 * r)],
            30,
        )
        self.drum("Drive", (x, y, z + 0.4 * length), 0.77 * r, 0.2 * length)
        if self.fine:
            self.ring(BLUE, (x, y, z + 0.6 * length), 1.03 * r, 0.9 * r, 0.14 * length)
            self.drum(DARK, (x, y, z + 0.27 * length), 0.2 * r, 0.12 * length, count=18)

    def bridge(self, x, y, z, w):
        """Stepped citadel with wraparound glazing and bridge wings."""
        self.group = "Command citadel"
        x += self.cx

        def tier(paint, low, high, u, v):
            self.loft(
                paint,
                [
                    [(x - a, h, z - b), (x + a, h, z - b), (x + a, h, z + c), (x - a, h, z + c)]
                    for h, a, b, c in ((low, u, v, v), (high, u * 0.88, v * 0.96, v * 0.82))
                ],
            )

        tier(HULL, y - 0.1 * w, y + 0.22 * w, w, 0.95 * w)
        tier("Glass", y + 0.2 * w, y + 0.36 * w, 0.84 * w, 0.72 * w)
        tier(WHITE, y + 0.35 * w, y + 0.44 * w, 0.8 * w, 0.68 * w)
        for i in range(-3, 4) if self.fine else ():
            self.box(
                "Signal",
                (x + i * 0.22 * w, y + 0.08 * w, z + 0.88 * w),
                (0.13 * w, 0.05 * w, 0.05 * w),
            )
            self.beam(
                DARK,
                (x + i * 0.23 * w, y + 0.2 * w, z + 0.725 * w),
                (x + i * 0.21 * w, y + 0.36 * w, z + 0.59 * w),
                0.025 * w,
                0.03 * w,
            )
        for s in (-1, 1):
            self.box(BLUE, (x + s * 0.92 * w, y + 0.14 * w, z), (0.2 * w, 0.12 * w, 1.2 * w))

    def bay(self, x, y, z, height, length, s=1):
        """Open hangar mouth in a hull side, with a bright sill and deep shadow."""
        self.group = "Hangar bay"
        at = self.cx + s * x
        t = height * 0.08
        self.box(DARK, (at, y, z), (t, height, length))
        for v in (-1, 1):
            self.box(WHITE, (at + s * t, y + v * height * 0.5, z), (t * 2.4, t, length * 1.04))
            self.box(ALLOY, (at + s * t, y, z + v * length * 0.5), (t * 2.4, height, t * 1.6))
        n = 12 if self.fine else 3
        for i in range(n):
            self.box(
                "Signal" if i % 2 else "Drive",
                (at + s * t * 0.7, y + height * 0.32, z + length * ((i + 0.5) / n - 0.5)),
                (t * 0.5, height * 0.06, length * 0.5 / n),
            )
        for i in range(5 if self.fine else 0):
            self.box(
                BLUE,
                (at + s * t * 0.7, y - height * 0.12, z + length * (i - 2) * 0.18),
                (t * 0.6, height * 0.42, length * 0.09),
            )

    def fittings(self, parts):
        """Original turrets and generators inside the measured equipment envelopes."""
        for part in parts.values():
            tris = probe.triangles({0: part})
            if not len(tris):
                continue
            low, high = tris.min((0, 1)), tris.max((0, 1))
            dims, pivot = high - low, (low + high) / 2
            if max(dims) > 32:
                continue
            axis, up = int(dims.argmax()), int(dims.argmin())
            across = 3 - axis - up
            if "GEN" in part["key"]:
                self.group = "Generators"
                self.box(BLUE, pivot, dims, min(dims) * 0.1)
                for i in range(3 if self.fine else 0):
                    size, at = dims * 1.02, pivot.copy()
                    at[axis] += dims[axis] * (i - 1) * 0.3
                    size[axis] = dims[axis] * 0.1
                    size[across] *= 0.8
                    self.box(WHITE, at, size)
                continue
            self.group = "Point defence"
            # The barrel tips carry most of the vertices in these envelopes.
            way = 1 if pivot[axis] < tris[:, :, axis].mean() else -1
            mount, size = pivot.copy(), dims.copy()
            mount[axis] -= way * dims[axis] * 0.24
            size[axis] *= 0.5
            size[up] *= 0.55
            self.box(ALLOY, mount, size, min(size) * 0.12)
            radius = min(size[axis], size[across]) * 0.4
            self.drum(HULL, mount, radius, dims[up] * 0.98, "xyz"[up], count=18)
            for s in (-1, 1):
                barrel = pivot.copy()
                barrel[axis] += way * dims[axis] * 0.22
                barrel[across] += s * dims[across] * 0.14
                self.drum(DARK, barrel, dims[up] * 0.09, dims[axis] * 0.56, "xyz"[axis], count=12)

    def fit(self, ref):
        """Calibrate both LODs independently to the visible OCF limits."""
        xyz = np.vstack([b.points for b in self.bodies.values()])
        low, high = ref.min((0, 1)), ref.max((0, 1))
        scale = (high - low - 0.002) / np.ptp(xyz, axis=0)
        shift = low + 0.001 - xyz.min(0) * scale
        if np.abs(scale - 1).max() > 0.03:
            raise ValueError(f"Hull drifted from its measured envelope: {scale}")
        for b in self.bodies.values():
            v = np.asarray(b.points) * scale + shift
            b.points = (v[:, [0, 2, 1]] * [1, -1, 1]).tolist()
        return self


def carrier(k):
    k.cx = 10
    k.form(
        "Flight deck",
        [
            (-658, 61, 72, 50, 75, 26, 74, 16, 70),
            (-632, 61, 82, 50, 95, 10, 95, -6, 90),
            (-466, 61, 106, 45, 118, -36, 121, -39, 110),
            (-458, 54, 106, 34, 121, -38, 121, -41, 110),
            (-427, 54, 106, 34, 121, -40, 121, -62, 86),
            (-113, 54, 106, 34, 121, -40, 121, -56, 119),
            (204, 54, 106, 34, 121, -40, 121, -56, 119),
            (445, 54, 80, 34, 92, -40, 92, -56, 78),
            (514, 50, 70, 32, 80, -40, 78, -56, 66),
            (591, 42, 54, 30, 57, -40, 55, -56, 45),
            (638, 33, 30, 20, 33, -20, 32, -54, 24),
            (662, 26, 27, 20, 28, 14, 27, 8, 22),
        ],
        bands=(0,),
    )
    k.form(
        "Reactor keel",
        [
            (-366, -50, 92, -58, 90, -98, 74, -110, 68),
            (-354, -50, 94, -58, 92, -142, 62, -151, 56),
            (-322, -50, 98, -58, 96, -152, 52, -160, 46),
            (-113, -50, 105, -58, 103, -171, 45, -178, 37),
            (-112, -50, 106, -58, 104, -184, 41, -192, 35),
            (204, -50, 106, -58, 104, -184, 41, -192, 35),
            (205, -50, 106, -58, 102, -147, 44, -155, 36),
            (452, -50, 78, -58, 72, -147, 30, -155, 24),
            (588, -50, 48, -55, 44, -60, 20, -63, 12),
        ],
        ALLOY,
    )
    k.form(
        "Prow blade", [(586, -50, 34, -70, 28, -86, 14), (627, -50, 16, -85, 13, -119, 8)], BLUE
    )
    for x in (-30, 12):
        k.slot(x, -104, -376, 37, 72, 14)
    for s in (-1, 1):
        k.cx = 10
        k.span(
            "Aft wing",
            [(85, -632, -452, -20, 54), (125, -632, -466, -8, 54), (314, -632, -555, -5, 54)],
            s=s,
        )
        k.span("Wing livery", [(150, -618, -520, 40, 56), (296, -618, -563, 40, 56)], BLUE, s)
        k.slot(s * 228, 31, -651, 124, 30, 24)
        k.cx = 5
        k.span(
            "Mid pylon",
            [(100, -222, -121, -40, 33), (182, -222, -121, -32, 33), (306, -222, -155, -8, 33)],
            ALLOY,
            s,
        )
        k.span("Mid rail", [(296, -388, -152, -8, 33), (360, -330, -172, -8, 33)], s=s)
        k.span(
            "Machinery stub", [(105, -413, -291, -34, 28), (182, -408, -297, -30, 14)], ALLOY, s
        )
        k.span(
            "Fore pylon",
            [(100, -98, -3, -40, 33), (308, -60, -2, -8, 33), (320, -58, 0, -8, 33)],
            ALLOY,
            s,
        )
        k.span("Outer rail", [(308, -59, 497, -8, 33), (372, -49, 448, -8, 33)], s=s)
        k.span(
            "Bow yoke",
            [
                (50, 445, 591, -54, 36),
                (187, 445, 591, -22, 33),
                (250, 424, 545, -14, 33),
                (312, 423, 497, -8, 33),
            ],
            s=s,
            bands=(1, 2),
        )
        for name, rows, offset, w in (
            ("Aft hangar", [(-419, 1), (-252, 1), (-222, 0)], 257, 46),
            ("Main hangar", [(12, 0), (42, 1), (198, 1)], 239, 69),
            ("Launch hangar", [(220, 1), (375, 1), (423, 0)], 239, 69),
        ):
            k.form(
                name,
                [
                    (z, 50, w - 5, 44, w, -102 if full else -22, w, -109 if full else -27, w - 5)
                    for z, full in rows
                ],
                HULL,
                s,
                offset,
            )
            z = (rows[0][0] + rows[-1][0]) / 2
            k.group = "Landing pads"
            x = k.cx + s * offset
            k.box(DARK, (x, 51, z), (w * 1.5, 3, 118))
            for sign in (-1, 1):
                k.box(WHITE, (x + sign * w * 0.7, 52, z), (3, 3, 118))
                k.beam(BLUE, (x, 53, z + 30), (x + sign * w * 0.4, 53, z - 12), 7, 2)
                for j in range(6 if k.fine else 0):
                    k.box("Signal", (x + sign * w * 0.6, 53, z - 50 + j * 20), (3, 2, 5))
        k.bay(309, -58, 304, 36, 129, s)
        k.bay(309, -58, 112, 36, 120, s)
        k.slot(s * 257, -62, -429, 66, 54, 18)
    k.cx = 10
    k.group = "Runway"
    k.box(DARK, (10, 54, 60), (74, 3, 500))
    for s in (-1, 1):
        k.box(WHITE, (10 + s * 34, 55, 60), (3, 3, 494))
        for j in range(20 if k.fine else 0):
            k.box("Signal", (10 + s * 28, 55, -175 + j * 24.5), (3, 2, 7))
    for j in range(10 if k.fine else 3):
        k.box(BLUE, (10, 55, -160 + j * (49 if k.fine else 200)), (5, 2, 24))
    k.bridge(0, 52, -395, 34)


def cruiser(k):
    k.form(
        "Reactor citadel",
        [
            (-465, 10, 45, 5, 52, 0, 52, -28, 45),
            (-372, 42, 10, 20, 46, 2, 75, -29, 60),
            (-303, 102, 12, 48, 56, 8, 90, -31, 58),
            (-90, 126, 18, 68, 68, 8, 125, -33, 65),
            (-78, 127, 20, 68, 68, 6, 112, -33, 65),
            (-52, 70, 34, 60, 60, 0, 68, -34, 58),
        ],
        bands=(2,),
    )
    k.form(
        "Dorsal sail",
        [
            (-174, 128, 11, 124, 15, 116, 16),
            (-146, 141, 11, 134, 15, 116, 17),
            (-91, 153, 12, 146, 16, 120, 18),
            (-81, 138, 13, 134, 16, 118, 18),
        ],
        BLUE,
    )
    k.form(
        "Reactor neck", [(-268, -26, 56, -44, 58, -68, 50), (-52, -30, 60, -50, 62, -74, 52)], ALLOY
    )
    k.form(
        "Ventral armour",
        [
            (-396, -96, 62, -102, 82, -110, 98, -118, 103, -131, 47),
            (-305, -58, 60, -76, 84, -108, 116, -118, 122, -143, 48),
            (-152, -64, 74, -86, 110, -116, 149, -130, 152, -153, 50),
            (-134, -65, 70, -86, 100, -116, 131, -128, 134, -147, 47),
            (-110, -66, 58, -82, 62, -116, 62, -122, 60, -130, 40),
        ],
        bands=(1,),
    )
    k.form(
        "Ventral prow",
        [
            (-122, -55, 46, -84, 46, -116, 32),
            (62, -55, 48, -84, 42, -107, 16),
            (94, -55, 40, -68, 30, -77, 24),
        ],
        ALLOY,
    )
    k.form(
        "Drive sled",
        [
            (-611, -74, 20, -96, 48, -112, 51, -125, 42),
            (-572, -60, 24, -80, 46, -110, 57, -128, 48),
            (-440, -60, 28, -78, 60, -110, 87, -131, 72),
            (-393, -61, 30, -78, 60, -106, 70, -121, 60),
            (-346, -82, 50, -88, 66, -106, 69, -118, 60),
        ],
    )
    k.slot(0, -97, -622, 34, 32, 22)
    for s in (-1, 1):
        k.form(
            "Sled tines",
            [
                (-653, -104, 6, -110, 10, -122, 9),
                (-618, -84, 10, -108, 14, -125, 12),
                (-580, -64, 12, -108, 16, -127, 14),
            ],
            BLUE,
            s,
            [33, 36, 38],
        )
        for z, x, y in ((0, 0, 0), (86, 18, -2.4), (176, 36.5, -5)):
            k.span(
                "Radiator oars",
                [
                    (96 + x, -374 + z, -353 + z, -119 + y, -110 + y),
                    (126 + x, -378 + z, -356 + z, -124 + y, -115 + y),
                    (127 + x, -391 + z, -344 + z, -125 + y, -114 + y),
                    (155 + x, -394 + z, -351 + z, -129 + y, -119 + y),
                    (325 + x, -417 + z, -399 + z, -154 + y, -149 + y),
                ],
                ALLOY,
                s,
            )
        k.slot(s * 27, -11, -475, 43, 24, 18)
        k.span(
            "Flight wings",
            [
                (55, -50, 384, -72, 52),
                (67, -50, 382, -61, 50),
                (90, -32, 376, -33, 47),
                (118, -46, 326, -21, 43),
                (157, -66, 228, -9, 37),
                (171, -72, 75, -3, 34),
                (183, -79, -70, 5, 26),
            ],
            s=s,
        )
        k.span("Wing chevrons", [(75, 30, 190, 40, 55), (145, 0, 110, 30, 44)], BLUE, s)
        k.bay(159, 14, 176, 20, 88, s)
    k.form(
        "Spine",
        [
            (-62, 84, 10, 70, 30, 0, 62, -72, 48),
            (65, 97, 12, 72, 36, 0, 64, -76, 46),
            (115, 112, 14, 74, 40, 0, 66, -76, 45),
            (165, 107, 14, 74, 42, 0, 68, -76, 45),
            (228, 75, 18, 68, 42, 0, 70, -76, 42),
            (300, 74, 20, 62, 44, 0, 72, -76, 38),
        ],
        bands=(1,),
    )
    k.form(
        "Bow",
        [
            (228, 73, 14, 60, 34, 5, 52, -50, 32, -75, 18),
            (300, 74, 20, 56, 45, 5, 66, -46, 46, -77, 20),
            (384, 70, 22, 48, 58, 5, 85, -36, 60, -74, 24),
            (460, 57, 20, 42, 45, 5, 67, -31, 45, -58, 18),
            (532, 38, 16, 28, 32, 5, 48, -44, 24, -69, 10),
            (556, 32, 14, 22, 26, 3, 40, -40, 20, -62, 9),
            (652, 0, 4, -3, 6, -8, 7, -14, 6, -21, 3),
        ],
        bands=(1, 2),
    )
    k.form(
        "Forward sail",
        [
            (238, 72, 10, 66, 14, 50, 18),
            (258, 90, 10, 82, 13, 50, 18),
            (380, 98, 9, 88, 13, 50, 18),
            (401, 67, 10, 62, 13, 48, 16),
        ],
        BLUE,
    )
    k.form(
        "Bridge block",
        [(400, 64, 9, 45, 16), (412, 78, 9, 45, 16), (440, 78, 9, 45, 16), (459, 56, 9, 40, 14)],
        WHITE,
    )
    k.form(
        "Chin keel",
        [
            (320, -60, 22, -68, 16, -74, 12),
            (345, -60, 24, -86, 17, -99, 12),
            (400, -56, 24, -86, 17, -99, 12),
            (464, -48, 20, -54, 14, -58, 10),
        ],
        ALLOY,
    )
    k.bridge(0, 71, 425, 15)


def destroyer(k):
    k.cx = 1
    k.form(
        "Aft spine",
        [
            (-446, 26, 6, 22, 9, 18, 9, 15, 6),
            (-380, 58, 15, 46, 30, 6, 26, -12, 12),
            (-366, 61, 18, 48, 37, 4, 33, -14, 15),
            (-290, 58, 17, 46, 33, 4, 30, -15, 15),
            (-220, 52, 16, 42, 29, -4, 28, -24, 15),
            (-50, 54, 16, 42, 30, -10, 32, -38, 14),
            (40, 54, 18, 42, 30, -20, 30, -48, 14),
        ],
        bands=(0, 1),
    )
    k.form(
        "Dorsal citadel",
        [
            (-65, 35, 22, 28, 30, 5, 30, 0, 26),
            (-24, 67, 18, 56, 24, 20, 30, 0, 28),
            (122, 84, 15, 72, 23, 30, 28, 0, 26),
            (205, 93, 13, 82, 20, 30, 27, 0, 25),
            (247, 92, 13, 82, 20, 30, 27, 0, 25),
            (251, 84, 15, 74, 22, 30, 26, 0, 25),
            (320, 77, 14, 66, 22, 20, 28, -8, 26),
            (350, 54, 18, 44, 25, 10, 29, -10, 28),
            (440, 23, 22, 14, 28, 0, 29, -10, 28),
            (465, 13, 22, 6, 26, -4, 27, -10, 27),
        ],
        bands=(1,),
    )
    k.form(
        "Ventral keel",
        [
            (-24, -28, 18, -45, 20, -58, 18, -62, 14),
            (-14, -28, 20, -60, 19, -90, 18, -96, 14),
            (108, -20, 24, -60, 21, -100, 19, -107, 16),
            (203, -8, 27, -60, 23, -102, 19, -110, 16),
            (232, -8, 28, -40, 24, -66, 20, -73, 16),
            (340, -8, 28, -40, 24, -58, 18, -62, 13),
            (366, -18, 26, -30, 21, -53, 16, -58, 11),
            (389, -31, 11, -38, 13, -50, 12, -55, 8),
        ],
        ALLOY,
    )
    for s in (-1, 1):
        k.form(
            "Tail horns",
            [
                (-483, 73, 3, 70, 5, 66, 3),
                (-455, 73, 7, 66, 11, 57, 7),
                (-368, 67, 9, 58, 15, 42, 9),
                (-250, 55, 8, 48, 12, 40, 8),
            ],
            BLUE,
            s,
            [11, 20, 22, 15],
        )
        k.span(
            "Tailplane",
            [
                (22, -266, 60, -14, 38),
                (68, -293, 52, -3, 27),
                (79, -174, 42, 0, 24),
                (99, -148, 34, 3, 20),
            ],
            s=s,
        )
        k.span("Tail livery", [(38, -236, -90, 24, 38), (66, -240, -110, 18, 30)], BLUE, s)
        k.flank(
            "Drive housing",
            [
                (-421, [(66, -17), (92, -18), (100, -26), (102, -36), (92, -42), (72, -43), (60, -36), (59, -26)]),
                (-416, [(66, -16), (92, -17), (105, -26), (111, -40), (92, -44), (72, -46), (58, -40), (56, -26)]),
                (-388, [(62, -12), (90, -14), (108, -26), (118, -40), (95, -46), (70, -50), (52, -44), (48, -26)]),
                (-226, [(60, -12), (95, -15), (115, -24), (126, -43), (100, -52), (68, -61), (44, -50), (40, -26)]),
                (-176, [(62, -18), (85, -20), (102, -30), (109, -44), (92, -50), (70, -55), (50, -48), (46, -30)]),
                (-147, [(58, -42), (64, -42), (70, -43), (72, -46), (68, -48), (62, -49), (55, -48), (54, -44)]),
            ],
            s=s,
            bands=(1,),
        )
        k.span("Drive crossbar", [(0, -370, -243, -32, -10), (52, -352, -238, -32, -10)], ALLOY, s)
        k.flank(
            "Vector shroud",
            [
                (-468, [(52, -6), (96, -12), (112, -30), (126, -52), (82, -52), (40, -51), (35, -38), (33, -27)]),
                (-446, [(60, -11), (92, -15), (103, -28), (112, -44), (82, -48), (52, -47), (46, -36), (45, -26)]),
                (-421, [(66, -16), (92, -18), (100, -26), (102, -36), (82, -42), (66, -42), (60, -35), (59, -26)]),
            ],
            ALLOY,
            s=s,
        )
        k.slot(s * 82, -28.5, -493, 56, 30, 34)
        k.form(
            "Outrigger drive",
            [
                (-101, -1, 20, -16, 32, -38, 32, -58, 20),
                (-75, -5, 20, -20, 32, -46, 32, -69, 20),
                (-46, -14, 14, -24, 19, -42, 19, -58, 14),
                (-18, -18, 14, -26, 19, -40, 19, -54, 14),
            ],
            ALLOY,
            s,
            [160, 159, 158, 156],
        )
        k.slot(s * 165, -27, -125, 34, 33, 30)
        # The arrowhead wing has a shoulder, an aft notch and a sloping outer edge.
        k.flank(
            "Inboard wing",
            [
                (0, [(24, 33), (50, 34), (70, 32), (76, 28), (76, 0), (70, -6), (50, -20), (24, -38)]),
                (90, [(24, 49), (62, 46), (92, 36), (112, 27), (112, -9), (92, -14), (62, -28), (24, -46)]),
            ],
            s=s,
        )
        k.flank(
            "Outer arm",
            [
                (-33, [(140, -4), (154, -2), (168, -3), (168, -14), (154, -16), (140, -14)]),
                (0, [(139, 6), (154, 3), (168, -1), (168, -14), (154, -18), (139, -14)]),
                (92, [(108, 27), (140, 12), (168, 0), (168, -12), (140, -16), (108, -12)]),
            ],
            s=s,
        )
        k.flank(
            "Main wing",
            [
                (90, [(24, 50), (70, 45), (112, 27), (168, 0), (168, -10), (112, -11), (70, -26), (24, -44)]),
                (130, [(24, 57), (68, 53), (112, 29), (168, 0), (168, -10), (108, -10), (68, -30), (24, -48)]),
                (205, [(24, 70), (70, 57), (112, 30), (168, 0), (168, -10), (104, -10), (68, -34), (24, -50)]),
                (250, [(24, 70), (70, 57), (112, 30), (168, -1), (168, -10), (102, -10), (66, -24), (24, -49)]),
                (271, [(24, 68), (69, 55), (111, 27), (167, -4), (166, -10), (100, -10), (65, -12), (24, -17)]),
                (330, [(24, 58), (62, 45), (94, 23), (126, -4), (125, -10), (94, -10), (62, -10), (24, -14)]),
                (437, [(24, 24), (42, 19), (58, 9), (74, -5), (73, -10), (58, -10), (42, -10), (24, -12)]),
                (483, [(29, -7), (30, -7), (31, -8), (32, -9), (32, -10), (31, -10), (30, -10), (29, -10)]),
            ],
            s=s,
            bands=(2,),
        )
        k.flank(
            "Outrigger pod",
            [
                (-28, [(150, -4), (168, -4), (194, -19), (186, -32), (172, -46), (150, -46), (143, -32), (143, -18)]),
                (32, [(142, -3), (168, -3), (206, -20), (192, -45), (172, -68), (138, -68), (132, -45), (132, -20)]),
                (71, [(140, -1), (168, -1), (214, -21), (196, -44), (173, -69), (138, -69), (131, -44), (131, -20)]),
                (195, [(148, -4), (166, -5), (187, -20), (180, -34), (170, -48), (148, -48), (143, -34), (143, -20)]),
                (254, [(150, -9), (164, -9), (174, -20), (172, -30), (168, -40), (150, -40), (146, -30), (146, -20)]),
            ],
            s=s,
        )
        k.bay(29, -26, 285, 18, 72, s)
    k.bridge(0, 73, 288, 15)


def ibis(k):
    k.form(
        "Drive hull",
        [
            (-270, 46, 14, 41, 26, 25, 45, 18, 54, 4, 61, -10, 61, -18, 54, -25, 43),
            (-140, 46, 16, 39, 43, 21, 61, 15, 70, 2, 73, -14, 73, -28, 65, -37, 56),
            (-112, 46, 16, 38, 46, 20, 64, 14, 74, 2, 78, -15, 78, -30, 70, -39, 60),
        ],
        bands=(1, 3),
    )
    k.form(
        "Pressure hull",
        [
            (-116, 46, 16, 38, 46, 19, 66, 14, 94, 7, 106, 1, 97, -10, 97, -18, 106, -33, 94, -39, 66),
            (-49, 46, 17, 38, 49, 19, 70, 14, 99, 7, 112, 1, 100, -10, 100, -18, 112, -33, 99, -39, 70),
            (117, 46, 14, 38, 40, 16, 57, 12, 81, 7, 92, 1, 83, -10, 83, -18, 92, -33, 81, -39, 57),
            (243, 34, 14, 28, 30, 11, 42, 7, 56, 3, 59, -3, 61, -10, 64, -18, 67, -31, 58, -33, 56),
        ],
        bands=(1, 3),
    )
    k.form(
        "Command prow",
        [
            (243, 34, 14, 28, 30, 11, 42, 7, 56, 1, 63, -18, 67, -31, 58, -33, 56),
            (278, 26, 15, 20, 30, 7, 38, 1, 45, -8, 49, -18, 50, -31, 43, -33, 41),
            (320, 11, 11, 8, 20, 2, 24, -5, 28, -13, 31, -21, 32, -31, 27, -33, 25),
            (335, -3, 8, -6, 14, -10, 18, -14, 21, -18, 23, -22, 24, -31, 20, -33, 18),
            (358, -26, 4, -26.7, 5, -27.3, 6, -28, 7, -29, 7, -30, 7, -32, 6, -33, 5),
        ],
        bands=(1, 3),
    )
    k.form(
        "Dorsal ridge",
        [
            (-172, 47, 6, 44, 8, 38, 9),
            (-166, 51, 6, 46, 9, 38, 10),
            (-24, 56, 8, 50, 11, 38, 13),
            (-12, 66, 7, 54, 11, 38, 13),
            (84, 57, 5, 50, 9, 38, 11),
            (98, 47, 6, 44, 8, 38, 9),
        ],
        BLUE,
    )
    k.form(
        "Chin fairing",
        [
            (116, -34, 24, -40, 20),
            (138, -34, 24, -50, 13),
            (151, -34, 24, -50, 12),
            (243, -30, 24, -33, 19),
        ],
        ALLOY,
    )
    k.form(
        "Sensor chin",
        [
            (277, -28, 18, -34, 16),
            (283, -28, 18, -41, 11),
            (308, -28, 16, -45, 10),
            (313, -28, 15, -34, 12),
        ],
        "Copper",
    )
    k.form(
        "Bow sensor",
        [(330, -26, 9, -33, 8), (334, -26, 9, -40, 6), (344, -26, 8, -40, 5), (349, -26, 7, -33, 6)],
        "Brass",
    )
    k.web("Tail pylon", [(-271, 44), (-207, 44), (-217, 61), (-268, 63)], 8, HULL)
    k.form(
        "Tail wing",
        [
            (-280, 73, 23, 71, 25, 65, 28, 61, 9),
            (-272, 72, 22, 70, 27, 63, 27, 60, 9),
            (-207, 58, 4, 57.5, 5, 57, 5, 56, 4),
        ],
        BLUE,
    )
    for s in (-1, 1):
        k.form(
            "Tail tips",
            [(-296, 73, 1, 71, 2, 66, 2, 65, 1), (-279, 73, 7, 71, 8, 64, 8, 62, 7)],
            BLUE,
            s,
            [24.5, 18],
        )
        k.form(
            "Drive nacelle",
            [(-146, 14, 10, 9, 15, -18, 15, -29, 10), (-112, 13, 16, 9, 22, -18, 22, -33, 16)],
            HULL,
            s,
            [78, 82],
        )
        k.bell(s * 80, -5, -154, 11, 14)
        k.flank(
            "Stern booms",
            [
                (-356, [(22, 42), (35, 42), (45, 30), (51, 20), (50, 18), (36, 18), (28, 22), (20, 34)]),
                (-268, [(26, 41), (40, 41), (50, 30), (59, 18), (57, 10), (40, 9), (31, 18), (24, 32)]),
            ],
            s=s,
        )
        k.slot(s * 17.5, -5, -286, 24, 32, 20)
        k.flank(
            "Cargo keels",
            [
                (-116, [(24, -34), (67, -34), (65, -39), (45, -39), (25, -39)]),
                (-94, [(16, -34), (68, -34), (54, -53), (34, -57), (16, -60)]),
                (-49, [(15, -34), (70, -34), (57, -57), (36, -62), (14, -67)]),
                (100, [(22, -34), (57, -34), (47, -71), (30, -75), (12.5, -81)]),
                (105, [(22, -34), (57, -34), (47, -68), (30, -70), (14, -72)]),
                (117, [(22, -34), (57, -34), (56, -39), (40, -39), (23, -39)]),
            ],
            ALLOY,
            s=s,
        )
        k.group = "Freight clamps"
        for z in (-80, -30, 20, 70):
            k.beam("Brass", (s * 72, -34, z), (s * 96, -28, z), 9, 5)
            k.box("Copper", (s * 97, -5, z), (6, 9, 17), 0.6)
        k.group = "Ident lights"
        for z in range(-90, 105, 24):
            k.box("Signal", (s * 40, 41.5, z), (2, 2, 7))
    k.bridge(0, 19, 293, 14)


def minelayer(k):
    k.form(
        "Magazine",
        [
            (z, 18, 12, 14, 24, 9, 30, -3, 51, -12, 57, -15, 56, -17, 30)
            for z in (-72, 120)
        ],
        bands=(-1, 2),
    )
    k.form(
        "Engine block",
        [
            (-183, 15, 27, 5, 44, -5, 52, -8, 20),
            (-148, 15, 28, 3, 47, -10, 59.5, -13, 22),
            (-97, 16.5, 28, -5, 59, -17, 69, -20, 26),
            (-72, 18, 12, -7, 62, -21, 71, -24, 28),
        ],
        bands=(0,),
    )
    k.form(
        "Command deck",
        [
            (131, 18, 12, 14, 24, 9, 30, -12, 56, -21, 63, -24, 17),
            (150, 16, 12, 12, 24, 7, 29, -12, 55, -21, 61.5, -24, 17),
            (183, 10, 14, 7, 23, 2, 27, -13, 42, -20, 48, -24, 17),
            (205, 6, 17, 3, 21, -3, 23, -13, 28, -20, 31, -24, 18),
            (222, -20, 14, -20.5, 15, -21, 16, -22, 17, -23, 18, -24, 17),
        ],
        bands=(-1, 1),
    )
    k.form(
        "Bow bulkhead", [(z, 18, 12, 9, 30, -10, 30, -24, 28) for z in (118, 133)], ALLOY
    )
    k.form(
        "Launch ridge",
        [
            (-52, 19, 5, 17.5, 6, 16, 6),
            (-42, 23, 7, 20, 10, 16, 12),
            (25, 33, 3, 24, 8, 16, 12),
            (34, 32, 3, 24, 8, 16, 12),
            (43, 24, 6, 20, 9, 16, 12),
            (46, 33, 3, 24, 8, 16, 12),
            (75, 27, 5, 22, 9, 16, 12),
            (91, 19, 5, 17.5, 6, 16, 6),
        ],
        BLUE,
    )
    for i in range(4):
        z = -96 + i * 9.2
        k.web("Cooling blades", [(z, 27), (z + 2, 27), (z + 8, 17), (z + 3, 17)], 0.9, WHITE)
        k.box("Drive", (0, 18, z + 6), (3, 1.6, 2))
    # Four mine cradles, each with an open transverse tunnel.
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for z in (-48, 0, 48, 96):
        k.clad(
            "Mine cradles",
            [
                [(x * w, y, z + t * d) for x, t in corners]
                for y, w, d in ((-14, 29, 21.5), (-24, 18, 17), (-30, 16, 14.5))
            ],
            belly=HULL,
            ends=False,
        )
        for t in (-1, 1):
            k.pier(
                "Cradle posts",
                [(-29, 16, 7.2, 14.5), (-43, 12.4, 6, 10), (-45.5, 12, 6, 9.7)],
                HULL,
                z,
                t,
            )
            k.beam(BLUE, (-15, -37, z + t * 10.2), (15, -37, z + t * 10.2), 2, 2)
        k.group = "Cradle feet"
        k.loft(
            HULL,
            [
                [(x * w, y, z + t * d) for x, t in corners]
                for y, w, d in ((-42, 12.5, 9), (-45, 12, 9.5), (-51, 18, 14.5))
            ],
        )
        for s in (-1, 1):
            k.box("Signal", (s * 14.2, -30.5, z), (0.8, 1.2, 10))
    k.web("Stern truss", [(-173, -9), (-90, -20), (-81.5, -22), (-84, -28), (-175, -18)], 14, HULL)
    k.pier("Stern truss", [(-40, 13, -190, -88), (-45.5, 12, -193, -88)], HULL)
    # Raked posts leave four open bays, each wider at the top.
    for foot, aft, fore, head, back, front in (
        (-39, -191, -176.5, -17, -178, -170.5),
        (-40, -168.5, -154, -20, -156, -149),
        (-40, -146, -131.5, -22, -134, -127),
        (-41, -123.5, -109, -24, -111, -104.4),
        (-41, -100.7, -88, -26, -89, -83),
    ):
        k.pier("Stern truss", [(foot - 1, 13, aft, fore), (head, 17, back, front)])
    k.web("Stern foot", [(-196, -45), (-88, -45), (-84, -51), (-204.5, -51)], 13, HULL)
    k.web("Bow truss", [(121, -22), (213, -22), (218, -30), (123, -30)], 9, HULL)
    k.web("Bow truss", [(121, -22), (175, -22), (178, -30), (123, -30)], 16, HULL)
    k.web("Bow truss", [(128, -41.5), (230, -41.5), (234, -46), (129, -46)], 6)
    k.web("Bow truss", [(128, -41.5), (185, -41.5), (185, -46), (129, -46)], 11)
    for aft, fore, back, front, wide in (
        (128, 143.5, 125, 132, 1),
        (153, 175, 147, 164, 0.86),
        (185, 208.6, 179, 197, 0.68),
        (218, 230, 212, 217, 0.5),
    ):
        k.pier("Bow truss", [(-42, 12.5 * wide, aft, fore), (-29, 15.5 * wide, back, front)])
    k.group = "Bow foot"
    k.loft(
        HULL,
        [
            [(-w, y, aft), (w, y, aft), (u, y, 200), (v, y, fore), (-v, y, fore), (-u, y, 200)]
            for y, aft, fore, w, u, v in ((-45, 130, 234, 12, 9, 6), (-51, 123, 246, 17.5, 12, 5))
        ],
    )
    for s in (-1, 1):
        k.flank(
            "Drive prongs",
            [
                (-238.5, [(12, 15.2), (28, 15), (38, 12), (37, 9), (27, 9), (10, 12)]),
                (-198, [(14, 15.2), (28, 15), (46, 3), (50, -3), (35, -3), (13, 9)]),
            ],
            s=s,
        )
        k.form(
            "Drive roots", [(-199, 11, 7, 4, 11, 0, 8), (-182, 10, 7, 4, 11, -2, 8)], ALLOY, s, 33
        )
        k.slot(s * 24, 12, -243, 21, 5, 9)
        k.span(
            "Ventral fins",
            [
                (9, -181, -134, -51, -48.5),
                (14, -183, -136, -51.5, -49.2),
                (76.5, -222, -204, -60.5, -59.8),
            ],
            BLUE,
            s,
        )
        k.group = "Magazine hatches"
        for z in (-48, 0, 48, 96):
            for j in range(3 if k.fine else 1):
                x, y = 34 + j * 6, 7.6 - j * 3.4
                k.beam(WHITE, (s * x, y, z - 15), (s * x, y, z + 15), 2.2, 1.2)
            k.box("Signal", (s * 56, -12, z), (1.4, 2, 12))
    k.bridge(0, 5, 184, 11)


SHAPES = {
    "galspan_carrier": (carrier, 44),
    "galspan_cruiser": (cruiser, 37),
    "galspan_destroyer": (destroyer, 31),
    "ibis": (ibis, 16),
    "galspan_miner": (minelayer, 10),
}


def build(key, parts, fine):
    shape, pitch = SHAPES[key]
    k = Slip(fine, pitch)
    shape(k)
    k.fittings(parts)
    return k.fit(probe.triangles(parts))


def dress(paints):
    """Corporate livery: cool white enamel, blue-grey alloy and a clear cyan band."""
    from tools.studio.capital import dress_armour, lamp

    dress_armour(
        paints,
        2103,
        bora=False,
        tint={
            "Ceramic": (0.86, 0.94, 1.03),
            "Titanium": (0.68, 0.79, 0.92),
            "Lagoon": (0.72, 0.9, 0.97),
        },
    )
    lamp(paints["Drive"], "58dcff", 5)
    lamp(paints["Signal"], "bfeeff", 3.5)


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
    command = [scrub.blender_path(), "-b", "--factory-startup", "--disable-autoexec"]
    command += ["--python-exit-code", "1", "--python", __file__, "--", key, mode]
    subprocess.run(command, check=True)
    if mode == "compare":
        return
    scrub.clean(folder(key) / "source.blend")
    if mode == "build":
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
        draw.text((x, y), value, font=ImageFont.truetype("arial.ttf", size), fill=color)

    label(32, 33, "DECODED RETAIL .OCF", 49, "#edc68f")
    label(width + 32, 33, "4K REMASTER", 49, "#91d7ee")
    with probe.retail() as entries:
        for i, key in enumerate(FLEET):
            y = 132 + i * (height + 96)
            ref = probe.triangles(reference(entries, key))
            scores = probe.scores(ref, probe.glb_triangles(folder(key) / "near.glb"))
            draw.rectangle((0, y, width * 2, y + 95), fill="#192738")
            label(32, y + 22, key.replace("_", " ").upper(), 41)
            for j, (view, score) in enumerate(scores.items()):
                label(760 + j * 450, y + 27, f"{view.upper()}   {score:.4f}", 35)
            mean = np.mean(list(scores.values()))
            label(2600, y + 27, f"MEAN   {mean:.4f}", 35, "#92ecc2")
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
            if mode == "build":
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
