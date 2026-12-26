"""Framing and instrument heads shared by the GalSpan cabins.

These ships carry the same pressed keystone plates, round scope and red lamp
wells as the Phoenix. Only the port half of each frame is traced. The pilot
sits a few millimetres off the middle, so the other half is reflected in metres.
"""

from math import cos, pi, radians, sin
from random import Random

import bpy
from mathutils import Vector

from tools.studio.bulkhead import Band, eye, stud
from tools.studio.cabin import area, cut, curve, finish, frame, lamp, oval, palette, slab
from tools.studio.phoenix_cabin import cover


def dress():
    """Slate-teal structure, rubbed edges and dark service panels."""
    palette()
    finish("Teal steel", (0.066, 0.094, 0.092), 0.55, 0.46, 0.85, 0.6)
    finish("Teal dark", (0.046, 0.066, 0.065), 0.5, 0.48, 0.85, 0.55)
    finish("Rubbed teal", (0.125, 0.155, 0.148), 0.7, 0.42, 0.7, 0.5)
    finish("Brushed teal", (0.074, 0.090, 0.086), 0.45, 0.54, 0.7, 0.5)
    finish("Pale steel", (0.27, 0.295, 0.29), 0.45, 0.42, 0.7, 0.5)
    finish("Grey steel", (0.105, 0.108, 0.114), 0.45, 0.5, 0.75, 0.55)
    finish("Panel", (0.040, 0.041, 0.045), 0.4, 0.5, 0.75, 0.5)
    finish("Console steel", (0.028, 0.029, 0.031), 0.35, 0.52, 0.75, 0.45)
    finish("Console face", (0.0095, 0.010, 0.0105), 0.2, 0.55, 0.75, 0.32)
    finish("Channel", (0.013, 0.018, 0.018), 0.3, 0.55, 0.5, 0.35)
    finish("Blue key", (0.010, 0.013, 0.034), 0.15, 0.4, 0.4, 0.3)
    lamp("Yellow", (0.80, 0.50, 0.02), 0.15)
    lamp("Orange", (0.90, 0.13, 0.015), 0.17)
    lamp("Green low", (0.03, 0.20, 0.05), 0.20)


def beam(name, color, place, target, power, size, angle):
    """An area light with a narrow spread, so nearby parts stay in shade."""
    before = set(bpy.data.lights)
    area(name, color, place, target, power, size)
    for data in set(bpy.data.lights) - before:
        data.spread = radians(angle)


def traced(points, scale=1.0):
    return [eye(*p, scale) for p in points]


def reflect(points, middle):
    """The matching starboard points, still in port order."""
    return [Vector((2 * middle - p.x, p.y, p.z)) for p in points]


def whole(port, middle):
    """Join a port edge to its reflection. The last port point is the crown."""
    return [*port, *reversed(reflect(port[:-1], middle))]


