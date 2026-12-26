"""Framing and panel hardware shared by the heavy cabins.

Pillars and hoops are ruled bands between two traced edges. Consoles are flat
decks with their own drawing units, so a layout keeps its place on a sloping
face. Both work with the slabs and frames of the forward cabin.
"""

from math import ceil, cos, pi, sin

from mathutils import Vector

from tools.studio.cabin import COLORS, PIXEL, cut, finish, frame, lamp, loft, oval, point, slab, tube


def eye(x, y, d, scale=1.0):
    """A traced point in the 640 by 480 view at a chosen depth."""
    return Vector(point(x, y, d)) * scale


def flip(points, axis):
    """Reflect camera-space points across a vertical line in the view."""
    shift = (2 * axis - 640) / 686.21
    return [Vector((-p.x - shift * p.z, p.y, p.z)) for p in points]


class Deck:
    """A flat face pinned at three ((u, v), position) pairs."""

    def __init__(self, *pins):
        (a, p), (b, q), (c, r) = pins
        e, f, g, h = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
        size = e * h - f * g
        q, r = q - p, r - p
        self.across = (q * h - r * f) / size
        self.down = (r * e - q * g) / size
        self.origin = p - self.across * a[0] - self.down * a[1]
        self.normal = self.across.cross(self.down).normalized()
        if self.normal.dot(p) > 0:
            self.normal.negate()

    def at(self, u, v, lift=0.0):
        return self.origin + self.across * u + self.down * v + self.normal * lift * PIXEL


class Band:
    """A ruled face between two edges with the same number of points.

    The first coordinate runs along the edges, the second from edge to edge.
    """

    def __init__(self, first, second):
        self.edges = [[Vector(p) for p in edge] for edge in (first, second)]
        self.last = len(first) - 1
        # Settle the facing once. A band seen edge-on must not flip partway.
        self.facing = 1
        if sum(self.normal(i / 8, 0.5).dot(self.flat(i / 8, 0.5).normalized()) for i in range(9)) > 0:
            self.facing = -1

    def flat(self, s, t):
        i = min(max(int(s * self.last), 0), self.last - 1)
        k = s * self.last - i
        a, b = (edge[i].lerp(edge[i + 1], k) for edge in self.edges)
        return a.lerp(b, t)

    def normal(self, s, t):
        a = self.flat(min(s + 0.01, 1), t) - self.flat(max(s - 0.01, 0), t)
        return a.cross(self.flat(s, 1) - self.flat(s, 0)).normalized() * self.facing

    def at(self, s, t, lift=0.0):
        return self.flat(s, t) + self.normal(s, t) * lift * PIXEL

    def plate(self, name, material, s0, s1, t0, t1, thick=2.0, width=0.4, lift=0.0):
        # Short steps let plates and their cores follow a twisted face together.
        count = max(1, ceil((s1 - s0) * max(24, self.last * 2)))
        rings = []
        for i in range(count + 1):
            s = s0 + (s1 - s0) * i / count
            rings.append([self.at(s, t, h) for t, h in ((t0, lift), (t1, lift), (t1, lift - thick), (t0, lift - thick))])
        return loft(name, material, rings, width)

    def cover(self, name, material, outline, thick=1.5, width=0.4, lift=1.0):
        rings = [[self.at(*p, h) for p in outline] for h in (lift, lift - thick)]
        return loft(name, material, rings, width)

    def bead(self, name, material, t, radius, s0=0.0, s1=1.0, lift=0.0):
        count = self.last * 4 if self.last > 1 else 1
        return tube(name, material, [self.at(s0 + (s1 - s0) * i / count, t, lift) for i in range(count + 1)], radius)


def stud(face, u, v, r=0.6, lift=0.0, material="Raw steel"):
    """A round head on any face. The radius is in layout pixels at a metre."""
    p = face.at(u, v, lift)
    n = (face.at(u, v, lift + 1) - p).normalized()
    a = (face.at(u + 0.004, v, lift) - p).normalized()
    a = (a - n * a.dot(n)).normalized()
    b = n.cross(a)
    rings = []
    for size, rise in ((1, -0.4), (1, 0.2), (0.78, 0.52), (0.34, 0.68)):
        ring = [(a * cos(k * pi / 6) + b * sin(k * pi / 6)) * r * size * PIXEL for k in range(12)]
        rings.append([p + q + n * rise * r * PIXEL for q in ring])
    return loft("Stud", material, rings)


