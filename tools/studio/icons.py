"""Faithful drawings of the core equipment and HUD icons.

Every shape is a hand-placed solid, plate or lamp in source texel coordinates;
nothing here reads the game. equipment_icons owns the names, keys and output.
"""
from functools import partial
from math import cos, pi, sin, tau
from zlib import crc32

import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFilter

S = 16  # Samples per source texel, box filtered down to four output pixels.
INK, SHADE, IRON, STEEL = "#07090b", "#23282b", "#4c5253", "#8a9190"
SILVER, WHITE, BONE, TAUPE = "#b9bdbb", "#ecedee", "#c3b9a3", "#8c8378"
TEAL, DEEP, SKY, SLATE = "#3f8b9c", "#1c4c59", "#7fdcf2", "#4d6c70"
RUST, COPPER, GOLD, TAN = "#6d4d2c", "#c07b45", "#b1964d", "#b0947a"
PEACH, OLIVE, NAVY, INDIGO = "#e0b28c", "#62583a", "#2c3c58", "#7081b8"
LIME, GREEN, RED, MOSS = "#c9ff2e", "#3dff25", "#ff1a10", "#64901f"


def tint(color, k=1.0):
    return tuple(min(255., c*k) for c in ImageColor.getrgb(color))


def ellipse(x, y, r, ry=None, start=0., end=360.):
    ry = r if ry is None else ry
    n = max(8, int(abs(end-start)/3))
    turns = [(start+(end-start)*i/n)*tau/360 for i in range(n+1)]
    return [(x+r*cos(a), y+ry*sin(a)) for a in turns]


def rect(x, y, u, v, cut=0.):
    c = cut
    if not c:
        return [(x, y), (u, y), (u, v), (x, v)]
    return [(x+c, y), (u-c, y), (u, y+c), (u, v-c), (u-c, v), (x+c, v), (x, v-c), (x, y+c)]


def diamond(x, y, r, ry=None):
    ry = r if ry is None else ry
    return [(x, y-ry), (x+r, y), (x, y+ry), (x-r, y)]