def smooth(steps, *edges):
    """Round matching edges together so their points stay paired.

    Long straight runs are split first. The spline would overshoot past them.
    """
    counts = [1] * (len(edges[0]) - 1)
    for edge in edges:
        sizes = [(b - a).length for a, b in zip(edge, edge[1:])]
        limit = 1.6 * sorted(sizes)[len(sizes) // 2]
        counts = [max(count, round(size / limit)) for count, size in zip(counts, sizes)]
    result = []
    for edge in edges:
        dense = [a.lerp(b, k / n) for a, b, n in zip(edge, edge[1:], counts) for k in range(n)]
        result.append([Vector(p) for p in curve([tuple(p) for p in [*dense, edge[-1]]], steps)])
    return result


def keystone(band, a, b, base, wide, tone, stroke=0.045):
    """A pressed keystone with a rubbed border. Base and wide are its two ends."""
    turn = 1 if wide > base else -1

    def at(u, t):
        return a + (b - a) * u, t

    border = [at(0.12, wide), at(0.88, wide), at(0.72, base), at(0.28, base)]
    cover(band, "Keystone border", "Rubbed teal", border, 1.4, 0.35, 1.0)
    field = [at(0.195, wide + turn * 0.004), at(0.805, wide + turn * 0.004)]
    field += [at(0.675, base + turn * stroke), at(0.325, base + turn * stroke)]
    cover(band, "Keystone field", tone, field, 1.4, 0.35, 1.7)
    # Short arms carry the border on to the neighboring plates.
    for u0, u1 in ((0.006, 0.15), (0.85, 0.994)):
        arm = [at(u0, wide), at(u1, wide), at(u1, wide - turn * stroke), at(u0, wide - turn * stroke)]
        cover(band, "Keystone arm", "Rubbed teal", arm, 1.4, 0.3, 0.98)
    middle = base + (wide - base) * 0.55
    low, high = sorted((middle, middle + turn * 0.03))
    band.plate("Keystone stiffener", "Teal dark", at(0.4, 0)[0], at(0.6, 0)[0], low, high, 1.3, 0.4, 2.5)


def studs(band, a, b, places, r=0.75, lift=0.0):
    for u, t in places:
        stud(band, a + (b - a) * u, t, r, lift, "Rubbed teal")


def scope(plane, x, y, rx, ry, seed=5):
    """A round tube with dim fixed blocks. The game draws its live radar elsewhere."""
    for outer, inner, tone, lift, thick in (
        (1.13, 1.0, "Channel", 1.2, 2),
        (1.06, 0.955, "Rubbed teal", 3.0, 3),
        (0.97, 0.91, "Seal", 2.4, 2.4),
    ):
        edges = [oval(x, y, rx * k, ry * k) for k in (outer, inner)]
        frame("Scope bezel", tone, plane, *edges, thick, 0.35, lift)
    slab("Scope glass", "Well", plane, oval(x, y, rx * 0.92, ry * 0.92), 1, 0, 1.5)

    def mark(u, v, w, h, tone):
        outline = cut(x + (u - w / 2) * rx, y + v * ry, w * rx, h * ry, 0.12)
        slab("Scope mark", tone, plane, outline, 0.2, 0, 1.7)

    rng = Random(seed)
    for row in range(17):
        v = -0.80 + row * 0.1
        half = 0.84 * (1 - v * v) ** 0.5
        u = -half + 0.05
        while u < half - 0.12:
            w = rng.choice((0.05, 0.08, 0.13, 0.2))
            if rng.random() < 0.62 and u + w < half:
                mark(u + w / 2, v, w, 0.022, rng.choice(("Blue low", "Blue low", "Green low", "Red low")))
            u += w + 0.05
    for block in (
        *((-0.46, -0.72, 0.11, 0.13), (-0.13, -0.77, 0.07, 0.40), (-0.33, -0.52, 0.10, 0.12)),
        *((-0.47, -0.36, 0.07, 0.15), (-0.52, -0.1, 0.09, 0.15), (-0.66, 0.05, 0.09, 0.13)),
        *((-0.26, -0.16, 0.16, 0.30), (-0.58, 0.40, 0.07, 0.25), (-0.40, 0.40, 0.09, 0.2)),
        *((0.14, -0.56, 0.12, 0.11), (0.34, -0.62, 0.08, 0.15), (0.48, -0.62, 0.06, 0.40)),
        *((0.27, -0.36, 0.08, 0.1), (0.68, -0.36, 0.08, 0.2), (0.62, -0.05, 0.1, 0.1)),
        *((0.12, -0.36, 0.06, 0.8), (0.12, 0.5, 0.06, 0.34)),
    ):
        mark(*block, "Amber low")
    mark(-0.23, 0.36, 0.13, 0.32, "Red")
    mark(0.37, 0.2, 0.22, 0.44, "Red")


def crescent(plane, x, y, rx, ry, thick, first=12, last=168):
    """The bright cradle lip under the tube, thickest at its foot."""
    outer, inner = [], []
    for i in range(33):
        a = (first + (last - first) * i / 32) * pi / 180
        k = thick * (0.3 + 0.7 * sin(pi * i / 32))
        outer.append((x + rx * cos(a), y + ry * sin(a)))
        inner.append((x + (rx - k) * cos(a), y + (ry - k) * sin(a)))
    slab("Scope cradle", "Rubbed teal", plane, [*outer, *reversed(inner)], 2.4, 0.35, 2.6)


def span(outline, y):
    """Where a level line enters and leaves a convex outline."""
    hits = []
    for a, b in zip(outline, [*outline[1:], outline[0]]):
        if min(a[1], b[1]) <= y < max(a[1], b[1]):
            hits.append(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))
    return (min(hits), max(hits)) if len(hits) > 1 else None


