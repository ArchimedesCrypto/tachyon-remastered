"""Sixteen TNS breaking news stories, restaged for Blender 3.3.1 and Cycles OptiX.

    python tools/studio/tns_news_story.py render all [--draft]
    python tools/studio/tns_news_story.py keys --archive TACHYON.PFF
    python tools/studio/tns_news_story.py compare --archive TACHYON.PFF

Each plate repeats the staging of the card it replaces: subject, pose, framing, light
and palette. Coordinates are plate pixels, four to one retail texel, X right and Y
down. Every form is sculpted or painted here. No retail pixels reach a plate.

The news window shows 256 x 161 texels of a 256 x 256 card. The picture therefore
fills the upper 644 rows and the hidden band below stays black, after a short gutter
that keeps filtered sampling clean along the lower edge of the window.
"""

import argparse
from io import BytesIO
from math import cos, pi, radians, sin, tau
from pathlib import Path
import subprocess
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import comm_kit, relief
from tools.studio.comm_kit import STEEL, Eye, eyebrow, stripe
from tools.studio.relief import Sheet, blur, bump, curve, dome, ellipsoid, inside, plane, ramp

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/studies/tns_news_story/r01"
LOCAL = ROOT / ".local/portrait-study"
HEADER = ROOT / "tools/glide/tns_news_story_keys.h"
STEMS = (
    "nws_jake", "nws_exil", "nws_brix", "nws_anna", "nws_atkn", "nws_cass", "nws_hajd", "nws_lorn",
    "nws_malk", "nws_oblu", "nws_rory", "nws_000", "nws_002", "nws_040b", "nws_suit", "nws_virs",
)
SIZE, ROWS, GUTTER = 1024, 644, 8
MID = SIZE / 2


# Plate space


def place(points):
    """Plate pixels to world space with the perspective divided out."""
    p = np.asarray(points, float).reshape(-1, 3)
    s = relief.UNIT * (relief.DISTANCE - p[:, 2]) / relief.DISTANCE
    return np.stack(((p[:, 0] - MID) * s, -p[:, 2] * relief.UNIT, (MID - p[:, 1]) * s), 1)


