"""Original lofts for the Star Patrol capital ship, Valiant, Armon Patroli,
Bora Leviathan and the three shuttles.

python -m tools.studio.ocf_patrol_shuttles [ship ...]            rebuild studies
python -m tools.studio.ocf_patrol_shuttles --draft [ship ...]    skip the 4K plates
python -m tools.studio.ocf_patrol_shuttles --compare [ship ...]  private inspection sheet

Hull stations below are hand-set design offsets in probe space (x abeam, y up,
z forward). A build reads only the overall limits and the envelopes of the small
attached guns from the retail assembly. Its surfaces and textures stay local.
"""

from math import cos, sin, tau
from pathlib import Path
from random import Random
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import ocf_bora_fleet as mounts  # noqa: E402
from tools.studio import ocf_probe as probe  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

# Study: (description, geometry source, cladding pitch in metres).
FLEET = {
    "star_patrol_capital": ("GENCAP.DES", "THREGATON.OCF", 25),
    "valiant_fighter": ("VALIANT.DES", "VALIANT.OCF", 14),
    "armon_patroli": ("EDDIE.DES", "EDDIE.OCF", 9),
    "bora_leviathan": ("TANK.DES", "TANK.PAK", 0.82),
    "shuttle_medium": ("GENSHUTF.DES", "SHUTTLE.PAK", 0.72),
    "baronial_shuttle": ("BARSHUT.DES", "BARSHUT.PAK", 0.72),
    "shuttle_small": ("EPOD.DES", "EPOD.PAK", 0.42),
}
PRIVATE = ROOT / ".local/starbase-review"
SHEET = PRIVATE / "wave21e_patrol_shuttles_compare.png"

HULL, IRON, DARK, TRIM = "Ceramic", "Titanium", "Ink", "Pearl"
BLUE, RED, GOLD, RUST, COPPER = "Lagoon", "Vermilion", "Ochre", "Brass", "Copper"


def folder(key):
    return ROOT / "assets/studies" / key / "r01"


def reference(entries, key, textured=False):
    """Read-only measurement frame for one vessel."""
    des, source, _ = FLEET[key]
    main = dict(probe.config(entries[des])["MAIN"])
    field = "OCF_FILE" if source.endswith(".OCF") else "EXTERIOR_PAK"
    if main[field][0].upper() != source:
        raise ValueError(f"{des} references {main[field][0]}, expected {source}")
    if source.endswith(".PAK"):
        entry = entries[source]
        meshes, _, maps = probe.model(entry, dict(probe.pixels(entry, None)) if textured else {})
        return {source: dict(key=source, meshes=meshes, textures=maps, origin=np.zeros(3), matrix=np.eye(3))}
    if key == "armon_patroli":
        # PART_12 to PART_14 attach to engine sockets 3 to 5, which only the
        # supplemental TRENGN revision of the engine room defines.
        entries = {**entries, "TRENG.PAK": entries["TRENGN.PAK"]}
    parts = mounts.assembly(entries, source, textured)
    if key == "armon_patroli":
        # The assembly origin is in the bow. Centre the vessel along Z.
        z = probe.triangles(parts)[:, :, 2]
        shift = np.array([0, 0, (z.min() + z.max()) / 2])
        for part in parts.values():
            part["origin"] = part["origin"] - shift
            part["sockets"] = part["sockets"] - shift
    return parts


