"""Paint the maps of the special mission studies. Host only: NumPy, SciPy, Pillow.

The chapel can use a local public-domain ceiling photograph. No retail pixels are used.
"""

from math import pi

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

from tools.studio import sistine_fresco
from tools.studio.fresco import spline


def color(code):
    return np.array([int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def field(h, w, seed, power=1.6, low=1.0, stretch=(1.0, 1.0)):
    """Periodic fractal noise with unit deviation. `low` drops the broadest cycles."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None] * h * stretch[0]
    fx = np.fft.rfftfreq(w)[None, :] * w * stretch[1]
    f = np.hypot(fy, fx)
    gain = np.where(f >= low, 1 / np.maximum(f, 1e-6) ** power, 0)
    out = np.fft.irfft2(np.fft.rfft2(rng.normal(size=(h, w))) * gain, s=(h, w))
    return ((out - out.mean()) / out.std()).astype(np.float32)


def mix(a, b, t):
    t = np.clip(np.asarray(t), 0, 1)
    return a + (b - a) * (t[..., None] if t.ndim == 2 else t)


def soft(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def quantize(image):
    return (np.clip(image, 0, 1) * 255 + 0.5).astype(np.uint8)


# Chapel ----------------------------------------------------------------------
def pantiles(size=768, rolls=10, courses=8):
    y, x = (np.mgrid[:size, :size] + 0.5) / size
    u, v = x * rolls, y * courses
    col, row = np.floor(u).astype(int), np.floor(v).astype(int)
    rng = np.random.default_rng(1475)
    jitter = rng.uniform(-0.07, 0.07, (courses, rolls))
    w = v + jitter[row % courses, col % rolls]
    row = np.floor(w).astype(int) % courses
    fu, fv = u - np.floor(u), w - np.floor(w)
    tint = rng.uniform(0, 1, (courses, rolls))[row, col % rolls]
    tone = rng.normal(0, 1, (courses, rolls))[row, col % rolls]
    base = mix(np.broadcast_to(color("77594f"), (*u.shape, 3)), color("8f6350"), soft(0.45, 0.95, tint))
    base = mix(base, color("6b5c60"), soft(0.42, 0.05, tint) * 0.85)
    barrel = np.sin(pi * fu)
    # Light rests on the covers, with a deep channel between them and a lap shadow per course.
    shade = 0.50 + 0.62 * barrel**0.75
    shade *= 1 - 0.50 * np.exp(-(((fu - 0.0) / 0.055) ** 2)) - 0.50 * np.exp(-(((fu - 1.0) / 0.055) ** 2))
    shade *= 1 - 0.58 * np.exp(-fv / 0.075)
    shade *= 1 + 0.30 * np.exp(-(((fv - 0.945) / 0.03) ** 2))
    shade *= 1 + 0.085 * tone
    grain = field(size, size, 1476, 0.7, 8)
    stain = field(size, size, 1477, 1.5, 2)
    moss = soft(0.7, 2.0, stain + 0.5 * grain) * (0.35 + 0.65 * (1 - barrel))
    out = base * shade[..., None] * (1 + 0.07 * grain + 0.06 * stain)[..., None]
    out = mix(out, color("7c7a5c") * (0.55 + 0.45 * shade[..., None]), moss * 0.6)
    lichen = soft(1.9, 2.5, field(size, size, 1478, 1.1, 14))
    return mix(out, color("b9ad92"), lichen * 0.5)


def stucco(size=512):
    y, x = (np.mgrid[:size, :size] + 0.5) / size
    broad, grain = field(size, size, 1500, 1.5, 1), field(size, size, 1501, 0.55, 12)
    out = mix(np.broadcast_to(color("b49677"), (size, size, 3)), color("c9ad8b"), 0.5 + 0.28 * broad)
    out = mix(out, color("93775a"), soft(0.8, 2.2, -broad) * 0.7)
    # Faint block courses under the lime coat, 1.75 m high and staggered.
    c = y * 8
    r = np.floor(c).astype(int)
    b = x * 4 + 0.5 * (r % 2)
    joint = np.minimum(np.abs(c - np.round(c)) / 8, np.abs(b - np.round(b)) / 4)
    seam = np.exp(-((joint * size / 1.3) ** 2)) * (0.35 + 0.65 * soft(-0.6, 1.2, field(size, size, 1502, 1.2, 3)))
    drip = field(size, size, 1503, 1.25, 2, (5.5, 0.8))
    out *= (1 + 0.055 * grain - 0.15 * seam - 0.15 * soft(0.3, 2.1, drip))[..., None]
    pits = soft(2.1, 2.9, field(size, size, 1504, 0.9, 20))
    return out * (1 - 0.42 * pits)[..., None]


def cells(w, h, across, seed, count):
    """Periodic stones along the first axis, with nearest and second nearest distances."""
    rng = np.random.default_rng(seed)
    seeds = rng.uniform((0, 0), (across, 1), (count, 2))
    ids = np.tile(np.arange(count), 3)
    tree = cKDTree(np.concatenate([seeds + (k * across, 0) for k in (0, -1, 1)]))
    yy, xx = np.mgrid[:h, :w]
    warp = 0.022 * field(h, w, seed + 1, 1.2, 4), 0.022 * field(h, w, seed + 2, 1.2, 4)
    q = np.stack([(xx + 0.5) / w * across + warp[0], (yy + 0.5) / h + warp[1]], -1)
    d, i = tree.query(q, k=2)
    return d[..., 0], d[..., 1], ids[i[..., 0]], rng


def rubble(w=512, h=512):
    near, second, who, rng = cells(w, h, 9 / 4.25, 1510, 150)
    gap = second - near
    tint, tone = rng.uniform(0, 1, 150)[who], rng.normal(0, 1, 150)[who]
    grain = field(h, w, 1511, 0.6, 8)
    out = mix(np.broadcast_to(color("cfc8ba"), (h, w, 3)), color("a89c8c"), soft(0.5, 0.75, tint))
    out = mix(out, color("a07a62"), soft(0.90, 0.93, tint))
    out *= (0.86 + 0.09 * tone + 0.10 * grain)[..., None]
    # Bevelled fracture faces against recessed mortar.
    gy, gx = np.gradient(ndimage.gaussian_filter(np.minimum(gap, 0.07), 1.2, mode="wrap"))
    out *= (1 + np.clip(-(gx + gy) * 18, -0.30, 0.22))[..., None]
    out = mix(out, color("83796c") * (1 + 0.16 * grain[..., None]), soft(0.030, 0.008, gap))
    chips = soft(1.7, 2.4, field(h, w, 1512, 0.8, 18))
    return out * (1 - 0.5 * chips)[..., None]


def hangings(w=512, h=512):
    """One bay of a painted wall: fictive damask between gilded grotesque pilasters."""
    y, x = np.mgrid[:h, :w] + 0.5
    x, y = x / w, y / h
    edge = np.minimum(x, 1 - x)
    grain, broad = field(h, w, 1520, 0.6, 8), field(h, w, 1521, 1.5, 2)
    # Cloth, with vertical folds gathering toward its hooks.
    s = (x - 0.15) / 0.70
    fold = np.sin(2 * pi * (s * 6.5 + 0.22 * np.sin(2 * pi * s * 2 + 1) * (0.4 + y)))
    fold += 0.35 * np.sin(2 * pi * (s * 14 + 0.3 * y + 0.6))
    # Ogival damask: a lattice of gold stems around pomegranate flowers.
    m, n = 2 * pi * s * 3, 2 * pi * y * 3.5
    ogee = np.cos(m) + np.cos(n)
    around = np.arctan2(np.sin(m) * 0.9, np.sin(n))
    motif = soft(0.20, 0.10, np.abs(ogee))
    motif = np.maximum(motif, soft(0.08, 0.0, np.abs(np.abs(ogee) - 1.02 - 0.20 * np.cos(around * 6))) * 0.9)
    motif = np.maximum(motif, soft(1.55, 1.68, np.abs(ogee)))
    motif = np.maximum(motif, 0.55 * soft(0.05, 0.0, np.abs(np.abs(ogee) - 0.45)))
    cloth = mix(np.broadcast_to(color("8d4334"), (h, w, 3)), color("c79a4b"), motif * 0.85)
    cloth = cloth * (0.86 + 0.26 * fold)[..., None]
    hem = soft(0.905, 0.915, y) * (1 - soft(0.955, 0.965, y))
    cloth = mix(cloth, color("dcb765") * (0.86 + 0.24 * fold[..., None]), hem)
    # Shadowed niche behind the cloth.
    out = np.broadcast_to(color("4b4238"), (h, w, 3)).copy()
    sag = 0.135 + 0.030 * np.abs(np.sin(pi * s * 6))
    inside = soft(0.0, 0.006, s) * soft(0.0, 0.006, 1 - s) * soft(0, 0.006, y - sag)
    shadow = ndimage.shift(inside, (6, 6), mode="nearest")
    out *= (1 - 0.35 * shadow)[..., None]
    out = mix(out, cloth, inside)
    # Pilasters straddle the bay boundary.
    p = edge / 0.13
    stone = np.broadcast_to(color("cdbf9f"), (h, w, 3)) * (0.93 + 0.05 * grain + 0.05 * broad)[..., None]
    out = mix(out, stone, soft(1.0, 0.97, p))
    panel = (p < 0.68) & (y > 0.17) & (y < 0.90)
    out = mix(out, color("5c6078") * (0.95 + 0.05 * grain[..., None]), panel.astype(float))
    vine = np.abs(p - (0.32 + 0.20 * np.sin(2 * pi * y * 5)))
    leaf = np.cos(2 * pi * y * 20 + 7 * p) * 0.05 + 0.07
    out = mix(out, color("d9b45c"), panel * soft(leaf + 0.05, leaf, vine))
    out = mix(out, color("e6c56e"), panel * soft(0.09, 0.05, p))
    rim = np.maximum(np.exp(-(((p - 0.68) / 0.035) ** 2)) * ((y > 0.165) & (y < 0.905)),
                     (np.exp(-(((y - 0.168) / 0.005) ** 2)) + np.exp(-(((y - 0.902) / 0.005) ** 2))) * (p < 0.7))
    out = mix(out, color("c8963c"), rim)
    side = np.exp(-(((p - 1.0) / 0.03) ** 2)) * (y > 0.12)
    out = out * (1 - 0.45 * side)[..., None]
    # Entablature above and plinth below run continuously from bay to bay.
    top = soft(0.118, 0.112, y)
    band = np.broadcast_to(color("d6caaa"), (h, w, 3)) * (0.94 + 0.05 * grain[..., None])
    for at, width, depth in ((0.018, 0.006, 0.4), (0.046, 0.004, 0.3), (0.086, 0.004, 0.35), (0.110, 0.005, 0.5)):
        band = band * (1 - depth * np.exp(-(((y - at) / width) ** 2)))[..., None]
    band = mix(band, color("d2a042"), np.exp(-(((y - 0.064) / 0.009) ** 2)) * (0.55 + 0.45 * np.cos(2 * pi * x * 30)))
    out = mix(out, band, top)
    # Broken plaster and soot climb from the torn edge.
    dirt = soft(0.60, 1.05, y + 0.07 * broad)
    out = out * (1 - 0.45 * dirt)[..., None]
    loss = soft(1.9, 2.15, field(h, w, 1522, 1.4, 3) + 1.5 * soft(0.62, 1.0, y))
    out = mix(out, color("b9a88a") * (0.86 + 0.12 * grain[..., None]), loss * 0.85)
    return out


def chapel(density=56, report=lambda text: None):
    master = sistine_fresco.vault(density, report)
    maps = {f"Fresco {i}": np.asarray(tile) for i, tile in enumerate(sistine_fresco.tiles(master), 1)}
    # SHP1 uses the vault's baked vertex normals. Vary matte plaster roughness
    # with one periodic map shared by all eight charts, including their gutters.
    w, h = (s // 2 for s in sistine_fresco.TILE)
    border = sistine_fresco.GUTTER // 2
    grain = field(h - 2 * border, w - 2 * border, 1512, 0.85, 6)
    plaster = np.zeros((h, w, 3), np.float32)
    plaster[..., 1] = 0.86 + 0.035 * np.pad(grain, border, mode="wrap")
    maps["Plaster MR"] = quantize(plaster)
    maps["Roof tile"] = quantize(pantiles())
    maps["Stucco"] = quantize(stucco())
    maps["Masonry"] = quantize(np.concatenate([rubble(), hangings()]))
    return maps


# Mars ------------------------------------------------------------------------
INNER, EDGE = 1012, 6


def polyline(points, x, y):
    """Distance to a path and the interpolated value of its third column."""
    best = np.full(x.shape, 1e9, np.float32)
    value = np.zeros_like(best)
    for (x0, y0, a), (x1, y1, b) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = np.clip(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy), 0, 1)
        d = np.hypot(x - x0 - dx * t, y - y0 - dy * t)
        hit = d < best
        best = np.where(hit, d, best)
        value = np.where(hit, a + (b - a) * t, value)
    return best, value


def mars():
    size = 2 * INNER + 2 * EDGE
    row, col = np.mgrid[:size, :size].astype(np.float32)
    ex, ey = (col + 0.5 - EDGE) / INNER - 1, 1 - (row + 0.5 - EDGE) / INNER
    r = np.hypot(ex, ey)
    fit = np.minimum(1, 0.9985 / np.maximum(r, 1e-6))
    x, y = ex * fit, ey * fit
    z = np.sqrt(np.maximum(0, 1 - x * x - y * y))
    # Stereographic coordinates compress detail toward the limb as on a real globe.
    sx, sy = x / (1 + z), y / (1 + z)

    def globe(seed, power, low, shift=(0, 0), span=1.25):
        tile = field(2048, 2048, seed, power, low)
        at = [((sy + shift[1]) / (2 * span) + 0.5) * 2048, ((sx + shift[0]) / (2 * span) + 0.5) * 2048]
        return ndimage.map_coordinates(tile, at, order=1, mode="wrap")

    warp = globe(301, 1.9, 3), globe(302, 1.9, 3)
    broad = globe(303, 1.75, 3, (0.035 * warp[0], 0.035 * warp[1]))
    rough = globe(304, 1.35, 12, (0.012 * warp[1], 0.012 * warp[0]))
    fine = globe(305, 0.95, 40)

    def bump(cx, cy, w, h):
        return np.exp(-(((x - cx) / w) ** 2) - (((y - cy) / h) ** 2))

    # Composition, in disc coordinates with X right and Y up.
    land = 1.05 * y + 0.34 * x + 0.24 + 0.55 * bump(0.02, -0.12, 0.34, 0.08) + 0.75 * bump(0.42, -0.38, 0.30, 0.10)
    land += -0.55 * bump(-0.75, 0.20, 0.30, 0.60) - 0.35 * bump(0.1, 0.05, 0.55, 0.05) + 0.26 * broad + 0.12 * rough
    for cx, cy, w in ((0.06, 0.34, 0.07), (0.70, 0.14, 0.07), (0.83, 0.27, 0.05), (-0.05, 0.12, 0.05)):
        land -= 0.55 * bump(cx, cy, w, w * 0.6) * (1 + 0.5 * rough)
    ochre = mix(np.broadcast_to(color("9a5c38"), (*x.shape, 3)), color("d08a5a"), 0.52 + 0.24 * broad + 0.16 * rough)
    ochre = mix(ochre, color("dba07e"), soft(0.0, 1.0, bump(0.12, 0.62, 0.36, 0.42) + 0.22 * rough) * 0.75)
    ochre = mix(ochre, color("7a3f27"), soft(0.8, 2.0, -broad + 0.5 * rough) * 0.6)
    green = mix(np.broadcast_to(color("5d6238"), (*x.shape, 3)), color("38431f"), 0.5 + 0.3 * rough)
    green = mix(green, color("7d7650"), soft(0.6, 1.8, broad) * 0.7)
    sea = mix(np.broadcast_to(color("2b4a55"), (*x.shape, 3)), color("162b38"), 0.5 + 0.3 * broad)
    sea = mix(sea, color("47706f"), soft(-0.9, -0.62, land) * 0.75)
    ground = mix(green, ochre, soft(-0.06, 0.24, land))
    ground = mix(ground, color("6b5a4a"), np.exp(-(((land - 0.06) / 0.09) ** 2)) * 0.35)
    wet = soft(-0.60, -0.66, land)
    out = mix(ground, sea, wet)

    height = 0.0075 * broad + 0.0024 * rough + 0.00030 * fine
    rng = np.random.default_rng(77)
    for _ in range(300):
        a, q = rng.uniform(0, 2 * pi), 0.97 * np.sqrt(rng.uniform())
        cx, cy = q * np.cos(a), q * np.sin(a)
        if 0.95 * cy + 0.5 * cx < -0.12:
            continue
        radius = float(np.clip(rng.pareto(2.1) * 0.0062 + 0.0045, 0, 0.046))
        cz = np.sqrt(1 - cx * cx - cy * cy)
        i0, i1 = (int(np.clip((1 - cy - s * radius * 2) * INNER, 0, size)) for s in (1, -1))
        j0, j1 = (int(np.clip((1 + cx + s * radius * 2) * INNER, 0, size)) for s in (-1, 1))
        w = np.s_[i0:i1, j0:j1]
        d = np.sqrt((x[w] - cx) ** 2 + (y[w] - cy) ** 2 + (z[w] - cz) ** 2) / radius
        d = d * (1 + 0.05 * rough[w])
        rim = np.exp(-(((d - 1) / 0.17) ** 2)) - 0.85 * soft(1.0, 0.72, d) + 0.18 * np.exp(-((d / 0.15) ** 2))
        height[w] += radius * 0.13 * rim
        out[w] = mix(out[w], out[w] * 0.78, soft(0.95, 0.6, d) * 0.6)

    # Valles Marineris. Pixel positions follow a 1024 pixel plate of the whole disc.
    px, py = 512 + 467 * x + 3.6 * rough + 1.0 * fine, 512 - 467 * y + 3.6 * warp[0] + 1.2 * fine
    canyon = ((262, 484, 2), (330, 487, 4), (430, 500, 7), (530, 527, 11), (600, 556, 16), (648, 590, 17), (720, 603, 9), (800, 630, 6), (894, 654, 3))
    d, w = polyline(canyon, px, py)
    depth = soft(1.25, 0.62, d / w)
    walls = soft(2.2, 1.0, d / w)
    for branch, gain in ((((648, 580, 7), (646, 535, 5), (640, 492, 2)), 1), (((590, 548, 5), (560, 500, 3), (520, 470, 1.4)), 0.8),
                         (((640, 500, 3), (662, 440, 1.2)), 0.7), (((300, 486, 3), (262, 462, 2), (240, 452, 1)), 0.7),
                         (((470, 512, 6), (520, 548, 5), (585, 575, 4)), 0.9), (((700, 598, 5), (690, 560, 2.2), (712, 530, 1)), 0.7)):
        d, w = polyline(branch, px, py)
        depth = np.maximum(depth, gain * soft(1.3, 0.55, d / w))
        walls = np.maximum(walls, gain * soft(2.4, 1.0, d / w))
    height -= 0.0050 * walls + 0.0060 * depth
    out = mix(out, color("6e3b24"), walls * 0.55)
    out = mix(out, color("1c1230") * (1 + 0.35 * np.clip(rough, -1, 1)[..., None]), depth * 0.93)

    # Relief and the broad fall of sunlight from the upper right.
    gy, gx = np.gradient(ndimage.gaussian_filter(height, 0.8), 1 / INNER)
    sun = np.array([0.52, 0.42, 0.74])
    sun /= np.linalg.norm(sun)
    slope = np.clip(-(gx * sun[0] - gy * sun[1]) * (1 - 0.85 * wet) * 0.9, -0.55, 0.65)
    globe_light = np.clip(x * sun[0] + y * sun[1] + z * sun[2], 0, 1)
    out = out * (1 + slope)[..., None]
    glint = np.clip(globe_light, 0, 1) ** 18 * wet
    out = out + 0.25 * glint[..., None] * color("dce8e8")

    # Clouds, laid down as broken sheets around fixed systems.
    puffs = 0.55 * globe(320, 1.45, 14, (0.05 * warp[0], 0.03 * warp[1])) + 0.45 * globe(321, 1.0, 40, (0.03 * warp[1], 0.0))
    cover = np.zeros_like(x)
    for cx, cy, w, h, gain in ((420, 240, 26, 38, 1), (418, 372, 48, 36, 1.1), (610, 264, 26, 20, 1.1), (815, 247, 34, 30, 1.1), (495, 296, 62, 26, 0.8),
                               (330, 285, 60, 16, 0.75), (318, 238, 42, 16, 0.7), (745, 238, 38, 11, 0.9), (690, 270, 34, 12, 0.7), (540, 312, 30, 20, 0.7),
                               (235, 292, 46, 18, 0.7), (265, 385, 34, 20, 0.6), (888, 310, 14, 22, 0.7), (936, 385, 8, 34, 0.7), (640, 355, 20, 30, 0.6), (700, 390, 24, 14, 0.6),
                               (568, 88, 26, 8, 0.6), (240, 490, 40, 12, 0.6), (785, 732, 50, 26, 1.0), (862, 738, 34, 20, 0.8)):
        qx, qy = 512 + 467 * x + 9 * warp[0], 512 - 467 * y + 9 * warp[1]
        cover = np.maximum(cover, gain * np.exp(-(((qx - cx) / w) ** 2) - (((qy - cy) / h) ** 2)))
    qx, qy = 512 + 467 * x + 10 * warp[0] + 3 * rough, 512 - 467 * y + 10 * warp[1] + 3 * rough
    for path, gain in ((((345, 540, 7), (380, 580, 14), (440, 612, 30), (520, 625, 42), (585, 645, 42), (560, 690, 34), (480, 722, 24), (400, 715, 20)), 1.55),
                       (((800, 512, 6), (842, 552, 8), (878, 600, 9), (898, 662, 9)), 1.2),
                       (((760, 725, 10), (790, 752, 12), (832, 728, 9)), 1.0),
                       (((145, 690, 7), (200, 685, 9), (252, 720, 10), (290, 780, 12), (300, 830, 10)), 0.8),
                       (((150, 575, 7), (205, 600, 8), (260, 640, 5)), 0.7), (((90, 620, 6), (112, 700, 8), (160, 780, 8)), 0.7),
                       (((330, 850, 12), (450, 815, 14), (600, 800, 13), (720, 815, 10)), 0.7), (((380, 915, 10), (520, 905, 14), (680, 890, 10)), 0.7)):
        d, w = polyline(path, qx, qy)
        cover = np.maximum(cover, gain * np.exp(-((d / w) ** 2)))
    veil = soft(0.42, 1.25, cover * (1 + 0.62 * puffs))
    veil = np.maximum(veil, 0.32 * soft(1.4, 2.6, puffs + 0.6 * broad))
    shadow = ndimage.shift(ndimage.gaussian_filter(veil, 2.0), (5, -5), mode="nearest")
    out = out * (1 - 0.38 * shadow * (1 - veil))[..., None]
    white = mix(np.broadcast_to(color("d9dcd4"), (*x.shape, 3)), color("fbfaf2"), 0.5 + 0.3 * puffs)
    out = mix(out, white * (0.92 + 0.10 * np.clip(rough, -1, 1)[..., None]), veil * 0.92)

    light = 0.17 + 0.90 * globe_light**0.80
    out = out * (light[..., None] * mix(np.broadcast_to(color("fff4ea"), out.shape), color("a9b6d8"), soft(0.45, 0.0, globe_light) * 0.55))
    limb = (1 - z) ** 3.2 * np.clip(globe_light + 0.18, 0, 1)
    out = mix(out, color("a8b8cf"), limb * 0.62)
    out = quantize(np.clip(out, 0, 1) ** 0.94)
    maps = {}
    for i in range(4):
        r0, c0 = (i // 2) * INNER, (i % 2) * INNER
        maps[f"Mars {i + 1}"] = out[r0 : r0 + 1024, c0 : c0 + 1024].copy()
    # Row zero is the outer, unlit edge of the halo.
    v = (np.arange(128) + 0.5)[::-1] / 128
    glow = (0.02 + 0.98 * v**3)[:, None, None] * color("5570a8") * (1 + 0.04 * field(128, 256, 330, 1.2, 2)[..., None])
    maps["Atmosphere"] = quantize(glow)
    return maps


# Shuttle ---------------------------------------------------------------------
def plating(size, seed, smallest, chance=0.72):
    """A periodic guillotine plan. Returns panel tone, seam mask and a bevel light."""
    rng = np.random.default_rng(seed)
    tone, seam = np.zeros((size, size), np.float32), np.zeros((size, size), np.float32)
    todo, plan = [(0, 0, size, size)], []
    while todo:
        x, y, w, h = todo.pop()
        if max(w, h) >= 2 * smallest and (max(w, h) > size // 3 or rng.uniform() < chance):
            f = rng.choice((0.3, 0.4, 0.5, 0.5, 0.6, 0.7))
            if w > h * rng.uniform(0.75, 1.25):
                c = int(round(w * f / 8) * 8)
                todo += [(x, y, c, h), (x + c, y, w - c, h)]
            else:
                c = int(round(h * f / 8) * 8)
                todo += [(x, y, w, c), (x, y + c, w, h - c)]
        else:
            plan.append((x, y, w, h))
    for x, y, w, h in plan:
        tone[y : y + h, x : x + w] = rng.normal()
        seam[y : y + h, x] = seam[y, x : x + w] = 1
        if min(w, h) > 60 and rng.uniform() < 0.3:
            m = 12
            seam[y + m : y + h - m, [x + m, x + w - m]] = 0.55
            seam[[y + m, y + h - m], x + m : x + w - m] = 0.55
        if min(w, h) > 44 and rng.uniform() < 0.55:
            for i in range(x + 7, x + w - 4, 14):
                seam[y + 6 : y + 8, i : i + 2] = 0.8
                seam[y + h - 7 : y + h - 5, i : i + 2] = 0.8
    wide = ndimage.gaussian_filter(seam, 0.75, mode="wrap") * 1.7
    bevel = np.roll(wide, (1, 1), (0, 1)) - np.roll(wide, (-1, -1), (0, 1))
    return tone, np.clip(wide, 0, 1), bevel


def coat(size, plan, base, dark, bare, seed, amount):
    tone, seam, bevel = plan
    broad, grain = field(size, size, seed, 1.5, 2), field(size, size, seed + 1, 0.6, 10)
    streak = field(size, size, seed + 2, 1.0, 5, (6, 0.7))
    out = np.broadcast_to(color(base), (size, size, 3)) * (1 + amount * tone + 0.03 * broad + 0.025 * grain)[..., None]
    out = mix(out, color(dark), soft(0.9, 2.4, streak + 0.3 * broad) * 0.28)
    out = mix(out, color(dark), seam * 0.72)
    out = out * (1 + 0.20 * np.clip(bevel, -1, 1))[..., None]
    chip = soft(2.15, 2.7, grain + 0.5 * broad + 1.1 * ndimage.gaussian_filter(seam, 2.5, mode="wrap"))
    return mix(out, color(bare), chip * 0.7), chip, seam, broad, grain


def machinery(size, seed, base="34363b"):
    """Dense dark service ducts and boxes with fine metal highlights."""
    tone, seam, bevel = plating(size, seed, 14, 0.9)
    fins = np.zeros((size, size), np.float32)
    rng = np.random.default_rng(seed + 5)
    for _ in range(46):
        w, h = rng.integers(24, 90, 2)
        x, y = rng.integers(0, size, 2)
        lines = (np.arange(h) % 6 < 3) if rng.uniform() < 0.6 else np.ones(h, bool)
        for k in range(h):
            fins[(y + k) % size, (x + np.arange(w)) % size] = 0.9 if lines[k] else -0.9
    grain = field(size, size, seed + 6, 0.7, 6)
    out = np.broadcast_to(color(base), (size, size, 3)) * (1 + 0.34 * tone + 0.40 * fins + 0.08 * grain)[..., None]
    out = out * (1 - 0.75 * seam)[..., None] + (0.17 * np.clip(bevel, 0, 1))[..., None]
    warm = soft(1.35, 1.5, np.abs(tone)) * (np.random.default_rng(seed + 9).uniform(size=()) + 0.5)
    return mix(out, color("6d5a3e"), warm * 0.45)


def eagle(size, field_color):
    """Gold and white raptor badge, drawn at four times size on the wing blue."""
    n = size * 2
    im = Image.fromarray(np.broadcast_to(np.uint8(color(field_color) * 255), (n, n, 3)).copy())
    draw = ImageDraw.Draw(im)

    def shape(points, fill, mirror=True, curve=False):
        q = [(0.5 + x * 0.47, 0.5 + y * 0.47) for x, y in points]
        for sign in ((1, -1) if mirror else (1,)):
            r = [((0.5 + sign * (x - 0.5)) * n, y * n) for x, y in q]
            if curve:
                r = [tuple(p) for p in spline(np.array(r))]
            draw.polygon(r, fill=fill)

    # Coordinates run -1..1 with the beak up. White silhouette, then navy, then gold.
    wing = [(0.10, -0.42), (0.36, -0.62), (0.66, -0.86), (0.98, -0.92), (0.90, -0.66), (0.99, -0.62), (0.84, -0.42), (0.92, -0.34),
            (0.74, -0.17), (0.80, -0.08), (0.58, 0.05), (0.60, 0.15), (0.40, 0.22), (0.38, 0.34), (0.22, 0.34), (0.10, 0.62), (0, 0.96), (0, -0.42)]

    def inset(points, amount, cx=0.42, cy=-0.25):
        return [(x + (cx - x) * amount if x else 0, y + (cy - y) * amount) for x, y in points]

    shape(wing, (226, 230, 240))
    shape(inset(wing, 0.10), (20, 30, 78))
    feathers = (((0.15, -0.34), (0.42, -0.52), (0.84, -0.80), (0.70, -0.56), (0.36, -0.30), (0.16, -0.18)),
                ((0.16, -0.15), (0.38, -0.25), (0.78, -0.50), (0.62, -0.29), (0.34, -0.07), (0.16, 0.02)),
                ((0.15, 0.05), (0.34, -0.02), (0.62, -0.20), (0.48, -0.01), (0.30, 0.15), (0.14, 0.22)))
    for k, row in enumerate(feathers):
        shape(row, ((236, 188, 74), (216, 160, 50), (190, 132, 38))[k])
        shape([row[0], row[1], row[2], (row[2][0] - 0.10, row[2][1] + 0.11), (row[1][0], row[1][1] + 0.08)], ((252, 226, 140), (240, 200, 100), (222, 172, 72))[k])
    shape([(0, -0.38), (0.11, -0.30), (0.12, 0.10), (0.07, 0.42), (0, 0.72)], (214, 160, 52))
    shape([(0, -0.30), (0.05, -0.24), (0.055, 0.08), (0, 0.5)], (246, 214, 120))
    shape([(0, 0.36), (0.15, 0.56), (0.07, 0.62), (0, 0.86)], (232, 236, 244))
    shape([(0, -0.78), (0.10, -0.72), (0.145, -0.58), (0.10, -0.42), (0, -0.36)], (238, 241, 247), curve=False)
    shape([(0, -0.95), (0.055, -0.76), (0, -0.68)], (240, 186, 58))
    shape([(0.035, -0.62), (0.10, -0.655), (0.085, -0.585)], (18, 22, 48))
    out = np.asarray(im.resize((size, size), Image.Resampling.LANCZOS), np.float32) / 255
    return out * (1 + 0.035 * field(size, size, 910, 0.7, 8)[..., None])


def shuttle():
    size = 1024
    plan = plating(size, 880, 58)
    hull, chip, seam, broad, grain = coat(size, plan, "d5d6e4", "62647a", "8d929c", 881, 0.036)
    navy, *_ = coat(size, plan, "2b3a74", "0d1330", "7f8898", 881, 0.10)
    wear = np.stack([np.ones_like(seam), 0.42 + 0.05 * grain + 0.05 * broad + 0.28 * seam - 0.06 * chip, 0.22 + 0.55 * chip], -1)
    alloy, *_ = coat(512, plating(512, 884, 44), "8b8c93", "3b3c42", "bcbfc6", 885, 0.085)
    v = (np.arange(256) + 0.5)[:, None] / 256
    ripple = 1 + 0.10 * field(256, 64, 890, 1.1, 2, (0.7, 1))
    heat = mix(np.broadcast_to(color("cfc6ff"), (256, 64, 3)), color("5a35ff"), np.repeat(soft(0.02, 0.24, v), 64, 1))
    heat = mix(heat, color("1a0fae"), np.repeat(soft(0.24, 0.66, v), 64, 1))
    heat = mix(heat, color("03031c"), np.repeat(soft(0.60, 0.98, v), 64, 1)) * ripple[..., None]
    lens = np.broadcast_to(color("ffab52"), (32, 32, 3)) * (0.88 + 0.12 * np.cos(np.arange(32) * pi / 4)[:, None, None])
    return {
        "Hull": quantize(hull), "Navy": quantize(navy), "Plating MR": quantize(wear), "Alloy": quantize(alloy),
        "Machinery": quantize(machinery(512, 900)), "Drive": quantize(heat[::-1]), "Signal": quantize(lens),
        "Badge": quantize(eagle(512, "1e2958")),
    }


# Boo -------------------------------------------------------------------------
def face(w=1024, h=704):
    """Two large painted eyes on a softly shaded white face."""
    y, x = np.mgrid[:h, :w] + 0.5
    # Matching the visor chart: 2.3 radians wide, 1.6 high.
    x, y = (x / w - 0.5) * 2.3, (0.5 - y / h) * 1.6
    out = np.broadcast_to(color("f1efe9"), (h, w, 3)) * (1 - 0.20 * soft(0.45, 1.15, np.hypot(x / 1.05, y / 0.8)))[..., None]
    for s in (1, -1):
        out = mix(out, color("e7c9c2"), 0.42 * np.exp(-(((x - s * 0.62) / 0.15) ** 2) - (((y + 0.27) / 0.09) ** 2)))
        cx, cy = s * 0.31, 0.06
        d = np.hypot((x - cx) / 0.205, (y - cy) / 0.335)
        out = mix(out, color("b9b6b0"), soft(1.16, 0.96, d) * 0.5)
        out = mix(out, color("17171b"), soft(1.035, 1.0, d))
        out = mix(out, color("ffffff"), soft(0.90, 0.875, d))
        p = np.hypot((x - cx + s * 0.055) / 0.108, (y - cy + 0.045) / 0.185)
        out = mix(out, color("4b5058"), soft(1.02, 0.97, p))
        out = mix(out, color("0c0d11"), soft(0.80, 0.74, p))
        for gx, gy, r in ((-0.03, 0.115, 0.043), (0.035, -0.055, 0.021)):
            g = np.hypot(x - (cx - s * 0.055) - gx, y - (cy - 0.045) - gy) / r
            out = mix(out, color("ffffff"), soft(1.0, 0.88, g))
        brow = np.abs(np.hypot((x - cx) / 0.25, (y - 0.12) / 0.40) - 1.0) * (y > 0.38)
        out = mix(out, color("4a4a4e"), soft(0.045, 0.02, np.where(y > 0.40, brow, 1)) * soft(0.21, 0.15, np.abs(x - cx)))
    smile = np.hypot(y + 0.40 - 0.75 * x * x, np.maximum(np.abs(x) - 0.17, 0))
    out = mix(out, color("26262b"), soft(0.026, 0.017, smile))
    return out


def fabric(size=512):
    y, x = np.mgrid[:size, :size] + 0.5
    weave = np.sin(x * 2 * pi / 4) * np.sin(y * 2 * pi / 4)
    quilt = np.minimum(np.abs((x / 128) % 1 - 0.5), np.abs((y / 128) % 1 - 0.5))
    line = np.exp(-((quilt * 128 / 2.2) ** 2)) * (0.55 + 0.45 * (np.sin((x + y) * 2 * pi / 8) > 0))
    pillow = soft(0, 0.3, quilt)
    broad, grain = field(size, size, 930, 1.5, 2), field(size, size, 931, 0.6, 10)
    out = np.broadcast_to(color("8e9094"), (size, size, 3)) * (0.88 + 0.14 * pillow + 0.035 * weave + 0.04 * broad + 0.03 * grain - 0.30 * line)[..., None]
    return mix(out, color("5b5c60"), soft(1.2, 2.6, broad + 0.4 * grain) * 0.4)


def boo():
    shell, *_ = coat(512, plating(512, 940, 150, 0.1), "e9e9ea", "9c9da2", "c3c5c9", 941, 0.008)
    pack, *_ = coat(512, plating(512, 950, 96, 0.5), "46484e", "1c1d21", "a4a7ad", 951, 0.07)
    lens = np.broadcast_to(color("d8ecf2"), (32, 32, 3)) * (0.9 + 0.1 * np.cos(np.arange(32) * pi / 4)[:, None, None])
    return {"Face": quantize(face()), "Suit": quantize(fabric()), "Shell": quantize(shell),
            "Pack": quantize(pack), "Lamp": quantize(lens)}


PAINTERS = {
    "malkar_sistine_chapel": chapel,
    "mars_billboard": mars,
    "sol_shuttle_exile": shuttle,
    "boo_special_object": boo,
}