def linear(code):
    """An sRGB hex colour as linear light."""
    v = np.array([int(code[i : i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


class Rig(relief.Rig):
    """The comm rig on a plate of 1024 pixels with display-referred colour."""

    def __init__(self, scene, ambient=(0.05, 0.06, 0.08)):
        super().__init__(scene, 0, ambient)
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "None"

    def lamp(self, start, target, color, energy, size, reflection=False, gloss=True, spread=None):
        shift = np.array((MID - 448, MID - 448, 0))
        color = tuple(linear(color)) if isinstance(color, str) else color
        start, target = np.array(start, float) - shift, np.array(target, float) - shift
        obj = super().lamp(start, target, color, energy, size, reflection, gloss)
        if spread:
            obj.data.spread = radians(spread)
        return obj


def blend(x, y, spots):
    """Smooth colour field through (x, y, reach across, reach down, hex) samples."""
    total, weight = 0, 1e-9
    for cx, cy, sx, sy, code in spots:
        w = np.exp(-0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2)) + 1e-7
        total, weight = total + w[..., None] * linear(code), weight + w
    return total / np.asarray(weight)[..., None]


def canvas(height=-700, margin=26):
    low, high = -margin, SIZE + margin
    return Sheet([(low, low), (high, low), (high, 760), (low, 760)], plane(height), 0)


def backdrop(rig, s, name="Backdrop"):
    """Show a painted sheet at exactly its display colour."""
    s.glow[:] = 1
    obj = rig.add(s, name, 0, head=False, glow=1.0, matte=True)
    tree = obj.data.materials[0].node_tree
    base = tree.nodes["Principled BSDF"].inputs["Base Color"]
    tree.links.remove(base.links[0])
    base.default_value = (0, 0, 0, 1)
    return obj


def stars(s, seed, count, power=1.0, tint=("dfe6ff", "ffffff", "ffe9cc"), mask=None, big=0.03, grain=1.0):
    """Round stars, a few of them bright, added to a painted sheet."""
    rng = np.random.default_rng(seed)
    for _ in range(count):
        x, y = rng.uniform(0, SIZE), rng.uniform(0, ROWS)
        j, i = s.at(x, y)
        if mask is not None and rng.random() > mask[j, i]:
            continue
        size = grain * (rng.uniform(0.75, 1.5) + (rng.uniform(1.2, 2.8) if rng.random() < big else 0))
        level = power * rng.uniform(0.12, 1.0) * (1.4 if size > 1.6 else 0.9)
        n = int(size * 4 / relief.STEP) + 2
        box = slice(max(j - n, 0), j + n), slice(max(i - n, 0), i + n)
        spot = np.exp(-(((s.x[box] - x) ** 2 + (s.y[box] - y) ** 2) / (2 * size * size)))
        s.color[box] += spot[..., None] * level * linear(tint[rng.integers(len(tint))])


# Skin, hair and cloth


def flesh(s, seed, tone, stubble=0.0, blush=()):
    """Comm skin with shallower mottling, since these faces fill far more pixels."""
    h = s.h.copy()
    comm_kit.flesh(s, seed, tone, stubble, blush)
    s.h = h + 0.22 * (s.h - h)


def strands(rig, lines, width, colors, rough=0.32, twist=0.6, seed=3, specular=0.5, taper=0.9):
    """Shaded ribbons. lines is (count, samples, 3) and colors one tone per strand."""
    p = np.asarray(lines, float)
    n, m, _ = p.shape
    rng = np.random.default_rng(seed)
    way = np.gradient(p, axis=1)
    side = np.stack((-way[..., 1], way[..., 0], np.zeros((n, m))), -1)
    side /= np.maximum(np.linalg.norm(side, axis=-1), 1e-6)[..., None]
    side[..., 2] += rng.uniform(-twist, twist, n)[:, None]
    t = np.linspace(0, 1, m)
    w = (np.broadcast_to(width, n)[:, None] * (1 - taper * t**2.2))[..., None]
    points = np.stack((p - side * w, p + side * w), 2).reshape(-1, 3)
    a = (np.arange(n)[:, None] * m + np.arange(m - 1)) * 2
    faces = np.stack((a, a + 1, a + 3, a + 2), -1).reshape(-1, 4)
    material = rig.bpy.data.materials.new("Hair")
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes["Principled BSDF"]
    tint = tree.nodes.new("ShaderNodeAttribute")
    tint.attribute_name = "Tint"
    tree.links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Specular"].default_value = specular
    obj = rig.mesh("Hair", points, faces, material, head=False)
    data = np.ones((len(points), 4), np.float32)
    data[:, :3] = np.repeat(np.asarray(colors, float), m * 2, 0)
    layer = obj.data.attributes.new("Tint", "FLOAT_COLOR", "POINT")
    layer.data.foreach_set("color", data.ravel())
    return obj


def tones(count, color, seed, spread=0.35, light=None, share=0.0):
    """Strand colours scattered around a base, with a share of lighter ones."""
    rng = np.random.default_rng(seed)
    c = np.asarray(color, float) * np.exp(rng.normal(0, spread, count))[:, None]
    if light is not None:
        pick = rng.random(count) < share
        c[pick] = np.asarray(light, float) * np.exp(rng.normal(0, spread * 0.7, pick.sum()))[:, None]
    return np.clip(c, 0, 1)


def resample(points, samples):
    p = curve(points, count=14)
    length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, length[-1], samples)
    return np.stack([np.interp(t, length, p[:, k]) for k in range(p.shape[1])], 1)


def tresses(guides, count, seed, scatter=2.0, clump=0.7, samples=26, wave=0.0, lift=5.0, short=0.25):
    """Fill the surface between neighbouring guide curves with strands."""
    rng = np.random.default_rng(seed)
    q = np.stack([resample(g, samples) for g in guides])
    k = len(q) - 1
    u = rng.uniform(0, k, count)
    locks = np.round(u * 9) / 9
    u = u + (locks - u) * clump * rng.random(count)
    i = np.minimum(u.astype(int), k - 1)
    f = (u - i)[:, None, None]
    p = q[i] * (1 - f) + q[i + 1] * f
    t = np.linspace(0, 1, samples)
    p = p + rng.normal(0, scatter, (count, 1, 3)) * (0.35 + t[None, :, None])
    phase = rng.uniform(0, 0.8, count) + u * 2.1
    p[..., 0] += wave * np.sin(tau * (t[None] * 1.7 + phase[:, None])) * t[None]
    p[..., 2] += lift * np.abs(rng.normal(0, 1, count))[:, None] * np.sin(pi * t)
    # Ends fall at different places along the lock.
    r = t[None] * (1 - short * rng.random(count) ** 1.5)[:, None] * (samples - 1)
    a = np.minimum(r.astype(int), samples - 2)
    g = (r - a)[..., None]
    row = np.arange(count)[:, None]
    return p[row, a] * (1 - g) + p[row, a + 1] * g


def fur(s, mask, count, length, way, seed, lift=2.5, spread=0.4, samples=5):
    """Short hairs rooted where a sheet mask is likely. way(x, y) gives directions."""
    rng = np.random.default_rng(seed)
    j = rng.integers(2, s.x.shape[0] - 2, count * 12)
    i = rng.integers(2, s.x.shape[1] - 2, count * 12)
    keep = rng.random(len(j)) < mask[j, i]
    j, i = j[keep][:count], i[keep][:count]
    x, y = s.x[j, i], s.y[j, i]
    d = np.stack(np.broadcast_arrays(*way(x, y)), 1).astype(float)
    turn = rng.normal(0, spread, len(x))
    c, n = np.cos(turn), np.sin(turn)
    d = np.stack((d[:, 0] * c - d[:, 1] * n, d[:, 0] * n + d[:, 1] * c), 1)
    size = length * rng.uniform(0.5, 1.2, len(x))
    t = np.linspace(0, 1, samples)[None]
    px = x[:, None] + d[:, :1] * size[:, None] * t
    py = y[:, None] + d[:, 1:] * size[:, None] * t
    jj = np.clip(np.round(py / relief.STEP).astype(int) - s.j0, 2, s.x.shape[0] - 3)
    ii = np.clip(np.round(px / relief.STEP).astype(int) - s.i0, 2, s.x.shape[1] - 3)
    pz = s.h[jj, ii] + 0.4 + lift * np.sin(t * pi * 0.6) * rng.uniform(0.3, 1.2, len(x))[:, None]
    return np.stack((px, py, pz), -1)


def cloth(rig, points, base, color, seed, folds=6, rough=0.6, metal=0.03, bevel=30, drop=None, seams=(),
          smooth=True, wear=0.0, weave=0.1, edit=None, name="Cloth", skirt=60, stretch=1.0, gloss=0.0):
    """Tailored fabric: broad creases, seams and a fine weave."""
    s = Sheet(points, base, bevel, drop, smooth)
    for size, gain in ((190, 2.6), (75, 0.9)):
        s.h += folds * gain * (s.noise(seed + size, size, 3, stretch) - 0.5)
    s.coat(color, metal, rough)
    s.color *= (0.88 + 0.24 * s.noise(seed + 3, 90, 5))[..., None]
    for line, width, depth in seams:
        d = s.path(line, True)
        s.h -= depth * np.exp(-((d / width) ** 2))
        s.color *= (1 - 0.45 * np.exp(-((d / (width * 0.6)) ** 2)))[..., None]
    if edit:
        edit(s)
    s.h += weave * np.sin(s.x * 2.4) * np.sin(s.y * 2.4)
    if wear:
        s.age(seed + 9, wear=wear, scratches=8)
    rig.add(s, name, skirt, head=False, gloss=gloss)
    return s


def plate(rig, points, z, color, bevel=6, metal=0.5, rough=0.42, seed=5, wear=0.4, base=None, smooth=False,
          drop=None, holes=(), edit=None, skirt=40, name="Plate", gloss=0.0, glow=6.0, grime=0.6, scratches=16,
          bare=(0.42, 0.41, 0.4)):
    s = Sheet(points, base or plane(z), bevel, drop, smooth, holes)
    s.coat(color, metal, rough)
    if edit:
        edit(s)
    if wear is not None:
        s.age(seed, bare, wear, grime, scratches)
    rig.add(s, name, skirt, head=False, gloss=gloss, glow=glow)
    return s


def panel(s, points, height, color=None, bevel=4, metal=0.5, rough=0.42, glow=0.0, smooth=False):
    d = s.lift(points, height, bevel, smooth)
    if color is not None:
        s.coat(color, metal, rough, d / 1.4 + 0.5, glow)
    return d


def mirror(points, axis):
    return [(2 * axis - x, *rest) for x, *rest in points][::-1]


class Orb(Eye):
    """An eye whose lid crease stays unbroken at any size."""

    def sink(self, s):
        x, y = s.x, s.y
        cx, cy = self.center
        w = self.width
        s.h -= w * 0.19 * bump(x, y, cx, cy - w * 0.08, w * 0.6, w * 0.38)
        j, i = s.at(cx, cy)
        self.z = s.h[j, i] + w * 0.045
        d = -relief.inside(x, y, self.lid)
        ends = np.array(sorted((p[0], p[1]) for p in (self.inner, self.outer))).T
        above = y < np.interp(x, *ends)
        lid = self.ball_height(x, y) + np.where(above, w * 0.055, w * 0.035)
        near = 1 - ramp(d, w * 0.03, np.where(above, w * 0.3, w * 0.24))
        s.h += (lid - s.h) * near
        fold = s.path([(p[0], p[1] - w * (0.1 + 0.03 * k)) for k, p in enumerate(self.upper)], True)
        s.h -= w * 0.03 * np.exp(-((fold / (w * 0.035)) ** 2))
        s.h -= w * 0.03 * (1 - dome(d / (w * 0.035)))
        s.color *= (1 - 0.45 * np.exp(-((fold / (w * 0.05)) ** 2)))[..., None]
        line = np.where(above, 0.85 * self.lashes + 0.1, 0.35 * self.lashes) * ramp(-d, -w * 0.045, 0)
        s.color *= 1 - line[..., None] * np.array((0.86, 0.9, 0.92))
        s.rough = np.where((~above) & (d < w * 0.04), 0.25, s.rough)
        s.color *= 1 - 0.3 * bump(x, y, cx, cy, w * 0.62, w * 0.34)[..., None] * np.array((0.6, 0.9, 0.85))
        s.edge = np.minimum(s.edge, d)
        return s


class Face:
    """A face sculpted at screen positions, so any turn of the head can be matched.

    skin is the closed outline of the bare skin. eyes hold inner and outer corners with
    the lid heights, brows run from the nose outwards, nose gives bridge, tip, base and
    both wings, mouth gives both corners, the seam centre and the two lip heights.
    """

    def __init__(self, rig, skin, base, tone, seed, *, eyes, brows, nose, mouth, chin, k,
                 iris=(0.09, 0.05, 0.025), gaze=(0, 0), bevel=34, drop=46, reach=13.0, lash=0.5,
                 brow=(0.02, 0.012, 0.008), brow_width=2.0, lips=(0.2, 0.5, 0.48), cheeks=(), frown=0.5,
                 far=1.0, near=1.0, folds=1.0, blush=0.35, smooth=True, holes=(), paint=None, sculpt=None,
                 brow_count=420, age=0.0):
        self.rig, self.k = rig, k
        s = self.s = Sheet(skin, base, bevel, drop, smooth, holes)
        x, y = s.x, s.y
        flesh(s, seed, tone, 0, [(cx, cy, 7 * k, 5 * k, blush) for cx, cy in cheeks])
        # Bridge, tip and the plane under the nose.
        (bx, by), (tx, ty), (ux, uy), left, right = nose
        ax, ay = tx - bx, ty - by
        size = np.hypot(ax, ay)
        t = ((x - bx) * ax + (y - by) * ay) / size**2
        u = ((x - bx) * ay - (y - by) * ax) / size  # Positive towards the right
        rise = np.interp(t, (-0.55, -0.1, 0.2, 0.7, 0.95, 1.1), (0, 0.24, 0.42, 0.84, 1.0, 0.94))
        # The tip rounds under towards the lip and higher again beside the wings.
        turned = t + 0.05 * (u / k) ** 2 / 3
        under = 1 - ramp(turned, 0.96, 1.08 + 0.95 * np.hypot(ux - tx, uy - ty) / size)
        wide = k * np.interp(t, (-0.3, 0.1, 0.45, 0.8, 1.05), (2.6, 1.9, 2.0, 2.5, 3.0))
        slope = np.where(u < 0, far, near)
        s.h += reach * k * 0.62 * rise * under * np.exp(-((np.abs(u) / (wide * slope)) ** 2.1))
        for (wx, wy), turn in ((left, 1), (right, -1)):
            s.h += 2.9 * k * bump(x, y, wx, wy, 1.75 * k, 1.7 * k)
            crease = bump(x, y, wx - turn * 1.75 * k, wy - 0.3 * k, 0.55 * k, 2.0 * k, turn * 0.35)
            s.h -= 1.0 * k * crease
            s.color *= 1 - 0.3 * crease[..., None]
            nx, ny = wx + (ux - wx) * 0.4, wy + (uy - wy) * 0.35 + 0.85 * k
            hole = bump(x, y, nx, ny, 1.05 * k, 0.55 * k, -turn * 0.3)
            s.h -= 1.6 * k * hole
            s.color *= 1 - 0.92 * np.clip(hole * 1.25, 0, 1)[..., None]
        # Brow ridge, sockets, cheekbones and the lines of the face.
        self.eyes = []
        for corners in eyes:
            inner, outer, top, low = corners[:4]
            ex, ey = (inner[0] + outer[0]) / 2, (inner[1] + outer[1]) / 2
            dx, dy = outer[0] - inner[0], outer[1] - inner[1]
            w = np.hypot(dx, dy)
            turn = np.arctan2(dy, abs(dx)) * np.sign(dx)
            s.h += 0.2 * w * bump(x, y, ex, ey - 0.62 * w, 0.62 * w, 0.17 * w, turn)
            s.h -= 0.05 * w * bump(x, y, ex, ey + 0.42 * w, 0.5 * w, 0.08 * w, turn) * (0.6 + age)
            look = corners[4] if len(corners) > 4 else gaze
            self.eyes.append(Orb(inner, outer, top, low, None, iris, look, 0.2, lash))
        for spine in brows:
            d = s.path(spine, True)
            s.h += 1.5 * k * np.exp(-((d / (2.4 * k)) ** 2))
        for dx in (-1.1, 1.0):
            line = bump(x, y, bx + dx * k, by - 3.6 * k, 0.42 * k, 2.6 * k, dx * 0.12)
            s.h -= frown * k * line
        for cx, cy in cheeks:
            s.h += 2.6 * k * bump(x, y, cx, cy, 5.2 * k, 3.0 * k)
            s.h -= 1.7 * k * bump(x, y, cx, cy + 8 * k, 4.4 * k, 5 * k)
        # The seam follows its own curve, so a turned mouth stays foreshortened.
        ml, mr, (cx, cy), top, low = mouth
        seam = curve([ml, (ml[0] * 0.45 + cx * 0.55, ml[1] * 0.3 + cy * 0.7), (cx, cy),
                      (mr[0] * 0.45 + cx * 0.55, mr[1] * 0.3 + cy * 0.7), mr])
        ys = np.interp(x, seam[:, 0], seam[:, 1])
        v = np.where(x < cx, (x - cx) / (cx - ml[0]), (x - cx) / (mr[0] - cx))
        taper = ramp(1 - np.abs(v), 0, 0.75) ** 0.7
        s.h += 2.6 * k * bump(x, y, cx, cy, (mr[0] - ml[0]) * 0.52, 4.2 * k)
        q = y - ys
        bow = top * (1 + 0.2 * np.exp(-(((np.abs(v) - 0.24) / 0.16) ** 2)) - 0.16 * np.exp(-((v / 0.1) ** 2)))
        upper = np.exp(-(((q + 0.5 * top) / (0.62 * top)) ** 2))
        lower = np.exp(-(((q - 0.52 * low) / (0.58 * low)) ** 2))
        s.h += taper * (0.62 * top * upper + 0.72 * low * lower)
        lip = np.minimum(bow * taper + q, low * taper - q)
        tint = ramp(lip, -0.35 * k, 0.45 * k) * ramp(1 - np.abs(v), -0.02, 0.08)
        s.color *= 1 - tint[..., None] * np.asarray(lips)
        s.rough -= 0.12 * tint
        split = np.exp(-((q / (0.36 * k)) ** 2)) * ramp(1 - np.abs(v), -0.05, 0.12)
        s.h -= 0.9 * k * split
        s.color *= 1 - 0.86 * split[..., None]
        for px, py in (ml, mr):
            s.h -= 0.9 * k * bump(x, y, px, py, 1.1 * k, 1.0 * k)
        s.h -= 0.9 * k * bump(x, y, cx, cy + low + 2.4 * k, 4.6 * k, 1.1 * k)
        s.h += 3.2 * k * bump(x, y, *chin, 5 * k, 3.1 * k)
        s.h -= 0.45 * k * bump(x, y, (ux + cx) / 2, (uy + cy - top) / 2, 0.8 * k, 1.8 * k)
        for (wx, wy), (px, py), turn in ((left, ml, -1), (right, mr, 1)):
            fold = [(wx + turn * 0.6 * k, wy - 1.0 * k), ((wx + px) / 2 + turn * 2.4 * k, (wy + py) / 2 - 0.4 * k),
                    (px + turn * 1.7 * k, py + 0.8 * k)]
            d = s.path(fold, True)
            s.h -= folds * 0.75 * k * np.exp(-((d / (0.75 * k)) ** 2))
            s.color *= 1 - 0.22 * folds * np.exp(-((d / (0.6 * k)) ** 2))[..., None]
        if sculpt:
            sculpt(s)
        s.h = blur(s.h, 1.0)
        s.h += 0.35 * (s.noise(seed + 7, 4, 2) - 0.5)
        for eye in self.eyes:
            eye.sink(s)
        if paint:
            paint(s)
        for n, spine in enumerate(brows):
            eyebrow(rig, s, spine, brow_width * k, brow, seed + n, brow_count)

    def build(self, skin=0.1):
        self.rig.add(self.s, "Face", 40, head=False, skin=skin)
        for eye in self.eyes:
            eye.build(self.rig)
        return self.s


def ear(rig, points, z, tone, seed, flip=1):
    """Outer rim, inner bowl and lobe on a small plate."""
    s = Sheet(points, plane(z), 7, 9, True)
    flesh(s, seed, tone, 0)
    p = np.asarray(points, float)
    lo, hi = p.min(0), p.max(0)
    c, r = (lo + hi) / 2, (hi - lo) / 2
    bowl = s.oval(c[0] + flip * r[0] * 0.12, c[1] - r[1] * 0.08, r[0] * 0.62, r[1] * 0.68)
    s.h -= r[0] * 0.5 * dome(np.clip(bowl / (r[0] * 0.45), 0, 1))
    s.color *= 1 - 0.55 * ramp(bowl, 0, r[0] * 0.45)[..., None]
    s.h += r[0] * 0.3 * bump(s.x, s.y, c[0] - flip * r[0] * 0.1, c[1] - r[1] * 0.1, r[0] * 0.16, r[1] * 0.4)
    rig.add(s, "Ear", 20, head=False, skin=0.12)
    return s


# People


def hajd(rig):
    rig.camera.data.dof.aperture_fstop = 1.6
    s = canvas()
    x, y = s.x, s.y
    s.color[:] = linear("03030b")
    dust = s.noise(31, 210, 7)
    core = bump(x, y, -10, 500, 210, 74, 0.2)
    halo = bump(x, y, 60, 440, 330, 150, 0.24)
    lane = bump(x, y, 760, 505, 190, 74, 0.42)
    s.color += (halo * (0.1 + 1.9 * dust**2))[..., None] * linear("5874a8") * 0.55
    s.color += (core * (0.25 + 1.6 * dust**2))[..., None] * linear("fbeaff") * 2.4
    s.color += (lane * (0.1 + 1.5 * dust**2))[..., None] * linear("a79da8") * 0.75
    s.color += (bump(x, y, 700, 380, 120, 110) * dust)[..., None] * linear("4a4650") * 0.5
    stars(s, 11, 620, 1.3, ("dfe6ff", "ffffff", "e8e4ff"), big=0.05)
    stars(s, 12, 1100, 1.0, ("dfe6ff", "ffffff"), np.clip(halo * 1.4, 0, 1), 0.02)
    backdrop(rig, s)

    tone = (0.4, 0.222, 0.122)
    left = [(-40, 585), (60, 556), (225, 529), (300, 508), (372, 472), (420, 520), (512, 640), (512, 780), (-40, 780)]
    cloth(rig, left, ellipsoid(400, 900, 620, 460, 210, -190), (0.006, 0.0065, 0.01), 5, 7, 0.55, bevel=26,
          seams=[([(236, 528), (222, 600), (230, 700)], 5, 6)])
    right = [(1064, 572), (980, 560), (850, 535), (760, 506), (668, 474), (628, 540), (512, 640), (512, 780), (1064, 780)]
    cloth(rig, right, ellipsoid(640, 900, 620, 460, 208, -190), (0.004, 0.0042, 0.005), 6, 7, 0.55, bevel=26,
          seams=[([(806, 540), (812, 600), (806, 700)], 5, 6)])
    cloth(rig, [(980, 560), (1040, 564), (1040, 760), (980, 760)], plane(20), (0.03, 0.03, 0.034), 7, 0, 0.5,
          bevel=5, smooth=False)
    plate(rig, [(829, 616), (836, 612), (841, 630), (836, 640), (830, 636)], 60, STEEL, 3, 0.9, 0.2, wear=0.1)
    # Neck between the lapels, then the crimson lining on one side.
    s = Sheet([(396, 420), (390, 500), (420, 556), (480, 604), (515, 618), (552, 604), (616, 552), (648, 500), (648, 420)],
              ellipsoid(520, 460, 190, 260, 150, -120, 2.3), 16, 14, True)
    flesh(s, 61, tone, 0)
    for cx, cy, sx, sy, turn, up in ((520, 590, 15, 26, 0, 9), (440, 540, 12, 60, -0.5, 10), (604, 540, 12, 60, 0.5, 9)):
        s.h += up * bump(s.x, s.y, cx, cy, sx, sy, turn)
    rig.add(s, "Neck", 40, head=False, skin=0.1)
    lining = [(372, 478), (346, 522), (334, 580), (345, 640), (350, 760), (560, 760), (520, 660), (470, 610),
              (400, 560), (380, 520)]
    cloth(rig, lining, plane(24, 0.25, 0.1, 400, 560), (0.13, 0.006, 0.008), 8, 4, 0.62, bevel=16,
          seams=[([(376, 500), (376, 560), (420, 610), (500, 660)], 7, 8), ([(356, 520), (352, 580), (390, 650)], 4, 4)])
    cloth(rig, [(382, 494), (392, 536), (430, 575), (482, 606), (515, 632), (520, 760), (450, 640), (396, 580)],
          plane(46), (0.02, 0.018, 0.019), 9, 2, 0.6, bevel=8)
    cloth(rig, [(664, 480), (690, 510), (650, 590), (560, 660), (515, 760), (506, 660), (518, 622), (560, 604),
                (622, 556), (652, 510)], plane(48), (0.02, 0.018, 0.018), 10, 3, 0.6, bevel=9)

    lobe = [(364, 226), (350, 217), (338, 226), (337, 256), (343, 292), (350, 326), (364, 332), (374, 300), (374, 240)]
    ear(rig, lobe, 20, tone, 71)
    ear(rig, [(676, 230), (690, 218), (701, 226), (700, 254), (694, 284), (690, 310), (680, 314), (668, 296), (668, 240)],
        20, tone, 73, -1)
    for a, b in (((361, 334), (366, 432)), ((683, 338), (678, 432))):
        plate(rig, stripe(a, b, 17, 13), 6, (0.05, 0.12, 0.2), 6, 0.9, 0.16, wear=0.1, name="Earpiece")
        plate(rig, stripe((a[0], a[1] + 8), (b[0], b[1] - 8), 5, 5), 16, (0.7, 0.8, 0.9), 2.5, 1, 0.12, wear=0.05)

    skin = [(524, 27), (574, 36), (612, 60), (644, 102), (665, 152), (679, 220), (678, 300), (672, 380), (662, 450), (636, 506),
            (590, 545), (524, 560), (456, 546), (406, 506), (378, 440), (368, 360), (363, 280), (366, 200),
            (376, 150), (396, 102), (428, 60), (470, 36)]
    beard = []

    def scalp(s):
        x, y = s.x, s.y
        s.h -= 15 * bump(x, y, 392, 200, 26, 60) + 15 * bump(x, y, 656, 200, 26, 60)
        s.h += 23 * bump(x, y, 524, 477, 119, 70)
        s.h += 14 * bump(x, y, 520, 175, 110, 46)
        for yy in (196, 172, 150):
            d = s.path([(440, yy + 4), (520, yy - 4), (604, yy + 4)], True)
            s.h -= 2.0 * np.exp(-((d / 3.5) ** 2))
        # Heavy lids and the pinched brow of the card.
        s.h += 9 * bump(x, y, 474, 238, 26, 9, 0.42) + 9 * bump(x, y, 566, 240, 26, 9, -0.4)

    def shade(s):
        x, y = s.x, s.y
        lip = 1.25 * bump(x, y, 530, 402, 64, 13) ** 0.7
        jaw = ramp(y + 0.0040 * (x - 524) ** 2, 446, 482)
        sides = ramp(np.abs(x - 522), 96, 122) * ramp(y, 392, 436)
        mask = np.clip(np.maximum.reduce([lip, jaw, sides, bump(x, y, 528, 460, 22, 12)]), 0, 1)
        mask = mask * (1 - np.clip(1.5 * bump(x, y, 528, 437, 70, 9), 0, 1)) * ramp(s.edge, 0, 12)
        beard.append(mask)
        s.color *= 1 - (0.80 * mask * (0.88 + 0.14 * s.noise(90, 11, 2)))[..., None] * np.array((0.88, 0.95, 1.0))
        s.color *= 1 - 0.18 * ramp(-y, -180, -60)[..., None] * np.array((0.6, 0.45, 0.3))

    face = Face(rig, skin, ellipsoid(522, 290, 184, 300, 205, -20, 2.5), tone, 40,
                eyes=[((489, 271), (414, 266), 10, 11, (3, -1)), ((568, 272), (638, 268), 10, 11, (0, -1))],
                brows=[[(506, 246), (478, 224), (438, 221), (398, 236)], [(545, 249), (572, 226), (614, 223), (656, 240)]],
                nose=((524, 262), (527, 350), (528, 374), (488, 360), (570, 360)),
                mouth=((460, 436), (602, 434), (530, 434), 8, 13), chin=(526, 500), k=8.2, iris=(0.05, 0.075, 0.2),
                cheeks=((424, 330), (624, 330)), brow=(0.075, 0.043, 0.025), brow_width=2.5, frown=0.9, lash=0.25,
                sculpt=scalp, paint=shade, lips=(0.12, 0.3, 0.3), reach=16, bevel=44, drop=70, age=1.0, blush=0.1)
    s = face.build()

    def way(x, y):
        a = (x - 526) / 130
        return a * np.where(y < 425, 0.9, 0.35), np.where(y < 425, 0.55, 1.0)

    lines = fur(s, beard[0] * 0.9, 19000, 9, way, 9, 3.0, 0.5)
    strands(rig, lines, 0.5, tones(len(lines), (0.06, 0.028, 0.012), 5, 0.4, (0.16, 0.075, 0.03), 0.12), 0.5, 0.8)

    target = (520, 320, 120)
    rig.lamp((-560, 640, 420), target, "ffc684", 1250, 220)
    rig.lamp((1520, 700, 330), target, "ffbf80", 520, 220)
    rig.lamp((500, 1500, 560), target, "ffcc90", 900, 200, gloss=False)
    rig.lamp((420, -700, 700), target, "a8a0c8", 300, 400)
    rig.lamp((420, 200, 2200), target, "c0b4d0", 80, 500, gloss=False)


def limb(rig, spine, color, seed, skin=False, rough=0.55, metal=0.0, edit=None, name="Limb", flat=1.0, smooth=True, cut=None):
    """A rounded arm along (x, y, height, radius) stations."""
    p = curve(spine, count=12) if smooth else np.asarray(spine, float)
    lo, hi = (p[:, :2] - p[:, 3:]).min(0) - 3, (p[:, :2] + p[:, 3:]).max(0) + 3
    s = Sheet([(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])], plane(0), 0)
    best = np.full(s.x.shape, -1e9)
    level = np.zeros(s.x.shape)
    for (ax, ay, az, ar), (bx, by, bz, br) in zip(p, p[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((s.x - ax) * dx + (s.y - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
        d = np.hypot(s.x - ax - t * dx, s.y - ay - t * dy)
        r = ar + (br - ar) * t
        inner = r - d
        height = az + (bz - az) * t + flat * np.sqrt(np.maximum(r * r - d * d, 0)) - flat * r * 0.5
        pick = inner > best
        best, level = np.where(pick, inner, best), np.where(pick, height, level)
    s.edge, s.h = best, blur(level, 2)
    if cut:
        hem = s.shape(cut, True)
        s.h -= 5 * (1 - dome(hem / 5))
        s.edge = np.minimum(s.edge, hem)
    if skin:
        flesh(s, seed, color, 0)
    else:
        s.coat(color, metal, rough)
        s.color *= (0.85 + 0.3 * s.noise(seed, 60, 4))[..., None]
    if edit:
        edit(s)
    rig.add(s, name, 40, head=False, skin=0.08 if skin else 0)
    return s


class Mirror:
    """Move a figure drawn once into another card, scaled and turned about."""

    def __init__(self, scale=1.0, x=0.0, y=0.0, flip=False):
        self.m, self.x, self.y, self.flip = scale, x, y, -1 if flip else 1

    def __call__(self, points):
        p = np.asarray(points, float)
        q = p * self.m
        q[..., 0] = self.x + self.flip * p[..., 0] * self.m
        q[..., 1] += self.y
        return q if p.ndim == 1 else [tuple(v) for v in q]


def mercenary(rig, T, tone, shirt, vest, hair, arms=True):
    """Jake Logan from the belt up in his shirt, vest and bandolier."""
    m = T.m

    def oval(cx, cy, a, b, c, low, power=2.3):
        (x, y) = T((cx, cy))
        return ellipsoid(x, y, a * m, b * m, c * m, low * m, power)

    torso = [(396, 300), (440, 322), (510, 335), (574, 300), (610, 308), (660, 318), (690, 330), (712, 400), (690, 470),
             (650, 560), (640, 660), (365, 660), (372, 560), (368, 440), (330, 400), (300, 350), (340, 318)]
    cloth(rig, T(torso), oval(510, 520, 260, 260, 85, -60), shirt, 21, 7 * m, 0.72, bevel=22 * m, name="Shirt",
          seams=[(T([(414, 304), (450, 332), (510, 345), (570, 316)]), 3 * m, 3 * m)], weave=0.2)
    s = Sheet(T([(446, 220), (446, 270), (430, 290), (398, 301), (440, 325), (510, 337), (560, 316), (577, 300), (550, 286), (541, 225)]),
              oval(498, 270, 90, 130, 50, -20), 10 * m, 9 * m, True)
    flesh(s, 23, tone, 0)
    for a, b, w, h in (((452, 262), (500, 318), 5, 6), ((544, 262), (514, 318), 5, 6)):
        d = s.path(T([a, b]))
        s.h += h * m * np.exp(-((d / (w * m)) ** 2))
    x, y = T((498, 262))
    s.color *= 1 - 0.6 * bump(s.x, s.y, x, y, 60 * m, 24 * m)[..., None]
    x, y = T((508, 322))
    s.h -= 4 * m * bump(s.x, s.y, x, y, 6 * m, 8 * m)
    rig.add(s, "Neck", 30, head=False, skin=0.08)
    lower = [(376, 344), (420, 380), (460, 396), (540, 394), (604, 404), (600, 308), (640, 312), (646, 420), (640, 660),
             (366, 660), (374, 500), (384, 420)]
    cloth(rig, T(lower), oval(510, 560, 240, 300, 88, -40), vest, 25, 5 * m, 0.7, bevel=5 * m, smooth=False, weave=0.25,
          seams=[(T([(392, 396), (460, 406), (600, 414)]), 3 * m, 3 * m), (T([(606, 320), (612, 400)]), 2.5 * m, 2 * m),
                 (T([(410, 420), (404, 640)]), 3 * m, 2 * m), (T([(600, 440), (596, 640)]), 3 * m, 2 * m)])

    # Bandolier and shoulder strap.
    def belt(a, b, width, z0, z1, color, seed, pads):
        ends = np.array([T(a), T(b)])
        way = ends[1] - ends[0]
        size = np.hypot(*way)
        way /= size

        def base(x, y):
            t = np.clip(((x - ends[0][0]) * way[0] + (y - ends[0][1]) * way[1]) / size, 0, 1)
            return m * (z0 + (z1 - z0) * t + 14 * np.sin(pi * t))

        def dress(s):
            t = ((s.x - ends[0][0]) * way[0] + (s.y - ends[0][1]) * way[1]) / size
            q = ((s.x - ends[0][0]) * -way[1] + (s.y - ends[0][1]) * way[0]) / m
            s.h -= 1.2 * m * np.exp(-(((np.abs(q) - width * 0.4) / 1.2) ** 2))
            for lo, hi, w, up, tint, metal in pads:
                mask = np.minimum(np.minimum(t - lo, hi - t) * size, (w / 2 - np.abs(q)) * m)
                s.lift(mask, up * m, 3 * m)
                s.coat(tint, metal, 0.4, mask / 1.4 + 0.5)

        plate(rig, stripe(*ends, width * m), 0, color, 3 * m, 0.1, 0.5, seed, 0.3, base=base, edit=dress, name="Strap")

    black, slate = (0.022, 0.024, 0.03), (0.07, 0.078, 0.092)
    belt((338, 296), (512, 428), 38, 62, 92, black, 31,
         [(0.02, 0.14, 40, 6, slate, 0.5), (0.18, 0.24, 42, 8, (0.2, 0.2, 0.21), 0.8), (0.3, 0.62, 46, 9, slate, 0.35),
          (0.36, 0.54, 26, 4, black, 0.2), (0.43, 0.46, 6, 4, STEEL, 0.9), (0.68, 0.74, 42, 7, (0.12, 0.12, 0.13), 0.8)])
    belt((560, 540), (660, 662), 38, 92, 86, black, 33, [(0.1, 0.16, 40, 5, slate, 0.6), (0.62, 0.86, 30, 6, slate, 0.4)])
    belt((624, 306), (622, 430), 34, 72, 92, (0.075, 0.062, 0.052), 35,
         [(0.02, 0.12, 36, 4, black, 0.2), (0.3, 0.38, 36, 6, (0.3, 0.26, 0.22), 0.7), (0.62, 0.66, 36, 4, black, 0.4)])

    # Head: ears, face, then a dark cap of hair under loose locks.
    ear(rig, T([(430, 150), (418, 146), (409, 156), (412, 178), (418, 198), (428, 206), (436, 190)]), 18 * m, tone, 41, T.flip)
    ear(rig, T([(554, 160), (562, 158), (566, 170), (563, 192), (556, 208), (548, 196)]), 12 * m, tone, 42, -T.flip)
    skin = [(436, 96), (500, 88), (554, 92), (558, 140), (560, 180), (554, 214), (541, 246), (514, 263), (482, 262),
            (453, 238), (434, 204), (429, 150)]

    def shape(s):
        p = T([(434, 170), (446, 214), (468, 246)])
        d = s.path(p, True)
        s.h += 1.5 * m * np.exp(-((d / (9 * m)) ** 2))

    def shadow(s):
        x, y = T((500, 232))
        grit = s.noise(50, 3, 2)
        jaw = ramp(s.y, y - 30 * m, y + 4 * m) * 1.0 + 0.8 * bump(s.x, s.y, *T((499, 207)), 24 * m, 5 * m)
        s.color *= 1 - np.clip(jaw * (0.5 + 0.35 * grit), 0, 0.9)[..., None] * np.array((0.75, 0.68, 0.6))

    face = Face(rig, T(skin), oval(497, 178, 74, 104, 74, 10, 2.4), tone, 44, k=3.4 * m,
                eyes=[(T((489, 158)), T((452, 154)), 3.6 * m, 3.4 * m), (T((514, 158)), T((548, 156)), 3.6 * m, 3.4 * m)],
                brows=[T([(494, 153), (472, 144), (445, 151)]), T([(510, 153), (531, 145), (555, 152)])],
                nose=[T(p) for p in ((502, 154), (505, 189), (502, 200), (490, 192), (519, 192))][:3]
                + sorted((tuple(T((490, 192))), tuple(T((519, 192))))),
                mouth=(*sorted((tuple(T((474, 217))), tuple(T((522, 217))))), T((500, 214)), 3.4 * m, 5 * m),
                chin=T((500, 249)), iris=(0.05, 0.09, 0.16), gaze=(1.5 * T.flip * m, 0), cheeks=(T((456, 188)), T((541, 188))),
                brow=(0.018, 0.012, 0.012), brow_width=1.75, frown=0.9, reach=13, bevel=18 * m, drop=26 * m, lash=0.6,
                sculpt=shape, paint=shadow, lips=(0.15, 0.4, 0.4), blush=0.2, brow_count=260)
    face.build()
    cap = [(424, 168), (412, 140), (402, 112), (406, 76), (428, 52), (470, 36), (520, 33), (552, 40), (569, 72), (570, 118),
           (563, 168), (557, 150), (552, 104), (520, 98), (480, 102), (442, 104), (438, 130), (434, 168)]
    s = Sheet(T(cap), oval(490, 130, 100, 110, 66, 0), 10 * m, 12 * m)
    s.coat(np.asarray(hair) * 0.5, 0, 0.6)
    rig.add(s, "Scalp", 20, head=False)
    # Short back and sides, brushed up and forward over the brow.
    crown = [
        [(431, 172, 32), (418, 142, 40), (406, 104, 40), (412, 66, 24)],
        [(436, 134, 48), (420, 98, 58), (418, 64, 52), (440, 40, 26)],
        [(443, 102, 60), (440, 76, 76), (450, 50, 68), (478, 33, 30)],
        [(468, 100, 66), (468, 74, 86), (482, 50, 78), (512, 31, 32)],
        [(500, 98, 68), (504, 74, 88), (518, 50, 78), (544, 35, 30)],
        [(530, 96, 64), (538, 76, 82), (552, 54, 64), (566, 50, 22)],
        [(550, 100, 52), (559, 86, 62), (569, 72, 44), (574, 84, 14)],
        [(558, 168, 28), (564, 138, 36), (570, 110, 34), (573, 94, 14)],
    ]
    q = np.asarray(crown, float)
    q[..., :2] = [T(row) for row in q[..., :2]]
    q[..., 2] *= m
    lines = tresses(q, 5200, 45, 2.6 * m, 1.0, 12, 0, 7 * m, 0.5)
    # Ragged fringe over the hairline.
    rng = np.random.default_rng(47)
    locks = []
    for root in rng.uniform(440, 554, 70):
        x, y = T((root, 92 + 0.0012 * (root - 498) ** 2))
        for _ in range(9):
            a, b = rng.normal(0, 1.4 * m, 2)
            size, way = rng.uniform(6, 15) * m, m * T.flip
            locks.append(resample([(x + a, y + b - 6 * m, 66 * m), (x + a * 1.1 + 2 * way, y + b + size * 0.4, 72 * m),
                                   (x + a * 0.6 + 5 * way, y + size, 64 * m)], 12))
    lines = np.concatenate((lines, locks))
    strands(rig, lines, 0.55 * m, tones(len(lines), hair, 46, 0.5, np.asarray(hair) * 5, 0.16), 0.35, 0.7)
    if not arms:
        return
    arms_crossed(rig, T, tone, shirt)


def arms_crossed(rig, T, tone, shirt):
    glove = (0.018, 0.019, 0.022)

    def muscle(points, up, wide):
        def edit(s):
            for a, b in points:
                d = s.path([a, b])
                s.h += up * np.exp(-((d / wide) ** 2))
        return edit

    def ink(s):
        marks = [[(268, 462), (290, 452), (306, 432), (312, 446), (300, 468), (312, 486), (298, 482), (292, 508), (284, 486), (266, 494), (276, 476)],
                 [(258, 470), (272, 448), (288, 440), (276, 456), (268, 474)]]
        s.h += 5 * bump(s.x, s.y, 330, 480, 26, 60, 0.2)
        for mark in marks:
            s.coat((0.02, 0.014, 0.014), 0, 0.5, s.shape(mark) / 1.6 + 0.5)

    limb(rig, [(322, 400, 36, 60), (316, 460, 40, 62), (318, 530, 40, 50), (336, 562, 40, 36)], tone, 51, True, edit=ink)
    drape = [([(268, 450), (300, 380), (330, 340)], 16, -5), ([(380, 430), (350, 380), (350, 330)], 10, -6)]

    def creases(s):
        for line, wide, up in drape:
            s.h += up * np.exp(-((s.path(line, True) / wide) ** 2))

    limb(rig, [(334, 372, 36, 50), (326, 392, 44, 62), (320, 440, 42, 67)], shirt, 53, rough=0.75, name="Sleeve", edit=creases,
         cut=[(230, 300), (400, 300), (402, 436), (386, 444), (340, 422), (296, 436), (256, 462), (238, 470)])
    # The left forearm passes below, the gloved right arm across the chest.
    limb(rig, [(334, 550, 62, 50), (400, 546, 78, 50), (480, 534, 84, 40), (560, 530, 78, 26), (610, 522, 70, 20)], tone, 54, True,
         edit=muscle([((370, 520), (520, 520))], 5, 20))
    limb(rig, [(690, 380, 34, 44), (704, 420, 40, 54), (712, 470, 40, 54), (716, 520, 48, 42)], tone, 55, True)
    limb(rig, [(654, 364, 36, 44), (684, 384, 46, 54)], shirt, 56, rough=0.75, name="Sleeve",
         cut=[(600, 300), (760, 300), (746, 408), (716, 396), (660, 402), (640, 414), (600, 420)])
    limb(rig, [(716, 512, 90, 44), (680, 494, 116, 56), (610, 480, 122, 52), (540, 464, 118, 38), (490, 460, 112, 33)], tone, 57, True,
         edit=muscle([((520, 446), (700, 470)), ((560, 490), (680, 520))], 6, 15))

    def knuckles(s):
        for a, b in (((470, 442), (400, 446)), ((470, 456), (398, 462)), ((468, 472), (398, 478))):
            d = s.path([a, b])
            s.h -= 5 * np.exp(-((d / 3) ** 2))
        for x in (420, 446):
            d = s.path([(x, 430), (x + 4, 492)])
            s.h -= 2.5 * np.exp(-((d / 3) ** 2))
        s.h -= 4 * np.exp(-((s.path([(500, 420), (508, 500)]) / 3) ** 2))

    limb(rig, [(502, 461, 132, 33), (460, 460, 136, 33), (424, 462, 132, 29), (412, 464, 128, 26)], glove, 58, rough=0.42, edit=knuckles, name="Glove")
    limb(rig, [(600, 432, 100, 14), (640, 428, 116, 18), (664, 426, 118, 20)], glove, 59, rough=0.42, name="Glove")
    for n, path in enumerate(([(656, 412, 124, 9), (690, 402, 128, 8.5), (722, 402, 118, 7.5), (736, 408, 104, 6)],
                              [(656, 422, 128, 9.5), (692, 414, 132, 9), (722, 415, 122, 8), (732, 420, 110, 6)],
                              [(654, 433, 126, 9.5), (688, 428, 130, 9), (714, 430, 122, 8), (724, 434, 112, 6)],
                              [(652, 444, 118, 9), (680, 441, 122, 8.5), (700, 443, 114, 7.5), (708, 446, 106, 6)])):
        limb(rig, path, tone, 60 + n, True)


def jake(rig):
    # Green service bay seen through the port of a cast bulkhead.
    s = canvas(-760)
    x, y = s.x, s.y
    s.color[:] = blend(x, y, [(130, 260, 90, 120, "3a5c58"), (240, 330, 110, 130, "24403e"), (90, 480, 100, 80, "1c3634"),
                              (420, 300, 120, 160, "0c1616"), (640, 230, 160, 40, "1c3232"), (800, 300, 90, 70, "182826"),
                              (860, 460, 130, 150, "030505"), (700, 480, 130, 100, "070d0c"), (300, 590, 260, 26, "24403e"),
                              (820, 600, 120, 24, "1c302e"), (560, 420, 120, 160, "081010")])
    s.color *= (0.72 + 0.56 * s.noise(4, 90, 6))[..., None]
    for a, b, w, tint in (((110, 210), (300, 560), 5, 1.35), ((60, 560), (380, 520), 4, 1.3), ((560, 238), (890, 214), 6, 1.4),
                          ((560, 300), (880, 306), 5, 0.5), ((150, 215), (420, 430), 20, 0.8), ((640, 560), (980, 590), 3, 1.5)):
        s.color *= 1 + (tint - 1) * np.exp(-((s.path([a, b]) / w) ** 2))[..., None]
    backdrop(rig, s)
    iron = (0.03, 0.05, 0.048)
    for a, b, w in (((716, 310), (716, 560), 24), ((760, 320), (752, 550), 16), ((800, 330), (786, 520), 12), ((690, 330), (820, 322), 22),
                    ((700, 548), (840, 540), 18), ((700, 420), (800, 420), 10)):
        plate(rig, stripe(a, b, w), -560, iron, 5, 0.5, 0.5, 6, 0.4)
    wall = [(-30, -30), (1054, -30), (1054, 760), (-30, 760)]
    port = [(40, 612), (78, 226), (96, 200), (130, 190), (480, 172), (820, 160), (852, 172), (874, 204), (978, 612), (978, 760), (36, 760)]
    cast = (0.075, 0.08, 0.088)

    def casting(s):
        s.h += 9 * (s.noise(8, 160, 5) - 0.5) + 1.2 * (s.noise(9, 6, 3) - 0.5)
        s.lift(s.shape([(-30, -30), (640, -30), (380, 14), (120, 30), (-30, 44)]), -26, 5)
        for line in ([(0, 52), (380, 16), (1024, 2)], [(48, 200), (70, 176), (130, 164), (820, 134), (880, 160), (900, 200), (1010, 640)]):
            s.groove(line, 5, 5)
        slot = s.lift([(304, 92), (322, 70), (574, 52), (586, 70), (560, 76), (330, 88)], -16, 4)
        s.coat((0.006, 0.007, 0.008), 0.2, 0.7, slot / 2)
        for a in ((960, 268), (984, 480)):
            s.groove([(a[0], a[1] - 60), (a[0] + 4, a[1] + 60)], 4, 3)

    plate(rig, wall, -330, cast, 14, 0.2, 0.7, 7, 0.0, holes=[port], edit=casting, drop=22, name="Bulkhead", grime=0.75, bare=(0.16, 0.165, 0.17))
    plate(rig, [(36, 616), (980, 614), (980, 760), (36, 760)], -380, (0.035, 0.05, 0.05), 6, 0.5, 0.4, 9, 0.3)

    def speaker(cx, cy, r):
        ring = [(cx + r * cos(a), cy + r * sin(a)) for a in np.linspace(0, tau, 49)[:-1]]

        def rim(s):
            q = np.hypot(s.x - cx, s.y - cy)
            s.h -= 22 * dome((r * 0.78 - q) / 6)
            for t in (0.4, 1.97, 3.54, 5.1):
                d = s.path([(cx, cy), (cx + r * cos(t), cy + r * sin(t))])
                s.h += 16 * dome((5 - d) / 3) * (q < r * 0.78)
            s.h += 12 * dome((r * 0.5 - q) / 4) * (q > r * 0.3) + 8 * dome((r * 0.28 - q) / 3)
            s.color *= np.where((q < r * 0.78), 0.35, 1)[..., None]

        plate(rig, ring, -296, (0.09, 0.095, 0.1), 7, 0.5, 0.45, 12, 0.4, edit=rim)

    speaker(972, 60, 50)
    speaker(-18, 118, 46)
    plate(rig, [(958, 272), (1054, 266), (1054, 420), (976, 418)], -300, (0.02, 0.13, 0.13), 5, 0.4, 0.4, 13, 0.3,
          edit=lambda s: panel(s, [(974, 288), (1054, 284), (1054, 404), (986, 402)], -10, (0.035, 0.06, 0.055)))
    disc = [(1018 + 36 * cos(a), 490 + 36 * sin(a)) for a in np.linspace(0, tau, 33)[:-1]]

    def button(s):
        q = np.hypot(s.x - 1018, s.y - 490)
        s.coat((0.01, 0.01, 0.012), 0.2, 0.5, (28 - q) / 2)
        s.coat((0.5, 0.012, 0.01), 0, 0.3, np.minimum(26 - q, (s.x - 1012)) / 2, 0.25)

    plate(rig, disc, -290, (0.03, 0.16, 0.15), 6, 0.4, 0.4, 14, 0.3, edit=button, glow=1.5)
    mercenary(rig, Mirror(), (0.52, 0.31, 0.2), (0.4, 0.5, 0.6), (0.075, 0.066, 0.045), (0.017, 0.013, 0.017))
    target = (500, 330, 60)
    rig.lamp((-420, 340, 60), (420, 340, 90), "ff6a2a", 300, 260, spread=50)
    rig.lamp((960, -480, 1300), target, "e6f0ff", 1650, 200)
    rig.lamp((1420, 260, -30), (700, 380, 60), "e8f2ff", 190, 200, spread=60)
    rig.lamp((300, 100, 2200), target, "c8d0dc", 260, 500, gloss=False)
    rig.lamp((200, -500, 500), (400, 60, -330), "c8ccd8", 300, 300)


def exil(rig):
    s = canvas()
    s.color[:] = (0.002 + 0.008 * s.noise(2, 130, 4))[..., None]
    backdrop(rig, s)
    T = Mirror(1.44, 1239, -28, True)
    grey = (0.5, 0.5, 0.5)
    mercenary(rig, T, (0.46, 0.46, 0.46), (0.42, 0.42, 0.42), (0.07, 0.07, 0.07), (0.006, 0.006, 0.006), arms=False)
    # Arms hang behind the identification board.
    limb(rig, [(262, 480, 40, 50), (236, 530, 44, 58), (204, 610, 44, 52), (190, 700, 44, 48)], (0.5, 0.5, 0.5), 91, True)
    limb(rig, [(280, 474, 50, 40), (262, 492, 60, 56), (252, 520, 58, 62)], (0.55, 0.55, 0.55), 92, rough=0.75)
    limb(rig, [(770, 490, 50, 52), (806, 520, 56, 62), (822, 600, 50, 52), (826, 700, 50, 46)], (0.42, 0.42, 0.42), 93, rough=0.75)
    board = [(200, 562), (828, 562), (836, 720), (194, 720)]
    plate(rig, board, 190, (0.72, 0.72, 0.72), 4, 0.0, 0.6, 94, None, name="Board")
    bpy = rig.bpy
    text = bpy.data.curves.new("Number", "FONT")
    text.body = "209-160N-T18F209-1SP17-CU5TA5-2"
    text.align_x, text.align_y = "CENTER", "CENTER"
    text.extrude, text.offset = 0.001, 0.035
    obj = bpy.data.objects.new("Number", text)
    rig.scene.collection.objects.link(obj)
    obj.location = place([(496, 607, 193)])[0]
    obj.rotation_euler = (pi / 2, 0, 0)
    obj.scale = (0.268, 0.5, 1)
    obj.data.materials.append(rig.finish((0.02, 0.02, 0.02), 0, 0.7))
    target = (520, 330, 80)
    rig.lamp((-420, -200, 700), target, grey, 6000, 200)
    rig.lamp((900, 100, 1500), target, grey, 1300, 400)


def mugshot(e):
    """Overexposed identity film: grey, soft and coarse."""
    rng = np.random.default_rng(12)
    g = e @ np.array((0.3, 0.59, 0.11))
    g = soften(g[..., None], 2)[..., 0]
    clumps = soften(rng.normal(0, 1, (ROWS, SIZE, 1)), 1)[..., 0]
    coarse = soften(rng.normal(0, 1, (ROWS, SIZE, 1)), 3)[..., 0]
    noise = clumps / clumps.std() * 0.03 + coarse / coarse.std() * 0.022
    g = g + 0.2 * (g - 0.5) * (1 - (2 * g - 1) ** 2)
    g = np.clip(g * 1.02 + noise, 0.01, 0.97)
    return np.repeat(g[..., None], 3, 2)


def twilight(rig, base, light, seed, stretch=3.4, share=0.5, contrast=0.16, wisps=(), extra=None, height=-700, scale=300,
             detail=8):
    """Clouds between two colour fields, drawn out along the horizon."""
    s = canvas(height)
    x, y = s.x, s.y
    dark, lit = blend(x, y, base), blend(x, y, light)
    n = s.noise(seed, scale / stretch, detail, stretch) * 0.62 + s.noise(seed + 1, scale / 3 / stretch, 6, stretch) * 0.38
    mask = ramp(n, share - contrast, share + contrast)
    s.color[:] = dark + (lit - dark) * mask[..., None]
    s.color *= (0.82 + 0.36 * s.noise(seed + 2, 46 / stretch, 5, stretch * 1.3))[..., None]
    for line, width, code, amount in wisps:
        d = s.path(line, True) + 16 * (s.noise(seed + 3, 60, 5) - 0.5)
        w = amount * np.exp(-((d / width) ** 2)) * (0.3 + 1.1 * s.noise(seed + 4, 60 / stretch, 5, stretch))
        s.color += (linear(code) - s.color) * np.clip(w, 0, 1)[..., None]
    if extra:
        extra(s)
    backdrop(rig, s)
    return s


def flight_collar(rig, dx, dy, suit, strap, metal, ring, seed, neck, shoulders=None, k=1.0):
    """Ring seal, webbing and buckles shared by the pressure suits."""

    def at(points):
        return [(555 + (x - 555) * k + dx, 560 + (y - 560) * k + dy, *z) for x, y, *z in points]

    body = shoulders or at([(100, 660), (125, 625), (165, 585), (228, 542), (330, 518), (430, 500), (680, 500), (790, 522),
                            (880, 545), (945, 585), (985, 640), (1000, 700), (980, 800), (100, 800)])
    cloth(rig, body, ellipsoid(552 + dx, 880 + dy, 520, 410, 190, -150), suit, seed, 7, 0.4, 0.18, 26, weave=0.05,
          seams=[(at([(330, 520), (318, 640)]), 4, 5), (at([(780, 520), (800, 640)]), 4, 5)], gloss=0.25)
    strap, metal, ring = np.asarray(strap), np.asarray(metal), np.asarray(ring)
    # Webbing drawn from the shoulders to the chest plate.
    for side in (-1, 1):
        def m(points):
            return at([(552 + side * a, b) for a, b in points])

        web = [(176, 488), (228, 500), (252, 560), (258, 600), (196, 606), (186, 560), (150, 520)]
        plate(rig, m(web), 62, strap, 9, 0.1, 0.6, seed + 1, 0.15, smooth=True, name="Webbing",
              base=plane(62, -0.12 * side, 0.15, 552 + side * 210 + dx, 560 + dy))
        plate(rig, m([(150, 575), (260, 590), (262, 660), (130, 660)]), 56, strap * 0.7, 6, 0.1, 0.6, seed + 2, 0.1)
        for a, b, w, z in (((150, 578), (258, 590), 34, 92), ((60, 602), (150, 580), 17, 86), ((60, 628), (170, 612), 14, 78)):
            ends = m([a, b])
            plate(rig, stripe(*ends, w), z, metal, 5, 0.55, 0.36, seed + 3, 0.35, name="Buckle",
                  edit=lambda s, p=ends: s.groove(p, 2, 2))
        plate(rig, stripe(*m([(148, 566), (166, 604)]), 20), 100, metal * 0.8, 4, 0.7, 0.3, seed + 4, 0.3)
        plate(rig, stripe(*m([(246, 574), (262, 612)]), 12), 98, metal * 1.1, 4, 0.7, 0.3, seed + 5, 0.3)
        plate(rig, m([(24, 596), (120, 584), (128, 640), (20, 650)]), 48, strap * 0.8, 5, 0.15, 0.55, seed + 6, 0.1)
    neck(at)
    for rx, ry, y, z, r, tint, lo in ((160, 64, 518, 66, 19, ring, 0.35), (142, 52, 506, 76, 10, ring * 0.7, 0.3)):
        path = at([(552 + rx * cos(a), y + ry * sin(a), z + 58 * sin(a)) for a in np.linspace(-lo, pi + lo, 25)])
        rig.tube(path, r * k, rig.finish(tuple(tint), 0.4, 0.34), head=False, sides=48)
    clasp = [(506, 574), (518, 566), (538, 566), (550, 574), (549, 620), (540, 628), (516, 628), (507, 620)]
    plate(rig, at(clasp), 158, ring * 1.4, 6, 0.6, 0.35, seed + 7, 0.35, name="Clasp",
          edit=lambda s: panel(s, at([(516, 580), (540, 580), (539, 616), (517, 616)]), -5, ring * 0.7))


def facets(rig, shapes, z, colors, seed, metal=0.75, rough=0.28):
    """Bent steel plates in the open collar."""
    for n, (shape, tilt) in enumerate(shapes):
        plate(rig, shape, 0, colors[n % len(colors)], 3, metal, rough, seed + n, 0.15,
              base=plane(z, *tilt, *np.mean(shape, 0)), name="Gorget")


def brix(rig):
    s = canvas()
    s.color[:] = linear("020206")
    backdrop(rig, s)
    teal, tan = (0.036, 0.066, 0.072), (0.3, 0.25, 0.215)

    def neck(at):
        plate(rig, at([(420, 460), (668, 460), (668, 520), (600, 560), (490, 560), (428, 520)]), 0, (0.2, 0.2, 0.21), 8, 0.6,
              0.4, 61, 0.2, base=ellipsoid(545, 480, 140, 120, 80, -20), smooth=True)
        facets(rig, [(at([(430, 474), (500, 486), (505, 545), (450, 520), (424, 496)]), (0.5, 0.3)),
                     (at([(500, 486), (580, 486), (592, 548), (500, 550)]), (0, 0.45)),
                     (at([(580, 486), (660, 476), (662, 500), (640, 530), (592, 548)]), (-0.5, 0.3))],
               58, [(0.36, 0.33, 0.32), (0.3, 0.33, 0.36)], 62)

    flight_collar(rig, 0, 4, (0.24, 0.21, 0.185), teal, tan, (0.13, 0.125, 0.14), 70, neck)

    # Warm light climbs the face from the left and leaves the brow in shade.
    skin = [(392, 236), (450, 226), (530, 222), (610, 226), (668, 236), (672, 300), (650, 370), (616, 430), (580, 470),
            (526, 482), (476, 470), (440, 430), (408, 370), (390, 300)]

    def shade(s):
        rough = ramp(s.y, 380, 420) * 0.4 + 0.3 * bump(s.x, s.y, 525, 372, 40, 8)
        s.color *= 1 - (rough * (0.4 + 0.4 * s.noise(50, 4, 2)))[..., None] * np.array((0.6, 0.55, 0.5))

    Face(rig, skin, ellipsoid(528, 330, 150, 190, 120, -20, 2.4), (0.56, 0.3, 0.16), 40, k=7.0,
         eyes=[((492, 280), (436, 274), 5.5, 7), ((560, 280), (618, 274), 5.5, 7)],
         brows=[[(504, 268), (470, 257), (424, 260)], [(548, 268), (584, 257), (630, 260)]],
         nose=((527, 276), (523, 344), (523, 362), (497, 350), (549, 350)),
         mouth=((484, 396), (567, 394), (525, 394), 5, 9), chin=(526, 452), iris=(0.13, 0.19, 0.26),
         cheeks=((440, 326), (614, 326)), brow=(0.05, 0.03, 0.018), brow_width=1.6, frown=0.7, paint=shade, drop=60,
         reach=14, lips=(0.12, 0.4, 0.38)).build()
    plate(rig, [(380, 226), (690, 226), (690, 360), (380, 360)], -60, (0.012, 0.014, 0.018), 5, 0.1, 0.8, 77, None)

    # Ear shells and the shallow crown.
    shells = ((-1, (0.06, 0.065, 0.085), [(352, 126), (338, 160), (322, 220), (315, 290), (322, 354), (350, 380), (420, 380), (420, 126)]),
              (1, (0.085, 0.11, 0.17), [(664, 118), (706, 122), (736, 140), (752, 200), (760, 270), (757, 330), (750, 360),
                                        (716, 380), (640, 380), (640, 126)]))
    for side, tint, points in shells:
        def vent(s, e=side):
            panel(s, [(536 + e * a, b) for a, b in ((146, 178), (180, 190), (178, 210), (144, 198))], -7, (0.03, 0.035, 0.06))
            s.groove([(536 + e * a, b) for a, b in ((160, 120), (176, 250), (170, 380))], 4, 5)

        plate(rig, points, 0, tint, 20, 0.45, 0.42, 80 + side, 0.12, base=ellipsoid(536, 260, 260, 260, 170, -80), smooth=True,
              drop=36, name="Ear shell", edit=vent)
    crown = [(358, 150), (368, 116), (384, 88), (412, 62), (446, 40), (490, 33), (560, 31), (614, 36), (650, 52), (682, 78),
             (704, 108), (720, 150), (700, 190), (370, 190)]

    def cap(s):
        for shape in ([(462, 38), (520, 32), (614, 37), (606, 50), (578, 68), (470, 68), (455, 56)],
                      [(400, 92), (420, 82), (428, 92), (424, 116), (400, 118)], [(624, 90), (640, 82), (646, 96), (644, 116), (622, 112)]):
            panel(s, shape, 5, tan, 4, 0.3, 0.5)
        for line in ([(446, 40), (436, 120)], [(630, 42), (662, 122)], [(384, 90), (372, 190)], [(690, 86), (700, 190)]):
            s.groove(line, 4, 5)

    plate(rig, crown, 0, teal, 16, 0.4, 0.42, 83, 0.25, base=ellipsoid(538, 180, 196, 176, 190, -10), smooth=True, drop=26,
          edit=cap, name="Crown")
    brow = [(368, 124), (440, 116), (536, 114), (632, 116), (668, 124), (676, 180), (700, 226), (706, 238), (640, 240),
            (600, 248), (536, 250), (470, 248), (440, 240), (334, 240), (344, 218), (362, 178)]
    plate(rig, brow, 0, teal, 11, 0.42, 0.38, 84, 0.2, base=ellipsoid(536, 190, 220, 170, 205, 0, 2.6), drop=20, name="Brow plate")

    def emblem(s):
        panel(s, [(476, 133), (546, 133), (541, 229), (481, 229)], -7, (0.09, 0.12, 0.125))
        panel(s, [(498, 144), (540, 144), (535, 200), (502, 200)], 9, (0.55, 0.5, 0.45), 4, 0.6, 0.3)
        panel(s, [(500, 206), (536, 206), (532, 222), (506, 222)], 7, (0.5, 0.46, 0.42), 4, 0.6, 0.3, smooth=True)
        for y in (160, 178, 196):
            s.groove([(480, y), (496, y)], 2, 3)
        s.groove([(480, 196), (500, 220)], 2, 3)

    plate(rig, [(467, 124), (555, 124), (548, 237), (474, 237)], 214, (0.5, 0.48, 0.46), 4, 0.85, 0.28, 85, 0.3, edit=emblem,
          name="Emblem")

    # Cheek guards wrap the eye port and leave the mouth bare.
    left = [(334, 236), (380, 240), (372, 260), (378, 296), (400, 322), (440, 334), (462, 344), (474, 366), (484, 384), (484, 470),
            (440, 466), (404, 440), (374, 396), (350, 366), (322, 358), (318, 300), (326, 250)]
    right = [(708, 236), (660, 240), (672, 262), (668, 292), (650, 320), (610, 334), (590, 344), (578, 362), (568, 384), (566, 470),
             (620, 466), (668, 440), (700, 396), (716, 368), (752, 356), (756, 300), (740, 250)]
    for side, points in ((-1, left), (1, right)):
        def guard(s, e=side):
            rim = [(536 + e * a, b) for a, b in ((166, 236), (172, 266), (164, 300), (140, 328), (92, 342), (66, 354), (52, 380))]
            d = s.path(rim, True)
            s.h += 9 * np.exp(-(((d - 7) / 6) ** 2))
            s.color *= (1 + 1.6 * np.exp(-(((d - 5) / 4) ** 2)))[..., None]
            s.h -= 12 * ramp(s.y, 366, 376) * (np.abs(s.x - 536) > 56)
            s.groove([(536 + e * 214, 362), (536 + e * 60, 368)], 4, 6)

        plate(rig, points, 0, teal, 12, 0.42, 0.36, 86 + side, 0.15, base=ellipsoid(536, 300, 236, 220, 205, -10, 2.5), smooth=True,
              drop=24, edit=guard, name="Cheek guard")
        hose = [(536 + side * a, b, z) for a, b, z in ((190, 372, 84), (160, 394, 118), (128, 410, 138), (98, 418, 146))]
        rig.tube(hose, 11, rig.finish((0.3, 0.32, 0.34), 0.95, 0.2), 6, 0.3, head=False)
        knob = [(536 + side * 62 + 9 * cos(a), 350 + 9 * sin(a)) for a in np.linspace(0, tau, 17)[:-1]]
        plate(rig, knob, 178, (0.6, 0.6, 0.6), 4, 0.9, 0.2, 89, 0.1)
    target = (530, 330, 100)
    rig.lamp((60, 760, 1500), (524, 376, 100), "ffbc70", 36, 50, spread=7)
    rig.lamp((900, -500, 900), target, "bcd0ec", 560, 300)
    rig.lamp((-300, -500, 1200), (200, 560, 60), "ffe8d8", 500, 200)
    rig.lamp((1500, 180, 150), target, "a8c0f0", 500, 200)
    rig.lamp((-500, 60, 60), target, "ffd0e0", 350, 160)
    rig.lamp((460, 200, 2300), target, "d8dce4", 260, 500, gloss=False)


def anna(rig):
    base = [(60, 60, 200, 60, "5a5550"), (300, 40, 160, 60, "6e5a50"), (900, 50, 220, 60, "545656"), (160, 200, 240, 70, "7a6254"),
            (900, 200, 200, 90, "7a675e"), (100, 330, 220, 60, "a06a50"), (920, 330, 180, 60, "a26a52"), (170, 460, 200, 60, "f0b070"),
            (920, 440, 180, 60, "e08a5e"), (100, 560, 260, 36, "d87850"), (940, 520, 160, 40, "a85c48"), (900, 600, 200, 40, "2e1c1c"),
            (60, 620, 200, 24, "7a3c38")]
    lit = [(150, 40, 200, 60, "e0a888"), (360, 60, 140, 40, "eeb090"), (850, 80, 240, 60, "a09088"), (140, 180, 260, 60, "e0906e"),
           (900, 210, 200, 70, "c8a490"), (150, 330, 240, 60, "f4b080"), (900, 380, 200, 60, "ffae78"), (180, 440, 180, 60, "ffe29a"),
           (250, 500, 140, 40, "ffd890"), (60, 500, 160, 40, "ffce90"), (900, 460, 160, 40, "ffc48c"), (120, 590, 220, 26, "ff8a58"),
           (930, 560, 140, 30, "c06a50"), (900, 620, 200, 24, "2a1a1c")]

    def skyline(s):
        n = s.noise(9, 26, 5)
        ground = 644 - 30 * n
        for cx, w, h in ((150, 46, 26), (180, 26, 30), (960, 110, 46), (900, 60, 34)):
            ground = np.minimum(ground, 640 - h * np.exp(-(((s.x - cx) / w) ** 2)) * (0.65 + 0.7 * n))
        dark = ramp(s.y, ground - 2, ground + 3)
        for x, top, w in ((126, 578, 2.2), (72, 604, 1.8), (100, 612, 1.4)):
            dark = np.maximum(dark, ramp(w - np.abs(s.x - x), -0.6, 0.6) * (s.y > top))
        s.color *= 1 - 0.94 * dark[..., None]

    twilight(rig, base, lit, 31, 3.4, 0.5, 0.18, [
        ([(-20, 20), (160, 50), (300, 20), (420, 60)], 10, "f0b898", 0.8), ([(-20, 110), (200, 90), (420, 70)], 8, "f4b496", 0.7),
        ([(-20, 178), (160, 186), (330, 180)], 8, "f0a07c", 0.8), ([(700, 110), (840, 118), (1040, 88)], 10, "c8a89a", 0.6),
        ([(760, 220), (900, 214), (1040, 196)], 8, "dcb4a0", 0.7)], skyline, scale=330)
    plum, lilac = (0.085, 0.07, 0.17), (0.12, 0.095, 0.24)

    def neck(at):
        s = Sheet([(478, 420), (470, 500), (440, 560), (470, 610), (560, 622), (640, 610), (676, 560), (656, 500), (636, 420)],
                  ellipsoid(560, 500, 124, 220, 110, -30, 2.3), 12, 14, True)
        s.coat(plum, 0.1, 0.5)
        for x in (520, 600):
            s.groove([(x, 440), (x + (x - 560) * 0.6, 560)], 5, 5)
        s.h += 2 * np.sin((s.y + 0.001 * (s.x - 560) ** 2) / 5) * ramp(-s.y, -500, -480)
        rig.add(s, "Neck", 30, head=False)
        facets(rig, [([(470, 564), (530, 560), (540, 616), (490, 612), (450, 590)], (0.3, 0.3)),
                     ([(530, 560), (584, 562), (606, 600), (540, 616)], (-0.1, 0.5)),
                     ([(586, 548), (656, 540), (640, 566), (614, 580)], (-0.6, -0.1))],
               72, [(0.2, 0.13, 0.17), (0.2, 0.13, 0.18), (0.75, 0.42, 0.45)], 62, 0.4, 0.4)

    body = [(216, 690), (236, 632), (268, 596), (320, 568), (400, 548), (720, 540), (800, 546), (880, 562), (940, 594), (972, 640),
            (990, 700), (980, 800), (216, 800)]
    flight_collar(rig, 5, 46, lilac, (0.09, 0.085, 0.17), (0.3, 0.27, 0.4), (0.15, 0.12, 0.27), 90, neck, body, 0.93)

    skin = [(420, 190), (446, 150), (500, 116), (560, 118), (622, 146), (648, 206), (658, 280), (656, 340), (642, 396), (612, 444),
            (580, 468), (548, 479), (512, 468), (476, 434), (444, 388), (424, 330), (414, 260)]

    def shape(s):
        s.h += 9 * bump(s.x, s.y, 455, 340, 30, 24) + 8 * bump(s.x, s.y, 624, 338, 24, 24)

    def makeup(s):
        for cx, cy, turn in ((468, 250, 0.1), (602, 248, -0.1)):
            s.color *= 1 - 0.62 * bump(s.x, s.y, cx, cy + 4, 36, 11, turn)[..., None] * np.array((0.6, 0.8, 0.55))

    Face(rig, skin, ellipsoid(538, 300, 126, 196, 135, 0, 2.35), (0.66, 0.37, 0.3), 41, k=7.6,
         eyes=[((506, 270), (432, 262), 9, 7, (1, -1)), ((568, 268), (642, 260), 9, 7, (-1, -1))],
         brows=[[(508, 246), (474, 237), (430, 242)], [(566, 244), (602, 234), (648, 242)]],
         nose=((538, 262), (541, 330), (541, 349), (519, 340), (563, 338)),
         mouth=((502, 394), (582, 389), (543, 389), 21, 31), chin=(547, 456), iris=(0.17, 0.2, 0.2),
         cheeks=((456, 326), (622, 322)), brow=(0.09, 0.042, 0.022), brow_width=1.5, frown=0.0, folds=0.25, reach=13,
         lips=(0.1, 0.58, 0.4), lash=2.2, sculpt=shape, paint=makeup, blush=0.5, bevel=30, drop=46).build(0.14)

    # Hair: a dark mass first, then swept locks from the parting out to the shoulders.
    mass = [(500, 22), (430, 40), (372, 104), (338, 196), (324, 290), (336, 340), (320, 430), (322, 490), (366, 540), (430, 536),
            (470, 480), (450, 410), (420, 330), (416, 230), (440, 170), (500, 140), (560, 140), (620, 180), (650, 260), (656, 360),
            (650, 440), (690, 500), (740, 524), (800, 534), (836, 490), (822, 420), (804, 350), (778, 280), (746, 190), (700, 106),
            (650, 44), (590, 20)]
    s = Sheet(mass, ellipsoid(560, 280, 290, 330, 90, 0, 2.2), 26, 40, True)
    s.coat((0.09, 0.036, 0.012), 0, 0.6)
    rig.add(s, "Hair mass", 30, head=False)
    blond, pale, amber = (0.66, 0.42, 0.21), (0.92, 0.74, 0.5), (0.36, 0.19, 0.075)
    sides = [
        ([  # Left sweep, inner to outer
            [(528, 126, 150), (486, 138, 168), (446, 166, 160), (420, 226, 140), (414, 300, 128), (426, 380, 120), (452, 440, 108), (462, 490, 90)],
            [(526, 108, 158), (472, 116, 184), (424, 160, 178), (396, 230, 164), (388, 310, 156), (400, 390, 150), (432, 450, 132), (446, 520, 96)],
            [(524, 84, 160), (462, 86, 188), (404, 140, 186), (372, 220, 178), (362, 300, 166), (376, 370, 164), (398, 440, 156), (410, 540, 96)],
            [(520, 58, 150), (450, 56, 176), (388, 116, 170), (352, 204, 156), (340, 290, 142), (356, 350, 138), (356, 430, 142), (376, 546, 92)],
            [(512, 34, 126), (444, 38, 142), (376, 98, 130), (338, 192, 110), (324, 284, 94), (342, 336, 92), (324, 420, 98), (340, 526, 84)],
            [(506, 22, 96), (438, 32, 96), (368, 96, 80), (332, 190, 60), (319, 284, 44), (336, 336, 46), (316, 424, 50), (326, 506, 58)],
        ], 20000),
        ([  # Right sweep
            [(530, 126, 150), (572, 118, 170), (612, 150, 166), (634, 220, 146), (650, 300, 132), (656, 380, 122), (664, 440, 110), (700, 506, 90)],
            [(532, 108, 158), (580, 94, 190), (628, 128, 192), (656, 210, 176), (674, 300, 164), (690, 390, 156), (706, 460, 142), (740, 530, 96)],
            [(534, 84, 162), (590, 66, 196), (648, 108, 200), (686, 200, 190), (708, 290, 180), (734, 380, 172), (752, 460, 156), (776, 540, 96)],
            [(534, 58, 150), (600, 44, 182), (668, 92, 184), (714, 186, 174), (742, 276, 162), (772, 366, 154), (790, 450, 140), (804, 542, 92)],
            [(530, 34, 124), (606, 26, 146), (690, 84, 144), (742, 180, 130), (770, 272, 114), (800, 360, 106), (820, 440, 98), (830, 518, 78)],
            [(526, 20, 94), (612, 17, 98), (702, 80, 88), (756, 180, 70), (784, 276, 54), (812, 356, 46), (830, 440, 42), (838, 500, 48)],
        ], 20000),
        ([  # Loose lock over the brow
            [(536, 116, 176), (560, 104, 196), (590, 118, 200), (612, 160, 186), (620, 206, 166)],
            [(536, 122, 172), (558, 116, 190), (582, 134, 192), (598, 170, 178), (600, 206, 160)],
        ], 900),
    ]
    for n, (guides, count) in enumerate(sides):
        long = n < 2
        lines = tresses(guides, count, 60 + n, 3.6, 0.95, 30, 5 if long else 2, 7, 0.22)
        if long:
            # Big blow-dried waves that turn in at the shoulders.
            t = np.linspace(0, 1, 30)[None]
            q = lines
            y = q[..., 1]
            q[..., 2] += 13 * np.sin(q[..., 0] / 17 + y / 60 + n) * t + 9 * np.sin(y / 31 + q[..., 0] / 40) * t
            q[..., 0] += (9 * np.sin(y / 34 + n * 2) + 4 * np.sin(y / 15 + q[..., 0] / 23)) * t
            q[..., 2] -= 60 * ramp(t, 0.8, 1.0)
            q[..., 0] += (1 - 2 * n) * 16 * ramp(t, 0.82, 1.0)
        color = tones(count, blond, 70 + n, 0.22, pale, 0.3) if long else tones(count, pale, 73, 0.3)
        strands(rig, lines, 0.62, color, 0.48, 0.55, 80 + n, 0.35)
        dark = tresses(guides, count // 5, 90 + n, 6, 0.2, 24, 9 if long else 2, 3, 0.4)
        strands(rig, dark, 0.7, tones(len(dark), amber, 95 + n, 0.3), 0.35, 0.6, 96 + n)
    target = (560, 320, 100)
    rig.lamp((-260, -160, 1500), target, "d2c0ee", 3300, 320)
    rig.lamp((1500, 60, 60), (640, 260, 110), "ffe2ac", 1250, 160)
    rig.lamp((1300, 760, 700), target, "ff9258", 700, 220)
    rig.lamp((-500, 420, 60), target, "ffb070", 500, 200)
    rig.lamp((560, 240, 2300), target, "e4cce4", 1300, 420, gloss=False)


def rory(rig):
    base = [(100, 60, 200, 80, "56505f"), (60, 150, 160, 60, "5a5262"), (300, 40, 140, 60, "7a6c70"), (860, 60, 220, 60, "7c7684"),
            (880, 180, 200, 60, "696070"), (80, 320, 200, 90, "5e4c5e"), (900, 300, 200, 60, "6e6272"), (80, 470, 200, 70, "54384a"),
            (900, 400, 180, 60, "7e6072"), (60, 600, 160, 50, "3e2436"), (930, 500, 140, 40, "a06a5e"), (960, 600, 100, 50, "d08a60")]
    lit = [(60, 60, 200, 70, "86706e"), (260, 70, 160, 70, "b89a90"), (860, 40, 220, 60, "b2a49c"), (900, 130, 220, 60, "a89a9a"),
           (120, 220, 220, 40, "d0a080"), (60, 250, 160, 40, "d8a688"), (900, 240, 200, 60, "b09a90"), (900, 330, 200, 50, "a08c90"),
           (80, 400, 200, 60, "6e4c5a"), (900, 450, 160, 40, "c08a7e"), (950, 520, 120, 40, "e8a070"), (1000, 620, 80, 50, "ffc27a"),
           (80, 560, 160, 60, "5c3240")]
    twilight(rig, base, lit, 57, 2.8, 0.5, 0.17, [
        ([(-20, 262), (120, 226), (300, 190)], 13, "e4b08c", 0.7), ([(-20, 90), (120, 120), (330, 80)], 12, "b89a94", 0.5),
        ([(700, 70), (860, 60), (1040, 20)], 14, "c4b4a8", 0.6), ([(720, 250), (900, 232), (1040, 250)], 12, "b8a498", 0.6),
        ([(840, 520), (940, 480), (1040, 540)], 16, "f0a878", 0.8)], scale=340)
    # Union hulls hang in the haze.
    for cx, cy, w, h, tint, seed in ((206, 326, 84, 20, "4c3c44", 3), (822, 390, 60, 13, "5e4c56", 4), (322, 412, 30, 26, "38262e", 5)):
        rng = np.random.default_rng(seed)
        top, low = [], []
        for t in np.linspace(-1, 1, 25):
            swell = h * np.sqrt(max(1 - abs(t) ** 2.4, 0.03))
            top.append((cx + t * w, cy - swell * rng.uniform(0.35, 1.0) - (h * 0.7 if abs(t) < 0.1 else 0)))
            low.append((cx + t * w, cy + swell * rng.uniform(0.35, 1.0)))
        s = Sheet(top + low[::-1], plane(-640), 0)
        s.color[:] = linear(tint)
        s.color *= (0.55 + 0.9 * s.noise(seed, 7, 3, 2.5))[..., None]
        backdrop(rig, s, "Hull")
    olive, teal, tan = (0.145, 0.135, 0.115), (0.04, 0.066, 0.072), (0.23, 0.205, 0.175)

    def neck(at):
        plate(rig, at([(450, 470), (640, 470), (640, 530), (590, 566), (500, 566), (450, 530)]), 0, (0.2, 0.2, 0.21), 8, 0.6, 0.4, 61,
              0.2, base=ellipsoid(520, 480, 140, 120, 80, -20), smooth=True)
        facets(rig, [(at([(462, 500), (520, 512), (530, 562), (480, 546)]), (0.4, 0.3)),
                     (at([(520, 512), (590, 512), (604, 556), (530, 562)]), (-0.1, 0.45)),
                     (at([(590, 512), (650, 500), (634, 546), (604, 556)]), (-0.5, 0.3))], 58, [(0.3, 0.31, 0.32), (0.36, 0.42, 0.46)], 62)

    body = [(60, 720), (80, 620), (130, 545), (210, 500), (330, 500), (700, 500), (810, 500), (900, 545), (970, 640), (980, 800), (60, 800)]
    flight_collar(rig, -33, 14, olive, teal, tan, (0.12, 0.118, 0.122), 70, neck, body, 0.98)

    def scuffed(s):
        s.coat((0.3, 0.27, 0.22), 0.3, 0.55, ramp(s.noise(31, 7, 4) * 0.6 + s.noise(32, 90, 4) * 0.4, 0.62, 0.72) * 0.3)

    for cx, seed, points in (
        (180, 101, [(24, 640), (36, 606), (62, 560), (100, 520), (150, 490), (190, 472), (204, 556), (160, 580), (124, 612), (100, 670), (20, 690)]),
        (200, 102, [(190, 472), (240, 462), (290, 466), (294, 500), (276, 536), (232, 548), (196, 558)]),
        (820, 103, [(712, 486), (760, 466), (826, 468), (806, 556), (760, 548), (728, 520)]),
        (840, 104, [(826, 470), (880, 492), (940, 530), (984, 580), (1006, 630), (1012, 690), (916, 680), (890, 624), (846, 584), (798, 562)]),
    ):
        plate(rig, points, 0, olive, 16, 0.35, 0.44, seed, 0.3, base=ellipsoid(cx, 640, 240, 190, 130, 40), smooth=True, drop=24,
              edit=scuffed, name="Pauldron")

    skin = [(362, 240), (420, 230), (490, 226), (570, 230), (628, 240), (636, 300), (620, 370), (580, 440), (540, 500), (488, 520),
            (444, 500), (410, 440), (376, 370), (360, 300)]
    beard = []

    def shade(s):
        x, y = s.x, s.y
        mask = 0.8 * bump(x, y, 488, 388, 46, 8) + ramp(y, 424, 462) * bump(x, y, 486, 470, 40, 60) * 1.2 + 0.25 * ramp(y, 420, 450)
        beard.append(np.clip(mask, 0, 1))
        s.color *= 1 - (0.72 * beard[0] * (0.7 + 0.4 * s.noise(50, 4, 2)))[..., None] * np.array((0.8, 0.85, 0.9))
        scar = s.path([(580, 300), (586, 350), (576, 392)], True)
        s.color *= 1 + 0.25 * np.exp(-((scar / 3) ** 2))[..., None]

    s = Face(rig, skin, ellipsoid(494, 340, 146, 200, 118, -20, 2.4), (0.52, 0.27, 0.15), 42, k=7.0,
             eyes=[((466, 292), (396, 284), 8, 7, (2, 0)), ((520, 292), (588, 284), 8, 7)],
             brows=[[(476, 276), (440, 265), (392, 269)], [(510, 272), (548, 262), (600, 268)]],
             nose=((494, 288), (486, 358), (486, 378), (458, 366), (514, 366)),
             mouth=((444, 408), (532, 407), (486, 406), 5, 8), chin=(488, 474), iris=(0.06, 0.035, 0.02),
             cheeks=((412, 340), (578, 340)), brow=(0.03, 0.018, 0.012), brow_width=1.9, frown=0.6, paint=shade, drop=60, reach=14,
             lips=(0.12, 0.4, 0.38), age=0.6).build()
    lines = fur(s, beard[0] * 0.8, 3600, 9, lambda x, y: ((x - 488) / 90, np.where(y < 400, 0.5, 1.0)), 4, 2, 0.4)
    strands(rig, lines, 0.5, tones(len(lines), (0.05, 0.026, 0.014), 5, 0.4), 0.5, 0.8)
    patch = [(486, 258), (602, 258), (601, 298), (586, 328), (562, 342), (534, 336), (508, 310), (490, 284)]
    plate(rig, patch, 0, (0.045, 0.05, 0.054), 8, 0.2, 0.42, 110, 0.05, base=plane(128), drop=10,
          name="Eye patch", edit=lambda s: s.coat((0.12, 0.13, 0.135), 0.2, 0.4, (s.y - 296) / 3))
    plate(rig, [(350, 224), (650, 224), (650, 380), (350, 380)], -60, (0.05, 0.06, 0.075), 5, 0.2, 0.6, 77, None)

    # Battered crown, brow band, cheek guards and the rear shell.
    def seam(s):
        s.groove([(676, 170), (690, 260), (672, 360)], 5, 6)
        panel(s, [(676, 170), (704, 190), (708, 260), (690, 330), (676, 300)], -6, (0.05, 0.05, 0.05))

    rear = [(660, 60), (690, 110), (712, 180), (722, 250), (716, 320), (700, 380), (694, 440), (660, 470), (600, 470), (600, 100)]
    plate(rig, rear, 0, olive, 18, 0.35, 0.45, 120, 0.3, base=ellipsoid(520, 280, 214, 260, 130, -60), smooth=True, drop=30,
          name="Rear shell", edit=seam)
    plate(rig, [(330, 180), (306, 200), (295, 250), (298, 310), (318, 350), (380, 360), (380, 180)], 0, olive, 14, 0.35, 0.45, 121, 0.3,
          base=ellipsoid(500, 290, 214, 260, 130, -40), smooth=True, drop=24, name="Ear shell")
    crown = [(338, 240), (322, 190), (326, 130), (346, 76), (390, 36), (450, 16), (540, 11), (610, 24), (660, 58), (686, 110),
             (696, 180), (664, 246), (500, 262)]

    def cap(s):
        s.coat((0.21, 0.23, 0.21), 0.4, 0.5, ramp(s.noise(33, 9, 4) * 0.6 + s.noise(34, 70, 4) * 0.4, 0.55, 0.61) * 0.7 * ramp(230 - s.y, 0, 60))
        for line in ([(352, 100), (350, 240)], [(652, 90), (654, 250)], [(612, 60), (616, 230)], [(346, 80), (440, 60), (460, 20)]):
            s.groove(line, 4, 5)
        panel(s, [(356, 206), (410, 204), (410, 214), (356, 216)], 3, (0.35, 0.36, 0.36), 2, 0.7, 0.3)

    plate(rig, crown, 0, teal, 18, 0.4, 0.42, 122, 0.55, base=ellipsoid(508, 210, 200, 210, 188, -10), smooth=True, drop=30, edit=cap,
          name="Crown", bare=(0.3, 0.3, 0.27))
    band = [(336, 214), (420, 212), (500, 224), (590, 222), (664, 208), (668, 236), (644, 262), (570, 262), (490, 262), (420, 258),
            (350, 252), (334, 240)]
    plate(rig, band, 0, (0.13, 0.145, 0.15), 8, 0.6, 0.3, 123, 0.35, base=ellipsoid(500, 220, 196, 150, 205, 0, 2.6), drop=14,
          name="Brow band")
    hood = [(406, 206), (410, 160), (430, 122), (470, 104), (540, 102), (590, 118), (612, 150), (608, 204), (590, 218), (520, 222), (440, 216)]

    def visor(s):
        scuffed(s)
        slot = s.path([(424, 190), (500, 196), (598, 188)], True)
        s.h -= 7 * np.exp(-((slot / 5) ** 2))
        s.color *= (1 - 0.6 * np.exp(-((slot / 4) ** 2)))[..., None]
        s.coat((0.8, 0.78, 0.72), 0.5, 0.3, s.shape([(424, 184), (440, 192), (424, 200)]))

    plate(rig, hood, 0, (0.17, 0.155, 0.13), 14, 0.35, 0.42, 124, 0.35, base=ellipsoid(508, 170, 128, 90, 44, 186), smooth=True,
          drop=20, edit=visor, name="Hood")

    def rungs(s):
        for y in (44, 60, 76):
            panel(s, [(472, y), (494, y), (494, y + 11), (472, y + 11)], -8, (0.015, 0.016, 0.018), 2)
        s.groove([(502, 32), (500, 92)], 3, 4)
        s.groove([(548, 32), (544, 92)], 4, 5)

    plate(rig, [(462, 32), (566, 28), (572, 60), (552, 116), (546, 94), (468, 94), (452, 114), (456, 70)], 206, (0.16, 0.145, 0.125), 5,
          0.4, 0.42, 125, 0.45, name="Ridge", edit=rungs)
    plate(rig, [(580, 40), (622, 60), (626, 92), (586, 84)], 186, (0.17, 0.12, 0.09), 4, 0.3, 0.5, 126, 0.4)
    left = [(304, 322), (330, 330), (380, 352), (424, 366), (438, 378), (442, 400), (440, 534), (400, 526), (366, 500), (342, 462),
            (328, 400), (308, 360)]
    right = [(694, 318), (660, 334), (610, 352), (556, 362), (540, 376), (536, 400), (537, 532), (590, 524), (640, 498), (672, 462),
             (684, 400), (700, 360)]
    for n, points in enumerate((left, right)):
        def lip(s, edge=points[:6]):
            d = s.path(edge, True)
            s.h += 10 * np.exp(-(((d - 8) / 8) ** 2))
            scuffed(s)

        plate(rig, points, 0, (0.14, 0.13, 0.115), 13, 0.38, 0.42, 128 + n, 0.3, base=ellipsoid(498, 400, 220, 210, 190, -30, 2.4),
              smooth=True, drop=26, edit=lip, name="Cheek guard")
    target = (500, 340, 100)
    rig.lamp((-160, -160, 1300), target, "ffe6cc", 1700, 160)
    rig.lamp((60, 560, 1500), (480, 370, 100), "ffd2a0", 42, 70, spread=13)
    rig.lamp((1420, 420, 40), target, "ff9a5c", 1000, 160)
    rig.lamp((-460, 500, 200), target, "c8a8b8", 500, 240)
    rig.lamp((640, 100, 2200), target, "d8d4dc", 300, 500, gloss=False)


def tunic(rig, points, base, color, seed, seams, tint=None, rough=0.62, folds=7, edit=None):
    """Fitted uniform cloth with piped seams and an optional repaint."""
    def finish(s):
        if tint:
            tint(s)
        if edit:
            edit(s)

    return cloth(rig, points, base, color, seed, folds, rough, 0.04, 28, seams=seams, edit=finish, weave=0.16, name="Tunic")


def crop(rig, cap, guides, hair, light, seed, z, count=5200, width=0.7, scatter=2.4, short=0.45, lift=5, sheen=0.35):
    """Short hair: a dark scalp under brushed strands."""
    s = Sheet(cap, dome_of(cap, z), 12, 16, True)
    s.coat(np.asarray(hair) * 0.55, 0, 0.95)
    rig.add(s, "Scalp", 24, head=False)
    lines = tresses(guides, count, seed, scatter, 1.0, 12, 0, lift, short)
    strands(rig, lines, width, tones(count, hair, seed + 1, 0.42, light, 0.14), sheen, 0.7, seed + 2)


def dome_of(points, depth, low=0, power=2.4):
    """An ellipsoid that fits the bounds of an outline."""
    p = np.asarray(points, float)
    lo, hi = p.min(0), p.max(0)
    return ellipsoid(*(lo + hi) / 2, *(hi - lo) * 0.54, depth, low, power)


def atkn(rig):
    wall = canvas(-430)
    wall.coat((0.028, 0.027, 0.025), 0.35, 0.6)
    s = wall
    slope = -0.17
    for y, up in ((45, 8), (232, 10), (424, 10), (606, 10)):
        d = s.y - (y + slope * s.x)
        s.h += up * np.exp(-((d / 5) ** 2))
        s.coat((0.2, 0.2, 0.2), 0.6, 0.4, np.exp(-((d / 3) ** 2)))
    for x in range(160, 460, 62):
        s.groove([(x, -20), (x + 44, 170)], 9, 26)
    slots = ([(88, 300), (100, 294), (380, 236), (402, 240), (398, 280), (150, 340), (112, 336)], [(640, 184), (700, 168), (710, 178), (706, 222), (640, 240)],
             [(560, 60), (690, 20), (700, 90), (620, 120)])
    for shape in slots:
        s.coat((0.004, 0.004, 0.005), 0.2, 0.6, s.lift(shape, -34, 6) / 2)
    for shape, n in (([(12, 462), (92, 444), (132, 580), (30, 604)], 8), ([(156, 436), (262, 416), (292, 548), (190, 570)], 8),
                     ([(340, 404), (440, 384), (446, 430), (356, 446)], 4), ([(786, 330), (884, 314), (900, 398), (800, 404)], 6)):
        d = s.lift(shape, -26, 4)
        p = np.asarray(shape)
        wave = np.abs((((s.y - slope * s.x) - (p[0, 1] - slope * p[0, 0])) / ((p[2, 1] - p[0, 1]) / n)) % 1 - 0.5) * 2
        slat = ramp(-wave, -0.8, -0.4) * ramp(d, 3, 6)
        s.h += 18 * slat
        s.coat((0.006, 0.006, 0.007), 0.2, 0.6, ramp(d, 0, 2) * (1 - slat))
    for a, b in (((264, 238), (392, 212)), ((298, 350), (410, 328))):
        d = s.shape(stripe(a, b, 22))
        band = np.sin((s.x + 0.9 * s.y) / 9.2) > 0
        s.coat((0.36, 0.33, 0.03), 0.1, 0.5, d / 1.4 * band)
        s.coat((0.012, 0.012, 0.012), 0.1, 0.5, d / 1.4 * ~band)
    for x, y in ((316, 460), (134, 490), (150, 512)):
        s.coat((0.09, 0.022, 0.012), 0.1, 0.7, bump(s.x, s.y, x, y, 9, 12) * 0.7)
    s.age(5, wear=0.42, grime=0.7, scratches=60, bare=(0.24, 0.23, 0.22))
    rig.add(s, "Bay wall", 0, head=False)

    # Equipment case with its pipe guard, top left.
    plate(rig, [(-30, 60), (150, 34), (62, 196), (-30, 190)], -330, (0.17, 0.18, 0.18), 4, 0.4, 0.5, 11, 0.4)
    plate(rig, [(150, 34), (178, 92), (106, 242), (62, 196)], -340, (0.05, 0.05, 0.052), 4, 0.4, 0.5, 12, 0.5)
    plate(rig, [(-30, 190), (62, 196), (106, 242), (60, 236), (40, 290), (-30, 286)], -345, (0.02, 0.02, 0.022), 6, 0.3, 0.5, 13, 0.3)
    guard = rig.finish((0.22, 0.23, 0.23), 0.7, 0.35)
    for path in ([(-20, 34, -290), (36, 30, -286), (66, 58, -284), (58, 100, -286), (20, 130, -288), (-20, 128, -290)],
                 [(-20, 100, -300), (30, 92, -298), (60, 60, -290)], [(20, 130, -290), (34, 160, -300), (28, 192, -310)]):
        rig.tube(path, 6, guard, head=False)
    # Ribbed hoses fall down the right side.
    black = rig.finish((0.03, 0.03, 0.032), 0.35, 0.3)
    for path, r in (([(700, -30, -300), (722, 90, -290), (762, 190, -280), (812, 250, -280), (880, 262, -285), (930, 330, -290), (980, 470, -290), (1010, 560, -290)], 12),
                    ([(748, -30, -280), (778, 100, -265), (830, 190, -255), (890, 250, -255), (950, 340, -260), (1010, 460, -262), (1050, 520, -262)], 13),
                    ([(786, -30, -300), (820, 110, -290), (870, 210, -285), (926, 300, -285), (990, 400, -290), (1050, 480, -290)], 12)):
        rig.tube(path, r, black, 64, 0.32, head=False, sides=20)
    rig.tube([(894, 238, -250), (886, 200, -240), (902, 182, -236), (920, 206, -238), (918, 240, -246)], 5, rig.finish((0.4, 0.4, 0.4), 0.9, 0.3), head=False)
    plate(rig, [(866, -30), (1054, -30), (1054, 210), (990, 170), (930, 90), (890, 40)], -330, (0.03, 0.03, 0.032), 6, 0.4, 0.5, 14, 0.4)
    for x, y in ((934, 18), (976, 76), (1016, 140)):
        plate(rig, stripe((x - 30, y + 20), (x + 34, y - 8), 34), -300, (0.05, 0.05, 0.052), 5, 0.5, 0.4, 15, 0.5)
        lamp = Sheet(stripe((x - 20, y + 10), (x + 22, y - 9), 17), plane(-280), 6)
        lamp.coat((1.0, 0.33, 0.1), 0, 0.3, glow=1)
        rig.add(lamp, "Lamp", 10, head=False, glow=1.6)

    # Dress jacket seen from below: cool on the open side, grey green towards the key.
    body = [(150, 760), (182, 636), (214, 572), (262, 516), (330, 470), (400, 434), (440, 412), (560, 380), (668, 346), (760, 372), (840, 394), (930, 424),
            (992, 476), (1040, 540), (1060, 760)]

    def cool(s):
        side = ramp(s.x + 0.16 * (s.y - 440), 492, 470 + 40)
        blue = np.array((0.085, 0.12, 0.23))
        s.color += (blue * (0.8 + 0.3 * s.noise(3, 90, 4))[..., None] - s.color) * (1 - side)[..., None]
        zip_line = s.path([(484, 440), (474, 480), (456, 550), (440, 660)], True)
        s.h -= 9 * np.exp(-((zip_line / 4) ** 2))
        s.coat((0.008, 0.009, 0.012), 0.2, 0.5, np.exp(-((zip_line / 2.6) ** 2)))
        for cx, cy, sx, sy, turn, up in ((900, 470, 70, 50, 0.4, 26), (640, 560, 130, 80, 0, 14), (330, 580, 90, 70, 0, 10), (820, 600, 14, 60, -0.3, -14), (240, 620, 12, 50, 0.3, -12)):
            s.h += up * bump(s.x, s.y, cx, cy, sx, sy, turn)

    seams = [([(326, 474), (346, 520), (386, 546), (470, 522), (590, 508), (690, 450), (790, 412), (850, 398)], 4, 4),
             ([(836, 396), (806, 446), (830, 508), (900, 544), (1040, 552)], 5, 6), ([(824, 402), (794, 452), (816, 516), (836, 600), (880, 700)], 4, 5),
             ([(278, 506), (246, 570), (238, 680)], 4, 6)]
    for offset in (0, 12, 24):
        plate(rig, stripe((704, 489+offset), (774, 460+offset), 6), 112, STEEL, 2, .6, .31, 28)
    tunic(rig, body, ellipsoid(600, 820, 520, 470, 200, -170), (0.125, 0.165, 0.18), 21, seams, cool)
    # Service ribbons, pinned at the slant of the chest.
    ribbons = [((616, 556), (718, 522), 14), ((616, 578), (656, 566), 26), ((664, 574), (720, 540), 26), ((668, 606), (740, 570), 16), ((630, 592), (630, 660), 24)]
    for n, (a, b, w) in enumerate(ribbons):
        def stripes(s, n=n):
            band = np.sin(s.x / 4.6 + n) > 0.1
            s.coat((0.5, 0.24, 0.12), 0.3, 0.4, band * 1.0)
            s.coat((0.7, 0.6, 0.5), 0.3, 0.4, (np.sin(s.x / 9 + 2 * n) > 0.75) * 1.0)
        plate(rig, stripe(a, b, w), 0, (0.12, 0.08, 0.07), 3, 0.3, 0.4, 30 + n, None, base=ellipsoid(600, 820, 520, 470, 246, -170), edit=stripes)

    tone = (0.47, 0.235, 0.115)
    s = Sheet([(430, 330), (436, 372), (462, 420), (484, 446), (520, 420), (600, 370), (652, 310), (650, 200), (560, 240)], ellipsoid(560, 300, 130, 190, 96, -40, 2.3), 14, 18, True)
    flesh(s, 23, tone, 0)
    for line, up in (([(610, 262), (560, 330), (486, 400)], 9), ([(500, 368), (480, 420)], 5)):
        s.h += up * np.exp(-((s.path(line, True) / 9) ** 2))
    rig.add(s, "Neck", 30, head=False, skin=0.08)
    collar = np.array((0.12, 0.16, 0.18))
    cloth(rig, [(442, 368), (456, 362), (470, 388), (484, 420), (480, 462), (452, 436), (436, 420)], plane(64, 0.3), (0.1, 0.14, 0.25), 24, 2, bevel=7, drop=12)
    cloth(rig, [(480, 462), (486, 414), (520, 396), (580, 356), (630, 312), (656, 290), (674, 350), (640, 376), (580, 408), (520, 440)], plane(104, 0.1, -0.1, 560, 380), collar, 25, 3, bevel=9, drop=16,
          smooth=False)
    for a, b in (((520, 390), (526, 424)), ((538, 380), (545, 412)), ((456, 398), (462, 428))):
        plate(rig, stripe(a, b, 7), 112 if a[0] > 500 else 76, (0.6, 0.62, 0.65), 2.5, 0.7, 0.3, 27, 0.1)

    ear(rig, [(606, 172), (620, 150), (640, 142), (655, 156), (656, 190), (644, 222), (622, 240), (606, 232), (602, 200)], 66, tone, 41, -1)
    skin = [(420, 88), (470, 58), (530, 40), (590, 44), (620, 90), (632, 150), (636, 210), (624, 262), (590, 306), (548, 340), (506, 362), (464, 370), (428, 356),
            (411, 326), (408, 284), (396, 232), (389, 194), (385, 160), (393, 130), (406, 108)]

    def bones(s):
        x, y = s.x, s.y
        s.h -= 0.42 * 30 * np.logaddexp(0, (x - 552) / 30)  # The side of the head turns away.
        s.h += 12 * bump(x, y, 520, 196, 26, 18, -0.2) + 10 * bump(x, y, 580, 280, 34, 30, -0.6) - 11 * bump(x, y, 556, 235, 26, 34, -0.3)
        s.h += 8 * bump(x, y, 440, 100, 60, 26) - 7 * bump(x, y, 560, 130, 20, 40)
        for line in ([(424, 114), (470, 100), (530, 84)], [(420, 128), (470, 116), (520, 104)]):
            s.h -= 2.4 * np.exp(-((s.path(line, True) / 3) ** 2))
        for line in ([(470, 224), (506, 262), (502, 300)], [(516, 176), (536, 184), (550, 178)]):
            s.h -= 3 * np.exp(-((s.path(line, True) / 4) ** 2))
        s.h -= 7 * np.exp(-((s.path([(444, 352), (490, 344), (550, 316), (590, 270)], True) / 9) ** 2))

    def weathered(s):
        for yy in (170, 179, 190):
            crease = s.path([(496, 170), (520, yy), (544, yy+2)], True)
            s.h -= 3 * np.exp(-(crease/3)**2)
            s.color *= (1 - .27*np.exp(-(crease/3)**2))[..., None]
        s.color *= 1 - 0.3 * ramp(s.x, 520, 640)[..., None] * np.array((0.7, 0.85, 1.0))

    Face(rig, skin, ellipsoid(506, 200, 132, 190, 118, 10, 2.5), tone, 44, k=6.0,
         eyes=[((428, 172), (397, 180), 5.5, 6, (-3, 0)), ((464, 164), (518, 152), 7, 7, (-4, 0))],
         brows=[[(432, 152), (412, 148), (389, 154)], [(454, 150), (484, 128), (512, 122), (536, 138)]],
         nose=((444, 160), (434, 214), (438, 236), (416, 226), (458, 224)),
         mouth=((424, 272), (482, 268), (442, 264), 5, 8), chin=(446, 334), iris=(0.1, 0.13, 0.14), cheeks=((500, 206),),
         brow=(0.055, 0.024, 0.014), brow_width=2.0, frown=0.9, far=0.62, near=1.25, reach=15, bevel=26, drop=40, lash=0.35, sculpt=bones,
         paint=weathered, lips=(0.12, 0.34, 0.34), age=1.0, blush=0.2, brow_count=300).build()
    cap = [(404, 92), (412, 62), (444, 36), (500, 23), (560, 21), (604, 34), (636, 66), (652, 110), (650, 150), (628, 146), (612, 156), (604, 186), (590, 178), (586, 140), (566, 98),
           (578, 48), (530, 44), (470, 62), (424, 92)]
    guides = [[(584, 178, 74), (596, 140, 82), (612, 100, 78), (634, 80, 44)], [(588, 150, 88), (596, 110, 96), (616, 76, 82), (640, 90, 40)], [(570, 100, 104), (586, 66, 104), (606, 48, 76), (630, 66, 36)],
              [(574, 52, 112), (580, 38, 98), (592, 30, 66), (606, 36, 30)], [(532, 46, 116), (540, 34, 106), (556, 24, 72), (580, 26, 34)], [(478, 62, 104), (490, 44, 102), (512, 28, 72), (536, 23, 34)],
              [(430, 90, 80), (438, 66, 88), (456, 42, 68), (490, 26, 32)], [(408, 98, 60), (412, 78, 62), (428, 52, 46), (456, 34, 24)]]
    crop(rig, cap, guides, (0.1, 0.036, 0.022), (0.2, 0.085, 0.05), 45, 84, 6400, 0.55, sheen=0.55)
    side = [[(600, 186, 72), (606, 168, 78), (614, 150, 76)], [(632, 140, 70), (640, 124, 66), (650, 104, 40)], [(648, 156, 50), (652, 134, 48), (653, 110, 30)]]
    lines = tresses(side, 3000, 48, 2.6, 0.6, 8, 0, 3, 0.4)
    strands(rig, lines, 0.6, tones(3000, (0.1, 0.036, 0.022), 49, 0.4), 0.55)
    target = (520, 260, 80)
    rig.lamp((-260, -420, 1300), target, "ffbe78", 1000, 160)
    rig.lamp((1300, -300, 200), (620, 300, 60), "f0e4d8", 170, 160, spread=60)
    rig.lamp((1300, 700, 900), target, "c8d8e8", 150, 300)
    rig.lamp((-420, 640, 300), (260, 560, 40), "5c7cff", 500, 240)
    rig.lamp((500, 100, 2200), target, "d8d8dc", 160, 500, gloss=False)
    rig.lamp((300, -600, 300), (300, 260, -430), "d8d8d8", 260, 300)


def cass(rig):
    s = canvas(-640)
    x, y = s.x, s.y
    s.color[:] = blend(x, y, [(300, 200, 160, 140, "2c3c4a"), (620, 260, 160, 140, "24303e"), (260, 420, 130, 90, "303e4a"), (900, 260, 140, 100, "1e2838"), (700, 60, 120, 60, "202a38"),
                              (420, 40, 160, 50, "28323e"), (60, 420, 60, 160, "060912"), (980, 480, 90, 120, "243040")])
    s.color *= (0.9 + 0.2 * s.noise(4, 50, 5))[..., None]
    shade = ramp(np.hypot((x + 330) / 1.0, (y - 200) / 1.25), 355, 420)
    s.color *= (0.1 + 0.9 * np.where(y < 640, shade, 1))[..., None]
    for cx in (50, 180, 350):
        s.color += (0.05 * bump(x, y, cx, 170, 14, 34))[..., None] * linear("7fb0c8")
    s.color += (0.16 * bump(x, y, 760, 100, 120, 80))[..., None] * linear("4a78a8")
    backdrop(rig, s)
    steel, blue = (0.36, 0.42, 0.45), (0.07, 0.14, 0.22)
    # Hanging terminal and tray.
    plate(rig, [(-30, -30), (300, -30), (300, 30), (232, 152), (140, 96), (-30, 96)], -470, (0.13, 0.15, 0.17), 8, 0.3, 0.5, 6, 0.2)
    plate(rig, [(252, 4), (300, 28), (298, 44), (232, 152), (200, 128)], -440, blue, 7, 0.4, 0.4, 7, 0.25, edit=lambda s: [s.coat((0.5, 0.65, 0.8), 0.4, 0.3, s.shape(stripe((262 - i * 4, 46 + i * 12), (278 - i * 4, 54 + i * 12), 6)) / 1.5) for i in range(2)])

    def tube(s):
        d = s.lift([(66, -30), (178, -30), (178, 68), (80, 76)], -14, 5)
        s.coat((0.01, 0.018, 0.026), 0.1, 0.18, d / 2)
        s.coat((0.05, 0.11, 0.15), 0.1, 0.2, bump(s.x, s.y, 130, 30, 40, 20) * 0.7)

    plate(rig, [(52, -30), (190, -30), (194, 74), (178, 84), (76, 92)], -430, (0.12, 0.22, 0.3), 7, 0.3, 0.4, 8, 0.2, edit=tube)
    plate(rig, [(48, 98), (130, 86), (150, 104), (60, 112)], -432, blue, 5, 0.4, 0.4, 9, 0.2)
    path = [(88 + 88 * cos(a), 138 + 21 * sin(a), -400 + 30 * sin(a)) for a in np.linspace(0, tau, 40)]
    rig.tube(path, 5, rig.finish((0.5, 0.52, 0.52), 0.8, 0.25), head=False)
    # Light box.
    frame = [(742, 28), (770, 18), (1054, -4), (1054, 132), (786, 142), (764, 120), (744, 122)]
    plate(rig, frame, -480, (0.03, 0.05, 0.08), 7, 0.5, 0.4, 10, 0.3)
    s = Sheet([(786, 30), (1054, 10), (1054, 114), (796, 128)], plane(-466), 3)
    s.coat(linear("56a8e0"), 0, 0.5, glow=1)
    s.color *= (0.72 + 0.5 * ramp(s.y - 0.1 * s.x, 40, -60) + 0.14 * s.noise(6, 90, 3))[..., None]
    rig.add(s, "Light box", 5, head=False, glow=1.0)
    for yy in (40, 70, 100):
        rig.tube([(740, yy, -470), (752, yy - 8, -462), (766, yy - 3, -470)], 3, rig.finish((0.3, 0.36, 0.42), 0.8, 0.3), head=False)
    # Bench centrifuge, rack of tubes and shelf.
    plate(rig, [(206, 420), (214, 406), (330, 400), (380, 402), (380, 600), (204, 600)], -420, (0.28, 0.36, 0.38), 8, 0.2, 0.5, 12, 0.1,
          edit=lambda s: (s.groove([(200, 466), (380, 464)], 3, 5), s.groove([(200, 478), (380, 476)], 1.6, 2)))
    plate(rig, [(78, 562), (320, 560), (320, 592), (78, 594)], -352, (0.1, 0.085, 0.08), 6, 0.2, 0.6, 13, 0.3)
    plate(rig, [(60, 616), (320, 616), (320, 760), (60, 760)], -350, (0.06, 0.07, 0.07), 6, 0.2, 0.6, 14, 0.3)
    glass = rig.finish((0.17, 0.23, 0.32), 0.3, 0.1, 1.0)
    for n, cx in enumerate(range(128, 308, 21)):
        top = 476 if n in (0,) else 494 + 5 * (n % 3)
        rig.tube([(cx, top, -372), (cx, 540, -372), (cx, 618, -372)], 7.5, glass, head=False, sides=20)
        rig.tube([(cx - 3, top + 4, -363), (cx - 3, 612, -363)], 1.4, rig.finish((0.8, 0.88, 0.95), 0, 0.2), head=False, sides=8)
    # Tall instrument with its viewing slot, then the drum and flasks.
    plate(rig, [(848, 262), (908, 258), (936, 350), (930, 760), (840, 760)], -470, (0.012, 0.016, 0.026), 8, 0.3, 0.5, 15, 0.2)

    def slot(s):
        d = s.lift([(752, 300), (812, 290), (806, 384), (742, 392)], -16, 4)
        s.coat((0.02, 0.03, 0.04), 0.2, 0.5, d / 2)
        s.coat((0.22, 0.3, 0.33), 0.2, 0.5, s.shape([(794, 300), (810, 294), (804, 370), (776, 374)]) / 2)
        s.groove([(832, 270), (822, 700)], 3, 5)
        s.coat((0.35, 0.16, 0.08), 0.3, 0.5, s.shape([(800, 572), (840, 572), (840, 588), (800, 588)]) / 2)

    plate(rig, [(740, 284), (760, 270), (850, 262), (858, 300), (842, 640), (842, 760), (720, 760), (730, 400)], -440, steel, 7, 0.5, 0.35, 16, 0.12, edit=slot)
    plate(rig, [(914, 372), (930, 350), (1054, 344), (1054, 760), (926, 760)], -430, (0.045, 0.065, 0.085), 14, 0.3, 0.5, 17, 0.2, smooth=False,
          edit=lambda s: s.coat((0.03, 0.028, 0.03), 0.2, 0.6, s.shape([(910, 344), (1054, 340), (1054, 372), (914, 380)]) / 2))
    amber = rig.finish((0.7, 0.2, 0.05), 0, 0.2, 1.0)
    pale = rig.finish((0.36, 0.42, 0.52), 0.05, 0.12, 1.0)
    for cx, top, cy, r in ((900, 478, 606, 37), (964, 496, 620, 40), (856, 628, 668, 30)):
        rig.tube([(cx, top, -330), (cx, cy - r * 1.2, -330), (cx, cy - r * 0.7, -330), (cx, cy, -330), (cx, cy + r, -330)], [10, 9.5, r * 0.62, r, r * 0.8], pale, head=False, sides=40)
        rig.tube([(cx, top - 3, -326), (cx, top + 4, -326)], 13, pale, head=False)
        rig.tube([(cx, cy + r * 0.25, -308), (cx, cy + r, -308)], [r * 0.8, r * 0.9], amber, head=False, sides=40)

    # Laboratory coat, lit from the left with the far shoulder lost in shade.
    body = [(296, 760), (302, 560), (300, 440), (330, 410), (400, 378), (468, 348), (530, 352), (596, 340), (660, 358), (740, 388), (786, 420), (800, 470), (806, 600), (812, 760)]

    def halves(s):
        lap = s.path([(520, 366), (518, 440), (515, 540), (516, 700)], True)
        s.h -= 5 * np.exp(-((lap / 3) ** 2)) + 5 * ramp(s.x, 512, 522) * (s.y > 380)
        s.color *= (1 - 0.5 * np.exp(-((lap / 2) ** 2)))[..., None]
        s.color *= (1 - 0.3 * ramp(s.x, 512, 524))[..., None]
        far = s.shape([(536, 372), (596, 330), (830, 330), (830, 760), (724, 760), (712, 520), (664, 470)])
        s.color *= (1 - 0.975 * ramp(far, -4, 5))[..., None]
        for line, wide in (([(346, 430), (352, 520), (370, 700)], 9), ([(716, 512), (712, 580), (706, 700)], 8)):
            d = s.path(line, True)
            s.h -= 15 * np.exp(-((d / wide) ** 2))
            s.color *= (1 - 0.35 * np.exp(-((d / wide) ** 2)))[..., None]
        s.h += 16 * bump(s.x, s.y, 440, 520, 60, 90) + 14 * bump(s.x, s.y, 600, 530, 60, 80)

    tunic(rig, body, ellipsoid(540, 740, 300, 420, 190, -90, 2.5), (0.42, 0.45, 0.42), 21, [], halves, 0.6, 5)
    tone = (0.4, 0.17, 0.08)
    s = Sheet([(480, 300), (482, 340), (520, 366), (580, 352), (592, 300)], ellipsoid(534, 320, 66, 80, 70, -10), 8, 8, True)
    flesh(s, 23, tone, 0)
    s.color *= 0.6
    rig.add(s, "Neck", 20, head=False)
    cloth(rig, [(466, 342), (476, 338), (496, 352), (524, 364), (522, 400), (496, 386), (470, 374)], plane(104, 0.3), (0.5, 0.52, 0.5), 24, 1, bevel=5, drop=8)
    cloth(rig, [(524, 372), (560, 350), (592, 316), (602, 322), (600, 356), (572, 386), (536, 402)], plane(100, -0.3), (0.05, 0.055, 0.06), 25, 1, bevel=5, drop=8)
    ear(rig, [(604, 206), (614, 200), (623, 208), (622, 232), (612, 254), (604, 250)], 40, tone, 41, -1)
    skin = [(432, 120), (480, 104), (540, 100), (596, 106), (606, 150), (608, 204), (603, 252), (590, 298), (562, 334), (524, 350), (492, 334), (464, 300), (446, 256), (436, 200)]
    Face(rig, skin, ellipsoid(524, 210, 92, 146, 110, 10, 2.4), tone, 44, k=5.0,
         eyes=[((502, 197), (458, 193), 5.5, 5.5), ((548, 194), (590, 190), 5.5, 5.5)],
         brows=[[(506, 178), (480, 168), (452, 176)], [(544, 176), (570, 166), (598, 172)]],
         nose=((526, 188), (524, 246), (526, 264), (507, 254), (544, 254)),
         mouth=((498, 292), (560, 290), (530, 288), 5, 7), chin=(526, 330), iris=(0.1, 0.12, 0.12), cheeks=((472, 246), (584, 244)),
         brow=(0.1, 0.03, 0.014), brow_width=1.4, frown=0.3, reach=14, bevel=22, drop=34, lash=0.5, lips=(0.08, 0.5, 0.45), folds=0.6, brow_count=260).build()
    # Round spectacles.
    for cx, cy, r in ((479, 197, 29), (570, 192, 27)):
        ring = [(cx + r * cos(a), cy + r * 1.0 * sin(a), 132) for a in np.linspace(0, tau, 40)]
        rig.tube(ring, 3.4, rig.finish((0.035, 0.026, 0.024), 0.7, 0.3), head=False, sides=16)
        lens = Sheet([(cx + r * cos(a), cy + r * sin(a)) for a in np.linspace(0, tau, 41)[:-1]], plane(131), 0)
        lens.coat((0.42, 0.55, 0.62), 0, 0.05)
        obj = rig.add(lens, "Lens", 1, head=False, gloss=.12)
        shader = obj.data.materials[0].node_tree.nodes["Principled BSDF"]
        shader.inputs["Alpha"].default_value = 0.045
    shine = canvas(136)
    light = np.zeros(shine.color.shape)
    for cx, cy, a, b, k in ((486, 204, 9, 10, 0.75), (470, 190, 6, 4, 0.3), (580, 201, 8, 10, 0.75), (562, 186, 6, 4, 0.3)):
        light += .18 * k * bump(shine.x, shine.y, cx, cy, a, b, 0.4)[..., None] * linear("cfe6f0")
    veil(rig, shine, light, np.zeros(shine.x.shape), 136, "Glint")
    dark = rig.finish((0.035, 0.026, 0.024), 0.7, 0.3)
    rig.tube([(507, 192, 134), (524, 184, 142), (543, 188, 134)], 3.2, dark, head=False)
    rig.tube([(451, 192, 128), (440, 188, 90)], 3, dark, head=False)
    rig.tube([(597, 188, 126), (608, 186, 80)], 3, dark, head=False)
    cap = [(436, 200), (420, 180), (406, 140), (410, 90), (434, 56), (480, 36), (540, 34), (590, 44), (616, 80), (624, 140), (618, 206), (606, 190), (602, 130), (590, 104), (540, 98), (480, 106), (442, 118)]
    guides = [[(436, 204, 60), (424, 176, 66), (412, 138, 60), (412, 98, 40)], [(440, 150, 90), (424, 116, 98), (418, 82, 80), (432, 56, 44)], [(450, 116, 112), (438, 84, 120), (446, 54, 90), (478, 36, 46)],
              [(484, 108, 122), (474, 76, 130), (480, 48, 98), (512, 34, 46)], [(518, 102, 124), (520, 72, 134), (528, 46, 98), (546, 34, 46)], [(524, 102, 124), (540, 72, 134), (554, 48, 98), (572, 38, 46)],
              [(566, 100, 116), (584, 78, 122), (596, 56, 90), (606, 60, 40)], [(596, 108, 100), (610, 96, 98), (618, 88, 66), (622, 110, 34)], [(604, 170, 66), (614, 150, 70), (620, 130, 56), (624, 136, 28)]]
    crop(rig, cap, guides, (0.12, 0.018, 0.006), (0.34, 0.1, 0.03), 45, 96, 7200, 0.55, 3.4, 0.5, sheen=0.6)
    target = (520, 330, 80)
    rig.lamp((-420, 60, 1000), target, "fff0d8", 2000, 220)
    rig.lamp((1300, 40, 500), target, "8cc8ff", 500, 200)
    rig.lamp((520, 260, 2200), target, "c8d4dc", 170, 500, gloss=False)
    rig.lamp((300, -500, 200), (300, 300, -450), "a8d0f0", 600, 300)
    rig.lamp((1000, 640, -200), (930, 600, -330), "ffa060", 40, 60)


def malk(rig):
    base = [(80, 60, 160, 70, "1c3450"), (300, 60, 160, 70, "304c68"), (520, 40, 140, 60, "4a6880"), (900, 120, 180, 130, "10141a"), (120, 180, 160, 70, "283c54"), (330, 220, 120, 60, "3e4a58"),
            (700, 160, 90, 80, "3c5468"), (900, 330, 160, 50, "2a3038"), (120, 300, 180, 50, "6c7884"), (200, 400, 220, 50, "d8a878"), (60, 480, 160, 40, "64506a"), (720, 380, 90, 30, "c8906c"),
            (960, 250, 100, 40, "34506c"), (900, 600, 200, 60, "0c0c0c")]
    lit = [(80, 40, 160, 70, "4a6c90"), (330, 60, 160, 80, "7c98b0"), (620, 60, 120, 70, "80a0b8"), (60, 160, 120, 40, "9cacb8"), (330, 240, 90, 40, "e8c8b0"), (920, 100, 160, 100, "1e262e"),
           (140, 280, 200, 50, "a8c0d0"), (220, 340, 200, 40, "f0d0a8"), (260, 420, 220, 40, "ffe8bc"), (60, 420, 140, 40, "e8b088"), (770, 270, 60, 40, "f0d8bc"), (720, 390, 90, 24, "ffdca0"),
           (980, 240, 90, 40, "6c8ca8"), (1000, 330, 80, 30, "485868"), (300, 220, 60, 30, "f4d0b0")]

    def ridge(s):
        x, n = s.x, s.noise(8, 60, 6)
        top = np.interp(x, (-40, 0, 60, 130, 200, 250, 320, 360, 420, 700, 760, 830, 900, 1064), (520, 522, 524, 505, 490, 476, 472, 484, 466, 440, 424, 416, 408, 404)) + 16 * (n - 0.5)
        land = ramp(s.y, top - 1.5, top + 2.5)
        ground = linear("0a0c0f") * (0.6 + 0.8 * s.noise(9, 40, 5, 3))[..., None]
        s.color += (ground - s.color) * land[..., None]

    twilight(rig, base, lit, 77, 1.9, 0.5, 0.13, [([(60, 380), (200, 352), (420, 320)], 9, "ffe4c0", 0.8), ([(0, 440), (200, 420), (440, 400)], 12, "fff0c8", 0.9),
                                                 ([(660, 372), (740, 384), (820, 412)], 8, "ffe8b8", 1.0), ([(230, 262), (300, 250), (380, 238)], 8, "f8d8c0", 0.6),
                                                 ([(700, 240), (770, 262), (810, 296)], 7, "f8dcc0", 0.7), ([(760, 0), (800, 120), (860, 270)], 90, "0c1016", 1.3), ([(900, 0), (930, 130), (1000, 200)], 90, "11161d", 1.2),
                                                 ([(720, 380), (900, 378), (1040, 392)], 12, "20262c", 0.9)], ridge, scale=300)
    # Command tunic with the closed far side and one bright edge of dusk.
    body = [(258, 760), (260, 600), (284, 550), (330, 500), (400, 470), (470, 440), (560, 430), (656, 418), (720, 430), (800, 460), (880, 490), (930, 524), (958, 580), (960, 760)]

    def split(s):
        lap = s.path([(528, 494), (520, 560), (508, 660)], True)
        s.h -= 8 * np.exp(-((lap / 3.4) ** 2))
        s.coat((0.012, 0.012, 0.018), 0.1, 0.5, np.exp(-((lap / 2.4) ** 2)))
        side = ramp(s.x - 0.75 * (s.y - 500), 584, 610)
        dark = np.array((0.014, 0.026, 0.026))
        s.color += (dark - s.color) * side[..., None]
        mid = ramp(s.x + 0.1 * (s.y - 500), 526, 536) * (1 - side)
        s.color *= 1 - 0.3 * mid[..., None] * np.array((1.0, 0.7, 0.8))
        s.h -= 16 * np.exp(-((s.path([(334, 520), (318, 560), (308, 700)], True) / 9) ** 2))
        s.color *= (1 - 0.5 * np.exp(-((s.path([(334, 520), (318, 560), (308, 700)], True) / 7) ** 2)))[..., None]
        s.h += 14 * bump(s.x, s.y, 420, 580, 70, 70) + 18 * bump(s.x, s.y, 880, 540, 40, 40)

    tunic(rig, body, ellipsoid(600, 830, 400, 430, 190, -140), (0.205, 0.175, 0.36), 21, [([(840, 520), (880, 540), (890, 600)], 4, 4)], split)
    tone = (0.42, 0.235, 0.125)
    s = Sheet([(474, 380), (486, 410), (520, 440), (580, 410), (640, 340), (644, 260), (560, 300)], ellipsoid(570, 360, 100, 120, 76, -30, 2.3), 10, 12, True)
    flesh(s, 23, tone, 0)
    rig.add(s, "Neck", 26, head=False, skin=0.08)
    trim = (0.05, 0.032, 0.034)
    cloth(rig, [(468, 404), (486, 400), (510, 420), (530, 440), (528, 500), (496, 482), (466, 462)], plane(80, 0.35), (0.1, 0.09, 0.14), 24, 2, bevel=7, drop=12, smooth=False)
    cloth(rig, [(530, 444), (580, 416), (630, 378), (652, 360), (662, 412), (620, 450), (570, 480), (528, 500)], plane(104, 0.05, -0.1, 590, 430), trim, 25, 2, 0.4, bevel=8, drop=14, smooth=False,
          seams=[([(536, 462), (590, 434), (652, 384)], 3, 3)])
    for a, b in (((514, 460), (516, 482)), ((547, 460), (549, 484))):
        plate(rig, stripe(a, b, 8), 118, (0.62, 0.6, 0.6), 3, 0.7, 0.25, 27, 0.05)
    ear(rig, [(626, 240), (640, 224), (656, 226), (661, 250), (654, 280), (640, 302), (628, 298), (622, 270)], 60, tone, 41, -1)
    skin = [(420, 150), (470, 124), (530, 106), (590, 108), (606, 150), (622, 200), (634, 250), (644, 300), (621, 354), (572, 390), (520, 402), (482, 404), (464, 386), (456, 352), (442, 312), (428, 262),
            (418, 210), (415, 178)]
    beard = []

    def bones(s):
        x, y = s.x, s.y
        s.h -= 0.4 * np.maximum(x - 560, 0)
        s.h += 11 * bump(x, y, 552, 262, 26, 18, -0.3) - 9 * bump(x, y, 568, 300, 24, 30, -0.4) + 7 * bump(x, y, 600, 330, 24, 24)
        s.h -= 8 * bump(x, y, 580, 170, 18, 40)

    def goatee(s):
        x, y = s.x, s.y
        chin = s.shape([(456, 340), (480, 334), (500, 336), (528, 342), (536, 372), (516, 402), (484, 408), (462, 392)], True)
        lip = s.path([(458, 322), (464, 302), (488, 292), (514, 294), (530, 306), (532, 344)], True)
        mask = np.maximum(ramp(chin, -4, 6), np.exp(-((lip / 4.4) ** 2)) * 0.8)
        gap = s.path([(462, 330), (478, 338), (510, 342)], True)
        mask *= 1 - 0.6 * np.exp(-((gap / 4) ** 2)) * (x < 500)
        beard.append(np.clip(mask, 0, 1))
        s.color *= 1 - (0.93 * beard[0])[..., None] * np.array((0.95, 0.98, 1.0))
        s.color *= 1 - 0.2 * ramp(y, 300, 350)[..., None] * np.array((0.6, 0.5, 0.4))

    s = Face(rig, skin, ellipsoid(520, 250, 116, 170, 112, 10, 2.5), tone, 44, k=5.6,
             eyes=[((473, 220), (427, 224), 5.5, 6, (-3, -1)), ((506, 214), (560, 208), 6.5, 6, (-4, -1))],
             brows=[[(480, 206), (452, 200), (422, 212)], [(502, 200), (534, 186), (562, 184), (588, 204)]],
             nose=((488, 212), (479, 264), (485, 282), (462, 272), (508, 270)),
             mouth=((458, 314), (524, 308), (486, 308), 5, 8), chin=(490, 380), iris=(0.05, 0.03, 0.018), cheeks=((548, 262),),
             brow=(0.014, 0.01, 0.01), brow_width=1.9, frown=0.7, far=0.68, near=1.2, reach=15, bevel=24, drop=36, lash=0.5, sculpt=bones, paint=goatee,
             lips=(0.1, 0.42, 0.4), brow_count=340).build()
    lines = fur(s, beard[0] ** 2 * 0.8, 3000, 9, lambda x, y: (np.where(y < 325, (x - 490) / 60, 0.1), 1.0), 4, 2.5, 0.35)
    strands(rig, lines, 0.6, tones(len(lines), (0.018, 0.013, 0.013), 5, 0.4), 0.4, 0.8)
    cap = [(416, 216), (404, 190), (390, 146), (396, 104), (420, 82), (450, 66), (500, 54), (550, 53), (600, 66), (640, 100), (661, 134), (662, 190), (652, 232), (632, 238), (622, 220), (606, 180), (594, 124),
           (560, 108), (510, 112), (460, 132), (424, 150), (416, 180)]
    guides = [[(418, 214, 46), (410, 190, 54), (400, 158, 50), (392, 144, 34)], [(422, 160, 70), (408, 136, 80), (396, 110, 66), (404, 92, 30)], [(446, 142, 88), (436, 112, 104), (424, 86, 84), (446, 70, 40)],
              [(480, 128, 98), (474, 98, 114), (470, 70, 90), (494, 56, 42)], [(520, 114, 104), (520, 88, 118), (524, 64, 92), (548, 53, 42)], [(558, 110, 102), (566, 88, 114), (578, 68, 88), (600, 66, 40)],
              [(592, 122, 92), (608, 104, 100), (624, 92, 78), (644, 104, 34)], [(602, 164, 78), (622, 144, 86), (644, 132, 66), (660, 144, 28)], [(616, 214, 62), (634, 196, 68), (650, 176, 54), (661, 170, 24)],
              [(630, 238, 50), (640, 222, 52), (652, 204, 42), (660, 196, 20)]]
    cap = [(x, 138+.72*(y-138) if y<138 else y) for x,y in cap]
    guides = [[(x, 138+.72*(y-138) if y<138 else y, z) for x,y,z in line] for line in guides]
    crop(rig, cap, guides, (0.017, 0.012, 0.011), (0.05, 0.036, 0.028), 45, 80, 7000, 0.75, 4.2, 0.6, 9)
    target = (520, 300, 80)
    rig.lamp((-420, -200, 900), target, "ffd0a0", 760, 260)
    rig.lamp((1180, 500, -60), (640, 330, 60), "fff0d0", 90, 120, spread=50)
    rig.lamp((-520, 620, 700), (340, 560, 60), "8c8cf0", 420, 260)
    rig.lamp((500, 200, 2200), target, "d8c8b8", 300, 420, gloss=False)
    rig.lamp((1300, -200, 500), (800, 500, 40), "7fa0a0", 200, 260)


def oblu(rig):
    s = canvas(-640)
    s.color[:] = linear("020203")
    backdrop(rig, s)
    mauve, pewter = (0.12, 0.11, 0.2), (0.3, 0.32, 0.36)

    def sweep(path, width, z, color, seed, lines=()):
        p = curve(path, count=10)
        n = np.gradient(p, axis=0)
        n = np.stack((n[:, 1], -n[:, 0]), 1) / np.hypot(*n.T)[:, None]
        half = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(width)), width)[:, None] / 2
        outline = np.concatenate((p + n * half, (p - n * half)[::-1]))
        plate(rig, outline, z, color, 12, 0.4, 0.4, seed, 0.08, name="Canopy rib", edit=lambda s: [s.groove(line, 3, 4) for line in lines])

    sweep([(-60, 40), (60, 12), (170, 12), (270, 50), (350, 110), (420, 200)], [60, 56, 60, 60, 66, 70], -400, (0.13, 0.13, 0.22), 6)
    sweep([(300, -40), (420, 0), (560, 60)], [80, 70, 60], -430, (0.05, 0.05, 0.09), 7)
    sweep([(124, 30), (112, 110), (100, 180)], [38, 32, 26], -420, (0.17, 0.18, 0.21), 8)
    sweep([(280, 268), (360, 226), (430, 200)], [22, 26, 30], -430, (0.14, 0.15, 0.17), 9)
    sweep([(540, 66), (600, 26), (660, -30)], [36, 34, 30], -430, (0.1, 0.11, 0.12), 10)
    sweep([(570, 104), (690, 44), (830, -30)], [44, 46, 50], -420, (0.2, 0.22, 0.23), 11)
    beam = [(540, 288), (700, 250), (860, 212), (1054, 164), (1054, 350), (860, 360), (700, 366), (560, 376)]

    def sheen(s):
        s.h += 12 * np.exp(-((s.path([(560, 372), (800, 360), (1054, 350)]) / 5) ** 2)) - 6 * np.exp(-((s.path([(560, 296), (1054, 180)]) / 4) ** 2))
        for x, w, up in ((640, 24, 0.5), (760, 34, 0.4), (840, 14, -0.45), (930, 26, -0.35), (1000, 20, 0.3)):
            s.color *= (1 + up * np.exp(-(((s.x - 0.2 * (s.y - 270) - x) / w) ** 2)))[..., None]

    plate(rig, beam, -380, pewter, 8, 0.35, 0.36, 12, 0.05, edit=sheen, name="Canopy beam")
    # Padded headrest behind the shoulder.
    seat = [(-50, 214), (50, 176), (110, 168), (190, 186), (256, 230), (302, 290), (328, 360), (330, 440), (300, 560), (-50, 600)]

    def padding(s):
        s.coat((0.2, 0.18, 0.27), 0.2, 0.4, s.shape([(-50, 230), (60, 176), (130, 168), (204, 200), (-50, 268)], True) / 6)
        s.coat((0.17, 0.17, 0.19), 0.2, 0.4, s.shape([(246, 304), (274, 290), (308, 366), (260, 392)]) / 2)
        s.groove([(-50, 270), (206, 202)], 4, 5)
        s.groove([(-50, 480), (80, 420), (200, 344)], 5, 6)

    plate(rig, seat, 0, (0.05, 0.048, 0.07), 24, 0.15, 0.4, 13, 0.0, base=ellipsoid(90, 420, 260, 270, 130, -420), smooth=True, drop=36, edit=padding, name="Seat")

    # White dress jacket: pale yoke, blue lower panel, piped seams and a pressure zip.
    body = [(34, 760), (40, 580), (62, 510), (100, 474), (170, 444), (260, 408), (340, 366), (440, 340), (560, 352), (620, 392), (700, 428), (780, 474), (814, 510), (834, 580), (842, 760)]

    def panels(s):
        x, y = s.x, s.y
        low = s.shape([(166, 560), (250, 584), (360, 612), (500, 634), (620, 612), (752, 572), (760, 780), (160, 780)])
        sleeve = np.maximum(s.shape([(20, 780), (30, 480), (100, 478), (150, 510), (172, 570), (190, 780)], True), s.shape([(744, 780), (752, 580), (780, 500), (800, 480), (860, 560), (860, 780)], True))
        s.color += (np.array((0.09, 0.115, 0.23)) - s.color) * (0.9 * ramp(low, -2, 4))[..., None]
        s.color += (np.array((0.1, 0.125, 0.24)) - s.color) * (0.85 * ramp(sleeve, -4, 10))[..., None]
        s.h -= 14 * np.exp(-((s.path([(120, 484), (164, 540), (184, 620), (190, 720)], True) / 10) ** 2)) + 12 * np.exp(-((s.path([(796, 486), (764, 540), (748, 610), (744, 720)], True) / 9) ** 2))
        zip_line = s.path([(484, 430), (494, 520), (506, 660)], True)
        s.h += 7 * np.exp(-((zip_line / 9) ** 2)) - 10 * np.exp(-((zip_line / 2.4) ** 2))
        s.coat((0.7, 0.72, 0.76), 0.2, 0.35, np.exp(-((zip_line / 8) ** 2)))
        s.coat((0.02, 0.02, 0.03), 0.4, 0.4, np.exp(-((zip_line / 2) ** 2)))
        s.h += 18 * bump(x, y, 340, 510, 90, 70) + 20 * bump(x, y, 640, 520, 80, 70) + 12 * bump(x, y, 110, 560, 30, 60)

    seams = [([(210, 420), (270, 490), (296, 560), (300, 660)], 3, 4), ([(322, 382), (366, 460), (392, 540), (398, 660)], 3, 4), ([(596, 384), (620, 470), (632, 560), (630, 660)], 3, 4),
             ([(700, 430), (712, 500), (708, 580), (704, 660)], 3, 4), ([(166, 562), (360, 612), (500, 634), (620, 612), (752, 572)], 4, 5)]
    tunic(rig, body, ellipsoid(450, 820, 460, 470, 220, -170), (0.5, 0.5, 0.56), 21, seams, panels, 0.55, 8)
    tone = (0.27, 0.11, 0.05)
    s = Sheet([(372, 230), (378, 310), (420, 372), (470, 412), (510, 420), (546, 390), (560, 330), (560, 260)], ellipsoid(470, 310, 104, 140, 84, -30, 2.3), 12, 14, True)
    flesh(s, 23, tone, 0)
    s.h += 9 * np.exp(-((s.path([(390, 280), (430, 350), (486, 412)], True) / 9) ** 2))
    s.color *= 0.75
    rig.add(s, "Neck", 26, head=False, skin=0.06)
    white = (0.34, 0.36, 0.44)
    cloth(rig, [(346, 362), (350, 312), (366, 292), (386, 330), (430, 384), (414, 420), (380, 400)], plane(70, 0.35, 0.1, 380, 360), white, 24, 2, bevel=8, drop=14, smooth=False)
    cloth(rig, [(414, 420), (430, 398), (470, 424), (486, 436), (478, 510), (460, 500), (452, 450)], plane(126), (0.36, 0.38, 0.46), 25, 2, bevel=6, drop=9, smooth=False)
    cloth(rig, [(486, 436), (520, 426), (548, 400), (552, 424), (520, 446), (512, 506), (494, 510)], plane(124), (0.66, 0.67, 0.74), 26, 2, bevel=6, drop=9, smooth=False)
    cloth(rig, [(546, 384), (556, 342), (566, 338), (580, 384), (552, 426)], plane(100, -0.3), (0.46, 0.48, 0.56), 27, 1, bevel=6, drop=9, smooth=False)
    # Star Patrol breast badge.
    def crest(s):
        s.coat((0.02, 0.05, 0.24), 0.3, 0.3, s.shape([(642, 500), (690, 500), (666, 552)]) / 2)
        gold = (0.9, 0.6, 0.06)
        for shape in ([(658, 504), (674, 504), (666, 538)], [(660, 536), (672, 536), (666, 552)], [(642, 498), (656, 498), (652, 508)], [(676, 498), (690, 498), (680, 508)]):
            panel(s, shape, 3, gold, 2, 0.8, 0.25)
        panel(s, [(663, 508), (669, 508), (666, 528)], 2, (0.02, 0.04, 0.2), 1)
        s.groove([(646, 512), (662, 546)], 2, 2)
        s.groove([(686, 512), (670, 546)], 2, 2)

    plate(rig, [(632, 494), (644, 488), (666, 494), (688, 488), (696, 494), (690, 520), (680, 548), (668, 560), (656, 550), (642, 520)], 0, (0.2, 0.22, 0.26), 4, 0.8, 0.3, 28, 0.1,
          base=ellipsoid(450, 820, 460, 470, 282, -170), edit=crest, name="Badge")
    ear(rig, [(376, 176), (364, 160), (350, 160), (343, 180), (348, 214), (360, 242), (376, 246), (384, 214)], 36, tone, 41)
    skin = [(384, 104), (430, 74), (500, 90), (560, 100), (584, 130), (588, 180), (588, 230), (578, 284), (556, 334), (522, 364), (490, 370), (446, 350), (406, 306), (382, 252), (374, 190), (376, 146)]

    def bones(s):
        x, y = s.x, s.y
        s.h -= 0.34 * np.maximum(440 - x, 0)
        s.h += 11 * bump(x, y, 436, 232, 26, 16, 0.3) + 8 * bump(x, y, 564, 230, 14, 16) - 10 * bump(x, y, 430, 280, 22, 30, 0.4)
        s.h += 6 * bump(x, y, 420, 320, 26, 20)
        for line in ([(420, 122), (470, 128), (520, 142)], [(424, 136), (470, 140), (510, 150)]):
            s.h -= 1.8 * np.exp(-((s.path(line, True) / 3) ** 2))

    Face(rig, skin, ellipsoid(484, 220, 112, 170, 118, 10, 2.5), tone, 44, k=5.9,
         eyes=[((490, 191), (434, 187), 5, 6, (2, -1)), ((534, 191), (576, 189), 5, 6, (2, -1))],
         brows=[[(499, 177), (462, 162), (418, 168)], [(531, 177), (556, 165), (584, 170)]],
         nose=((514, 184), (517, 236), (514, 252), (488, 244), (540, 243)),
         mouth=((470, 294), (544, 296), (512, 290), 7.5, 12), chin=(512, 344), iris=(0.03, 0.014, 0.008), cheeks=((440, 230), (566, 230)), blush=0.0,
         brow=(0.012, 0.008, 0.007), brow_width=1.8, frown=0.8, far=1.2, near=0.75, reach=13, bevel=24, drop=36, lash=0.45, sculpt=bones,
         lips=(0.05, 0.35, 0.3), age=0.8, brow_count=320).build()
    grey = [(376, 170), (362, 164), (356, 130), (360, 100), (382, 72), (430, 46), (470, 40), (470, 84), (430, 80), (400, 94), (386, 130)]
    guides = [[(374, 168, 48), (364, 140, 56), (366, 104, 56), (380, 78, 40)], [(384, 130, 78), (380, 100, 86), (394, 72, 74), (420, 52, 44)], [(400, 98, 92), (410, 74, 98), (432, 54, 80), (456, 42, 46)], [(440, 82, 100), (452, 62, 100), (466, 48, 80), (480, 38, 46)]]
    crop(rig, grey, guides, (0.36, 0.36, 0.38), (0.8, 0.8, 0.84), 45, 72, 3600, 0.6, 1.8, 0.4, 3)
    # Command circlet with the patrol emblem.
    band = [(420, 76), (446, 44), (490, 34), (540, 42), (572, 66), (584, 100), (580, 122), (556, 131), (510, 130), (484, 116), (462, 92), (440, 82)]

    def emblem(s):
        s.coat((0.012, 0.013, 0.016), 0.3, 0.35, s.lift([(456, 44), (490, 38), (530, 44), (552, 74), (556, 112), (510, 120), (488, 110)], -4, 4) / 2)
        for shape in ([(478, 66), (512, 58), (548, 66), (551, 80), (530, 72), (504, 72), (516, 84), (490, 78)], [(488, 78), (536, 82), (548, 82), (540, 98), (518, 104), (490, 86), (518, 94), (528, 88)]):
            panel(s, shape, 3, (0.8, 0.72, 0.02), 2, 0.2, 0.4)
        rim = s.path([(420, 80), (442, 80), (464, 90), (486, 114), (512, 128), (556, 129), (580, 120)], True)
        s.coat((0.02, 0.022, 0.028), 0.5, 0.4, np.exp(-((rim / 2.4) ** 2)))

    plate(rig, band, 0, (0.55, 0.56, 0.6), 9, 0.35, 0.32, 29, 0.05, base=ellipsoid(490, 120, 118, 96, 136, 10), smooth=True, drop=16, edit=emblem, name="Circlet")
    target = (480, 330, 80)
    rig.lamp((960, -300, 1200), target, "f4f4ff", 1450, 220)
    rig.lamp((1300, 300, 60), (580, 260, 80), "ffb070", 110, 120, spread=60)
    rig.lamp((-500, 300, 500), target, "8c94d8", 380, 280)
    rig.lamp((480, 200, 2200), target, "d8dce8", 260, 500, gloss=False)
    rig.lamp((600, -700, 0), (600, 100, -420), "d0d4f0", 900, 400)


def lorn(rig):
    base = [(100, 60, 200, 100, "7c96be"), (300, 200, 160, 100, "7c98c0"), (900, 60, 200, 80, "7890b8"), (60, 300, 160, 100, "8c9ccc"), (920, 260, 180, 100, "8a9ac6"), (300, 420, 160, 100, "829cc4"),
            (900, 420, 180, 80, "869cc8"), (60, 560, 160, 80, "8c9cca"), (960, 560, 120, 60, "98a0d0")]
    lit = [(60, 60, 160, 80, "a0acd4"), (120, 220, 160, 80, "b4b0dc"), (30, 340, 120, 100, "c0b8e4"), (250, 440, 160, 80, "b0b0dc"), (900, 200, 160, 80, "b0acd8"), (920, 330, 160, 60, "b8b0dc"),
           (840, 450, 160, 60, "b8b4e0"), (980, 550, 100, 60, "d0c4ec"), (60, 600, 120, 60, "b8b4e4")]
    twilight(rig, base, lit, 91, 1.25, 0.58, 0.12, scale=380)
    dark, tone = (0.026, 0.056, 0.078), (0.84, 0.48, 0.2)
    # Bare shoulders under the cut-out suit.
    s = Sheet([(330, 540), (470, 480), (640, 470), (780, 510), (760, 600), (660, 760), (400, 760), (360, 620)], ellipsoid(550, 700, 330, 300, 110, -60), 14, 14, True)
    flesh(s, 23, tone, 0)
    s.color *= 1 - 0.55 * ramp(s.shape([(424, 594), (508, 510), (606, 510), (556, 584), (500, 580)]), -3, 4)[..., None] * np.array((0.7, 0.8, 0.85))
    for line, up in (([(440, 596), (540, 610), (560, 600)], 5), ([(690, 590), (590, 612), (566, 602)], 5)):
        s.h += up * np.exp(-((s.path(line, True) / 9) ** 2))
    rig.add(s, "Collarbone", 20, head=False, skin=0.08)
    left = [(130, 760), (160, 644), (188, 602), (240, 566), (310, 544), (356, 538), (362, 572), (384, 606), (420, 646), (520, 760)]
    right = [(1040, 760), (1024, 640), (1004, 590), (950, 548), (880, 522), (812, 504), (776, 512), (744, 560), (694, 600), (620, 646), (560, 760)]
    for points, cx, seed in ((left, 330, 31), (right, 850, 33)):
        def latex(s, cx=cx):
            s.h += 20 * bump(s.x, s.y, cx + (40 if cx > 500 else -90), 600, 70, 40)
        cloth(rig, points, ellipsoid(560, 860, 500, 400, 175, -100), dark, seed, 5, 0.3, 0.2, 24, edit=latex, weave=0, gloss=0.5, name="Suit")
    for points, seed in (([(356, 540), (420, 520), (470, 470), (500, 480), (490, 512), (440, 566), (384, 606), (366, 574), (424, 552), (480, 512), (440, 510)], 35),
                         ([(600, 476), (640, 470), (690, 486), (780, 512), (770, 524), (690, 506), (650, 492), (624, 504), (744, 556), (694, 602), (640, 548), (606, 512)], 37)):
        plate(rig, points, 74, (0.06, 0.08, 0.085), 5, 0.25, 0.35, seed, None, name="Yoke")
    plate(rig, [(468, 476), (520, 450), (640, 440), (690, 430), (712, 470), (742, 492), (690, 494), (610, 512), (500, 514), (478, 500), (440, 510)], 0, (0.035, 0.045, 0.055), 10, 0.25, 0.4, 38, None,
          base=ellipsoid(580, 470, 170, 90, 90, 0), smooth=True, edit=lambda s: (s.groove([(550, 450), (556, 512)], 5, 5), s.groove([(610, 450), (606, 512)], 5, 5)), name="Neck seal")

    skin = [(404, 150), (470, 142), (560, 140), (648, 150), (664, 200), (656, 256), (624, 306), (580, 346), (540, 370), (500, 374), (460, 354), (432, 306), (412, 240)]
    Face(rig, skin, ellipsoid(526, 240, 128, 158, 116, -20, 2.4), tone, 44, k=6.3,
         eyes=[((486, 196), (430, 194), 7.5, 6, (3, -1)), ((548, 190), (614, 186), 8, 6, (2, -1))],
         brows=[[(490, 176), (458, 170), (424, 180)], [(544, 172), (584, 162), (628, 170)]],
         nose=((516, 188), (508, 254), (510, 270), (489, 262), (534, 261)),
         mouth=((476, 318), (554, 315), (514, 314), 8, 11), chin=(506, 354), iris=(0.05, 0.045, 0.03), cheeks=((450, 262), (604, 256)),
         brow=(0.04, 0.02, 0.012), brow_width=1.3, frown=0.2, far=0.9, near=1.05, reach=14, bevel=24, drop=40, lash=1.3, lips=(0.02, 0.42, 0.42), folds=0.5, blush=0.3,
         paint=lambda s: s.coat((0.7, 0.62, 0.55), 0, 0.3, np.exp(-((s.path([(494, 319), (514, 318), (536, 317)]) / 2.4) ** 2)))).build(0.12)
    plate(rig, [(462, 368), (476, 348), (506, 342), (536, 346), (550, 364), (524, 380), (484, 380)], 0, (0.3, 0.33, 0.36), 7, 0.7, 0.25, 40, 0.2, base=ellipsoid(506, 364, 54, 26, 26, 104), smooth=True, name="Chin cup")
    plate(rig, [(316, 160), (336, 116), (720, 120), (728, 270), (692, 344), (600, 402), (500, 424), (424, 408), (340, 350), (314, 260)], -90, (0.012, 0.014, 0.018), 5, 0.1, 0.7, 41, None)
    pad = rig.finish((0.02, 0.022, 0.028), 0.2, 0.4)
    for path in ([(352, 150, 60), (346, 230, 66), (356, 300, 84), (396, 334, 112), (440, 356, 130)], [(388, 176, 40), (392, 240, 46), (404, 300, 70), (440, 340, 110)],
                 [(668, 158, 60), (692, 200, 66), (704, 250, 80), (668, 292, 110), (612, 326, 130)], [(658, 180, 40), (676, 230, 46), (668, 270, 76), (610, 318, 116)]):
        rig.tube(path, 11, pad, 11, 0.24, head=False)
    # Open-face helmet turned a little to the right.
    port = [(334, 172), (420, 148), (540, 138), (640, 146), (690, 176), (714, 224), (722, 262), (690, 314), (630, 350), (566, 384), (500, 402), (440, 388), (384, 354), (350, 312), (332, 240)]
    shell = [(404, -40), (376, 0), (338, 54), (314, 112), (302, 190), (308, 280), (336, 346), (384, 404), (446, 452), (520, 476), (596, 464), (680, 436), (756, 376), (804, 312), (826, 230), (820, 140), (796, 84), (766, 40), (728, 0),
             (700, -40)]

    def shape(s):
        d = -s.shape(port, True)
        s.h += 9 * np.exp(-(((d - 10) / 8) ** 2))
        s.groove([(330, 344), (380, 384), (440, 412), (500, 424), (570, 408), (640, 376), (712, 334), (770, 280)], 5, 6, True)
        s.groove([(736, 30), (716, 90), (708, 160), (722, 226), (766, 262)], 5, 7, True)
        s.h += 16 * bump(s.x, s.y, 776, 180, 34, 90, -0.1)
        panel(s, [(806, 130), (822, 140), (826, 240), (812, 250), (806, 200)], -7, (0.02, 0.026, 0.03))

    plate(rig, shell, 0, dark, 24, 0.2, 0.46, 42, None, base=ellipsoid(566, 220, 276, 360, 240, -60, 2.3, 268), smooth=True, drop=44, holes=[curve(port, True)], edit=shape, name="Helmet", gloss=0.1)
    visor = [(322, 152), (340, 128), (430, 104), (560, 88), (680, 98), (720, 124), (708, 156), (640, 134), (540, 126), (430, 138), (330, 168)]
    plate(rig, visor, 0, (0.06, 0.08, 0.082), 9, 0.35, 0.3, 43, 0.05, base=ellipsoid(560, 200, 270, 200, 226, 10, 2.3), smooth=True, drop=16, name="Visor", gloss=0.1)

    def ribs(s):
        for line in ([(372, -20), (360, 60), (352, 110)], [(646, -30), (638, 50), (630, 92)], [(684, -30), (674, 40), (662, 96)], [(300, 126), (430, 92), (560, 78), (700, 90)]):
            s.groove(line, 4, 5, True)
        s.coat((0.03, 0.04, 0.044), 0.3, 0.4, s.shape([(646, -30), (684, -30), (664, 96), (630, 92)]) / 2)
        s.coat((0.16, 0.2, 0.19), 0.3, 0.35, s.shape([(528, 58), (614, 60), (610, 80), (528, 82)]) / 3)

    plate(rig, [(424, -40), (380, 40), (348, 124), (430, 102), (560, 86), (688, 98), (692, 60), (670, -40)], 0, dark, 14, 0.2, 0.46, 44, 0.05, base=ellipsoid(560, 130, 260, 240, 216, 0, 2.3), drop=22, edit=ribs,
          name="Crown", gloss=0.1)
    plate(rig, [(438, 94), (446, 62), (468, 56), (474, 38), (504, 36), (512, 54), (526, 60), (528, 86)], 222, (0.03, 0.038, 0.042), 6, 0.3, 0.4, 45, 0.1, name="Clip")
    target = (530, 300, 90)
    rig.lamp((640, -560, 1500), target, "ffd896", 4300, 60)
    rig.lamp((-500, 200, 700), target, "a8bcf0", 700, 320)
    rig.lamp((1500, 100, 300), target, "c0ccf0", 700, 260)
    rig.lamp((560, 260, 2200), target, "c8d0e0", 260, 500, gloss=False)


def shifted(s, a, dx, dy):
    """Sample a sheet-sized field at offset plate positions."""
    rows, cols = a.shape
    j = np.clip((s.y + dy) / relief.STEP - s.j0, 0, rows - 1.001)
    i = np.clip((s.x + dx) / relief.STEP - s.i0, 0, cols - 1.001)
    j0, i0 = j.astype(int), i.astype(int)
    fj, fi = j - j0, i - i0
    top = a[j0, i0] * (1 - fi) + a[j0, i0 + 1] * fi
    low = a[j0 + 1, i0] * (1 - fi) + a[j0 + 1, i0 + 1] * fi
    return top * (1 - fj) + low * fj


def puffs(s, mask, seed, count, low, high):
    """Overlapping billows seeded where the mask is likely, 0 in the gaps to 1 on the crowns."""
    rng = np.random.default_rng(seed)
    j = rng.integers(0, s.x.shape[0], count * 30)
    i = rng.integers(0, s.x.shape[1], count * 30)
    keep = np.nonzero(rng.random(len(j)) < mask[j, i])[0][:count]
    field = np.zeros(s.x.shape)
    for n in keep:
        cx, cy = s.x[j[n], i[n]], s.y[j[n], i[n]]
        r = low + (high - low) * rng.random() ** 2
        m = int(r / relief.STEP) + 2
        box = slice(max(j[n] - m, 0), j[n] + m), slice(max(i[n] - m, 0), i[n] + m)
        q = 1 - ((s.x[box] - cx) ** 2 + (s.y[box] - cy) ** 2) / (r * r)
        field[box] = np.maximum(field[box], np.sqrt(np.maximum(q, 0)) * rng.uniform(0.55, 1))
    return field


FLAME = ((0, "000000"), (0.16, "1c0300"), (0.32, "6e1802"), (0.48, "c84a04"), (0.64, "ee7c0a"), (0.82, "ffb01c"),
         (0.98, "ffe23c"), (1.25, "fff4a8"))


def heat(value, stops=FLAME):
    at = [a for a, _ in stops]
    tone = np.stack([linear(code) for _, code in stops])
    return np.stack([np.interp(value, at, tone[:, k]) for k in range(3)], -1)


def inferno(s, mask, seed, size=60, churn=60, rough=0.75, count=260, billow=0.5, soot=0.4):
    """Temperature of a rolling fireball. mask is one in its heart and fades to its rim."""
    a, b = s.noise(seed, size * 2, 6), s.noise(seed + 1, size * 2, 6)
    dx, dy = churn * (a - 0.5), churn * (b - 0.5)
    crowns = shifted(s, puffs(s, np.clip(mask, 0, 1), seed + 2, count, size * 0.3, size * 1.3), dx, dy)
    wisps = shifted(s, s.noise(seed + 3, size, 7), dx * 1.6, dy * 1.6)
    fine = shifted(s, s.noise(seed + 4, size / 3, 5), dx, dy)
    folds = 1 - np.abs(2 * wisps - 1)
    grain = billow * crowns + (1 - billow) * (0.45 * wisps + 0.25 * fine + 0.3 * folds)
    cool = ramp(shifted(s, s.noise(seed + 5, size * 1.7, 6), dx, dy), 0.42, 0.85)
    return shifted(s, mask, dx, dy) + (rough * (grain - 0.5) - soot * cool) * ramp(mask, -0.05, 0.3)


def veil(rig, s, light, cover, height, name="Veil"):
    """Emissive film over the scene: light is added, cover hides what lies behind."""
    bpy = rig.bpy
    h, w = s.x.shape
    picture = np.concatenate((np.maximum(light, 0), np.clip(cover, 0, 1)[..., None]), -1)
    image = rig.image(name, picture[..., :3], True)
    mask = rig.image(name + " cover", np.repeat(picture[..., 3:], 3, -1), False)
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    glow, clear, both = (tree.nodes.new("ShaderNode" + n) for n in ("Emission", "BsdfTransparent", "AddShader"))
    color, hide, invert = (tree.nodes.new("ShaderNode" + n) for n in ("TexImage", "TexImage", "Invert"))
    color.image, hide.image = image, mask
    tree.links.new(color.outputs[0], glow.inputs[0])
    tree.links.new(hide.outputs[0], invert.inputs["Color"])
    tree.links.new(invert.outputs[0], clear.inputs[0])
    tree.links.new(glow.outputs[0], both.inputs[0])
    tree.links.new(clear.outputs[0], both.inputs[1])
    tree.links.new(both.outputs[0], out.inputs[0])
    x0, x1, y0, y1 = s.x[0, 0], s.x[0, -1], s.y[0, 0], s.y[-1, 0]
    points = np.array([(x0, y1, height), (x1, y1, height), (x1, y0, height), (x0, y0, height)])
    a, b = 0.5 / w, 0.5 / h
    uv = np.array([(a, b), (1 - a, b), (1 - a, 1 - b), (a, 1 - b)])
    obj = rig.mesh(name, points, [(0, 1, 2, 3)], material, uv, head=False)
    obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
    return obj


def flare(light, s, x, y, core, reach, code, power=1.0, white="ffffff"):
    """Add a hot round light with a coloured halo."""
    r = np.hypot(s.x - x, s.y - y)
    light += power * 0.8 * np.exp(-((r / reach) ** 1.7))[..., None] * linear(code)
    light += power * 1.5 * (1 / (1 + (r / core) ** 14))[..., None] * linear(white)


def sparks(light, s, seed, count, where, size, codes, power=1.0, dark=None):
    """Embers scattered by where(rng) -> (x, y, scale)."""
    rng = np.random.default_rng(seed)
    for _ in range(count):
        x, y, k = where(rng)
        j, i = s.at(x, y)
        r = size * k * rng.uniform(0.6, 1.4)
        n = int(r * 5 / relief.STEP) + 2
        box = slice(max(j - n, 0), j + n), slice(max(i - n, 0), i + n)
        d = np.hypot(s.x[box] - x, s.y[box] - y) / r
        level = power * rng.uniform(0.45, 1.3)
        light[box] += (level * (np.exp(-d**4) + 0.16 * np.exp(-d)))[..., None] * linear(codes[rng.integers(len(codes))])


def ship(rig, key, axes, center, scale, depth=0.0, near=0.0, tint=(1, 1, 1), saturation=1.0, value=1.0, glow=1.0, keep=None):
    """Bake one of the rebuilt hulls into plate space.

    axes are the model axes as rows of screen right, screen up and towards the viewer.
    near is the inverse viewing distance in model units, for the lens of the old render.
    keep(model points, plate points) picks the parts that stay on the hull.
    """
    bpy = rig.bpy
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / f"assets/studies/{key}/r01/near.glb"))
    fresh = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    axes = np.asarray(axes, float)
    seen = set()
    for obj in [o for o in fresh if o.type == "MESH"]:
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        mesh, m = obj.data, np.array(obj.matrix_world)
        v = np.empty(len(mesh.vertices) * 3, np.float32)
        mesh.vertices.foreach_get("co", v)
        body = v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        v = body @ axes.T
        k = scale / (1 - v[:, 2] * near)
        p = np.stack((center[0] + k * v[:, 0], center[1] - k * v[:, 1], depth + scale * v[:, 2]), 1)
        obj.parent = None
        obj.matrix_world = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))
        bpy.context.view_layer.objects.active = obj
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
        mesh.vertices.foreach_set("co", place(p).astype(np.float32).ravel())
        mesh.use_auto_smooth, mesh.auto_smooth_angle = True, 0.55
        if keep:
            import bmesh

            stays, cage = keep(body, p), bmesh.new()
            cage.from_mesh(mesh)
            bmesh.ops.delete(cage, geom=[q for q, ok in zip(list(cage.verts), stays) if not ok], context="VERTS")
            cage.to_mesh(mesh)
            cage.free()
        mesh.update()
        for slot in obj.material_slots:
            tree = slot.material.node_tree
            if slot.material.name in seen or tree is None:
                continue
            seen.add(slot.material.name)
            for shader in [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]:
                socket = shader.inputs["Base Color"]
                grade, paint = tree.nodes.new("ShaderNodeHueSaturation"), tree.nodes.new("ShaderNodeMixRGB")
                grade.inputs["Saturation"].default_value, grade.inputs["Value"].default_value = saturation, value
                paint.blend_type = "MULTIPLY"
                paint.inputs[0].default_value, paint.inputs[2].default_value = 1, (*tint, 1)
                if socket.is_linked:
                    tree.links.new(socket.links[0].from_socket, grade.inputs["Color"])
                else:
                    grade.inputs["Color"].default_value = socket.default_value
                tree.links.new(grade.outputs[0], paint.inputs[1])
                tree.links.new(paint.outputs[0], socket)
                power = shader.inputs["Emission Strength"]
                if not power.is_linked:
                    power.default_value *= glow
    for obj in [o for o in fresh if o.type != "MESH"]:
        bpy.data.objects.remove(obj)


