"""Central body of Alpha Starbase: hull, Dock 01 with its hangar, and the crown."""

from contextlib import contextmanager
from math import cos, pi, sin

import numpy as np

from tools.studio.alpha_starbase_kit import area, mirrored, ngon, quad4

CENTER = (1.8, 0, 1.3)
DOCK_LENGTH = 185.0


def slope(y):
    """Distance of the main hull face from the axis at one height."""
    return float(np.interp(y, (-0.8, 159, 330, 669, 900), (472.5, 630, 567.5, 189, 189)))


@contextmanager
def leaning(s, y0, y1):
    """Frame on one hull face with x lateral and y measured up the slope from y0."""
    a, b = np.array((0, y0, slope(y0))), np.array((0, y1, slope(y1)))
    with s.at(a, (1, 0, 0), b - a):
        yield float(np.linalg.norm(b - a))


def span(k, low, high, y0, y1):
    """Box on the left or right half of a face."""
    return (low, y0, high, y1) if k > 0 else (-high, y0, -low, y1)


def quarters(s, center=(0, 0, 0)):
    for q in range(4):
        with s.at(center, (round(cos(q * pi / 2)), 0, -round(sin(q * pi / 2)))):
            yield q


def core(s):
    for q in quarters(s, CENTER):
        skirt(s, q)
        for k in (-1, 1):
            hull(s, q, k)
            housing(s, k)
        fascia(s, q)
        buttress(s)
        vestibule(s, q == 0)
    keel(s)


def keel(s):
    """Bottom plate with a long dark hatch between two banks of windows."""
    with s.at((CENTER[0], -0.8, CENTER[2]), (1, 0, 0), (0, 0, 1)):
        s.put("Hull", [(*p, 0) for p in quad4(-472.5, -472.5, 472.5, 472.5)])
        hatch = [(-290, -150), (-150, -300), (150, -300), (290, -150), (290, 150), (150, 300), (-150, 300), (-290, 150)]
        s.rim("Hull", hatch, 14, 5, "Works")
        for k in (-1, 1):
            s.windows((-200, k * 185 - 45, 200, k * 185 + 45), 26, 5, 0.6, 40 + k, z=0.8)
            s.windows((-120, k * 262 - 16, 120, k * 262 + 16), 16, 2, 0.6, 44 + k, z=0.8)
            s.slab("Hull", quad4(k * 160 - 60, -52, k * 160 + 60, 52), 6)
            s.clutter((k * 250 - 28, -120, k * 250 + 28, 120), 22, 60 + k, 6, 8)
            s.clutter((-110, k * 99 - 29, 110, k * 99 + 29), 22, 66 + k, 7, 9)
            for j in (-1, 1):
                s.slab("Works", [(k * 320, j * 60), (k * 430, j * 60), (k * 430, j * 400), (k * 390, j * 430), (k * 320, j * 260)], 3)
        s.slab("Steel", quad4(-62, -62, 62, 62), 5)
        s.spin([("Works", 48, 5), ("Works", 44, 12), ("Hull", 30, 12), ("Hull", 26, 16)], 20)


def skirt(s, q):
    s.put("Hull", [(-472.5, -0.8, 472.5), (472.5, -0.8, 472.5), (630, 159, 630), (-630, 159, 630)])
    with leaning(s, -0.8, 159) as run:
        for k in (-1, 1):
            # Recessed bay with a pair of tapered mooring lugs, then the pipe run beside it.
            s.slab("Works", quad4(k * 200 - 50, 8, k * 200 + 50, run - 10), 2, "Steel")
            for y, tip in ((56, 1), (160, -1)):
                s.slab("Hull", [(k * 200 - 28, y - 25 * tip), (k * 200 + 28, y - 25 * tip), (k * 200 + 11, y + 25 * tip), (k * 200 - 11, y + 25 * tip)], 7, "Steel", 2)
                for x in (-7, 7):
                    s.block("Steel", k * 200 + x, y + 10 * tip, 4, 46, 9, 0, 0.8)
            if s.fine:
                for n in range(3):
                    x, y = 270 + n * 13, run - 6 - n * 13
                    s.pipe("Steel", [(k * x, 0, 3), (k * x, y - 26, 3), (k * (x + 26), y, 3), (k * 336, y, 3)], 5)
            s.slab("Works", [(k * 352, 20), (k * 446, 20), (k * 520, run - 34), (k * 352, run - 34)], 2)
            s.clutter(span(k, 360, 440, 30, 176), 26, 70 + q + k, 6, 9, z=2)
        s.slab("Steel", [(-118, 4), (118, 4), (138, run - 8), (-138, run - 8)], 5)
        s.rim("Steel", quad4(-34, 60, 34, 112), 5, 4, "Works", 5)
        for i in range(5):
            s.block("Steel", 0, 69 + i * 8.5, 54, 3, 2, 5.3)
        for k in (-1, 1):
            for x in (62, 92):
                s.block("Hull", k * x, 104, 16, 170, 4, 5, 1.2)


