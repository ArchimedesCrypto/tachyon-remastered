"""Procedural terrestrial albedo from public domain coastline vectors and seeded weather."""

import gzip
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from tools.studio.atmosphere import TAU, ease, fBm, paint, vortex

LAND = Path(__file__).resolve().parents[2] / "art/geography/ne_50m_land.geojson.gz"


def coastlines(n):
    """Rasterize the land polygons onto a supersampled longitude-latitude grid."""
    if n < 256 or n > 4096 or n & (n - 1):
        raise ValueError("Invalid world width")
    shape = Image.new("L", (2 * n, n))
    pen = ImageDraw.Draw(shape)
    with gzip.open(LAND, "rt", encoding="utf-8") as source:
        features = json.load(source)["features"]
    for feature in features:
        geometry = feature["geometry"]
        polygons = geometry["coordinates"]
        if geometry["type"] == "Polygon":
            polygons = [polygons]
        elif geometry["type"] != "MultiPolygon":
            raise ValueError("Expected land polygons")
        for polygon in polygons:
            for index, ring in enumerate(polygon):
                points = [((lon + 180) * n / 180, (90 - lat) * n / 180) for lon, lat in ring]
                pen.polygon(points, fill=int(index == 0))
    cells = np.asarray(shape).reshape(n // 2, 2, n, 2)
    return cells.mean(axis=(1, 3), dtype=np.float32)


def shelf(land):
    """Accumulate coastal shallows across the international date line."""
    limit = max(1, land.shape[1] // 256)
    sea = land
    step = 1
    while step <= limit:
        sea = (np.roll(sea, step, 1) + 2 * sea + np.roll(sea, -step, 1)) * 0.25
        # Latitude ends at the poles. Never wrap Antarctica to the Arctic.
        band = np.pad(sea, ((step, step), (0, 0)), mode="edge")
        sea = (band[2 * step :] + 2 * sea + band[: -2 * step]) * 0.25
        step *= 2
    return sea


def zone(longitude, latitude, x, y, width, height):
    return np.exp(-(((longitude - x) / width) ** 2 + ((latitude - y) / height) ** 2))


def ground(u, v):
    land = coastlines(u.shape[1])
    coast = shelf(land)
    lon = u * 360 - 180
    lat = 90 - 180 * v
    sea = fBm(u, v, 22, 15, 781, 6, 0.58)
    base = paint((4, 15, 44), (11, 54, 104), ease(-1.58, 1.47, sea))
    shallow = ease(0.014, 0.59, coast) * ease(68, 24, np.abs(lat))
    base = paint(base, (27, 151, 167), shallow * (0.65 + 0.24 * sea))
    del sea, shallow
    relief = fBm(u, v, 31, 18, 711, 7, 0.64)
    ridge = 1 - np.abs(fBm(u + relief * 0.005, v + relief * 0.009, 81, 39, 712, 5, 0.59))
    humidity = fBm(u, v, 13, 11, 789, 6, 0.63)
    arid = (
        1.26 * zone(lon, lat, 13, 23, 39, 11)
        + zone(lon, lat, 49, 23, 20, 14)
        + zone(lon, lat, 135, -25, 19, 12)
        + zone(lon, lat, 84, 41, 31, 10)
        + zone(lon, lat, -109, 33, 14, 11)
        + zone(lon, lat, 21, -25, 11, 9)
    )
    dry = ease(0.14, 0.98, arid + 0.13 * relief + 0.19 * humidity)
    forest = paint((16, 47, 35), (79, 98, 53), ease(-1.1, 1.3, humidity + 0.28 * ridge))
    dunes = paint((130, 92, 60), (226, 183, 121), ease(-1.15, 1.32, relief + 0.32 * ridge))
    soil = paint(forest, dunes, dry)
    del forest, dunes, arid, dry
    upland = (
        zone(lon, lat, 87, 31, 17, 6)
        + zone(lon, lat, -71, -17, 4, 29)
        + zone(lon, lat, -121, 51, 8, 20)
        + zone(lon, lat, 11, 46, 6, 3)
    )
    height = (0.65 * relief + ridge) * (0.3 + upland)
    slopes = np.clip(np.roll(height, 1, 1) - np.roll(height, -1, 1), -0.65, 0.65)
    soil *= (1 + 0.51 * slopes)[..., None]
    snow = ease(0.97, 1.94, height) * ease(0.12, 0.9, upland)
    soil = paint(soil, (226, 231, 230), snow)
    result = paint(base, soil, land)
    ice = np.maximum(
        ease(66, 80, np.abs(lat) + 6 * humidity + 3 * ridge),
        ease(0.32, 0.76, zone(lon, lat, -43, 72, 16, 11)) * land,
    )
    return paint(result, (222, 236, 246), ice)


def weather(u, v):
    """Cloud fronts, a narrow tropical convergence zone and two spiral storms."""
    latitude = np.abs(v - 0.5)
    air = fBm(u, v, 12, 7, 728, 6)
    x = u + 0.025 * air + 0.028 * np.sin(TAU * 3 * v)
    y = v + 0.029 * fBm(u, v, 14, 8, 164, 6)
    for j in range(8):
        x, y, _ = vortex(
            x,
            y,
            (0.29 + j * 0.701) % 1,
            0.20 + ((j * 0.179) % 0.6),
            0.034,
            0.063,
            (-1 if j % 2 else 1) * 2.07,
        )
    x, y, eye = vortex(x, y, 0.347, 0.398, 0.029, 0.053, -3.34)
    x, y, tail = vortex(x, y, 0.687, 0.595, 0.026, 0.05, 3.12)
    mass = fBm(x, y, 17, 27, 61, 7, 0.55)
    cirrus = fBm(x + 0.012 * mass, y + 0.015 * mass, 64, 85, 611, 5, 0.62)
    streak = fBm(x + 0.003 * cirrus, y, 130, 87, 276, 4, 0.62)
    front = 0.19 * np.sin(TAU * v * 4.5 + air * 1.2) + 0.21 * ease(0.13, 0.33, latitude)
    front += 0.44 * np.exp(-(((latitude - 0.02 * air) / 0.035) ** 2))
    clouds = ease(-0.09, 1.20, mass + 0.47 * cirrus + 0.22 * streak + front)
    for radius in (eye, tail):
        clouds = np.maximum(clouds, 0.96 * np.exp(-(((radius - 0.33 + 0.054 * cirrus) / 0.225) ** 2)))
    return clouds


def earth(u, v):
    base = ground(u, v)
    cloud = weather(u, v)
    delta = max(1, u.shape[1] // 1024)
    shade = 1 - 0.39 * np.roll(cloud, (delta, -delta), axis=(0, 1))
    lit = 1 + 0.23 * np.clip(np.roll(cloud, delta, 1) - np.roll(cloud, -delta, 1), -0.57, 0.57)
    return paint(
        base * shade[..., None],
        np.array([246, 250, 252], dtype=np.float32) * lit[..., None],
        cloud * 0.94,
    )