class Slip(Kit):
    def __init__(self, fine, pitch, blend):
        super().__init__(fine)
        self.pitch = pitch
        self.blend = blend
        self.rng = Random(0)

    # ---- hull forms -------------------------------------------------------

    def spine(self, name, paint, rows, cx=0, skins=None, **options):
        """Symmetric hull. Rows give z and a half outline from deck to keel.

        A third coordinate rakes a corner along z. Skins paint edges by index,
        with "deck" and "keel" for the two faces that cross the centreline.
        """
        rings = []
        for z, half in rows:
            points = [(p[0], p[1], z + (p[2] if len(p) > 2 else 0)) for p in half]
            port = [(-x, y, w) for x, y, w in points[::-1] if x > 0]
            rings.append([(x + cx, y, w) for x, y, w in points + port])
        n, m = len(rows[0][1]), len(rings[0])
        lookup = {}
        for edge, finish in (skins or {}).items():
            if edge == "deck":
                lookup[m - 1] = finish
            elif edge == "keel":
                lookup[n - 1] = finish
            else:
                lookup[edge] = lookup[m - 2 - edge] = finish
        self.form(name, paint, rings, lookup, **options)

    def pair(self, name, paint, rows, cx=0, skins=None, sides=(-1, 1), **options):
        """Closed outlines to starboard, repeated to port."""
        for s in sides:
            rings = [
                [(cx + s * p[0], p[1], z + (p[2] if len(p) > 2 else 0)) for p in outline]
                for z, outline in rows
            ]
            self.form(f"{name} {'PS'[s > 0]}", paint, rings, skins or {}, **options)

    def form(self, name, paint, rings, skins, clad=True, ends=True, pitch=1):
        self.group = name
        rings = sorted((np.array(r, float) for r in rings), key=lambda r: r[:, 2].mean())
        if not (self.fine and clad):
            self.loft(paint, [list(map(tuple, r)) for r in rings])
            for edge, finish in skins.items():
                self.strip(finish, rings, edge)
            return
        # Subdivide the dark structure so twisted bays cannot cut the plates.
        backing = [rings[0]]
        for a, b in zip(rings, rings[1:]):
            twisted = np.ptp(np.linalg.norm(b - a, axis=1)) > 0.05 * self.pitch
            for t in np.linspace(0, 1, 7 if twisted else 2)[1:]:
                backing.append(a + (b - a) * t)
        self.loft(DARK, [list(map(tuple, r)) for r in backing])
        for r in rings:
            area = r[:, 0] @ np.roll(r[:, 1], -1) - r[:, 1] @ np.roll(r[:, 0], -1)
            if abs(area) > 1e-9:
                turn = np.sign(area)
        self.rng.seed(name[:-2] if name[-2:] in (" P", " S") else name)
        for a, b in zip(rings, rings[1:]):
            for i in range(len(a)):
                j = (i + 1) % len(a)
                quad = np.array([a[i], a[j], b[i], b[j]])
                self.clad(quad, turn, skins.get(i, paint), self.pitch * pitch)
        if ends:
            for ring, way in ((rings[0], -1), (rings[-1], 1)):
                if min(np.ptp(ring[:, 0]), np.ptp(ring[:, 1])) < 0.25 * self.pitch:
                    continue
                middle = ring.mean(0)
                plate = middle + (ring - middle) * 0.93
                step = np.array([0, 0, way * self.pitch * 0.03])
                self.loft(paint, [list(map(tuple, plate - step)), list(map(tuple, plate + step))])

    def strip(self, finish, rings, edge):
        """A continuous painted band for the distant level."""
        rows = []
        for r in rings:
            a, b = r[edge], r[(edge + 1) % len(r)]
            e = b - a
            out = np.array([e[1], -e[0], 0])
            area = r[:, 0] @ np.roll(r[:, 1], -1) - r[:, 1] @ np.roll(r[:, 0], -1)
            out *= np.sign(area or 1) * self.pitch * 0.025 / max(np.linalg.norm(out), 1e-9)
            rows.append([tuple(p) for p in (a - out, b - out, b + out, a + out)])
        self.loft(finish, rows)

    def clad(self, quad, turn, base, pitch):
        """Staggered raised plates with folded edges, hatches, conduits and louvres."""
        a, b, c, d = quad
        width = (np.linalg.norm(b - a) + np.linalg.norm(d - c)) / 2
        length = (np.linalg.norm(c - a) + np.linalg.norm(d - b)) / 2
        if width < 0.05 * pitch or length < 0.05 * pitch:
            return
        rng = self.rng
        columns = max(1, round(width / pitch))
        rows = max(1, round(length / (1.7 * pitch)))

        def patch(u, v, U, V):
            return np.array(
                [
                    (a * (1 - x) + b * x) * (1 - y) + (c * (1 - x) + d * x) * y
                    for x, y in ((u, v), (U, v), (U, V), (u, V))
                ]
            )

        for i in range(columns):
            stagger = [(j + rng.uniform(-0.3, 0.3)) / rows for j in range(1, rows)]
            for low, high in zip([0, *stagger], [*stagger, 1]):
                gu = min(0.012 * pitch / width, 0.04 / columns)
                gv = min(0.012 * pitch / length, 0.04 * (high - low))
                u, U = i / columns + gu, (i + 1) / columns - gu
                v, V = low + gv, high - gv
                face = patch(u, v, U, V)
                normal = np.cross(face[2] - face[0], face[3] - face[1])
                size = np.linalg.norm(normal)
                if size < 1e-9 * pitch**2:
                    continue
                normal *= turn / size
                w, h = width / columns, length * (high - low)
                lift = normal * min(0.026 * pitch, 0.1 * w, 0.1 * h) * rng.uniform(0.7, 1.2)
                roll = rng.random()
                paint = base
                for finish, share in self.blend.get(base, ()):
                    roll -= share
                    if roll < 0:
                        paint = finish
                        break

                def plate(finish, x, y, X, Y, lo, hi, taper=0.0):
                    outer = [u + (U - u) * x, v + (V - v) * y, u + (U - u) * X, v + (V - v) * Y]
                    tx, ty = taper * (outer[2] - outer[0]), taper * (outer[3] - outer[1])
                    inner = [outer[0] + tx, outer[1] + ty, outer[2] - tx, outer[3] - ty]
                    self.loft(
                        finish,
                        [
                            list(map(tuple, patch(*outer) + lift * lo)),
                            list(map(tuple, patch(*inner) + lift * hi)),
                        ],
                    )

                plate(paint, 0, 0, 1, 1, -0.5, 1, min(0.02, 0.012 * pitch / min(w, h)))
                if min(w, h) < 0.42 * pitch:
                    continue
                kind = rng.random()
                if kind < 0.11:
                    plate(DARK, 0.16, 0.2, 0.84, 0.8, 0.8, 1.15)
                    for n in range(6):
                        y = 0.23 + n * 0.093
                        plate(IRON, 0.19, y, 0.81, y + 0.045, 1.0, 1.7)
                elif kind < 0.27:
                    plate(DARK, 0.12, 0.13, 0.7, 0.66, 0.8, 1.12)
                    plate(paint, 0.15, 0.16, 0.67, 0.63, 0.9, 1.6, 0.03)
                    plate(DARK, 0.79, 0.15, 0.85, 0.6, 0.8, 1.15)
                elif kind < 0.37:
                    for x in (0.18, 0.3, 0.42):
                        plate(IRON, x, 0.05, x + 0.055, 0.95, 0.8, 1.9)
                    plate(DARK, 0.14, 0.44, 0.52, 0.52, 0.8, 2.2)
                elif kind < 0.45:
                    plate(DARK, 0.6, 0.1, 0.92, 0.3, 0.8, 1.2)
                    for n in range(3):
                        x = 0.64 + n * 0.09
                        plate("Signal" if n == 1 else TRIM, x, 0.16, x + 0.05, 0.24, 1.0, 1.5)
                elif kind < 0.58:
                    for x, y in ((0.06, 0.05), (0.87, 0.05), (0.06, 0.88), (0.87, 0.88)):
                        plate(IRON, x, y, x + 0.07, y + 0.07, 0.8, 1.6)
                elif kind < 0.66:
                    plate(IRON, 0.1, 0.55, 0.9, 0.9, 0.8, 1.5, 0.03)
                    plate(DARK, 0.2, 0.67, 0.8, 0.71, 1.2, 1.7)
                    plate(DARK, 0.2, 0.77, 0.8, 0.81, 1.2, 1.7)

    def solid(self, name, paint, *rings):
        """Loft between arbitrary spatial outlines, such as a mast or a raked slab."""
        self.group = name
        self.loft(paint, [[tuple(map(float, p)) for p in ring] for ring in rings])

    def bar(self, name, paint, low, high, bevel=0):
        """An axis-aligned block between two corners."""
        self.group = name
        low, high = np.array(low, float), np.array(high, float)
        self.box(paint, (low + high) / 2, high - low, bevel)

    def fin(self, name, paint, root, tip, thickness, cx=0, sides=(-1, 1), edge=None):
        """Tapered blade. Root and tip are (leading, trailing) corner pairs."""
        for s in sides:
            r, t = ([np.array((s * x + cx, y, z)) for x, y, z in pair] for pair in (root, tip))
            normal = np.cross(t[0] - r[0], r[1] - r[0])
            normal /= np.linalg.norm(normal)

            def section(f, grow=1.0, lead=0.0, trail=1.0):
                p, q = r[0] + (t[0] - r[0]) * f, r[1] + (t[1] - r[1]) * f
                p, q = p + (q - p) * lead, p + (q - p) * trail
                h = normal * thickness * grow * (1 - 0.65 * f) / 2
                a, b = p + (q - p) * 0.22, p + (q - p) * 0.8
                return [tuple(v) for v in (p, a + h, b + h, q, b - h, a - h)]

            self.group = f"{name} {'PS'[s > 0]}"
            self.loft(paint, [section(f) for f in (0, 0.5, 1)])
            if edge:
                self.loft(edge, [section(f, 1.2, 0.76, 1.004) for f in (0.02, 0.98)])
            if self.fine:
                for f in (0.12, 0.34, 0.56, 0.78):
                    self.loft(DARK, [section(f, 1.16, 0.05, 0.72), section(f + 0.012, 1.16, 0.05, 0.72)])
                    self.loft(IRON, [section(f + 0.05, 1.14, 0.3, 0.6), section(f + 0.15, 1.14, 0.3, 0.6)])

    # ---- equipment --------------------------------------------------------

    def nozzle(self, name, x, y, z, r, length, lip=1.0, throat=0.62, squash=1.0, count=24, cowl=IRON):
        """Bell opening aft at z, with a lit throat, cooling hoops and tie rods."""
        self.group = name
        self.lathe(
            cowl,
            (x, y, z),
            "z",
            [(0, r * lip), (length * 0.55, r * 0.94), (length, r * throat), (length, r * 0.4),
             (length * 0.5, r * 0.6), (0, r * lip * 0.86)],
            count, squash=squash,
        )  # fmt: skip
        self.drum("Drive", (x, y, z + length * 0.42), r * 0.72, length * 0.08, count=count, squash=squash)
        if self.fine:
            for f in np.linspace(0.06, 0.5, 5):
                self.ring(DARK, (x, y, z + length * f), r * lip * (1.045 - 0.05 * f), r * 0.8, length * 0.035,
                          count=count, squash=squash)  # fmt: skip
            self.ring(TRIM, (x, y, z + length * 0.02), r * lip * 1.03, r * lip * 0.84, length * 0.035,
                      count=count, squash=squash)  # fmt: skip
            for i in range(8):
                a = tau * i / 8
                self.beam(DARK, (x + 0.2 * r * cos(a), y + 0.2 * r * sin(a) * squash, z + 0.36 * length),
                          (x + 0.8 * r * cos(a), y + 0.8 * r * sin(a) * squash, z + 0.28 * length),
                          0.05 * r, 0.05 * r)  # fmt: skip

    def barrel(self, name, x, y, z0, z1, r, collars=(), sides=(-1, 1)):
        self.group = name
        for s in sides:
            at = (s * x, y, z0)
            n = z1 - z0
            self.lathe(IRON, at, "z", [(0, r), (0.48 * n, r), (0.5 * n, 0.88 * r), (0.86 * n, 0.86 * r),
                                       (0.87 * n, r), (n, r)], 18, loop=False)  # fmt: skip
            self.drum(DARK, (s * x, y, z1), r * 0.66, r * 0.08, count=18)
            for f in collars:
                self.ring(DARK, (s * x, y, z0 + f * n), r * 1.05, r * 0.5, r * 0.5, count=18)
            if self.fine:
                for i in range(6):
                    a = tau * i / 6
                    dx, dy = r * 0.93 * cos(a), r * 0.93 * sin(a)
                    self.beam(DARK, (s * x + dx, y + dy, z0 + 0.52 * n), (s * x + dx, y + dy, z0 + 0.84 * n),
                              r * 0.16, r * 0.16)  # fmt: skip

    def windows(self, name, a, b, c, rows, columns, normal, share=0.6, paint="Signal"):
        """Lit ports scattered over a parallelogram from corner a towards b and c."""
        if not self.fine:
            return
        self.group = name
        rng = Random(name)
        a, u, v = np.array(a, float), np.array(b, float) - a, np.array(c, float) - a
        out = np.array(normal, float) * self.pitch * 0.02
        for j in range(rows):
            for i in range(columns):
                if rng.random() > share:
                    continue
                w = rng.uniform(0.35, 0.92)
                corners = [
                    a + u * (i + x) / columns + v * (j + y) / rows
                    for x, y in ((0.04, 0.3), (w, 0.3), (w, 0.62), (0.04, 0.62))
                ]
                self.loft(paint if rng.random() < 0.8 else TRIM,
                          [[tuple(p - out) for p in corners], [tuple(p + out) for p in corners]])  # fmt: skip

    def slats(self, name, paint, low, high, count, axis, gap=0.5):
        """Evenly spaced blocks filling a box along one axis."""
        self.group = name
        low, high = np.array(low, float), np.array(high, float)
        count = count if self.fine else max(1, count // 3)
        k = "xyz".index(axis)
        step = (high[k] - low[k]) / count
        for i in range(count):
            a, b = low.copy(), high.copy()
            a[k] = low[k] + step * (i + gap / 2)
            b[k] = low[k] + step * (i + 1 - gap / 2)
            self.box(paint, (a + b) / 2, b - a)

    def beacon(self, x, y, z, r):
        """Running light under a small clear dome, kept at both distances."""
        self.group = "Running lights"
        self.drum(TRIM, (x, y, z), r, r * 0.5, "y", count=12)
        self.drum("Signal", (x, y + r * 0.3, z), r * 0.45, r * 0.5, "y", count=8)
        self.drum("Glass", (x, y + r * 0.7, z), r * 0.6, r * 0.35, "y", count=10)

    def emplace(self, parts):
        """Retain the type-zero beam castings and type-eight bay hardware."""
        shells = [(part, probe.triangles({0: part})) for part in parts.values()]
        for part, tris in shells:
            if part["key"] not in ("BFBEAM", "TRAROWS") or mounts.live(part) or not len(tris):
                continue
            low, high = tris.min((0, 1)), tris.max((0, 1))
            size = high - low
            if size.min() < 0.05:
                continue
            mid = (low + high) / 2
            up, along = int(size.argmin()), int(size.argmax())
            if up == along:
                continue
            across = 3 - up - along
            axes = "xyz"
            # The mount rises away from the nearest armour along its short axis.
            # The muzzle is the lighter end.
            hull = np.concatenate([t for other, t in shells if other is not part])
            rise = 1 if surface(hull, mid, up) <= mid[up] else -1
            aim = 1 if mid[along] >= tris[:, :, along].mean() else -1

            def spot(a, b, c):
                p = mid.copy()
                p[along] += aim * a * size[along]
                p[across] += b * size[across]
                p[up] += rise * c * size[up]
                return tuple(p)

            if part["key"] == "TRAROWS":
                self.group = "Bay hardware"
                r = min(size[along], size[across]) / 2
                self.drum(IRON, spot(0, 0, -0.2), r, size[up] * 0.6, axes[up], count=16)
                self.drum("Signal", spot(0, 0, 0.12), r * 0.6, size[up] * 0.3, axes[up], count=16)
                self.ring(DARK, spot(0, 0, 0.2), r * 0.9, r * 0.66, size[up] * 0.6, axes[up], count=16)
                continue
            self.group = "Fixed beam"
            r = size[across] * 0.5
            self.drum(DARK, spot(-0.24, 0, -0.36), r, size[up] * 0.28, axes[up], count=16)
            house = size.copy()
            house[along] *= 0.38
            house[across] *= 0.72
            house[up] *= 0.62
            self.box(IRON, spot(-0.24, 0, 0.05), house)
            for s in (-1, 1):
                self.drum(DARK, spot(0.2, s * 0.17, 0.02), size[across] * 0.075, size[along] * 0.6, axes[along], count=10)
            if self.fine:
                cap = house * 0.62
                cap[up] = size[up] * 0.16
                self.box(HULL, spot(-0.27, 0, 0.42), cap)
                for s in (-1, 1):
                    self.drum(IRON, spot(0.03, s * 0.17, 0.02), size[across] * 0.12, size[along] * 0.18, axes[along], count=10)
                    tab = house * [0.3, 0.3, 0.3]
                    self.box("Signal" if s > 0 else TRIM, spot(-0.3, s * 0.36, 0.05), tab)

    def fit(self, ref):
        """Set both levels to the measured limits, then turn into Blender axes."""
        points = np.vstack([b.points for b in self.bodies.values()])
        low, high = ref.min((0, 1)), ref.max((0, 1))
        scale = (high - low - 1e-4) / np.ptp(points, axis=0)
        shift = low + 5e-5 - points.min(0) * scale
        if abs(scale - 1).max() > 0.025:
            raise ValueError(f"Stations drift from the survey limits: {scale}")
        for body in self.bodies.values():
            v = np.asarray(body.points) * scale + shift
            body.points = (v[:, [0, 2, 1]] * [1, -1, 1]).tolist()
        return self


def surface(tris, point, axis):
    """Nearest crossing of a line through the point along one axis."""
    u, v = (i for i in range(3) if i != axis)
    a, b, c = (tris[:, i][:, [u, v]] for i in range(3))
    p = point[[u, v]]

    def cross(m, n):
        return m[:, 0] * n[:, 1] - m[:, 1] * n[:, 0]

    area = cross(b - a, c - a)
    with np.errstate(divide="ignore", invalid="ignore"):
        s, t = cross(p - a, c - a) / area, cross(b - a, p - a) / area
        hit = (s >= 0) & (t >= 0) & (s + t <= 1)
    if not hit.any():
        return point[axis]
    w = tris[hit][:, :, axis]
    level = w[:, 0] + s[hit] * (w[:, 1] - w[:, 0]) + t[hit] * (w[:, 2] - w[:, 0])
    return level[abs(level - point[axis]).argmin()]


def honeycomb(k, name, inside, x0, x1, y0, y1, z, pitch, width, out):
    """Hexagonal grille over a lit reactor face."""
    k.group = name
    rows = int((y1 - y0) / (pitch * 1.5)) + 3
    columns = int((x1 - x0) / (pitch * 3**0.5)) + 3
    for j in range(rows):
        for i in range(columns):
            cx = x0 + (i + (j % 2) / 2) * pitch * 3**0.5
            cy = y0 + j * pitch * 1.5
            for n in range(3):
                p, q = (
                    (cx + pitch * sin(tau * m / 6), cy + pitch * cos(tau * m / 6)) for m in (n, n + 1)
                )
                if inside(*p) and inside(*q):
                    k.beam(DARK, (*p, z), (*q, z), width, out)


def capital(k):
    """Star Patrol capital ship: a long spine, slab wings and a quad drive."""
    cx = 2.1
    k.spine(
        "Engineering hull",
        HULL,
        [
            (-622, [(18, 121), (33, 115), (46, 52), (63, 26), (68.6, 0), (63, -27), (41, -52), (34, -109), (19, -115)]),
            (-596, [(20, 126), (34, 120), (46, 52), (64, 26), (68.6, 0), (64, -27), (41, -52), (35, -111), (21, -118)]),
            (-553, [(20, 121), (33, 115), (46, 51), (64, 26), (68.6, 0), (64, -27), (40, -52), (34, -108), (20, -114)]),
            (-510, [(18, 111), (31, 106), (41, 51), (56, 25), (61.5, 0), (56, -27), (38, -52), (31, -98), (18, -104)]),
            (-374, [(14, 97), (27, 91), (34, 48), (46, 25), (50.5, 0), (46, -26), (31, -47), (26, -89), (14, -95)]),
            (-361, [(12, 75), (24, 70), (30, 38), (37, 18), (41, -4), (37, -25), (27, -43), (22, -74), (13, -80)]),
        ],
        cx,
        {3: BLUE, 4: BLUE},
    )  # fmt: skip
    k.spine(
        "Reactor coupling",
        HULL,
        [
            (z, [(12, t), (21, t - 5), (29, 35), (36, 17), (41, -4), (36, -25), (26, -42), (22, b + 5), (12, b)])
            for z, t, b in ((-364, 74, -80), (-326, 65, -75), (-296, 58, -68))
        ],
        cx,
        {2: COPPER, 3: COPPER, 4: COPPER, 5: COPPER},
        pitch=0.7,
    )  # fmt: skip
    k.group = "Coupling hoops"
    for z in (-350, -336, -322, -308):
        for s in (-1, 1):
            k.beam(DARK, (cx + s * 41, 24, z), (cx + s * 41, -34, z), 4, 4)
    k.spine(
        "Thrust block",
        IRON,
        [
            (z, [(17, 96), (30, 91), (36, 41), (49, 21), (55, 0), (49, -22), (33, -42), (30, -86), (17, -92)])
            for z in (-664, -620)
        ],
        cx,
        clad=False,
    )  # fmt: skip
    if k.fine:
        for i in range(9):
            z = -662 + i * 4.7
            k.spine(f"Radiator {i}", DARK if i % 2 else IRON,
                    [(w, [(18, 97.6), (31, 92.5), (37.5, 42), (50.5, 21.5), (56.6, 0), (50.5, -22.5), (34.5, -43),
                          (31.5, -87.5), (18, -93.7)]) for w in (z, z + 2)], cx, clad=False)  # fmt: skip
    for x, y in ((0, 52), (0, -48), (28, 1), (-28, 1)):
        k.nozzle("Main drives", cx + x, y, -667, 22, 9, throat=0.8)
        k.group = "Plume lenses"
        k.drum("Drive", (cx + x, y, -664.8), 17.5, 1.6, count=32)
    # Command chevrons on the engineering flanks.
    k.group = "Chevrons"
    for s in (-1, 1):
        for up in (-1, 1):
            k.solid("Chevrons", BLUE, *[
                [(cx + s * (x + d), y - 1, z) for x, y, z in
                 ((56.5, up * 28, -500), (55, up * 31, -470), (49.5, up * 49, -575), (47.5, up * 53, -607), (57, up * 38, -607))]
                for d in (-6, 3.2)])  # fmt: skip
        k.slats("Tail radiators", DARK, (cx + s * 34 - 7, 66, -448), (cx + s * 34 + 7, 82, -402), 7, "z")
        k.slats("Tail radiators", DARK, (cx + s * 31 - 7, -82, -448), (cx + s * 31 + 7, -66, -402), 7, "z")

    # Mid body: an armoured dorsal and ventral shell on a narrow machinery core.
    k.spine("Machinery core", IRON, [(z, [(37.3, 48), (37.3, -52)]) for z in (-298, -160, -50, 100)], cx, pitch=0.6)
    k.spine(
        "Aft dorsal shell",
        HULL,
        [(z, [(w - 1, t), (w, t - 1.5), (w, 46)]) for z, w, t in
         ((-299, 31, 77), (-245, 50.3, 110.5), (-195, 50.3, 94), (-172, 50.3, 107), (-164, 38, 111))],
        cx,
    )  # fmt: skip
    k.spine("Saddle", HULL, [(z, [(36, 111.4), (37.4, 110), (37.4, 46)]) for z in (-166, -46)], cx)
    k.spine(
        "Fore dorsal shell",
        HULL,
        [(z, [(w - 1, t), (w, t - 1.5), (w, 46)]) for z, w, t in
         ((-48, 38, 111), (-41, 50.3, 106), (22, 50.3, 112.6), (106, 50.3, 92))],
        cx,
    )  # fmt: skip
    k.spine(
        "Ventral shell",
        HULL,
        [(z, [(w, -50), (w, b + 5), (w - 12, b)]) for z, w, b in
         ((-299, 36, -79), (-245, 50.3, -107.6), (-195, 50.3, -91), (-172, 50.3, -105), (-160, 50.3, -111),
          (-50, 50.3, -111), (-41, 50.3, -107), (22, 50.3, -113.6), (106, 50.3, -88))],
        cx,
    )  # fmt: skip
    k.group = "Deck services"
    for z, count in ((-236, 5), (-205, 4), (-128, 4), (-92, 4), (-20, 4), (30, 4), (66, 3)):
        y = np.interp(z, [-245, -195, -172, -164, -46, -41, 22, 106], [110.5, 94, 107, 111, 111, 106, 112.6, 92])
        for s in (-1, 1):
            k.box(DARK, (cx + s * 17, y + 0.8, z), (22, 4, 24))
            k.box(IRON, (cx + s * 17, y + 2, z - 6), (17, 3.4, 5))
            if k.fine:
                for i in range(count):
                    k.box(TRIM if i % 3 == 2 else GOLD, (cx + s * (9 + 5 * i), y + 2.6, z + 6), (2.6, 2, 5))
    k.spine(
        "Fore hull",
        HULL,
        [
            (94, [(36, 82), (47.5, 78), (47.5, 67), (55.6, 30), (55.6, -38), (53, -61), (50, -70), (40, -72)]),
            (138, [(36, 85), (47.5, 82), (47.5, 67), (55.6, 28), (55.6, -39), (53, -62), (49, -74), (40, -77)]),
            (193, [(33, 108), (47.5, 102), (47.5, 68), (55.6, 28), (55.6, -39), (54, -62), (50, -80), (40, -86.5)]),
            (320, [(32, 114.3), (46, 107), (46, 68), (55.6, 28), (55.6, -39), (54, -62), (50, -104), (33, -109.5)]),
            (392, [(31, 113), (44, 105), (45, 68), (55.6, 28), (55.6, -39), (54, -62), (50, -103), (33, -109)]),
        ],
        cx,
        {4: BLUE},
    )  # fmt: skip
    k.pair(
        "Mooring jaws",
        HULL,
        [
            (390, [(40, 104), (44, 102), (46, 70), (55.6, 28), (55.6, -39), (54, -64), (42, -64)]),
            (404, [(41, 86), (43, 84), (48, 66), (55.6, 27), (55.6, -39), (54, -64), (42, -64)]),
            (432, [(45, 22), (47, 21), (51, 20), (55.6, 18), (55.6, -39), (54, -64), (42, -64)]),
            (452, [(44, 6), (47, 5.5), (51, 5), (55.6, 4), (55.6, -39), (54, -64), (42, -64)]),
            (481, [(43, -5), (47, -5.2), (51, -5.6), (55.4, -6), (55.4, -39), (54, -64), (42, -64)]),
            (489, [(42, -44), (46, -44.5), (50, -45), (54, -46), (54.4, -52), (54, -63), (42, -64)]),
        ],
        cx,
        {4: BLUE},
    )  # fmt: skip
    k.spine(
        "Chin",
        HULL,
        [
            (390, [(54, -62), (50, -102), (33, -109)]),
            (445, [(54, -62), (50, -99), (33, -106.5)]),
            (482, [(53, -62), (49, -79), (44, -84)]),
            (490, [(52.6, -62), (50, -66), (45, -70)]),
        ],
        cx,
    )  # fmt: skip
    k.bar("Docking throat", DARK, (cx - 42, -60, 386), (cx + 42, 88, 394))
    k.bar("Docking floor", DARK, (cx - 42, -63, 390), (cx + 42, -60.5, 486))
    for s in (-1, 1):
        k.group = "Boat bays"
        k.box(DARK, (cx + s * 51.5, -75, 363), (5, 20, 118))
        k.slats("Boat bay doors", IRON, (cx + s * 53 - 2.5, -82, 308), (cx + s * 53 + 2.5, -68, 418), 8, "z", 0.3)
        k.slats("Boat bay lamps", "Signal", (cx + s * 53 - 2, -67.5, 308), (cx + s * 53 + 2, -65.5, 418), 14, "z", 0.55)
        # Patrol crest: a gold disc between stepped wings.
        k.group = "Patrol crest"
        x = cx + s * 56
        k.drum(GOLD, (x, -4, 424), 11, 2, "x", count=24)
        k.ring(DARK, (x + s * 0.8, -4, 424), 8, 5, 1.6, "x", count=24)
        for up, reach in ((1, 30), (0, 34), (-1, 26)):
            for w in (-1, 1):
                k.beam(GOLD, (x, -4 + up * 7, 424 + w * 9), (x, -4 + up * 17 + 6, 424 + w * reach), 1.8, 5)
        k.beam(GOLD, (x, -14, 424), (x, -34, 424), 1.8, 8)
        for z in (242, 293, 344):
            k.group = "Dorsal ports"
            t = np.interp(z, [193, 320, 392], [108, 114.3, 113])
            k.box(DARK, (cx + s * 25, t + 0.3, z), (24, 4, 40))
            k.box("Glass", (cx + s * 25, t + 1.6, z), (19, 3, 34))
            k.box(DARK, (cx + s * 45, 88, z), (5, 24, 40))
            k.box("Glass", (cx + s * 45.8, 88, z), (5, 19, 34))
            if k.fine:
                for i in range(-3, 4):
                    k.box(IRON, (cx + s * 25, t + 3, z + i * 5), (20, 1.4, 1.6))
                    k.box(IRON, (cx + s * 48.4, 88, z + i * 5), (1.4, 20, 1.6))

    # Detached command head on a machinery neck.
    k.spine("Command neck", IRON, [(z, [(21, 87), (24.5, 60), (25, 6), (22, -22)]) for z in (388, 527)], -0.4, pitch=0.6)
    k.spine(
        "Command head",
        HULL,
        [
            (432, [(12, 110.2), (28, 109), (30, 107.5), (30.5, 106), (31, 105)]),
            (451, [(10, 110.3), (30, 107), (42, 87), (43.6, 75), (43.6, 63)]),
            (476, [(9, 110.4), (26, 107), (41, 87), (44, 55), (44, 33)]),
            (498, [(8, 110.5), (23, 107), (38.5, 87), (44, 46), (43, 1)]),
            (527, [(7, 110.5), (20, 107), (32, 87), (40, 40), (40, -10)]),
        ],
        -0.8,
    )  # fmt: skip
    k.spine(
        "Command prow",
        HULL,
        [
            (526, [(7, 110.5), (20, 107), (31.5, 87), (39, 32), (40, 11), (35, -36), (15, -25), (0, -22)]),
            (573, [(6, 110.5), (17, 106), (25, 76), (32, 32), (33.5, 11), (30, -36), (13, -25), (0, -22)]),
            (598, [(5, 109), (12, 104), (20, 72), (27, 32), (29.5, 11), (26, -36), (12, -25), (0, -22)]),
            (640, [(18, 48), (20, 46), (22, 36), (24, 21), (24.6, 11), (22, -36), (11, -25), (0, -22)]),
            (666, [(20, 11), (21, 10.4), (21.6, 9.4), (22, 8), (22, 6), (20, -36), (11, -25), (0, -22)]),
        ],
        -0.8,
        {5: IRON},
        pitch=0.8,
    )  # fmt: skip
    k.solid("Bridge glazing", "Glass", *[
        [(-0.8 - w, 109 - (z - 598) * 1.456 + h, z), (-0.8 + w, 109 - (z - 598) * 1.456 + h, z),
         (-0.8 + w, 109 - (z - 598) * 1.456 - 5, z), (-0.8 - w, 109 - (z - 598) * 1.456 - 5, z)]
        for z, w, h in ((606, 8, 2.4), (617, 11, 2.4))])  # fmt: skip
    for s in (-1, 1):
        k.group = "Prow hatches"
        k.box(DARK, (-0.8 + s * 37.5, 62, 520), (4, 34, 24))
        k.box(IRON, (-0.8 + s * 38.8, 62, 520), (4, 27, 17))
        k.windows("Prow ports", (-0.8 + s * 45, 40, 484), (-0.8 + s * 42, 40, 515), (-0.8 + s * 45, 22, 484), 3, 9, (s, 0, 0))

    # Slab wings: an armoured lip above and below a recessed heraldic belt.
    def wing(z, top, brow, chin, foot, w, waist, y=9, floor=-54):
        return z, [top, brow[0], brow[1], (w, y), (waist, 2), (waist, -47), (w, floor), chin, foot]

    k.pair(
        "Slab wings",
        HULL,
        [
            wing(-296, (117, 79), ((122, 79), (150, 54)), (157, -60), (118, -78), 160, 149),
            wing(-245, (141, 70), ((151, 70), (159, 54)), (159, -102), (141, -104), 166, 156),
            wing(-195, (140, 73), ((154, 73), (164, 54)), (165, -88), (140, -89), 171, 160),
            wing(-172, (134, 74), ((157, 73), (167, 54)), (167, -102), (140, -103), 175, 164),
            wing(-162, (127.8, 111), ((153, 80), (167, 54)), (167, -103), (140.5, -103), 175, 164.5),
            wing(-49, (127.8, 111), ((155, 77), (167.5, 54)), (168, -103), (140.6, -103), 175, 164.5),
            wing(-38, (140.6, 72), ((158, 71), (168, 54)), (168, -103), (140.6, -106), 175, 164.5),
            wing(22, (140.6, 71), ((155, 71), (163, 54)), (160, -108), (140.6, -113.6), 170.6, 160),
            wing(104, (140, 71), ((150, 71), (157, 54)), (160, -88), (140, -89), 165.5, 155),
            wing(138, (139.6, 70), ((148, 70), (156, 54)), (160, -60), (141, -60.5), 163, 153),
            wing(193, (138.5, 69), ((145, 68.7), (152, 54)), (158, -59.5), (143, -59.7), 160, 149),
            wing(252.8, (138.3, 68.7), ((139.6, 68), (146, 36)), (148.4, -59), (146.4, -59.4), 150, 148.6, 4, -49),
        ],
        2.35,
        {4: BLUE},
    )  # fmt: skip
    # Reactor pylons glow through a hexagonal grille on both faces.
    pylon = [(37, 12), (88.5, 22.6), (142, 12), (142, -12), (88.5, -22.6), (37, -12)]
    k.pair("Reactor pylons", IRON, [(-157, pylon), (-55, pylon)], 2.35, clad=False)
    for s in (-1, 1):
        for z, way in ((-157, -1), (-55, 1)):
            k.group = "Reactor faces"
            glow = [(2.35 + s * x, y * 0.86) for x, y in pylon]
            k.loft("Signal", [[(x, y, z - way) for x, y in glow], [(x, y, z + way * 0.9) for x, y in glow]])
            if k.fine:
                half = lambda x: np.interp(abs(x - 2.35), [37, 88.5, 142], [10.4, 19.4, 10.4])  # noqa: E731
                a, b = sorted((2.35 + s * 52, 2.35 + s * 139))
                honeycomb(k, "Reactor grille", lambda x, y: a <= x <= b and abs(y) <= half(x),
                          a, b, -20, 20, z + way * 1.3, 5.2, 1.3, 1.6)  # fmt: skip
        k.slats("Pylon radiators", DARK, (2.35 + s * 90 - 48, 9, -150), (2.35 + s * 90 + 48, 17, -62), 18, "z", 0.4)
        for x in (62, 88, 114):
            k.group = "Pylon ribs"
            k.beam(IRON, (2.35 + s * x, 20.5, -155), (2.35 + s * x, 20.5, -57), 4, 5)
    for z in (-560, -20, 240):
        k.beacon(cx, float(np.interp(z, [-560, -20, 240], [120, 107, 110])), z, 3)


def valiant(k):
    """Valiant: Bora citadel, segmented tail, drooped wings and two drive sponsons."""
    cx = -0.45
    k.spine(
        "Citadel",
        IRON,
        [
            (-37, [(34, 11.5), (45, 9), (60, 6), (65, 4), (65, -9), (50, -12), (38, -22)]),
            (-16, [(34, 23), (40, 19), (58, 10.5), (66, 7), (66, -12.5), (57, -14.5), (40, -27)]),
            (12, [(27, 34), (35, 24.5), (58, 14), (68, 7.6), (68, -17.5), (50, -26), (36, -33.6)]),
            (74, [(26, 41.5), (45, 23), (60, 17), (71.5, 11), (71.5, -22), (54, -38), (33, -48)]),
            (92, [(22, 39.5), (43, 24), (60, 18.5), (72.5, 12), (72.5, -22.5), (52, -38), (31, -50)]),
            (113, [(17, 36.2), (30, 27), (50, 24), (73.8, 13.4), (73.8, -23), (50, -36.5), (28, -50)]),
            (142, [(28, 28), (37, 24), (52, 14.5), (66, 4), (74.6, -7), (56, -24), (24.5, -50)]),
            (165, [(25, 30.5), (30, 22), (46, 12.5), (64.5, -2), (68.4, -7), (53, -22), (20.6, -50)]),
            (182, [(30, 23), (32, 19), (45, 9), (60, -5), (62, -9), (46, -21), (22, -49)]),
            (193, [(31, 12), (36, 8), (45, 2), (57, -7), (59, -9.5), (48, -19), (26, -28)]),
        ],
        cx,
        {0: HULL, 1: HULL},
    )  # fmt: skip
    k.pair("Dorsal ridges", HULL, [
        (96, [(24, 20), (39, 24), (44, 27.5), (50, 18)]),
        (113, [(22, 18), (32, 27.5), (41, 30.6), (52, 18)]),
        (150, [(20, 16), (27, 31.8), (33, 30), (44, 14)]),
        (165, [(18, 16), (24, 32.8), (28, 29), (36, 14)])], cx, pitch=0.7)  # fmt: skip
    k.spine(
        "Prow",
        IRON,
        [
            (183, [(20.6, 22.9), (34, 9.5), (41, 2), (47, -6), (36, -13), (22, -16)]),
            (206, [(20.6, 22.9), (34, 11), (46, -1), (54.6, -10), (36, -19), (22.6, -27.4)]),
            (239, [(20.6, 21.6), (34, 8.5), (46, -3), (55.2, -9.4), (35, -13), (21.6, -26.6)]),
            (270, [(20, 15.2), (31, 5), (38, -3), (44.2, -9.4), (29, -8), (17, -20.4)]),
            (288, [(19.6, 9.6), (28, 2), (33, -5), (38, -9.5), (27, -7.5), (15, -13.4)]),
            (309.5, [(18.6, -1.4), (21, -3), (25, -6.4), (29.7, -9.5), (24, -9.9), (16, -10.2)]),
        ],
        cx,
        pitch=0.75,
    )  # fmt: skip
    k.solid("Bridge", HULL, *[
        [(x0, 10, z), (x1, 10, z), (x1 + 6, t - 14, z), (x1, t, z), (x0, t, z)]
        for z, x0, x1, t in ((207, 5, 19, 24.5), (238, 2, 22, 28.9), (277, 2.5, 19.5, 28.2), (289, 3, 18, 17))])  # fmt: skip
    k.windows("Bridge ports", (2.4, 28.8, 240), (20, 28.8, 240), (2.6, 28.4, 275), 8, 4, (0, 1, 0), 0.45)
    k.windows("Bridge glazing", (3.4, 27.6, 277.6), (18.6, 27.6, 277.6), (3.6, 18.6, 287.6), 5, 5, (0, 0.8, 0.6), 0.55)
    k.solid("Prow chevron", GOLD, *[[(cx + s * w, y + d, z) for s, w, y, z in
            ((-1, 19, 9.8, 288), (1, 19, 9.8, 288), (1, 18.6, -0.4, 307.4), (-1, 18.6, -0.4, 307.4))]
            for d in (-1.5, 0.9)])  # fmt: skip

    # The conning tower stands to starboard of the keel line.
    k.solid("Tower pylon", IRON, [(16, 33, 13), (25, 33, 13), (25, 40, 74), (16, 40, 74)],
            [(16.4, 57.5, 24), (23.4, 57.5, 24), (23.4, 57.5, 84), (16.4, 57.5, 84)])  # fmt: skip
    k.solid("Tower bridge", HULL,
            [(16, 56.8, 9.6), (24, 56.8, 9.6), (30.5, 56.8, 65), (27, 56.8, 96), (12.5, 56.8, 96), (9.5, 56.8, 65)],
            [(15, 66.4, 18.5), (24, 66.4, 18.5), (34.6, 66.4, 65), (29, 66.4, 100.6), (10.5, 66.4, 100.6), (4.6, 66.4, 65)])  # fmt: skip
    k.solid("Tower house", IRON, [(13.4, 66, 57), (25.6, 66, 57), (25.6, 66, 87), (13.4, 66, 87)],
            [(14.6, 73, 58), (24.6, 73, 58), (24.6, 72.4, 83), (14.6, 72.4, 83)])  # fmt: skip
    k.bar("Sensor block", IRON, (15.4, 66, 56.5), (24, 81.4, 67.6))
    k.bar("Sensor block", DARK, (15, 74, 58), (24.4, 78, 66))
    k.solid("Signal deck", HULL, [(16, 66, 20), (22.4, 66, 20), (22.4, 66, 56), (16, 66, 56)],
            [(16.6, 70, 21), (21.8, 70, 21), (21.8, 72.6, 56), (16.6, 72.6, 56)])  # fmt: skip
    k.group = "Masts"
    k.lathe(TRIM, (19.2, 70, 51.4), "y", [(0, 1.5), (14, 0.8), (41.4, 0.12)], 10, loop=False)
    k.beam(IRON, (19.2, 70, 40), (19.2, 86, 39), 1.6, 1.6)
    k.drum(IRON, (19.4, 82, 38.4), 6, 1.6, "z", count=16)
    k.windows("Tower lamps", (34.4, 65.6, 64), (24.4, 65.6, 20), (30.6, 57.6, 64), 2, 12, (0.95, -0.3, 0), 0.5)
    k.windows("Tower lamps fore", (10.8, 65.6, 100.4), (28.8, 65.6, 100.4), (12.6, 57.4, 96.4), 2, 7, (0, 0, 1), 0.6)
    k.windows("Tower lamps bow", (29.2, 65.6, 99.6), (34.4, 65.6, 66), (27.2, 57.6, 95.4), 2, 8, (0.95, -0.3, 0.2), 0.5)
    k.windows("Pylon lamps", (25, 40, 72), (25, 40, 20), (23.6, 56, 82), 5, 14, (1, 0, 0), 0.4)

    # Segmented tail with a deep dark joint between the armoured drums.
    k.spine("Tail joint", RUST, [(z, [(13, t), (19, 10.6), (35.6, 7), (35.6, -4.4), (19, -8.4), (13, b)])
                                 for z, t, b in ((-66, 22, -19.6), (-36, 22.6, -19.8))], -1.2)  # fmt: skip
    k.spine("Tail spine", RUST, [(z, [(10, 9.8), (24, 7.8), (32.6, 4.6), (32.6, -2.8), (24, -5.4), (10, -7.8)])
                                 for z in (-300, -62)], -0.6)  # fmt: skip

    def drum(z, w, t, b):
        rake = -0.147
        return z, [(x, y, rake * x) for x, y in (
            (9, t * 0.5), (0.34 * w, t), (0.6 * w, t * 0.84), (w, t * 0.36), (w, -t * 0.42),
            (0.6 * w, -b * 0.8), (0.34 * w, -b), (9, -b * 0.46))]  # fmt: skip

    k.spine("Tail drum fore", IRON, [drum(-60, 79.6, 22.7, 20), drum(-108, 71.8, 21.2, 19), drum(-160, 63.4, 20, 18.2),
                                     drum(-210, 55, 18.6, 17.4)], -1.6, {0: RUST, 7: RUST})  # fmt: skip
    k.spine("Tail drum aft", IRON, [drum(-229.6, 53.2, 17, 15), drum(-268, 45, 15.8, 14.2),
                                    drum(-302.2, 37.6, 14.2, 12.8)], -1.3, {0: RUST, 7: RUST})  # fmt: skip
    if k.fine:
        for z, w, t, b in ((-98, 73.4, 21.6, 19.4), (-133, 67.8, 20.6, 18.6), (-170, 61.8, 19.8, 18)):
            k.spine(f"Tail strake {-z}", RUST, [
                (e, [(x * 1.012, y * 1.05, d) for x, y, d in drum(e, w, t, b)[1]]) for e in (z - 2, z + 2)
            ], -1.6, clad=False)  # fmt: skip

    k.pair(
        "Main wings",
        IRON,
        [
            (-65, [(99, -3), (103, -4), (107, -6), (110, -9.6), (108, -13.4), (104, -16.6), (99, -17)]),
            (-49, [(64, 4), (76, 9.7), (102, 2), (115.4, -10.6), (105, -20), (76, -28.6), (64, -22)]),
            (0, [(67, 7), (79, 13.8), (98, 8), (127, -14.4), (120, -23.6), (79, -28.6), (67, -22)]),
            (60, [(70.5, 10.4), (82.4, 18.9), (92, 15.8), (139, -14), (134, -28), (82, -28.6), (70.5, -22)]),
            (113, [(73.6, 13.4), (85.6, 23.4), (95, 18), (148.6, -13.6), (147, -32), (85.6, -28.6), (73.6, -22)]),
            (124, [(74, 12.4), (84.8, 21.7), (99, 13), (151, -20), (145, -31), (84.8, -28.4), (74, -22)]),
            (150, [(74.4, 10), (83, 17.2), (101, 7.6), (139.6, -20), (132, -28.8), (84, -27), (74.4, -21.8)]),
            (200, [(76, 5), (80, 8.4), (96, 1.4), (118.4, -17), (111, -24), (82, -24), (76.4, -21)]),
            (247.6, [(77.6, -2.4), (80, -3), (88, -5), (100.6, -14), (97, -20), (82, -19.6), (77.4, -12)]),
        ],
        -0.9,
        {1: HULL, 3: GOLD, 5: RUST},
    )  # fmt: skip
    for s in (-1, 1):
        # Exposed accelerator rails in the leading edge of each wing.
        for i in range(3):
            k.group = "Wing rails"
            f = 0.3 + 0.2 * i
            a = np.array([s * (99 + 50 * f) - 0.9, 13 - 33 * f + 1.6, 127])
            b = np.array([s * (90 + 11 * f) - 0.9, -4 - 9 * f + 2.4, 240])
            k.beam(DARK, tuple(a), tuple(b), 4.4, 3)
            k.beam(IRON, tuple(a + [0, 1.6, 0]), tuple(b + [0, 1.6, 0]), 1.8, 2.2)
    k.pair("Sponson shelf", RUST, [
        (-8, [(118, -14.6), (156.6, -16.6), (156.6, -23), (118, -23.4)]),
        (115, [(140, -21.6), (157, -22), (157, -29.4), (140, -30)])], -0.9)  # fmt: skip
    k.pair("Sponson strut", IRON, [(z, [(156.4, y), (159, y), (161.8, y - 6), (161.8, -40), (156.4, -40)])
                                   for z, y in ((0, -16.6), (115, -22))], -0.9, clad=False)  # fmt: skip
    k.pair(
        "Drive sponsons",
        IRON,
        [
            (-7, [(132, -38.3), (187.6, -38.3), (197.4, -53.8), (187.6, -79), (131.4, -79), (121.4, -53.8)]),
            (60, [(136.5, -40.6), (182, -40.6), (187, -52), (181.4, -69.6), (137.4, -69.6), (131.8, -52)]),
            (112, [(149, -38.4), (169.6, -38.4), (178.6, -50.6), (175.8, -62.4), (142.6, -62.4), (139.8, -50.6)]),
            (148, [(151, -38.6), (167, -38.6), (172.4, -49.4), (172, -57), (146.6, -57), (146, -49.4)]),
            (157.6, [(154, -39), (164, -39), (169, -41), (168, -44), (150.6, -44), (149.6, -41)]),
        ],
        -0.4,
        {0: HULL, 3: RUST},
    )  # fmt: skip
    k.pair("Drive necks", DARK, [(z, [(137.4, -43), (180, -43), (180, -66.6), (137.4, -66.6)]) for z in (-20, -5)],
           -0.4, clad=False)  # fmt: skip
    k.pair(
        "Drive cases",
        IRON,
        [
            (-60, [(140, -36), (179, -36), (189, -54.4), (180, -73), (139, -73), (130, -54.4)]),
            (-18, [(131, -38), (188, -38), (197, -54), (187, -69.6), (131.6, -69.6), (121.6, -54)]),
        ],
        -0.4,
        pitch=0.7,
    )  # fmt: skip

    def hexagon(r, h, lift=0.0):
        return [(159.4 + r * a, -54.2 + h * b + lift) for a, b in
                ((-0.5, 1), (0.5, 1), (1, 0), (0.56, -1), (-0.56, -1), (-1, 0))]  # fmt: skip

    for s in (-1, 1):
        def ring(z, r, h):
            return [(s * x - 0.6, y, z) for x, y in hexagon(r, h)]

        k.group = "Induction shrouds"
        k.loft(DARK, [ring(-54, 31, 18.8), ring(-72, 52.4, 29.8), ring(-72.6, 47, 26.4), ring(-60, 27, 16)], loop=True)
        k.loft("Drive", [ring(-71, 49, 27.4), ring(-71.8, 44, 24.4), ring(-66, 31, 18), ring(-65, 33, 19)], loop=True)
        k.loft("Drive", [ring(-55.6, 33.6, 20.6), ring(-60.4, 39.2, 23.3), ring(-60.8, 38, 22.4), ring(-56, 32, 19.4)], loop=True)
        k.group = "Plasma bells"
        k.loft(DARK, [ring(-62, 28, 16.8), ring(-128.2, 46.8, 26.7), ring(-128.2, 43, 24.2), ring(-64, 24, 14)], loop=True)
        k.loft("Drive", [ring(-68, 25.4, 15), ring(-127.4, 43.4, 24.6), ring(-127.4, 41.4, 23), ring(-68, 22, 12.6)], loop=True)
        k.loft("Drive", [ring(-76, 26.4, 15.4), ring(-74, 26, 15)])
        if k.fine:
            for i in range(6):
                p, q = (hexagon(r, h) for r, h in ((29.4, 17.6), (47.2, 27)))
                k.beam(IRON, (s * p[i][0] - 0.6, p[i][1], -64), (s * q[i][0] - 0.6, q[i][1], -128), 2.2, 2.2)
                m = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in ((p[i - 1], p[i]), (q[i - 1], q[i]))]
                k.beam("Drive", (s * m[0][0] - 0.6, m[0][1], -76), (s * m[1][0] - 0.6, m[1][1], -112), 2.6, 1.6)
            for z in (-84, -98, -112):
                f = (z + 62) / -66.2
                outer = ring(z, 28.6 + 18.8 * f, 17.2 + 9.9 * f), ring(z - 2, 29 + 19 * f, 17.4 + 10 * f)
                k.loft(IRON, list(outer))
    k.solid("Bridge glazing", "Glass", *[[(x, y, z) for x in (4, w)] + [(x, y - 1, z - 1) for x in (w, 4)]
            for w, y, z in ((18, 27.6, 279), (17, 21.4, 285.4))])  # fmt: skip
    k.beacon(cx, 11, -108, 2.4)
    k.beacon(cx, 8, -268, 2.4)