def hull(s, q, k):
    """Dark machinery wall with tan armour, on one side of a dock housing."""
    def side(poly):
        return poly if k > 0 else mirrored(poly)

    seed = q * 2 + (k > 0)
    s.put("Works", side([(291, 159, 630), (630, 159, 630), (567.5, 330, 567.5), (225, 330, 567.5)]))
    s.put("Works", side([(225, 330, 567.5), (567.5, 330, 567.5), (189, 669, 189), (47.5, 669, 189), (80, 500, 378), (143.5, 500, 378)]))
    s.put("Works", side([(47.5, 669, 189), (189, 669, 189), (189, 899, 189), (28.5, 899, 189)]))
    with leaning(s, 159, 330) as run:
        s.slab("Hull", side([(486, 1), (629, 1), (567, run - 1), (398, run - 1), (398, 104)]), 5)
        s.slab("Hull", side([(312, 12), (344, 12), (344, 60), (290, 150), (262, 150)]), 4)
        s.slab("Steel", side(quad4(350, 84, 392, 96)), 5)
        s.slab("Hull", side(quad4(384, 8, 474, 26)), 5)
        s.clutter(span(k, 346, 474, 30, 80), 34, 80 + seed, 6, 8, keep=lambda x, y: abs(x) < 520 - 0.85 * y)
        s.windows(span(k, 300, 390, 104, 172), 11, 6, 0.6, 90 + seed, z=0.7)
    with leaning(s, 330, 669) as run:
        # Armour along the ridge, stepping in twice on its way up.
        s.slab("Hull", side([(420, 2), (566, 2), (190, run - 2), (112, run - 2), (112, run - 44), (246, 282), (246, 214), (420, 60)]), 6)
        s.slab("Hull", side([(232, 6), (300, 6), (300, 60), (196, 164), (174, 164)]), 4)
        s.slab("Steel", side([(300, 60), (404, 60), (396, 72), (290, 72)]), 5)
        s.slab("Steel", side([(170, 214), (242, 214), (242, 226), (164, 226)]), 5)
        s.slab("Hull", side([(100, 262), (150, 262), (150, 318), (74, 370), (62, 370)]), 4)
        s.clutter(span(k, 312, 412, 8, 52), 24, 100 + seed, 6, 8)
        s.windows(span(k, 250, 350, 84, 140), 13, 5, 0.62, 110 + seed, z=0.7, keep=lambda x, y: abs(x) < 430 - 0.9 * y)
        s.windows(span(k, 190, 240, 150, 206), 7, 5, 0.62, 130 + seed, z=0.7)
        s.clutter(span(k, 170, 238, 232, 330), 26, 120 + seed, 7, 8)
        s.clutter(span(k, 96, 176, 330, 430), 22, 140 + seed, 6, 8, keep=lambda x, y: abs(x) < 520 - y)
    with leaning(s, 669, 900):
        s.slab("Hull", side(quad4(118, 2, 187, 226)), 4)
        s.slab("Hull", side([(50, 206), (118, 150), (118, 226), (50, 226)]), 4)
        s.slab("Steel", side(quad4(56, 128, 112, 138)), 4)
        s.clutter(span(k, 56, 112, 12, 124), 30, 150 + seed, 7, 8)
        for n in range(3):
            s.block("Steel", k * (66 + n * 16), 158 + n * 3, 7, 40, 6, 0, 1.6)


