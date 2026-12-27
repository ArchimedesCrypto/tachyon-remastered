"""Relief-shaded figure painter for original Renaissance fresco studies.

Everything is drawn from joint positions, cloth outlines and noise. No photograph,
reproduction or retail pixel is read. Requires NumPy, SciPy and Pillow on the host.
Coordinates are metres, x right and y down, inside an upright picture.
"""

from math import atan2, ceil, cos, hypot, pi, sin

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

LIGHT = np.array([-0.50, -0.58, 0.64])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


def ramp(*codes):
    return np.array([[int(c[i : i + 2], 16) / 255 for i in (0, 2, 4)] for c in codes], np.float32)


# Shadow, half tone, local color, light. Several change hue between shadow and
# light, the "cangiante" modelling used across the original ceiling.
SKIN = ramp("513021", "a06d4b", "d7a981", "f7e0c2")
FAIR = ramp("6b4334", "ba8668", "e6c09e", "fdecd2")
TAN = ramp("402619", "82553a", "bb8762", "e8c39d")
GREEN = ramp("2a4437", "5c8060", "a3b886", "eceabb")
ORANGE = ramp("68301c", "b8623a", "e29f5e", "fae2a9")
ROSE = ramp("57405a", "a0788b", "d5aeac", "f8e4d8")
BLUE = ramp("253558", "4f6d9b", "8fadcb", "e3ebea")
RED = ramp("4d1e1b", "98402f", "cd7557", "f5cba4")
GOLD = ramp("66461c", "b18c40", "dfc67c", "fbf2cb")
LINEN = ramp("66636c", "aba7a7", "dcd8cd", "fdf9ec")
SLATE = ramp("2c3440", "5c6d7c", "96a9ae", "dbe4de")
BRONZE = ramp("26150b", "67401b", "b77f38", "f7d98c")
STONE = ramp("5f5748", "a0967f", "d2c8af", "f6efdc")
GILT = ramp("4a2a0a", "a9741f", "e2b144", "fff0a8")
GREY_HAIR = ramp("4c4a4a", "8d8986", "c6c1b8", "f2eee2")
BROWN_HAIR = ramp("20100a", "4f2d18", "835330", "bb8a58")
FAIR_HAIR = ramp("50300f", "95672a", "cb9b4e", "f1d28d")


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def noise(shape, cell, seed, octaves=3):
    """Smooth value noise with unit variance, independent of the canvas size limits."""
    rng = np.random.default_rng(seed)
    total = np.zeros(shape, np.float32)
    for octave in range(octaves):
        step = max(1.0, cell / 2**octave)
        grid = rng.normal(0, 1, (ceil(shape[0] / step) + 4, ceil(shape[1] / step) + 4)).astype(np.float32)
        ys = np.arange(shape[0], dtype=np.float32) / step + 1
        xs = np.arange(shape[1], dtype=np.float32) / step + 1
        layer = ndimage.map_coordinates(
            grid, np.broadcast_arrays(ys[:, None], xs[None, :]), order=3, mode="nearest"
        )
        total += ndimage.gaussian_filter(layer, step * 0.22) * 0.55**octave
    return total / (total.std() + 1e-6)


def tones(value, palette):
    stops = (0.0, 0.36, 0.68, 1.0)
    return np.stack([np.interp(value, stops, palette[:, i]) for i in range(3)], -1).astype(np.float32)


def spline(points, closed=True, steps=9):
    """Catmull-Rom interpolation of a cloth outline."""
    p = np.asarray(points, float)
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        if closed:
            a, b, c, d = p[(i - 1) % n], p[i], p[(i + 1) % n], p[(i + 2) % n]
        else:
            a, b, c, d = p[max(i - 1, 0)], p[i], p[i + 1], p[min(i + 2, n - 1)]
        for t in np.arange(steps) / steps:
            out.append(
                0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3)
            )
    if not closed:
        out.append(p[-1])
    return np.array(out)


