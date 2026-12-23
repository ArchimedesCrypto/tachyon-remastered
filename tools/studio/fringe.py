"""Original sky fields for the first Fringe route.

All coordinates are angular chart positions. Warp the density before sampling
fine filaments, then attenuate the glow behind the foreground dust.
"""

import numpy as np

from .atmosphere import ease, fBm, paint, rgb, starlight

SEEDS = {
    "spire": 9146,
    "coronet": 2626,
    "furnace": 7289,
    "shoal": 5117,
    "cinder": 21745,
}


def mist(u, v, seed):
    a = fBm(u, v, 4, 4, seed, 6, 0.57)
    b = fBm(u, v, 5, 4, seed + 1, 6, 0.56)
    x = u + 0.037 * a
    y = v + 0.037 * b
    eddy = fBm(x, y, 9, 11, seed + 3, 7, 0.62)
    hair = fBm(x + 0.012 * eddy, y - 0.008 * a, 31, 27, seed + 6, 6, 0.62)
    grit = fBm(u + 0.003 * eddy, v - 0.003 * hair, 114, 93, seed + 9, 4, 0.71)
    mass = 0.34 + 0.75 * ease(-1.04, 1.15, eddy + 0.44 * hair + 0.19 * grit)
    fibres = np.exp(-np.abs(hair + 0.15 * grit) * 7.0)
    lanes = ease(0.32, 0.96, 0.76 * b - 0.48 * eddy + 0.23 * hair + 0.08 * grit)
    return x - 0.5, y - 0.5, a, b, mass, fibres, lanes


def glow(d, width):
    return np.exp(-((d / width) ** 2))


def spire(x, y, a, b, mass, fibres):
    # Pale ribbons cross a dark wine-coloured bank above the Alpha berths.
    across = x + 0.54 * y + 0.10 * np.sin(8.1 * y + 0.11 * a)
    wake = glow(across - 0.02, 0.23) * glow(y, 0.39)
    stream = across - 0.079 * b - 0.016 * fibres
    band = glow(stream - 0.06, 0.054) + 0.7 * glow(stream + 0.036, 0.023)
    edge = glow(stream - 0.057, 0.0055) + 0.5 * glow(stream + 0.047, 0.006)
    violet = paint((17, 17, 51), (80, 27, 83), ease(-0.72, 0.54, a + 1.1 * y))
    radiance = wake * mass * (0.72 + 0.19 * fibres)
    light = radiance[..., None] * violet
    light += (radiance * (0.76 * band + 0.42 * edge))[..., None] * rgb((41, 57, 97))
    return light


def coronet(x, y, a, b, mass, fibres):
    # A broken rose-coloured shell, cut by blue reflection filaments.
    p = 0.77 * x + 0.56 * y
    q = 0.87 * y - 0.63 * x
    radius = np.sqrt(p * p + (1.14 * q) ** 2)
    rim = 0.239 + 0.013 * a - 0.012 * b
    span = glow(radius - rim, 0.108)
    crest = glow(radius - rim, 0.035) + 0.40 * glow(radius - rim + 0.024, 0.008)
    shock = glow(radius - rim - 0.068 - 0.011 * b, 0.013)
    wedge = ease(-0.39, 0.026, p - 0.36 * q - 0.085 * a)
    thermal = glow(p + 0.009, 0.19) * glow(q - 0.215, 0.145)
    cool = paint((42, 27, 84), (47, 90, 153), ease(-0.85, 0.95, b + 2.1 * p))
    cloud = (0.53 + 0.39 * wedge) * mass
    light = (span * cloud * (0.91 + 0.26 * fibres))[..., None] * cool
    light += (cloud * (0.55 * crest + 0.23 * shock))[..., None] * rgb((173, 63, 62))
    light += (thermal * (0.48 * span + 0.60 * crest) * mass)[..., None] * rgb(
        (129, 84, 42)
    )
    return light