def housing(s, k):
    """Cheeks, fascia rails and roof of the hood over a dock mouth."""
    def side(poly):
        return poly if k > 0 else mirrored(poly)

    s.put("Hull", side([(291, 159, 630), (225, 330, 567.5), (175, 397, 661)]))
    s.put("Hull", side([(225, 330, 567.5), (143.5, 500, 378), (175, 397, 661)]))
    s.put("Hull", side([(175, 397, 661), (143.5, 500, 378), (80, 500, 378), (76, 449, 520)]))
    s.put("Hull", side([(151, 159, 630), (291, 159, 630), (175, 397, 661), (91, 305, 645), (121, 233, 637.7)]))
    with s.at((0, 159, 630), (1, 0, 0), (0, 238, 31)):
        s.slab("Steel", side([(268, 1), (290, 1), (218, 148), (202, 148)]), 5)
        s.slab("Works", side(quad4(178, 14, 256, 52)), 2)
        for n in range(6):
            s.block("Steel", k * (185 + n * 12.6), 33, 5, 34, 4, 2, 0.8)
        if s.fine:
            s.rim("Steel", side([(150, 92), (190, 92), (176, 130), (134, 130)]), 4, 3, "Works")
        s.block("Works", k * 164, 72, 30, 12, 3, 0, 1)
        s.block("Works", k * 210, 72, 26, 12, 3, 0, 1)
        s.slab("Hull", side([(112, 154), (196, 154), (176, 196), (112, 196)]), 3)
    with s.at((0, 397, 661), (1, 0, 0), (0, 103, -283)):
        s.slab("Hull", side([(92, 40), (160, 40), (142, 290), (92, 290)]), 3)
        s.block("Works", k * 120, 90, 26, 40, 4, 3, 1)
        s.block("Works", k * 114, 220, 18, 60, 4, 3, 1)


def fascia(s, q):
    s.put("Hull", [(-91, 305, 645), (91, 305, 645), (175, 397, 661), (-175, 397, 661)])
    with s.at((0, 159, 630), (1, 0, 0), (0, 238, 31)):
        s.slab("Works", quad4(-92, 151, 92, 158), 3, "Steel")
        s.rim("Steel", quad4(-88, 163, 88, 200), 5, 4, "Works")
        for i in range(7):
            s.block("Hull", -66 + i * 22, 181.5, 13, 24, 3, 0.3, 1)
        s.slab("Hull", quad4(-168, 208, 168, 236), 4)
    s.put("Hull", [(-175, 397, 661), (175, 397, 661), (76, 449, 520), (-76, 449, 520)])
    with s.at((0, 397, 661), (1, 0, 0), (0, 103, -283)):
        s.slab("Hull", quad4(-86, 24, 86, 140), 3)
        for i in range(5):
            s.block("Works", -56 + i * 28, 80, 12, 66, 3, 3, 1)
    # Sill below the mouth.
    s.put("Works", [(-151, 159, 630), (151, 159, 630), (121, 233, 637.7), (-121, 233, 637.7)])
    with s.at((0, 159, 630), (1, 0, 0), (0, 74, 7.7)):
        s.slab("Steel", [(-126, 64), (126, 64), (121, 73), (-121, 73)], 3, bevel=1)
        s.clutter((-110, 6, 110, 60), 40, 160 + q, 6, 9)


def buttress(s):
    """Stepped spine over each dock, with framed ports."""
    for k in (-1, 1):
        for tri in (
            [(47.5, 669, 189), (28.5, 899, 189), (23.5, 710, 267)],
            [(47.5, 669, 189), (23.5, 710, 267), (24, 606, 349)],
            [(80, 500, 378), (47.5, 669, 189), (24, 606, 349)],
        ):
            s.put("Hull", tri if k > 0 else mirrored(tri))
    for a, b, wa, wb in (((899, 189), (710, 267), 28.5, 23.5), ((710, 267), (606, 349), 23.5, 24), ((606, 349), (500, 378), 24, 80)):
        s.put("Hull", [(-wb, *b), (wb, *b), (wa, *a), (-wa, *a)])
        up = np.array((0, a[0] - b[0], a[1] - b[1]), float)
        size = float(np.linalg.norm(up))
        with s.at((0, *b), (1, 0, 0), up):
            count = 2 if size > 120 else 1
            for i in range(count):
                y, h = size * (i + 0.5) / count, min(68, size / count - 14)
                s.rim("Steel", quad4(-17, y - h / 2, 17, y + h / 2), 4, 4, "Works")
                for t in (-1, 1):
                    s.block("Steel", 0, y + t * h * 0.2, 20, h * 0.24, 4, 0.3, 1.5)