def armon(k):
    """Armon Patroli: a black-market freighter with armoured saddles and a sail."""
    decks = [(8, 20.3), (27, 19.7), (32.5, 19.3), (35, 15.4), (35, -15.4), (32.5, -19.3), (8, -20.3)]
    k.spine("Freight hull", HULL, [(z, decks) for z in (-164, -84, -4, 76.2)], 0,
            {1: RED, 4: IRON, 5: IRON, "keel": IRON})  # fmt: skip
    k.pair("Armour saddles", HULL, [(z, [(33.6, 15.9), (59.5, 7), (62, 3.1), (54, 3.1), (54, -3.1), (62, -3.1),
                                         (59.5, -7), (33.6, -15.9)]) for z in (-164, -84, -4, 76)], 0,
           {3: DARK, 4: DARK, 5: DARK, 2: DARK})  # fmt: skip
    for s in (-1, 1):
        k.windows("Belt lights", (s * 54.2, 1.4, -160), (s * 54.2, 1.4, 72), (s * 54.2, -1.4, -160), 2, 110, (s, 0, 0), 0.5)
        k.group = "Saddle frames"
        for z in np.linspace(-148, 60, 9):
            for up in (-1, 1):
                k.beam(HULL, (s * 36.4, up * 15.6, z), (s * 59, up * 7.8, z), 1.1, 3)
                k.beam(IRON, (s * 36.4, up * 15.6, z + 5), (s * 59, up * 7.8, z + 3), 1, 1.6)
        for z in np.linspace(-150, 62, 14):
            k.beam(DARK, (s * 35.2, 12, z), (s * 35.2, 19, z), 1.4, 3)
        k.group = "Cargo numerals"
        if k.fine:
            for z in (-58, -46, -34, 14, 26, 38):
                x = s * 17
                k.box(DARK, (x, 20.2, z), (9, 0.5, 9))
                k.box(HULL, (x, 20.4, z + 1.8), (5, 0.6, 2))
                k.box(HULL, (x, 20.4, z - 2.2), (5, 0.6, 2))
        k.solid("Docking elevator", IRON, *[[(s * 0 + x, y, z) for x, z in
                ((12, -58), (22, -58), (24, -54), (24, -34), (22, -30), (12, -30), (10, -34), (10, -54))]
                for y in (19, 20.9)]) if s > 0 else None  # fmt: skip
    k.bar("Docking elevator", DARK, (12.4, 20, -53), (21.6, 21.3, -35))
    k.slats("Elevator arrows", TRIM, (15.6, 20.6, -51), (18.4, 21.5, -37), 6, "z", 0.5)
    k.spine(
        "Shoulders",
        HULL,
        [
            (75, [(8, 20.2), (27, 19.6), (32.5, 19.2), (35, 15.4), (39.3, -3), (39.3, -10), (35, -15.2), (9, -19.4)]),
            (130.4, [(8, 10.2), (26, 10), (32, 9.9), (35, 9.6), (39.3, -3), (39.3, -10.2), (35, -10.6), (9, -13.4)]),
        ],
        0,
        {1: RED, 4: IRON, 6: IRON, "keel": IRON},
    )  # fmt: skip
    k.spine(
        "Foredeck",
        HULL,
        [
            (129, [(7, 10.4), (18, 10.2), (24.8, 9.8), (24.8, -8), (24.8, -10.2), (9, -13)]),
            (165, [(6, -3), (18, -3.4), (24.8, -3.6), (24.8, -5), (24.8, -6.4), (6, -7.4)]),
            (170.7, [(4.6, -4.2), (13, -4, -2.4), (24.6, -3.8, -5.6), (24.6, -5, -5.6), (24.6, -6.4, -5.6), (4.6, -7.4)]),
        ],
        0,
        {1: RED, 2: DARK, 3: DARK},
        ends=False,
    )  # fmt: skip
    for s in (-1, 1):
        k.slats("Shoulder ribs", IRON, (s * 38 - 1.7, -9, 84), (s * 38 + 1.7, -1, 128), 10, "z")
        k.slats("Shoulder louvres", DARK, (s * 32 - 5, -8, 129.4), (s * 32 + 5, 7, 131.4), 5, "y")
    k.spine(
        "Chin keel",
        IRON,
        [
            (110, [(9, -12), (9, -15.6), (7.4, -16.4)]),
            (128, [(8.6, -10), (6.4, -19), (3.8, -24.6)]),
            (139, [(8.6, -9), (6, -19), (3.7, -24.6)]),
            (165.6, [(5.2, -5), (4, -11), (2.4, -16.4)]),
            (170.8, [(4.6, -5), (4.2, -6.6), (3.4, -7.8)]),
        ],
        0,
        pitch=0.7,
    )  # fmt: skip
    # The sail runs the full length, dark and thick with cabin lights.
    k.spine(
        "Sail",
        IRON,
        [(z, [(w, t), (b, 18.6)]) for z, w, t, b in
         ((-163.8, 0.4, 20.4, 0.9), (-124, 1.8, 33.2, 4.8), (-84, 6.2, 36.2, 8), (-4, 6.3, 36.2, 8.1),
          (59.6, 6.3, 36.2, 8.1), (76.4, 7.8, 20.6, 8.2))],
        0,
        pitch=0.75,
    )  # fmt: skip
    k.spine(
        "Conning tower",
        IRON,
        [(z, [(w, t), (6.3, 35)]) for z, w, t in
         ((-3.8, 6.1, 36.4), (0.4, 3.4, 43), (5.2, 3.7, 46), (48, 2.8, 46), (59.8, 6, 36.4))],
        0,
        pitch=0.6,
    )  # fmt: skip
    k.spine("Periscope", HULL, [(z, [(w, t), (b, 45)]) for z, w, t, b in
                                ((5.2, 0.7, 54, 3.7), (20.5, 0.7, 54, 2.6), (36, 1.4, 46.3, 1.6))], 0, pitch=0.6)  # fmt: skip
    k.spine(
        "Bow bridge",
        IRON,
        [(z, [(w, t), (b, f)]) for z, w, t, b, f in
         ((75.6, 7.8, 20.3, 8.4, 9), (135, 3.1, 20.3, 8.6, 6), (161, 2.2, 3.6, 6, -3.4), (170.8, 1.6, -4, 4.6, -6))],
        0,
        pitch=0.7,
    )  # fmt: skip
    for s in (-1, 1):
        out = (s, 0.12, 0)
        k.windows("Sail lights aft", (s * 7.5, 23.6, -82), (s * 7.5, 23.6, -6), (s * 6.8, 32, -82), 5, 38, out, 0.42)
        k.windows("Sail lights mid", (s * 7.6, 23.6, -2), (s * 7.6, 23.6, 62), (s * 6.8, 32, -2), 5, 32, out, 0.42)
        k.windows("Sail lights stern", (s * 4.6, 22, -120), (s * 7.4, 22, -86), (s * 3.4, 28, -120), 3, 17, out, 0.4)
        k.windows("Bow lights", (s * 7.45, 17.4, 84), (s * 4.35, 17.4, 133), (s * 7.3, 19, 84), 2, 24, out, 0.42)
        k.group = "Sail buttresses"
        for z in np.linspace(-76, 54, 14):
            k.beam(DARK, (s * 8.3, 19, z), (s * 6.6, 35.6, z), 1.4, 0.8)
    k.windows("Sail front lights", (-6.6, 34, 61.8), (6.6, 34, 61.8), (-7.4, 23, 73.2), 5, 8, (0, 0.7, 0.72), 0.5)
    k.group = "Sail armour"
    if k.fine:
        for z in np.linspace(-82, -8, 22):
            k.box(DARK, (0, 36.3, z), (10.6, 1, 2))
    # Twin grated thrust ports.
    for s in (-1, 1):
        def port(z, grow):
            return [(s * (18.2 + x * grow), y * grow, z) for x, y in
                    ((-8, 9), (8.6, 12.6), (11.8, 9), (11.8, -9), (8.6, -12.2), (-8, -8.6), (-12, -4.4), (-12, 5))]  # fmt: skip

        k.group = "Thrust ports"
        k.loft(IRON, [port(-163, 1), port(-168, 0.98), port(-170.8, 0.92), port(-170.8, 0.76), port(-165.4, 0.7), port(-163, 0.7)], loop=True)
        k.loft("Drive", [port(-165.6, 0.71), port(-164.8, 0.71)])
        k.slats("Thrust grates", DARK, (s * 18.2 - 8, -8, -168), (s * 18.2 + 8, 8, -166.4), 9, "x", 0.4)
        k.slats("Thrust grates", IRON, (s * 18.2 - 8, -7, -167.6), (s * 18.2 + 8, 7, -166.8), 4, "y", 0.8)
        k.slats("Stern vents", DARK, (s * 45 - 6, -4, -165.4), (s * 45 + 6, 4, -163.4), 5, "y")
    k.bar("Stern lamp", "Signal", (-2, 14, -165), (2, 16, -163))
    k.solid("Tower glazing", "Glass", *[[(x, y, z) for x in (-w, w)] + [(x, y - 1.2, z - 1) for x in (w, -w)]
            for w, y, z in ((2.7, 44.6, 50.6), (4.2, 40.4, 55.8))])  # fmt: skip
    for z in (-140, 100):
        for s in (-1, 1):
            k.beacon(s * 21, 19.4 if z < 0 else 15.4, z, 1.1)