def plating():
    """Tan, soiled Bora metal with dark service panels and oxide padding."""
    finish("Hide", (0.128, 0.094, 0.064), 0.42, 0.50, 0.85, 0.6)
    finish("Hide dark", (0.088, 0.064, 0.044), 0.42, 0.52, 0.85, 0.55)
    finish("Channel", (0.022, 0.019, 0.015), 0.3, 0.55, 0.5, 0.35)
    finish("Panel", (0.044, 0.037, 0.030), 0.45, 0.48, 0.75, 0.5)
    finish("Key", (0.020, 0.019, 0.018), 0.3, 0.42, 0.4, 0.7)
    finish("Trim", (0.235, 0.215, 0.19), 0.72, 0.42, 0.7, 0.5)
    finish("Bright trim", (0.40, 0.395, 0.38), 0.85, 0.33, 0.55, 0.5)
    finish("Oxide", (0.150, 0.040, 0.007), 0.12, 0.58, 0.75, 0.25)
    finish("Ochre", (0.40, 0.27, 0.022), 0.12, 0.52, 0.8, 0.4)
    finish("Guard red", (0.24, 0.022, 0.012), 0.1, 0.45, 0.6, 0.4)
    finish("Planks", (0.022, 0.025, 0.028), 0.35, 0.55, 0.7, 0.45)
    lamp("Phosphor", (0.20, 0.40, 0.004), 0.17)
    scanned("Phosphor")
    lamp("Trace", (0.34, 0.62, 0.03), 0.16)
    lamp("Pilot yellow", (0.80, 0.62, 0.03), 0.22)
    lamp("Pilot green", (0.08, 0.20, 0.03), 0.10)
    lamp("Pilot red", (0.22, 0.035, 0.025), 0.10)


def scanned(name):
    """Dim the corners of a tube and break its glow into raster lines."""
    tree = COLORS[name].node_tree
    shader = tree.nodes.get("Principled BSDF")
    glow = shader.inputs["Emission Strength"].default_value
    coords = tree.nodes.new("ShaderNodeTexCoord")
    lines = tree.nodes.new("ShaderNodeTexWave")
    lines.bands_direction = "Y"
    lines.inputs["Scale"].default_value = 110
    corner = tree.nodes.new("ShaderNodeAmbientOcclusion")
    corner.samples = 8
    corner.inputs["Distance"].default_value = 0.022
    shade = tree.nodes.new("ShaderNodeMapRange")
    for slot, value in (("From Min", 0.5), ("From Max", 1.0), ("To Min", 0.15), ("To Max", glow)):
        shade.inputs[slot].default_value = value * (glow if slot == "To Min" else 1)
    raster = tree.nodes.new("ShaderNodeMapRange")
    raster.inputs["To Min"].default_value = 0.62
    gain = tree.nodes.new("ShaderNodeMath")
    gain.operation = "MULTIPLY"
    connect = tree.links.new
    connect(coords.outputs["Object"], lines.inputs["Vector"])
    connect(lines.outputs["Fac"], raster.inputs["Value"])
    connect(corner.outputs["AO"], shade.inputs["Value"])
    connect(shade.outputs["Result"], gain.inputs[0])
    connect(raster.outputs["Result"], gain.inputs[1])
    connect(gain.outputs["Value"], shader.inputs["Emission Strength"])


def screw(deck, u, v, r=1.5, lift=0.4):
    slab("Screw seat", "Seal", deck, oval(u, v, r * 1.35, r * 1.35, 20), 0.5, 0, lift + 0.1)
    slab("Screw head", "Bright trim", deck, oval(u, v, r, r, 18), 1, 0.2, lift + 0.7)
    slab("Screw slot", "Well", deck, cut(u - r * 0.75, v - r * 0.14, r * 1.5, r * 0.28, 0.05), 0.2, 0, lift + 0.75)


def seam(deck, *path, material="Trim", size=0.42):
    """A raised trim strip that divides the panels."""
    for a, b in zip(path, path[1:]):
        tube("Trim strip", material, [deck.at(*a, 0.7), deck.at(*b, 0.7)], size)


def recess(deck, outline, screws=()):
    """A darker service plate let into the face."""
    middle = [sum(p[k] for p in outline) / len(outline) for k in (0, 1)]
    rim = []
    for p in outline:
        away = [p[k] - middle[k] for k in (0, 1)]
        size = (away[0] ** 2 + away[1] ** 2) ** 0.5
        rim.append(tuple(p[k] + away[k] / size * 0.9 for k in (0, 1)))
    slab("Plate gap", "Seal", deck, rim, 1, 0, 0.12)
    slab("Service plate", "Panel", deck, outline, 1.2, 0.35, 0.6)
    for p in screws:
        screw(deck, *p)