def vestibule(s, dock):
    """Chamber behind a dock mouth, open to the sky through the housing roof."""
    if not (dock or s.fine):
        s.put("Ink", [(-121, 233, 637), (121, 233, 637), (91, 305, 644), (-91, 305, 644)])
        s.put("Ink", [(-76, 449, 519), (76, 449, 519), (80, 500, 377), (-80, 500, 377)])
        return
    for k in (-1, 1):
        def side(poly):
            return poly if k > 0 else mirrored(poly)

        s.put("Works", side([(91, 305, 645), (98.5, 330, 567.5), (138, 233, 604), (121, 233, 637.7)]))
        s.put("Works", side([(76, 449, 520), (98.5, 330, 567.5), (91, 305, 645)]))
        s.put("Works", side([(76, 449, 520), (80, 500, 378), (98.5, 330, 567.5)]))
        s.put("Works", side([(87, 233, 604), (138, 233, 604), (98.5, 330, 567.5), (57, 276, 587.5)]))
    s.put("Works", [(-91, 305, 645), (-76, 449, 520), (76, 449, 520), (91, 305, 645)])
    s.put("Works", [(-98.5, 330, 567.5), (98.5, 330, 567.5), (80, 500, 378), (-80, 500, 378)])
    s.put("Works", [(-121, 233, 637.7), (121, 233, 637.7), (138, 233, 604), (-138, 233, 604)])
    s.put("Works", [(-57, 276, 587.5), (57, 276, 587.5), (98.5, 330, 567.5), (-98.5, 330, 567.5)])
    with s.at((0, 233, 604), (1, 0, 0), (0, 43, -16.5)):
        if s.fine:
            # Hazard frame flush with the wall, wholly outside the throat.
            for k in (-1, 1):
                edge = [(96, 0, 0.6), (65.5, 47, 0.6), (57, 47, 0.6), (87.5, 0, 0.6)]
                s.strip("hazard", *(edge if k > 0 else [(-x, y, z) for x, y, z in (edge[3], edge[2], edge[1], edge[0])]))
            s.strip("hazard", (-65, 47, 0.6), (65, 47, 0.6), (65, 54, 0.6), (-65, 54, 0.6))
            s.clutter((-64, 66, 64, 100), 26, 171, 5, 7)
            for x in (-39, 0, 39):
                s.glow("dock", quad4(x - 15, 57, x + 15, 61), 0.7)
        if not dock:
            # The three blind docks keep their striped doors.
            s.put("Hull", [(-87, 0, -1), (87, 0, -1), (57, 46, -1), (-57, 46, -1)])
            s.strip("hazard", (-24, 2, 0.2), (24, 2, 0.2), (24, 44, 0.2), (-24, 44, 0.2))
            for k in (-1, 1):
                s.block("Steel", k * 28, 22.5, 6, 43, 2)
                s.block("Hull", k * 46, 22, 22, 34, 2, -1, 1)
    if dock:
        throat(s)


def throat(s):
    """Lit tunnel. Walls stand 1.5 units outside the retail opening and no lamp reaches it."""
    out, near, far = 1.5, (604, 587.5), 401 - CENTER[2]
    low, high = 233 - out, 276 + out
    corners = ((-89.5, low, 0), (89.5, low, 0), (58, high, 1), (-58, high, 1))
    for (xa, ya, ia), (xb, yb, ib) in zip(corners, corners[1:] + corners[:1]):
        a, b = np.array((xa, ya, near[ia])), np.array((xb, yb, near[ib]))
        s.put("Hull", (a, b, (xb, yb, far), (xa, ya, far)))
        if not s.fine:
            continue
        across = (b - a)[:2]
        width = float(np.linalg.norm(across))
        with s.at((*((a + b)[:2] / 2), 588 - DOCK_LENGTH / 2), (*(-across), 0), (0, 0, 1)):
            # Local Y runs outwards. Reuse the truss sheet for both the
            # perforated deck and ochre paint, leaving the flight prism clear.
            half = width / 2 - 2
            for i in range(6):
                y = (i - 2.5) * 30
                if ya == yb == low:
                    for dy in (-15, 0):
                        s.strip("steel", *((x, y + dy + v, 0.1) for x, v in quad4(-half, 0, half, 14.8)))
                    for sign in (-1, 1):
                        x = sign * 66
                        s.strip("hazard", (x - 3, y + 15, 0.2), (x - 3, y - 15, 0.2),
                                (x + 3, y - 15, 0.2), (x + 3, y + 15, 0.2))
                        s.glow("amber", quad4(x - 1, y - 6, x + 1, y + 6), 0.3)
                        for dx in (0, 48):
                            # Sample just the gold portion of the striped band.
                            q = [(sign * (dx + u), y + v, 0.25)
                                 for u, v in ((0, 7), (0, 3), (9, -5), (9, -1))]
                            s.put("Truss", q[::sign], [(u / 1024, 1 - v / 1024)
                                  for u, v in ((4, 849), (5, 854), (26, 854), (27, 849))])
                        s.put("Truss", [(sign * 57 + u, y + v, 0.2)
                               for u, v in quad4(-0.6, -15, 0.6, 15)],
                              [(0.01, 0.17), (0.02, 0.17), (0.02, 0.166), (0.01, 0.166)])
                else:
                    s.block("Steel", 0, y - 14, width - 4, 2, 0.65, 0, 0.2)
                    if ya == yb:
                        for x in (-27, 27):
                            s.glow("dock", quad4(x - 2, y - 11, x + 2, y + 11), 0.4)
                    else:
                        s.strip("ribs", *((x, y + v, 0.1) for x, v in quad4(-18, -10, 18, 10)))
                        for d in (-1, 1):
                            s.glow("amber", quad4(-12, y + d * 9 - 1, 12, y + d * 9 + 1), 0.3)
                            s.put("Steel", [(x, y + d * v, 0.45) for x, v in
                                  [(-21, 12), (-21, 10), (21, 5), (21, 7)][::d]])