def lamps(plane, outline, pitch, seed, warm=0):
    """A dark well stacked with short red segments inside a pressed rim."""
    middle = [sum(p[k] for p in outline) / len(outline) for k in (0, 1)]
    rim = []
    for x, y in outline:
        away = Vector((x - middle[0], y - middle[1])).normalized() * 1.7
        rim.append((x + away.x, y + away.y))
    slab("Lamp well rim", "Grey steel", plane, rim, 1.6, 0.35, 1.5)
    slab("Lamp well", "Well", plane, outline, 1, 0, 1.7)
    rng = Random(seed)
    top, bottom = min(p[1] for p in outline), max(p[1] for p in outline)
    for row in range(int((bottom - top) / pitch)):
        v = top + (row + 0.2) * pitch
        ends = [span(outline, q) for q in (v, v + pitch * 0.62)]
        if None in ends:
            continue
        x, stop = max(e[0] for e in ends) + 0.6, min(e[1] for e in ends) - 0.6
        while x < stop - 0.8:
            w = min(stop - x, pitch * rng.choice((0.7, 1.1, 1.6, 2.4)))
            tone = rng.choice(("Red", "Red low", "Red low", "Red low", "Seal", "Seal"))
            if row < warm and rng.random() < 0.6:
                tone = "Amber low"
            slab("Lamp segment", tone, plane, cut(x, v, w, pitch * 0.62, 0.15), 0.4, 0.08, 2.0)
            x += w + pitch * 0.25


def key(plane, x, y, r, tone="Blue key"):
    slab("Key collar", "Seal", plane, oval(x, y, r * 1.25, r * 1.25, 28), 1, 0, 1.0)
    slab("Key cap", tone, plane, oval(x, y, r, r, 28), 1.6, 0.35, 2.0)


def selector(plane, x, y, rx, ry):
    slab("Selector seat", "Seal", plane, oval(x, y, rx * 1.12, ry * 1.12, 40), 1, 0, 1.0)
    ring = [oval(x, y, rx * k, ry * k, 40) for k in (1, 0.66)]
    frame("Selector ring", "Red", plane, *ring, 1.4, 0.25, 2.0)
    slab("Selector cap", "Grey steel", plane, oval(x, y, rx * 0.55, ry * 0.55, 32), 2, 0.35, 2.6)


def telltale(plane, x, y, w, h):
    slab("Tell-tale seat", "Grey steel", plane, cut(x - w, y - h * 0.8, w * 2, h * 1.6, w * 0.6), 1, 0.3, 1.3)
    slab("Tell-tale", "Red", plane, cut(x - w / 2, y - h / 2, w, h, 0.4), 0.9, 0.2, 1.9)


def shell(plane, port, middle=324):
    """The head behind its face. It stops short of the cowl so neither cuts the other."""
    body = [(middle + (x - middle) * 0.994, y + 0.6) for x, y, _ in port]
    body = [*body, *[(2 * middle - x, y) for x, y in reversed(body[:-1])]]
    slab("Head shell", "Console steel", plane, body, 26, 0, -0.4)
    # A dark plate under the lip closes the hairline between them.
    seat = [(x, y) for x, y, _ in port]
    seat = [*seat, *[(2 * middle - x, y) for x, y in reversed(seat[:-1])]]
    slab("Cowl seat", "Seal", plane, seat, 1, 0, -4)


def cowl(rim, face, steps=3):
    """The pale rolled lip that caps an instrument head."""
    band = Band(*smooth(steps, rim, face))
    band.plate("Cowl core", "Seal", 0, 1, 0.02, 0.96, 1.4, 0, -0.5)
    band.plate("Cowl edge", "Teal steel", 0, 1, 0, 0.3, 1.4, 0.25)
    band.plate("Cowl lip", "Pale steel", 0, 1, 0.38, 1, 1.4, 0.3)