def keys(deck, u, v, w, h, columns, rows, lift=0.6):
    """Black key block. A rubbed upper edge catches the light on every cap."""
    slab("Key well", "Well", deck, cut(u - 0.7, v - 0.7, w + 1.4, h + 1.4, 0.4), 0.6, 0, lift + 0.1)
    a, b = w / columns, h / rows
    for i in range(columns):
        for j in range(rows):
            x, y = u + a * i + 0.09 * a, v + b * j + 0.09 * b
            slab("Key cap", "Key", deck, cut(x, y, a * 0.82, b * 0.82, 0.25), 1.6, 0.25, lift + 1.5)
            slab(
                "Key edge",
                "Bright trim",
                deck,
                cut(x + 0.1 * a, y + 0.02 * b, a * 0.62, min(0.55, b * 0.14), 0.05),
                0.2,
                0,
                lift + 1.6,
            )


def strip(deck, u, v, w, h):
    """A slim black readout with a rubbed upper lip."""
    slab("Readout body", "Key", deck, cut(u, v, w, h, 0.4), 1.4, 0.3, 1.5)
    slab("Readout lip", "Trim", deck, cut(u, v - 0.2, w, 0.8, 0.1), 0.6, 0.1, 1.9)
    for i in range(5):
        if i != 2:
            slab("Readout mark", "Channel", deck, cut(u + w * (0.1 + 0.17 * i), v + h * 0.45, w * 0.1, h * 0.26, 0.1), 0.2, 0, 1.6)


def tabs(deck, u, v, w, h, count, down=False):
    """A run of pressed steel buttons."""
    for i in range(count):
        if down:
            box = (u, v + h * i / count + 0.35, w, h / count - 0.7)
        else:
            box = (u + w * i / count + 0.35, v, w / count - 0.7, h)
        slab("Steel tab seat", "Seal", deck, cut(box[0] - 0.4, box[1] - 0.4, box[2] + 0.8, box[3] + 0.8, 0.3), 0.6, 0, 0.8)
        slab("Steel tab", "Trim", deck, cut(*box, 0.5), 1.6, 0.35, 2.0)


def monitor(deck, u, v, w, h, rim, picture):
    """A deep steel bezel around a dim phosphor tube."""
    outer = cut(u - rim, v - rim, w + 2 * rim, h + 2 * rim, 0.7)
    inner = cut(u - rim * 0.72, v - rim * 0.72, w + 1.44 * rim, h + 1.44 * rim, 0.5)
    frame("Monitor surround", "Bright trim", deck, outer, inner, 3, 0.35, 2.6)
    slab("Monitor throat", "Well", deck, inner, 1, 0, 0.9)
    lip = cut(u - 0.8, v - 0.8, w + 1.6, h + 1.6, 0.4)
    frame("Tube lip", "Trim", deck, lip, cut(u, v, w, h, 0.4), 1.2, 0.2, 1.7)
    slab("Phosphor tube", "Phosphor", deck, cut(u, v, w, h, 0.4), 0.5, 0, 1.2)

    def trace(path, size=0.24):
        tube("Tube trace", "Trace", [deck.at(u + w * x, v + h * y, 1.3) for x, y in path], size)

    if picture == "sweep":
        # Two bearings over a pair of range circles.
        trace([(0.02, 0.44), (0.98, 0.44)])
        trace([(0.36, 0.03), (0.36, 0.97)])
        trace([(0.62, 0.03), (0.62, 0.97)], 0.16)
        for x, y, r in ((0.55, 0.34, 0.27), (0.66, 0.68, 0.2)):
            k = w / h
            trace([(x + r * cos(i * pi / 16), y + k * r * sin(i * pi / 16)) for i in range(33)], 0.18)
        trace([(0.16, 0.95), (0.8, 0.5)], 0.16)
    else:
        trace([(0.05, 0.06), (0.5, 0.52), (0.95, 0.06)])
        trace([(0.04, 0.70), (0.32, 0.56), (0.68, 0.56), (0.96, 0.70)])
        trace([(0.02, 0.78), (0.98, 0.78)], 0.18)