def heading(nose, up):
    """Model axes for a nose direction and a rough up direction in screen terms."""
    f = np.array(nose, float) / np.linalg.norm(nose)
    u = np.array(up, float) - np.dot(up, f) * f
    u /= np.linalg.norm(u)
    return np.stack((np.cross(u, f), -f, u), 1)


def mapped(x, y, quad):
    """Position across and down a quad seen in perspective, corners clockwise from top left."""
    rows, goal = [], []
    for (px, py), (u, v) in zip(quad, ((0, 0), (1, 0), (1, 1), (0, 1))):
        rows += [(px, py, 1, 0, 0, 0, -u * px, -u * py), (0, 0, 0, px, py, 1, -v * px, -v * py)]
        goal += [u, v]
    a = np.linalg.solve(np.array(rows, float), goal)
    w = a[6] * x + a[7] * y + 1
    return (a[0] * x + a[1] * y + a[2]) / w, (a[3] * x + a[4] * y + a[5]) / w


def s000(rig):
    """A domed colony on an asteroid is blown open."""
    rig.camera.data.dof.use_dof = False
    s = canvas(-900)
    x, y = s.x, s.y
    clouds = [(120, 480, 130, 90, "4a34a8"), (400, 600, 130, 50, "5c3ea0"), (240, 200, 90, 90, "2c1a70"),
              (20, 120, 130, 130, "10103c"), (60, 330, 120, 50, "03030e"), (560, 620, 160, 40, "2e2478"),
              (900, 200, 60, 60, "3a3690"), (950, 330, 110, 70, "010103"), (900, 460, 70, 60, "4a28a0"),
              (980, 600, 100, 60, "17145c"), (980, 60, 160, 110, "010103"), (640, 60, 200, 100, "04040e"),
              (40, 620, 90, 40, "120f48"), (200, 300, 60, 60, "1a1258")]
    n = 0.6 * s.noise(41, 190, 7) + 0.4 * s.noise(42, 70, 6)
    warp = 90 * (s.noise(43, 160, 6) - 0.5), 90 * (s.noise(44, 160, 6) - 0.5)
    s.color[:] = blend(x + warp[0], y + warp[1], clouds) * (0.06 + 1.25 * ramp(n, 0.25, 0.9))[..., None]
    s.color += 0.3 * (ramp(n, 0.55, 0.9) * bump(x, y, 380, 590, 150, 60))[..., None] * linear("a070d0")
    stars(s, 45, 170, 0.6, ("ffe9cc", "ffffff", "ffcf90"), grain=0.8)
    backdrop(rig, s)
    # A colony habitat crosses the upper edge behind the blast. The damaged
    # dome and exposed rock below remain separate from the intact structure.
    ship(rig, "colony_station", ((1, 0, 0), (0, -0.2, 0.98), (0, -0.98, -0.2)),
         (878, -62), 39, -719, tint=(0.62, 0.57, 0.53), glow=0.5)
    # Fireball behind the dome.
    f = canvas(-560)
    x, y = f.x, f.y
    ball = np.maximum.reduce([1.25 * np.exp(-((((x - cx) / a) ** 2 + ((y - cy) / b) ** 2) ** 1.6)) for cx, cy, a, b in
                              ((580, 135, 145, 92), (390, 170, 76, 72), (740, 175, 105, 66), (570, 225, 260, 85))])
    t = inferno(f, ball * 0.92, 71, 40, 80, 1.0, 420, 0.4, 0.3)
    t = t * ramp(ball, 0.03, 0.5)
    light = heat(t) * 1.15
    veil(rig, f, light * ramp(t, 0.08, 0.36)[..., None], ramp(t, 0.1, 0.46), -560, "Blast")
    # Rock bowl.
    rock = [(306, 285), (310, 340), (314, 384), (330, 430), (334, 468), (352, 486), (366, 516), (388, 530), (400, 552),
            (424, 562), (446, 576), (474, 568), (500, 576), (530, 566), (556, 576), (590, 584), (620, 582), (652, 592),
            (684, 588), (710, 594), (738, 578), (768, 574), (794, 550), (826, 526), (840, 492), (862, 462), (868, 428),
            (880, 396), (882, 340), (872, 280), (780, 300), (520, 350), (380, 320)]
    s = Sheet(rock, ellipsoid(596, 330, 320, 275, 300, -420, 2.2), 26, 40, True)
    x, y = s.x, s.y
    pits = 0
    for size, gain in ((130, 30), (52, 13), (20, 9), (9, 7), (5, 4)):
        d = np.abs(2 * s.noise(80 + size, size, 3) - 1)
        s.h += gain * (d - 0.4)
        pits = pits + ramp(0.35 - d, 0, 0.35) * 0.3
    s.coat(linear("74603c"), 0.0, 0.95)
    s.color *= (0.45 + 0.6 * s.noise(91, 60, 6) + 0.6 * s.noise(92, 7, 3))[..., None]
    s.color *= (1 - np.clip(pits, 0, 0.75))[..., None]
    s.color *= (1 - 0.55 * bump(x, y, 460, 400, 60, 50))[..., None]
    rig.add(s, "Rock", 60, head=False)
    # Ribbed rim.
    low = [(306, 296), (345, 330), (384, 356), (450, 374), (560, 386), (650, 380), (720, 362), (790, 336), (862, 282)]
    high = [(850, 236), (780, 262), (700, 286), (620, 298), (540, 298), (460, 286), (400, 268), (346, 248), (318, 262)]
    s = Sheet(low + high, plane(-90), 5, 8)
    x, y = s.x, s.y
    a = np.degrees(np.arctan2((y - 215) * 2.2, x - 590))
    tooth = np.abs(((a / 4.6) % 1) - 0.5) * 2
    s.h += 13 * ramp(tooth, 0.35, 0.6) + 40 * ramp(y, 300, 390)
    s.coat(linear("b08040"), 0.45, 0.42)
    s.color *= (0.12 + 0.95 * ramp(tooth, 0.35, 0.62) * (0.6 + 0.8 * s.noise(95, 24, 4)))[..., None]
    for line, w in ((low, 9), (high, 7)):
        d = s.path(line)
        s.h += 14 * ramp(-d, -w, -w + 4)
        s.coat(linear("a87a44"), 0.5, 0.4, ramp(-d, -w, -w + 3))
    s.age(96, (0.6, 0.42, 0.2), 0.6, 0.6, 30)
    rig.add(s, "Rim", 50, head=False)
    # Inside the dome.
    A, B, C, D, E = (485, 148), (612, 158), (703, 130), (742, 198), (722, 276)
    F, G, H, I, J = (640, 232), (510, 220), (410, 212), (430, 274), (576, 296)
    f = canvas(-60)
    x, y = f.x, f.y
    d = inside(x, y, [H, A, B, C, D, E, J, I])
    t = 0.9 + 0.9 * (f.noise(101, 44, 7) - 0.5) + 0.16 * bump(x, y, 600, 210, 120, 60)
    t += 0.35 * ramp(np.abs(2 * f.noise(103, 34, 5) - 1), 0.3, 0) * 0.3
    veil(rig, f, heat(np.clip(t, 0.5, 1.25)) * 0.95 * ramp(d, -3, 6)[..., None], 0.95 * ramp(d, -3, 6), -60, "Dome fire")
    steel, hot = rig.finish((0.012, 0.015, 0.022), 0.1, 0.6), rig.finish((0.34, 0.075, 0.008), 0.1, 0.6)
    for n, (a, b) in enumerate(((A, B), (B, C), (C, D), (D, E), (E, F), (F, J), (F, G), (F, B), (F, D), (D, B), (G, A), (G, B),
                                (G, H), (H, A), (H, I), (G, I), (G, J), (J, E), (I, J))):
        inner = {F: 60, G: 60, B: 30}
        za, zb = inner.get(a, 0), inner.get(b, 0)
        burnt = min(a[0], b[0]) < 500 or (a, b) in ((A, B), (G, J))
        rig.tube([(*a, za), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (za + zb) / 2 + 5), (*b, zb)], 3.1,
                 hot if burnt else steel, head=False, sides=12)
    for p in (A, B, C, D, E, F, G, H, I, J):
        rig.tube([(p[0], p[1] - 3, 56), (p[0], p[1], 60), (p[0], p[1] + 3, 56)], 5, hot if p[0] < 520 else steel, head=False)
    # Pylon blocks at the rim, each with a lit top and a dark louvred face.
    def louvres(s):
        slat = np.sin((s.y - 0.12 * s.x) * 0.36) > 0.1
        s.h -= 1.2 * blur(slat * 1.0, 1.5)
        s.color *= (np.where(slat, 0.35, 1.1) * (0.5 + 0.8 * s.noise(111, 14, 3)))[..., None]
        s.metal[:], s.rough[:] = 0, 0.85
    grey, tan = linear("6c675e"), linear("a07848")
    for shape, z, color, tilt, cut in (
            ([(430, 292), (520, 300), (512, 372), (436, 366)], 60, linear("30343a"), (0, 0), True),
            ([(447, 252), (505, 246), (522, 302), (430, 292)], 60, grey * 0.6, (0, 0.5), False),
            ([(505, 246), (528, 262), (545, 330), (512, 372), (520, 300)], 50, tan * 0.7, (-0.9, 0), False),
            ([(806, 276), (850, 246), (856, 300), (812, 326)], 20, linear("2c3036"), (0.1, 0), True),
            ([(745, 228), (800, 222), (806, 292), (770, 300), (748, 280)], 40, tan * 0.5, (0.2, 0), False),
            ([(800, 222), (832, 232), (850, 246), (806, 276)], 34, tan * 0.75, (0, 0.5), False),
            ([(626, 280), (668, 272), (678, 292), (622, 298)], 20, tan, (0, 0.4), False)):
        plate(rig, shape, 0, color, 4, 0.1, 0.75, 120, 0.5, base=plane(z, *tilt, *np.mean(shape, 0)),
              edit=louvres if cut else None, name="Pylon")
    # Sparks and thin flame licking past the dome.
    f = canvas(150)
    light = np.zeros(f.color.shape)
    fan = lambda r: (235 + r.normal(0, 62), 285 + r.normal(0, 92), r.choice((0.6, 0.9, 1.5, 2.1)))
    sparks(light, f, 130, 210, fan, 2.3, ("ffe09a", "ffcf78", "ffecc0", "ffb040"), 0.9)
    sparks(light, f, 131, 120, lambda r: (r.uniform(700, 940), r.uniform(20, 150), r.uniform(0.6, 1.3)), 1.7,
           ("ffb040", "ff8420", "ffe0a0"), 0.9)
    sparks(light, f, 132, 60, lambda r: (r.uniform(300, 860), r.uniform(230, 380), r.uniform(0.7, 1.6)), 2.2,
           ("ffc040", "ff9020"), 1.0)
    sparks(light, f, 133, 50, lambda r: (r.uniform(300, 560), r.uniform(20, 130), r.uniform(0.6, 1.2)), 1.9,
           ("ffc040", "ff7010"), 0.9)
    veil(rig, f, light, np.zeros(f.x.shape), 150, "Sparks")
    rig.lamp((590, 150, 420), (590, 330, 0), "ffb050", 150, 300)
    rig.lamp((300, 120, 500), (560, 480, -200), "ffdcaa", 620, 500)
    rig.lamp((900, 700, 700), (600, 450, -200), "6a68c0", 160, 600)
    rig.lamp((600, 300, 1500), (600, 420, -200), "ffe0b0", 380, 700)