def bay(s):
    """The L-shaped hangar behind the throat, seen from inside."""
    outline = [(-94, 207), (-94, -64), (2, -145), (48, -145), (80, -178), (311, -178), (311, -65), (244, -65), (94, 66), (94, 207)]
    outline = outline if area(outline) > 0 else outline[::-1]
    low, high = -55, 55
    s.put("Works", [(x, low, z) for x, z in outline][::-1])
    s.put("Works", [(x, high, z) for x, z in outline])
    for i, (a, b) in enumerate(zip(outline, outline[1:] + outline[:1])):
        a, b = np.array((a[0], 0, a[1]), float), np.array((b[0], 0, b[1]), float)
        size = float(np.linalg.norm(b - a))
        with s.at((a + b) / 2, b - a):
            if a[2] == b[2] == 207:
                # Header, sill and jambs around the opening shared with the throat.
                for k in (-1, 1):
                    jamb = [(88, -50, 0), (94, -55, 0), (94, 55, 0), (58, 55, 0), (58, -5, 0)]
                    s.put("Hull", jamb if k > 0 else mirrored(jamb))
                s.put("Hull", [(-58, -5, 0), (58, -5, 0), (58, 55, 0), (-58, 55, 0)])
                s.put("Hull", [(-94, -55, 0), (94, -55, 0), (88, -50, 0), (-88, -50, 0)])
                continue
            s.put("Hull", [(-size / 2, low, 0), (size / 2, low, 0), (size / 2, high, 0), (-size / 2, high, 0)])
            if s.fine and size > 40:
                s.slab("Works", quad4(3 - size / 2, -34, size / 2 - 3, -20), 3)
                s.windows((5 - size / 2, -33, size / 2 - 5, -21), max(3, int(size / 12)), 1, 0.95, 200 + i, 0.7, 3.4)
                s.windows((5 - size / 2, 20, size / 2 - 5, 50), max(4, int(size / 11)), 3, 0.7, 220 + i, 0.5, 0.5)
                s.slab("Steel", quad4(2 - size / 2, 2, size / 2 - 2, 8), 4)
    if not s.fine:
        return
    with s.at((0, low, 0), (1, 0, 0), (0, 0, -1)):
        for i in range(5):
            for x in (-30, 46):
                s.glow("green" if i % 2 else "white", quad4(x - 3, -164 + i * 35, x + 3, -156 + i * 35), 0.6)
        for x in (-74, 74):
            s.strip("hazard", (x + 4, -200, 0.4), (x + 4, -40, 0.4), (x - 4, -40, 0.4), (x - 4, -200, 0.4))
        s.block("Steel", 0, 35, 80, 70, 1.5)
        s.block("Hull", 220, 123, 140, 54, 1.5)
    with s.at((0, high, 0), (1, 0, 0), (0, 0, 1)):
        for z in (150, 90, 30, -30):
            s.glow("dock", quad4(-60, z - 6, 60, z + 6), 1)
        for x in (150, 210, 270):
            s.glow("dock", quad4(x - 16, -150, x + 16, -138), 1)