def leviathan(k):
    """Bora Leviathan: a gun tank with outrigger rams and boxed drives."""
    k.spine(
        "Crew deck",
        IRON,
        [
            (-10.66, [(2.05, 0.68), (2.2, 0.5), (2.28, -0.56)]),
            (-8.0, [(2.05, 1.85), (2.2, 1.6), (2.32, -0.86)]),
            (-7.4, [(2.05, 2.12), (2.2, 1.8), (2.34, -0.94)]),
            (-5.45, [(2.05, 2.12), (2.2, 1.8), (2.36, -1.12)]),
            (-5.1, [(2.05, 1.74), (2.2, 1.6), (2.38, -1.16)]),
            (-3.3, [(2.05, 1.74), (2.2, 1.6), (2.38, -1.37)]),
            (-1.35, [(2.05, 1.76), (2.2, 1.6), (2.25, -1.08)]),
            (-1.05, [(2.05, 2.06), (2.2, 1.8), (2.22, -1.02)]),
            (1.35, [(2.05, 2.1), (2.1, 1.7), (2.08, -0.62)]),
        ],
        0,
        {0: RUST},
    )  # fmt: skip
    k.spine(
        "Prow cabin",
        IRON,
        [
            (1.3, [(1.98, 2.1), (2.06, 0.95), (2.08, -0.62)]),
            (2.1, [(1.6, 2.06), (2.05, 0.95), (2.12, -0.35)]),
            (3.28, [(0.95, 2.0), (1.42, 1.5), (1.86, 0.02)]),
            (3.56, [(1.1, 1.52), (1.38, 1.46), (1.66, 0.08)]),
            (4.7, [(0.86, 1.24), (1.0, 1.14), (1.06, 0.4)]),
            (5.42, [(0.62, 1.12), (0.7, 1.02), (0.58, 0.7)]),
        ],
        0,
        pitch=0.7,
    )  # fmt: skip
    k.solid("Windscreen", "Glass", *[[(x, y, z) for x in (-w, w)] + [(x, y - 0.12, z - 0.1) for x in (w, -w)]
            for w, y, z in ((0.9, 1.98, 3.34), (1.08, 1.6, 3.58))])  # fmt: skip
    for s in (-1, 1):
        k.solid("Quarter lights", "Glass",
                [(s * 1.62, 1.72, 2.3), (s * 1.3, 1.78, 3.2), (s * 1.48, 1.36, 3.42), (s * 1.98, 1.1, 2.3)],
                [(s * 1.76, 1.8, 2.3), (s * 1.38, 1.84, 3.22), (s * 1.56, 1.36, 3.48), (s * 2.1, 1.12, 2.3)])  # fmt: skip
        k.slats("Prow grille", RUST, (s * 0.0 - 0.66, 0.74, 5.1), (s * 0.0 + 0.66, 1.08, 5.46), 4, "y") if s > 0 else None
    # A smoked canopy hatch sits in the deck well ahead of the numbered lid.
    k.solid("Canopy hatch", RUST, *[[(x * f, y, -2.4 + z * f) for x, z in
            ((-0.6, 1.15), (0.6, 1.15), (1, 0.75), (1, -0.75), (0.6, -1.15), (-0.6, -1.15), (-1, -0.75), (-1, 0.75))]
            for y, f in ((1.6, 1.12), (1.86, 1.06))])  # fmt: skip
    k.solid("Canopy hatch", "Glass", *[[(x * f, y, -2.4 + z * f) for x, z in
            ((-0.6, 1.15), (0.6, 1.15), (1, 0.75), (1, -0.75), (0.6, -1.15), (-0.6, -1.15), (-1, -0.75), (-1, 0.75))]
            for y, f in ((1.8, 0.94), (1.94, 0.86))])  # fmt: skip
    k.group = "Deck lids"
    k.drum(GOLD, (0, 2.12, -6.4), 0.5, 0.12, "y", count=16)
    k.drum(DARK, (0, 2.16, -6.4), 0.4, 0.12, "y", count=16)
    k.bar("Deck lids", GOLD, (-1.9, 1.7, -4.4), (1.9, 1.79, -4.12))
    k.bar("Deck lids", GOLD, (-0.24, 2.0, -0.2), (0.24, 2.16, 0.3))

    def cheek(z, top, a=2.03, b=3.93, low=-1.25):
        return z, [(a, top), (b, top), (b, top - 0.35 * (top - low)), (b - 0.16, low), (a + 0.33, low), (a + 0.05, low + 0.8)]

    k.pair("Side casemates", RUST, [
        cheek(-10.98, 1.98, low=-1.15), cheek(-8, 2.14, low=-1.27), cheek(-3.3, 2.06, low=-1.37), cheek(1.2, 2.04, low=-1.26),
        cheek(2.1, 1.0, 2.1, 3.85, -1.23), cheek(2.86, -0.1, 2.2, 3.7, -1.2), cheek(3.1, -0.86, 2.34, 3.52, -1.2)])  # fmt: skip
    for z0, z1, t in ((-7.42, -2.52, 2.38), (-1.04, 1.18, 2.36)):
        k.pair(f"Turtle plates {z1}", RUST if z1 > 0 else IRON, [(z, [(2.03, t), (3.93, t), (3.93, 2.0), (2.03, 2.0)]) for z in (z0, z1)],
               pitch=0.9)  # fmt: skip
    for s in (-1, 1):
        k.solid("Casemate darts", GOLD, *[[(s * (2.98 + x), y, z) for x, z in ((-0.5, -3.6), (0.5, -3.6), (0, -5.6))]
                                          for y in (2.36, 2.43)])  # fmt: skip
        k.slats("Casemate digits", TRIM, (s * 2.98 - 0.32, 2.36, -3.3), (s * 2.98 + 0.32, 2.42, -2.9), 2, "x", 0.4)
        # Louvred armour across the sloped faces.
        k.group = "Casemate louvres"
        for i in range(9):
            z = 1.42 + i * 0.16
            y = np.interp(z, [1.2, 2.1, 2.86, 3.1], [2.04, 1.0, -0.1, -0.86])
            k.box(DARK if i % 2 else HULL, (s * 2.98, y + 0.05, z), (1.3, 0.1, 0.08))
        k.slats("Stern grilles", DARK, (s * 2.98 - 0.6, -0.5, -11.03), (s * 2.98 + 0.6, 1.3, -10.9), 7, "y")
    k.slats("Stern grilles", DARK, (-1.5, -0.3, -10.74), (1.5, 0.35, -10.6), 14, "x")

    k.pair(
        "Shoulder armour",
        IRON,
        [
            (-8.55, [(3.9, 1.62), (4.93, 1.62), (5.2, 1.15), (6.7, 0.74), (6.75, -0.5), (6.95, -1.55), (3.9, -1.25)]),
            (-5.85, [(3.9, 1.58), (4.9, 1.58), (5.2, 1.0), (6.3, 0.76), (6.4, -0.3), (6.6, -1.05), (3.9, -0.5)]),
            (-5.1, [(3.9, 1.57), (4.9, 1.57), (5.2, 0.88), (6.15, 0.76), (6.2, -0.4), (6.15, -0.9), (3.9, -0.4)]),
            (-3.6, [(3.9, 1.54), (4.9, 1.54), (5.15, 0.88), (8.95, 0.74), (8.98, -0.88), (6.4, -0.9), (3.9, 0)]),
            (-1.38, [(3.9, 1.5), (4.87, 1.5), (5.15, 0.9), (9.05, 0.84), (9.2, -0.92), (6.6, -0.92), (3.9, 0.4)]),
        ],
        0,
        {0: RUST},
    )  # fmt: skip
    k.pair(
        "Ram shoulders",
        IRON,
        [
            (-1.4, [(5.17, 0.9), (8.95, 0.86), (9.18, 0.66), (9.2, -0.92), (6.65, -0.92), (5.2, 0.25)]),
            (0, [(6.0, 0.91), (8.7, 0.91), (9.25, 0.45), (9.28, -1.0), (7.0, -0.95), (6.0, 0.3)]),
            (1.86, [(7.1, 0.92), (8.35, 0.92), (9.0, 0.05), (9.36, -1.14), (7.1, -0.98), (7.05, 0.2)]),
        ],
        0,
        {1: RUST},
    )  # fmt: skip
    k.pair("Shoulder blades", IRON, [
        (0.6, [(8.5, 0.56), (9.2, 0.3), (9.34, -1.05), (8.6, -1.0)]),
        (3.42, [(9.08, -0.38), (9.5, -0.38), (9.52, -1.29), (9.08, -1.29)])], 0, {0: RUST}, pitch=0.8)  # fmt: skip
    ram = [(7.12, 0.8), (7.72, 0.95), (8.33, 0.8), (8.33, -0.97), (7.12, -0.97)]
    k.pair("Outrigger rams", IRON, [(1.6, ram), (9.36, ram)], 0, {0: RUST, 1: RUST})
    k.pair("Ram collars", GOLD, [(z, [(x + (0.05 if x > 7.72 else -0.05 if x < 7.72 else 0), y * 1.05) for x, y in ram])
                                 for z in (8.7, 9.3)], clad=False)  # fmt: skip
    k.pair("Ram couplers", DARK, [
        (9.3, [(7.26, 0.6), (7.72, 0.78), (8.2, 0.6), (8.2, -0.76), (7.26, -0.76)]),
        (10.32, [(7.38, 0.5), (7.72, 0.74), (8.06, 0.5), (8.06, -0.72), (7.38, -0.72)]),
        (10.42, [(7.47, 0.35), (7.72, 0.52), (7.97, 0.35), (7.97, -0.8), (7.47, -0.8)]),
        (11.1, [(7.47, 0.35), (7.72, 0.52), (7.97, 0.35), (7.97, -0.8), (7.47, -0.8)])], clad=False)  # fmt: skip
    if k.fine:
        for i in range(5):
            k.pair(f"Coupler hoops {i}", IRON, [(9.45 + 0.28 * i + d, [(7.3 + i * 0.02, 0.56), (7.72, 0.8 - i * 0.05),
                   (8.15 - i * 0.02, 0.56), (8.15 - i * 0.02, -0.79), (7.3 + i * 0.02, -0.79)]) for d in (0, 0.1)], clad=False)  # fmt: skip
    head = [(7.18, 0.72), (7.72, 1.02), (8.26, 0.72), (8.26, -0.97), (7.18, -0.97)]
    k.pair("Ram heads", HULL, [(11.04, head), (13.06, head)], pitch=0.8)
    k.pair("Ram muzzles", GOLD, [(z, [(7.72 + (x - 7.72) * 1.04, y * 1.03) for x, y in head]) for z in (12.1, 12.4)],
           clad=False)  # fmt: skip
    k.pair("Ram muzzles", DARK, [(z, [(7.72 + (x - 7.72) * 0.7, y * 0.74) for x, y in head]) for z in (12.9, 13.09)],
           clad=False)  # fmt: skip
    k.barrel("Main guns", 5.79, 0.41, -0.6, 11.42, 0.345, (0.53, 0.88, 0.98))
    k.barrel("Coaxial guns", 6.62, 0.04, 0.4, 9.62, 0.25, (0.5, 0.86, 0.98))
    k.pair(
        "Drive boxes",
        IRON,
        [
            (-13.05, [(4.5, 1.1), (8.15, 1.1), (8.42, 0.74), (8.42, -1.6), (8.2, -2.08), (4.52, -2.08), (4.32, -1.6), (4.32, 0.72)]),
            (-11, [(4.1, 1.38), (8.2, 1.38), (8.64, 0.92), (8.64, -1.8), (8.4, -2.34), (4.18, -2.38), (3.94, -1.7), (3.94, 1.1)]),
            (-9.72, [(4.1, 1.5), (8.2, 1.46), (8.76, 1.0), (8.76, -1.95), (8.5, -2.4), (4.6, -2.2), (3.94, -1.3), (3.94, 1.2)]),
            (-8.45, [(4.3, 1.6), (5, 1.6), (7.4, 0.62), (7.56, -1.12), (7.3, -1.7), (6.2, -1.7), (4.2, -1.3), (4.1, 1.3)]),
        ],
        0,
        {5: DARK},
    )  # fmt: skip
    for s in (-1, 1):
        k.group = "Heat slots"
        for i in range(5):
            x = s * (4.85 + 0.78 * i)
            k.beam(DARK, (x, 1.12, -12.95), (x, 1.36, -11.25), 0.42, 0.16)
            k.beam(HULL, (x + 0.38, 1.13, -12.98), (x + 0.38, 1.4, -11.1), 0.2, 0.2)
        for i in range(4):
            y = 0.5 - 0.62 * i
            k.beam(DARK, (s * 8.44, y, -12.95), (s * 8.64, y, -11.25), 0.16, 0.36)
            k.beam(HULL, (s * 8.45, y - 0.31, -12.98), (s * 8.68, y - 0.31, -11.1), 0.2, 0.14)

        def mouth(z, f):
            return [(s * (6.37 + x * f), -0.49 + y * f, z) for x, y in
                    ((-1.6, 1.5), (1.6, 1.5), (1.95, 1.1), (1.95, -1.1), (1.6, -1.5), (-1.6, -1.5), (-1.95, -1.1), (-1.95, 1.1))]  # fmt: skip

        k.group = "Drive mouths"
        k.loft(HULL, [mouth(-12.8, 1), mouth(-13.08, 1), mouth(-13.08, 0.86), mouth(-12.8, 0.84)], loop=True)
        k.loft("Drive", [mouth(-13.02, 0.85), mouth(-12.9, 0.85)])
        k.slats("Drive vanes", DARK, (s * 6.37 - 1.6, -1.75, -13.07), (s * 6.37 + 1.6, 0.77, -13.0), 11, "x", 0.35)
        k.windows("Shoulder stencils", (s * 5.5, 0.93, -5), (s * 8.2, 0.86, -2.6), (s * 5.6, 0.93, -4.4), 1, 5, (0, 1, 0), 1, GOLD)
    for s in (-1, 1):
        k.beacon(s * 8.2, 0.9, 0.2, 0.12)
        k.beacon(s * 2.98, 2.08, -9.4, 0.14)


