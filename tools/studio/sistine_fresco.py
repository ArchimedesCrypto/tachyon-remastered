"""Prepare Michelangelo's ceiling (1508-1512) for the chapel's eight vault charts.

Set SISTINE_PHOTO to the local Wikimedia Commons File:Sistine_ceiling.jpg before
running python -m tools.studio.special_mission_props paint malkar_sistine_chapel.
Preview the same maps with python -m tools.studio.sistine_fresco FOLDER.

The unwrapped vault measures 54.8 m between springings and 135 m from the Zechariah end
(top) to the Jonah end (bottom), seen from below. Without a photo the original
procedural figure painting remains available as an offline fallback.
"""

import argparse
from math import cos, pi, sin
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage
from scipy.spatial import cKDTree

from .fresco import (
    BLUE, BRONZE, BROWN_HAIR, FAIR, FAIR_HAIR, GILT, GOLD, GREEN, GREY_HAIR, LINEN, ORANGE, Picture, RED, ROSE,
    SKIN, SLATE, STONE, TAN, noise, person, ramp, smooth, spline, tones,
)

SPAN, LENGTH = 54.8, 135.0
START = 19.0  # Flat crown begins here, beyond the coved end.
HALF, CORNICE = 8.6, 10.1
RIB, SMALL = 1.25, 7.4
LARGE = (97.0 - 10 * RIB - 5 * SMALL) / 4
EDGE = SPAN / 2
TILE = (768, 1024)
GRID = (2, 4)
GUTTER = 8

GROUND = ramp("4a4a2c", "87854f", "bdb77c", "e8dfae")
EARTH = ramp("4d3320", "8b6a42", "c3a371", "ecd8ab")
WATER = ramp("44565c", "7b9195", "adbcb6", "e2e6d8")
CLOUD = ramp("6d717c", "a9aaae", "d9d5ca", "fbf5e6")
MANTLE = ramp("3c1420", "7f2c34", "bd5a50", "eaa88d")
VIOLET = ramp("37343f", "68616b", "9d9493", "cfc6ba")
BARK = ramp("2c1a0e", "5d3f22", "927044", "cdb07a")
LEAF = ramp("16291b", "37592f", "6f8f47", "bcc678")
NIGHT = ramp("181a2c", "3c3f58", "6f7284", "a8a8ac")
SUN = ramp("a4550f", "e08a1c", "f8c343", "fff0ad")
RIBS = [(0.12, 0.92), (0.07, 0.35), (0.6, 0.84), (0.07, 0.96), (0.14, 0.34)]
CLOTHS = (GREEN, ORANGE, ROSE, BLUE, GOLD, RED, LINEN)

LAP = [(-0.75, -0.55), (0.0, -0.35), (0.78, -0.55), (1.45, 0.35), (1.62, 1.40), (1.38, 2.55), (0.70, 3.00),
       (-0.10, 2.75), (-1.05, 3.02), (-1.62, 2.40), (-1.66, 1.20), (-1.40, 0.35)]
LAP_FOLDS = [(1.30, 0.30, 13, 1.0), (-1.30, 0.25, 13, 1.0), (0.0, -1.1, 9, 0.7)]


def rgb(palette, tone):
    return tones(np.array(tone), palette)


def drape(outline, palette, folds):
    return lambda f: f.drape(outline, palette, folds)


def lap(palette):
    return drape(LAP, palette, LAP_FOLDS)


def cloak(palette, side=1):
    outline = [(0.35 * side, -2.35), (0.95 * side, -2.05), (1.42 * side, -1.10), (1.62 * side, 0.15),
               (1.35 * side, 1.15), (0.85 * side, 0.45), (0.80 * side, -0.70), (0.55 * side, -1.65)]
    return drape(outline, palette, [(0.5 * side, -2.9, 12, 1), (1.7 * side, 1.7, 10, 0.8)])


def sash(palette):
    return drape([(-0.72, -0.35), (0.0, -0.18), (0.74, -0.38), (0.72, 0.18), (0.1, 0.52), (-0.72, 0.20)],
                 palette, [(1.1, -0.6, 12, 1), (-1.2, 0.5, 10, 0.8)])


def sky(p, top, bottom, seed=3, cloudy=0.05, horizon=1.0):
    H = p.rgb.shape[0]
    t = smooth(np.linspace(0, 1 / horizon, H))[:, None, None]
    p.rgb[:] = np.asarray(top, np.float32) * (1 - t) + np.asarray(bottom, np.float32) * t
    drift = noise((H, p.rgb.shape[1]), 2.4 * p.ppm, seed)
    p.rgb *= 1 + cloudy * drift[..., None]


def hill(p, points, palette, folds=0.5):
    y = max(q[1] for q in points)
    p.cloth(points, palette, [(points[0][0] - 2, y - 7, 15, folds), (points[-1][0] + 2, y - 6, 13, folds)],
            round_=0.9, depth=0.11, wave=1.6, shade=0.2)


def cloud(p, x, y, w, h, palette=CLOUD, seed=1):
    rng = np.random.default_rng(seed)
    blobs = []
    for _ in range(26):
        a, r = rng.uniform(0, 2 * pi), rng.uniform(0, 1) ** 0.6
        q = (x + w * r * cos(a), y + h * r * sin(a), rng.uniform(0.14, 0.30) * h + 0.12)
        blobs.append((q, (q[0] + rng.uniform(-0.3, 0.3) * w * 0.4, q[1], q[2] * 0.8)))
    p.volume(blobs, palette, blend=0.16, contour=0.12, shade=0.14, gain=0.55)