class Picture:
    """One upright picture. Shapes are composited back to front."""

    def __init__(self, width, height, ppm, fill=(0.8, 0.77, 0.68)):
        self.ppm = ppm
        self.w, self.h = width, height
        self.rgb = np.empty((round(height * ppm), round(width * ppm), 3), np.float32)
        self.rgb[:] = fill
        self.seed = 1

    # Compositing -----------------------------------------------------------
    def window(self, x0, y0, x1, y1):
        H, W, _ = self.rgb.shape
        c0, c1 = max(0, int(x0 * self.ppm)), min(W, int(x1 * self.ppm) + 2)
        r0, r1 = max(0, int(y0 * self.ppm)), min(H, int(y1 * self.ppm) + 2)
        if c1 - c0 < 3 or r1 - r0 < 3:
            return None
        X, Y = np.meshgrid(
            (np.arange(c0, c1, dtype=np.float32) + 0.5) / self.ppm,
            (np.arange(r0, r1, dtype=np.float32) + 0.5) / self.ppm,
        )
        return (slice(r0, r1), slice(c0, c1)), X, Y

    def over(self, area, color, alpha):
        self.rgb[area] += (color - self.rgb[area]) * alpha[..., None]

    def shadow(self, area, alpha, reach, strength=0.45):
        """A soft cast shadow, kept within the shape's padded window."""
        dx = reach * self.ppm
        soft = ndimage.gaussian_filter(ndimage.shift(alpha, (dx * 0.9, dx * 0.75), order=1), max(0.7, dx * 0.55))
        self.rgb[area] *= 1 - (strength * soft * (1 - alpha))[..., None] * np.array([0.82, 0.92, 1.0])

    def model(self, area, height, alpha, palette, contour=0.5, gain=1.0, grain=0.03):
        """Turn a height field into painted tones with a dark contour and reflected light."""
        gy, gx = np.gradient(height * self.ppm * gain)
        size = np.sqrt(gx * gx + gy * gy + 1)
        lit = (-gx * LIGHT[0] - gy * LIGHT[1] + LIGHT[2]) / size
        bounce = np.clip((gx * LIGHT[0] + gy * LIGHT[1]) / size - 0.45, 0, 1) * 0.28
        value = np.clip(0.17 + 0.86 * np.clip(lit, 0, 1) ** 1.12 + bounce, 0, 1)
        self.seed += 1
        value = value + grain * noise(value.shape, max(2.0, self.ppm * 0.07), self.seed, 2)
        color = tones(np.clip(value, 0, 1), palette)
        if np.any(contour):
            inner = ndimage.gaussian_filter(alpha, max(0.6, self.ppm * 0.022))
            edge = np.clip(1.75 * (1 - inner), 0, 1) * alpha
            ink = (contour * edge)[..., None]
            color = color * (1 - ink) + palette[0] * 0.55 * ink
        self.over(area, color, alpha)

    def folds(self, X, Y, anchors, wave, seed):
        """Ridges radiating from gathering points, broken up by a slow warp."""
        warp = noise(X.shape, max(4, self.ppm * 0.62 * wave), seed, 2)
        ridges = np.zeros_like(X)
        weight = np.zeros_like(X) + 1e-5
        for ax, ay, count, strength in anchors:
            rho = np.hypot(X - ax, Y - ay)
            theta = np.arctan2(Y - ay, X - ax)
            # Long tubes of cloth, uneven in width, that split as they travel outward.
            phase = theta * count + warp * 0.55 + np.sin(theta * 3.1 + ax) * 1.4
            broad = (1 - np.abs(np.sin(phase / 2))) ** 0.8
            fine = (1 - np.abs(np.sin(phase * 1.13 + 1.1 + warp * 0.5))) ** 1.6
            near = strength / (rho + 0.4 * wave)
            ridges += (broad + 0.42 * fine * smooth(rho / wave - 0.6)) * smooth(rho / (0.95 * wave)) * near
            weight += near
        return ridges / weight

    # Volumes ---------------------------------------------------------------
    def volume(self, chain, palette, blend=0.10, bumps=(), contour=0.5, shade=0.16, gain=1.0,
               joint=None, anchors=(), wave=1.0, depth=0.1):
        """Smooth union of tapering capsules (x, y, r) pairs, with muscle bumps."""
        pad = 0.25 + shade * 2.2
        xs = [v for a, b in chain for v in (a[0] - a[2], a[0] + a[2], b[0] - b[2], b[0] + b[2])]
        ys = [v for a, b in chain for v in (a[1] - a[2], a[1] + a[2], b[1] - b[2], b[1] + b[2])]
        found = self.window(min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)
        if not found:
            return
        area, X, Y = found
        total = np.zeros_like(X)
        radius = np.zeros_like(X)
        k = blend
        for (ax, ay, ar), (bx, by, br) in chain:
            dx, dy = bx - ax, by - ay
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
            r = ar + (br - ar) * t
            d = np.hypot(X - ax - t * dx, Y - ay - t * dy) - r
            w = np.exp(np.clip(-d / k, -60, 60))
            total += w
            radius += w * r
        radius = np.maximum(radius / np.maximum(total, 1e-20), 1e-3)
        field = -k * np.log(np.maximum(total, 1e-26))
        q = np.clip(1 + field / radius, 0, 1)
        height = radius * np.sqrt(np.clip(1 - q * q, 0, 1)) * 0.92
        for bx, by, along, sx, sy, amount in bumps:
            c, s = cos(along), sin(along)
            u = ((X - bx) * c + (Y - by) * s) / sx
            v = (-(X - bx) * s + (Y - by) * c) / sy
            height = height + amount * np.exp(-(u * u + v * v))
        if anchors:
            self.seed += 2
            height = ndimage.gaussian_filter(
                height + depth * 2.4 * self.folds(X, Y, anchors, wave, self.seed), max(0.5, self.ppm * 0.012)
            )
        alpha = np.clip(0.5 - field * self.ppm, 0, 1)
        if joint:
            # Let a limb grow out of the trunk instead of ending in a drawn cap.
            jx, jy, jr = joint
            open_ = smooth(np.hypot(X - jx, Y - jy) / jr - 0.45)
            contour = contour * open_
            alpha = alpha * (0.25 + 0.75 * smooth(np.hypot(X - jx, Y - jy) / jr * 1.5))
        if shade:
            self.shadow(area, alpha, shade)
        self.model(area, height, alpha, palette, contour, gain)

    def mask(self, outline, pad=0.3):
        o = np.asarray(outline, float)
        found = self.window(*(o.min(0) - pad), *(o.max(0) + pad))
        if not found:
            return None
        area, X, Y = found
        image = Image.new("L", (X.shape[1], X.shape[0]))
        # PIL uses integer pixel centers.
        pts = [((x * self.ppm) - area[1].start - 0.5, (y * self.ppm) - area[0].start - 0.5) for x, y in o]
        ImageDraw.Draw(image).polygon(pts, fill=255)
        alpha = ndimage.gaussian_filter(np.asarray(image, np.float32) / 255, 0.7)
        return area, X, Y, alpha

    def cloth(self, outline, palette, anchors=(), round_=0.35, depth=0.10, wave=1.0, shade=0.16,
              contour=0.5, curve=True):
        """A garment. Folds radiate from each anchor (x, y, folds per turn, weight)."""
        found = self.mask(spline(outline) if curve else outline, 0.3 + shade * 2)
        if not found:
            return
        area, X, Y, alpha = found
        inside = ndimage.distance_transform_edt(alpha > 0.5) / self.ppm
        q = 1 - np.clip(inside / round_, 0, 1)
        height = round_ * 0.8 * np.sqrt(np.clip(1 - q * q, 0, 1))
        self.seed += 3
        if anchors:
            height = height + depth * 2.6 * self.folds(X, Y, anchors, wave, self.seed)
        height = height + depth * 0.26 * noise(X.shape, max(3, self.ppm * 0.55 * wave), self.seed + 1, 1)
        height = ndimage.gaussian_filter(height, max(0.5, self.ppm * 0.012))
        if shade:
            self.shadow(area, alpha, shade)
        self.model(area, height, alpha, palette, contour)

    def flat(self, outline, color, opacity=1.0, curve=False, soften=0.0):
        found = self.mask(spline(outline) if curve else outline, 0.2 + soften * 3)
        if found:
            area, _, _, alpha = found
            if soften:
                alpha = ndimage.gaussian_filter(alpha, soften * self.ppm)
            self.over(area, np.asarray(color, np.float32), alpha * opacity)

    def stroke(self, points, width, color, opacity=1.0):
        """Tapered brush strokes, a list of points, drawn with short capsules."""
        p = np.asarray(points, float)
        found = self.window(*(p.min(0) - width), *(p.max(0) + width))
        if not found:
            return
        area, X, Y = found
        best = np.full_like(X, 1e3)
        for i, (a, b) in enumerate(zip(p, p[1:])):
            d = b - a
            t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (d @ d + 1e-9), 0, 1)
            best = np.minimum(best, np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]))
        self.over(area, np.asarray(color, np.float32), np.clip(0.5 + (width / 2 - best) * self.ppm, 0, 1) * opacity)

    def text(self, label, x, y, height, color):
        """Centered capitals from the free DejaVu face shipped with Pillow, else its default."""
        for name in ("timesbd.ttf", "DejaVuSerif-Bold.ttf"):
            try:
                font = ImageFont.truetype(name, max(6, round(height * self.ppm)))
                break
            except OSError:
                font = ImageFont.load_default()
        box = font.getbbox(label)
        image = Image.new("L", (box[2] + 4, box[3] + 4))
        ImageDraw.Draw(image).text((1, 1), label, fill=255, font=font)
        ink = np.asarray(image, np.float32) / 255
        r = round(y * self.ppm - ink.shape[0] / 2)
        c = round(x * self.ppm - ink.shape[1] / 2)
        area = (slice(r, r + ink.shape[0]), slice(c, c + ink.shape[1]))
        if r >= 0 and c >= 0 and self.rgb[area].shape[:2] == ink.shape:
            self.over(area, np.asarray(color, np.float32), ink)

    def wash(self, amount, cell, seed, tint=(1, 1, 1)):
        field = noise(self.rgb.shape[:2], cell * self.ppm, seed)
        self.rgb *= 1 + amount * field[..., None] * np.asarray(tint, np.float32)

    # Trompe-l'oeil architecture --------------------------------------------
    def block(self, x0, y0, x1, y1, tone=0.72, palette=STONE):
        found = self.window(x0, y0, x1, y1)
        if not found:
            return
        area, X, Y = found
        alpha = (
            np.clip((X - x0) * self.ppm + 0.5, 0, 1) * np.clip((x1 - X) * self.ppm + 0.5, 0, 1)
            * np.clip((Y - y0) * self.ppm + 0.5, 0, 1) * np.clip((y1 - Y) * self.ppm + 0.5, 0, 1)
        )
        self.seed += 1
        value = tone + 0.022 * noise(X.shape, 0.5 * self.ppm, self.seed) + 0.012 * noise(X.shape, 2, self.seed + 9, 1)
        self.over(area, tones(value, palette), alpha)

    def molding(self, x0, y0, x1, y1, profile, palette=STONE):
        """Bands running along the longer side. Profile is (width share, tone) from the top or left."""
        across = (x1 - x0) >= (y1 - y0)
        total = sum(w for w, _ in profile)
        cursor = 0.0
        for share, tone in profile:
            a, b = cursor / total, (cursor + share) / total
            cursor += share
            if across:
                self.block(x0, y0 + a * (y1 - y0), x1, y0 + b * (y1 - y0), tone, palette)
            else:
                self.block(x0 + a * (x1 - x0), y0, x0 + b * (x1 - x0), y1, tone, palette)

    def frame(self, x0, y0, x1, y1, width, palette=STONE):
        """A mitred moulding lit from the upper left."""
        for i, (share, up, down) in enumerate(((0.0, 0.93, 0.42), (0.28, 0.62, 0.70), (0.5, 0.34, 0.95), (0.76, 0.80, 0.52))):
            a = width * share
            b = width * (0.28, 0.5, 0.76, 1.0)[i]
            for quad, tone in (
                (((x0 + a, y0 + a), (x1 - a, y0 + a), (x1 - b, y0 + b), (x0 + b, y0 + b)), up),
                (((x0 + a, y0 + a), (x0 + b, y0 + b), (x0 + b, y1 - b), (x0 + a, y1 - a)), up - 0.05),
                (((x0 + a, y1 - a), (x0 + b, y1 - b), (x1 - b, y1 - b), (x1 - a, y1 - a)), down),
                (((x1 - a, y0 + a), (x1 - a, y1 - a), (x1 - b, y1 - b), (x1 - b, y0 + b)), down + 0.05),
            ):
                self.flat(quad, tones(np.array(tone), palette))

    def band(self, points, width, palette=STONE):
        """A moulding along an open or closed polyline, used by triangular spandrels."""
        p = [np.asarray(q, float) for q in points]
        for share, thick, tone in ((0, 1.0, 0.42), (0, 0.82, 0.86), (0, 0.5, 0.40), (0, 0.30, 0.95)):
            self.stroke(p, width * thick, tones(np.array(tone), palette))