def saucer(k, royal):
    """Common shuttle hull. The baronial yacht has a crest, keel and intake cheeks."""
    cx = 0.03
    lower = HULL if royal else BLUE
    k.spine(
        "Lower hull",
        lower if not royal else IRON,
        [
            (9.95, [(0.95, 0.62), (1.05, 0.55), (1.02, 0.2), (0.9, -0.8), (0.8, -1.3)]),
            (9.12, [(1.1, 0.6), (3.28, 0.3), (3.32, 0.18), (2.2, -0.75), (0.8, -1.5)]),
            (8.35, [(1.5, 0.6), (3.44, 0.25), (3.46, -0.84), (3.0, -1.0), (0.82, -1.52)]),
            (3.5, [(1.5, 0.6), (4.4, 0.17), (4.42, -0.83), (3.1, -1.2), (1.6, -1.66)]),
            (-0.2, [(2, 0.6), (4.98, 0.16), (5.0, -0.84), (4.65, -1.16), (1.86, -1.66)]),
            (-4.5, [(2, 0.9), (3.95, 0.3), (4.0, -0.84), (3.75, -1.16), (2.3, -1.46)]),
            (-5.9, [(2.0, 1.1), (2.4, 0.9), (2.42, -1.1), (2.3, -1.45), (1.9, -1.7)]),
        ],
        cx,
        {2: IRON} if not royal else {},
        ends=False,
    )  # fmt: skip
    k.pair("Passenger gallery", BLUE if not royal else HULL, [
        (3.5, [(4.0, 0.12), (4.44, 0.1), (4.44, -0.78), (4.0, -0.8)]),
        (2.42, [(4.4, 0.05), (5.26, 0), (5.26, -0.7), (4.4, -0.74)]),
        (-0.2, [(4.7, 0.05), (5.74, 0), (5.74, -0.7), (4.7, -0.74)]),
        (-4.12, [(3.6, 0.05), (4.32, 0), (4.32, -0.7), (3.6, -0.74)])], cx, {1: DARK}, pitch=0.6)  # fmt: skip
    for s in (-1, 1):
        for a, b in (((5.2, 2.3), (5.72, -0.1)), ((5.72, -0.3), (4.32, -3.9))):
            k.group = "Gallery glazing"
            k.beam("Glass", (cx + s * a[0], -0.3, a[1]), (cx + s * b[0], -0.3, b[1]), 0.12, 0.34)
            k.beam(TRIM, (cx + s * a[0], -0.04, a[1]), (cx + s * b[0], -0.04, b[1]), 0.1, 0.07)
            k.beam(TRIM, (cx + s * a[0], -0.62, a[1]), (cx + s * b[0], -0.62, b[1]), 0.1, 0.07)
            if k.fine:
                for t in np.linspace(0.06, 0.94, 12):
                    x, z = (a[i] + (b[i] - a[i]) * t for i in (0, 1))
                    k.box(IRON, (cx + s * x, -0.3, z), (0.16, 0.38, 0.05))
        if not royal:
            for i, z in enumerate((7.9, 7.2, 6.5, 5.4, 4.7, 4.0)):
                k.group = "Cabin windows"
                for paint, out, half, tall in ((TRIM, 0.03, 0.28, 0.44), ("Glass", 0.06, 0.22, 0.32)):
                    a, b = ((cx + s * (np.interp(e, [3.5, 8.35], [4.43, 3.47]) + out), -0.24, e) for e in (z - half, z + half))
                    k.beam(paint, a, b, 0.12, tall)
        k.slats("Gallery vents", DARK, (cx + s * 3.98 - 0.1, -0.7, -4.62), (cx + s * 3.98 + 0.1, 0.1, -4.4), 6, "y")

    stripe = {1: RED} if not royal else {4: DARK}
    k.pair(
        "Mantle shells",
        HULL,
        [
            (9.02, [(1.45, 0.7), (2.0, 0.69), (2.6, 0.64), (2.95, 0.55), (2.8, 0.36), (1.45, 0.36)]),
            (7.4, [(1.45, 1.08), (2.2, 1.1), (3.35, 0.97), (3.66, 0.57), (3.3, 0.35), (1.45, 0.3)]),
            (4.3, [(1.46, 1.72), (2.05, 1.8), (3.9, 1.0), (4.32, 0.57), (3.9, 0.3), (1.46, 0.3)]),
            (-0.2, [(1.46, 1.92), (2.05, 2.03), (4.68, 1.01), (5.15, 0.57), (4.6, 0.32), (1.46, 0.3)]),
            (-3.0, [(1.46, 2.05), (2.05, 2.14), (4.2, 1.15), (4.6, 0.75), (3.0, 1.2), (1.5, 1.2)]),
            (-5.0, [(1.46, 2.1), (2.05, 2.22), (3.75, 1.25), (4.08, 0.87), (2.3, 1.45), (1.5, 1.7)]),
            (-8.5, [(1.85, 2.13), (2.2, 2.23), (3.1, 1.45), (3.27, 1.05), (2.4, 1.36), (1.9, 1.85)]),
            (-10.68, [(2.05, 2.13), (2.35, 2.23), (2.72, 1.6), (2.76 if not royal else 2.95, 1.18), (2.5, 1.27), (2.05, 1.85)]),
        ],
        cx,
        {} if not royal else stripe,
        ends=False,
    )  # fmt: skip
    for s in (-1, 1):
        def shell(x, z, lift=0.0):
            stations = [(9.02, 2.0, 0.69, 2.6, 0.64), (7.4, 2.2, 1.1, 3.35, 0.97), (4.3, 2.05, 1.8, 3.9, 1.0),
                        (-0.2, 2.05, 2.03, 4.68, 1.01), (-3.0, 2.05, 2.14, 4.2, 1.15), (-5.0, 2.05, 2.22, 3.75, 1.25)][::-1]  # fmt: skip
            a, b, c, d = (np.interp(z, [r[0] for r in stations], [r[i] for r in stations]) for i in range(1, 5))
            return (cx + s * x, b + (d - b) * (x - a) / (c - a) + lift, z)

        if not royal:
            # The house livery: one crimson leaf, laid as short facets over the shell.
            leaf = [(-3.8, 2.24, 2.36), (-2.4, 2.26, 2.95), (-1.0, 2.3, 3.5), (0.5, 2.36, 3.95), (2.0, 2.42, 4.0),
                    (3.4, 2.48, 3.86), (4.6, 2.5, 3.6), (5.8, 2.46, 3.3), (7.2, 2.5, 2.7)]  # fmt: skip
            k.group = "Crimson leaf"
            k.loft(RED, [[shell(a, z, -0.03), shell(b, z, -0.03), shell(b, z, 0.075), shell(a, z, 0.075)] for z, a, b in leaf])
        elif k.fine:
            # Raised lattice over the pale mantle.
            k.group = "Mantle lattice"
            for z0, z1 in ((-4.6, -1.6), (-1.6, 1.4), (1.4, 4.3), (4.3, 6.8)):
                for a, b in (((2.4, z0), (3.4, z1)), ((3.4, z0), (2.4, z1))):
                    points = [shell(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.045) for t in (0, 0.5, 1)]
                    for p, q in zip(points, points[1:]):
                        k.beam(IRON, p, q, 0.07, 0.07)
    k.spine(
        "Dorsal cabin",
        HULL if royal else IRON,
        [
            (9.92, [(0.95, 1.43), (1.08, 1.38), (1.02, 1.1)]),
            (9.0, [(1.18, 1.74), (1.34, 1.3), (1.48, 0.62)]),
            (4.86, [(1.42, 3.1), (1.47, 2.9), (1.47, 0.9)]),
            (4.46, [(0.92, 3.54), (1.47, 3.1), (1.47, 0.9)]),
            (0.5, [(0.8, 3.27), (1.47, 2.7), (1.47, 1.0)]),
            (-3.4, [(0.72, 2.98), (1.47, 2.28), (1.47, 1.1)]),
            (-4.95, [(0.55, 2.16), (1.46, 2.08), (1.46, 1.1)]),
            (-7.0, [(0.22, 1.2), (0.36, 1.12), (0.5, 0.8)]),
        ],
        cx,
        {} if royal else {"deck": HULL, 0: HULL},
        ends=False,
    )  # fmt: skip
    slope = 1.36 / 4.14
    k.solid("Skylight", "Glass", *[[(cx + a * w, 1.74 + (9 - z) * slope + d, z) for a, d in ((-1, -0.05), (1, -0.05), (1, 0.05), (-1, 0.05))]
            for z, w in ((5.4, 0.3), (6.0, 0.42), (6.5, 0.3))])  # fmt: skip
    k.solid("Avionics bay", DARK, *[[(cx + a * w, 1.74 + (9 - z) * slope + d, z) for a, d in ((-1, -0.05), (1, -0.05), (1, 0.05), (-1, 0.05))]
            for z, w in ((7.9, 0.55), (8.8, 0.36))])  # fmt: skip
    k.slats("Avionics bay", IRON, (cx - 0.3, 1.9, 8.1), (cx + 0.3, 2.14, 8.5), 5, "x")
    k.group = "Roof vents"
    for i in range(5):
        z = 4.52 + i * 0.075
        y = 3.5 - i * 0.082
        k.box(DARK if i % 2 else RED if not royal else GOLD, (cx, y, z), (2.0 + 0.16 * i, 0.09, 0.05))
    if k.fine:
        for s in (-1, 1):
            for z, y in ((3.4, 3.47), (1.6, 3.35), (-0.2, 3.22), (-2, 3.09)):
                k.group = "Roof lights"
                k.box(DARK, (cx + s * 0.42, y, z), (0.3, 0.1, 0.8))
                k.box("Signal", (cx + s * 0.42, y + 0.05, z), (0.18, 0.06, 0.16))
    k.spine(
        "Pilot house",
        HULL,
        [
            (8.9, [(0.9, 1.22), (1.08, 0.6), (0.82, -1.5), (0.62, -1.9)]),
            (9.72, [(0.92, 1.22), (1.07, 0.6), (0.82, -1.5), (0.6, -1.9)]),
            (10.15, [(0.98, 0.92), (1.04, 0.6), (0.82, -1.36), (0.76, -1.5)]),
            (10.63, [(1.0, 0.63), (1.03, 0.6), (1.03, 0.55), (1.0, 0.5)]),
        ],
        cx,
        pitch=0.7,
        ends=False,
    )  # fmt: skip
    k.solid("Pilot glazing", "Glass", *[[(cx + a * w, y + d, z + d * 0.8) for a, d in ((-1, -0.05), (1, -0.05), (1, 0.05), (-1, 0.05))]
            for z, y, w in ((9.8, 1.17, 0.78), (10.5, 0.72, 0.88))])  # fmt: skip
    k.solid("Pilot glazing", "Glass", *[[(cx + a * w, y, z + d) for a, d in ((-1, -0.08), (1, -0.08), (1, 0.03), (-1, 0.03))]
            for z, y, w in ((10.6, 0.46, 0.84), (10.52, 0.12, 0.78))])  # fmt: skip
    k.group = "Pilot mullions"
    for x in (-0.44, 0, 0.44):
        k.beam(HULL, (cx + x * 0.9, 1.2, 9.82), (cx + x, 0.7, 10.6), 0.07, 0.07)
        k.beam(HULL, (cx + x, 0.5, 10.63), (cx + x * 0.95, 0.08, 10.54), 0.07, 0.05)
    for s in (-1, 1):
        k.slats("Pilot intakes", DARK, (cx + s * 0.96 - 0.1, -0.9, 9.6), (cx + s * 0.96 + 0.1, 0.4, 10.1), 6, "y")
        k.bar("Landing lamps", "Signal", (cx + s * 0.5 - 0.14, -1.2, 10.14), (cx + s * 0.5 + 0.14, -1.08, 10.27))

    k.spine("Chin fairing", IRON, [
        (9.7, [(0.8, -1.4), (0.62, -1.9)]), (8.7, [(0.8, -1.4), (0.62, -1.9)]),
        (4.3, [(0.9, -1.5), (0.68, -2.32)])], cx, pitch=0.8)  # fmt: skip
    k.spine(
        "Ventral keel",
        lower if royal else BLUE,
        [
            (4.52, [(1.5, -1.3), (1.5, -1.6), (1.2, -1.72)]),
            (4.0, [(1.6, -1.3), (1.55, -1.7), (1.24, -2.36)]),
            (2.9, [(1.75, -1.3), (1.65, -1.7), (0.88, -3.79)]),
            (-0.2, [(1.85, -1.3), (1.75, -1.7), (0.92, -3.79)]),
            (-2.4, [(2.0, -1.3), (1.9, -1.7), (0.9, -3.1)]),
            (-5.5, [(2.0, -1.2), (1.8, -1.6), (0.7, -2.2)]),
        ],
        0.13,
    )  # fmt: skip
    k.pair("Bilge tanks", IRON, [
        (-0.5, [(0.7, -1.6), (1.8, -1.6), (1.85, -2.05), (0.9, -2.1)]),
        (-2.4, [(0.7, -1.6), (2.1, -1.5), (1.86, -2.57), (0.9, -2.57)]),
        (-5.5, [(0.7, -1.6), (2.2, -1.4), (1.86, -2.57), (0.9, -2.4)]),
        (-7.6, [(0.7, -1.3), (2.2, -1.3), (1.86, -2.18), (0.8, -2.18)])], cx)  # fmt: skip
    k.spine("Thrust frame", IRON, [
        (z, [(0.7, t), (1.75, t), (2.3, 0.93), (1.86, 0.02), (1.86, -0.1), (2.32, -1.05), (1.7, -1.9), (0.7, -1.6)])
        for z, t in ((-4.0, 1.5), (-5.4, 1.9), (-7.6, 1.9))], cx)  # fmt: skip
    for s in (-1, 1):
        for y in (0.94, -1.05):
            x = cx + s * 1.28
            k.group = "Engine cowls"
            k.lathe(BLUE if not royal else IRON, (x, y, 0), "z", [(-9.78, 0.84), (-9.0, 0.96), (-7.6, 1.06), (-6.4, 1.0)], 24, loop=False)
            k.lathe(DARK, (x, y, 0), "z", [(-10.26, 0.42), (-9.7, 0.78)], 24, loop=False)
            if k.fine:
                for z, r in ((-9.7, 0.88), (-8.9, 0.99), (-7.7, 1.08)):
                    k.ring(DARK, (x, y, z), r, r * 0.8, 0.07, count=24)
                for i in range(12):
                    a = tau * i / 12
                    k.beam(IRON, (x + 0.99 * cos(a), y + 0.99 * sin(a), -8.8), (x + 1.07 * cos(a), y + 1.07 * sin(a), -7.8), 0.16, 0.06)
            k.nozzle("Main engines", x, y, -11.76, 0.83, 1.56, 1.02, 0.5, 0.94)
    for s in (-1, 1):
        k.beacon(cx + s * 2.3, 2.14, -7.4, 0.09)
    if not royal:
        k.pair("Tail pennants", HULL, [
            (-14.3, [(2.2, 2.83), (2.3, 2.7), (2.28, 2.6), (2.2, 2.62)]),
            (-14.06, [(2.2, 2.8), (2.62, 2.24), (2.58, 2.19), (2.2, 2.55)]),
            (-11.3, [(2.2, 2.48), (3.16, 1.78), (3.12, 1.7), (2.2, 2.2)]),
            (-10.84, [(2.2, 2.42), (3.16, 1.77), (3.12, 1.68), (2.2, 2.12)])], cx, pitch=0.8)  # fmt: skip
        k.bar("Pennant spars", DARK, (cx + 2.2, 2.0, -11.2), (cx + 2.36, 2.2, -10.2))
        k.bar("Pennant spars", DARK, (cx - 2.36, 2.0, -11.2), (cx - 2.2, 2.2, -10.2))
        k.pair("Ventral fins", HULL, [
            (-4.3, [(4.2, -0.82), (4.52, -0.86), (4.5, -0.98), (4.2, -1.0)]),
            (-5.4, [(3.0, -1.02), (4.56, -1.1), (4.52, -1.18), (3.0, -1.38)]),
            (-6.0, [(2.46, -1.34), (4.36, -1.38), (4.32, -1.46), (2.5, -1.86)]),
            (-9.36, [(2.6, -2.2), (3.62, -2.24), (3.58, -2.32), (2.62, -2.46)]),
            (-9.86, [(2.64, -2.48), (2.8, -2.48), (2.8, -2.58), (2.66, -2.6)])], cx, pitch=0.8)  # fmt: skip
        return
    k.spine("Royal crest", HULL, [
        (4.5, [(0.88, 3.55), (1.1, 3.0)]), (0.9, [(0.3, 4.63), (1.1, 2.9)]),
        (-1.8, [(0.24, 4.2), (0.9, 2.8)]), (-3.42, [(0.5, 3.0), (0.8, 2.6)])], cx, {"deck": IRON}, pitch=0.8)  # fmt: skip
    k.spine("Crest boom", BLUE, [
        (0.95, [(0.3, 4.62), (0.36, 4.3)]), (-1.8, [(0.24, 4.76), (0.26, 4.05)]),
        (-3.98, [(0.2, 4.88), (0.2, 4.42)]), (-4.64, [(0.16, 4.58), (0.16, 4.52)])], cx, pitch=0.8)  # fmt: skip
    k.solid("Crest glazing", "Glass", *[[(cx + a * w, y + d, z) for a, d in ((-1, -0.06), (1, -0.06), (1, 0.06), (-1, 0.06))]
            for z, y, w in ((3.9, 3.74, 0.42), (1.6, 4.42, 0.2))])  # fmt: skip
    # Forward intake cheeks: raked mouths with hazard slats.
    k.pair("Intake cheeks", HULL, [
        (8.38, [(3.3, 0.27, 0.72), (5.27, 0, 0.72), (5.26, -0.7, 0.1), (4.63, -2.04, -0.74), (3.5, -2.02, -0.74)]),
        (3.5, [(4.2, 0.18), (5.26, 0), (5.26, -0.76), (4.9, -1.06), (4.2, -1.0)]),
        (2.4, [(4.5, 0.1), (5.27, 0), (5.27, -0.7), (5.2, -0.74), (4.5, -0.84)])], cx, ends=False)  # fmt: skip
    for s in (-1, 1):
        k.group = "Royal piping"
        for a, b in (((5.2, 0.03, 9.0), (5.2, 0.03, 2.6)), ((1.46, 1.36, 8.9), (1.48, 2.92, 4.9)),
                     ((1.48, 3.1, 4.4), (1.48, 2.34, -3.2)), ((0.9, 3.56, 4.4), (0.32, 4.62, 0.95)),
                     ((1.4, 0.75, 8.9), (1.48, 1.9, 4.2))):  # fmt: skip
            k.beam(BLUE, (cx + s * a[0], *a[1:]), (cx + s * b[0], *b[1:]), 0.09, 0.22)
    k.windows("Cheek ports", (cx + 5.28, -0.4, 7.4), (cx + 5.28, -0.4, 3.9), (cx + 5.28, -0.6, 7.4), 1, 9, (1, 0, 0), 1, "Glass")
    k.windows("Cheek ports port", (cx - 5.28, -0.4, 7.4), (cx - 5.28, -0.4, 3.9), (cx - 5.28, -0.6, 7.4), 1, 9, (-1, 0, 0), 1, "Glass")
    for s in (-1, 1):
        corner = [np.array((cx + s * x, y, z)) for x, y, z in ((3.42, 0.1, 9.05), (5.14, -0.1, 9.02), (4.56, -1.9, 7.72), (3.58, -1.88, 7.74))]
        out = np.array([0, -0.55, 0.83]) * 0.05
        k.group = "Intake mouths"
        k.loft(DARK, [[tuple(p - out) for p in corner], [tuple(p + out) for p in corner]])
        # Amber chevrons, clipped to the tapering mouth.
        for i in range(5):
            t = 0.04 + i * 0.19
            left = [corner[0] + (corner[3] - corner[0]) * f for f in (t + 0.12, t + 0.2)]
            right = [corner[1] + (corner[2] - corner[1]) * f for f in (max(t - 0.02, 0.01), t + 0.06)]
            quad = [left[0], right[0], right[1], left[1]]
            k.loft(GOLD, [[tuple(p) for p in quad], [tuple(p + out * 2.2) for p in quad]])
    k.spine("Ventral rudder", HULL, [
        (0.4, [(0.86, -3.2), (0.9, -3.76)]), (-0.4, [(0.86, -3.0), (0.9, -3.8)]),
        (-5.45, [(0.64, -2.3), (0.68, -3.82)]), (-9.98, [(0.36, -3.24), (0.46, -3.85)]),
        (-10.52, [(0.33, -3.34), (0.34, -3.44)])], 0.1, {"keel": BLUE}, pitch=0.8)  # fmt: skip