def approach_lamps(s):
    """Two rows of ten free-floating marker discs leading into Dock 01."""
    for x in (-100, 100):
        for i in range(10):
            with s.at((x, 24, 62.3 + 40 * i), (1, 0, 0), (0, 0, -1)):
                s.spin([("Steel", 4.4, 0), ("Steel", 5.6, 0.5), ("Steel", 5.4, 1.6), ("Works", 3.6, 1.6)], 8)
                if s.fine:
                    s.glow("white", ngon(3.2, 6), 1.9)
                elif i % 3 == 0:
                    s.glow("white", quad4(-5, -5, 5, 5), 1)


GALLERIES = ((22, 13, 0.85), (42, 13, 0.8), (70, 24, 0.62), (104, 22, 0.5), (142, 28, 0.4), (184, 30, 0.45))


def crown(s):
    """Shaft head, window galleries under the flare and the roof between four masts."""
    for q in quarters(s):
        with s.at((0, 0, 189)):
            s.put("Works", [(-189, 0, 0), (189, 0, 0), (189, 230, 0), (-189, 230, 0)])
            for k in (-1, 1):
                s.slab("Steel", [(k * 74, 6), (k * 184, 6), (k * 184, 146), (k * 104, 146), (k * 74, 108)], 4)
                s.slab("Hull", quad4(k * 128 - 56, 152, k * 128 + 56, 164), 5)
                if s.fine:
                    s.rim("Works", quad4(k * 140 - 32, 30, k * 140 + 32, 128), 4, 3, None, 4)
                    s.pipe("Steel", [(k * 22, 170, 4), (k * 22, 104, 4), (k * 52, 74, 4), (k * 52, 10, 4)], 5)
                    with s.at((k * 28, 26, 0)):
                        s.spin([("Steel", 13, 0), ("Steel", 13, 5), ("Works", 10, 5), ("Works", 10, 3)], 12)
                        s.glow("white", ngon(9, 10), 4)
            s.slab("Hull", [(-40, 166), (-16, 60), (16, 60), (40, 166)], 5, "Steel")
            s.slab("Steel", quad4(-187, 170, 187, 175), 4)
            s.windows((-184, 178, 184, 226), 46, 4, 0.75, 310 + q, 0.5, 0.7)
        s.put("Works", [(-189, 230, 189), (189, 230, 189), (378, 399.4, 378), (-378, 399.4, 378)])
        up = np.array((0, 169.4, 189))
        size = float(np.linalg.norm(up))
        with s.at((0, 230, 189), (1, 0, 0), up):
            for k in (-1, 1):
                s.slab("Hull", [(k * 158, 3), (k * 188, 3), (k * 376, size - 2), (k * 328, size - 2)], 6)
            s.slab("Hull", [(-318, size - 24), (318, size - 24), (324, size - 3), (-324, size - 3)], 5)
            for i, (y, h, lit) in enumerate(GALLERIES):
                half = 148 + 0.72 * y
                s.windows((-half, y - h / 2, half, y + h / 2), int(half / 6.4), 1 if h < 20 else 2, lit, 330 + q * 8 + i, 0.62, 0.7)
                if i:
                    s.block("Steel", 0, y - h / 2 - 3.5, 2 * half - 12, 3, 2.4, 0, 0.5)
    with s.at((0, 399.4, 0), (1, 0, 0), (0, 0, -1)):
        roof(s)


def roof(s):
    s.put("Works", [(*p, 0) for p in quad4(-378, -378, 378, 378)])
    if not s.fine:
        s.slab("Hull", quad4(-188, -188, 188, 188), 1)
        s.slab("Works", quad4(-174, -174, 174, 174), 2)
        return
    for half, width, h, name in ((377, 16, 3.5, "Hull"), (300, 8, 3, "Works"), (188, 14, 4, "Steel"), (104, 6, 3, "Works"), (56, 8, 4, "Steel")):
        s.rim(name, quad4(-half, -half, half, half), width, h)
    for q in range(4):
        c, d = round(cos(q * pi / 2)), round(sin(q * pi / 2))
        with s.at((0, 0, 0), (c, d, 0), (-d, c, 0)):
            s.clutter((-280, 202, 280, 288), 44, 350 + q, 5, 13)
            s.clutter((-160, 112, 160, 168), 22, 360 + q, 5, 11)
            for x, w in ((0, 150), (236, 90), (-236, 90)):
                s.block("Hull", x, 330, w, 34, 4, 0, 1.5)
            s.spin([("Steel", 26, 0), ("Steel", 26, 4), ("Works", 20, 4), ("Works", 18, 2)], 14, 326, 326)
    s.clutter((-44, -44, 44, 44), 14, 370, 5, 11)
