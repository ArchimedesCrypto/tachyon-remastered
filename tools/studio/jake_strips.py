"""Personnel CRT studies. Run python -m tools.studio.jake_strips to paint offline.

Optional --archive PATH regenerates the draw header and private proof only.
No archive pixels are used by the painter.
"""

import argparse
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/studies/jake_strips/r01"
SOURCE = ROOT / "assets/studies/portraits/r01/jakeface.png"
THEMES = {
    "JAKE": ("violet", (98, 1, 243)),
    "JAKEA": ("amber", (247, 140, 0)),
    "JAKEG": ("green", (24, 214, 41)),
}
HERO = 28


def rgb(a):
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def save(im, name):
    data = BytesIO()
    im.save(data, "PNG")
    (OUT / (name + ".png")).write_bytes(scrub.strip_png_text(data.getvalue()))


def eyes():
    with Image.open(SOURCE) as im:
        return im.convert("RGB").crop((181, 202, 345, 258))


def pilot():
    """Paint on a 256-unit grid. Each facet takes a ramp along its local light axis."""
    rng = np.random.default_rng(155)
    scale = 4
    im = Image.new("RGBA", (1024, 1024))

    def shape(points, colors, axis=(0, 1)):
        path = np.array(points).reshape(-1, 2) * scale
        x, y = path.min(0)
        w, h = path.max(0) - (x, y) + 1
        mask = Image.new("L", (w, h))
        ImageDraw.Draw(mask).polygon((path - (x, y)).flatten().tolist(), 255)
        shades = colors.split()
        stops = np.array([list(bytes.fromhex(c)) for c in shades])
        dx, dy = axis
        t = dx * np.arange(w)[None, :] / w + dy * np.arange(h)[:, None] / h
        t = (t - t.min()) / max(np.ptp(t), 0.001)
        paint = rgb(np.stack([np.interp(t, np.linspace(0, 1, len(v)), v) for v in stops.T], -1))
        im.paste(paint, (x, y), mask)

    def line(points, color, width=1):
        ImageDraw.Draw(im).line(
            [round(v * scale) for v in points], "#" + color, round(width * scale), "curve"
        )

    # Undershirt, neck and flight harness
    shape(
        [48, 131, 87, 114, 112, 109, 162, 117, 192, 128, 177, 252, 70, 252],
        "e1edf2 77889d 272735 15141c 0b0a10",
        (-0.25, 1),
    )
    shape(
        [98, 73, 144, 77, 144, 105, 152, 116, 134, 130, 116, 126, 87, 115, 98, 104],
        "fb8150 d99e78 754d40 27232c d6b39d ffe9d5",
        (1, -0.2),
    )
    shape([100, 77, 143, 84, 137, 108, 130, 117, 115, 110], "1e1618 251e23 876f67")
    line([86, 115, 110, 126, 134, 132, 154, 116], "b4bfcd", 3)
    shape([150, 117, 162, 116, 183, 125, 176, 192, 159, 187, 169, 136], "353340 746b58 19181e")
    line([165, 120, 175, 137, 169, 176], "1c1b23", 3)
    line([168, 137, 181, 142], "222129", 4)
    shape([54, 124, 79, 110, 120, 147, 185, 252, 145, 252, 96, 166], "171724 565969 272934 17151a", (1, -0.5))
    for i in (0, 21, 43, 70, 98):
        x, y = 60 + i, 127 + i * 1.12
        line([x, y, x + 18, y - 14], "0a0b12", 5)
        line([x, y - 2, x + 18, y - 16], "858693", 1)
        line([x + 6, y - 7, x + 9, y - 9], "c5d8e8", 2)
    shape([73, 176, 125, 151, 176, 161, 178, 195, 91, 194], "42434a 17171c 0c0c11")

    # Far sleeve and fingers on the biceps
    shape([182, 123, 194, 124, 204, 129, 213, 141, 219, 161, 184, 162], "91a5b9 e6eff7 b2c1ce", (1, -0.4))
    skin = "ffe1c4 cfaf99 a18170 513f39 241f25"
    shape(
        [180, 171, 191, 161, 209, 154, 218, 160, 230, 185, 232, 198, 226, 216, 215, 222, 190, 208],
        "b3998d d5b9a7 fff2e2",
        (1, -0.2),
    )
    shape([165, 176, 189, 159, 210, 155, 217, 160, 217, 171, 199, 183, 175, 190], skin)
    for i in range(4):
        line(
            [
                187 + i * 5,
                166 + i * 3,
                201 + i * 4,
                158 + i * 4,
                209 + i * 2,
                157 + i * 4,
                214 + i * 1.6,
                161 + i * 4,
            ],
            "614538",
            1.6,
        )
        line([188 + i * 5, 164 + i * 3, 203 + i * 4, 157 + i * 4, 209 + i * 2, 156 + i * 4], "efcfb7", 1)
    shape([154, 179, 183, 162, 205, 179, 188, 206], "14141c 52545a 16161b")

    # Near sleeve, tattoo and crossed forearms
    shape(
        [25, 170, 69, 147, 79, 178, 75, 201, 55, 237, 44, 231, 30, 210, 25, 198],
        "f38a4d e3ab87 c29a7b 855744 37262a",
        (1, -0.4),
    )
    shape(
        [
            27,
            186,
            50,
            164,
            47,
            183,
            40,
            189,
            44,
            202,
            36,
            195,
            33,
            208,
            32,
            193,
            29,
            189,
            34,
            192,
            39,
            182,
            44,
            181,
            46,
            171,
            31,
            185,
            28,
            196,
        ],
        "120f1b 3c3032",
    )
    shape(
        [
            24,
            184,
            26,
            163,
            24,
            153,
            27,
            140,
            33,
            131,
            44,
            125,
            55,
            124,
            66,
            129,
            73,
            142,
            79,
            171,
            69,
            164,
            60,
            163,
            39,
            171,
        ],
        "f7ac87 b6cada d1dfe6 64778d",
        (1, -0.23),
    )
    line([25, 181, 40, 170, 57, 163, 70, 163, 78, 168], "758496", 1)
    line([33, 173, 46, 160, 61, 155, 48, 163], "e3e1df", 1.5)
    shape(
        [42, 222, 55, 201, 79, 196, 136, 182, 170, 203, 127, 221, 83, 236, 56, 241, 48, 237],
        "8d6c57 caa88e 795f51 231f23",
        (0.29, 1),
    )
    line([49, 232, 55, 238, 79, 235], "dd8856", 1)
    shape(
        [77, 194, 82, 175, 106, 166, 130, 166, 144, 201, 104, 195], "101016 363642 101116 090910", (0.45, 1)
    )
    for i in range(3):
        line([81, 180 + i * 6, 98, 173 + i * 6, 110, 172 + i * 6], "4d5058", 1)
    shape(
        [
            126,
            166,
            158,
            170,
            187,
            174,
            205,
            181,
            224,
            194,
            229,
            205,
            226,
            217,
            219,
            222,
            193,
            221,
            164,
            212,
            130,
            197,
        ],
        "edd7bf bba08a a78c7a 70574a 251f21",
        (-0.42, 1),
    )
    shape([150, 173, 186, 176, 201, 182, 222, 199, 199, 192], "d2b8a1 ad9481")
    line([206, 184, 225, 198, 229, 206], "f9e1ce", 1.5)

    # Jaw, planes of the cheeks, warm kicker and cool rim
    shape([89, 55, 96, 54, 101, 76, 95, 78, 90, 69], "fa8f5d 8d4734", (1, 0))
    shape(
        [94, 27, 147, 22, 152, 45, 151, 64, 146, 84, 136, 98, 120, 99, 102, 88, 96, 76, 93, 51],
        "f7834a b8815f caa88c e3c8b0 b28f7e fde9da",
        (1, -0.12),
    )
    shape(
        [96, 61, 107, 70, 118, 73, 116, 83, 126, 93, 141, 86, 136, 98, 120, 99, 102, 88],
        "b57957 9f725c 493738 2d272b",
        (0.24, 1),
    )
    shape([130, 76, 142, 63, 150, 61, 144, 83, 138, 94], "fcdfcb b48f7c 53434a")
    shape([110, 68, 121, 64, 119, 73, 114, 79], "d4ac8e 805846")
    shape([122, 58, 130, 55, 135, 72, 128, 75, 119, 72], "7f5140 c79979 ffe8d0", (1, -0.1))
    shape([119, 72, 125, 71, 130, 73, 134, 71, 132, 74, 128, 75], "241b1c 654537")
    shape([117, 84, 124, 80, 134, 81, 138, 85, 130, 83], "362023 5e4039")
    line([122, 85, 130, 85, 133, 86], "deb098", 1)
    line([123, 88, 131, 88], "65453d", 1.5)
    line([148, 61, 145, 80, 140, 87], "ffece2", 1.1)
    eye = ImageOps.autocontrast(eyes(), cutoff=1).resize((180, 63), Image.Resampling.LANCZOS)
    mask = Image.new("L", eye.size)
    draw = ImageDraw.Draw(mask)
    for x in (46, 144):
        draw.ellipse((x - 44, 5, x + 42, 55), 255)
    im.paste(eye, (416, 193), mask.filter(ImageFilter.GaussianBlur(6)))
    # Swept-back hair, individual locks follow the same part
    shape(
        [
            91,
            57,
            85,
            42,
            86,
            26,
            96,
            12,
            113,
            7,
            136,
            9,
            148,
            5,
            154,
            26,
            154,
            48,
            151,
            60,
            147,
            35,
            128,
            37,
            106,
            33,
            101,
            39,
            100,
            55,
            97,
            66,
        ],
        "b35e39 312c35 151522 24242e 484959",
        (1, -0.2),
    )
    for _ in range(200):
        x = rng.uniform(87, 152)
        y = 34 + max(0, 103 - x) * 0.9 + rng.normal()
        dx = min(153 - x, rng.uniform(7, 24))
        if x < 98:
            dx = rng.uniform(-2, 5)
        top = 7 + max(0, 104 - x) * 1.1 + max(0, x - 146) * 2 + rng.normal(0, 2)
        color = rng.choice(["191821", "282a35", "424351", "525564", "16141f"])
        line([x, y, x + dx * 0.28, y * 0.54 + top * 0.46, x + dx, top], color, rng.uniform(0.3, 1.25))
    line([91, 55, 86, 39, 88, 25, 95, 15], "df8051", 0.85)
    line([151, 56, 154, 35, 151, 18], "9bacc6", 0.8)
    im = im.resize((512, 512), Image.Resampling.LANCZOS)
    a = np.asarray(im)
    painted = rgb(a[:, :, :3] + rng.normal(0, 3.5, (512, 512, 1)))
    painted.putalpha(im.getchannel("A"))
    return painted