# Figures ------------------------------------------------------------------------
class Figure:
    """A posed body in head units. Joints use the picture axes, before rotation."""

    def __init__(self, picture, x, y, unit, flip=False, turn=0.0):
        self.p, self.x, self.y, self.u = picture, x, y, unit
        self.flip = -1 if flip else 1
        self.turn = turn

    def at(self, q):
        x, y = q[0] * self.flip, q[1]
        c, s = cos(self.turn), sin(self.turn)
        return self.x + self.u * (x * c - y * s), self.y + self.u * (x * s + y * c)

    def limb(self, joints, radii, palette, swell=(), **options):
        u = self.u
        points = [(*self.at(j), r * u) for j, r in zip(joints, radii)]
        chain = []
        for i, (a, b) in enumerate(zip(points, points[1:])):
            bulge = swell[i] if i < len(swell) else 0
            if bulge:
                f = 0.42
                m = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, bulge * u)
                chain += [(a, m), (m, b)]
            else:
                chain.append((a, b))
        bumps = []
        for a, b in chain:
            # A long muscle ridge along each segment catches the raking light.
            angle = atan2(b[1] - a[1], b[0] - a[0])
            length = hypot(b[0] - a[0], b[1] - a[1])
            r = (a[2] + b[2]) / 2
            nx, ny = -sin(angle), cos(angle)
            if nx * LIGHT[0] + ny * LIGHT[1] > 0:
                nx, ny = -nx, -ny
            bumps.append(
                ((a[0] + b[0]) / 2 + nx * r * 0.34, (a[1] + b[1]) / 2 + ny * r * 0.34, angle,
                 length * 0.40 + 1e-3, r * 0.30, r * 0.20)
            )
        options.setdefault("blend", 0.075 * u)
        options.setdefault("shade", 0.10 * u)
        if options.get("muscle", True):
            options["joint"] = (points[0][0], points[0][1], radii[0] * u * 1.15)
        self.p.volume(chain, palette, bumps=bumps if options.pop("muscle", True) else (), **options)

    def arm(self, shoulder, elbow, hand, palette, point=None, bulk=1.0):
        b = bulk
        ex, ey = hand[0] - elbow[0], hand[1] - elbow[1]
        n = hypot(ex, ey) or 1
        tip = point or (hand[0] + ex / n * 0.42, hand[1] + ey / n * 0.42)
        self.limb([shoulder, elbow, hand], [0.33 * b, 0.20 * b, 0.125 * b], palette, (0.30 * b, 0.235 * b))
        self.hand(hand, tip, palette)

    def hand(self, wrist, tip, palette):
        w, t = np.array(wrist, float), np.array(tip, float)
        d = (t - w) / (np.linalg.norm(t - w) + 1e-6)
        side = np.array([-d[1], d[0]])
        length = np.linalg.norm(t - w)
        palm = w + d * length * 0.45
        joints = [(w, 0.12, palm, 0.15)]
        for k, spread in enumerate((-0.75, -0.25, 0.25, 0.72)):
            base = palm + side * spread * 0.13
            end = w + d * length * (1.12 - 0.12 * abs(spread + 0.2)) + side * spread * 0.22
            joints.append((base, 0.062, end, 0.040))
        thumb = palm - side * 0.05
        joints.append((thumb, 0.065, palm + d * 0.16 - side * 0.27, 0.042))
        chain = [((*self.at(a), r * self.u), (*self.at(b), s * self.u)) for a, r, b, s in joints]
        self.p.volume(chain, palette, blend=0.022 * self.u, shade=0.05 * self.u)

    def leg(self, hip, knee, ankle, palette, toe=None, bulk=1.0):
        b = bulk
        dx, dy = ankle[0] - knee[0], ankle[1] - knee[1]
        n = hypot(dx, dy) or 1
        toe = toe or (ankle[0] + dx / n * 0.2 + 0.55, ankle[1] + dy / n * 0.2)
        heel = (ankle[0] + (ankle[0] - toe[0]) * 0.18 + dx / n * 0.13, ankle[1] + (ankle[1] - toe[1]) * 0.18 + dy / n * 0.13)
        self.limb([heel, toe], [0.15 * b, 0.085 * b], palette, muscle=False)
        self.limb([hip, knee, ankle], [0.47 * b, 0.285 * b, 0.145 * b], palette, (0.45 * b, 0.325 * b))

    def torso(self, neck, chest, pelvis, palette, wide=1.0, back=False, female=False, cloth=False):
        u = self.u
        n, c, p = (np.array(self.at(q)) for q in (neck, chest, pelvis))
        axis = (p - n) / (np.linalg.norm(p - n) + 1e-6)
        side = np.array([-axis[1], axis[0]])
        waist = c + (p - c) * 0.55
        cw = 0.62 * wide * u
        ww = (0.44 if female else 0.50) * wide * u
        pw = (0.60 if female else 0.53) * wide * u
        sh = 0.40 * wide * u

        def pt(v, r):
            return (v[0], v[1], r)

        shoulder = n + axis * 0.42 * u
        chain = [
            (pt(n - axis * 0.22 * u, 0.25 * u), pt(shoulder, 0.34 * u)),
            (pt(shoulder - side * sh, 0.28 * u), pt(shoulder + side * sh, 0.28 * u)),
            (pt(shoulder - side * sh * 0.55, 0.40 * u), pt(c, cw)),
            (pt(shoulder + side * sh * 0.55, 0.40 * u), pt(c, cw)),
            (pt(c, cw), pt(waist, ww)),
            (pt(waist, ww), pt(p, pw)),
        ]
        ang = atan2(axis[1], axis[0])
        length = np.linalg.norm(p - n)
        bumps = []

        def bump(along, across, sx, sy, amount, tilt=0.0):
            q = n + axis * along * length + side * across * u
            bumps.append((q[0], q[1], ang + tilt, sx * u, sy * u, amount * u))

        if not cloth:
            if back:
                bump(0.45, 0, 1.1, 0.055, -0.12)
                for s in (-1, 1):
                    bump(0.33, 0.30 * s * wide, 0.34, 0.17, 0.13, 0.45 * s)
                    bump(0.62, 0.20 * s * wide, 0.48, 0.13, 0.10)
                    bump(0.93, 0.24 * s * wide, 0.25, 0.23, 0.15)
            elif female:
                for s in (-1, 1):
                    bump(0.42, 0.27 * s * wide, 0.21, 0.20, 0.20)
                bump(0.80, 0, 0.42, 0.33, 0.08)
                bump(0.80, 0, 0.05, 0.04, -0.09)
            else:
                bump(0.36, 0, 0.30, 0.045, -0.10)
                bump(0.68, 0, 0.55, 0.04, -0.08)
                for s in (-1, 1):
                    bump(0.35, 0.29 * s * wide, 0.20, 0.27, 0.17)
                    bump(0.475, 0.28 * s * wide, 0.045, 0.27, -0.10, -0.2 * s)
                    for along in (0.55, 0.66, 0.78):
                        bump(along, 0.135 * s, 0.10, 0.105, 0.075)
                    for i in range(3):
                        bump(0.50 + 0.07 * i, 0.44 * s * wide, 0.06, 0.12, 0.055, 0.6 * s)
                    bump(0.93, 0.30 * s * wide, 0.07, 0.22, -0.07, -0.55 * s)
                bump(0.80, 0, 0.045, 0.035, -0.09)
        anchors = ()
        if cloth:
            left, right, hip = shoulder - side * sh, shoulder + side * sh, p + side * 0.35 * u
            anchors = [(*(left - side * 0.3 * u - axis * 0.2 * u), 11, 1.0), (*(right + side * 0.3 * u - axis * 0.2 * u), 10, 0.9),
                       (*(hip + side * 0.35 * u + axis * 0.2 * u), 12, 1.1)]
        self.p.volume(chain, palette, blend=0.11 * u, bumps=bumps, shade=0.12 * u, anchors=anchors, wave=u,
                      depth=0.075 * u)

    def head(self, center, look=0.0, tilt=0.0, hair=BROWN_HAIR, beard=None, palette=SKIN, veil=None,
             size=1.0, bald=False, away=False, long=False):
        """look runs from -1 (left) to 1 (right). tilt rotates the crown clockwise."""
        p, u = self.p, self.u * size
        x, y = self.at(center)
        look *= self.flip
        angle = tilt * self.flip + self.turn
        c, s = cos(angle), sin(angle)

        def at(a, b):
            a, b = a * u, b * u
            return x + a * c - b * s, y + a * s + b * c

        def dab(a, b, r, A=None, B=None, R=None, pal=palette, **o):
            q = (*at(a, b), r * u)
            z = (*at(A if A is not None else a, B if B is not None else b + 0.001), (R or r) * u)
            o.setdefault("blend", 0.05 * u)
            o.setdefault("shade", 0)
            p.volume([(q, z)], pal, **o)

        if long or veil is not None:
            dab(-look * 0.16, -0.05, 0.47, -look * 0.26, 0.62, 0.36, veil if veil is not None else hair, shade=0.08 * u,
                anchors=[(*at(0, -1.6), 34, 1)], wave=0.5 * u, depth=0.09 * u)
        crown = (*at(-look * 0.07, -0.10), 0.42 * u)
        chin = (*at(look * 0.13, 0.33), 0.20 * u)
        jaw = (*at(look * 0.07, 0.13), 0.33 * u)
        fx = look * 0.17
        bumps = [
            (*at(fx, 0.10), angle + pi / 2, 0.17 * u, 0.050 * u, 0.12 * u),
            (*at(fx, 0.17), angle, 0.075 * u, 0.055 * u, 0.06 * u),
            (*at(fx - 0.145, 0.035), angle, 0.095 * u, 0.058 * u, -0.10 * u),
            (*at(fx + 0.145, 0.035), angle, 0.095 * u, 0.058 * u, -0.10 * u),
            (*at(fx, -0.045), angle, 0.24 * u, 0.045 * u, 0.05 * u),
            (*at(fx - 0.19, 0.18), angle, 0.10 * u, 0.09 * u, 0.045 * u),
            (*at(fx + 0.19, 0.18), angle, 0.10 * u, 0.09 * u, 0.045 * u),
            (*at(fx * 0.95, 0.38), angle, 0.09 * u, 0.06 * u, 0.05 * u),
        ]
        p.volume([(crown, jaw), (jaw, chin)], hair if away else palette, blend=0.06 * u,
                 bumps=() if away else bumps, shade=0.10 * u)
        if not away:
            dark = np.array([0.17, 0.08, 0.05])
            for side in (-1, 1):
                ex = fx + side * (0.145 - 0.03 * abs(look))
                if abs(ex) > 0.40:
                    continue
                p.stroke([at(ex - 0.075, 0.04), at(ex + 0.07, 0.035)], 0.045 * u, (0.90, 0.84, 0.74), 0.5)
                p.stroke([at(ex + look * 0.03 - 0.018, 0.04), at(ex + look * 0.03 + 0.018, 0.04)], 0.048 * u, dark, 0.8)
                p.stroke([at(ex - 0.095, 0.018), at(ex, -0.012), at(ex + 0.09, 0.018)], 0.024 * u, dark, 0.7)
                p.stroke([at(ex - 0.10, -0.065), at(ex + 0.01, -0.095), at(ex + 0.10, -0.06)], 0.030 * u, hair[1] * 0.7, 0.5)
            shade = 1 if look <= 0.2 else -1
            p.stroke([at(fx + 0.055 * shade, 0.05), at(fx + 0.062 * shade, 0.19)], 0.026 * u, palette[0], 0.45)
            p.stroke([at(fx - 0.045, 0.215), at(fx + 0.045, 0.215)], 0.030 * u, palette[0] * 0.8, 0.75)
            p.stroke([at(fx - 0.09, 0.292), at(fx, 0.283), at(fx + 0.09, 0.292)], 0.036 * u, (0.50, 0.17, 0.12), 0.85)
            p.stroke([at(fx - 0.05, 0.322), at(fx + 0.05, 0.322)], 0.026 * u, palette[3], 0.35)
        rng = np.random.default_rng(int(abs(x * 97 + y * 131)) + 7)

        def lock(a, b, r, A, B, R):
            return (*at(a, b), r * u), (*at(A, B), R * u)

        if beard is not None:
            strands = []
            for _ in range(30):
                a = rng.uniform(-0.28, 0.28)
                b = 0.24 + 0.17 * (1 - (a / 0.28) ** 2) + rng.uniform(0, 0.08)
                drop = rng.uniform(0.16, 0.42) * (1.1 - abs(a) * 2)
                strands.append(lock(a + look * 0.12, b, 0.075, a * 0.7 + look * 0.18 + rng.uniform(-0.06, 0.06), b + drop, 0.026))
            for side in (-1, 1):
                strands.append(lock(fx + side * 0.03, 0.245, 0.035, fx + side * 0.15, 0.33, 0.03))
            p.volume(strands, beard, blend=0.014 * u, shade=0.05 * u, contour=0.4)
            p.stroke([at(fx - 0.06, 0.300), at(fx + 0.06, 0.300)], 0.034 * u, (0.42, 0.14, 0.10), 0.8)
        if veil is None and not bald:
            curls = []
            for i in range(90):
                t = rng.uniform(-1, 1) * 1.9
                r = rng.uniform(0.26, 0.47)
                a, b = r * sin(t) - look * 0.12, -0.13 - r * cos(t)
                if away:
                    a, b = rng.uniform(-0.38, 0.38), rng.uniform(-0.52, 0.24)
                elif hypot((a - look * 0.22) / 0.33, (b - 0.09) / 0.36) < 1:
                    continue
                curls.append(lock(a, b, rng.uniform(0.06, 0.09), a + rng.uniform(-0.09, 0.09), b + rng.uniform(0.0, 0.12), 0.045))
            p.volume(curls, hair, blend=0.012 * u, shade=0.03 * u, contour=0.4, gain=1.15)
        elif veil is not None:
            arc = [at(0.45 * sin(t) - look * 0.08, -0.10 - 0.46 * cos(t)) for t in np.linspace(-1.75, 1.75, 9)]
            chain = [((*a, 0.105 * u), (*b, 0.105 * u)) for a, b in zip(arc, arc[1:])]
            p.volume(chain, veil, blend=0.04 * u, shade=0.03 * u)

    def drape(self, outline, palette, anchors=(), **options):
        options.setdefault("round_", 0.30 * self.u)
        options.setdefault("depth", 0.085 * self.u)
        options.setdefault("wave", self.u)
        options.setdefault("shade", 0.12 * self.u)
        self.p.cloth(
            [self.at(q) for q in outline], palette, [(*self.at(a[:2]), a[2], a[3] if len(a) > 3 else 1) for a in anchors],
            **options,
        )