def selector(deck, u, v, r):
    """A heavy steel ball switch in a dark socket."""
    slab("Selector socket", "Well", deck, oval(u, v, r * 1.18, r * 1.18, 32), 1, 0, 0.8)
    rings = []
    for size, rise in ((1, 0.8), (0.97, 2.0), (0.8, 3.4), (0.5, 4.3), (0.2, 4.6)):
        rings.append([deck.at(*p, rise) for p in oval(u, v, r * size, r * size, 28)])
    loft("Selector ball", "Trim", rings)
    for y in (-0.3, 0.28):
        slab("Selector groove", "Well", deck, cut(u - r * 0.62, v + r * y - 0.35, r * 1.24, 0.7, 0.2), 1.6, 0, 4.9)


def clipped(points, low, high):
    """Trim a stripe to the width of its plate."""
    for edge, side in ((low, 1), (high, -1)):
        result = []
        for a, b in zip(points, [*points[1:], points[0]]):
            inside = [(p[0] - edge) * side >= -1e-9 for p in (a, b)]
            if inside[0]:
                result.append(a)
            if inside[0] != inside[1]:
                t = (edge - a[0]) / (b[0] - a[0])
                result.append((edge, a[1] + (b[1] - a[1]) * t))
        points = result
    return points


def hazard(face, u, v, w, h, pitch, lean, lift=0.6, slope=1):
    """Worn ochre bars on a black plate."""
    slab("Hazard plate", "Key", face, cut(u, v, w, h, 0.3), 1.2, 0.2, lift)
    x = u - lean
    while x < u + w + lean:
        a, b = (x + lean, x) if slope > 0 else (x, x + lean)
        bar = [(a, v + 0.2), (a + pitch / 2, v + 0.2), (b + pitch / 2, v + h - 0.2), (b, v + h - 0.2)]
        bar = clipped(bar, u + 0.2, u + w - 0.2)
        if len(bar) > 2:
            slab("Hazard bar", "Ochre", face, bar, 0.3, 0, lift + 0.2)
        x += pitch


def guard(deck, u, v, w, h, upright=False):
    """A guarded red release between two hazard bars."""
    hazard(deck, u, v, w, h, min(4.4, w * 0.42), 2.2, 1.0)
    box = (u + w * 0.33, v + 2.6, w * 0.34, h - 5.2) if upright else (u + 2, v + h * 0.32, w - 4, h * 0.36)
    slab("Release seat", "Well", deck, cut(box[0] - 0.5, box[1] - 0.5, box[2] + 1, box[3] + 1, 0.3), 0.5, 0, 1.4)
    slab("Release", "Guard red", deck, cut(*box, 0.5), 2, 0.4, 3.0)
    slab("Release grip", "Trim", deck, cut(box[0] + box[2] * 0.3, box[1] + box[3] * 0.3, box[2] * 0.4, box[3] * 0.4, 0.2), 0.5, 0.1, 3.3)


def slider(deck, u, v, w, k):
    slab("Slider slot", "Well", deck, cut(u, v - 0.8, w, 1.6, 0.4), 0.5, 0, 0.8)
    slab("Slider rail", "Trim", deck, cut(u, v - 0.45, w, 0.7, 0.2), 0.8, 0.1, 1.4)
    slab("Slider grip", "Bright trim", deck, cut(u + w * k - 1.5, v - 2, 3, 4, 0.5), 2.2, 0.35, 3.4)


def button(deck, u, v, r, tone):
    slab("Button collar", "Channel", deck, oval(u, v, r * 1.35, r * 1.35, 28), 1.2, 0.2, 1.0)
    slab("Button cap", tone, deck, oval(u, v, r, r, 28), 1.4, 0.4, 2.2)


def rail(face, seams, s0=0.0, s1=1.0, first="Hide", second="Hide", studs=True):
    """The grooved Bora frame section: two plates beside a dark glazing channel."""
    face.plate("Frame core", "Seal", s0, s1, 0.0, 0.95, 1, 0, -1.6)
    stops = [s0, *seams, s1]
    for a, b in zip(stops, stops[1:]):
        gap = 0.0016
        face.plate("Frame plate", first, a + gap, b - gap, 0.0, 0.41, 2.6, 0.45)
        face.plate("Frame plate", second, a + gap, b - gap, 0.635, 1.0, 2.6, 0.45)
        face.plate("Glazing channel", "Channel", a, b, 0.41, 0.6, 1, 0, -0.5)
        face.plate("Glazing bead", "Bright trim", a + gap, b - gap, 0.585, 0.635, 1.5, 0.2, 0.5)
        if studs:
            for s in (a + 0.018, b - 0.018):
                stud(face, s, 0.2, 0.5, material="Trim")
                stud(face, s, 0.82, 0.5, material="Trim")