def s002(rig):
    """A burning freighter runs from two gunships."""
    rig.camera.data.dof.use_dof = False
    s = canvas(-1100)
    x, y = s.x, s.y
    n = 0.55 * s.noise(141, 260, 7) + 0.45 * s.noise(142, 90, 6)
    s.color[:] = blend(x, y, [(300, 480, 170, 70, "160a5c"), (560, 560, 170, 70, "140a70"), (900, 520, 160, 90, "12096a"),
                              (60, 260, 90, 70, "080a30"), (20, 470, 60, 60, "02020c"), (820, 60, 200, 100, "010104"),
                              (900, 250, 160, 60, "020208"), (640, 60, 120, 60, "020206"), (100, 40, 120, 60, "010104"),
                              (60, 620, 90, 40, "060428"), (760, 390, 100, 40, "0a0640")])
    s.color *= (0.35 + 1.3 * ramp(n, 0.15, 0.85))[..., None]
    stars(s, 143, 95, 0.9, ("ffffff", "dfe6ff", "ffe0c0"), big=0.2, grain=0.75)
    backdrop(rig, s)
    tan, pale, slate = linear("8e743a"), linear("bcd6e2"), linear("6e8086")

    def skin(seed, u, v, cols, rows, windows=(), dirt=0.5):
        """Panel seams and window strips laid out along a hull side."""
        def edit(s):
            a, b = u(s), v(s)
            cu, cv = (a * cols) % 1, (b * rows) % 1
            seam = np.minimum(np.minimum(cu, 1 - cu) / cols * 260, np.minimum(cv, 1 - cv) / rows * 120)
            s.h -= 3 * (1 - ramp(seam, 0.6, 2))
            s.color *= (1 - 0.5 * (1 - ramp(seam, 0.4, 2.4)))[..., None]
            s.color *= (0.4 + dirt * (1.1 * s.noise(seed, 30, 5) + 0.8 * s.noise(seed + 40, 7, 3, 2)))[..., None]
            tile = np.random.default_rng(seed).uniform(0.7, 1.2, (64, 64))
            s.color *= tile[(b * rows * 2).astype(int) % 64, (a * cols * 3).astype(int) % 64][..., None]
            for a0, a1, b0, b1, m, k in windows:
                p, q = (a - a0) / (a1 - a0), (b - b0) / (b1 - b0)
                box = (p > 0) & (p < 1) & (q > 0) & (q < 1)
                pane = box & ((p * m) % 1 > 0.22) & ((q * k) % 1 > 0.2)
                s.h -= 2.5 * box
                s.coat(linear("20242c"), 0.2, 0.5, box.astype(float))
                s.coat(linear("7c8698") * (0.3 + s.noise(seed + 1, 12, 2))[..., None], 0.1, 0.25, pane.astype(float))
        return edit

    def face(shape, z, color, tilt=(0, 0), quad=None, seed=150, cols=4, rows=3, windows=(), metal=0.3, rough=0.5, dirt=0.5,
             bevel=2.5, name="Hull", more=None):
        q = quad or shape[:4]
        edit = skin(seed, lambda s: mapped(s.x, s.y, q)[0], lambda s: mapped(s.x, s.y, q)[1], cols, rows, windows, dirt)
        both = (lambda s: (edit(s), more(s))) if more else edit
        plate(rig, shape, 0, color, bevel, metal, rough, seed, 0.35, base=plane(z, *tilt, *np.mean(shape, 0)), edit=both,
              name=name, scratches=22)

    # Keel fin, spur and the pod behind the hull.
    face([(576, 324), (612, 276), (600, 322), (582, 332)], -160, slate * 0.35, seed=151)
    face([(455, 412), (572, 322), (572, 430), (510, 578)], -110, tan * 0.9, (0.2, 0.1), [(440, 410), (580, 310), (580, 580), (470, 580)],
         152, 6, 9, dirt=0.6, name="Fin")
    face([(424, 446), (447, 424), (522, 545), (509, 578)], -90, slate * 0.7, (0.4, 0), seed=153, cols=1, rows=3, name="Fin edge")
    face([(530, 490), (572, 432), (568, 452), (532, 512)], -98, tan * 0.4, seed=154, cols=2, rows=1)
    face([(510, 462), (556, 420), (612, 382), (622, 388), (574, 424)], -70, slate * 0.55, (0, 0.5), seed=155, name="Spur")
    # Side wall with its window bays.
    bays = []
    for i in range(4):
        a = 0.07 + i * 0.235
        bays += [(a, a + 0.18, 0.13, 0.2, 9, 1), (a, a + 0.18, 0.37, 0.44, 9, 1), (a + 0.02, a + 0.15, 0.58, 0.84, 7, 5)]
    wall = [(400, 262), (672, 124), (677, 206), (610, 272), (458, 412)]
    face(wall, -40, tan * 1.05, (0.1, 0.35), [(400, 262), (672, 124), (690, 214), (458, 412)], 156, 4, 3, bays, name="Side")
    face([(458, 412), (677, 206), (674, 218), (462, 424)], -44, slate * 0.3, seed=157, cols=5, rows=1)
    # Forward flank over the dark under-hull.
    face([(205, 300), (288, 318), (400, 262), (420, 440), (398, 440), (262, 376), (212, 398)], -75, slate * 0.35, seed=174, name="Under-hull")
    face([(262, 376), (396, 270), (462, 420), (436, 438), (398, 442)], -45, tan * 0.62, (-0.3, 0.3),
         [(262, 376), (396, 270), (462, 420), (398, 446)], 158, 3, 3, [(0.05, 0.4, 0.45, 0.62, 5, 2), (0.05, 0.6, 0.72, 0.9, 6, 2)],
         name="Bow flank")
    face([(382, 268), (404, 262), (462, 418), (440, 424)], -36, tan * 0.95, (0.5, 0.1), seed=159, cols=1, rows=4)
    # Roof.
    face([(274, 164), (590, 78), (622, 74), (640, 90), (560, 128), (332, 184)], -20, pale * 0.95, (0, 0.8),
         [(274, 164), (610, 72), (640, 92), (332, 184)], 160, 9, 2, metal=0.5, rough=0.35, dirt=0.45, name="Roof")
    face([(332, 184), (626, 92), (640, 90), (648, 104), (346, 200)], -24, tan * 0.45, (0, 0.5), seed=161, cols=8, rows=1)

    def rubble(s):
        s.h += 5 * ramp(s.noise(165, 14, 3), 0.42, 0.58) + 3 * ramp(s.noise(166, 7, 2), 0.45, 0.6)
        s.color *= (0.55 + 0.95 * s.noise(167, 8, 3))[..., None]
    face([(346, 200), (648, 104), (656, 126), (404, 256), (396, 262)], -26, slate * 1.7, (0, 0.6),
         [(346, 200), (648, 104), (656, 126), (400, 262)], 162, 9, 2, metal=0.1, rough=0.6, more=rubble, name="Vents")
    face([(396, 260), (656, 124), (670, 124), (402, 268)], -22, linear("20262a"), seed=163, cols=9, rows=1)
    # Foredeck.
    deck = [(128, 246), (180, 206), (262, 168), (332, 186), (396, 262), (288, 322), (236, 292), (222, 302)]
    face(deck, -12, pale * 1.25, (0, 0.6), [(128, 246), (262, 168), (396, 262), (226, 312)], 164, 5, 3, metal=0.1, rough=0.6,
         more=rubble, name="Deck")
    face([(262, 176), (322, 184), (346, 214), (292, 226)], 0, tan * 0.5, (0, 0.6), seed=168, cols=2, rows=2)
    face([(196, 268), (246, 246), (240, 256), (200, 280)], 4, tan * 0.7, (0, 0.6), seed=169, cols=2, rows=1)
    face([(330, 200), (372, 200), (394, 236), (384, 258), (352, 228)], 6, slate * 0.5, (0, 0.6), seed=170, cols=3, rows=2)
    # Louvred nose.
    def grille(s):
        a, b = mapped(s.x, s.y, [(128, 246), (228, 302), (174, 394), (92, 306)])
        s.h -= 9 * ((b * 5) % 1 > 0.6) * (np.abs(a - 0.5) < 0.42)
        s.h += 9 * (np.abs(a - 0.4) < 0.05) + 7 * (np.abs(b - 0.55) < 0.05)
        s.color *= (0.4 + 0.9 * s.noise(172, 22, 4))[..., None]
    plate(rig, [(128, 246), (228, 302), (222, 330), (174, 394), (92, 306), (100, 288)], 0, slate * 0.55, 4, 0.5, 0.45, 171, 0.5,
          base=plane(-6, -0.2, -0.5, 160, 310), edit=grille, name="Nose")
    plate(rig, [(228, 302), (240, 294), (288, 324), (280, 344), (212, 400), (178, 394), (222, 330)], 0, slate * 0.42, 4, 0.5,
          0.45, 173, 0.5, base=plane(-10, 0.5, -0.3, 230, 340), edit=grille, name="Nose")
    # Gunship: faceted body with four burning pods.
    body = [(806, 128), (822, 96), (852, 74), (880, 66), (906, 80), (926, 86), (930, 104), (914, 134), (886, 160), (856, 172),
            (826, 162)]
    s = Sheet(body, ellipsoid(868, 116, 84, 74, 70, -60, 2.4), 10, 18)
    s.h += 26 * s.noise(181, 44, 2) + 4 * s.noise(180, 9, 2)
    s.coat(linear("9a9ac8"), 0.35, 0.45)
    s.color *= (0.7 + 0.6 * s.noise(182, 16, 4))[..., None]
    port = [(852, 108), (884, 98), (874, 134)]
    s.lift(port, -16, 5)
    s.inlay(port, linear("c8ccff"), 0, 0.3, 0.9)
    d = np.abs(s.shape(port))
    s.coat(linear("2020a8"), 0.3, 0.3, ramp(-d, -5, -2))
    for px, py in ((838, 94), (852, 86), (864, 78), (884, 80), (846, 106)):
        s.bolt(px, py, 5, -5)
    s.age(183, (0.7, 0.7, 0.85), 0.5)
    rig.add(s, "Gunship", 50, head=False)
    lilac, navy = linear("8c8cc4"), linear("16206a")
    for shape, z, color, tilt in (
            ([(738, 146), (800, 126), (812, 150), (806, 172), (756, 196), (732, 172)], -40, lilac, (0.2, 0.2)),
            ([(748, 200), (812, 172), (830, 214), (800, 250), (764, 246)], -60, navy, (0.3, 0)),
            ([(930, 76), (956, 62), (1000, 74), (1004, 92), (974, 116), (940, 110)], -40, lilac, (-0.2, 0.3)),
            ([(940, 118), (998, 94), (1030, 120), (1030, 200), (984, 190)], -60, navy, (0.3, 0))):
        def tanks(s):
            s.h += 7 * np.sin((s.x * 0.9 + s.y * 0.42) * 0.3)
            s.color *= (0.5 + 0.9 * s.noise(185, 12, 3))[..., None]
        plate(rig, shape, 0, color, 4, 0.5, 0.4, 184, 0.5, base=plane(z, *tilt, *np.mean(shape, 0)), edit=tanks, name="Pod")
    # Its distant wingman.
    for shape, code in (([(646, 352), (656, 340), (672, 340), (678, 354), (668, 368), (650, 368)], "a8a8c4"),
                        ([(616, 362), (626, 356), (632, 372), (622, 398), (616, 384)], "7c7ca8"),
                        ([(684, 336), (694, 326), (712, 328), (710, 350), (690, 362), (680, 350)], "8c8cb0"),
                        ([(630, 372), (648, 358), (656, 366), (640, 384)], "505088")):
        plate(rig, shape, -200, linear(code), 5, 0.5, 0.4, 187, 0.4, name="Wingman",
              edit=lambda s: s.coat(linear("20205a"), 0.3, 0.4, 1.0 * (s.noise(188, 9, 2) > 0.62)))
    f = canvas(60)
    light = np.zeros(f.color.shape)
    for px, py, core, reach in ((764, 114, 34, 62), (770, 166, 22, 34), (812, 241, 35, 58), (971, 26, 36, 62),
                                (967, 88, 12, 20), (1024, 168, 36, 66)):
        flare(light, f, px, py, core, reach, "1408ff", 1.2, "f4f2ff")
    for px, py, core in ((630, 402, 10), (694, 374, 10), (713, 401, 10), (651, 427, 10), (669, 372, 5)):
        flare(light, f, px, py, core, core * 2.2, "3020ff", 0.9, "d4d6ff")
    cover = np.clip(light.min(-1) * 0.8, 0, 0.9)
    veil(rig, f, light, cover, 70, "Drives")
    # Fire over the hull.
    x, y = f.x, f.y
    mask = np.maximum.reduce([k * np.exp(-((((x - cx) * cos(t) + (y - cy) * sin(t)) / a) ** 2
                                          + (((y - cy) * cos(t) - (x - cx) * sin(t)) / b) ** 2)) for cx, cy, a, b, t, k in
                              ((130, 45, 100, 52, 0.35, 1.05), (220, 62, 62, 72, 0, 1.2), (335, 80, 48, 95, -0.55, 0.85),
                               (240, 140, 60, 45, 0.5, 0.9), (220, 215, 45, 34, 0.4, 1.0), (418, 160, 46, 26, 0.6, 0.95),
                               (468, 215, 13, 50, -0.12, 0.8), (290, 290, 20, 60, -0.6, 0.72), (355, 318, 60, 18, -0.6, 0.62))])
    t = inferno(f, mask * 1.0, 191, 40, 70, 1.1, 420, 0.4, 0.28) * ramp(mask, 0.03, 0.45)
    haze = ramp(mask, 0.02, 0.5) * ramp(f.noise(195, 50, 6), 0.25, 0.8)
    soot = ramp(mask, 0.03, 0.35) * (0.35 + 0.65 * f.noise(196, 60, 5))
    light = heat(t) * 1.05 * ramp(t, 0.08, 0.5)[..., None] + 0.28 * haze[..., None] * linear("8a3c08")
    grit = lambda r: (r.uniform(60, 300), r.uniform(20, 190), r.uniform(0.6, 1.2))
    dark = np.zeros(f.color.shape)
    sparks(dark, f, 197, 70, grit, 2.6, ("ffffff",), 1.0)
    light *= 1 - np.clip(dark, 0, 0.95)
    sparks(light, f, 198, 40, lambda r: (r.uniform(20, 520), r.uniform(0, 270), r.uniform(0.6, 1.5)), 2.4,
           ("ffd050", "ffb030", "ffe9a0"), 0.9)
    flare(light, f, 134, 232, 6, 12, "ff9010", 0.9, "ffd050")
    veil(rig, f, light, np.clip(ramp(t, 0.1, 0.55) + 0.55 * soot, 0, 1), 90, "Fire")
    # Torn plating thrown clear.
    for a, b, w in (((432, 76), (470, 28), 6), ((84, 182), (134, 176), 5), ((462, 76), (482, 100), 6), ((500, 92), (514, 78), 5)):
        plate(rig, stripe(a, b, w), 95, slate * 0.6, 2, 0.6, 0.4, 199, 0.5, name="Debris")
    rig.lamp((420, -300, 900), (420, 250, 0), "dff0ff", 900, 420)
    rig.lamp((900, 300, 900), (520, 300, 0), "fff0d0", 620, 420)
    rig.lamp((240, 60, 260), (260, 240, 0), "ff9030", 110, 200)
    rig.lamp((870, -160, 600), (860, 110, -20), "c8ccff", 220, 260)
    rig.lamp((770, 160, 160), (860, 130, 0), "4040ff", 26, 90)


