"""Generate the five sector vaults and their orbital maps from periodic noise.

Run python -m tools.studio.wave55_skies [map ...] to regenerate the PNGs.
Only the encoded luminance ranks and swatches come from Study 55-1.
"""

import argparse

import numpy as np
from PIL import Image

from tools.glide import worlds
from .atmosphere import TAU, coordinates, ease, fBm, paint, starlight, vortex

# Seed, fraction below Y=5, mean Y, diffuse gas, dust, bright knot, core (neutral PAL).
VAULTS = {
    "shoal": (5117, .8679, 3.632, "0c182c", "94582c", "604020", "a89464"),
    "industrial": (912, .7775, 6.900, "282030", "a87c30", "946840", "c0b098"),
    "hera": (113, .6737, 8.093, "2c2434", "742c18", "6c6064", "7c7874"),
    "olympus": (729, .6533, 13.062, "88301c", "982400", "94582c", "9c7848"),
    "nereus": (835, .6677, 13.605, "385858", "487070", "607c78", "88a4a4"),
}
Y = np.array([.2126, .7152, .0722], dtype=np.float32)


def structure(name, x, y):
    """Broad emission regions on a torus, with no straight chart boundaries."""
    if name == "industrial":
        return np.cos(x + y + .82 * np.sin(y)) + .57 * np.sin(x - y)
    if name == "hera":
        shell = np.cos(x) + .75 * np.cos(y + .52 * np.sin(x))
        return .53 * np.sin(y) - 1.6 * abs(shell - .65)
    if name == "shoal":
        return 1.2 * np.cos(x - y + .49 * np.cos(x + y)) + .44 * np.cos(2*y)
    if name == "olympus":
        return np.sin(x - .92 * np.cos(y)) + .65 * np.cos(x + 2*y)
    return .86 * np.cos(y + .75 * np.sin(x)) - .47 * np.cos(x - y)


def vault(name, u, v):
    seed, dark, mean, *colors = VAULTS[name]
    gas, dust, knot, core = (np.array(list(bytes.fromhex(c)), np.float32) for c in colors)
    a = fBm(u, v, 4, 4, seed, 6)
    b = fBm(u, v, 5, 5, seed + 1, 6)
    x, y = u + .06 * a, v + .06 * b
    cloud = fBm(x, y, 8, 9, seed + 2, 8, .61)
    veil = fBm(x + .016 * cloud, y - .015 * cloud, 24, 31, seed + 3, 6, .63)
    grain = fBm(u + .002 * veil, v + .003 * cloud, 125, 117, seed + 4, 4, .7)
    shock = np.exp(-8 * abs(veil + .13 * grain))
    soot = ease(.04, .85, b - .55 * cloud + .39 * veil)
    density = (structure(name, TAU*x, TAU*y) + .62 * a + .51 * cloud
               + .25 * veil + .105 * grain + .26 * shock - .68 * soot)

    # Map density ranks to light. Keep the warm, opaque lanes spatially
    # independent of the hottest cores, even at the same brightness.
    # Include the stellar point spread in the ranks so even faint stars
    # count against the sector's black coverage.
    stars = starlight(np.zeros((*u.shape, 3), np.float32), np.random.default_rng(seed + 5))
    flux = stars @ Y
    density = np.maximum(density, np.median(density) + np.log1p(flux) * .55)
    stops = np.quantile(density, [.56, dark, .95, .99, 1])
    light = np.interp(density, stops, [0, 5, gas @ Y, knot @ Y, core @ Y]).astype(np.float32)
    # Fit the midtone curve on a subsample while pinning all five stops.
    def expose(values, power):
        a = np.minimum(values / 5, 1)
        b = np.clip((values - 5) / (gas @ Y - 5), 0, 1)
        return values + 5 * (a**2 - a) + (gas @ Y - 5) * (b**power - b)

    lo, hi = .5, 4.
    for _ in range(12):
        power = (lo + hi) / 2
        if expose(light[::5, ::5], power).mean() > mean:
            lo = power
        else:
            hi = power
    light = expose(light, power)
    tint = paint(gas, dust, ease(.12, .86, veil + .38 * a + .16 * grain)
                 * ease(.3 * (gas @ Y), gas @ Y, light))
    tint = paint(tint, knot, ease(gas @ Y, knot @ Y, light))
    tint = paint(tint, core, ease(knot @ Y, core @ Y, light))
    tint = paint(tint, stars * (100 / np.maximum(flux, 1))[..., None], ease(1, 25, flux))
    pixels = np.rint(tint * (light / (tint @ Y))[..., None])
    # Integer RGB rounding can put a broad shelf of faint indigo on the
    # wrong side of Y=5. One green code covers the maximum rounding error.
    pixels[..., 1] += (light >= 5).astype(np.float32) - (pixels @ Y >= 5)
    return pixels