def unit(t):
    return np.clip(t, 0, 1)


def mesh(im, x, y):
    # Bend the graticule around the brow, chest, deltoids and forearms.
    z = np.zeros_like(x)
    for u, v, w, h, depth in (
        (121, 49, 34, 48, 21),
        (127, 70, 8, 16, 6),
        (124, 85, 17, 12, 4),
        (122, 113, 28, 25, 9),
        (119, 170, 76, 58, 32),
        (52, 167, 30, 45, 13),
        (198, 158, 25, 40, 11),
        (82, 217, 47, 18, 10),
        (180, 195, 49, 20, 11),
    ):
        z += depth * np.exp(-(((x - u) / w) ** 2) - ((y - v) / h) ** 2)
    grey = im.convert("L")
    relief = np.asarray(grey.filter(ImageFilter.GaussianBlur(3))) / 255.0
    z += 4 * relief
    dy, dx = np.gradient(z)
    edge = np.asarray(grey.filter(ImageFilter.FIND_EDGES)) / 255.0
    u = x + 7 * dx + 1.3 * np.sin(y / 12)
    v = y - 0.53 * z + 3 * dy
    grid = np.minimum(abs(np.sin(0.76 * u)), abs(np.sin(0.81 * v)))
    light = 18 + 95 * relief + 172 * unit(1 - grid * 2.35) + 125 * edge
    return light + 70 * unit((y - 150) / 25) * unit((235 - y) / 27) * relief