def s040b(rig):
    """A Bora carrier under attack seen across a dogfight."""
    rig.camera.data.dof.use_dof = False
    s = canvas(-1300)
    x, y = s.x, s.y
    s.color[:] = linear("010103")
    n = 0.5 + 0.9 * (s.noise(201, 240, 6) - 0.5)
    edge = inside(x, y, [(860, -40), (1100, -40), (1100, 240), (980, 170), (915, 90)])
    s.color += (ramp(edge, -30, 110) * n)[..., None] * linear("14645c") * 1.1
    low = inside(x, y, [(690, 440), (810, 400), (870, 310), (960, 290), (1100, 290), (1100, 700), (620, 700), (690, 560)])
    shade = 1 - 0.8 * bump(x, y, 790, 500, 110, 60)
    s.color += (ramp(low, -20, 160) * n * shade)[..., None] * linear("0a3e48") * 1.35
    stars(s, 202, 60, 0.35, big=0.02, grain=0.65)
    backdrop(rig, s)
    side = heading((1, -0.01, 0.04), (0, 1, 0.05)) * np.array((1, 0.86, 1))[:, None]
    ship(rig, "bora_carrier", side, (392, 98), 3.2, -500, 0, (0.8, 0.86, 1.0), 0.6, 0.45, 0.4,
         keep=lambda v, p: (p[:, 0] > 138) | (p[:, 1] < 74))
    ship(rig, "claymore", heading((-0.62, 0.72, -0.42), (0.25, 0.35, 1)), (608, 322), 14.6, 0, 0.012, (0.3, 0.54, 1.0), 0.12, 2.1, 0.1,
         keep=lambda v, p: np.abs(v[:, 0]) < 2.75)
    ship(rig, "mace", heading((-0.66, -0.62, 0.35), (-0.15, 0.4, 1)), (622, 522), 13.4, 0, 0.012, (0.74, 0.66, 0.46), 0.4, 0.62, 0.05)
    for a, b in (((574, 516), (533, 570)), ((622, 578), (574, 614))):
        rig.tube([(*a, 10), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 16), (*b, 20)], (6, 4, 1.2), rig.finish((0.09, 0.07, 0.04), 0.4, 0.45), head=False)
    # Ribbed shell fragments, two bays deep.
    for cx, cy, r, seed in ((983, 374, 27, 217), (925, 598, 36, 218)):
        arc = np.linspace(-1.15, 1.15, 15)
        rim = [(cx + r * sin(a), cy - r * 0.95 * cos(a)) for a in arc]
        root = [(cx - 0.06 * r + 0.5 * r * sin(a), cy + 0.1 * r - 0.42 * r * cos(a)) for a in arc[::-1]]

        def bays(s, cx=cx, cy=cy, r=r):
            a = np.arctan2(s.x - cx, cy - s.y)
            q = np.hypot(s.x - cx, (s.y - cy) / 0.95) / r
            open_ = (np.abs(((a + 1.15) / 0.385) % 1 - 0.5) < 0.32) & (np.abs(((q - 0.46) / 0.27) % 1 - 0.5) < 0.33)
            s.h -= 5 * open_
            s.coat(linear("04060a"), 0, 0.9, open_ * 1.0)
        plate(rig, rim + root, 0, linear("8a8074"), 2, 0.3, 0.45, seed, 0.4, edit=bays, name="Shell")
    f = canvas(200)
    x, y = f.x, f.y
    light = np.zeros(f.color.shape)
    # Engine wash of the carrier.
    for py, w in ((88, 13), (106, 12), (124, 13)):
        q = np.clip((139 - x) / 78, 0, 1.4)
        body = (x < 140) * np.exp(-(((y - py) / (w * (1 - 0.45 * q))) ** 2)) * (1 - ramp(q, 0.1, 1.05))
        light += 0.9 * body[..., None] * linear("38e070") + 0.9 * (body**2 * ramp(1 - q, 0.55, 1))[..., None] * linear("e8fff0")
    hot = np.exp(-(((x - 137) / 4) ** 2)) * ramp(36 - np.abs(y - 106), 0, 8)
    light += 1.2 * hot[..., None] * linear("d8ffe8")
    flare(light, f, 186, 140, 2, 6, "38e070", 0.6, "a0ffc0")
    # Fighter drives and wake.
    for px, py in ((652, 386), (679, 383), (651, 405), (676, 404)):
        flare(light, f, px, py, 7, 10, "ff9010", 0.6, "ffd060")
        t = np.clip(((x - px) * 0.5 + (y - py) * 0.85) / 42, 0, 1)
        d = f.path([(px, py), (px + 20, py + 36)])
        light += 0.75 * (np.exp(-((d / (8 * (1 - 0.6 * t))) ** 2)) * (1 - t) ** 1.2)[..., None] * linear("ffa020")
    for a, b in (((652, 488), (686, 452)), ((672, 498), (712, 456))):
        d = f.path([a, b])
        t = np.clip(np.hypot(x - a[0], y - a[1]) / 50, 0, 1)
        light += 0.4 * (np.exp(-((d / (6.5 * (1 - 0.8 * t))) ** 2)) * (1 - 0.8 * t))[..., None] * linear("b8bcc8")
    # Tracers.
    for a, b, w, k in (((312, 588), (418, 418), 1.7, 1.2), ((176, 326), (240, 286), 1.8, 1.0), ((391, 228), (410, 212), 2.4, 1.0),
                       ((543, 292), (566, 246), 1.9, 0.9), ((446, 178), (456, 162), 2.6, 0.7), ((649, 180), (655, 160), 2.6, 0.7),
                       ((625, 62), (640, 40), 2.0, 0.6)):
        d = f.path([a, b])
        light += 0.7 * k * np.exp(-((d / w) ** 2))[..., None] * linear("ffb848") + 0.03 * k * np.exp(-((d / (w * 4)) ** 2))[..., None] * linear("ff8010")
        flare(light, f, *a, w * 1.2, w * 3, "e07808", 0.22 * k, "ffd070")
    flare(light, f, 366, 500, 1, 15, "a86000", 0.35)
    flare(light, f, 324, 570, 1, 17, "a86000", 0.45)
    sparks(light, f, 211, 16, lambda r: (r.uniform(462, 650), r.uniform(30, 125), r.uniform(0.6, 1.4)), 1.9, ("ffb040", "ff9020"), 0.8)
    sparks(light, f, 212, 22, lambda r: (r.uniform(465, 535), r.normal(43, 2), 0.8), 1.6, ("e0c090",), 0.5)
    # Missile and drifting smoke.
    for line, w, code, k, seed in (([(404, 594), (446, 576), (486, 552)], 13, "a8a4a0", 0.5, 213),
                                   ([(622, 216), (632, 250), (630, 290)], 7, "7c8088", 0.12, 214),
                                   ([(786, 306), (846, 236)], 3.5, "707480", 0.2, 215)):
        d = f.path(line) + w * 1.6 * (f.noise(seed, 18, 5) - 0.5)
        light += k * (np.exp(-((d / w) ** 2)) * ramp(f.noise(seed + 4, 15, 5), 0.2, 0.75))[..., None] * linear(code)
    sparks(light, f, 216, 26, lambda r: (r.normal(424, 14), r.normal(588, 8), r.uniform(0.5, 1.1)), 2.0, ("d8dcea", "9098b0"), 0.7)
    veil(rig, f, light, np.zeros(x.shape), 200, "Lights")
    # Fireball.
    r = np.hypot((x - 254) / 108, (y - 390) / 110)
    r = r * (1 + 0.3 * (f.noise(221, 70, 5) - 0.5)) - 0.12 * bump(x, y, 350, 390, 40, 60)
    ball = 1.05 * np.exp(-(np.maximum(r, 0) ** 2.6))
    t = inferno(f, ball * 0.9, 222, 30, 44, 0.85, 260, 0.35, 0.25) * ramp(ball, 0.03, 0.4)
    stops = ((0, "000000"), (0.15, "1c0500"), (0.34, "70240a"), (0.52, "b05018"), (0.68, "c49068"), (0.85, "dcc0a8"), (1.1, "fff0e4"))
    light = heat(t, stops) * 0.85 * ramp(t, 0.06, 0.32)[..., None]
    sparks(light, f, 223, 70, lambda r: (258 + r.normal(0, 38), 388 + r.normal(0, 44), r.choice((0.8, 1.3, 2.0))), 3.0,
           ("fff6c8", "ffe9a0", "ffd878"), 1.0)
    dark = np.zeros(f.color.shape)
    sparks(dark, f, 224, 26, lambda r: (256 + r.normal(0, 28), 388 + r.normal(0, 34), r.uniform(0.6, 1.3)), 2.6, ("ffffff",), 1.0)
    veil(rig, f, light * (1 - np.clip(dark, 0, 0.95)), ramp(t, 0.08, 0.4), 210, "Fireball")
    rig.lamp((300, -500, 900), (400, 100, -500), "c0ccff", 420, 700)
    rig.lamp((200, 200, 900), (620, 330, 0), "d0dcff", 260, 420)
    rig.lamp((380, 700, 700), (620, 520, 0), "ffd8b0", 170, 400)
    rig.lamp((260, 390, 300), (600, 400, 0), "ff9040", 40, 200)