def yacht(k):
    saucer(k, True)


def liner(k):
    saucer(k, False)


def pod(k):
    """Escape pod: three armoured bands on a ribbed pressure hull."""
    k.spine("Pressure hull", DARK, [
        (2.3, [(0.62, 1.34), (1.42, 0.1), (0.76, -1.15), (0.68, -1.88)]),
        (-0.4, [(0.88, 1.66), (1.7, 0.17), (0.9, -1.2), (0.8, -1.89)]),
        (-3.6, [(0.9, 1.6), (1.74, 0.18), (0.95, -1.2), (0.84, -1.89 + 0.42)])], clad=False)  # fmt: skip
    if k.fine:
        for z in np.arange(2.2, -3.1, -0.13):
            w = np.interp(z, [-0.4, 2.3], [1.0, 0.82])
            k.spine("Pressure ribs", IRON, [(e, [(0.89 * w, 1.69 * w), (1.73 * w + 0.02, 0.17), (0.92 * w, -1.2), (0.82 * w, -1.7)])
                                            for e in (z, z - 0.05)], clad=False)  # fmt: skip
    k.spine(
        "Flight cabin",
        HULL,
        [
            (4.84, [(0.6, 0.02), (0.63, 0.012), (0.645, 0.006), (0.65, 0), (0.645, -0.012), (0.63, -0.024), (0.6, -0.03)]),
            (3.58, [(0.46, 1.33), (0.74, 1.1), (0.92, 1.02), (1.46, 0.16), (1.46, 0), (0.78, -1.42), (0.65, -1.5)]),
            (2.3, [(0.46, 1.85), (0.74, 1.6), (0.93, 1.5), (1.67, 0.22), (1.67, 0), (0.93, -1.64), (0.72, -1.89)]),
        ],
        0,
        {3: RED, "keel": RED, 5: RED},
        ends=False,
    )  # fmt: skip
    k.spine("Dorsal duct", HULL, [
        (2.34, [(0.46, 1.86), (0.74, 1.56), (0.7, 1.3)]), (1.34, [(0.46, 1.98), (0.76, 1.6), (0.8, 1.3)]),
        (1.0, [(0.62, 1.82), (0.8, 1.6), (0.84, 1.3)])], pitch=0.8)  # fmt: skip
    k.slats("Dorsal duct grille", DARK, (-0.3, 1.88, 1.5), (0.3, 1.97, 2.1), 6, "z")

    def screen(z, w, lift):
        y = np.interp(z, [2.3, 3.58, 4.84], [1.85, 1.33, 0.02])
        return [(a * w, y + d, z) for a, d in ((-1, -0.04), (1, -0.04), (1, lift), (-1, lift))]

    k.solid("Windscreen", "Glass", screen(2.45, 0.34, 0.035), screen(3.54, 0.36, 0.035))
    k.solid("Windscreen", "Glass", screen(3.64, 0.36, 0.035), screen(4.3, 0.42, 0.04))
    k.group = "Windscreen frame"
    for s in (-1, 1):
        for (z0, w0), (z1, w1) in (((2.4, 0.39), (3.56, 0.41)), ((3.56, 0.41), (4.36, 0.48))):
            a, b = (np.interp(z, [2.3, 3.58, 4.84], [1.85, 1.33, 0.02]) + 0.02 for z in (z0, z1))
            k.beam(TRIM, (s * w0, a, z0), (s * w1, b, z1), 0.07, 0.07)
        # Side lights follow the raked cheek.
        for d, paint, f in ((0.0, TRIM, 1.0), (0.035, "Glass", 0.84)):
            tri = np.array([(1.0, 1.32, 2.42), (1.56, 0.44, 2.42), (1.18, 0.66, 3.62), (0.98, 0.96, 3.5)])
            mid = tri.mean(0)
            tri = mid + (tri - mid) * f
            k.solid("Side lights", paint, *[[(s * (x + e), y + e * 0.55, z + e * 0.2) for x, y, z in tri] for e in (d - 0.05, d + 0.045)])
        k.bar("Side marks", RED, (s * 1.43 - 0.05, 0.22, 3.0), (s * 1.43 + 0.05, 0.36, 3.2))
    k.bar("Boarding lamps", DARK, (-0.36, -0.62, 4.05), (0.36, -0.4, 4.3))
    k.bar("Boarding lamps", "Signal", (-0.28, -0.58, 4.22), (-0.06, -0.46, 4.36))
    k.bar("Boarding lamps", "Signal", (0.06, -0.58, 4.22), (0.28, -0.46, 4.36))

    k.spine(
        "Forward band",
        HULL,
        [
            (1.66, [(0.73, 1.7), (0.95, 1.56), (1.72, 0.26), (1.72, 0), (1.2, -1.02), (0.94, -1.28)]),
            (0.8, [(0.82, 1.84), (1.05, 1.7), (1.9, 0.29, -0.1), (1.9, 0.02, -0.1), (1.3, -1.02), (0.94, -1.3)]),
            (-0.1, [(0.92, 2.0), (1.16, 1.86), (2.1, 0.32, -0.77), (2.1, 0.04, -0.77), (1.43, -1.02), (0.94, -1.36)]),
        ],
        ends=False,
    )  # fmt: skip
    k.spine(
        "Centre band",
        HULL,
        [
            (-0.37, [(0.94, 1.985), (1.18, 1.85), (2.12, 0.32, -0.83), (2.12, 0.04, -0.83), (1.43, -1.02), (0.92, -1.28)]),
            (-2.33, [(0.94, 1.985), (1.18, 1.85), (2.07, 0.32, -0.29), (2.07, 0.05, -0.29), (1.43, -0.94), (0.92, -1.18)]),
        ],
        0,
        {2: RED},
        ends=False,
    )  # fmt: skip
    # Hollow tail cowl, open around the engine cluster.
    fore = [(0.92, 1.99), (1.17, 1.85), (2.04, 0.3, -0.1), (2.04, 0.05, -0.1), (1.15, -1.46, 0.1), (0.87, -1.66, 0.15)]
    aft = [(0.92, 1.67, 0.1), (1.0, 1.4, -0.24), (1.94, 0.3, 1.1), (1.93, 0.05, 1.24), (1.15, -1.45, 1.7), (0.87, -1.8, 1.9)]

    def cowl(half, z, f):
        ring = [(x, y, z + (d[0] if d else 0)) for x, y, *d in half]
        ring += [(-x, y, w) for x, y, w in ring[::-1]]
        return [(x * f, 0.1 + (y - 0.1) * f, w) for x, y, w in ring]

    k.group = "Tail cowl"
    k.loft(HULL, [cowl(fore, -2.93, 1), cowl(aft, -5.0, 1), cowl(aft, -5.0, 0.88), cowl(fore, -2.93, 0.86)], loop=True)
    outer = [np.array(cowl(half, z, 1.0)) for half, z in ((fore, -2.93), (aft, -5.0))]
    for i in range(len(outer[0])):
        j = (i + 1) % len(outer[0])
        side = min(i, 10 - i)
        a, b = outer
        if k.fine:
            k.rng.seed(f"cowl{side}")
            # Red follows the swept trailing half of each flank.
            for lo, hi, paint in ((0, 0.42, HULL), (0.42, 1, RED if 1 <= side <= 4 else HULL)):
                quad = np.array([b[i] + (a[i] - b[i]) * (1 - hi), b[j] + (a[j] - b[j]) * (1 - hi),
                                 b[i] + (a[i] - b[i]) * (1 - lo), b[j] + (a[j] - b[j]) * (1 - lo)])  # fmt: skip
                k.clad(quad, -1, paint, k.pitch)
        elif 1 <= side <= 4:
            quad = [a[i] + (b[i] - a[i]) * 0.42, a[j] + (b[j] - a[j]) * 0.42, b[j], b[i]]
            out = np.array([np.sign(a[i][0] + a[j][0]) * 0.02, 0.0, 0.0])
            k.loft(RED, [[tuple(p - out) for p in quad], [tuple(p + out) for p in quad]])
    k.slats("Cowl intake", DARK, (-0.62, 1.7, -4.7), (0.62, 1.82, -3.3), 9, "x", 0.35)
    k.group = "Engine bulkhead"
    k.bar("Engine bulkhead", DARK, (-1.3, -1.2, -3.64), (1.3, 1.2, -3.3))
    for x, y in ((0, 0.43), (0.64, -0.69), (-0.64, -0.69)):
        k.nozzle("Engines", x, y, -4.58, 0.47, 1.0, 1.0, 1.12, 0.94, cowl=IRON)

    # Hazard panel on the roof and the starboard airlock.
    k.bar("Hazard panel", DARK, (-0.72, 1.97, -2.14), (0.72, 2.025, -0.56))
    k.group = "Hazard panel"
    for i in range(6):
        x = -0.98 + i * 0.27
        a, b = max(-0.64, x), min(0.64, x + 0.5)
        k.beam(GOLD, (a, 2.03, -2.08 + 1.44 * max(0, (a - x) / 0.5)), (b, 2.03, -2.08 + 1.44 * min(1, (b - x) / 0.5)), 0.03, 0.13)
    lock = [
        (1.95, [(1.82, 1.7), (3.06, 1.43), (3.07, 0.4), (3.07, -0.1), (3.06, -0.64), (1.82, -0.87)]),
        (1.0, [(1.36, 1.77), (3.06, 1.48), (3.07, 0.4), (3.07, -0.1), (3.06, -0.64), (1.36, -0.93)]),
        (-0.1, [(0.96, 1.98), (3.06, 1.53), (3.07, 0.33, -0.3), (3.07, 0.02, -0.3), (3.06, -0.64), (1.44, -1.02)]),
        (-0.84, [(1.6, 0.6), (2.06, 0.5), (2.12, 0.33), (2.12, 0.03), (2.06, -0.1), (1.6, -0.2)]),
    ]
    k.pair("Airlock", HULL, lock, sides=(1,), ends=False)
    k.group = "Airlock mechanism"
    k.box(DARK, (2.5, 0.42, 1.95), (0.98, 1.98, 0.06))
    for i in range(9):
        k.box(RUST if i % 3 == 0 else IRON, (2.42 + 0.1 * (i % 2), -0.42 + i * 0.21, 1.99), (0.72 - 0.16 * (i % 3), 0.09, 0.06))
    if k.fine:
        for x in (2.12, 2.36, 2.62, 2.86):
            k.beam(IRON, (x, -0.5, 2.02), (x, 1.32, 2.02), 0.05, 0.05)
    k.group = "Airlock door"
    door = [(-0.42, 0.72), (0.42, 0.72), (0.6, 0.4), (0.6, -0.4), (0.42, -0.72), (-0.42, -0.72), (-0.6, -0.4), (-0.6, 0.4)]

    def panel(f, lo, hi, paint):
        k.loft(paint, [[(x, 0.42 + b * f, 0.98 + a * f * 0.92) for a, b in door] for x in (lo, hi)])

    panel(1.0, 3.04, 3.085, DARK)
    if k.fine:
        for i, (a, b) in enumerate(zip(door, door[1:] + door[:1])):
            for t in (0.05, 0.4, 0.75):
                p, q = (tuple(a[n] + (b[n] - a[n]) * v for n in (0, 1)) for v in (t, t + 0.2))
                k.beam(GOLD, (3.09, 0.42 + p[1] * 0.92, 0.98 + p[0] * 0.85), (3.09, 0.42 + q[1] * 0.92, 0.98 + q[0] * 0.85), 0.03, 0.1)
    else:
        panel(0.94, 3.05, 3.09, GOLD)
    panel(0.76, 3.05, 3.105, HULL)
    k.beam(IRON, (3.12, 0.12, 0.98), (3.12, 0.72, 0.98), 0.06, 0.1)
    k.beam(IRON, (3.12, 0.42, 0.7), (3.12, 0.42, 1.26), 0.06, 0.1)

    for s in (-1, 1):
        k.group = "Coolant bottles"
        k.lathe(RED, (s * 1.05, -2.1, 0), "z", [(-1.12, 0.04), (-1.02, 0.2), (-0.74, 0.27), (1.82, 0.27), (2.08, 0.2), (2.17, 0.04)], 20, loop=False)
        for z in (-0.35, 0.1, 0.62, 1.14, 1.5):
            k.ring(IRON, (s * 1.05, -2.1, z), 0.3, 0.2, 0.06, count=20)
        clamp = [(0.3, -1.88), (0.84, -1.38), (1.5, -1.98), (1.59, -2.26), (1.2, -2.64), (0.88, -2.5)]
        for z0, z1 in ((1.6, 1.84), (-0.75, -0.5)):
            k.solid("Bottle clamps", IRON, *[[(s * x, y, z) for x, y in clamp] for z in (z0, z1)])
        k.solid("Bottle rack", HULL, *[[(s * x, y, z) for x, y in ((0.78, -1.36), (1.26, -1.72), (1.14, -1.9), (0.62, -1.84))] for z in (-0.6, 1.7)])
        k.beam(IRON, (s * 0.8, -1.62, -2.52), (s * 1.34, -2.16, -2.52), 0.42, 0.24)
        k.bar("Fin hinges", DARK, (s * 1.22 - 0.16, -2.24, -3.1), (s * 1.22 + 0.16, -2.02, -2.02))
    for s in (-1, 1):
        k.beacon(s * 0.75, 1.99, -3.4, 0.05)
    k.fin("Landing fins", HULL, ((1.3, -2.1, -1.76), (1.3, -2.12, -3.35)), ((3.15, -3.56, -2.64), (3.15, -3.56, -3.3)), 0.24, edge=RED)