def person(p, x, y, u, pose, *, skin=SKIN, hair=BROWN_HAIR, flip=False, turn=0.0, beard=None, veil=None,
           dress=None, sleeve=None, female=False, look=None, back=None, tilt=None, bulk=1.12, away=None, long=False, bald=False,
           after=None, size=1.1):
    """Draw a body from the pose library. Dress recolors the torso, drapes sit in the pose's stacking order."""
    j = POSES[pose]
    f = Figure(p, x, y, u, flip, turn)
    look = j.get("look", 0) if look is None else look
    tilt = j.get("tilt", 0) if tilt is None else tilt
    back = j.get("back", False) if back is None else back
    away = j.get("away", False) if away is None else away
    limbs = bulk * (0.9 if female else 1.0)
    for step in j["order"]:
        kind, _, tag = step.partition(":")
        if kind == "arm":
            f.arm(*j["arm" + tag][:3], sleeve if sleeve is not None else skin, *(j["arm" + tag][3:]), bulk=limbs)
            if sleeve is not None:
                _, elbow, wrist, *tip = j["arm" + tag]
                e, w = np.array(elbow, float), np.array(wrist, float)
                f.hand(wrist, tip[0] if tip else tuple(w + (w - e) / np.linalg.norm(w - e) * 0.42), skin)
        elif kind == "leg":
            f.leg(*j["leg" + tag][:3], skin, *(j["leg" + tag][3:]), bulk=limbs)
        elif kind == "torso":
            f.torso(*j["torso"], dress if dress is not None else skin, wide=bulk, back=back, female=female, cloth=dress is not None)
        elif kind == "head":
            f.head(j["head"], look, tilt, hair, beard, skin, veil, away=away, long=long, bald=bald, size=size)
        for draw in (after or {}).get(step, ()):
            draw(f)
    return f