def suit(rig):
    """A Pegasus breaks away from a burning cloud."""
    rig.camera.data.dof.use_dof = False
    s = canvas(-1300)
    s.color[:] = linear("05050f")
    s.color *= (0.7 + 0.6 * s.noise(231, 260, 5))[..., None]
    stars(s, 232, 210, 0.5, ("ffffff", "dfe6ff", "ffe0c0"), big=0.07, grain=0.72)
    backdrop(rig, s)
    f = canvas(-1000)
    x, y = f.x, f.y
    mask = np.maximum.reduce([k * np.exp(-((((x - cx) * cos(t) + (y - cy) * sin(t)) / a) ** 2
                                          + (((y - cy) * cos(t) - (x - cx) * sin(t)) / b) ** 2) ** 1.3) for cx, cy, a, b, t, k in
                              ((260, 110, 130, 62, 0.25, 1.05), (395, 95, 70, 105, 0, 1.2), (170, 50, 90, 26, 0.35, 0.6),
                               (330, 20, 190, 45, 0.1, 0.55), (560, 95, 120, 95, 0.5, 0.95), (690, 180, 100, 130, 0, 0.95),
                               (520, 260, 110, 90, 0.4, 1.0), (590, 345, 100, 72, 0, 0.8), (450, 300, 150, 46, 0.25, 0.72),
                               (340, 300, 70, 42, 0.2, 0.42), (640, 405, 48, 32, 0, 0.45), (300, 190, 160, 30, 0.3, 0.6))])
    t = inferno(f, mask * 0.95, 241, 60, 80, 1.05, 420, 0.42, 0.42) * ramp(mask, 0.03, 0.45)
    haze = ramp(mask, 0.02, 0.5) * ramp(f.noise(245, 80, 6), 0.25, 0.8)
    light = heat(t, FLAME[:-1] + ((1.4, "ffffa0"),)) * ramp(t, 0.06, 0.5)[..., None] + 0.3 * haze[..., None] * linear("8a4a10")
    dark = np.zeros(f.color.shape)
    sparks(dark, f, 242, 75, lambda r: ((c := r.uniform(0, 1)) * 300 + 235 + r.normal(0, 24), 85 + c * 170 + r.normal(0, 38),
                                       r.uniform(0.5, 1.2)), 2.7, ("ffffff",), 1.0)
    light *= 1 - np.clip(dark, 0, 0.95)
    smoke = 0.3 * bump(x, y, 580, 400, 60, 26) * f.noise(243, 40, 5)
    light += smoke[..., None] * linear("5c5448")
    sparks(light, f, 244, 36, lambda r: (r.uniform(90, 820), r.uniform(20, 420), r.uniform(0.7, 1.7)), 2.8,
           ("ffd050", "ffe9a0", "e0c080"), 0.8)
    flare(light, f, 360, 346, 7, 13, "b06808", 0.7, "ffd850")
    veil(rig, f, light, np.clip(ramp(t, 0.1, 0.5) + 0.5 * haze, 0, 1), -1000, "Fire")
    axes = [[0.7704, -0.1323, 0.6237], [-0.5288, 0.4140, 0.7410], [-0.3563, -0.9006, 0.2490]]
    ship(rig, "pegasus", axes, (741.5, 300.8), 32.38, 0, 0.0268, (0.92, 0.95, 1.0), 0.75, 1.15, 0.2)
    rig.lamp((300, -100, 900), (680, 300, 0), "fff6ea", 900, 380)
    rig.lamp((1000, -200, 700), (760, 300, 0), "e6eeff", 950, 380)
    rig.lamp((420, 260, -500), (690, 260, 0), "ff8a20", 420, 420)


