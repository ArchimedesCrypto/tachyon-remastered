"""Fixtures shared by the dispatch and quarantine sets.

Everything is placed from sights: a column and a row in the 640 by 480 station
layout with a depth in metres.
"""

from math import cos, pi, sin, tau
from random import Random

from .sightline import EYE, Plane, add, blend, cross, dot, facing, inside, patch, point, unit


def span(a, b, c):
    """A plane through three positions in metres."""
    return Plane(a, cross(add(b, a, -1), add(c, a, -1)))


def level(z):
    return Plane((0, 0, z), (0, 0, 1))


def face(k, finish, sights, thick=0.1, bevel=0.0, lift=0.0):
    """A plate through three or more sights, thickened away from the camera."""
    spots = [point(*s) for s in sights]
    turn = (0.0, 0.0, 0.0)
    for p, q in zip(spots, [*spots[1:], spots[0]]):
        turn = add(turn, cross(p, q))
    turn = unit(turn)
    if dot(turn, add((0, 0, EYE), spots[0], -1)) < 0:
        turn = tuple(-c for c in turn)
    front = [add(p, turn, lift) for p in spots]
    k.loft(finish, [front, [add(p, turn, -thick) for p in front]], bevel)


def rod(k, finish, sights, radius, count=12, ribs=0.0):
    k.tube(finish, [point(*s) for s in sights], radius, count, ribs)


def bead(k, finish, plane, path, width=1.1, lift=0.02, thick=0.03, shade="Oil black"):
    """A raised trim line with a dark joint under it."""
    for a, b in zip(path, path[1:]):
        run = (b[0] - a[0], b[1] - a[1])
        size = (run[0] ** 2 + run[1] ** 2) ** 0.5
        side = (-run[1] / size * width, run[0] / size * width)
        if side[1] < 0 or (side[1] == 0 and side[0] < 0):
            side = (-side[0], -side[1])
        k.slab(finish, plane, [a, b, add(b, side), add(a, side)], thick, 0.004, lift)
        if shade:
            low = add(side, side, 0.6)
            k.slab(shade, plane, [add(a, side), add(b, side), add(b, low), add(a, low)], 0.01, 0, 0.005)


def lens(k, u, v, d, r, shell="Spot shell", glow="Spot lamp"):
    """A recessed ceiling lamp with a pressed rim."""
    x, y, z = point(u, v, d)
    k.lathe(shell, (x, y, z), "z", [(0.0, r * 1.22), (0.03, r * 1.28), (0.12, r * 0.95)], 40, 0, False)
    k.drum(glow, (x, y, z - 0.005), r, 0.02, count=40)


def keyboard(k, rng, plane, quad, columns, rows, tones, tray="Soot", lift=0.03, gap=0.14):
    """Sculpted key caps in a dark tray, with one long bar in the front row."""
    k.slab(tray, plane, patch(quad, -0.03, -0.06, 1.03, 1.06), 0.03, 0.006, lift * 0.4)
    for j in range(rows):
        i = 0
        while i < columns:
            wide = 6 if j == rows - 1 and i == columns // 3 else 1
            wide = min(wide, columns - i)
            cap = patch(
                quad,
                (i + gap / 2) / columns,
                (j + gap / 2) / rows,
                (i + wide - gap / 2) / columns,
                (j + 1 - gap / 2) / rows,
            )
            k.slab(rng.choice(tones), plane, cap, 0.025, 0.004, lift + 0.014)
            i += wide


def levers(k, plane, quad, tones, sill="Rust bone", lift=0.03):
    """A row of short toggles over a bright sill."""
    k.slab("Soot", plane, patch(quad, -0.05, -0.12, 1.05, 1.12), 0.02, 0, 0.006)
    k.slab(sill, plane, patch(quad, -0.05, 0.72, 1.05, 1.12), 0.04, 0.005, lift * 0.6)
    n = len(tones)
    for i, tone in enumerate(tones):
        if tone:
            k.slab(tone, plane, patch(quad, (i + 0.16) / n, 0, (i + 0.84) / n, 0.94), 0.03, 0.005, lift)