def furnace(x, y, a, b, mass, fibres):
    # Orange dust curtains seen through a broad, cooler foreground veil.
    p = 0.81 * x - 0.58 * y
    q = 0.58 * x + 0.81 * y
    spine = q - 0.078 * np.cos(9.4 * p) - 0.043 * a
    trail = glow(spine, 0.158) * glow(p + 0.05, 0.39)
    hot = glow(p - 0.068, 0.184) * glow(spine, 0.073)
    fold = glow(spine - 0.14 + 0.062 * p, 0.032) + 0.48 * glow(spine + 0.16, 0.016)
    edge = glow(spine - 0.129 + 0.052 * p, 0.004)
    dust = paint((65, 17, 18), (150, 81, 29), ease(-0.76, 0.87, a + 0.47 * b))
    light = (trail * mass * (0.93 + 0.31 * fibres))[..., None] * dust
    light += (hot * mass * (0.6 + 0.53 * fibres))[..., None] * rgb((119, 103, 57))
    light += ((0.59 * fold + 0.39 * edge) * mass * glow(p, 0.29))[..., None] * rgb(
        (44, 78, 134)
    )
    return light


def shoal(x, y, a, b, mass, fibres):
    # Independence. Two overlapping bubbles of ionised gas, separated by a
    # dark cold front. Let the two open arcs fade out in different directions.
    p = 0.89 * x - 0.456 * y
    q = 0.456 * x + 0.89 * y
    near = np.hypot(p + 0.237, (q + 0.123) * 0.87) - 0.304 - 0.028 * a
    far = np.hypot((p - 0.184) * 0.81, q - 0.177) - 0.219 + 0.018 * b
    front = q - 0.117 * np.sin(7.8 * p) - 0.015 * a
    extinction = 1.0 - 0.78 * glow(front - 0.024, 0.024)
    halo = glow(near, 0.133) * glow(p + 0.02, 0.301)
    teal = (0.38 + 0.51 * glow(near, 0.026) + 0.24 * glow(near + 0.021, 0.005)) * halo
    violet = glow(far, 0.093) * glow(q - 0.08, 0.275) * (0.68 + 0.49 * glow(far, 0.022))
    wisp = glow(front + 0.072 + 0.013 * b, 0.035) * glow(p - 0.11, 0.19)
    light = teal[..., None] * rgb((19, 112, 137))
    light += violet[..., None] * paint(
        (59, 29, 114), (121, 64, 133), ease(-0.75, 0.82, a)
    )
    light += (wisp * (0.28 + 0.78 * fibres))[..., None] * rgb((121, 111, 94))
    return light * (extinction * mass * (0.94 + 0.35 * fibres))[..., None]


def cinder(x, y, a, b, mass, fibres):
    # Letzer. View through a curling ribbon of translucent copper gas.
    # A cold shock line crosses in front of the long plume, then fades.
    p = 0.811 * x - 0.585 * y
    q = 0.585 * x + 0.811 * y
    arc = q - 0.114 * np.sin(8.2 * p + 0.04) + 0.017 * b
    rise = 0.05 + 0.048 * (1.0 + np.sin(p * 13.7 + a * 0.29))
    band = glow(arc, rise) * glow(p + 0.058, 0.327)
    strand = arc + 0.043 * np.sin(11.5 * p + 0.56 * a)
    knot = glow(strand, 0.011) + 0.37 * glow(strand - 0.022, 0.006)
    color = paint((113, 31, 38), (227, 122, 45), ease(-0.65, 0.52, a - 0.2 * b))
    warm = (band * (0.68 + 0.55 * fibres + 0.59 * knot))[..., None] * color
    front = q + 0.112 * np.sin(7.8 * p + 0.67) + 0.013 * a - 0.041
    cool = glow(front, 0.085) * glow(p - 0.14, 0.238)
    edge = glow(front + 0.017, 0.012) + 0.44 * glow(front + 0.034, 0.006)
    teal = (cool * (0.41 + 0.54 * edge + 0.38 * fibres))[..., None] * rgb(
        (34, 131, 161)
    )
    return (warm * (1.0 - 0.82 * cool)[..., None] + teal) * mass[..., None]


def sky(u, v, variant):
    seed = SEEDS[variant]
    x, y, a, b, mass, fibres, lanes = mist(u, v, seed)
    emission = {
        "spire": spire,
        "coronet": coronet,
        "furnace": furnace,
        "shoal": shoal,
        "cinder": cinder,
    }[variant]
    light = emission(x, y, a, b, mass, fibres)
    light *= (1.0 - 0.93 * lanes)[..., None]
    # Hold enough headroom for overlaid target text and landing lights.
    light = 186.0 * np.tanh(light / 186.0)
    light += (0.54 + 0.48 * mass)[..., None] * rgb((2.5, 3.5, 8.6))
    return starlight(light, np.random.default_rng(seed))