SHAPES = {
    "star_patrol_capital": capital,
    "valiant_fighter": valiant,
    "armon_patroli": armon,
    "bora_leviathan": leviathan,
    "shuttle_medium": liner,
    "baronial_shuttle": yacht,
    "shuttle_small": pod,
}
# Occasional plates in a second finish break up each base coat.
BLENDS = {
    "star_patrol_capital": {HULL: ((IRON, 0.05),), IRON: ((HULL, 0.06), (DARK, 0.2))},
    "valiant_fighter": {IRON: ((RUST, 0.24), (HULL, 0.06)), HULL: ((IRON, 0.12),), RUST: ((IRON, 0.2),),
                        GOLD: ((RUST, 0.12),)},
    "armon_patroli": {HULL: ((IRON, 0.05),), IRON: ((DARK, 0.16),)},
    "bora_leviathan": {IRON: ((RUST, 0.26), (HULL, 0.1)), RUST: ((IRON, 0.22), (HULL, 0.05)), HULL: ((IRON, 0.2),)},
    "shuttle_medium": {HULL: ((BLUE, 0.04),), BLUE: ((IRON, 0.12),), IRON: ((BLUE, 0.2),)},
    "baronial_shuttle": {HULL: ((IRON, 0.05),), IRON: ((HULL, 0.12),)},
    "shuttle_small": {HULL: ((IRON, 0.03),)},
}  # fmt: skip