def grille(k, tone, plane, quad, columns, rows, width=0.16, thick=0.05, lift=0.0, cross_tone=None):
    """An open grating: long bars one way and cross bars the other."""
    for i in range(columns + 1):
        s, w = i / columns, width / columns / 2
        k.slab(tone, plane, patch(quad, s - w, 0, s + w, 1), thick, 0, lift)
    for j in range(rows + 1):
        t, w = j / rows, width / rows / 2
        k.slab(cross_tone or tone, plane, patch(quad, 0, t - w, 1, t + w), thick, 0, lift + 0.012)


def plates(k, rng, plane, outline, columns, rows, tones, lift=0.012, fill=0.7, thick=0.03, bevel=0.006):
    """Uneven riveted sheets over one quadrilateral."""
    for j in range(rows):
        s = 0.0
        while s < 0.98:
            w = min(rng.uniform(0.6, 1.6) / columns, 1 - s)
            if rng.random() < fill and w > 0.02:
                quad = patch(outline, s + 0.004, j / rows + 0.006, s + w - 0.004, (j + 1) / rows - 0.006)
                k.slab(rng.choice(tones), plane, quad, thick, bevel, lift + rng.choice((0, 0.008, 0.018)))
            s += w


def rivets(k, tone, plane, a, b, count, radius=0.014, lift=0.0):
    for i in range(count):
        k.ball(tone, plane.at(*blend(a, b, (i + 0.5) / count), lift), radius, 8)


def oval(u, v, a, b, count=40, start=0.0, end=tau):
    """A closed layout ellipse, or an open arc of one."""
    loop = abs(end - start) > tau - 1e-6
    steps = count if loop else count + 1
    return [
        (u + a * cos(start + (end - start) * i / count), v + b * sin(start + (end - start) * i / count))
        for i in range(steps)
    ]


def ragged(outline, rng, steps=5, amount=0.9):
    """Chip the edge of a paint patch."""
    result = []
    for i, p in enumerate(outline):
        q = outline[(i + 1) % len(outline)]
        for j in range(steps):
            u, v = blend(p, q, (j + rng.uniform(0, 0.7)) / steps)
            result.append((u + rng.uniform(-amount, amount), v + rng.uniform(-amount, amount) * 0.6))
    return result


def crate(k, front, back, tone, trim, band=None):
    """A strapped freight case. Front and back are quads of (u, v, depth) sights."""
    a, b = [point(*p) for p in front], [point(*p) for p in back]
    k.loft(tone, [a, b], 0.03)
    for i in range(4):
        j = (i + 1) % 4
        for p, q in ((a[i], a[j]), (a[i], b[i]), (b[i], b[j])):
            k.beam(trim, p, q, 0.05, 0.05, 0.012)
    if band:
        for t in (0.3, 0.7):
            k.beam(band, blend(a[0], a[1], t), blend(a[3], a[2], t), 0.05, 0.03)


def heavens(k, seed, box, count, far=160):
    """Stars behind the ports, a few of them bright."""
    rng = Random(seed)
    k.group = "Deep space"
    plane = facing(far)
    u0, v0, u1, v1 = box
    for _ in range(count):
        u, v = rng.uniform(u0, u1), rng.uniform(v0, v1)
        r = rng.choice((0.1, 0.12, 0.12, 0.15, 0.15, 0.21, 0.27))
        tone = rng.choice(("Star", "Star dim", "Star dim"))
        k.slab(tone, plane, [(u - r, v), (u, v - r), (u + r, v), (u, v + r)], 0.01)


def hang(a, b, drop, count=14, sway=0.0):
    """Slack line between two positions in metres."""
    result = []
    for i in range(count + 1):
        t = i / count
        x, y, z = blend(a, b, t)
        result.append((x + sway * sin(pi * t), y, z - drop * 4 * t * (1 - t)))
    return result


__all__ = [
    "bead",
    "crate",
    "face",
    "grille",
    "hang",
    "heavens",
    "inside",
    "keyboard",
    "lens",
    "level",
    "levers",
    "oval",
    "plates",
    "ragged",
    "rivets",
    "rod",
    "span",
]