def virs(rig):
    """Consoles drowned in static under a virus warning."""
    rig.camera.data.dof.use_dof = False
    s = canvas(-900)
    x, y = s.x, s.y
    s.color[:] = blend(x, y, [(100, 60, 120, 60, "04080a"), (400, 40, 120, 60, "0a0c0c"), (560, 90, 60, 60, "303236"),
                              (690, 60, 30, 100, "303648"), (780, 70, 60, 110, "5a565a"), (960, 60, 80, 60, "080a0a"),
                              (370, 260, 30, 120, "15171a"), (760, 260, 60, 60, "0c0d10"), (760, 440, 80, 60, "2a2c36"),
                              (860, 560, 120, 40, "0e0f1a"), (560, 620, 60, 30, "0a0a0e")])
    s.color *= (0.7 + 0.6 * s.noise(251, 60, 5))[..., None]
    backdrop(rig, s)
    grey, dark, lilac = linear("b4b4b8"), linear("0b0c0e"), linear("8486c4")

    def static(points, z, quad, seed, tilt=(0, 0), smooth=False):
        s = Sheet(points, plane(z, *tilt, *np.mean(points, 0)), 6, 7, smooth)
        u, v = mapped(s.x, s.y, quad)
        bands = 0.5 + 0.5 * np.sin(v * 27 + 3 * s.noise(seed, 90, 4) + 2 * np.sin(v * 9))
        flecks = s.noise(seed + 1, 15, 4, 2.4)
        fine = s.noise(seed + 2, 5, 2, 1.8)
        dirt = ramp(0.42 * flecks + 0.34 * fine + 0.3 * bands, 0.36, 1.0)
        s.color[:] = linear("f2f5f4") * (1 - 0.9 * dirt[..., None] * np.array((0.94, 0.92, 0.9)))
        blue = ramp(s.noise(seed + 3, 60, 3), 0.55, 0.9) * 0.3
        s.color *= 1 - blue[..., None] * np.array((0.6, 0.3, 0.05))
        s.rough[:] = 0.4
        s.glow[:] = 1
        rig.add(s, "Static", 14, head=False, glow=0.78, matte=True)

    def shell(points, z, color, tilt=(0, 0), bevel=8, seed=260, metal=0.1, rough=0.5, edit=None, name="Console", smooth=False,
              wear=0.1):
        return plate(rig, points, 0, color, bevel, metal, rough, seed, wear, base=plane(z, *tilt, *np.mean(points, 0)[:2]),
                     edit=edit, name=name, smooth=smooth, grime=0.5, scratches=10)

    def keys(points, z, count, quad, seed):
        def edit(s):
            u, v = mapped(s.x, s.y, quad)
            cell = np.minimum((u * count) % 1, 1 - (u * count) % 1)
            row = (v > 0.18) & (v < 0.82) & (u > 0.03) & (u < 0.97)
            s.h += 7 * row * ramp(cell, 0.04, 0.16)
            s.color *= np.where(row, 0.5 + 0.8 * ramp(cell, 0.02, 0.14), 0.45)[..., None]
        shell(points, z, linear("c0c4cc"), (0, 0.4), 4, seed, edit=edit, name="Keys")

    # Far wall: ducts, lit bar, hoses and the upper monitors.
    shell([(520, -10), (640, -10), (640, 60), (560, 72), (522, 40)], -500, linear("26282b"), (0.2, 0))
    shell([(268, 24), (376, 30), (376, 40), (268, 34)], -420, linear("d0d4da"), bevel=3)
    shell([(716, -10), (752, -10), (728, 150), (700, 160)], -420, linear("7c82a8"), (0.5, 0), name="Duct")
    shell([(750, -10), (842, -10), (842, 130), (800, 150), (742, 120)], -430, linear("6c6664"), name="Duct", bevel=30)
    for pts in ([(20, -10), (222, -10), (214, 62), (30, 66)], [(840, -10), (984, -10), (978, 118), (846, 110)]):
        shell(pts, -400, dark)
    static([(52, -10), (196, -10), (194, 44), (54, 48)], -380, [(52, -40), (196, -40), (194, 44), (54, 48)], 271)
    static([(858, -10), (956, -10), (958, 92), (862, 84)], -380, [(858, -20), (956, -20), (958, 92), (862, 84)], 274)
    for a, b, c in (((330, 180), (350, 260), (430, 520)), ((370, 190), (384, 330), (440, 560))):
        rig.tube([(*a, -300), (*b, -290), (*c, -280)], 7, rig.finish((0.03, 0.032, 0.036), 0.2, 0.4), head=False)
    shell([(300, 170), (350, 190), (460, 640), (380, 660)], -330, linear("0d0e10"), name="Bulkhead")
    shell([(344, 190), (378, 186), (392, 212), (364, 218)], -260, linear("55585e"), bevel=3)
    # Far machinery seen between the consoles.
    shell([(655, 110), (850, 110), (850, 520), (640, 520)], -380, linear("08090b"), rough=0.9, name="Bay")
    for n, (yy, w, code) in enumerate(((232, 90, "2c2e34"), (262, 78, "6c7078"), (296, 104, "2a2c30"), (322, 92, "14161a"),
                                       (384, 100, "8890a8"), (408, 96, "24262c"), (432, 104, "9aa0b8"), (460, 110, "30323c"),
                                       (490, 96, "5a5e78"))):
        shell([(768 - w / 1.5, yy), (768 + w / 1.5, yy - 3), (768 + w / 1.5, yy + 16), (768 - w / 1.5, yy + 18)], -350 + n * 5,
              linear(code), (0, 0.4), 6, 280 + n)
    for n in range(7):
        rig.tube([(738 + n * 10, 336, -330), (744 + n * 8, 350, -322), (736 + n * 11, 366, -330)], 4,
                 rig.finish(((0.25, 0.14, 0.04), (0.1, 0.1, 0.12), (0.3, 0.26, 0.2))[n % 3], 0.6, 0.35), head=False)
    # Floor disc and the ribbed base.
    s = Sheet([(560, 600), (640, 566), (760, 548), (900, 548), (1060, 566), (1060, 700), (560, 700)], plane(-330), 5, smooth=True)
    r = np.hypot(s.x - 860, (s.y - 700) * 2.3)
    s.coat(linear("4c4c56"), 0.2, 0.5)
    s.color *= (0.8 + 0.4 * s.noise(291, 50, 5))[..., None]
    for q in (150, 215, 268, 318):
        d = np.abs(r - q)
        s.h -= 4 * (1 - ramp(d, 1, 4))
        s.color *= (1 - 0.6 * (1 - ramp(d, 1, 5)))[..., None]
    rig.add(s, "Floor", 40, head=False)
    s = Sheet([(730, 440), (1060, 440), (1060, 552), (900, 540), (760, 548)], plane(-300), 5)
    s.coat(linear("30345c"), 0.3, 0.45)
    s.h += 9 * np.sin(s.x * 0.19)
    s.color *= (0.35 + 0.65 * (np.sin(s.x * 0.19) > -0.2))[..., None]
    rig.add(s, "Plinth", 40, head=False)

    # Left console.
    shell([(-20, 176), (6, 146), (44, 90), (262, 82), (318, 140), (330, 200), (352, 400), (300, 410), (-20, 420)], -120, grey * 0.16,
          name="Housing", bevel=14)
    shell([(-20, 168), (6, 134), (52, 96), (258, 82), (312, 138), (290, 156), (20, 170)], -96, grey, (0, 0.5), 8, name="Hood")
    shell([(40, 122), (70, 98), (186, 94), (204, 116), (190, 126), (60, 132)], -76, grey * 0.45, (0, 0.4), 5)
    shell([(78, 98), (180, 95), (194, 114), (74, 118)], -70, grey * 1.1, (0, 0.4), 4)
    shell([(10, 176), (270, 160), (298, 350), (282, 372), (16, 412)], -104, dark * 0.3, bevel=12, rough=0.95, metal=0, name="Recess")
    shell([(270, 160), (312, 146), (346, 380), (300, 372)], -92, linear("3a3c42"), (-0.5, 0), 8, name="Cheek")
    static([(28, 214), (58, 192), (222, 184), (240, 192), (258, 340), (40, 370)], -84, [(28, 200), (238, 184), (258, 340), (40, 370)], 301)
    keys([(24, 388), (60, 374), (250, 342), (288, 348), (270, 368), (60, 402), (28, 400)], -70, 7,
         [(50, 372), (268, 340), (280, 366), (56, 402)], 303)
    shell([(-20, 414), (300, 372), (352, 390), (440, 560), (440, 616), (330, 660), (-20, 700)], -110, linear("34363c"), (0, 0.2), 12,
          name="Desk")
    shell([(8, 440), (290, 392), (330, 410), (396, 560), (380, 580), (110, 652), (60, 640)], -92, dark * 0.3, (0.2, 0.2), 14,
          rough=0.95, metal=0, name="Well")
    shell([(262, 420), (300, 402), (380, 548), (318, 572)], -78, linear("1c1f24"), (-0.4, 0), 6, name="Well side")
    static([(62, 516), (100, 488), (236, 460), (254, 466), (312, 574), (100, 636)], -70, [(58, 505), (250, 458), (312, 574), (100, 636)], 305,
           (0, 0.2))
    lip = [(110, 652), (384, 576), (398, 556), (330, 398), (352, 390), (442, 566), (440, 616), (320, 652), (110, 700)]
    shell(lip, -66, lilac, (0, 0.4), 8, 306, 0.25, 0.4, name="Lip")
    shell([(-20, 440), (16, 440), (66, 640), (110, 654), (110, 700), (20, 700)], -70, linear("7c7e98"), (0.3, 0.2), 8, 307, name="Lip")
    # Middle console.
    shell([(352, 120), (366, 76), (440, 60), (560, 64), (616, 78), (672, 136), (680, 340), (450, 350), (424, 160)], -130, grey * 0.18,
          bevel=14, name="Housing")
    shell([(352, 100), (372, 74), (440, 58), (560, 62), (614, 76), (670, 134), (650, 142), (426, 148), (416, 130)], -106, grey * 0.95,
          (0, 0.5), 8, name="Hood")
    shell([(452, 74), (560, 74), (606, 106), (598, 112), (478, 108)], -88, grey * 0.4, (0, 0.4), 4)
    shell([(466, 78), (524, 78), (546, 104), (484, 104)], -82, grey * 1.1, (0, 0.4), 4)
    shell([(352, 104), (416, 132), (440, 340), (430, 500), (408, 400)], -112, linear("222428"), (0.4, 0), 8, name="Cheek")
    shell([(430, 154), (650, 144), (654, 310), (452, 330)], -110, dark * 0.3, bevel=12, rough=0.95, metal=0, name="Recess")
    static([(462, 188), (482, 174), (606, 168), (618, 176), (622, 284), (462, 298)], -92, [(462, 174), (618, 168), (622, 284), (462, 298)], 311)
    keys([(452, 322), (478, 306), (620, 290), (656, 296), (636, 310), (462, 334)], -80, 7, [(470, 304), (640, 288), (644, 310), (462, 334)], 313)
    shell([(440, 350), (668, 316), (700, 350), (760, 480), (840, 440), (870, 440), (868, 490), (700, 548), (490, 604), (456, 580)], -118,
          linear("34363c"), (0, 0.2), 12, name="Desk")
    shell([(448, 366), (660, 330), (690, 352), (740, 478), (724, 494), (500, 544), (470, 530)], -100, dark * 0.3, (0.2, 0.2), 14,
          rough=0.95, metal=0, name="Well")
    static([(465, 404), (488, 390), (612, 370), (630, 376), (672, 488), (506, 520)], -78, [(462, 396), (626, 370), (672, 488), (506, 520)], 315,
           (0, 0.2))
    lip = [(446, 370), (462, 370), (482, 534), (506, 546), (728, 492), (744, 476), (850, 440), (870, 448), (862, 488), (700, 548),
           (490, 604), (458, 586)]
    shell(lip, -72, lilac, (0, 0.4), 8, 316, 0.25, 0.4, name="Lip")
    for a, b, c, d in ((524, 556, 600, 536), (612, 534, 690, 512)):
        shell([(a, b), (c, d), (c + 4, d + 34), (a + 4, b + 34)], -60, lilac * 0.7, (0, 0.4), 4, 317, name="Lip panel")
    # Right console.
    shell([(812, 130), (850, 118), (960, 116), (1060, 140), (1060, 340), (846, 330)], -140, grey * 0.18, bevel=14, name="Housing")
    shell([(812, 134), (850, 120), (962, 116), (1060, 146), (1060, 172), (832, 166)], -116, grey * 0.95, (0, 0.5), 8, name="Hood")
    shell([(870, 124), (958, 122), (984, 142), (880, 146)], -98, grey * 0.5, (0, 0.4), 4)
    shell([(834, 172), (1012, 170), (1022, 304), (850, 318)], -118, dark * 0.3, bevel=12, rough=0.95, metal=0, name="Recess")
    shell([(812, 140), (834, 170), (852, 340), (836, 330)], -110, linear("34363c"), (0.4, 0), 6, name="Cheek")
    static([(860, 204), (876, 196), (974, 194), (982, 202), (988, 290), (868, 296)], -100, [(860, 195), (980, 194), (988, 290), (868, 296)], 321)
    keys([(852, 314), (872, 302), (1000, 290), (1060, 300), (1060, 312), (860, 322)], -86, 6, [(866, 300), (1030, 286), (1036, 312), (860, 322)], 323)
    shell([(846, 340), (1060, 318), (1060, 496), (896, 490), (872, 470)], -126, linear("34363c"), (0, 0.2), 12, name="Desk")
    shell([(856, 352), (1000, 340), (1060, 420), (1060, 450), (896, 460), (878, 440)], -108, dark * 0.3, bevel=12, rough=0.95, metal=0, name="Well")
    static([(872, 368), (888, 362), (980, 356), (996, 362), (1040, 426), (1040, 438), (910, 444), (896, 434)], -86,
           [(870, 362), (990, 356), (1040, 434), (904, 446)], 325, (0, 0.2))
    shell([(858, 356), (872, 362), (894, 444), (912, 456), (1060, 446), (1060, 490), (900, 486), (876, 456)], -78, lilac, (0, 0.4), 8, 326,
          0.25, 0.4, name="Lip")
    # Warning overlay.
    f = canvas(200)
    x, y = f.x, f.y
    light, cover = np.zeros(f.color.shape), np.zeros(x.shape)

    def ink(mask, code, strength):
        m = np.clip(mask, 0, 1) * strength
        light[:] = light * (1 - m[..., None]) + linear(code) * m[..., None]
        cover[:] = cover * (1 - m) + m

    mid, hub = (768, 401), (768, 390)
    centers = [(hub[0] + 60 * sin(a), hub[1] - 60 * cos(a)) for a in (0, tau / 3, -tau / 3)]
    cuts = [(hub[0] + 92 * sin(a), hub[1] - 92 * cos(a)) for a in (0, tau / 3, -tau / 3)]
    lobe = np.maximum.reduce([88 - np.hypot(x - a, y - b) for a, b in centers])
    bite = np.maximum.reduce([61 - np.hypot(x - a, y - b) for a, b in cuts])
    r = np.hypot(x - hub[0], y - hub[1])
    trefoil = np.minimum(np.minimum(lobe, -bite), r - 13)
    spoke = np.minimum.reduce([np.where((x - hub[0]) * sin(a) - (y - hub[1]) * cos(a) > 0,
                                        np.abs((x - hub[0]) * cos(a) + (y - hub[1]) * sin(a)), 99) for a in (0, tau / 3, -tau / 3)])
    trefoil = np.minimum(trefoil, np.where(r < 42, spoke - 4, 99))
    band = np.minimum(11 - np.abs(r - 64), bite - 5)
    ink(ramp(np.maximum(trefoil, band), -0.7, 0.7), "909090", 0.9)
    vee = [(652, 303), (724, 303), (768, 452), (815, 303), (886, 303), (808, 520), (733, 520)]
    d = inside(x, y, vee)
    ink(ramp(d, -0.7, 0.7), "e8bc2c", 0.9)
    ink(ramp(d, -0.7, 0.7) * ramp(np.maximum(trefoil, band), -0.7, 0.7), "d4a41c", 0.55)
    r = np.hypot(x - mid[0], y - mid[1])
    ring = np.minimum.reduce([6.5 - np.abs(r - 177), np.where(np.abs(x - mid[0]) < 60, np.abs(x - mid[0]) - 27, 99),
                              np.where(np.abs(y - mid[1]) < 60, np.abs(y - mid[1]) - 30, 99)])
    ink(ramp(ring, -0.7, 0.7), "e00c10", 0.9)
    # Slanted seven-segment counters.
    step = {"10": 26.6, "11": 31.7, "00": 37.4, "01": 42.0}
    rows = ((24.6, 29, "0101101001001001001011010100100101"), (26.6, 85, "10100100101101110101011010101010"),
            (24.6, 141, "0110101010101110101011001010101010"))
    best = np.full(x.shape, 99.0)
    for px, py, bits in rows:
        for n, bit in enumerate(bits):
            if px > SIZE + 20:
                break
            w, h, lean = 8.2, 18, 3.0
            q = lambda a, b: (px + a * w - b * lean, py + b * h)
            gap = 0.13
            lines = [(q(1, -1 + gap), q(1, -gap)), (q(1, gap), q(1, 1 - gap))]
            if bit == "0":
                lines += [(q(-1, -1 + gap), q(-1, -gap)), (q(-1, gap), q(-1, 1 - gap)), (q(-0.75, -1), q(0.75, -1)), (q(-0.75, 1), q(0.75, 1))]
            else:
                lines = [(q(0.4, -1), q(0.4, -gap)), (q(0.4, gap), q(0.4, 1)), (q(-0.15, -0.9), q(0.4, -1))]
            j0, i0 = f.at(px - 24, py - 28)
            j1, i1 = f.at(px + 24, py + 28)
            box = slice(max(j0, 0), j1), slice(max(i0, 0), i1)
            for line in lines:
                best[box] = np.minimum(best[box], relief.path_distance(x[box], y[box], line))
            px += step.get(bits[n : n + 2], 0)
    ink(ramp(2.1 - best, -0.7, 0.7), "e80808", 0.95)
    light += 0.06 * np.exp(-((best / 5) ** 2))[..., None] * linear("e00000")
    veil(rig, f, light, cover, 200, "Warning")
    rig.lamp((300, -260, 1200), (420, 300, -100), "f2f4ff", 900, 520)
    rig.lamp((1100, 200, 900), (700, 420, -100), "e0e4ff", 260, 420)
    rig.lamp((200, 760, 700), (420, 560, -100), "a8aaff", 150, 420)