def build(key, parts, fine):
    kit = Slip(fine, FLEET[key][2], BLENDS[key])
    SHAPES[key](kit)
    kit.emplace(parts)
    return mounts.finish_hull(kit, key, parts)


# Finish: display colour, stain colour, metallic, roughness, stain cover, map size.
COATS = {
    "star_patrol_capital": {
        HULL: ("948e85", "51473d", 0.34, 0.54, 0.44, 1024), IRON: ("585a5c", "2d2b2a", 0.72, 0.46, 0.4, 1024),
        BLUE: ("31468f", "26304f", 0.36, 0.44, 0.3, 1024), COPPER: ("7a3d2a", "2e1b16", 0.6, 0.5, 0.45, 512),
        GOLD: ("c9a02c", "6b5320", 0.5, 0.42, 0.25, 512),
    },
    "valiant_fighter": {
        IRON: ("595658", "46301f", 0.7, 0.48, 0.55, 1024), HULL: ("83868a", "57402f", 0.62, 0.42, 0.42, 1024),
        RUST: ("5c4638", "2b211e", 0.55, 0.58, 0.5, 1024), GOLD: ("a78a22", "4d3a20", 0.45, 0.5, 0.45, 512),
    },
    "armon_patroli": {
        HULL: ("77754f", "38402f", 0.36, 0.56, 0.45, 1024), IRON: ("373b43", "1d2025", 0.7, 0.42, 0.4, 1024),
        RED: ("a5492e", "4e2a1e", 0.4, 0.5, 0.35, 512),
    },
    "bora_leviathan": {
        IRON: ("605d5e", "46301f", 0.72, 0.46, 0.5, 1024), RUST: ("664a39", "2d211c", 0.55, 0.56, 0.5, 1024),
        HULL: ("93969a", "5e4938", 0.7, 0.4, 0.36, 1024), GOLD: ("bb921f", "4f3a1c", 0.45, 0.5, 0.4, 512),
    },
    "shuttle_medium": {
        HULL: ("a2a1a4", "66676d", 0.3, 0.4, 0.28, 1024), BLUE: ("50566a", "2d3142", 0.55, 0.42, 0.36, 1024),
        IRON: ("7b808b", "3f434c", 0.72, 0.38, 0.34, 1024), RED: ("a5383f", "5b2529", 0.34, 0.4, 0.25, 512),
    },
    "baronial_shuttle": {
        HULL: ("9c9b99", "5f5e5d", 0.4, 0.38, 0.28, 1024), IRON: ("636b74", "343a42", 0.7, 0.4, 0.36, 1024),
        BLUE: ("4674ab", "2f4668", 0.42, 0.34, 0.24, 1024), GOLD: ("cf861f", "5e3a16", 0.42, 0.42, 0.35, 512),
    },
    "shuttle_small": {
        HULL: ("d3d5d6", "8d8f92", 0.18, 0.4, 0.26, 1024), RED: ("a3323a", "5a2025", 0.26, 0.42, 0.26, 1024),
        IRON: ("767c83", "3a3d42", 0.74, 0.4, 0.36, 1024), GOLD: ("e3ba1c", "7a6320", 0.3, 0.42, 0.25, 512),
        RUST: ("7d4d2c", "2f211b", 0.6, 0.5, 0.45, 512),
    },
}  # fmt: skip
LAMPS = {
    "star_patrol_capital": ("cfe4ff", 6, "ff3d0c", 0.9),
    "valiant_fighter": ("14e04e", 1.7, "ffe9bd", 3.4),
    "armon_patroli": ("ffb067", 1.4, "f6f0dc", 3.4),
    "bora_leviathan": ("ff8a3a", 0.7, "ffc572", 3),
    "shuttle_medium": ("9fd4ff", 4, "ffe0a0", 3),
    "baronial_shuttle": ("9fd4ff", 4, "ffe0a0", 3),
    "shuttle_small": ("a8dcff", 4, "ffd890", 3),
}


def plating(size, seed, colour, stain, metal, rough, cover):
    """Periodic armour map: split plates, seams, rivets, soot and dragged streaks."""
    from tools.studio.finishes import rgb

    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * size, np.fft.rfftfreq(size) * size, indexing="ij")

    def noise(scale, power, sx=1.0, sy=1.0):
        reach = np.hypot(fx * sx, fy * sy)
        gain = np.where(reach < scale, 0, 1 / np.maximum(reach, 1) ** power)
        field = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(size, size))) * gain, s=(size, size))
        return (field - field.mean()) / field.std()

    unit = size // 64
    tone = np.ones((size, size))
    seam = np.zeros((size, size))
    lustre = np.zeros((size, size))
    stack = [(0, 0, 64, 64)]
    while stack:
        x, y, w, h = stack.pop()
        if (w > 20 or h > 20 or (max(w, h) > 5 and rng.random() < 0.66)) and max(w, h) > 4:
            if w > h:
                cut = int(rng.integers(max(2, w // 4), w - max(2, w // 4) + 1))
                stack += [(x, y, cut, h), (x + cut, y, w - cut, h)]
            else:
                cut = int(rng.integers(max(2, h // 4), h - max(2, h // 4) + 1))
                stack += [(x, y, w, cut), (x, y + cut, w, h - cut)]
            continue
        box = np.s_[y * unit : (y + h) * unit, x * unit : (x + w) * unit]
        cell = tone[box]
        cell *= rng.uniform(0.85, 1.12)
        lustre[box] = rng.uniform(-0.07, 0.07)
        roll = rng.random()
        if roll < 0.13:
            cell[(np.arange(cell.shape[0]) // max(1, unit // 3)) % 3 == 0] *= 0.62
        elif roll < 0.21:
            cell[:, (np.arange(cell.shape[1]) // max(1, unit // 3)) % 3 == 0] *= 0.66
        elif roll < 0.4 and min(cell.shape) > 3 * unit:
            inset = unit
            cell[inset:-inset, inset : inset + 1] *= 0.55
            cell[inset:-inset, -inset - 1 : -inset] *= 0.55
            cell[inset : inset + 1, inset:-inset] *= 0.55
            cell[-inset - 1 : -inset, inset:-inset] *= 0.55
        edge = max(1, size // 512)
        seam[box][:edge] = seam[box][:, :edge] = 1
        cell[edge : 2 * edge] *= 1.17
        cell[:, edge : 2 * edge] *= 1.12
        if min(cell.shape) > 2 * unit:
            gap = max(3, unit // 2)
            for row in (gap, cell.shape[0] - gap):
                cell[row - 1 : row + 1, gap::unit] *= 0.6
    soot = noise(2, 1.5) * 0.6 + noise(3, 1.2, 1, 6) * 0.7 + noise(4, 1.2, 7, 1) * 0.35
    wear = np.clip((soot + 2.2 * cover - 1.0) * 0.55, 0, 1) * min(1, cover * 2)
    chips = np.clip(noise(22, 0.9) + 0.5 * noise(6, 1.4) + 0.9 * seam - 2.35, 0, 0.8)
    grain = noise(60, 0.3)
    base = np.array(rgb(colour)) * (tone * (1 + 0.035 * grain + 0.05 * soot.clip(-2, 2)))[:, :, None]
    base = base * (1 - wear[:, :, None]) + np.array(rgb(stain)) * wear[:, :, None]
    bright = np.array(rgb(colour)) * 0.55 + 0.32
    base = base * (1 - chips[:, :, None]) + bright * chips[:, :, None]
    base *= (1 - 0.62 * seam)[:, :, None]
    surface = np.stack(
        [
            np.ones_like(tone),
            np.clip(rough + lustre + 0.2 * wear - 0.12 * chips + 0.025 * grain + 0.12 * seam, 0.12, 0.95),
            np.clip(metal - 0.3 * wear + 0.35 * chips, 0, 1),
        ],
        2,
    )
    return base, surface


def dress(materials, key):
    import bpy
    from tools.studio.capital import lamp
    from tools.studio.finishes import linear, rgb, texture

    for index, (name, (colour, stain, metal, rough, cover, size)) in enumerate(COATS[key].items()):
        mat = materials[name]
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        for node in [n for n in nodes if n.type not in ("BSDF_PRINCIPLED", "OUTPUT_MATERIAL")]:
            nodes.remove(node)
        shader = nodes["Principled BSDF"]
        albedo, surface = plating(size, 2150 + 17 * index + len(key), colour, stain, metal, rough, cover)
        diffuse = nodes.new("ShaderNodeTexImage")
        diffuse.image = texture(name + " plating", albedo)
        links.new(diffuse.outputs[0], shader.inputs["Base Color"])
        packed = nodes.new("ShaderNodeTexImage")
        packed.image = texture(name + " surface", surface[::2, ::2], color=False)
        split = nodes.new("ShaderNodeSeparateColor")
        links.new(packed.outputs[0], split.inputs[0])
        links.new(split.outputs[1], shader.inputs["Roughness"])
        links.new(split.outputs[2], shader.inputs["Metallic"])
        mat.diffuse_color = (*linear(rgb(colour)), 1)
    shader = materials[DARK].node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*linear(rgb("1d1f22")), 1)
    shader.inputs["Roughness"].default_value = 0.5
    drive, power, signal, glow = LAMPS[key]
    lamp(materials["Drive"], drive, power)
    lamp(materials["Signal"], signal, glow)
    for image in list(bpy.data.images):
        if not image.users:
            bpy.data.images.remove(image)


def pack(spec, directory, stats):
    """Full-size maps and one binary scale for both levels inside the +/-32 frame."""
    from tools.glide import model, registry

    return registry._fit_positions(model.encode(spec, directory, stats), stats)


def worker(key, mode):
    import bpy
    from tools.studio import author, contract, ocf_starbases_b as base

    with probe.retail() as entries:
        parts = reference(entries, key, mode == "stock")
    ref = probe.triangles(parts)
    if mode in ("stock", "study"):
        if mode == "stock":
            probe.preview(parts)
        else:
            bpy.ops.wm.open_mainfile(filepath=str(folder(key) / "source.blend"), use_scripts=False)
        for view, direction in probe.VIEWS.items():
            if mode == "study" and view == "hero":
                continue  # The published plate uses this camera.
            base.render(base.stage(ref, direction, 1280, 24), PRIVATE / f"21e_{key}_{mode}_{view}.png")
        return
    design = contract.read_design(ROOT / "art" / (key + ".json"))
    tile = 9.5 * FLEET[key][2]
    author.make_source(
        design,
        lambda fine: build(key, parts, fine),
        {m: 1 / tile for m in design["required_materials"]},
        lambda materials: dress(materials, key),
    )
    scene = base.stage(ref, probe.VIEWS["hero"], 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder(key) / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(design, level, folder(key) / (level + ".glb"))
    if mode == "draft":
        base.render(base.stage(ref, probe.VIEWS["hero"], 1920, 16), PRIVATE / f"21e_{key}_draft.png")
    else:
        for name in ("near", "far"):
            group = bpy.data.collections[name]
            group.hide_render = group.hide_viewport = name == "far"
        base.render(scene, folder(key) / "review.png")


def run(key, mode):
    import subprocess
    from tools.studio import ocf_starbases_b as base, scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    with (PRIVATE / f"21e_{key}_{mode}.log").open("w") as log:
        subprocess.run(
            [scrub.blender_path(), "-b", "--factory-startup", "--disable-autoexec", "--python-exit-code", "1",
             "--python", __file__, "--", key, mode],
            stdout=log, stderr=subprocess.STDOUT, check=True,
        )  # fmt: skip
    if mode in ("build", "draft"):
        scrub.clean(folder(key) / "source.blend")
    if mode == "build":
        base.clean_review(folder(key) / "review.png")


def survey(key):
    """Silhouette overlap for both levels against the local assembly."""
    with probe.retail() as entries:
        ref = probe.triangles(reference(entries, key))
    return {n: probe.scores(ref, probe.glb_triangles(folder(key) / (n + ".glb"))) for n in ("near", "far")}


def sheet():
    """Hero pair at full width, then front, side and top pairs for each vessel."""
    from PIL import Image, ImageDraw, ImageFont

    wide, small = (1536, 864), (512, 288)
    row = 96 + wide[1] + 44 + small[1] + 30
    canvas = Image.new("RGB", (2 * wide[0], 130 + len(FLEET) * row), "#0a101a")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, value, size, color="#c5d5e4"):
        draw.text((x, y), value, font=ImageFont.truetype("arial.ttf", size), fill=color)

    def place(path, x, y, size):
        with Image.open(path) as image:
            canvas.paste(image.convert("RGB").resize(size, Image.Resampling.LANCZOS), (x, y))

    label(32, 34, "DECODED RETAIL", 48, "#edc68f")
    label(wide[0] + 32, 34, "4K REMASTER", 48, "#91d7ee")
    for i, key in enumerate(FLEET):
        y = 130 + i * row
        levels = survey(key)
        print(key, levels, flush=True)
        draw.rectangle((0, y, 2 * wide[0], y + 95), fill="#192738")
        label(32, y + 25, f"{key.replace('_', ' ').upper()}   {FLEET[key][1]}", 38)
        for n, (level, scores) in enumerate(levels.items()):
            text = "   ".join(f"{view.upper()} {score:.3f}" for view, score in scores.items())
            label(wide[0] + 32, y + 8 + 42 * n, f"{level.upper():5}  {text}", 32, "#92ecc2")
        for side, mode in enumerate(("stock", "study")):
            x = side * wide[0]
            hero = folder(key) / "review.png" if side else PRIVATE / f"21e_{key}_stock_hero.png"
            place(hero, x, y + 96, wide)
            for n, view in enumerate(("front", "side", "top")):
                label(x + n * small[0] + 16, y + 100 + wide[1], view.upper(), 26)
                place(PRIVATE / f"21e_{key}_{mode}_{view}.png", x + n * small[0], y + 140 + wide[1], small)
    canvas.save(SHEET)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("ships", nargs="*")
    args = parser.parse_args()
    for key in args.ships or FLEET:
        if key not in FLEET:
            parser.error(key)
        if args.compare:
            run(key, "stock")
            run(key, "study")
        else:
            run(key, "draft" if args.draft else "build")
    if args.compare:
        sheet()


if __name__ == "__main__":
    if "--" in sys.argv:
        worker(*sys.argv[-2:])
    else:
        main()