def foliage(p, x, y, r, seed=1, palette=LEAF, count=110):
    rng = np.random.default_rng(seed)
    for _ in range(3):
        leaves = []
        for _ in range(count // 3):
            a, d = rng.uniform(0, 2 * pi), r * rng.uniform(0, 1) ** 0.55
            q = (x + d * cos(a), y + d * sin(a) * 0.78, 0.17 * r)
            t = rng.uniform(0, 2 * pi)
            leaves.append((q, (q[0] + 0.2 * r * cos(t), q[1] + 0.2 * r * sin(t), 0.05 * r)))
        p.volume(leaves, palette, blend=0.03, contour=0.45, shade=0.12, gain=0.9)


def trunk(p, points, width, palette=BARK):
    chain = [((*a, r), (*b, s)) for a, b, r, s in zip(points, points[1:], width, width[1:])]
    p.volume(chain, palette, blend=0.10, shade=0.2, anchors=[(points[0][0], points[0][1] + 6, 60, 1)], depth=0.05)


def ball(p, x, y, r, palette, **options):
    p.volume([((x, y, r), (x + 0.001, y, r))], palette, **options)


def putti_heads(p, places, unit, seed=4):
    rng = np.random.default_rng(seed)
    for i, (x, y) in enumerate(places):
        person(p, x, y, unit * rng.uniform(0.9, 1.1), "putto", skin=FAIR, hair=(FAIR_HAIR, BROWN_HAIR)[i % 2],
               flip=bool(i % 2), turn=rng.uniform(-0.3, 0.3), look=rng.uniform(-0.9, 0.9), size=1.35)


# The nine histories -------------------------------------------------------------
def adam(p):
    """IV. Creation of Adam"""
    sky(p, (0.80, 0.83, 0.80), (0.93, 0.90, 0.79), 5, 0.035)
    hill(p, [(-1.5, 5.2), (0.6, 5.0), (2.6, 7.1), (4.6, 7.7), (7.0, 8.4), (8.6, 9.6), (9.6, 12.2), (-1.5, 12.2)], GROUND)
    hill(p, [(-1.4, 4.9), (0.2, 4.5), (1.0, 6.0), (1.7, 8.1), (0.9, 9.5), (-1.4, 9.6)],
         ramp("2d4a45", "557c70", "8fae95", "cddbb8"))
    person(p, 3.75, 7.35, 1.06, "adam", hair=BROWN_HAIR)
    # The billowing mantle encloses the angels and the flying Creator.
    shell = [(9.25, 3.1), (10.3, 1.45), (12.2, 0.75), (14.2, 1.05), (15.6, 2.4), (16.0, 4.5), (15.4, 6.6),
             (13.9, 7.9), (12.0, 7.9), (10.6, 7.1), (9.55, 5.7), (9.0, 4.4)]
    p.cloth(shell, MANTLE, [(15.2, 9.0, 16, 1), (9.0, 1.0, 13, 0.8), (16.8, 2.0, 12, 0.7)], round_=1.0,
            depth=0.16, wave=1.4, shade=0.3)
    inner = [(9.9, 3.2), (11.0, 1.9), (12.8, 1.45), (14.4, 2.1), (15.1, 3.9), (14.7, 5.7), (13.3, 6.8),
             (11.4, 6.5), (10.2, 5.2)]
    p.cloth(inner, ramp("20101c", "4a2230", "7a3b3c", "a8644f"), [(15.0, 7.4, 13, 1)], round_=0.9, shade=0)
    putti_heads(p, [(12.3, 3.25), (13.75, 3.4), (14.45, 4.9), (13.0, 2.65), (11.2, 3.0)], 0.62, 11)
    person(p, 12.75, 4.2, 0.80, "ignudo_a", skin=FAIR, hair=FAIR_HAIR, female=True, look=-0.8, dress=GREEN)
    robe = drape([(-0.9, -0.75), (0.2, -0.5), (1.3, -0.1), (2.25, 0.25), (2.35, 0.95), (1.4, 1.15), (0.2, 0.85),
                  (-0.9, 0.35)], ROSE, [(-1.6, -0.9, 13, 1), (2.9, 1.1, 12, 1)])
    person(p, 11.35, 5.25, 1.06, "creator", hair=GREY_HAIR, beard=GREY_HAIR, dress=ROSE, after={"torso": [robe]})
    putti_heads(p, [(13.2, 7.05), (11.9, 7.25)], 0.60, 21)
    p.cloth([(11.6, 7.6), (13.0, 8.2), (14.4, 8.0), (15.5, 9.2), (14.6, 9.9), (13.6, 9.0), (12.4, 9.0)], GREEN,
            [(11.4, 7.4, 14, 1), (15.8, 9.9, 11, 1)], round_=0.4)


def fall(p):
    """VI. Temptation and Expulsion"""
    sky(p, (0.72, 0.79, 0.82), (0.93, 0.89, 0.76), 8, 0.04)
    hill(p, [(-1, 7.6), (2.0, 7.0), (5.5, 8.3), (9.5, 9.0), (13.5, 8.8), (17.5, 9.2), (17.5, 12.5), (-1, 12.5)], EARTH)
    hill(p, [(-1.2, 5.0), (0.7, 4.8), (2.2, 6.9), (4.4, 8.3), (5.2, 9.8), (3.0, 12.2), (-1.2, 12.2)], GROUND)
    trunk(p, [(8.05, 10.2), (7.95, 7.4), (8.2, 4.4), (8.0, 1.4)], (0.62, 0.46, 0.42, 0.34))
    trunk(p, [(8.1, 3.6), (6.4, 2.2), (5.0, 1.6)], (0.30, 0.20, 0.10))
    trunk(p, [(8.1, 3.2), (9.6, 1.9), (10.6, 1.4)], (0.28, 0.18, 0.09))
    foliage(p, 5.6, 1.35, 1.5, 2)
    foliage(p, 8.1, 0.9, 1.7, 3)
    foliage(p, 3.4, 1.9, 1.1, 5)
    foliage(p, 10.3, 1.1, 1.1, 4)
    # Serpent coils around the trunk and ends in a woman's body.
    scales = ramp("4c3411", "a2762a", "d9b55a", "f8eab0")
    for y in (8.9, 7.8, 6.8, 5.9):
        p.volume([((7.35, y + 0.35, 0.29), (8.0, y + 0.05, 0.33)), ((8.0, y + 0.05, 0.33), (8.75, y - 0.35, 0.27))],
                 scales, blend=0.05, shade=0.14)
    tail = drape([(-0.7, -0.3), (0.7, -0.3), (0.8, 1.2), (0.3, 2.2), (-0.5, 2.1), (-0.8, 1.0)], scales, [(0, -1.5, 14, 1)])
    person(p, 8.15, 4.7, 0.80, "reach", flip=True, skin=FAIR, hair=FAIR_HAIR, female=True, long=True, after={"leg:B": [tail]})
    person(p, 5.35, 6.1, 0.95, "reach", hair=BROWN_HAIR, look=0.9)
    person(p, 2.9, 7.6, 0.98, "ignudo_c", skin=FAIR, hair=BROWN_HAIR, female=True, flip=True, long=True, look=0.7)
    # The angel's sword drives the pair across the barren plain.
    robe = drape([(-0.8, -0.4), (0.8, -0.4), (1.0, 1.0), (0.2, 2.3), (-1.2, 2.2), (-1.0, 0.8)], RED,
                 [(0.9, -1.2, 14, 1), (-1.6, 2.7, 12, 1)])
    person(p, 10.35, 2.95, 0.86, "reach", skin=FAIR, hair=FAIR_HAIR, dress=RED, sleeve=RED, turn=0.18, after={"torso": [robe]})
    p.stroke([(12.9, 1.05), (13.9, 2.35)], 0.13, (0.93, 0.95, 0.95))
    person(p, 14.9, 6.05, 0.98, "expelled", skin=FAIR, hair=FAIR_HAIR, female=True, long=True)
    person(p, 13.15, 6.0, 1.02, "expelled", skin=TAN, hair=BROWN_HAIR)


def flood(p):
    """VIII. The Flood"""
    sky(p, (0.66, 0.72, 0.76), (0.88, 0.88, 0.80), 12, 0.06, 0.6)
    p.cloth([(-1, 4.9), (4, 4.6), (9, 4.8), (14, 4.6), (18, 4.9), (18, 12.4), (-1, 12.4)], WATER,
            [(8, -14, 90, 1), (-20, 6, 120, 0.7)], round_=0.4, depth=0.09, wave=2.4, curve=False)
    # The ark, a gabled wooden house riding on its hull.
    p.block(6.3, 2.5, 11.0, 4.3, 0.70, EARTH)
    for i in range(12):
        p.block(6.3 + i * 0.39, 2.5, 6.34 + i * 0.39, 4.3, 0.30, EARTH)
    p.flat([(6.0, 2.55), (11.3, 2.55), (10.5, 1.55), (6.8, 1.55)], rgb(RED, 0.62))
    p.flat([(5.9, 4.2), (11.4, 4.2), (10.9, 5.2), (6.4, 5.2)], rgb(BARK, 0.62))
    p.block(8.3, 3.0, 9.0, 4.2, 0.12, BARK)
    p.stroke([(6.0, 2.56), (11.3, 2.56)], 0.10, rgb(STONE, 0.95))
    crowd = np.random.default_rng(31)
    poses = ("stand", "reach", "expelled", "huddle", "pray", "ignudo_a", "turner")

    def group(places, unit):
        for x, y in places:
            k = CLOTHS[crowd.integers(len(CLOTHS))]
            woman = bool(crowd.integers(2))
            person(p, x, y, unit * crowd.uniform(0.92, 1.08), poses[crowd.integers(len(poses))],
                   skin=(SKIN, FAIR, TAN)[crowd.integers(3)], hair=(BROWN_HAIR, FAIR_HAIR, GREY_HAIR)[crowd.integers(3)],
                   female=woman, flip=bool(crowd.integers(2)), dress=k if woman or crowd.random() < 0.4 else None,
                   veil=LINEN if woman and crowd.random() < 0.4 else None,
                   after={"leg:B": [sash(k)], "torso": [lap(k)] if woman else []})

    # A crowded boat in the middle distance.
    group([(8.0, 5.9), (9.0, 5.8), (9.9, 5.95)], 0.42)
    p.volume([((7.0, 6.9, 0.35), (8.8, 7.15, 0.5)), ((8.8, 7.15, 0.5), (10.9, 6.8, 0.33))], BARK, blend=0.12, shade=0.2)
    # Refuge on a rock with a tent, right.
    hill(p, [(11.2, 7.2), (12.7, 6.5), (15.0, 6.6), (17.6, 6.3), (17.6, 9.6), (14.5, 9.4), (11.9, 8.9)], EARTH)
    trunk(p, [(15.9, 7.6), (15.7, 4.6), (15.2, 2.2)], (0.24, 0.18, 0.10))
    p.cloth([(12.2, 3.9), (14.0, 3.2), (17.2, 3.3), (17.4, 4.4), (14.8, 4.5), (12.5, 5.0)], LINEN,
            [(14.2, 2.0, 18, 1)], round_=0.5)
    group([(12.8, 6.4), (14.0, 6.5), (15.2, 6.7), (16.2, 6.6)], 0.62)
    # Families climbing the last hill, left.
    hill(p, [(-1.2, 6.2), (1.4, 5.7), (3.6, 6.8), (5.8, 8.6), (7.6, 10.2), (8.4, 12.3), (-1.2, 12.3)], GROUND)
    trunk(p, [(2.1, 8.2), (1.7, 5.4), (2.5, 2.9), (3.8, 1.3)], (0.42, 0.32, 0.24, 0.12))
    trunk(p, [(2.0, 4.2), (0.9, 2.6), (0.3, 1.5)], (0.20, 0.13, 0.07))
    group([(1.0, 5.9), (2.6, 6.2), (3.9, 7.0)], 0.70)
    group([(1.0, 8.5), (2.7, 8.6), (4.4, 8.7), (6.0, 9.2)], 0.86)


def heavens(p):
    """II. Creation of the Sun, Moon and Planets"""
    sky(p, (0.80, 0.83, 0.85), (0.93, 0.91, 0.84), 17, 0.05)
    cloud(p, 4.0, 9.6, 5.0, 1.2, seed=5)
    cloud(p, 13.2, 9.7, 4.0, 1.1, seed=6)
    # The Creator again at left, seen from behind and hurrying to the plants.
    p.cloth([(0.6, 3.9), (2.0, 2.3), (4.2, 2.0), (5.7, 3.3), (5.9, 5.4), (4.8, 6.9), (2.6, 7.2), (0.9, 5.9)], ROSE,
            [(6.4, 1.0, 16, 1), (0.0, 7.6, 14, 1)], round_=0.8, depth=0.15)
    robe = drape([(-0.7, -0.75), (0.6, -0.7), (2.1, -0.2), (2.3, 0.9), (0.6, 1.1), (-0.8, 0.6)], ROSE,
                 [(-1.5, 0, 14, 1), (2.8, 0.6, 12, 1)])
    person(p, 3.6, 4.9, 0.84, "creator", hair=GREY_HAIR, dress=ROSE, back=True, away=True, turn=0.25, after={"torso": [robe]})
    for i in range(6):
        foliage(p, 0.7 + 0.55 * i, 9.6 - 0.12 * (i % 3), 0.55, 40 + i, count=36)
    for r, shade in ((2.25, 0.25), (2.05, 0), (1.75, 0)):
        ball(p, 9.0, 4.75, r, SUN, contour=0.3, shade=shade, gain=0.35)
    ball(p, 15.15, 7.3, 1.05, ramp("6b737c", "9da6aa", "cfd4cf", "f2f2e6"), contour=0.3, shade=0.2, gain=0.6)
    p.cloth([(9.7, 2.0), (11.0, 0.7), (13.4, 0.5), (15.3, 1.8), (15.8, 4.2), (14.8, 6.2), (12.6, 6.9), (10.7, 5.9),
             (9.8, 4.0)], MANTLE, [(16.4, 6.8, 16, 1), (9.4, 0.4, 14, 1)], round_=0.9, depth=0.16, shade=0.3)
    putti_heads(p, [(11.4, 2.0), (14.6, 2.5), (14.5, 4.6)], 0.62, 33)
    robe = drape([(-0.75, -0.4), (0.8, -0.4), (1.35, 0.9), (0.9, 2.2), (-0.4, 2.3), (-1.4, 1.5), (-1.1, 0.4)], ROSE,
                 [(0.9, -1.2, 14, 1), (-1.8, 2.2, 13, 1)])
    person(p, 12.9, 4.7, 1.0, "command", hair=GREY_HAIR, beard=GREY_HAIR, dress=ROSE, sleeve=ROSE, turn=0.22, look=-0.6,
           after={"torso": [robe]})


def light(p):
    """I. Separation of Light from Darkness"""
    sky(p, (0.90, 0.88, 0.80), (0.86, 0.84, 0.78), 23, 0.04)
    cloud(p, 1.6, 3.4, 3.0, 3.0, seed=9)
    cloud(p, 8.2, 3.8, 2.6, 3.4, NIGHT, seed=10)
    cloud(p, 7.4, 6.3, 2.4, 1.2, NIGHT, seed=13)
    robe = drape([(-0.75, -1.2), (0.7, -1.2), (1.3, 0.4), (1.5, 2.1), (0.4, 3.2), (-1.0, 2.8), (-1.4, 1.2), (-1.0, 0)],
                 ROSE, [(0.2, -2.4, 17, 1), (1.8, 2.8, 13, 1), (-1.8, 1.0, 12, 0.8)])
    person(p, 4.6, 4.45, 0.95, "lifter", hair=GREY_HAIR, beard=GREY_HAIR, dress=ROSE, sleeve=ROSE, turn=-0.22,
           look=-0.6, back=False, after={"torso": [robe]})


def waters(p):
    """III. Separation of Land from Water"""
    sky(p, (0.82, 0.86, 0.87), (0.90, 0.89, 0.82), 27, 0.04, 0.7)
    p.cloth([(-1, 5.3), (11, 5.2), (11, 9), (-1, 9)], WATER, [(5, -12, 80, 1)], round_=0.3, depth=0.07, curve=False)
    p.cloth([(2.0, 3.0), (3.2, 1.0), (5.6, 0.5), (7.9, 1.2), (8.9, 3.0), (8.0, 4.9), (5.4, 5.5), (3.0, 4.8)], VIOLET,
            [(9.4, 5.4, 15, 1), (1.6, 0.6, 13, 1)], round_=0.8, depth=0.14, shade=0.25)
    putti_heads(p, [(7.2, 2.0), (7.6, 3.4), (3.6, 2.1)], 0.52, 41)
    robe = drape([(-0.75, -0.5), (0.8, -0.5), (1.3, 0.6), (0.7, 1.7), (-0.8, 1.7), (-1.3, 0.6)], ROSE,
                 [(0, -1.8, 15, 1), (1.7, 1.9, 12, 1)])
    person(p, 5.6, 3.75, 0.82, "command", hair=GREY_HAIR, beard=GREY_HAIR, dress=ROSE, turn=0.10, look=-0.3, after={"torso": [robe]})


def eve(p):
    """V. Creation of Eve"""
    sky(p, (0.74, 0.81, 0.84), (0.93, 0.91, 0.80), 29, 0.03, 0.8)
    hill(p, [(-1, 5.0), (2.5, 5.2), (6, 5.7), (11, 5.4), (11, 9), (-1, 9)], GROUND)
    hill(p, [(-1, 1.6), (0.6, 1.3), (1.7, 3.0), (2.4, 5.0), (1.2, 7.0), (-1, 7.0)], EARTH)
    trunk(p, [(1.4, 4.8), (1.7, 2.6), (2.6, 1.2)], (0.24, 0.18, 0.10))
    person(p, 2.75, 5.55, 0.80, "sleeper", turn=0.10, look=0.2)
    person(p, 4.55, 4.15, 0.78, "pray", skin=FAIR, hair=FAIR_HAIR, female=True, long=True)
    robe = drape([(-0.8, -2.0), (0.2, -0.7), (0.95, -2.0), (1.25, 0.2), (1.35, 2.4), (1.15, 3.7), (0.0, 3.85),
                  (-1.2, 3.7), (-1.15, 1.6), (-0.9, 0)], ROSE, [(-1.1, -2.9, 14, 1), (1.4, -0.6, 13, 1), (0.2, -4.0, 18, 0.7)])
    person(p, 7.6, 3.5, 0.80, "stand", flip=True, hair=GREY_HAIR, beard=GREY_HAIR, dress=VIOLET, sleeve=VIOLET, look=0.8,
           after={"torso": [robe]})


def noah_altar(p):
    """VII. Sacrifice of Noah"""
    sky(p, (0.77, 0.80, 0.80), (0.92, 0.88, 0.77), 37, 0.03)
    hill(p, [(-1, 5.7), (4, 5.9), (11, 5.6), (11, 9), (-1, 9)], EARTH)
    person(p, 3.3, 2.9, 0.66, "stand", hair=GREY_HAIR, beard=GREY_HAIR, dress=RED, sleeve=RED, look=0.4)
    person(p, 6.0, 2.9, 0.62, "stand", skin=FAIR, veil=LINEN, dress=GREEN, sleeve=GREEN, female=True, flip=True)
    p.volume([((4.9, 1.7, 0.15), (5.0, 2.6, 0.32))], SUN, blend=0.06, contour=0.1, shade=0)
    p.block(3.7, 2.75, 6.1, 3.15, 0.92)
    p.block(3.9, 3.15, 5.9, 4.9, 0.66)
    p.block(4.2, 3.4, 5.6, 4.6, 0.46)
    p.block(3.7, 4.9, 6.1, 5.25, 0.84)
    person(p, 1.9, 4.3, 0.72, "turner", hair=BROWN_HAIR, after={"leg:A": [sash(BLUE)]})
    p.volume([((3.0, 5.45, 0.42), (4.4, 5.4, 0.40)), ((4.4, 5.4, 0.40), (4.95, 4.95, 0.20)),
              ((3.1, 5.7, 0.16), (2.9, 6.5, 0.09)), ((4.2, 5.7, 0.15), (4.5, 6.5, 0.09))], LINEN, blend=0.09, shade=0.12)
    person(p, 6.6, 4.75, 0.70, "pray", flip=True, hair=FAIR_HAIR, after={"leg:A": [sash(ORANGE)]})
    person(p, 8.0, 3.7, 0.66, "reach", flip=True, skin=TAN, after={"leg:B": [sash(GREEN)]})


def noah_asleep(p):
    """IX. Drunkenness of Noah"""
    sky(p, (0.60, 0.53, 0.42), (0.78, 0.70, 0.55), 43, 0.04)
    p.block(6.0, 0, 11, 6, 0.40, EARTH)
    hill(p, [(-1, 5.6), (4, 5.8), (11, 5.5), (11, 9), (-1, 9)], EARTH)
    p.volume([((2.5, 3.0, 1.05), (2.5, 4.5, 1.15))], BARK, blend=0.1, shade=0.2)
    for y in (2.6, 3.8, 5.0):
        p.volume([((1.4, y, 0.08), (3.6, y, 0.08))], BRONZE, shade=0.05)
    person(p, 1.2, 3.8, 0.56, "expelled", dress=RED, sleeve=RED, hair=GREY_HAIR)
    person(p, 5.6, 3.2, 0.68, "reach", flip=True, after={"leg:B": [sash(ROSE)]}, hair=BROWN_HAIR)
    person(p, 7.0, 3.2, 0.70, "stand", flip=True, after={"leg:A": [cloak(GOLD, -1), sash(GREEN)]}, hair=FAIR_HAIR)
    person(p, 8.2, 3.4, 0.68, "expelled", flip=True, after={"leg:B": [cloak(ORANGE), sash(ORANGE)]})
    wrap = drape([(-0.6, -0.2), (0.5, -0.45), (1.0, 0.4), (0.4, 0.8), (-0.5, 0.6)], LINEN, [(1.4, -0.8, 12, 1)])
    person(p, 4.0, 5.65, 0.80, "sleeper", hair=GREY_HAIR, beard=GREY_HAIR, skin=TAN, after={"torso": [wrap]})


HISTORIES = (noah_asleep, flood, noah_altar, fall, eve, adam, waters, heavens, light)


# Architecture and the seers -------------------------------------------------------
def egg(p, x0, x1, y, step=0.42, palette=STONE):
    beads = np.arange(x0 + step / 2, x1, step)
    for x in beads:
        p.volume([((x, y - 0.05, 0.13), (x, y + 0.07, 0.10))], palette, contour=0.5, shade=0.04)


def entablature(p, x0, x1, top, bottom):
    """The long cornice between the histories and the thrones."""
    p.molding(x0, top, x1, bottom, [(0.05, 0.25), (0.13, 0.97), (0.05, 0.5), (0.24, 0.80), (0.05, 0.28), (0.22, 0.60),
                                    (0.05, 0.96), (0.16, 0.74), (0.05, 0.18)])
    h = bottom - top
    p.molding(x0, top + 0.155 * h, x1, top + 0.225 * h, [(1, 0.9), (1, 0.55)], GILT)
    for x in np.arange(x0 + 0.12, x1 - 0.1, 0.40):
        p.block(x, top + 0.50 * h, x + 0.20, top + 0.665 * h, 0.90)
        p.block(x + 0.20, top + 0.50 * h, x + 0.27, top + 0.665 * h, 0.22)


def medallion(p, x, y, r, seed):
    """Gilded bronze shield with a small relief."""
    ball(p, x, y, r, GILT, contour=0.6, shade=0.18, gain=0.35)
    ball(p, x, y, r * 0.88, BRONZE, contour=0.6, shade=0, gain=0.35)
    ball(p, x, y, r * 0.80, ramp("2c1809", "7a4c1d", "a06c2c", "d29f4d"), contour=0.4, shade=0, gain=0.10)
    rng = np.random.default_rng(seed)
    for dx in (-0.38, 0.02, 0.40):
        person(p, x + dx * r, y + 0.10 * r, r * 0.19, ("stand", "reach", "turner", "expelled")[rng.integers(4)],
               skin=BRONZE, hair=BRONZE, dress=BRONZE, flip=bool(rng.integers(2)))
    for i in range(20):
        a = 2 * pi * i / 20
        ball(p, x + r * 0.94 * cos(a), y + r * 0.94 * sin(a), 0.055 * r, GILT, shade=0)


def putto_pier(p, x, y):
    """Paired marble children carrying the throne's cornice."""
    for dx, flip in ((-0.30, False), (0.30, True)):
        person(p, x + dx, y, 0.60, "putto", skin=STONE, hair=STONE, flip=flip, size=1.3, look=0.6)


def baluster(p, x, y0, y1):
    h = y1 - y0
    profile = ((0.0, 0.17), (0.10, 0.10), (0.30, 0.20), (0.46, 0.10), (0.52, 0.13), (0.70, 0.20), (0.90, 0.09), (1.0, 0.17))
    chain = [((x, y0 + a * h, r), (x, y0 + b * h, s)) for (a, r), (b, s) in zip(profile, profile[1:])]
    p.volume(chain, GILT, blend=0.03, shade=0.10)


SEERS = {
    "ZACHERIAS": dict(pose="reader", old=True, dress=GOLD, over=GREEN, extra=ORANGE, prop="book"),
    "IOEL": dict(pose="reader", old=True, dress=ROSE, over=RED, extra=SLATE, prop="scroll", flip=True),
    "DELPHICA": dict(pose="turner", woman=True, dress=GREEN, over=ORANGE, extra=BLUE, prop="scroll", flip=True),
    "ERITHRAEA": dict(pose="turner", woman=True, dress=BLUE, over=ROSE, extra=GREEN, prop="lectern"),
    "ESAIAS": dict(pose="recoil", dress=ROSE, over=GREEN, extra=BLUE, prop="book"),
    "EZECHIEL": dict(pose="turner", old=True, dress=RED, over=VIOLET, extra=LINEN, prop="scroll", flip=True),
    "CVMAEA": dict(pose="reader", woman=True, old=True, dress=BLUE, over=GOLD, extra=GREEN, prop="folio"),
    "PERSICHA": dict(pose="reader", woman=True, old=True, dress=GREEN, over=ROSE, extra=LINEN, prop="book", flip=True),
    "DANIEL": dict(pose="recoil", dress=BLUE, over=GOLD, extra=GREEN, prop="folio", flip=True),
    "HIEREMIAS": dict(pose="thinker", old=True, dress=ORANGE, over=GOLD, extra=ROSE, prop=None),
    "LIBICA": dict(pose="lifter", woman=True, dress=ORANGE, over=GOLD, extra=ROSE, prop="raised"),
    "IONAS": dict(pose="recoil", dress=LINEN, over=GREEN, extra=ROSE, prop="fish"),
}


def codex(p, x, y, w, h, tilt=0.0):
    c, s = cos(tilt), sin(tilt)

    def q(a, b):
        return x + a * c - b * s, y + a * s + b * c

    p.flat([q(-w, -h - 0.06), q(w, -h - 0.06), q(w, h + 0.10), q(-w, h + 0.10)], rgb(GREEN, 0.18))
    for side, tone in ((-1, 0.95), (1, 0.78)):
        p.flat([q(0, -h + 0.06), q(side * w * 0.95, -h), q(side * w * 0.95, h), q(0, h + 0.06)], rgb(LINEN, tone))
        for i in range(7):
            b = -h * 0.72 + i * h * 0.24
            p.stroke([q(side * w * 0.14, b + 0.03), q(side * w * 0.82, b)], 0.035, (0.35, 0.28, 0.22), 0.55)
    p.stroke([q(0, -h + 0.05), q(0, h + 0.08)], 0.05, (0.35, 0.30, 0.25), 0.8)


def scroll(p, x, y, length, sag=0.5, palette=LINEN):
    pts = spline([(x, y), (x + length * 0.3, y + sag), (x + length * 0.65, y + sag * 0.6), (x + length, y + sag * 1.7)], False)
    p.volume([((*a, 0.20), (*b, 0.20)) for a, b in zip(pts, pts[1:])], palette, blend=0.04, shade=0.12, gain=0.8)
    for e in (pts[0], pts[-1]):
        p.volume([((e[0], e[1] - 0.24, 0.13), (e[0], e[1] + 0.24, 0.13))], palette, shade=0.08)


def throne(p, x0, width, base, name, seed):
    """A marble seat, its seer, attendants and nameplate. base is the springing's y."""
    cx = x0 + width / 2
    k = SEERS[name]
    top = base - 17.3
    p.block(x0, top, x0 + width, base, 0.62)
    p.block(x0 + 0.25, top + 2.4, x0 + width - 0.25, base - 2.6, 0.74)
    seat = width / 2 - 2.55
    # Shadowed niche behind the figure, with a carved shell.
    p.block(cx - seat, top + 2.9, cx + seat, base - 2.9, 0.42, VIOLET)
    p.block(cx - seat + 0.25, top + 3.2, cx + seat - 0.25, base - 2.9, 0.52, VIOLET)
    for i in range(-5, 6):
        a = i * 0.27
        p.stroke([(cx, top + 5.6), (cx + sin(a) * (seat - 0.3), top + 5.6 - cos(a) * 2.2)], 0.17,
                 rgb(VIOLET, 0.72 if i % 2 else 0.40), 0.7)
    for s in (-1, 1):
        x = cx + s * (seat + 1.10)
        p.molding(x - 0.95, top + 2.6, x + 0.95, base - 2.9, [(0.10, 0.95), (0.10, 0.40), (0.60, 0.80), (0.10, 0.94), (0.10, 0.34)])
        p.block(x - 0.62, top + 3.3, x + 0.62, top + 6.5, 0.44)
        putto_pier(p, x, top + 5.35)
        p.molding(x - 1.0, top + 6.7, x + 1.0, top + 7.3, [(1, 0.95), (1, 0.4), (1.4, 0.8), (0.5, 0.2)])
        p.block(x - 0.70, top + 7.7, x + 0.70, base - 5.2, 0.56)
        p.frame(x - 0.70, top + 7.7, x + 0.70, base - 5.2, 0.16)
        baluster(p, x, top + 8.1, base - 5.6)
        p.molding(x - 1.0, base - 4.9, x + 1.0, base - 4.2, [(1, 0.95), (1, 0.45), (1.4, 0.82), (0.5, 0.25)])
    entablature(p, x0, x0 + width, top, top + 2.35)
    egg(p, x0 + 0.1, x0 + width - 0.1, top + 2.52)
    # Footrest and plinth.
    p.molding(x0 + 0.6, base - 3.35, x0 + width - 0.6, base - 2.55, [(0.8, 0.97), (0.5, 0.35), (1.3, 0.76), (0.4, 0.2)])
    p.block(x0, base - 2.55, x0 + width, base, 0.52)
    p.frame(x0 + 0.35, base - 2.4, x0 + width - 0.35, base - 0.25, 0.16)
    u, y = 1.60, base - 8.35
    old, woman, flip = k.get("old", False), k.get("woman", False), k.get("flip", False)
    # Attendant spirits read and whisper behind the shoulders.
    for s in (-1, 1):
        person(p, cx + s * 1.95, y - 2.0, 0.74, "putto", skin=FAIR, hair=FAIR_HAIR if s < 0 else BROWN_HAIR, flip=s > 0,
               dress=k["extra"] if s < 0 else k["over"], size=1.35, look=0.7)
    p.molding(cx - 2.3, y + 0.5, cx + 2.3, y + 1.6, [(0.5, 0.9), (0.4, 0.4), (2, 0.66)])
    if k["prop"] == "raised":
        codex(p, cx + 0.25, y - 5.6, 1.55, 0.95, 0.06)
    layers = {"leg:A": [cloak(k["extra"])] if k["pose"] != "lifter" else [], "torso": [lap(k["over"])]}
    if k["prop"] in ("book", "folio"):
        def book(f):
            q = f.at((0.0, -0.32))
            codex(p, *q, 0.80 * (1.25 if k["prop"] == "folio" else 1), 0.52, 0.10 if flip else -0.10)
        layers["torso"].append(book)
    veil = None
    if woman and name != "LIBICA":
        veil = LINEN if name == "DELPHICA" else k["extra"]
    person(p, cx, y, u, k["pose"], skin=FAIR if woman else (TAN if old else SKIN), flip=flip, female=woman, veil=veil,
           hair=GREY_HAIR if old and not woman else (BROWN_HAIR if seed % 2 else FAIR_HAIR),
           beard=GREY_HAIR if old and not woman else (BROWN_HAIR if name == "ESAIAS" else None),
           dress=k["dress"], sleeve=k["dress"] if name not in ("LIBICA", "IONAS", "DELPHICA") else None,
           after=layers, size=1.14)
    if k["prop"] == "scroll":
        scroll(p, cx - 2.2 if flip else cx - 0.6, y - 1.0, 2.8, 0.45)
    elif k["prop"] == "lectern":
        codex(p, cx - 2.55, y - 1.1, 0.75, 0.62, -0.25)
        p.stroke([(cx - 2.55, y - 0.4), (cx - 2.6, y + 3.4)], 0.18, rgb(STONE, 0.8))
    elif k["prop"] == "fish":
        p.volume([((cx + 1.4, y + 1.7, 0.30), (cx + 2.7, y + 0.9, 0.62)), ((cx + 2.7, y + 0.9, 0.62), (cx + 3.7, y - 0.4, 0.42)),
                  ((cx + 1.4, y + 1.7, 0.2), (cx + 0.9, y + 2.4, 0.34))], SLATE, blend=0.12, shade=0.25,
                 anchors=[(cx + 3, y - 3, 60, 1)], depth=0.05)
        p.stroke([(cx + 3.55, y - 0.35), (cx + 3.62, y - 0.32)], 0.14, (0.95, 0.9, 0.7))
        foliage(p, cx - 2.3, y - 3.4, 1.0, 77, count=60)
    p.block(cx - 3.35, base - 1.95, cx + 3.35, base - 0.62, 0.90, LINEN)
    p.frame(cx - 3.35, base - 1.95, cx + 3.35, base - 0.62, 0.14, GILT)
    p.text(name, cx, base - 1.29, 0.90, (0.23, 0.15, 0.10))


def ignudo(p, x, y, seed, flip):
    p.molding(x - 1.05, y + 0.30, x + 1.05, y + 1.35, [(0.6, 0.96), (0.3, 0.36), (1.6, 0.74), (0.3, 0.3)])
    cloth = CLOTHS[seed % len(CLOTHS)]
    p.cloth([(x - 1.0, y + 0.1), (x + 0.2, y - 0.35), (x + 1.05, y + 0.15), (x + 1.15, y + 1.15), (x + 0.2, y + 0.75),
             (x - 0.95, y + 1.35)], cloth, [(x, y - 1.4, 16, 1)], round_=0.24, depth=0.08)
    # Oak garlands and acorns, a della Rovere device.
    gx = x + (1.15 if flip else -1.15)
    foliage(p, gx, y + 1.55, 0.62, seed + 70, count=42)
    rng = np.random.default_rng(seed)
    for _ in range(5):
        ax, ay = gx + rng.uniform(-0.45, 0.45), y + 1.55 + rng.uniform(-0.35, 0.35)
        p.volume([((ax, ay, 0.085), (ax, ay + 0.09, 0.05))], GILT, shade=0.03)
    pose = ("ignudo_a", "ignudo_b", "ignudo_c", "ignudo_a", "ignudo_c")[seed % 5]
    person(p, x, y, 0.80, pose, flip=flip, skin=(SKIN, FAIR, TAN)[seed % 3], hair=(BROWN_HAIR, FAIR_HAIR)[seed % 2],
           turn=rng.uniform(-0.08, 0.08), after={"leg:B" if pose == "ignudo_a" else "leg:A": [sash(CLOTHS[(seed + 3) % 7])]})


def seer_bay(name, ppm, seed, side):
    """Upright throne, cornice and two ignudi beside a small history."""
    width, height = SMALL + 2 * RIB, EDGE - 4.9
    p = Picture(width, height, ppm)
    base = height
    top = base - (EDGE - CORNICE)
    p.block(0, 0, width, top, 0.70)
    for x in (0, width - RIB):
        p.molding(x, 0, x + RIB, top, RIBS[::-side])
    p.block(RIB, 0, width - RIB, top, 0.44, VIOLET)
    throne(p, 0, width, base, name, seed)
    entablature(p, 0, width, base - (EDGE - HALF), top + 0.02)
    x, y = width / 2, top - 2.45
    for s in (-1, 1):
        for sag, start in ((0.55, -1.7), (0.95, -1.5)):
            ribbon = spline([(x + s * 2.3, y + start), (x + s * 1.45, y + start + sag), (x + s * 0.75, y - 1.05)], False)
            p.volume([((*a, 0.10), (*b, 0.10)) for a, b in zip(ribbon, ribbon[1:])], ROSE, blend=0.03, shade=0.08)
    medallion(p, x, y, 1.28, seed)
    ignudo(p, 1.75, top - 1.25, seed * 2, False)
    ignudo(p, width - 1.75, top - 1.25, seed * 2 + 1, True)
    return p


def ancestors(p, cx, base, seed):
    """A resting family of the ancestors of Christ."""
    cloth = [CLOTHS[i] for i in np.random.default_rng(seed * 11).permutation(len(CLOTHS))]
    u = 1.18

    def skirt(palette):
        return drape([(-0.8, -0.4), (0.8, -0.4), (1.9, 0.1), (2.1, 1.25), (0, 1.42), (-2.0, 1.25), (-1.8, 0.1)], palette,
                     [(1.6, -0.7, 14, 1), (-1.7, -0.6, 14, 1), (0, -1.6, 9, 0.6)])

    person(p, cx + 1.9, base - 2.3 * u, u * 0.92, "huddle", flip=True, skin=TAN, hair=GREY_HAIR,
           beard=GREY_HAIR if seed % 2 else BROWN_HAIR, dress=cloth[2], sleeve=cloth[2], after={"torso": [skirt(cloth[3])]})
    person(p, cx - 0.7, base - 1.9 * u, u, "huddle", skin=FAIR, veil=LINEN if seed % 2 else cloth[4], female=True,
           dress=cloth[0], sleeve=cloth[0], after={"torso": [skirt(cloth[1])]})
    person(p, cx + 0.35, base - 1.55 * u, u * 0.66, "putto", skin=FAIR, hair=FAIR_HAIR, size=1.35, flip=seed % 2 == 0)


def spandrel_bay(ppm, seed):
    width, height = LARGE, EDGE - HALF
    p = Picture(width, height, ppm)
    p.block(0, 0, width, height, 0.70)
    p.block(0.15, 1.5, width - 0.15, height - 0.9, 0.36, VIOLET)
    cx, base = width / 2, height - 1.25
    apex = 4.6
    left, right, tip = (0.75, base), (width - 0.75, base), (cx, apex)
    # Bronze nudes recline in the corners above.
    for x, flip in ((1.95, False), (width - 1.95, True)):
        person(p, x, 6.1, 0.72, ("ignudo_a", "recoil", "ignudo_b")[seed % 3], skin=BRONZE, hair=BRONZE, flip=flip,
               turn=0.62 if flip else -0.62)
    p.flat([left, right, tip], rgb(EARTH, 0.05))
    p.flat([(left[0] + 1.0, base), (right[0] - 1.0, base), (cx, apex + 3.0)], rgb(EARTH, 0.22), 0.7, soften=0.5)
    ancestors(p, cx, base - 0.25, seed)
    p.band([left, tip, right], 1.0)
    p.stroke([(left[0] + 0.42, base), (cx, apex + 0.95), (right[0] - 0.42, base)], 0.11, rgb(GILT, 0.72))
    # Ram skull at the apex, under the cornice.
    p.volume([((cx, apex - 0.75, 0.42), (cx, apex + 0.15, 0.20)), ((cx - 0.25, apex - 0.95, 0.15), (cx - 0.95, apex - 0.55, 0.10)),
              ((cx + 0.25, apex - 0.95, 0.15), (cx + 0.95, apex - 0.55, 0.10))], STONE, blend=0.06, shade=0.15)
    for s in (-1, 1):
        ball(p, cx + s * 0.16, apex - 0.70, 0.07, BRONZE, shade=0)
    entablature(p, 0, width, 0, 1.52)
    p.molding(0, height - 1.3, width, height, [(0.4, 0.96), (0.25, 0.36), (1.0, 0.80), (0.3, 0.45), (0.8, 0.70), (0.2, 0.15)])
    egg(p, 0.1, width - 0.1, height - 0.85)
    return p


def pendentive(ppm, seed):
    """One of four deliverances, an inverted triangle in a corner of the vault."""
    p = Picture(20.0, 17.0, ppm)
    outline = [(1.2, 1.4), (10.0, 0.6), (18.8, 1.4), (15.6, 7.0), (11.6, 13.0), (10.0, 16.2), (8.4, 13.0), (4.4, 7.0)]
    found = p.mask(spline(outline))
    alpha = np.zeros(p.rgb.shape[:2], np.float32)
    alpha[found[0]] = found[3]
    sky(p, (0.55, 0.58, 0.58), (0.34, 0.29, 0.24), 60 + seed, 0.05)
    if seed == 0:  # Judith and her maid with the tent beyond
        p.block(12.2, 1.2, 18, 9, 0.55, STONE)
        person(p, 14.6, 6.3, 0.92, "sleeper", skin=TAN, after={"torso": [sash(LINEN)]})
        person(p, 6.6, 5.6, 1.12, "stand", female=True, skin=FAIR, hair=FAIR_HAIR, dress=GOLD, sleeve=GOLD, after={"torso": [lap(BLUE)]}, look=0.8)
        person(p, 10.2, 5.8, 1.12, "stand", flip=True, female=True, skin=FAIR, hair=FAIR_HAIR, dress=ROSE, sleeve=GREEN, after={"torso": [lap(GREEN)]})
    elif seed == 1:  # David over the giant
        p.cloth([(4, 4.8), (7, 1.7), (10, 1.0), (13, 1.7), (16, 4.8), (13.6, 7.6), (6.4, 7.6)], LINEN, [(10, -1, 26, 1)], round_=0.6)
        person(p, 9.6, 9.3, 1.25, "sleeper", skin=TAN, hair=BROWN_HAIR, beard=BROWN_HAIR, dress=GREEN, after={"torso": [sash(GOLD)]})
        person(p, 10.2, 5.7, 1.05, "reach", hair=FAIR_HAIR, dress=BLUE, look=-0.5, after={"leg:B": [sash(ORANGE)]})
        p.stroke([(12.4, 2.8), (15.0, 1.7)], 0.20, rgb(LINEN, 0.95))
    elif seed == 2:  # The brazen serpent
        p.stroke([(10.6, 1.2), (10.4, 8.4)], 0.32, rgb(BARK, 0.62))
        coil = [(10.5 + 0.75 * sin(i * 0.8), 1.6 + i * 0.21) for i in range(20)]
        p.volume([((*a, 0.21), (*b, 0.21)) for a, b in zip(coil, coil[1:])], GILT, blend=0.05)
        poses = ("reach", "pray", "recoil", "reach", "ignudo_b", "recoil", "turner")
        for i, (x, y) in enumerate(((5.2, 4.8), (7.4, 5.6), (13.4, 5.2), (15.4, 4.6), (9.2, 8.2), (12.0, 8.2), (10.4, 11.0))):
            person(p, x, y, 0.88, poses[i], flip=x > 10.4, skin=(SKIN, FAIR, TAN)[i % 3], after={"leg:B": [sash(CLOTHS[i])]},
                   dress=CLOTHS[(i + 2) % 7] if i % 2 else None)
    else:  # Haman, foreshortened
        p.block(3, 1, 7.6, 9, 0.5, STONE)
        trunk(p, [(12.3, 9.0), (11.6, 4.0), (12.0, 1.2)], (0.30, 0.24, 0.16))
        person(p, 11.7, 6.2, 1.20, "reach", after={"leg:B": [sash(GOLD)]}, turn=-0.12)
        person(p, 6.0, 5.6, 0.92, "turner", dress=RED, sleeve=RED, after={"torso": [lap(GOLD)]}, hair=GREY_HAIR, beard=GREY_HAIR)
        person(p, 15.3, 4.8, 0.86, "huddle", female=True, flip=True, dress=GREEN, sleeve=GREEN, after={"torso": [lap(ROSE)]})
    ring = spline(outline)
    p.band([*ring, ring[0]], 0.9)
    p.stroke([*ring, ring[0]], 0.10, rgb(GILT, 0.75))
    grown = ndimage.binary_dilation(alpha > 0.5, iterations=max(1, int(0.42 * ppm)))
    return p, ndimage.gaussian_filter(grown.astype(np.float32), 0.7)


# The vault ----------------------------------------------------------------------
def craquelure(shape, ppm, seed):
    """Fine plaster cracks from warped cell borders. Returns darkening from 0 to 1."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    for cell, weight in ((2.6, 0.55), (0.85, 0.30)):
        step = cell * ppm
        gy, gx = np.mgrid[-1 : shape[0] / step + 2, -1 : shape[1] / step + 2]
        seeds = np.stack([(gy + rng.uniform(0, 1, gy.shape)).ravel(), (gx + rng.uniform(0, 1, gx.shape)).ravel()], 1) * step
        tree = cKDTree(seeds)
        wy = noise(shape, 0.5 * ppm, seed + 1) * 0.10 * step
        wx = noise(shape, 0.5 * ppm, seed + 2) * 0.10 * step
        for r in range(0, shape[0], 512):
            rows = np.arange(r, min(r + 512, shape[0]))
            Y, X = np.meshgrid(rows, np.arange(shape[1]), indexing="ij")
            d, _ = tree.query(np.stack([Y + wy[rows], X + wx[rows]], -1).reshape(-1, 2), k=2, workers=-1)
            gap = (d[:, 1] - d[:, 0]).reshape(Y.shape)
            out[rows] = np.maximum(out[rows], weight * np.clip(1.5 - gap, 0, 1))
    return out * smooth(0.5 + 0.55 * noise(shape, 6 * ppm, seed + 5))


def photograph(path):
    """Register the Genesis cycle to the retail crown while retaining both end coves."""
    with Image.open(path) as source:
        if source.size != (1766, 4000):
            raise ValueError("Expected the 1766 × 4000 Commons Sistine_ceiling.jpg")
        photo = source.convert("RGB")
    # CEIL1_H starts at the finial (Noah), CEIL2_H ends at Jonah. U increases
    # with local X on both halves, so Adam stays on the left. The outer strips
    # fold down to the gilded ledge. Keep the full width, including the lunettes.
    # Match the ribs bounding the nine histories, leaving the end figures intact.
    width, height = (n * (s - 2 * GUTTER) for n, s in zip(GRID, TILE))
    image = Image.new("RGB", (width, height))
    ribs = [(0, 0), (540, round(0.11 * height)), (3370, round(0.88 * height)), (4000, height)]
    for (a, top), (b, bottom) in zip(ribs, ribs[1:]):
        strip = photo.resize((width, bottom - top), Image.Resampling.LANCZOS, box=(0, a, photo.width, b))
        image.paste(strip, (0, top))
    image = image.filter(ImageFilter.UnsharpMask(radius=1.1, percent=55, threshold=3))
    pigment = np.asarray(image, np.float32) / 255
    return np.clip(pigment * np.array([1.012, 1.0, 0.982], np.float32), 0, 1)


def vault(ppm=56, report=lambda text: None):
    if path := os.environ.get("SISTINE_PHOTO"):
        report("Mapping the Commons ceiling photograph")
        return photograph(path)
    whole = Picture(SPAN, LENGTH, ppm)
    whole.block(0, 0, SPAN, LENGTH, 0.70)
    middle = SPAN / 2

    def put(p, x, y, turns=0, alpha=None):
        """Paste a finished picture with its top-left corner at x, y after quarter turns."""
        image = np.rot90(p.rgb, turns)
        r, c = round(y * ppm), round(x * ppm)
        H, W, _ = whole.rgb.shape
        r0, c0 = max(r, 0), max(c, 0)
        r1, c1 = min(r + image.shape[0], H), min(c + image.shape[1], W)
        part = image[r0 - r : r1 - r, c0 - c : c1 - c]
        if alpha is None:
            whole.rgb[r0:r1, c0:c1] = part
        else:
            a = alpha[r0 - r : r1 - r, c0 - c : c1 - c, None]
            whole.rgb[r0:r1, c0:c1] = whole.rgb[r0:r1, c0:c1] * (1 - a) + part * a

    # Corner deliverances point down into the four corners.
    turns = {(-1, -1): 225, (1, -1): 135, (-1, 1): -45, (1, 1): 45}
    for seed, ((sx, sy), angle) in enumerate(turns.items()):
        # Dark marble fields and bronze figures frame each deliverance.
        x0, y0 = (0.0 if sx < 0 else middle + 8.3), (0.0 if sy < 0 else LENGTH - START)
        x1, y1 = x0 + middle - 8.3, y0 + START
        whole.frame(x0, y0, x1, y1, 0.9)
        whole.block(x0 + 0.9, y0 + 0.9, x1 - 0.9, y1 - 0.9, 0.40, VIOLET)
        whole.frame(x0 + 1.0, y0 + 1.0, x1 - 1.0, y1 - 1.0, 0.14, GILT)
        inner = (x1 - 2.6 if sx < 0 else x0 + 2.6, y1 - 2.7 if sy < 0 else y0 + 2.7)
        medallion(whole, *inner, 1.45, 50 + seed)
        p, a = pendentive(ppm * 0.90, seed)
        rgba = np.dstack([np.clip(p.rgb, 0, 1) * a[..., None], a])
        spun = np.clip(ndimage.rotate(rgba, angle, reshape=True, order=1), 0, 1)
        q = Picture(spun.shape[1] / ppm, spun.shape[0] / ppm, ppm)
        q.rgb = spun[..., :3] / np.maximum(spun[..., 3:], 1e-3)
        x, y = middle + sx * 18.6, LENGTH / 2 + sy * (LENGTH / 2 - 8.7)
        put(q, x - q.w / 2, y - q.h / 2, 0, spun[..., 3])
        report(f"Pendentive {seed + 1}")

    # End thrones. Zechariah's feet point to the end wall at the top of the plan.
    for name, y, half_turns in (("ZACHERIAS", 0.0, 2), ("IONAS", LENGTH - START, 0)):
        p = Picture(16.6, START, ppm)
        throne(p, 2.3, 12.0, START, name, 90 + half_turns)
        for x in (0.0, 14.3):
            p.molding(x, 0, x + 2.3, START, [(0.2, 0.9), (0.1, 0.35), (1.0, 0.78), (0.1, 0.95), (0.2, 0.4)])
        entablature(p, 0, 16.6, 0, 1.75)
        put(p, middle - 8.3, y, half_turns)
        report(name)

    # Central histories between broad transverse ribs.
    strip = Picture(2 * HALF, RIB, ppm)
    strip.molding(0, 0, 2 * HALF, RIB, RIBS)
    y = START
    bays = []
    for i, paint in enumerate(HISTORIES):
        small = i % 2 == 0
        size = SMALL if small else LARGE
        put(strip, middle - HALF, y)
        y += RIB
        bays.append((small, y))
        half = 4.9 if small else HALF
        border = Picture(2 * half, size, ppm)
        border.frame(0, 0, 2 * half, size, 0.45)
        border.frame(0.33, 0.33, 2 * half - 0.33, size - 0.33, 0.13, GILT)
        put(border, middle - half, y)
        p = Picture(2 * half - 0.9, size - 0.9, ppm)
        paint(p)
        put(p, middle - half + 0.45, y + 0.45)
        y += size
        report(paint.__doc__)
    put(strip, middle - HALF, y)

    left = ("IOEL", "ERITHRAEA", "EZECHIEL", "PERSICHA", "HIEREMIAS")
    right = ("DELPHICA", "ESAIAS", "CVMAEA", "DANIEL", "LIBICA")
    for i, (small, y) in enumerate(bays):
        for side, names in ((-1, left), (1, right)):
            p = seer_bay(names[i // 2], ppm, i + (10 if side > 0 else 1), side) if small else spandrel_bay(ppm, i + (3 if side > 0 else 0))
            put(p, 0 if side < 0 else SPAN - p.h, y - RIB if small else y, side)
        report(f"Bay {i + 1}")

    # Aged plaster: pigment drift, brushwork and restrained cracking.
    out = whole.rgb
    shape = out.shape[:2]
    out *= 1 + 0.030 * noise(shape, 5 * ppm, 401)[..., None] * np.array([1, 0.95, 0.8], np.float32)
    out *= 1 + 0.020 * noise(shape, 0.22 * ppm, 402, 2)[..., None]
    grey = out @ np.array([0.30, 0.58, 0.12], np.float32)
    out += (grey[..., None] * np.array([1.05, 1.0, 0.90], np.float32) - out) * 0.10
    out *= 1 - 0.42 * craquelure(shape, ppm, 403)[..., None]
    return np.clip(np.clip(out, 0, 1) ** 0.94 * np.array([1.02, 1.0, 0.965], np.float32), 0, 1)


def tiles(master):
    """Cut a master into runtime maps with duplicated gutters against wrapped filtering."""
    inner = (TILE[0] - 2 * GUTTER, TILE[1] - 2 * GUTTER)
    size = (inner[0] * GRID[0], inner[1] * GRID[1])
    image = Image.fromarray((master * 255 + 0.5).astype(np.uint8)).resize(size, Image.Resampling.LANCZOS)
    wide = np.pad(np.asarray(image), ((GUTTER, GUTTER), (GUTTER, GUTTER), (0, 0)), "edge")
    for row in range(GRID[1]):
        for col in range(GRID[0]):
            r, c = row * inner[1], col * inner[0]
            yield Image.fromarray(wide[r : r + TILE[1], c : c + TILE[0]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--ppm", type=int, default=56, help="Painted pixels per metre before reduction")
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    master = vault(args.ppm, lambda text: print(text, flush=True))
    Image.fromarray((master * 255 + 0.5).astype(np.uint8)).save(args.folder / "vault.png")
    for i, image in enumerate(tiles(master), 1):
        image.save(args.folder / f"fresco_{i}.png")


if __name__ == "__main__":
    main()