def atmosphere(name, u, v):
    """Latitude-dependent jet streams roll into cyclones above the surface."""
    seed = {"emerald": 311, "ophelia": 921, "gas_giant": 442}[name]
    giant = name == "gas_giant"
    rng = np.random.default_rng(seed)
    x = u + (.005 if giant else .031) * np.sin(9 * TAU * v)
    y = v + (.008 if giant else .032) * fBm(u, v, 9, 7, seed, 6)
    for i in range(15):
        r = rng.uniform(.011, .04)
        x, y, _ = vortex(x, y, rng.random(), rng.uniform(.1, .9),
                         r, 1.4 * r, (-1)**i * rng.uniform(1.8, 5.2))
    if giant:
        x, y, eye = vortex(x, y, .583, .612, .064, .055, -4.6)
    else:
        x, y, eye = vortex(x, y, .394, .374, .049, .067, -5.3)
    weather = fBm(x, y, 14, 42 if giant else 17, seed + 1, 7, .59)
    silk = fBm(x + .009 * weather, y + .006 * weather, 43, 116, seed + 2, 5, .62)
    swirl = .7 * weather + .45 * silk
    if giant:
        lat = TAU * (y + .003 * swirl)
        belts = (.55 * np.sin(11 * lat) + .31 * np.cos(23 * lat)
                 + .12 * np.sin(72 * lat) + .067 * np.sin(221 * lat))
        body = paint((68, 49, 61), (192, 128, 78), ease(-1, .16, belts + .36 * swirl))
        body = paint(body, (255, 232, 184), ease(-.2, .95, belts + .42 * swirl))
        body = paint(body, (146, 66, 43), ease(.65, .12, eye + .14 * swirl))
        white = ease(.51, 1.16, swirl)
    else:
        jade = name == "emerald"
        depth, reef, land = (((4, 38, 48), (18, 159, 116), (97, 155, 60)) if jade
                             else ((8, 21, 54), (42, 108, 154), (158, 119, 100)))
        rock = fBm(u, v, 9, 5, seed + 3, 9, .64)
        relief = fBm(u + .041 * rock, v + .045 * rock, 19, 10, seed + 4, 7, .63)
        level = rock + .37 * relief
        body = paint(depth, reef, ease(-.8, .46, level))
        body = paint(body, land, ease(.43, .49, level))
        body *= (1 + .24 * relief)[..., None]
        white = ease(-.09, 1.04, swirl + .16 * np.cos(11 * TAU * y))
        body *= (1 - .31 * np.roll(white, (4, -4), axis=(0, 1)))[..., None]
    rim = np.exp(-((eye - .31 + .056 * silk) / .16)**2)
    body = paint(body, (241, 246, 232), np.maximum(.68 * rim, white))
    return paint(body, (184, 177, 162) if giant else (204, 231, 232),
                 ease(.365, .498, abs(v - .5)))


def build(name, width):
    from .atmosphere import cratered

    u, v = coordinates(width, name in VAULTS)
    if name in VAULTS:
        pixels = vault(name, u, v)
    elif name in ("moon11", "moon08"):
        pixels = cratered(u, v, name)
    else:
        pixels = atmosphere(name, u, v)
    return Image.fromarray(np.clip(pixels.round(), 0, 255).astype(np.uint8))


def main():
    maps = {name: w for slot, (name, w, _) in worlds.MAPS.items() if slot == 16 or 18 <= slot <= 26}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*")
    for name in parser.parse_args().names or maps:
        if name not in maps:
            parser.error(f"Unknown sector map {name}")
        print(name, flush=True)
        build(name, maps[name]).save(worlds.ROOT / (name + ".png"))


if __name__ == "__main__":
    main()