def sequence(im, theme, tint):
    rng = np.random.default_rng(2000)
    y, x = np.mgrid[:512, :512].astype("float32") / 2
    grain = rng.standard_normal(x.shape).astype("float32")
    scan = np.cos(np.pi * y)
    alpha = np.asarray(im.getchannel("A")) / 255.0
    hero = np.asarray(im.convert("RGB"))
    wire = mesh(im, x, y) * (1 + 0.09 * scan + 0.1 * grain)
    phosphor = np.array([0.14, 1, 0.055])
    # Soft shoulders of the projected green screen, and brighter side rails
    inside = unit(np.minimum(x - 18, 237 - x))
    field = (
        34
        + 56 * (abs(x - 128) / 110) ** 5
        + 17 * np.exp(-(((x - 128) / 17) ** 2))
        + 6 * np.cos(y / 16)
        + grain * 2
        + 4 * scan
    ) * inside
    frame = Image.new("L", im.size)
    ImageDraw.Draw(frame).rounded_rectangle((0, 0, 511, 517), 15, outline=255, width=3)
    rim = np.asarray(frame) / 255.0
    bg = 0.046 + 0.055 * y / 256 + 0.025 * scan + 0.009 * grain + 0.008 * np.cos(x * 2)
    base = np.maximum(bg, rim)[..., None] * tint
    # The amber transfer reaches full brightness one frame earlier.
    amber = int(theme == "amber")
    for i in range(35):
        step = i + amber
        front = (i - 1) * 32.8 - 9
        gain = unit((front + 33 - y) / 70) * unit((y + 6) / 19) * unit((269 - y) / 24)
        if i == 0:
            gain *= 0
        if step >= 10:
            gain = unit((y + 6) / 19) * unit((269 - y) / 24)
        first = (24, 56, 89, 122, 155, 188, 220, 246, 266)
        second = (33, 66, 100, 133, 166, 199, 232, 265, 298, 331)
        beam = None
        if 13 <= step <= 21:
            beam = first[step - 13]
        if step >= 25:
            beam = second[min(step - 25, 9)]
        build = unit(((beam if step <= 21 and beam else 300) - y) / 6) if step >= 13 else 0
        # Colour trails the second beam by about 67 rows. The intervening
        # band still shows the phosphor silhouette with a grainy leading edge.
        reveal = np.zeros_like(y)
        illuminated = wire
        if step >= 25:
            reveal = unit((beam - y - 55 + grain * 9) / 24)
            flash = unit((beam - y) / 8) * (1 - reveal)
            illuminated = wire + flash * (181 - wire * 0.92 + grain * 18)
        if step >= 34:
            reveal[:] = 1
        wash = 1 - unit((beam - y) / 65) if step >= 25 else 1
        if step >= 34:
            wash = 0
        back = base + (field * gain * wash)[..., None] * phosphor
        fg = illuminated[..., None] * phosphor * (1 - reveal[..., None]) + reveal[..., None] * hero
        opacity = (alpha * build)[..., None]
        color = back * (1 - opacity) + fg * opacity
        if beam and step < 32:
            dist = abs(y - beam)
            glow = np.exp(-((dist / 11) ** 2)) * unit(np.minimum(x - 6, 250 - x) / 12)
            bar = unit(7 - abs(dist + grain * 0.55)) * unit(np.minimum(x - 12, 244 - x) / 6)
            color += glow[..., None] * [12, 64, 9]
            color += bar[..., None] * ([40, 192, 35] - color)
        yield rgb(color)