SCENES = {
    "nws_hajd": hajd,
    "nws_jake": jake,
    "nws_exil": exil,
    "nws_brix": brix,
    "nws_anna": anna,
    "nws_rory": rory,
    "nws_atkn": atkn,
    "nws_cass": cass,
    "nws_malk": malk,
    "nws_oblu": oblu,
    "nws_lorn": lorn,
    "nws_000": s000,
    "nws_002": s002,
    "nws_040b": s040b,
    "nws_suit": suit,
    "nws_virs": virs,
}


# Rendering


def draw(names, draft):
    """Blender side: linear plates for the host to grade."""
    import bpy

    if bpy.app.version != (3, 3, 1):
        raise RuntimeError("Expected Blender 3.3.1")
    relief.SIZE, relief.CELLS = SIZE, 896 if draft else 1280
    relief.STEP = SIZE / relief.CELLS
    relief.place = place
    (LOCAL / "raw").mkdir(parents=True, exist_ok=True)
    for name in names:
        relief._noise.clear()
        relief.DISTANCE = 4200
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        r, c = scene.render, scene.cycles
        r.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        if not any(device.use for device in prefs.devices):
            raise RuntimeError("Cycles requires an OptiX device")
        c.device = "GPU"
        c.samples = 20 if draft else 64
        c.use_adaptive_sampling = False
        c.use_denoising = True
        c.denoiser = "OPTIX"
        c.max_bounces = 8
        c.transparent_max_bounces = 32
        c.sample_clamp_indirect = 4
        c.seed = 21
        r.resolution_x = r.resolution_y = SIZE
        r.resolution_percentage = 100 if draft else 200
        # Only the rows inside the news window are drawn.
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0, 1, 1 - ROWS / SIZE, 1
        r.use_stamp = False
        r.image_settings.file_format = "OPEN_EXR"
        r.image_settings.color_mode = "RGB"
        r.image_settings.color_depth = "16"
        rig = Rig(scene)
        SCENES[name](rig)
        path = LOCAL / "raw" / f"{name}.exr"
        r.filepath = str(path)
        if "FINISHED" not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(name)
        image = bpy.data.images.load(str(path))
        image.colorspace_settings.name = "Linear"
        w, h = image.size
        pixels = np.empty(w * h * image.channels, np.float32)
        image.pixels.foreach_get(pixels)
        np.save(path.with_suffix(".npy"), pixels.reshape(h, w, -1)[::-1, :, :3])


def soften(a, radius):
    """Three box passes on a linear picture, close to a gaussian."""
    n = max(1, int(radius))
    for _ in range(3):
        for axis in (0, 1):
            pad = [(0, 0)] * 3
            pad[axis] = (n + 1, n)
            c = np.cumsum(np.pad(a, pad, "edge"), axis)
            ends = np.arange(a.shape[axis])
            a = (np.take(c, ends + 2 * n + 1, axis) - np.take(c, ends, axis)) / (2 * n + 1)
    return a


GRADE = {
    "nws_exil": {"film": mugshot},
    "nws_002": {"bloom": 0.45},
    "nws_suit": {"bloom": 0.6},
    "nws_040b": {"bloom": 0.7},
    "nws_virs": {"bloom": 0.4},
}


def finish(name, target):
    """Host side: supersampled average, bloom, a soft highlight shoulder and the window."""
    from PIL import Image

    a = np.load(LOCAL / "raw" / f"{name}.npy").astype(float)
    a = np.clip(np.nan_to_num(a), 0, 12)
    if a.shape[1] == 2 * SIZE:
        a = a.reshape(ROWS, 2, SIZE, 2, 3).mean((1, 3))
    grade = GRADE.get(name, {})
    hot = np.clip(a - 0.75, 0, 3)
    for radius, gain in ((4, 0.2), (16, 0.14)):
        a = a + grade.get("bloom", 1) * gain * soften(hot, radius)
    e = np.where(a <= 0.0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055)
    knee = 0.78
    e = np.where(e > knee, knee + (1 - knee) * (1 - np.exp(-(e - knee) / (1 - knee))), e)
    if "film" in grade:
        e = grade["film"](e)
    grain = np.random.default_rng(7).normal(0, 0.0045, (ROWS, SIZE, 1))
    full = np.zeros((SIZE, SIZE, 3))
    full[:ROWS] = e + grain
    full[ROWS : ROWS + GUTTER] = full[ROWS - 1]
    image = Image.fromarray((np.clip(full, 0, 1) * 255 + 0.5).astype(np.uint8))
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, optimize=True)


def render(names, draft):
    from tools.probe import blender_path

    for name in names:
        subprocess.run(
            [str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1",
             "-P", str(Path(__file__)), "--", name, *(["--draft"] if draft else [])],
            check=True, stdout=subprocess.DEVNULL,
        )
        finish(name, (LOCAL / "draft" if draft else OUT) / f"{name}.png")
        print(name, flush=True)


# Retail identity and the private review sheet


def retail(archive):
    from PIL import Image
    from tachyon.archive import Region, directory

    with archive.open("rb") as stream:
        entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))[1]
        for name in STEMS:
            entry = entries[name.upper() + ".PCX"]
            with Image.open(BytesIO(entry.read(0, entry.size))) as image:
                if image.mode != "P" or image.size != (256, 256):
                    raise ValueError(entry.name)
                yield name, image


def draw_key(image):
    """FNV-1a of the level-zero upload as little-endian ARGB1555, index zero clear."""
    palette = np.array(image.getpalette(), np.uint16).reshape(-1, 3)
    r, g, b = (palette >> 3).T
    words = 0x8000 | (r << 10) | (g << 5) | b
    words[0] = 0
    tag = 14695981039346656037
    for byte in words[np.asarray(image)].astype("<u2").tobytes():
        tag = ((tag ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return tag


def key_header(archive):
    tags = {name: draw_key(image) for name, image in retail(archive)}
    if len(set(tags.values())) != len(STEMS):
        raise ValueError("News key collision")
    lines = [
        "// Generated by tools.studio.tns_news_story keys --archive PATH.",
        "// FNV-1a of 256x256 little-endian ARGB1555, index zero clear.",
        "// The window samples 256x161 texels, rows 0 to 643 of each 1024x1024 plate.",
        "#pragma once",
        "#include <cstdint>",
        "",
        "namespace tns_news_story_keys {",
        "struct Story { const char* stem; std::uint64_t tag; };",
        "constexpr Story stories[] = {",
    ]
    lines.extend(f'    {{"{name.upper()}", 0x{tag:016x}ULL}},' for name, tag in tags.items())
    lines.extend(["};", "} // namespace tns_news_story_keys", ""])
    return "\n".join(lines)


def compare(archive):
    from PIL import Image, ImageDraw, ImageFont

    page = Image.new("RGB", (4 * 1024 + 5 * 24, 8 * 1076 + 24), (24, 26, 30))
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(26)
    for j, (name, old) in enumerate(retail(archive)):
        x, y = 24 + 2096 * (j % 2), 16 + 1076 * (j // 2)
        pen.text((x, y), f"{name.upper()}    Original    256 x 256", (240, 180, 90), font)
        pen.text((x + 1036, y), f"{name.upper()}    Faithful    1024 x 1024", (120, 235, 140), font)
        page.paste(old.convert("RGB").resize((1024, 1024), Image.NEAREST), (x, y + 38))
        with Image.open(OUT / f"{name}.png") as new:
            page.paste(new, (x + 1036, y + 38))
    LOCAL.mkdir(parents=True, exist_ok=True)
    page.save(LOCAL / "wave13g_tns_story_compare.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("render")
    make.add_argument("names", nargs="+", choices=("all", *STEMS))
    make.add_argument("--draft", action="store_true")
    for command in ("keys", "compare"):
        commands.add_parser(command).add_argument("--archive", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "render":
        render(list(STEMS) if "all" in args.names else args.names, args.draft)
    elif args.command == "keys":
        HEADER.write_text(key_header(args.archive), encoding="ascii", newline="\n")
    else:
        compare(args.archive)


if __name__ == "__main__":
    if "--factory-startup" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1 :]
        draw([name for name in rest if name != "--draft"], "--draft" in rest)
    else:
        main()