# Joints in head units, y down, pelvis near the origin.
POSES = {
    # Reclining on a slope, the far arm resting on a raised knee.
    "adam": dict(
        torso=((-1.72, -2.42), (-1.25, -1.45), (0.0, 0.05)),
        head=(-1.86, -3.16), look=0.95, tilt=0.12,
        armB=((-2.12, -1.88), (-3.05, -0.72), (-2.72, 0.42), (-2.35, 0.55)),
        armA=((-1.12, -2.08), (0.30, -2.02), (1.62, -2.30), (2.06, -2.18)),
        legB=((0.05, 0.12), (2.05, 0.52), (3.95, 0.62), (4.12, 0.02)),
        legA=((0.18, -0.10), (1.62, -1.62), (1.15, 0.28), (1.72, 0.44)),
        order=("arm:B", "leg:B", "torso", "leg:A", "arm:A", "head"),
    ),
    # Flying to the left with one arm outstretched.
    "creator": dict(
        torso=((-1.95, -0.72), (-1.25, -0.42), (0.25, 0.12)),
        head=(-2.48, -1.22), look=-0.95, tilt=-0.10,
        armB=((-1.25, -0.95), (-0.15, -1.75), (1.05, -1.55)),
        armA=((-1.92, -0.35), (-3.20, -0.42), (-4.42, -0.52), (-4.86, -0.52)),
        legB=((0.35, -0.05), (1.85, 0.10), (3.25, -0.10), (3.75, -0.15)),
        legA=((0.35, 0.25), (1.65, 0.75), (2.95, 0.98), (3.45, 1.10)),
        order=("arm:B", "leg:B", "leg:A", "torso", "arm:A", "head"),
    ),
    # Seated, book on the lap.
    "reader": dict(
        torso=((0.02, -2.42), (0.06, -1.55), (0.0, 0.0)),
        head=(0.02, -3.12), look=-0.45, tilt=-0.14,
        armB=((0.60, -1.88), (1.12, -0.80), (0.35, -0.42)),
        armA=((-0.60, -1.88), (-1.18, -0.86), (-0.42, -0.35)),
        legB=((0.35, 0.05), (1.12, 1.02), (0.78, 2.92), (1.22, 3.20)),
        legA=((-0.35, 0.05), (-1.10, 0.88), (-1.30, 2.82), (-1.72, 3.12)),
        order=("leg:B", "leg:A", "torso", "arm:B", "arm:A", "head"),
    ),
    # Seated, twisting to look over the shoulder.
    "turner": dict(
        torso=((-0.12, -2.42), (0.02, -1.52), (0.10, 0.0)),
        head=(-0.30, -3.12), look=-0.85, tilt=-0.08,
        armB=((0.48, -1.96), (1.32, -1.22), (1.62, -0.05)),
        armA=((-0.68, -1.86), (-1.62, -1.25), (-2.02, -0.22)),
        legB=((0.45, 0.05), (1.32, 0.72), (0.62, 2.55), (1.02, 2.92)),
        legA=((-0.25, 0.05), (-0.92, 1.02), (-0.72, 3.00), (-1.22, 3.22)),
        order=("arm:B", "leg:B", "leg:A", "torso", "arm:A", "head"),
    ),
    # Brooding, the chin on one fist.
    "thinker": dict(
        torso=((0.10, -2.22), (0.16, -1.42), (0.0, 0.0)),
        head=(-0.12, -2.92), look=-0.35, tilt=-0.24,
        armB=((0.72, -1.72), (1.12, -0.60), (0.80, 0.52)),
        armA=((-0.52, -1.72), (-1.05, -0.42), (-0.46, -2.06), (-0.26, -2.36)),
        legB=((0.35, 0.05), (1.12, 0.96), (0.20, 2.75), (-0.32, 2.98)),
        legA=((-0.35, 0.05), (-1.12, 0.86), (-0.12, 2.85), (0.42, 3.12)),
        order=("leg:B", "leg:A", "torso", "arm:B", "head", "arm:A"),
    ),
    # Both arms raised to a large open book behind.
    "lifter": dict(
        torso=((0.18, -2.42), (0.05, -1.52), (0.0, 0.0)),
        head=(0.36, -3.02), look=0.65, tilt=0.25, back=True,
        armB=((0.70, -2.02), (1.62, -2.42), (1.72, -3.52)),
        armA=((-0.45, -2.05), (-1.32, -2.55), (-1.22, -3.62)),
        legB=((0.35, 0.05), (1.05, 1.00), (0.62, 2.85), (1.05, 3.15)),
        legA=((-0.35, 0.05), (-0.72, 1.18), (-0.95, 2.95), (-1.32, 3.22)),
        order=("leg:B", "leg:A", "torso", "arm:B", "arm:A", "head"),
    ),
    # Leaning back in alarm.
    "recoil": dict(
        torso=((0.85, -2.22), (0.55, -1.42), (0.0, 0.0)),
        head=(1.22, -2.86), look=-0.5, tilt=0.45,
        armB=((1.32, -1.62), (2.12, -0.82), (1.62, 0.12)),
        armA=((0.22, -1.92), (-0.72, -1.22), (-1.42, -0.42)),
        legB=((0.25, 0.12), (0.72, 1.42), (0.92, 3.05), (1.25, 3.35)),
        legA=((-0.30, 0.10), (-1.12, 1.22), (-0.92, 2.92), (-1.45, 3.12)),
        order=("arm:B", "leg:B", "leg:A", "torso", "arm:A", "head"),
    ),
    # Standing with weight on one leg.
    "stand": dict(
        torso=((0.0, -2.40), (0.02, -1.50), (0.0, 0.0)),
        head=(0.05, -3.12), look=0.4, tilt=0.06,
        armB=((0.62, -1.90), (0.95, -0.75), (1.32, 0.30)),
        armA=((-0.62, -1.90), (-1.05, -0.80), (-0.62, 0.22)),
        legB=((0.28, 0.10), (0.52, 1.92), (0.42, 3.72), (0.85, 3.92)),
        legA=((-0.28, 0.10), (-0.38, 1.95), (-0.52, 3.82), (-0.92, 4.00)),
        order=("arm:B", "leg:B", "leg:A", "torso", "arm:A", "head"),
    ),
    # Standing with an arm reaching up and away.
    "reach": dict(
        torso=((0.0, -2.40), (0.02, -1.50), (0.0, 0.0)),
        head=(0.12, -3.10), look=0.85, tilt=0.12,
        armB=((0.62, -1.98), (1.55, -2.32), (2.62, -2.72)),
        armA=((-0.62, -1.90), (-1.25, -0.95), (-0.72, -0.15)),
        legB=((0.28, 0.10), (0.72, 1.85), (0.62, 3.70), (1.05, 3.92)),
        legA=((-0.28, 0.10), (-0.62, 1.95), (-1.02, 3.72), (-1.42, 3.95)),
        order=("leg:A", "leg:B", "arm:A", "torso", "arm:B", "head"),
    ),
    # In flight with both arms flung wide.
    "command": dict(
        torso=((0.0, -2.40), (0.02, -1.50), (0.0, 0.0)),
        head=(-0.05, -3.10), look=-0.6, tilt=-0.08,
        armB=((0.62, -1.98), (1.55, -2.22), (2.62, -2.42)),
        armA=((-0.62, -1.96), (-1.72, -2.02), (-2.82, -1.72)),
        legB=((0.28, 0.10), (1.05, 1.42), (0.62, 2.85), (0.95, 3.15)),
        legA=((-0.28, 0.10), (-0.32, 1.72), (-1.10, 3.00), (-1.45, 3.20)),
        order=("leg:A", "leg:B", "torso", "arm:A", "arm:B", "head"),
    ),
    # Walking away, head bowed.
    "expelled": dict(
        torso=((0.22, -2.32), (0.18, -1.48), (0.0, 0.0)),
        head=(0.52, -2.92), look=0.8, tilt=0.42,
        armB=((0.72, -1.82), (1.32, -1.95), (0.92, -2.72)),
        armA=((-0.42, -1.86), (0.18, -1.12), (0.98, -1.82)),
        legB=((0.28, 0.10), (0.95, 1.75), (0.82, 3.60), (1.32, 3.78)),
        legA=((-0.28, 0.10), (-0.42, 1.95), (-1.18, 3.55), (-0.82, 3.92)),
        order=("arm:B", "leg:A", "leg:B", "torso", "head", "arm:A"),
    ),
    # Kneeling or half rising in prayer.
    "pray": dict(
        torso=((0.55, -2.12), (0.42, -1.38), (0.0, 0.0)),
        head=(0.92, -2.72), look=0.9, tilt=0.18,
        armB=((0.92, -1.72), (1.42, -1.05), (2.05, -1.72)),
        armA=((0.30, -1.72), (1.02, -0.92), (1.92, -1.58)),
        legB=((0.18, 0.10), (1.12, 0.92), (0.22, 2.20), (0.68, 2.42)),
        legA=((-0.20, 0.10), (0.42, 1.42), (-0.92, 2.22), (-1.32, 2.42)),
        order=("arm:B", "leg:B", "leg:A", "torso", "head", "arm:A"),
    ),
    # Asleep on the ground, head to the left.
    "sleeper": dict(
        torso=((-1.92, -0.95), (-1.25, -0.62), (0.0, 0.0)),
        head=(-2.52, -1.22), look=0.35, tilt=-0.85,
        armB=((-1.65, -1.32), (-2.32, -0.32), (-3.02, 0.22)),
        armA=((-1.42, -0.42), (-0.62, 0.42), (0.32, 0.52)),
        legB=((0.15, 0.05), (1.62, -0.72), (2.42, 0.62), (2.92, 0.72)),
        legA=((0.15, 0.20), (1.72, 0.32), (3.32, 0.72), (3.72, 0.52)),
        order=("arm:B", "leg:B", "torso", "leg:A", "arm:A", "head"),
    ),
    # A seated nude leaning on a garland, legs crossed.
    "ignudo_a": dict(
        torso=((0.05, -2.32), (0.12, -1.48), (0.0, 0.0)),
        head=(-0.18, -3.00), look=-0.7, tilt=-0.18,
        armB=((0.68, -1.86), (1.52, -1.12), (1.72, 0.02)),
        armA=((-0.58, -1.82), (-1.22, -0.92), (-0.42, -0.32)),
        legB=((0.32, 0.08), (1.42, 0.52), (1.18, 2.22), (1.62, 2.42)),
        legA=((-0.30, 0.08), (0.62, 1.22), (-0.72, 2.12), (-1.12, 2.42)),
        order=("arm:B", "leg:B", "torso", "leg:A", "arm:A", "head"),
    ),
    # A seated nude twisting with an arm across the head.
    "ignudo_b": dict(
        torso=((0.22, -2.30), (0.12, -1.46), (0.0, 0.0)),
        head=(0.42, -2.98), look=0.75, tilt=0.22,
        armB=((0.82, -1.92), (1.62, -2.42), (0.92, -3.30), (0.62, -3.42)),
        armA=((-0.42, -1.86), (-1.32, -1.42), (-1.72, -0.32)),
        legB=((0.32, 0.08), (1.32, 0.86), (0.92, 2.52), (1.42, 2.66)),
        legA=((-0.30, 0.08), (-1.02, 1.12), (-0.42, 2.72), (-0.86, 2.92)),
        order=("leg:B", "leg:A", "torso", "arm:A", "head", "arm:B"),
    ),
    # Seen from behind, one leg drawn up.
    "ignudo_c": dict(
        torso=((-0.12, -2.32), (-0.02, -1.48), (0.0, 0.0)),
        head=(-0.36, -2.98), look=-0.9, tilt=-0.12, back=True,
        armB=((-0.72, -1.88), (-1.62, -1.62), (-2.22, -0.72)),
        armA=((0.52, -1.92), (1.32, -1.12), (1.02, 0.02)),
        legB=((0.32, 0.08), (1.42, -0.42), (1.92, 1.12), (2.32, 1.22)),
        legA=((-0.30, 0.08), (-0.92, 1.32), (-0.62, 2.92), (-1.02, 3.10)),
        order=("arm:B", "leg:B", "leg:A", "torso", "arm:A", "head"),
    ),
    # Huddled mother or ancestor on the ground.
    "huddle": dict(
        torso=((0.12, -1.92), (0.12, -1.18), (0.0, 0.0)),
        head=(-0.08, -2.58), look=-0.4, tilt=-0.18,
        armB=((0.66, -1.42), (0.92, -0.42), (0.12, -0.22)),
        armA=((-0.46, -1.42), (-0.86, -0.46), (0.02, -0.42)),
        legB=((0.32, 0.12), (1.42, -0.12), (1.72, 1.02), (2.12, 1.12)),
        legA=((-0.30, 0.12), (-1.32, 0.12), (-0.42, 0.98), (0.12, 1.12)),
        order=("leg:B", "leg:A", "torso", "arm:B", "arm:A", "head"),
    ),
    # A small winged-less putto in flight or at play.
    "putto": dict(
        torso=((0.0, -1.55), (0.02, -0.98), (0.0, 0.0)),
        head=(-0.05, -2.18), look=-0.4, tilt=-0.1,
        armB=((0.42, -1.22), (1.05, -1.32), (1.42, -1.92)),
        armA=((-0.42, -1.22), (-0.92, -0.72), (-1.42, -0.92)),
        legB=((0.22, 0.08), (0.72, 0.82), (0.42, 1.62), (0.72, 1.86)),
        legA=((-0.22, 0.08), (-0.52, 0.92), (-0.72, 1.82), (-1.02, 1.96)),
        order=("arm:B", "leg:B", "leg:A", "torso", "arm:A", "head"),
    ),
}