class Studio:
    def __init__(self, width, seed):
        self.w, self.h = width*S, 32*S
        self.px = np.zeros((self.h, self.w, 4))  # Premultiplied, 0 to 255.
        self.x = (np.arange(self.w)+.5)/S
        self.y = ((np.arange(self.h)+.5)/S)[:, None]
        self.rng = np.random.default_rng(crc32(seed.encode()))
        # Brushed grain runs along the item; mottle is broad weathering.
        self.grain = self.noise(1.6, .12)*.6 + self.noise(5, .2)*.4
        self.mottle = self.noise(1.5, 1.1)*.65 + self.noise(.6, .5)*.35

    def noise(self, sx, sy):
        shape = int(32/sy)+2, int(self.w/S/sx)+2
        field = Image.fromarray(self.rng.uniform(-1, 1, shape).astype("float32"))
        return np.asarray(field.resize((self.w, self.h), Image.Resampling.BICUBIC), float)

    def over(self, color, mask):
        color = np.asarray(color, float)
        if color.ndim == 1:
            color = color[None, None]
        a = np.clip(mask, 0, 1)[..., None]
        self.px *= 1-a
        self.px[..., :3] += np.clip(color, 0, 255)*a
        self.px[..., 3:] += 255*a

    def mask(self, *shapes, width=0., closed=False):
        image = Image.new("L", (self.w, self.h))
        draw = ImageDraw.Draw(image)
        for shape in shapes:
            points = [(x*S, y*S) for x, y in shape]
            if width:
                points += points[:1] if closed else []
                draw.line(points, 255, max(1, round(width*S)), joint="curve")
                r = width*S/2
                for x, y in (points[0], points[-1]):
                    draw.ellipse((x-r, y-r, x+r, y+r), 255)
            else:
                draw.polygon(points, 255)
        return np.asarray(image, float)/255

    @staticmethod
    def blur(mask, r):
        image = Image.fromarray(np.uint8(np.clip(mask, 0, 1)*255))
        return np.asarray(image.filter(ImageFilter.GaussianBlur(r*S)), float)/255

    def metal(self, value, shine, paint, wear=None):
        color = paint*value[..., None] + shine[..., None]
        color *= (1+.07*self.grain)[..., None]
        if wear:
            stain, amount = wear
            k = np.clip((self.mottle+amount-.35)*2.2, 0, 1)[..., None]*.8
            color = color*(1-k) + np.array(tint(stain))*value[..., None]*k
            color *= (1+.16*self.mottle)[..., None]
        return color

    def hull(self, y, profile, paint=STEEL, wear=None, soft=0., rim=.4, gloss=1., under=False):
        """A turned solid. Paint is one color or a run of (station, color)."""
        xs, rs = zip(*profile)
        r = np.interp(self.x, xs, rs)
        if soft:
            n = int(soft*S)
            kernel = np.hanning(2*n+3)
            r = np.convolve(np.pad(r, n+1, "edge"), kernel/kernel.sum(), "valid")
        d = self.y-y
        if rim:
            edge = (self.x >= xs[0]-rim) & (self.x <= xs[-1]+rim)
            self.over(tint(INK), edge*(abs(d) <= r+rim))
        t = np.clip(d/np.maximum(r, .01), -1, 1)*(-1 if under else 1)
        slope = np.clip(np.gradient(r)*S, -1, 1)
        value = .2 + .92*np.clip(-.6*t+.8*np.sqrt(1-t*t)+.18*slope, 0, 1.2)
        value -= .13*np.exp(-((t-.42)/.2)**2)
        shine = gloss*(74*np.exp(-((t+.46)/.15)**2) + 24*np.exp(-((t-.86)/.09)**2))
        if isinstance(paint, str):
            paint = [(0, paint)]
        stations, colors = zip(*paint)
        bands = np.array([tint(c) for c in colors])
        rgb = np.stack([np.interp(self.x, stations, bands[:, i]) for i in range(3)], -1)
        color = self.metal(value, shine*(rgb.mean(-1)/170+.18), rgb[None], wear)
        inside = (self.x >= xs[0]) & (self.x <= xs[-1])
        self.over(color, inside*(abs(d) <= r))

    def tube(self, x, end, y, r, paint=STEEL, **kw):
        c = min(.35, r*.3)
        self.hull(y, [(x, r-c), (x+c, r), (end-c, r), (end, r-c)], paint, **kw)

    def plate(self, *shapes, paint=STEEL, wear=None, bevel=.6, rim=.4, k=1., width=0.):
        """Bevelled sheet or bent bar, lit from above. Shapes share one casting."""
        mask = self.mask(*shapes, width=width)
        if rim:
            self.over(tint(INK), np.clip(self.blur(mask, rim*.55)*7-.5, 0, 1))
        gy, gx = np.gradient(self.blur(mask, bevel*.6))
        facing = (gy*.85+gx*.45)*S*bevel*1.5
        ys = np.flatnonzero(mask.any(1))/S
        fall = .16*(ys.mean()-self.y)/max(1, np.ptp(ys))
        value = np.clip((.8+fall+.6*facing)*k, .1, 1.5)
        shine = np.clip(facing-.22, 0, 1)*120*k
        self.over(self.metal(value, shine, np.array(tint(paint))[None, None], wear), mask)

    def ink(self, points, w=.35, color=INK, a=1.):
        self.over(tint(color), self.mask(points, width=w)*a)

    def seam(self, x, y, r, bow=.35):
        """A turned joint: a cut with its far lip catching the light."""
        arc = [(x+bow*(1-(i/6)**2), y+r*i/6) for i in range(-6, 7)]
        self.ink(arc, .34, a=.85)
        self.ink([(u+.34, v) for u, v in arc[1:8]], .16, "#ffffff", .5)

    def slot(self, x, y, u, v, cut=.2, color=INK):
        self.over(tint("#dfe5e5"), self.mask(rect(x+.1, y+.2, u+.12, v+.22, cut))*.4)
        self.over(tint(color), self.mask(rect(x, y, u, v, cut)))

    def rivets(self, *points, r=.38):
        for x, y in points:
            self.over(tint(INK), self.mask(ellipse(x, y, r)))
            self.over(tint(SILVER), self.mask(ellipse(x-.06, y-.1, r*.6)))

    def spot(self, x, y, r, ry, a, color="#ffffff"):
        self.over(tint(color), self.blur(self.mask(ellipse(x, y, r, ry)), .35)*a)

    def lamp(self, *shapes, color=GREEN, hot=.65, halo=.8, width=0., closed=False):
        """Emissive glass with a white-hot centre and a small bloom."""
        mask = self.mask(*shapes, width=width, closed=closed)
        if halo:
            self.over(tint(color), self.blur(mask, halo)*.55)
        heart = np.clip(self.blur(mask, .32)*2-1, 0, 1)[..., None]*hot
        rgb = np.array(tint(color))[None, None]
        # Heat keeps a third of the hue, so red legends stay red rather than pink.
        self.over(rgb*(1-heart)+(rgb*.34+np.array([168., 168, 161]))*heart, mask)

    def finish(self):
        k = S//4
        small = self.px.reshape(self.h//k, k, self.w//k, k, 4).mean((1, 3))
        alpha = small[..., 3:]
        small[..., :3] *= 255/np.maximum(alpha, 1e-6)
        small[alpha[..., 0] < 1.5] = 0
        return Image.fromarray(np.uint8(np.clip(np.rint(small), 0, 255)), "RGBA")


# Lasers and cannon -------------------------------------------------------

def glint(p):
    y = 15.4
    p.tube(20, 25, y, 1.7, IRON)
    p.tube(27, 56, y, 1.35, [(27, STEEL), (34, "#6d6b67"), (56, IRON)])
    p.tube(54.2, 56, y, 1.5, STEEL)
    p.hull(y, [(8, 2.5), (9, 3.4), (20.5, 3.4), (21, 3)], WHITE)
    for x in (10.4, 18.8):
        p.seam(x, y, 3.1)
    p.slot(12.5, y+.9, 16.8, y+1.5)
    p.hull(y, [(23, 3), (23.4, 3.5), (24.8, 3.5), (25, 3)], SHADE)
    p.hull(y, [(25, 3.3), (26.6, 3.3), (28, 1.9)], WHITE)


def cutter(p):
    y = 14.6
    grime = OLIVE, .22
    p.tube(15, 57, y, 1.35, [(15, STEEL), (20, BONE), (24, TAUPE), (28, BONE), (31, IRON),
                             (34, WHITE), (37, IRON), (46, BONE), (57, TAUPE)], wear=grime)
    for x in (23, 32, 39, 45):
        p.seam(x, y, 1.2)
    p.tube(50, 55, y, 2.5, TAUPE, wear=grime)
    for x in (51, 54):
        p.seam(x, y, 2.3)
    for s, k in ((-1, 1), (1, .65)):
        p.plate([(11, y+s*5.6), (17, y+s*5.6), (15.6, y+s*4.3), (15.2, y+s*2.2), (12, y+s*1.8)],
                paint=STEEL, wear=grime, k=k)
    p.hull(y, [(3, 2.8), (4.4, 4.9), (6, 5.4), (13, 5.3), (15.2, 3.4), (16, 2)], "#bfc6bc", wear=grime)
    p.slot(6.4, 12.1, 12.4, 17, .8, "#1c1d1a")
    for x in (7.4, 9.1, 10.8):
        p.plate(rect(x, 12.8, x+.8, 16.4), paint=IRON, bevel=.2, rim=0)
    p.lamp(rect(8.5, 13.7, 9.2, 15.3), color="#e0432c", halo=.4)
    p.lamp(rect(10.3, 13.7, 10.9, 15), color="#d8c83c", halo=.4)
    p.seam(5, y, 4.6)
    p.seam(13.4, y, 4.8)


def deimos(p):
    y = 15
    for s, k in ((-1, 1.15), (1, .85)):
        v = y+s*4.1
        p.tube(18, 35, v, 1, WHITE, gloss=.7)
        p.plate([(4.2, y+s*2.1), (7, y+s*5.9), (19, y+s*5.9), (19, y+s*2.1)], paint=TEAL, k=k, bevel=1)
        p.ink([(8, y+s*4.6), (18, y+s*4.6)], .22, SKY, .8)
        p.seam(16.8, v, 1.7, 0)
    p.hull(y, [(3, 1), (4, 1.9), (27, 1.9)], [(3, IRON), (9, SILVER), (19, WHITE)])
    p.tube(27, 34, y, 1.8, TEAL)
    for x in (12, 20, 29, 31):
        p.seam(x, y, 1.5)
    p.tube(41, 54, y, .95, WHITE)
    p.tube(36.8, 41, y, 1.7, STEEL)
    p.seam(39, y, 1.5)
    p.plate([(34, 9.6), (35.6, 9.6), (37, 13), (37, 17), (35.6, 20.4), (34, 20.4),
             (34.7, 17), (34.7, 13)], paint="#8fdcea", bevel=.45)
    p.tube(54, 60, y, 1.8, [(54, DEEP), (57, "#66b9c6"), (60, TEAL)])
    p.seam(55.6, y, 1.6)


def industrial(p):
    y = 15.5
    p.tube(30, 60, y, 1.45, [(30, TAUPE), (35, "#e79a58"), (38, COPPER), (43, RUST),
                             (45, IRON), (50, STEEL), (52, WHITE), (54, IRON), (60, STEEL)])
    for x in (34, 40.4, 44.5, 50, 53, 58.6):
        p.seam(x, y, 1.3)
    p.hull(y, [(20, 6), (24.5, 6), (28, 4), (31, 2)], [(20, "#4d3a22"), (31, RUST)], wear=(SHADE, .25))
    for x in (22, 24.6, 27.4):
        p.seam(x, y, 6-max(0, x-24.5)*.6)
    p.hull(y, [(3, 4.8), (4.2, 6), (19, 6), (20.4, 5.6)],
           [(3, "#a9b5c4"), (7, "#9aa6b4"), (10, "#6c757c"), (20, "#414b50")], wear=(SHADE, .12))
    for x in (6, 9, 13.5, 18.8):
        p.seam(x, y, 5.8)
    p.slot(10, 13, 12.8, 17.6, .4, SHADE)
    p.plate(rect(10.5, 13.5, 12.3, 17.1, .3), paint=STEEL, bevel=.3, rim=0)
    p.slot(6.8, 19, 14, 19.8, color="#6b2622")
    p.lamp(rect(16.3, 13.1, 17.6, 14.2), color="#e8472f", halo=.4)
    p.lamp(rect(16.3, 17, 17.8, 17.9), color="#e2d23a", halo=.4)
    p.plate(rect(18.9, 14.2, 20.6, 16.8, .4), paint=BONE, bevel=.3)


def combat(p):
    y = 15.9
    p.tube(35, 59.6, y, 1.6, [(35, SILVER), (48, STEEL), (59, TAUPE)])
    for x in (44, 53, 58):
        p.seam(x, y, 1.4)
    p.tube(26.5, 36, y, 2.8, "#3d7f8c")
    for x in (28.5, 30.5, 32.5, 34.5):
        p.seam(x, y, 2.6)
    p.hull(y, [(3, 1.6), (5, 3.6), (8, 4.8), (14, 4.8), (19, 3.8), (22.9, 3.8)], WHITE, soft=1)
    p.plate([(6.6, 12.6), (8.4, 11), (14.6, 11), (16, 11.8), (14, 12.9)], paint=TEAL, bevel=.4, rim=0)
    p.plate([(7.4, 19.8), (9, 20.8), (14.4, 20.8), (15.4, 20), (14, 19.5)], paint=TEAL, bevel=.4, rim=0, k=.7)
    p.seam(6.4, y, 3.7)
    p.seam(17, y, 4)
    p.slot(9.4, 16.8, 14.4, 17.4)
    p.hull(y, [(22.8, 4.2), (23.4, 4.9), (25.6, 4.9), (26, 4.4)], WHITE)


def mining(p):
    y = 16
    grime = OLIVE, .28
    p.tube(17, 60, y, 1.5, [(17, TAUPE), (22, BONE), (25, RUST), (29, IRON), (34, COPPER),
                           (37, BONE), (40, RUST), (43, IRON), (47, WHITE), (50, IRON), (60, BONE)])
    for x in (21, 24.5, 36, 41.5, 46, 58):
        p.seam(x, y, 1.3)
    for s, k in ((-1, 1), (1, .7)):
        # Guard rails join the laser housing to its focusing hub.
        p.plate([(13, y+s*5.7), (15, y+s*7.1), (27.5, y+s*7.1), (30.1, y+s*4.7), (30.6, y+s*1.8)],
                paint="#6b6e60", width=1.5, bevel=.4, k=k)
        p.plate([(51.4, y), (51.4, y+s*4.6), (52.4, y+s*5.8), (54.8, y+s*5.8), (54.8, y+s*4),
                 (53.4, y+s*3.5), (53.4, y)], paint=IRON, k=k, bevel=.4)
        p.tube(17, 22.6, y+s*4.8, .55, IRON)
    p.tube(29, 32.2, y, 2.8, "#b4bfcd")
    p.seam(30.6, y, 2.5)
    p.tube(50.8, 54.2, y, 1.8, SILVER)
    p.hull(y, [(3, 4.4), (4.5, 5.8), (14, 5.8), (18.6, 2.4)], "#a29c88", wear=grime)
    for x in (4.8, 8.6, 12.4, 14.8):
        p.seam(x, y, 5.6 if x < 14 else 4.8)
    for v in (11.4, 14, 17.8):
        p.slot(9.2, v, 11.8, v+1.3, color="#5b4324")
    p.lamp(rect(16.2, 16, 17, 16.9), color="#e4572f", halo=.35)
    p.rivets((6.6, 12.2), (6.6, 19.8), (13.6, 12.4), (13.6, 19.6))


def pulse(p):
    grime = OLIVE, .15
    for y in (11.8, 17.8):
        p.tube(28, 58, y, 1.5, [(28, WHITE), (32, COPPER), (35.5, "#efa868"), (37.5, SILVER),
                                (39.5, COPPER), (43, RUST), (45, STEEL), (50, WHITE), (52, IRON), (58, STEEL)])
        for x in (33.4, 38.4, 43.4, 49.8, 51.8, 56.8):
            p.seam(x, y, 1.3)
    y = 15
    p.hull(y, [(19, 6.2), (25, 6.7), (27, 5.8), (30, 4.4)], [(19, IRON), (23, "#756246"), (30, TAUPE)], wear=grime)
    for x in (21.6, 24, 26.6):
        p.seam(x, y, 6)
    p.hull(y, [(5, 6), (6.4, 7.6), (19, 7.7), (20.4, 6.9)], "#b2b3a9", wear=grime)
    for x in (7, 16.2):
        p.hull(y, [(x, 7.3), (x+2, 7.3)], COPPER, wear=(RUST, .45), rim=.2)
    for x in (10, 12.4, 14.8):
        p.seam(x, y, 7.4)
    p.slot(11.4, 11.2, 14.6, 14.2, .5, "#2c302c")
    p.plate(rect(12, 11.7, 14, 13.7, .3), paint=STEEL, bevel=.3, rim=0)
    p.slot(11.4, 16.2, 14.6, 19, .5, "#2c302c")
    p.lamp(rect(12.5, 16.8, 13.8, 17.9), color="#ff8b3d", halo=.4)


def rail(p):
    y = 14.9
    p.tube(27, 53, y, 1.6, [(27, SILVER), (36, BONE), (46, TAUPE), (53, STEEL)])
    p.tube(10, 26, y, 1.4, BONE)
    for s, k in ((-1, 1), (1, .75)):
        p.plate(rect(10, y+s*4.5-1, 25, y+s*4.5+1), paint=TAUPE, k=k, bevel=.45)
    for x in (10.6, 17.2, 23):
        p.plate(rect(x, y-5.2, x+2, y+5.2, .3), paint=STEEL, bevel=.45)
        p.rivets((x+1, y-4.4), (x+1, y+4.4), r=.3)
    p.hull(y, [(3, 5), (3.5, 5.7), (10.4, 5.7), (11, 5.2)], [(3, SHADE), (4.8, IRON), (5.2, BONE), (11, TAUPE)])
    for x in (4.9, 7.6, 9.4):
        p.seam(x, y, 5.4)
    p.hull(y, [(24, 3.6), (24.6, 4), (27.2, 4), (28, 3)], SILVER)
    p.seam(26, y, 3.7)
    p.hull(y, [(52, 1.6), (53, 3.1), (54.6, 3.9), (57, 3.9), (59, 2.6), (60, 1)],
           [(52, IRON), (53.8, STEEL), (54.6, WHITE), (56.8, WHITE), (57.6, STEEL), (60, SILVER)])
    p.seam(54.4, y, 3.6)
    p.seam(56.9, y, 3.6)


def titan(p):
    y = 15.9
    p.tube(22, 56, y, 2.8, [(22, IRON), (28, "#77736e"), (54, "#7d7974"), (56, STEEL)])
    for v in (y-1, y+1):
        p.ink([(25, v), (54, v)], .22, a=.6)
    for x in (29, 41, 54):
        p.seam(x, y, 2.6)
    p.tube(22, 24.2, y, 3.4, "#6a4a3c")
    # The breech is a scoop: it catches light along the bottom.
    p.hull(y, [(9, 5.4), (11, 7.7), (20, 7.7), (22.4, 5.5), (23.6, 3.2)], "#8e908e",
           wear=(IRON, .2), under=True, gloss=.7)
    p.seam(11.4, y, 7.3)
    p.seam(19.6, y, 7.4)
    p.ink([(10, 13), (22, 13)], .3)
    p.ink([(10, 18.7), (22, 18.7)], .3)
    p.slot(12.8, 14.2, 18.4, 17.6, .6, SHADE)
    p.plate(rect(13.4, 14.8, 15.4, 17, .3), paint=OLIVE, bevel=.3, rim=0)
    p.plate(rect(16, 14.8, 17.8, 17, .3), paint=STEEL, bevel=.3, rim=0)
    p.rivets((13, 10.2), (18, 10.2), (13, 21.6), (18, 21.6), r=.45)


# Plasma and heavy ordnance ----------------------------------------------

def plasma_hull(p, y, dx, body):
    p.hull(y, [(5+dx, 6), (6+dx, 7.2), (33+dx, 6.8), (42+dx, 5.2), (51+dx, 3.7), (59+dx, 1.8), (60.6+dx, .4)],
           [(5, DEEP), (30, TEAL), (47, "#4e9cad"), (60, DEEP)], soft=2)
    p.ink([(40+dx, y-.1), (58+dx, y-.1)], .25, SKY, .7)
    for s in (-1, 1):
        v = y+s*6.3
        p.hull(v, [(4.5+dx, .8), (6+dx, 1.5), (33+dx, 1.5), (34+dx, 1)], "#d7d6d9")
        for i in range(6):
            x = 9+dx+i*4.4
            p.seam(x, v, 1.3, 0)
            p.slot(x+1, v-.35, x+2.7, v+.35, .15, IRON)
    p.hull(y, body, "#cfcbce")
    for x in (10, 23.5, 30):
        p.seam(x+dx, y, 3.4+dx*.6)


def plasbolt(p):
    y = 15.8
    plasma_hull(p, y, 0, [(5.4, 1.2), (6.4, 3), (8, 3.8), (34, 3.8), (36, 2.4), (36.6, 1)])
    for i in range(5):
        p.slot(12.4+i*2, 17, 13.4+i*2, 18.4, color=IRON)
    p.lamp(rect(25, y-.6, 34, y+.2), color="#9ef0ff", halo=.5, hot=.4)


def plasbomb(p):
    y = 15
    plasma_hull(p, y, -1, [(4.6, 1.2), (6, 2.7), (8, 3.2), (28, 3.1), (34, 2.2), (41, .6)])
    p.lamp(rect(15, 12, 21, 18, 1.2), color="#f1ff8f", halo=.9, hot=.8)
    p.plate(rect(16.9, 13.9, 19.1, 16.1, .5), paint=STEEL, bevel=.4, rim=.2)
    p.over(tint(DEEP, .6), p.mask(ellipse(43.6, y, 1.2)))
    p.ink(ellipse(43.6, y, 1.2), .25, SKY, .8)


def plascharge(p):
    y = 15.4
    p.hull(y, [(3, 1.6), (5, 3.4), (10, 5.2), (16, 7), (20, 7.4), (22.6, 6.4)],
           [(3, IRON), (6, "#4fb6cc"), (14, TEAL), (22, DEEP)], soft=1)
    p.plate([(7, 13.2), (10.6, 11), (13.8, 10.2), (13.8, 13.8)], paint=WHITE, bevel=.5, rim=0, k=1.2)
    p.plate([(8.4, 18), (13.8, 18), (13.8, 20.2), (10.6, 19.6)], paint=STEEL, bevel=.4, rim=0, k=.8)
    p.over(tint(INK), p.mask([(21, 9.8), (37, 9.8), (45, 14.6), (45, 16.2), (37, 21), (21, 21)]))
    p.plate(rect(23, 12, 27, 18.8, .5), paint="#6c3a2c", bevel=.5)
    for x in (24.3, 25.7):
        p.ink([(x, 12.6), (x, 18.2)], .3)
    p.tube(20, 47, y, .75, [(20, "#4fb6cc"), (30, "#3c86c4"), (40, SKY)])
    for x in (28, 33.4):
        for v in (12, 16.2):
            p.lamp(rect(x, v, x+3.8, v+2.5, .4), color="#d9ff35", halo=.7)
    p.plate(rect(31.9, 11.4, 33, 19.4), paint=WHITE, bevel=.3, rim=.25)
    for s, k in ((-1, 1), (1, .75)):
        arc = [(20.6, y+s*2.8), (21.6, y+s*5.6), (23.6, y+s*6.6), (36, y+s*6.6), (40.6, y+s*4.6), (45.6, y+s*.9)]
        p.plate(arc, paint=IRON, width=1.6, bevel=.45, k=k)
        p.plate(arc[3:], paint="#4f8a2c", width=1, bevel=.4, k=k*1.2, rim=0)
        p.ink([(32, y+s*6.6), (36, y+s*6.6)], .5, "#5a9b30", .9)
    p.hull(y, [(45.6, 1), (46.2, 1.7), (49.4, 1.7), (50, 1)], WHITE)
    p.hull(y+.1, [(50.4, 1), (53, 1), (60, .25)], [(50, IRON), (52, BONE), (60, IRON)])


def plasrocket(p):
    y = 16
    for s, k in ((-1, 1), (1, .7)):
        p.plate(rect(26, y+s*7.1-.5, 43, y+s*7.1+.5), paint="#39466a", k=k, bevel=.3)
    p.hull(y, [(39, 4.4), (42, 4), (46, 1.6), (48, 1)], INDIGO)
    p.hull(y, [(7, 7.8), (9, 7.6), (16, 6.2), (20.6, 5.7)], "#6b7ab0")
    for x in (11, 15, 18.6):
        p.seam(x, y, 7.2-(x-9)*.12)
    p.hull(y, [(3, 2.6), (5, 5), (6.6, 7.6), (7.8, 7.8)], WHITE)
    p.lamp(rect(20.4, 10, 40, 22.4), color="#ffb51c", halo=.9, hot=0)
    for i in range(8):
        for j in range(5):
            x, v = 21.1+i*2.36, 10.9+j*2.12
            shade = "#fff04a" if (i+j) % 3 else "#fffbd0"
            p.lamp(rect(x, v, x+2, v+1.8, .15), color=shade, hot=.9, halo=0)
    for x, u, v in ((21, 25, 10), (27.6, 33, 10), (34, 39.6, 10), (21, 25, 21.7), (28, 36, 21.7)):
        p.lamp(rect(x, v, u, v+.7), color="#ff5a08", halo=.2, hot=0)
    for x in (20.4, 40.2):
        p.ink([(x, 10), (x, 22.4)], .5, "#8c4a2c")
    p.plate([(41, 9.2), (46, 9.2), (50, 11), (49, 13), (45, 11.4), (41, 10.6)], paint=INDIGO, bevel=.5)
    p.plate([(41, 22.8), (47, 22.8), (50, 21), (49, 19), (45, 20.6), (41, 21.4)], paint=WHITE, bevel=.5)
    p.hull(y, [(47, 5), (49, 5.6), (51.4, 4.8), (55, 2.6), (56.2, 1.6)],
           [(47, WHITE), (53, WHITE), (54.4, "#8296d8"), (56, NAVY)])
    p.seam(53, y, 3.6)
    p.hull(y, [(56.2, 1.4), (58, .9), (60, .3)], SHADE)


def second_coming(p):
    y = 16
    p.plate([(4, 13), (7.4, 8.2), (16.6, 8.2), (21, 14), (21, 18), (16.6, 23.8), (7.4, 23.8), (4, 19)],
            paint="#8fb6c2", bevel=1.1)
    p.over(tint("#0d2730"), p.mask([(4, 17), (21, 17), (21, 18), (16.6, 23.8), (7.4, 23.8), (4, 19)])*.55)
    p.ink([(4, 13), (7.6, 14.4), (17, 14.4), (21, 14)], .3)
    p.ink([(4, 19), (7.6, 17.6), (17, 17.6), (21, 18)], .3)
    p.plate(rect(7.6, 14.8, 17, 17.2, .4), paint=SILVER, bevel=.5, rim=.2)
    for v, k in ((10.9, 1), (21.1, .55)):
        p.plate(ellipse(12.2, v, 3.3, 1.8), paint=TEAL, bevel=.4, k=k)
        p.over(tint("#2f88ad", k), p.mask(ellipse(12.2, v, 2.1, 1)))
        p.ink([(10.8, v-.4), (13.2, v-.4)], .3, SKY, .8*k)
    p.hull(y, [(21, 4), (22, 4.7), (33, 4.7), (34, 4)], SHADE)
    p.hull(y, [(24.6, 2.6), (26, 3.2), (31, 3.2)], [(24, IRON), (28, SILVER), (31, WHITE)])
    for x in (23, 26.6, 28.6):
        p.seam(x, y, 4.2 if x < 24 else 2.8)
    p.lamp(rect(31, 12.6, 33.8, 19.4, .5), color=LIME, halo=.8)
    for s, paint, k in ((-1, "#8ccadb", 1), (1, IRON, .8)):
        p.plate([(34.4, y+s*7.8), (35.8, y+s*7.4), (41.6, y+s*2), (39, y+s*1.6), (36.8, y+s*3.4), (34.6, y+s*6)],
                paint=paint, bevel=.5, k=k)
    p.hull(y, [(33.8, 1), (38, 1.6), (42, 2.4), (48, 2), (57, 1.2), (60.6, .5)],
           [(34, STEEL), (41, TEAL), (45, "#a9e2ee"), (50, WHITE), (57, WHITE), (60, IRON)], soft=1)
    p.seam(56.6, y, 1)


def shield_disruptor(p):
    y = 14.9
    p.hull(y, [(3, 3), (4, 3.9), (13, 5), (21, 6), (30, 6.5), (50, 6.2), (56, 4.8), (59, 2.6), (59.8, 1.4)],
           [(3, "#c9c9c9"), (30, "#d9dada"), (37, "#a8c4c8"), (43, "#7be3ee"), (59, "#4fb4c2")], soft=1.4)
    for x, r in ((13, 4.8), (22, 5.9), (44, 6.2)):
        p.seam(x, y, r)
    p.slot(3.4, y-1.1, 59.2, y+1.1, .3, "#1d211e")
    for x in range(12, 50, 7):
        p.lamp(rect(x, y-.7, x+3, y+.7, .2), color="#43a02c", halo=.35, hot=.2)
    for box in ((3.8, y-.85, 8.8, y+.85), (52.2, y-.85, 58.8, y+.85),
                (30, 9.2, 42.8, 10.9), (30.6, 18.9, 42.2, 20.6)):
        p.lamp(rect(*box, .4), color=GREEN, halo=.7)


# Missiles ---------------------------------------------------------------

def fist(p):
    y = 16
    for v, paint in ((12.6, "#3a342e"), (19.8, TAN)):
        p.hull(v, [(7, 1.3), (9, 2.3), (19.4, 2.4), (20, 2)], paint)
        p.seam(10, v, 2)
        p.seam(17.4, v, 2.2)
    p.hull(y, [(17, 2), (19, 2.7), (40, 2.7), (42, 2.2)], [(17, TAUPE), (30, BONE), (40, "#d8cbb8")])
    for v in (y-1.5, y+1.6):
        p.slot(21, v-.55, 35.4, v+.55, .2, "#122410")
        p.lamp(rect(23.4, v-.3, 33.2, v+.3), color="#3a8f24", hot=.1, halo=.3)
    for x in (22.2, 33.8):
        p.lamp(rect(x, y-2, x+1.2, y-1), color=GREEN, halo=.5)
    for s, paint in ((-1, "#b9a79a"), (1, "#8b7d70")):
        v = y+s*6.2
        p.hull(v, [(18, .8), (20.4, 1.6), (39.4, 1.6), (41, 1)], paint)
        p.plate([(39, v+s*1.2), (41, v+s*1.2), (44.6, y+s*3), (44.6, y+s*1.4), (41, y+s*3.6), (39, v-s*1.2)],
                paint=RUST, bevel=.5)
        p.seam(24, v, 1.4)
        p.seam(36.6, v, 1.4)
    p.hull(y, [(42.6, 3), (44, 4.3), (50, 4), (53.4, 2.8), (54.4, 2)],
           [(42, RUST), (44.4, TAUPE), (54, "#9a8d80")])
    p.seam(44.6, y, 4)
    p.seam(51.4, y, 3.3)
    p.lamp(rect(54.4, 13.8, 55.8, 18, .3), color="#ffd27a", halo=.7)


def helios(p):
    y = 16
    for v in (11.6, 16, 20.4):
        p.tube(43, 59, v, 1.7, [(43, TAUPE), (50, RUST), (52, "#d99a68"), (54, OLIVE), (59, SHADE)])
        p.seam(50.6, v, 1.5)
        p.seam(53.8, v, 1.5)
        p.slot(57, v-.6, 58.8, v+.6)
    p.hull(y, [(5, 7.8), (11, 7.3), (16, 4.4), (20, 3.2)],
           [(5, "#ffeca0"), (11, "#ecd292"), (15, TAN), (20, OLIVE)], soft=1)
    p.plate([(6, 11.4), (11, 11.4), (13, 13.4), (6, 14)], paint="#fff3b0", bevel=.6, rim=0, k=1.2)
    p.over(tint("#241d0e"), p.mask([(5, 17), (17, 17), (19.6, 19), (16, 20.4), (11, 23.2), (5, 23.7)])*.6)
    p.ink([(6, 21.4), (10.6, 21.2)], .8, "#8f8142", .8)
    for x in (8.4, 13):
        p.seam(x, y, 7.2 if x < 9 else 5.6)
    p.hull(y, [(19, 3.4), (24, 3.6), (26, 5.2), (29, 5.6), (43, 5.6), (45, 5)],
           [(19, "#8b7748"), (24, OLIVE), (27, TAN), (40, "#a48c74")], soft=.8)
    for x in (21, 28.6, 35):
        p.seam(x, y, 3.2 if x < 24 else 5.3)
    p.slot(30, 18, 34, 19)
    p.lamp(rect(41, 10.7, 43.8, 21.3), color="#ffe27c", halo=.6)


def heavy_missile(p):
    y = 16.4
    for v in (11.8, y, 21):
        p.tube(8, 28, v, 1.25, [(8, IRON), (15, SILVER), (22, TEAL)])
        p.seam(10, v, 1)
    for s, k in ((-1, 1), (1, .6)):
        p.plate([(15.6, y+s*2.2), (17, y+s*3.4), (24, y+s*5.6), (31, y+s*6), (33.4, y+s*4), (35, y+s*3.2), (35, y+s*1.4)],
                paint="#34717c", bevel=.8, k=k)
        p.plate([(27.8, y+s*6), (32, y+s*6), (33.4, y+s*4.2), (30.6, y+s*3.8)], paint=WHITE, bevel=.4, k=k)
    p.hull(y, [(15, .8), (22, 1.7), (34.6, 2.2)], [(15, TEAL), (26, "#5fa8b2")])
    p.slot(30, y-1, 35, y+1, .4)
    p.plate([(25.6, y), (28.6, y-1.6), (31, y-1.2), (31, y+1.2), (28.6, y+1.6)], paint=WHITE, bevel=.4)
    p.tube(34.8, 45, y, 4.2, WHITE)
    for x in (37, 42.6):
        p.seam(x, y, 4)
    p.slot(38.6, y+1, 41.6, y+1.7)
    p.hull(y, [(44.4, 4.6), (46, 5.6), (50, 5.4), (53, 3.4), (54, 2)],
           [(44, SLATE), (47, "#2f4a50"), (51, "#43777f"), (54, TEAL)])
    p.seam(46, y, 5.3)
    p.seam(49.6, y, 5.2)
    p.hull(y, [(53.4, 2), (54.6, 1.4), (55.2, .5)], WHITE)


def swarm(p):
    y = 16
    for v in (12.9, 16, 19.1):
        p.hull(v, [(55, .8), (57, .9), (59.6, 1.4)], "#17808a")
        p.lamp(ellipse(59.3, v, .3, .8), color="#48e0ea", halo=.4)
    p.hull(y, [(3, .4), (10, 3.4), (16, 6), (19, 6.8), (54.6, 6.8), (56, 6.2)],
           [(3, SILVER), (18, "#a39a92"), (54, "#aaa19a"), (56, "#d8cac4")], soft=1.5)
    for x, r in ((11, 3.6), (18.6, 6.4), (33, 6.6), (44, 6.6), (54.2, 6.6)):
        p.seam(x, y, r)
    p.ink([(12, y+.4), (54, y+.4)], .4, a=.8)
    p.ink([(27, 13.9), (44, 13.9)], .9, "#fffaf2", .85)
    p.slot(44.4, 12.8, 52.4, 15, .4, DEEP)
    p.lamp(rect(44.8, 13.1, 52, 14.7, .3), color="#6fd6ec", halo=.4, hot=.4)
    p.slot(44.4, 17.4, 52.4, 19, .4, "#143c46")
    for x in (22, 24, 26):
        p.slot(x, 18.2, x+1.2, 20)


def slag(p):
    y = 16
    for s, k in ((-1, 1), (1, .7)):
        p.plate([(13, y), (13.4, y+s*4), (16, y+s*7.7), (21.4, y+s*7.7), (23, y+s*3), (23, y)],
                paint=SLATE, bevel=.9, k=k)
        p.ink([(15.8, y+s*2.6), (20.8, y+s*6.8)], 1.05, "#263c40")
        p.lamp([(16, y+s*2.4), (20.8, y+s*6.4)], width=.6, color="#e9f4f4", halo=.3)
    p.tube(13, 25, y, 1.5, SLATE)
    p.hull(y, [(24, 3.2), (25, 3.8), (39, 3.8)], SLATE)
    for x in (27, 30.4, 36):
        p.seam(x, y, 3.6)
    p.slot(31.4, y-1.1, 35, y+.6, .3)
    p.plate(rect(32, y-.8, 34.4, y+.3), paint="#9ab8b8", bevel=.3, rim=0)
    p.rivets((26, 17.4), (28.6, 17.4))
    p.hull(y, [(39, 4.7), (40, 4.7)], "#5d8287")
    p.hull(y, [(40.2, 3.4), (43, 3.3), (47.6, 1.9), (50.4, 1)], [(40, SLATE), (50, "#7fa0a2")])
    p.seam(44, y, 2.9)
    p.lamp(ellipse(50.6, y-.1, .85), color="#ffffff", halo=.5)


def tesla(p):
    y = 15.5
    for s, paint, k in ((-1, "#36747c", 1), (1, "#1c3d45", .8)):
        p.plate([(10, y+s*2), (12, y+s*4.6), (17, y+s*7.4), (28, y+s*7.4), (31.6, y+s*5.4), (31, y+s*1.4)],
                paint=paint, bevel=1.2, k=k)
        p.ink([(14, y+s*4), (18, y+s*5.6), (28, y+s*5.6)], .3)
        p.plate([(11, y+s*3.4), (13.4, y+s*3), (13.4, y+s*4.9)], paint=STEEL, bevel=.3, k=k)
    p.hull(y, [(9, .6), (12, 1.2), (29, 1.3)], WHITE)
    p.hull(y, [(40.6, 4.2), (43, 4.3), (46, 3.6), (52, 1.6), (55, .6)],
           [(40, SLATE), (44, "#5a7f83"), (46, "#a79a92"), (47, TEAL), (55, "#5fa5a8")])
    p.seam(43, y, 4)
    p.seam(46.4, y, 3.3)
    c = 34.9
    p.lamp(ellipse(c, y, 6.2), color="#5b58ff", halo=1, hot=0)
    p.lamp(ellipse(c, y, 5.4), color="#7fe6ff", halo=0, hot=.35)
    for i in range(9):
        a = i*tau/9+.2
        path = [(c+r*cos(a+d), y+r*sin(a+d)) for r in (.4, 1.6, 2.7, 3.8, 4.8, 5.8)
                for d in [p.rng.uniform(-.38, .38)]]
        p.lamp(path, width=.38, color="#ffffff", halo=.3)
        p.lamp([path[3], (path[3][0]+p.rng.uniform(-2, 2), path[3][1]+p.rng.uniform(-2, 2))],
               width=.26, color="#ffffff", halo=.2)
    p.lamp(ellipse(c, y, 1.9), color="#e6ffff", halo=.9, hot=1)


# Devices and mines ------------------------------------------------------

def corona(p):
    for s in (-1, 1):
        def at(*points):
            return [(31.5+s*u, v) for u, v in points]

        p.plate(at((1.6, 5.4), (5.6, 5.4), (10.6, 8), (14, 12.6), (14.4, 16), (12.8, 20.6), (8.6, 24.4),
                   (3.4, 25.8), (1.6, 25.8)), paint="#93803f", bevel=1.6, wear=(SHADE, .3))
        p.plate(at((2.6, 7), (5.2, 6.8), (5.6, 14.4), (3.2, 14.8)), paint=BONE, bevel=.6, rim=.3)
        p.ink(at((6.2, 7.6), (9.4, 10.6), (10.2, 14.4)), 1.1, "#241f12")
        p.plate(at((7.6, 6.8), (11, 9.6), (13, 13.6), (11.8, 14.4), (10.4, 11), (7.4, 8.4)),
                paint="#d9b766", bevel=.5, rim=0)
        p.plate(at((1.8, 15), (14.2, 15), (13.8, 17.2), (1.8, 17.2)), paint=IRON, bevel=.4, rim=.3)
        p.plate(at((6, 18.2), (7.6, 18.2), (4.6, 25), (3, 25)), paint="#c9a552", bevel=.4, rim=.25)
        p.ink(at((9, 18.4), (11.8, 18.4), (9, 22.8), (6.6, 24)), .3)
        p.rivets(*at((3.4, 16.1), (12.6, 16.1), (8, 16.1)))
        p.lamp(at((3.4, 9.2), (4.4, 9.2), (4.6, 12.6), (3.6, 12.6)), color="#fff0bd", halo=.35, hot=.5)


def emp(p):
    y = 16
    p.tube(24, 52, y, 2.7, "#a0978c")
    for x in (27, 38, 49):
        p.seam(x, y, 2.5)
    p.ink([(28.5, y+.7), (48, y+.7)], .3, a=.7)
    p.hull(y, [(51, 3.4), (52.2, 4.8), (54.2, 4.6), (59.8, .9), (60.2, .5)], [(51, IRON), (54, TAUPE), (60, IRON)])
    p.seam(54.4, y, 4.2)
    p.tube(17, 25, y, 5.8, [(17, SHADE), (20, STEEL), (22, IRON), (25, SHADE)])
    for x in (19, 21, 23):
        p.seam(x, y, 5.5)
    p.tube(3, 18.4, y, 5.8, "#d3cfcc")
    for x, u in ((7, 8.6), (10.6, 13.2), (15.6, 17.4)):
        p.slot(x-.3, 10.7, u+.3, 21.3, .1, "#4a4a22")
        p.lamp(rect(x, 11, u, 21), color="#dce33c", halo=.4, hot=.35)
        for v in (12.6, 14.4, 16.2, 18, 19.8):
            p.ink([(x, v), (u, v)], .25, "#5b5a20", .7)
    for x in (4.6, 9.6, 14.4):
        p.seam(x, y, 5.6)


def tracer(p):
    y = 15.8
    p.hull(y, [(19, 2.2), (20.4, 3.9), (22.6, 4.8), (39.6, 4.8), (42.4, 3.9), (43.8, 2.4)],
           [(19, "#1a5478"), (25, "#2f8cc0"), (34, "#1f6480"), (43, DEEP)], soft=.6)
    p.seam(22.8, y, 4.6)
    p.seam(26.4, y, 4.6)
    p.slot(27.6, y-1.1, 35, y+1.1, .4, "#0d2c3c")
    p.lamp(rect(28, y-.7, 35, y+.7, .2), color="#f1e2b8", halo=.4, hot=.4)
    p.lamp(ellipse(38.6, y-.1, 4.3, 4), color="#fff6a8", halo=1, hot=.95)
    p.ink(ellipse(38.6, y-.1, 4.5, 4.2), .3, "#7d7a34")


def inert(p):
    x, y = 32.5, 15.8
    chrome = "#aeb4b2"
    for v, u in ((5, 11), (20.6, 26.8)):
        p.plate(rect(30.3, v, 34.7, u, .3), paint=chrome, bevel=1.3)
        p.spot(x, (v+u)/2-.2, .7, 1.7, .85)
    for u, v in ((21.2, 28), (37, 43.8)):
        p.tube(u, v, y, 2.7, chrome)
        p.spot((u+v)/2, y-.5, 1.9, .7, .9)
    for u in (22.8, 42.2):
        p.seam(u, y, 2.5, 0)
    p.plate([(30, 9.4), (35, 9.4), (38.8, 13), (38.8, 18.6), (35, 22.4), (30, 22.4), (26.2, 18.6), (26.2, 13)],
            paint="#33352f", bevel=1.2)
    for sx in (-1, 1):
        for sy, k in ((-1, 1), (1, .6)):
            p.plate([(x+sx*2, y+sy*5.6), (x+sx*3.2, y+sy*5.6), (x+sx*5.6, y+sy*3.4),
                     (x+sx*5.6, y+sy*2), (x+sx*4, y+sy*2.6)], paint=GOLD, bevel=.5, k=k, rim=.2)
    p.ink([(27, y), (38, y)], .3)
    p.plate(rect(x-2, y-2, x+2, y+2, .9), paint=IRON, bevel=.6)
    p.over(tint("#101311"), p.mask(ellipse(x, y, .95)))
    p.ink(ellipse(x, y, .95, None, 190, 300), .2, WHITE, .8)


def powered(p):
    y = 15.9
    for v in (8.7, y, 23.1):
        p.hull(v, [(39, 1), (43, .9), (51.8, .3)], [(39, BONE), (45, TAN), (51, SHADE)])
    p.tube(11, 31, y, 4.7, [(11, IRON), (14, STEEL), (30, IRON)])
    for x in (12.6, 14.2, 30):
        p.seam(x, y, 4.4)
    p.slot(14.8, 12.8, 28.2, 18.4, .5, SHADE)
    p.plate(rect(15.2, 13.2, 27.8, 18, .4), paint="#c9a684", bevel=.8, rim=0)
    p.plate(rect(16.4, 15, 23.6, 17.2, .3), paint="#a67f5c", bevel=.4, rim=.2)
    p.lamp(rect(24.8, 14.6, 27, 17.2, .3), color="#ffc98c", halo=.5, hot=.4)
    p.tube(28.2, 29.8, y, 4.2, WHITE, rim=.25)
    p.tube(30.4, 33.4, y, 4, SHADE)
    p.plate(rect(33, 8.1, 40, 23.8, .5), paint="#a5a19b", bevel=.8)
    p.plate(rect(33.4, 12, 39.6, 17, .4), paint=WHITE, bevel=.9, rim=.25, k=1.1)
    p.ink([(33.6, 19.6), (39.4, 19.6)], .3)
    p.rivets((34.6, 9.8), (38.4, 9.8), (34.6, 22), (38.4, 22))


def remote(p):
    y = 15.6
    for s in (-1, 1):
        def at(*points):
            return [(31.8+s*u, v) for u, v in points]

        for v, reach, thick in ((9.7, 14.4, .95), (13, 13, .8), (15.6, 16.4, .25), (18.2, 13, .8), (21.6, 14.4, .95)):
            p.plate(at((9, v-thick), (reach-.8, v-thick), (reach, v), (reach-.8, v+thick), (9, v+thick)),
                    paint=TAUPE, bevel=.3)
        p.plate(at((2, 5.4), (5, 5.8), (9.4, 7.8), (11.6, 9.4), (12.4, 13), (12.4, 18.2), (11.6, 21.8),
                   (9.4, 23.4), (5, 25.4), (2, 25.8)), paint="#a3866c", bevel=1.1, wear=(RUST, .15))
        for v, u, lit in ((8, 11.6, .7), (13.8, 17.4, .7), (19.6, 23, .3)):
            p.plate(at((4.9, v), (8, v+.3), (8, u-.3), (4.9, u)), paint="#8f9499" if lit > .5 else IRON,
                    bevel=.5, rim=.3)
            p.spot(31.8+s*6.4, v+1.3, .8, .6, lit)
        for x, top, k in ((2.5, 5.9, 1.12), (9.2, 8.4, .95)):
            p.plate(at((x, top), (x+1.5, top), (x+1.5, 2*y-top), (x, 2*y-top)),
                    paint=PEACH, bevel=.45, rim=.25, k=k)
    p.plate(rect(30, 7.2, 33.6, 24, .5), paint=SILVER, bevel=.7)
    for v in (11.2, 16.4):
        p.slot(30.4, v, 33.2, v+2.4, .3)
    p.lamp(rect(31.2, 17.1, 32.4, 17.9), color="#ff4a2c", halo=.4)


def shield_mine(p):
    x = 31.5
    khaki = "#8f9787"
    for s in (-1, 1):
        def at(*points):
            return [(x+s*u, v) for u, v in points]

        p.plate(at((20.2, 11), (22.2, 11), (22.2, 16.6), (20.4, 15.2)), paint=STEEL, bevel=.4)
        p.plate(at((7.4, 14), (21, 14), (22, 15.6), (19.8, 20.6), (18, 21.6), (7.4, 22.4)), paint=khaki, bevel=.8)
        p.ink(at((7.4, 15.6), (20.8, 15.6)), .25)
        for u in (11, 14.6, 18):
            p.ink(at((u, 15.8), (u-.3, 21.4)), .28)
        p.plate(at((15.4, 16.6), (17.4, 16.6), (17, 18.8), (15.4, 18.8)), paint="#b9c0ab", bevel=.3, rim=.2)
    p.plate([(22.6, 14), (24.4, 10), (28, 8), (35, 8), (38.6, 10), (40.4, 14), (40.4, 20.4), (38, 21.8),
             (25, 21.8), (22.6, 20.4)], paint="#4c544a", bevel=1)
    p.plate([(24, 12.4), (25.6, 9.8), (28.4, 8.4), (34.6, 8.4), (37.4, 9.8), (39, 12.4), (35.4, 11.8), (33, 13),
             (30, 13), (27.6, 11.8)], paint="#ccd3c2", bevel=.7, rim=.2)
    p.lamp(ellipse(27, 9.9, 1.2, .6), color="#4fae86", halo=.4, hot=.2)
    p.lamp(ellipse(36, 9.9, 1.2, .6), color="#93ffd8", halo=.5)
    for s in (-1, 1):
        p.over(tint("#121512"), p.mask([(x+s*3, 15), (x+s*7, 14.4), (x+s*7, 19.8), (x+s*3, 20.2)]))
        p.ink([(x+s*3.4, 17.4), (x+s*6.6, 17)], .3, khaki, .8)
    p.plate(rect(29.4, 13.6, 33.6, 23, .5), paint="#747d6e", bevel=.7)
    p.slot(30.9, 15, 32.1, 21.6, .3)
    p.lamp(ellipse(x, 14.3, .5), color="#e8ffd0", halo=.4)


# HUD glyphs face left, in the first 46 columns of the texture -------------

def hud_blaster(p):
    y = 5.4
    brown = "#a4683c"
    for s, k in ((-1, 1), (1, .75)):
        p.plate(rect(8, y+s*4.75-.35, 25, y+s*4.75+.35), paint="#4b3a34", bevel=.25, k=k, rim=.2)
        p.plate([(35, y+s*2.4), (40, y+s*2.4), (45.8, y+s*4.9), (42, y+s*4.9), (39, y+s*3.9), (35, y+s*3.9)],
                paint="#445a86", bevel=.4, k=k, rim=.25)
        p.plate([(39.4, y+s*1.4), (41.4, y+s*1.4), (45.8, y+s*4.6), (44.6, y+s*4.8), (39.4, y+s*2.8)],
                paint=brown, bevel=.4, k=k, rim=.2)
        p.plate([(5, y), (5.4, y+s*2), (8, y+s*4.4), (11, y+s*4.4), (13, y+s*3), (9, y+s*2.6), (8.6, y)],
                paint=brown, bevel=.5, k=k, rim=.25)
    p.hull(y, [(0, .35), (2, .6), (5, 1.4)], [(0, brown), (3, NAVY)], rim=.2)
    p.hull(y, [(8.6, 1), (12, 1.8), (15, 3.3)], "#4a6596", rim=.25)
    p.lamp(rect(14.8, 2, 29, 8.8), color="#c2480c", halo=.6, hot=0)
    for i in range(6):
        for j in (0, 1, 3, 4):
            u, v = 15.3+i*2.28, 2.35+j*1.28
            p.lamp(rect(u, v, u+1.85, v+1), color="#ffb04a" if (i+j) % 3 else "#ffe6a6", halo=0, hot=.4)
    p.over(tint("#2a0a04"), p.mask(rect(15.3, 4.95, 28.6, 5.85)))
    for u in (16.6, 21.4, 26):
        p.lamp(rect(u, 5.15, u+1.4, 5.65), color="#ff5a14", halo=.3)
    p.tube(29, 39.6, y, 3.3, NAVY, rim=.25)
    for x in (31, 34, 37):
        p.seam(x, y, 3.1)
    p.tube(39, 41.6, y, 3.1, brown, rim=.25)


def hud_heavy(p):
    y = 5.8
    p.tube(0, 35, y, .95, [(0, SILVER), (8, IRON), (16, SILVER), (21, STEEL), (28, IRON)], rim=.3)
    for x in (2.6, 11, 14.4, 17.6, 28, 31):
        p.seam(x, y, .85, 0)
    p.plate(rect(5.1, 2.1, 6.8, 9.7, .3), paint=IRON, bevel=.35, rim=.25)
    for s, k in ((-1, 1), (1, .75)):
        p.plate([(37, y+s*4.6), (35, y+s*4.9), (26.6, y+s*4.9), (24.6, y+s*3.8), (23.8, y+s*1.6)],
                paint="#7b8078", width=1, bevel=.3, k=k, rim=.2)
        p.tube(29, 33, y+s*3.5, .35, IRON, rim=.2)
    p.tube(22.2, 25.8, y, 2, "#a9b3c4", rim=.25)
    p.seam(24, y, 1.8)
    p.hull(y, [(34, 2.6), (35.6, 4.2), (43.6, 4.2), (46, 2.8)], "#a6b1ba", rim=.25)
    p.slot(36.6, 3.4, 43.6, 8.2, .8, SHADE)
    for x in (37.4, 39.6, 41.8):
        p.plate(rect(x, 4, x+1.4, 7.6, .2), paint=STEEL, bevel=.3, rim=0)


def hud_light(p):
    y = 5
    p.tube(0, 37, y, .85, [(0, WHITE), (2.4, SILVER), (4, IRON), (14, IRON), (19, STEEL), (36, IRON)], rim=.25)
    for x in (2, 13.4, 21, 29, 33.4):
        p.seam(x, y, .75, 0)
    p.tube(4, 8, y, 1.9, STEEL, rim=.25)
    p.seam(6, y, 1.7)
    for s, k in ((-1, 1), (1, .75)):
        p.plate([(42, y+s*4.7), (36.3, y+s*4.7), (37.6, y+s*3.4), (37.9, y+s*1.8), (42, y+s*2)],
                paint=STEEL, bevel=.5, k=k, rim=.25)
    p.hull(y, [(36.4, 1.6), (38, 3.2), (39.6, 4.6), (44, 4.6), (45.8, 3.2)], "#7d878b", rim=.25)
    p.slot(40, 3, 43.8, 7.4, .6, SHADE)
    for v in (3.7, 5.3):
        p.plate(rect(40.6, v, 43.2, v+1.1, .2), paint=IRON, bevel=.3, rim=0)
    p.seam(44.6, y, 3.6)


def hud_rail(p):
    y = 5.4
    p.hull(y, [(0, .5), (2.6, 1)], WHITE, rim=.25)
    p.tube(6.6, 28, y, 2.9, "#85868a", rim=.3)
    for v in (y-.9, y+.9):
        p.ink([(7.4, v), (26.4, v)], .22)
    for x in (10, 16, 22):
        p.seam(x, y, 2.7)
    p.hull(y, [(2.2, 1.6), (3.4, 2.9), (5.4, 2.9), (6.2, 2)], SILVER, rim=.3)
    p.seam(4.2, y, 2.6)
    p.plate(rect(27, .4, 45.8, 10.5, .5), paint="#23272a", bevel=.4, rim=.2)
    p.hull(y, [(28, 4.2), (45, 4.2)], "#a5abb6", rim=0)
    for x in (32.2, 36, 40):
        p.over(tint(INK), p.mask(rect(x-.3, 1.2, x+2.6, 9.6)))
        p.hull(y, [(x, 4.2), (x+2.3, 4.2)], "#dce04c", rim=0)
        p.lamp(rect(x+.4, 2.4, x+1.9, 4), color="#f2f56a", halo=.35, hot=.4)
    for x in (29.4, 43.8):
        p.seam(x, y, 4)


def hud_seco(p):
    y = 7.5
    for s, k in ((-1, 1), (1, .8)):
        p.plate([(9.6, y+s*2.2), (12, y+s*4.2), (17.4, y+s*6.9), (20.8, y+s*7), (17.4, y+s*4.8), (15.6, y+s*2)],
                paint=WHITE, bevel=.5, k=k, rim=.25)
        v = y+s*3.6
        p.hull(v, [(15.4, .6), (17, 1), (23.6, .8)], [(15, IRON), (20, STEEL), (23, IRON)], rim=.25)
        p.lamp(rect(19.8, v-.7, 21, v+.7), color="#ffb84a", halo=.45)
        p.plate([(24.2, y+s*.1), (25, y+s*1.1), (34.2, y+s*6.5), (38.6, y+s*6.2), (40, y+s*4.6),
                 (40, y+s*2.4), (36.6, y+s*1.2)], paint=WHITE, bevel=1, k=k, rim=.3)
        p.lamp([(36, y+s*1.9), (38.4, y+s*2), (38.8, y+s*6), (36.4, y+s*6.1)], color="#ffcf3e", halo=.6)
        for q in (2.7, 5.2):
            p.tube(39.4, 41.6, y+s*q, .6, SHADE, rim=.2)
    p.hull(y, [(9, 3.2), (12, 2.9), (16, 2.2), (25, .9)], [(9, WHITE), (16, STEEL), (25, SILVER)], rim=.25)
    p.lamp(rect(18, y-1.2, 20, y-.4), color="#a4492e", halo=.2, hot=.1)
    p.ink([(26, y), (34, y)], .7, SHADE)
    p.hull(y, [(.6, 1.4), (1.6, 2.7), (3.4, 3.3), (10, 3.3)], WHITE, rim=.3)
    p.seam(9, y, 3)
    p.seam(3.4, y, 3)
    p.lamp(ellipse(.95, y, .5, 1.1), color="#ffce62", halo=.4)


def hud_stinger(p):
    y = 7.4
    green, dark = "#3d8c34", "#1f5a24"
    for s, k in ((-1, 1.05), (1, .8)):
        p.plate([(27, y+s*.8), (33, y+s*3.4), (38, y+s*5), (41, y+s*6.9), (44, y+s*7), (41.4, y+s*4.2),
                 (44, y+s*3.4), (39.4, y+s*2.2), (37, y+s*.6)], paint=green, bevel=.7, k=k, rim=.3)
        p.ink([(32, y+s*2), (39, y+s*3.6), (42.8, y+s*6.4)], .25)
        p.lamp([(35, y+s*1), (37, y+s*1), (37, y+s*5.2), (35, y+s*4.6)], color="#ffe13c", halo=.5)
        p.plate([(8, y+s*3), (12.6, y+s*5.2), (13, y+s*3)], paint=dark, bevel=.3, k=k, rim=.25)
        p.plate(rect(24, y+s*3.8-.8, 25.2, y+s*3.8+.8), paint=dark, bevel=.3, k=k, rim=.2)
    p.hull(y, [(24, 3.4), (28, 1.6), (34, 1.5), (40, .5)], dark, rim=.25, soft=.6)
    p.tube(12.4, 25, y, 3.4, "#4d9440", rim=.3)
    for x in (16, 20.4, 23.6):
        p.seam(x, y, 3.2)
    p.lamp(rect(21, y+.4, 22, y+1.4), color="#c8f2b4", halo=.3)
    p.hull(y, [(1.6, .8), (6, 2.3), (12.8, 3.8)], green, rim=.3)
    p.seam(6, y, 2)
    p.lamp(ellipse(1, y, 1, .8), color="#ffee50", halo=.5)


def hud_titan(p):
    y = 7.4
    for d in (-1.6, 1.6, 0):
        p.tube(0, 34, y+d, .95, [(0, STEEL), (34, "#6c6e6c")], rim=.3)
    for x in (3, 11, 19, 27):
        p.plate(rect(x, y-2.6, x+1.1, y+2.6, .2), paint=IRON, bevel=.3, rim=.2)
    for s, k in ((-1, 1), (1, .75)):
        p.plate([(33.2, y+s*2.6), (35, y+s*5), (37, y+s*7.2), (38, y+s*5.8), (41, y+s*5.8), (41.4, y+s*7.2),
                 (43, y+s*6.4), (45.8, y+s*3.6), (44.6, y+s*1.6), (34, y+s*1.6)],
                paint="#a9b1b2", bevel=.7, k=k, rim=.3)
    p.hull(y, [(33.2, 3), (35, 4.4), (43, 4.4), (45, 3)], "#6f8590", rim=.2)
    for v in (y-2, y+2):
        p.lamp(rect(35.4, v-.5, 39, v+.5, .2), color="#6fa9bd", halo=.3, hot=.2)
    p.slot(40, 4.6, 43.4, 10.2, .6, SHADE)
    for v in (5.4, 7, 8.6):
        p.lamp(rect(40.8, v, 42.6, v+.8), color="#a5523c", halo=.25, hot=.1)


# Panel cards ------------------------------------------------------------

def card(p, art):
    """Machined green bezel, black glass, then the glowing legend."""
    p.over(tint(INK), p.mask(rect(0, 0, 32, 32)))
    glass = p.mask(rect(2, 1, 30, 31, .3))
    # Barely-there raster and a lift towards the top left of the glass.
    raster = .5+.5*np.cos(p.y*2*pi)
    sheen = np.clip(1-(p.x+p.y)/34, 0, 1)
    p.over((3+3*raster+13*sheen)[..., None]*np.array([.75, 1.05, .9]), glass)
    art(p)
    # A diagonal reflection sits over the legend but never hides it.
    p.over((255, 255, 255), p.mask([(2, 1), (13, 1), (2, 14)])*glass*.05)
    lips = [rect(1, 0, 2, 32), rect(30, 0, 31, 32)]
    bezel = [rect(0, 0, 32, 1.05), rect(0, 30.95, 32, 32), rect(0, 0, 1.1, 32), rect(30.9, 0, 32, 32)]
    for sides, color in ((lips, "#3b5514"), (bezel, MOSS)):
        p.over(tint(color)*np.ones(3)*(1+.1*p.grain[..., None]), p.mask(*sides))
    p.ink([(.1, .15), (31.9, .15)], .2, "#b6dc62", .9)
    p.ink([(.15, .1), (.15, 31.9)], .2, "#9cc44c", .8)
    p.ink([(2, 1.05), (30, 1.05)], .18, INK, .8)
    p.ink([(0, 31.9), (32, 31.9)], .2, "#2c4010", .9)
    p.ink([(31.9, .2), (31.9, 32)], .2, "#2c4010", .9)
    p.ink([(2, 30.95), (30, 30.95)], .16, "#a4cc52", .7)
    p.rivets(*[(x, v) for x in (1.05, 30.95) for v in (1.1, 30.9)], r=.42)
    p.px *= p.mask(rect(0, 0, 32, 32, .8))[..., None]  # Eased plate corners.


def burncard(p):
    for x in (2.4, 24.3):
        p.plate(rect(x, 4, x+5.2, 27.4, .7), paint="#8d9193", bevel=1)
        for v in (12, 25):
            p.plate(rect(x+1.2, v-1.4, x+4, v+1.2, .3), paint=WHITE, bevel=.5, rim=.2)
        for v in (5.4, 7.6, 9, 14.8, 17.6, 20.6):
            p.slot(x+1.8, v, x+3.4, v+.9)
        p.plate([(x+1.2, 27.6), (x+4, 27.6), (x+3.2, 29), (x+2, 29)], paint=IRON, bevel=.3)
    # Upright drum: shade across x rather than y.
    drum = p.mask(rect(8, 3.2, 23.6, 28, 1.8))
    p.over(tint(INK), np.clip(p.blur(drum, .3)*6-.4, 0, 1))
    t = np.clip((p.x-15.8)/7.8, -1, 1)
    lit = .28+.85*np.clip(-.6*t+.72*np.sqrt(1-t*t), 0, 1)
    shine = 70*np.exp(-((t+.58)/.12)**2)
    p.over((np.array(tint("#7d8892"))*lit[:, None]+shine[:, None])[None]*(1+.06*p.grain[..., None]), drum)
    for v in (3.3, 27):
        p.over(tint("#a98fb6"), p.mask(rect(9.6, v, 21, v+.9, .3))*.8)
    for v in (6.4, 13, 17.2, 22.6):
        p.ink([(8.3, v), (23.2, v)], .3)
        p.ink([(8.5, v+.32), (17, v+.32)], .15, WHITE, .5)
    p.ink([(16.2, 3.6), (16.2, 13)], .35)
    p.ink([(16.2, 17.4), (16.2, 27)], .35)
    p.plate(rect(10.8, 14, 19, 16.4, .5), paint=BONE, bevel=.6)
    p.slot(13.6, 14.8, 17.2, 15.6)
    p.slot(12, 8, 15, 11.8, .4)
    p.lamp(rect(12.8, 9.5, 14.2, 11.2, .2), color="#ff7a35", halo=.6)
    p.slot(14, 23.4, 17.2, 26.4, .4)
    p.lamp(rect(14.7, 23.9, 15.9, 26, .2), color="#ff5a2c", halo=.6)
    for v in (18.4, 19.8, 21.2):
        p.slot(18.4, v, 21.6, v+.6)


def disc(p, color, ring, reach=12.7, width=.85):
    p.lamp(ellipse(16, 16, reach), color=ring, width=width, halo=.7, hot=.12)
    dot = ellipse(16, 16, 6.9)
    p.lamp(dot, color=color, halo=1.1, hot=0)
    d = np.hypot(p.x-14.2, p.y-13.8)
    p.over((255, 255, 255), p.mask(dot)*np.clip(1-d/7, 0, 1)*.42)
    p.over((0, 0, 0), p.mask(dot)*np.clip((d-6)/9, 0, .35))


def exaburner(p):
    for s in (-1, 1):
        p.lamp([(16+s*u, v) for u, v in ((7.8, 5.5), (13.2, 5.5), (13.2, 24), (10.6, 26.4), (8.2, 24))],
               color="#35b80a", width=.95, halo=.6, hot=.25)
        p.lamp([(16+s*11.8, 7.6), (16+s*11.8, 23)], color="#1d6a06", width=.4, halo=.3, hot=0)
    hull = [(8.4, 3.5), (23.6, 3.5), (23.6, 22), (20.4, 27.4), (11.6, 27.4), (8.4, 22)]
    p.lamp(hull, color="#46ff0c", width=1, closed=True, halo=.7, hot=.4)
    p.lamp([(10, 5.2), (22, 5.2)], color="#1d6a06", width=.4, halo=.3, hot=0)


def lateral(p):
    for s in (-1, 1):
        p.lamp([(16+s*3, 12.6), (16+s*4, 12.8), (16+s*11.8, 15.4), (16+s*11.8, 15.9), (16+s*4, 18.4), (16+s*3, 18.6)],
               color="#f2c40a", halo=.9, hot=.35)
    p.lamp(rect(13, 3.4, 19, 28.6, .5), color="#7d5608", halo=.7, hot=0)
    p.lamp(rect(13.9, 4.6, 18.1, 27.4, .4), color="#ff6a08", halo=.4, hot=0)
    p.lamp(rect(15.2, 5.2, 16.8, 26.8, .3), color="#ff9a3c", halo=.3, hot=.4)


def coolant(p):
    p.lamp(rect(5, 4, 27, 6.1, .4), color="#b3b40a", halo=.5, hot=.1)
    for s in (-1, 1):
        def at(*points):
            return [(16+s*u, v) for u, v in points]

        p.lamp(at((9, 6), (11.4, 6), (12, 8.6), (12, 25.8), (6, 25.8), (4.6, 22.6), (6.6, 20.4), (4.6, 17.6),
                  (6.6, 15.4), (8.6, 12), (9.6, 9)), color="#999a08", halo=.4, hot=0)
        for v in (13.6, 18.6):
            p.lamp(at((6.9, v+.9), (6, v+2.2), (6.9, v+3.5)), color="#efff10", width=.7, halo=.35)
        p.lamp(at((10.9, 4.6), (10.9, 6.6), (11.7, 8.6), (11, 11)), color="#f2ff18", width=.7, halo=.35)
    p.over(tint("#4c1c02"), p.mask([(7, 6.4), (25, 6.4), (23, 12), (20.6, 17), (20.6, 25.8), (11.4, 25.8),
                                   (11.4, 17), (9, 12)]))
    for y, r in ((7, 9), (12, 6.8), (17, 4.4), (22, 4.4)):
        p.lamp([(16-r, y), (16+r, y), (16+r-.8, y+3), (16-r+.8, y+3)], color="#f2600a", halo=.4, hot=0)
        p.ink([(16-r+.6, y+.45), (16+r-.6, y+.45)], .35, "#ffb468", .85)
        p.lamp([(5, y+1.6), (27, y+1.6)], color="#b01e08", width=.5, halo=.3, hot=.15)
    p.lamp(rect(10, 26.2, 22, 28, .4), color="#c0c20c", halo=.5, hot=.15)


def jammer(p):
    """Broken phosphor strands over receiver static."""
    trace = np.zeros((60, 56))
    for a, b, wave, phase in ((8, 24, 2.2, 0), (17, 21, 2.4, 1.2), (41, 45, 3, 2.1), (47, 39, 2.4, .4)):
        for j in range(60):
            u = int(a+(b-a)*j/59+wave*sin(j*.42+phase)+p.rng.normal(0, .8))
            trace[j, u:u+3] = p.rng.uniform(.4, 1, 3)
    for y in (6, 21, 37, 53):
        for u in range(15, 41):
            v = int(y+3.4*sin(u*.5+y)+p.rng.normal(0, .8))
            trace[np.clip(v, 0, 58):v+2, u] = p.rng.uniform(.35, .9)
    trace *= p.rng.random(trace.shape) > .25
    trace = np.maximum(trace, (p.rng.random(trace.shape) > .96)*.2)
    field = np.zeros((p.h, p.w))
    field[S:31*S, 2*S:30*S] = np.kron(trace, np.ones((S//2, S//2)))
    p.over(tint("#4d7a17"), p.blur(field, .55)*.55)
    p.over(tint("#7fae2c"), field*.62)


def lockbreaker(p):
    p.lamp(rect(3, 2, 29, 30, 1.2), color="#058585", halo=.5, hot=0)
    p.over((0, 28, 34), p.mask(ellipse(16, 16, 9))*.35)
    for s in (-1, 1):
        for q in (-1, 1):
            for i in range(4):
                a, b = 1.4+i*1.6, 1+i*1.2
                p.ink([(16+s*a, 16+q*13), (16+s*a, 16+q*(11.4-i*.6)), (16+s*b, 16+q*(9.4-i*.7))], .34, "#02474e")
                p.ink([(16+s*12.4, 16+q*(2.6+i*1.4)), (16+s*(10-i*.5), 16+q*(2.6+i*1.4))], .34, "#02474e")
            p.rivets((16+s*8.8, 16+q*6.4), (16+s*6.6, 16+q*8.8), r=.42)
            x, y = 16+s*10, 16+q*10.2
            p.over(tint("#6f8080"), p.mask(ellipse(x, y, 2.6)))
            p.lamp(ellipse(x, y, 2), color=RED, halo=.5, hot=0)
            p.spot(x-.6, y-.7, .6, .6, .8, "#ffd2be")
        p.plate([(16+s*8, 13.4), (16+s*11.6, 16), (16+s*8, 18.6)], paint="#6d8c8c", bevel=.5, rim=.2)
    p.lamp(ellipse(16, 16, 7), color="#8cf4ff", halo=.9, hot=.3)
    p.over(tint("#25bdf2"), p.mask(ellipse(16, 16, 6)))
    p.over(tint("#08f4ff"), p.mask([*ellipse(16, 16, 5.7, None, 180, 360), *ellipse(16, 16, 3, None, 360, 180)]))
    p.ink([(16, 18), (16, 21.6)], 1, "#0ce4ff")
    p.ink(ellipse(16, 16, 3), .3, "#0878b8")
    p.lamp(ellipse(16, 16.2, 1.3), color="#c4faff", halo=.6)


def radar_screen(p):
    x, y = 16, 15.7
    for a, sx, sy in ((0, 1, 1), (90, -1, 1), (180, -1, -1), (270, 1, -1)):
        k = 1.08 if sy < 0 else .8
        u, v = x+sx, y+sy
        p.plate(ellipse(u, v, 12, None, a, a+90)+ellipse(u, v, 7.4, None, a+90, a),
                paint="#a3a8a8", bevel=1.2, k=k)
        p.plate(ellipse(u, v, 7.2, None, a+4, a+86)+ellipse(u, v, 5.2, None, a+80, a+10),
                paint="#3b3f40", bevel=.5, rim=.2, k=k)
        p.ink(ellipse(u, v, 9.8, None, a+5, a+85), .22, a=.75)
        for d in (30, 60):
            c, t = cos((a+d)*tau/360), sin((a+d)*tau/360)
            p.ink([(u+7.6*c, v+7.6*t), (u+11.8*c, v+11.8*t)], .28)
        p.plate([(x+sx*1.6, y+sy*2.8), (x+sx*2.8, y+sy*1.6), (x+sx*6.4, y+sy*4.4), (x+sx*4.4, y+sy*6.2)],
                paint=STEEL, bevel=.5, k=k)
    p.plate(rect(x-3.6, y-3.6, x+3.6, y+3.6, 1.5), paint="#8f9594", bevel=.9)
    p.plate(rect(x-1.8, y-1.8, x+1.8, y+1.8, .7), paint=IRON, bevel=.5, rim=.25)
    p.rivets((x-2.6, y-2.6), (x+2.6, y-2.6), (x-2.6, y+2.6), (x+2.6, y+2.6), r=.35)
    p.lamp(ellipse(x, y, .7), color="#d9a58c", halo=.4)


def lockwarn(p):
    for r in (12.6, 10.7):
        p.lamp(diamond(16, 16, r), color="#a80a06", width=.6, closed=True, halo=.5, hot=.05)
    p.lamp(diamond(16, 16, 9), color=RED, halo=.9, hot=0)
    p.over((255, 255, 255), p.mask(diamond(16, 16, 9))*np.clip(1-np.hypot(p.x-13.6, p.y-12.6)/7, 0, 1)*.4)
    for x in (3.1, 23):
        for y in (3.1, 23.1):
            p.lamp(rect(x, y, x+5.9, y+5.9, .3), color="#c40e08", halo=.6, hot=0)
            p.lamp(rect(x+.8, y+.8, x+5.1, y+5.1, .2), color=RED, halo=0, hot=0)
            p.ink([(x+1.2, y+1.2), (x+4.7, y+1.2)], .3, "#ff9a86", .8)


def ammo(p):
    for i, y in enumerate((6.5, 12, 17.5, 23)):
        thick = i % 2
        p.lamp([(8, y), (24, y)], color="#628c06" if thick else "#93e000",
               width=1.5 if thick else .8, halo=.4, hot=.1 if thick else .3)
        for x in (6.4, 25.6):
            if i == 3:
                p.over((2, 4, 2), p.mask(rect(x-2, y-1.8, x+2, y+1.8)))
                p.lamp(rect(x-1.6, y-1.5, x+1.6, y+1.5, .5), color="#5e8406", width=.7, closed=True, halo=.35, hot=0)
            else:
                p.lamp(rect(x-1.7, y-1.7, x+1.7, y+1.7, .6), color="#97e206", halo=.6, hot=.1)
                p.over(tint("#4c7404"), p.mask(rect(x-.6, y-.6, x+.6, y+.6)))
    p.lamp(rect(13.2, 4.4, 18.8, 25, .4), color="#6d9a06", halo=.6, hot=0)
    p.lamp(rect(14, 5, 18, 24.6, .3), color="#b4ff0a", halo=.3, hot=.3)


def chevrons(p, width=.95, color=RED):
    p.lamp([(12.6, 8.4), (5.2, 16.4), (10, 21)], color=color, width=width, halo=.6, hot=.12)
    p.lamp([(21.6, 12.2), (26, 16.6), (18.4, 24.4)], color=color, width=width, halo=.6, hot=.12)


def combat_scan(p):
    chevrons(p, .9, "#d20c08")
    p.lamp([(5.6, 16.4), (12, 16.4)], [(19.6, 16.4), (25.8, 16.4)], [(15.8, 6), (15.8, 13)], [(15.8, 20), (15.8, 27)],
           color="#c00a06", width=.85, halo=.5, hot=.1)
    p.lamp(rect(14.3, 3.6, 17.3, 9.2, .7), rect(14.3, 22.6, 17.3, 29.2, .7), color=RED, halo=.7, hot=.18)
    p.lamp(ellipse(15.8, 16.4, 3.7), color="#e01008", width=1, halo=.6, hot=.12)
    p.lamp(ellipse(5.8, 16.4, 1.1), ellipse(25.8, 16.4, 1.1), color=RED, halo=.6, hot=.3)


def pip(p, fog=False):
    line = "#ff4a38" if fog else RED
    if fog:
        cloud = .72+.3*p.noise(16, 12)+.06*p.noise(6, 5)
        fade = np.clip(1.15-p.y/27, .08, 1)
        p.over(np.array([4., 158, 112])*(cloud*fade)[..., None]+np.array([0., 14, 14]), p.mask(rect(2, 1, 30, 31)))
    p.lamp(rect(4, 2, 28, 3.9, .3), color="#1454e0" if fog else "#1622e0", halo=.5, hot=.08)
    p.ink([(4.6, 2.5), (27.4, 2.5)], .3, "#7c92ff", .8)
    p.lamp(rect(5, 5, 27, 6, .2), color="#7ba51e", halo=.4, hot=.15)
    p.lamp(ellipse(16, 9.4, 1.9), color="#ff9068" if fog else line, width=1, halo=.6, hot=.15)
    p.lamp(diamond(16, 20.7, 11.2, 7.2), color=line, width=.85, closed=True, halo=.6, hot=.12)
    p.lamp(rect(14.9, 19.4, 17.9, 22.6, .8), color=line, halo=.8, hot=.35)


def key_signal(p):
    for r, ry, c in ((12.8, 10.6, "#7a0805"), (11, 9.6, "#6a0705"), (9, 8.6, "#600604"), (7, 7.4, "#520504")):
        p.lamp(ellipse(16, 16.4, r, ry), color=c, width=.45, halo=.35, hot=0)
    for s in (-1, 1):
        for q in (-1, 1):
            x, y = 16+s*12.4, 16+q*13.1
            near = 16+s*3.9, 16+q*4.4
            p.lamp([(x, y), near], color="#b20c07", width=.85, halo=.5, hot=.08)
            p.lamp(rect(x-1.4, y-1.5, x+1.4, y+1.5, .4), color=RED, halo=.7, hot=.25)
            p.lamp(ellipse(*near, 1.1), color=RED, halo=.6, hot=.25)


def targeting(p):
    chevrons(p)
    p.lamp([(5.6, 16.6), (25.6, 16.6)], color="#d80e08", width=.95, halo=.6, hot=.15)
    p.lamp(rect(14.4, 4, 16.8, 28.2, .3), color="#e8120a", halo=.8, hot=.25)


def tracking(p):
    p.lamp(ellipse(16, 15.6, 9.1), color="#e0120a", width=.85, halo=.7, hot=.15)
    for r, half, color, quarters in ((11, 17, "#9c0b07", (0, 90, 180, 270)), (12.2, 11, "#660604", (0, 180))):
        for a in quarters:
            p.lamp(ellipse(16, 15.6, r, None, a-half, a+half), color=color, width=.6, halo=.4, hot=0)
    for s in (-1, 1):
        for q in (-1, 1):
            corner = [(16+s*u, 15.6+q*v) for u, v in ((13, 13.4), (9.2, 13.4), (9.2, 11.8), (11.9, 11.8),
                                                     (11.9, 9.4), (13, 9.4))]
            p.lamp(corner, color="#d2100a", halo=.6, hot=.1)


def weapon_links(p):
    for s in (-1, 1):
        p.lamp([(16, 14.5), (16+s*6, 14.5), (16+s*6, 23.4)], color="#5c8c06", width=.9, halo=.45, hot=0)
        p.lamp(ellipse(16+s*6, 25.4, 1.7), color="#76ac08", width=.75, halo=.5, hot=.05)
        p.lamp([(16+s*9, 7), (16+s*9, 12.5), (16, 12.5)], color="#96da08", width=.95, halo=.5, hot=.2)
        p.lamp(ellipse(16+s*9, 6.5, 2.1), color="#b4ff14", halo=.8, hot=.45)
    p.lamp(ellipse(16, 13.5, 2), color="#b4ff14", halo=.8, hot=.45)


ART = {
    "GLINTLSR": glint, "CUTLASER": cutter, "DEIMSLSR": deimos, "INDUSLSR": industrial,
    "XCMBTLSR": combat, "MNINGLSR": mining, "PULSRLSR": pulse, "RAIL_GUN": rail,
    "TITBLAST": titan, "PLASBOLT": plasbolt, "PLASCHRG": plascharge, "PLASBOMB": plasbomb,
    "PLASRCKT": plasrocket, "SECOTORP": second_coming, "SHLDDIRP": shield_disruptor,
    "FISTMISL": fist, "HELOSRKT": helios, "MSLHEAVY": heavy_missile, "MSLSWARM": swarm,
    "SLAGMISL": slag, "TESLADRT": tesla, "CRNADEVC": corona, "EMPBURST": emp,
    "TRACWAVE": tracer, "INRTMINE": inert, "POWRMINE": powered, "RMOTMINE": remote,
    "SHLDMINE": shield_mine, "ICN_BLAST": hud_blaster, "ICN_HLASR": hud_heavy,
    "ICN_LLASR": hud_light, "ICN_RAIL": hud_rail, "ICN_SECO": hud_seco,
    "ICN_STNGR": hud_stinger, "ICN_TCANN": hud_titan, "RADSCREN": radar_screen,
}
CARDS = {
    "BURNCARD": burncard, "BURNDEVC": partial(disc, color="#f80d08", ring="#8a0a07", width=.7),
    "EXAFBURN": exaburner, "LATTHRST": lateral, "SPEDINCR": coolant, "EWJAMING": jammer,
    "LOCKDEFN": lockbreaker, "LOCKWARN": lockwarn,
    "SHLDMNGT": partial(disc, color="#2ff6fa", ring="#3fc4cc", width=1),
    "SMRTSHLD": partial(disc, color="#087af2", ring="#3d9ea2", reach=12.1, width=1.5),
    "AMMOHOLD": ammo, "ENCMBSCN": combat_scan, "ENFOGRDR": partial(pip, fog=True),
    "KYSIGSCN": key_signal, "PIPCARD": pip, "TARGCARD": targeting, "TRCKENHN": tracking,
    "WEPNMGMT": weapon_links,
}


def render(name):
    p = Studio(32 if name in CARDS or name == "RADSCREN" else 64, name)
    if name in CARDS:
        card(p, CARDS[name])
    else:
        ART[name](p)
    return p.finish()