def strips():
    im = pilot()
    for theme, tint in THEMES.values():
        atlas = Image.new("RGB", (1792, 1280))
        for i, frame in enumerate(sequence(im, theme, tint)):
            if i == HERO - int(theme == "amber"):
                save(frame.convert("RGBA"), "jake_keyframe_" + theme)
            atlas.paste(frame.resize((256, 256), Image.Resampling.LANCZOS), (i % 7 * 256, i // 7 * 256))
        save(atlas, "jake_strip_sheet_" + theme)


def face():
    """Crimson negative. Brush knots give centre, half-width and pigment value."""
    rng = np.random.default_rng(194)
    canvas = Image.new("L", (2880, 2160))

    def brush(*knots):
        nonlocal canvas
        layer = Image.new("L", canvas.size)
        draw = ImageDraw.Draw(layer)
        path = np.array((knots[0], *knots, knots[-1]), dtype=float)
        p, q, r, s = (path[i : i + len(knots) - 1, None] for i in range(4))
        t = np.linspace(0, 1, 30, endpoint=False)[None, :, None]
        samples = q + 0.5 * t * (r - p + t * (2 * p - 5 * q + 4 * r - s + t * (3 * (q - r) + s - p)))
        xy = samples.reshape(-1, 4)
        centre = xy[:, :2]
        normal = np.gradient(centre, axis=0)[:, ::-1] * (1, -1)
        normal /= np.maximum(0.001, np.linalg.norm(normal, axis=1)[:, None])
        radius = np.maximum(0.01, xy[:, 2])
        # Lay down translucent-looking bristles in layers from edge to ridge.
        for offset in np.linspace(1, 0, round(radius.max() * 4) + 5):
            for side in (-1, 1):
                drift = offset + rng.normal(0, 0.043)
                wobble = np.interp(
                    np.arange(len(radius)),
                    np.arange(0, len(radius), 12),
                    rng.normal(0, 0.035, len(radius[::12])),
                )
                points = (centre + normal * (radius * side * (drift + wobble))[:, None]) * 4.5
                strength = (1 - offset**1.6) ** 0.78 * rng.uniform(0.64, 1.3)
                ink = np.clip(xy[:, 3] * strength, 0, 255).astype(int)
                coords = points.astype(int).tolist()
                for i in range(0, len(coords) - 1, 3):
                    draw.line(sum(coords[i : i + 4], []), int(ink[i]), 4)
        canvas = ImageChops.lighter(canvas, layer)

    # Crown and heavy orbital arcs
    brush((157, 57, 0, 28), (221, 23, 5, 67), (278, 16, 6, 91), (352, 28, 5, 48), (457, 81, 0, 12))
    brush((179, 74, 0, 6), (221, 34, 2, 24), (295, 31, 4, 62), (386, 52, 10, 83), (435, 86, 1, 53))
    brush(
        (109, 164, 0, 38),
        (156, 112, 12, 108),
        (230, 77, 17, 205),
        (307, 69, 21, 164),
        (367, 84, 17, 84),
        (411, 118, 1, 9),
    )
    brush((125, 172, 0, 28), (207, 105, 2, 42), (276, 94, 5, 53), (358, 116, 3, 39), (385, 125, 0, 3))
    brush((354, 147, 0, 16), (399, 124, 13, 55), (443, 115, 12, 40), (468, 137, 0, 12))
    brush((148, 222, 0, 5), (188, 154, 2, 58), (237, 118, 5, 49), (222, 134, 1, 26))
    brush((172, 192, 0, 10), (209, 159, 6, 49), (269, 150, 3, 32), (300, 159, 0, 21))
    # Right cheek curls into the underside of the nose
    brush((477, 140, 0, 9), (465, 220, 33, 58), (445, 289, 24, 47), (403, 365, 5, 22), (386, 407, 0, 3))
    brush((366, 149, 0, 18), (409, 216, 46, 127), (415, 260, 36, 95), (399, 301, 24, 51), (365, 323, 0, 13))
    brush((452, 149, 0, 23), (446, 200, 31, 112), (433, 247, 28, 91), (409, 279, 8, 18), (391, 284, 0, 4))
    brush((383, 165, 0, 24), (416, 198, 13, 130), (410, 243, 9, 152), (399, 253, 0, 13))
    brush((330, 101, 0, 12), (317, 128, 12, 86), (346, 165, 18, 101), (370, 214, 8, 46), (382, 274, 0, 13))
    # Left cheekbone, jaw and nasolabial fold
    brush(
        (163, 360, 0, 53),
        (157, 287, 21, 79),
        (191, 218, 30, 116),
        (248, 185, 25, 129),
        (329, 169, 6, 64),
        (355, 175, 0, 6),
    )
    brush(
        (163, 353, 0, 21),
        (185, 266, 28, 111),
        (213, 230, 47, 215),
        (269, 191, 32, 205),
        (315, 179, 32, 151),
        (349, 209, 21, 50),
        (349, 265, 0, 3),
    )
    brush((183, 255, 0, 45), (206, 310, 29, 108), (225, 370, 29, 97), (256, 415, 17, 75), (296, 451, 0, 36))
    brush(
        (161, 292, 0, 18),
        (200, 249, 37, 198),
        (228, 224, 40, 238),
        (263, 201, 24, 240),
        (300, 177, 6, 140),
        (320, 174, 0, 26),
    )
    brush((282, 199, 0, 27), (255, 233, 7, 33), (237, 278, 11, 71), (247, 341, 19, 151), (269, 396, 0, 25))
    brush(
        (261, 374, 0, 29),
        (253, 302, 15, 134),
        (276, 246, 16, 133),
        (309, 203, 21, 174),
        (337, 182, 3, 105),
        (349, 187, 0, 46),
    )
    brush((270, 275, 0, 88), (290, 232, 11, 145), (316, 208, 17, 133), (334, 232, 15, 65), (327, 265, 0, 17))
    # Broken vermilion bands around the black mouth
    brush((268, 343, 0, 17), (287, 285, 25, 175), (316, 293, 24, 127), (375, 308, 33, 65), (435, 276, 0, 8))
    brush((278, 337, 0, 14), (308, 305, 18, 123), (357, 319, 16, 65), (417, 335, 3, 27), (420, 362, 0, 9))
    brush((274, 322, 0, 62), (294, 274, 6, 140), (328, 293, 6, 90), (383, 301, 4, 54), (409, 287, 0, 12))
    brush((274, 272, 0, 77), (293, 251, 6, 3), (316, 264, 4, 4), (348, 269, 0, 11))
    brush((327, 266, 0, 14), (369, 258, 4, 8), (361, 209, 5, 18), (349, 196, 0, 7))
    brush((400, 382, 0, 2), (372, 436, 1, 12), (339, 455, 2, 16), (302, 454, 0, 1))
    soft = canvas.filter(ImageFilter.GaussianBlur(3.7))
    value = 0.58 * np.asarray(soft, dtype="f") + 0.42 * np.asarray(canvas, dtype="f")
    # A ghost of the pilot's brow in the two occluded eye sockets
    brow = ImageOps.invert(eyes().convert("L")).resize((1280, 351))
    value[392:743, 790:2070] += np.asarray(brow) * 0.038 * np.outer(np.hanning(351), np.hanning(1280))
    for size, amount in [(5, 0.075), (2, 0.053), (1, 0.046)]:
        noise = rgb(rng.normal(128, 40, (2160 // size, 2880 // size))).resize(
            canvas.size, Image.Resampling.BICUBIC
        )
        value *= 1 + (np.asarray(noise, dtype="f") - 128) * (amount / 40)
    ramp = [
        (0, 0, 0),
        (64, 0, 10),
        (159, 0, 23),
        (216, 4, 35),
        (247, 37, 42),
        (255, 120, 77),
        (255, 209, 153),
        (255, 245, 212),
    ]
    return Image.merge(
        "RGB", [rgb(np.interp(value, [0, 30, 75, 111, 145, 188, 228, 255], v)) for v in zip(*ramp)]
    )


def caption(mask, text, x, y, pitch, height, italic=False):
    font = ImageFont.load_default(64)
    for i, char in enumerate(text):
        if char == " ":
            continue
        tile = Image.new("L", (90, 90))
        ImageDraw.Draw(tile).text((2, 2), char, 255, font=font, stroke_width=1)
        width = round(pitch * 0.61)
        if char in "I-":
            left = round(x + i * pitch)
            if char == "I":
                ImageDraw.Draw(mask).rectangle(
                    (left + width // 2 - 1, y, left + width // 2 + 2, y + height - 1), 255
                )
            else:
                ImageDraw.Draw(mask).rectangle(
                    (left, y + height // 2, left + width, y + height // 2 + 2), 255
                )
            continue
        letter = tile.crop(tile.getbbox()).resize((width, height), Image.Resampling.LANCZOS)
        if italic:
            letter = letter.transform(
                (width + 6, height), Image.Transform.AFFINE, (1, 0.13, -5, 0, 1, 0), Image.Resampling.BICUBIC
            )
        mask.paste(letter, (round(x + i * pitch), y))


def tns():
    rng = np.random.default_rng(64)
    y, x = np.mgrid[:644, :1024].astype("f") / 4
    phase = rng.standard_normal(161)[y.astype(int)]
    u = x + 3 * phase + 8 * np.sin(y * 0.12)
    radius = ((u - 127) / 33) ** 2 + ((y - 56) / 55) ** 2
    head = unit(3 - radius * 2)
    shoulder = unit((y - 98 - 0.49 * abs(u - 127)) / 5)
    signal = np.exp(-(((u - 130) / 19) ** 2)) * head + 0.8 * np.exp(-(((u - 147) / 11) ** 2)) * shoulder
    # Interlaced fragments of the bust behind the failed video signal.
    bust = pilot().getchannel("A").crop((0, 0, 512, 292)).resize((1024, 584))
    body = np.pad(np.asarray(bust, dtype="f") / 255, ((0, 60), (0, 0)))
    signal += 0.13 * body * (0.55 + 0.45 * np.cos(x * 0.67 + y * 0.14))
    signal += 0.36 * np.exp(-(((u - 94 + 0.53 * (y - 88)) / 6) ** 2)) * unit((y - 83) / 12)
    signal += 0.22 * np.exp(-(((u - 206 + 0.48 * (y - 97)) / 3) ** 2))
    scan = (0.5 + 0.5 * np.cos(0.81 * y + 0.006 * x)) ** 9
    flicker = (0.5 + 0.5 * np.cos(1.61 * y + phase * 0.24)) ** 8
    vignette = unit((139 - y) / 4) * unit((y - 2) / 5) * unit((x - 10) / 3)
    streak = scan * (0.3 + 0.7 * np.cos(x * 0.021 + y * 0.042) ** 2) + 0.24 * flicker
    grain = rng.normal(0, 1, x.shape)
    picture = signal * (0.08 + 1.3 * flicker + 1.3 * scan) + 0.015 * grain + 0.11 * streak
    picture *= vignette * unit(0.86 + phase * 0.15 + 0.2 * np.sin(x * 0.1 + y * 0.13))
    base = picture[..., None] * [215, 426, 925] + streak[..., None] * [90, 14, 97]
    base += [8, 1, 26] + (22 * signal * grain)[..., None]
    base *= np.maximum(0.17, vignette[..., None])
    for a, b, w in [(3, 13, 113), (16, 24, 194), (141, 154, 250)]:
        base[(y >= a) & (y < b) & (x < w)] *= 0.05
    result = Image.new("RGB", (1024, 1024), "yellow")
    for green in (True, False):
        mask = Image.new("L", (1024, 644))
        d = ImageDraw.Draw(mask)
        if green:
            caption(mask, "BAD PERSONNEL SCAN", 16, 17, 23.6, 25)
            caption(mask, "SYS ERROR 64 MISSING PARAMETERS 45-HV00", 13, 69, 19.6, 21)
            for start, end in [(45, 65), (74, 85), (95, 115), (125, 155)]:
                d.rectangle((20, start * 4, 32, end * 4), 205)
            color = [87, 157, 76]
        else:
            caption(mask, "PHOTO IMAGE NOT AVAILABLE", 83, 572, 36.2, 40, True)
            d.ellipse((885, 13, 1001, 129), outline=255, width=11)
            caption(mask, "?", 925, 43, 65, 57)
            color = [254, 9, 4]
        light = np.asarray(mask) / 255 + 0.65 * np.asarray(mask.filter(ImageFilter.GaussianBlur(6))) / 255
        base += light[..., None] * color
    base *= (1 + 0.11 * np.cos(y * np.pi * 2) + 0.038 * grain)[..., None]
    result.paste(rgb(base))
    return result


def draw_key(image, transparent=False, rows=None):
    """FNV-1a over little-endian ARGB1555. Only padding is zero on opaque pages."""
    r, g, b = np.asarray(image.convert("RGB"), dtype="<u2").transpose(2, 0, 1) >> 3
    words = 0x8000 | (r << 10) | (g << 5) | b
    if transparent:
        words[np.asarray(image) == 0] = 0
    if rows:
        words = np.pad(words, ((0, rows - image.height), (0, 0)))
    tag = 14695981039346656037
    for byte in words.astype("<u2").tobytes():
        tag = ((tag ^ byte) * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return tag


def tiles(page):
    for y in (0, 256):
        for x in (0, 256, 512):
            yield draw_key(page.crop((x, y, min(x + 256, 640), min(y + 256, 480))), rows=256)


def key_header(images):
    lines = [
        "// SPDX-License-Identifier: LGPL-2.1-or-later",
        "// Generated by tools.studio.jake_strips --archive (little-endian ARGB1555).",
        "#pragma once",
        "#include <stdint.h>",
        "",
        "namespace jake_strip_keys {",
        "// Opaque 640x480 source fingerprint, then the six Glide draw keys in",
        "// row-major order. Right column 128 wide, bottom row padded to 256.",
    ]
    seen = set()

    def literal(tag):
        if tag in seen:
            raise ValueError("Draw-key collision")
        seen.add(tag)
        return f"0x{tag:016x}ULL"

    lines.append(f"constexpr uint64_t FACE = {literal(draw_key(images['FACE']))};")
    lines.append("constexpr uint64_t FACE_tiles[6] = {")
    lines.extend(f"    {literal(tag)}," for tag in tiles(images["FACE"]))
    lines += ["};", "// TNS panel, opaque and index-zero transparent upload variants."]
    for clear in (False, True):
        tag = draw_key(images["TNS_FINA"], clear)
        name = "TNS_FINA_clear" if clear else "TNS_FINA"
        lines.append(f"constexpr uint64_t {name} = {literal(tag)};")
    lines += [
        "// Cell zero identifies the strip. Five trailing blank cells are omitted.",
        "struct Strip { uint64_t cell0; unsigned width, height, occupied, columns, hero; };",
    ]
    for name, (theme, _) in THEMES.items():
        strip = images[name]
        if strip.size != (256, 10240) or np.asarray(strip)[8960:].any():
            raise ValueError("Unexpected strip geometry")
        key = literal(draw_key(strip.crop((0, 0, 256, 256))))
        hero = HERO - int(theme == "amber")
        lines.append(f"constexpr Strip {name} = {{{key}, 256, 10240, 35, 7, {hero}}}; // {theme}")
    return "\n".join(lines + ["}", ""])


def proof(archive):
    from tachyon.archive import Region, directory

    images = {}
    with archive.open("rb") as stream:
        _, entries = directory(Region(stream, archive.name, 0, archive.stat().st_size))
        for name in (*THEMES, "FACE", "TNS_FINA"):
            entry = entries[name + ".PCX"]
            with Image.open(BytesIO(entry.read(0, entry.size)), formats=["PCX"]) as pcx:
                if pcx.mode != "P":
                    raise ValueError("Expected indexed PCX")
                images[name] = pcx.copy()
    (ROOT / "tools/glide/jake_strip_keys.h").write_text(key_header(images), encoding="ascii")
    sheet = Image.new("RGB", (1104, 2760), "#10131d")
    d = ImageDraw.Draw(sheet)
    for row, (name, source) in enumerate(images.items()):
        top = 552 * row
        label = name
        if name in THEMES:
            theme = THEMES[name][0]
            index = HERO - int(theme == "amber")
            source = source.crop((0, index * 256, 256, (index + 1) * 256))
            label += f"  /  {theme.upper()}  /  CELL {index:02d}"
            plate = "jake_keyframe_" + theme
        else:
            plate = name.lower()
        d.text((26, top + 10), label + "   /   ORIGINAL", "#afbdd6", font=ImageFont.load_default(16))
        d.text((566, top + 10), "ENHANCED", "#88edce", font=ImageFont.load_default(16))
        with Image.open(OUT / (plate + ".png")) as enhanced:
            for left, picture in ((26, source), (566, enhanced)):
                preview = ImageOps.contain(picture.convert("RGB"), (512, 512), Image.Resampling.LANCZOS)
                sheet.paste(preview, (left, top + 35 + (512 - preview.height) // 2))
    folder = ROOT / ".local/portrait-study"
    folder.mkdir(parents=True, exist_ok=True)
    sheet.save(folder / "wave13f_jake_strips_compare.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    strips()
    save(face(), "face")
    save(tns(), "tns_fina")
    if args.archive:
        proof(args.archive)
