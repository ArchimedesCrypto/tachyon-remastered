"""Warhammer 71 forward cabin. Render with Blender in factory-startup background mode.

A deep hooded console sits between two broad windshield pillars. Each pillar
carries a long hydraulic damper beside its glazing channel.
"""

from pathlib import Path
from random import Random
import sys

from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.bora_cockpit import render
from tools.studio.bulkhead import (
    Band,
    Deck,
    button,
    eye,
    flip,
    guard,
    keys,
    monitor,
    plating,
    rail,
    recess,
    seam,
    selector,
    slider,
    strip,
    stud,
    tabs,
)
from tools.studio.cabin import area, collection, cut, facing, finish, mesh, palette, slab, studio

# The cabin is symmetric about a line just to starboard of the sight.
AXIS = 323.5
SCALE = 0.8


def at(x, y, d):
    return eye(x, y, d, SCALE)


def behind(x, y, z):
    """A point beside or behind the pilot, in the same units as the traced depth."""
    return Vector((x, y, z)) * SCALE


def sided(side, *points):
    points = [p if isinstance(p, Vector) else at(*p) for p in points]
    return points if side < 0 else flip(points, AXIS)


def band(side, first, second):
    return Band(sided(side, *first), sided(side, *second))


def pillars(side):
    collection("02  |  Port frame" if side < 0 else "03  |  Starboard frame")
    rng = Random(71 + side)
    top, foot = (13, -8, 0.89), (146, 411, 1.50)
    # A dark backing seals the ridge between the two working faces.
    ridge = band(side, ((6, -8, 0.95), (138, 411, 1.58)), ((20, -8, 0.95), (154, 408, 1.58)))
    ridge.plate("Ridge backing", "Channel", 0, 1, 0, 1, 2, 0)
    # Broad face beside the windshield.
    # The starboard opening is traced on its own; it leans a little further out.
    inner = [at(41, 28, 0.93), at(167, 383, 1.43)] if side < 0 else [at(613, 25, 0.93), at(479, 383, 1.43)]
    lip = [at(50, 20, 0.96), at(171, 370, 1.47)] if side < 0 else [at(603, 17, 0.96), at(476, 369, 1.47)]
    front = Band(sided(side, top, foot), inner)
    front.plate("Pillar core", "Seal", 0, 1, 0, 1, 1, 0, -1.6)
    stops = [0, 0.2, 0.43, 0.65, 0.84, 1]
    for a, b in zip(stops, stops[1:]):
        tone = rng.choice(("Hide", "Hide", "Hide dark"))
        front.plate("Pillar plate", tone, a + 0.0016, b - 0.0016, 0, 0.97, 2.6, 0.5)
        for s in (a + 0.022, b - 0.022):
            for t in (0.16, 0.8):
                stud(front, s, t, 0.6, material="Trim")
    # The channel around the windshield glass faces in toward the opening.
    glazing = Band(inner, lip)
    glazing.plate("Glazing core", "Seal", 0, 1, 0, 1, 1, 0, -1.6)
    glazing.plate("Glazing plate", "Hide", 0, 1, 0, 0.38, 2, 0.25)
    glazing.plate("Glazing bead", "Bright trim", 0, 1, 0.38, 0.46, 1.4, 0.12, 0.4)
    glazing.plate("Glazing channel", "Channel", 0, 1, 0.46, 0.64, 1, 0, -0.3)
    glazing.plate("Glazing plate", "Hide dark", 0, 1, 0.64, 1, 2, 0.25)
    # A recessed tray along the outer face holds the damper.
    tray = band(side, (top, foot), ((-5, 24, 0.89), (102, 398, 1.29)))
    tray.plate("Tray core", "Seal", 0, 1, 0, 1, 1, 0, -2.4)
    tray.plate("Tray floor", "Channel", 0, 1, 0.12, 0.86, 2, 0, -1.4)
    tray.plate("Tray edge", "Hide", 0, 1, 0, 0.17, 3, 0.5)
    tray.plate("Tray edge", "Hide dark", 0, 1, 0.80, 1, 3, 0.5)
    for a, b in ((0, 0.07), (0.9, 1)):
        tray.plate("Tray end", "Hide", a, b, 0.17, 0.80, 3, 0.5, -0.1)
    tray.bead("Damper rod", "Trim", 0.45, 1.7, 0.08, 0.62, 0.8)
    tray.bead("Damper sleeve", "Panel", 0.46, 4.0, 0.42, 0.86, 1.4)
    tray.bead("Damper line", "Channel", 0.68, 1.1, 0.12, 0.86, 0.6)
    tray.bead("Damper pipe", "Trim", 0.28, 0.8, 0.3, 0.88, 1.2)
    for s in (0.42, 0.56, 0.72, 0.85):
        tray.plate("Damper band", "Trim", s, s + 0.014, 0.25, 0.70, 8, 0.8, 5.4)
        stud(tray, s + 0.007, 0.25, 0.7, 5.4)
    tray.plate("Damper foot", "Trim", 0.86, 0.885, 0.20, 0.76, 6, 0.8, 4)
    for s in (0.14, 0.26, 0.38, 0.52, 0.66, 0.8):
        stud(tray, s, 0.09, 0.55, material="Trim")
        stud(tray, s, 0.9, 0.55, material="Trim")
    # Two dark backings seal the joints with the beam and the sill.
    for d, box in ((0.79, (22, 41, 8, 24)), (1.10, (81, 106, 393, 404))):
        a, b, top_edge, bottom = box
        a, b = (a, b) if side < 0 else (2 * AXIS - b, 2 * AXIS - a - 3)
        slab("Joint backing", "Channel", facing(d), [(a, top_edge), (b, top_edge), (b, bottom), (a, bottom)], 2, 0)
    # Outside it, another channel seats the side glass.
    outer = band(side, ((-5, 24, 0.89), (102, 398, 1.29)), ((-37, 22, 0.89), (80, 395, 1.30)))
    rail(outer, (0.25, 0.53, 0.79))
    shoulder = sided(side, (102, 398, 1.29), foot, behind(-1.06, -0.33, 0.44), behind(-0.96, -0.19, 0.37))
    sill = Band([shoulder[0], shoulder[3]], [shoulder[1], shoulder[2]])
    sill.plate("Sill core", "Seal", 0, 1, 0, 1, 1, 0, -1.6)
    for a, b, tone in ((0, 0.19, "Hide"), (0.19, 0.42, "Hide dark"), (0.42, 1, "Hide")):
        sill.plate("Sill plate", tone, a + 0.001, b - 0.001, 0, 1, 3, 0.6)
        for t in (0.14, 0.86):
            stud(sill, a + 0.018, t, 0.7, material="Trim")
            stud(sill, b - 0.018, t, 0.7, material="Trim")
    glass = sided(side, (80, 395, 1.30), behind(-1.00, -0.18, 0.36))
    edge = Band([shoulder[0], shoulder[3]], glass)
    rail(edge, (0.2, 0.44), studs=False)
    # The upper quarter runs back over the shoulder.
    roof = sided(side, (-5, 24, 0.89), top, behind(-0.66, 0.36, 0.43), behind(-0.69, 0.33, 0.31))
    quarter = Band([roof[0], roof[3]], [roof[1], roof[2]])
    quarter.plate("Quarter plate", "Hide", 0, 1, 0, 1, 4, 0.6)
    rim = sided(side, (-37, 22, 0.89), behind(-0.73, 0.33, 0.31))
    rail(Band([roof[0], roof[3]], rim), (), studs=False)


def quarter_frame(side):
    """Raked aft jamb returning from the roof into the existing deep sill."""
    jamb = band(side, ((-88, -16, 0.79), (-136, 461, 0.68)),
                ((-52, -16, 0.82), (-97, 450, 0.71)))
    rail(jamb, (0.19, 0.45, 0.71, 0.91), second="Hide dark")
    wall = band(side, ((-145, -16, 0.85), (-180, 480, 0.73)),
                ((-65, -16, 0.86), (-112, 480, 0.75)))
    wall.plate("Quarter bulkhead", "Hide dark", 0, 1, 0, 1, 4)
    for t in (0.54, 0.65):
        wall.bead("Hydraulic return", "Trim", t, 1.5)
    # Close the triangular joint between the angled brace and the sill.
    gusset = band(side, ((-125, 414, 1.55), (-49, 441, 1.55)),
                  ((-125, 463, 1.55), (-49, 455, 1.55)))
    gusset.plate("Sill gusset", "Seal", 0, 1, 0, 1, 3)
    # Tie the post into the coaming, with a flared lower corner.
    rail(band(side, ((-116, 396, 0.72), (-38, 433, 0.84)),
              ((-116, 428, 0.73), (-40, 452, 0.82))), (0.5,))


def overhead():
    collection("01  |  Overhead beam")
    beam = Band([at(41, 29.6, 0.93), at(613, 25.4, 0.93)], [at(13, -8, 0.89), at(641, -8, 0.89)])
    beam.plate("Beam core", "Seal", 0, 1, 0, 1, 1, 0, -1.6)
    stops = [0, 0.19, 0.4, 0.6, 0.81, 1]
    for a, b, tone in zip(stops, stops[1:], ("Hide", "Hide dark", "Hide", "Hide", "Hide dark")):
        beam.plate("Beam plate", tone, a + 0.001, b - 0.001, 0.03, 1, 3, 0.6)
        for s in (a + 0.012, b - 0.012):
            stud(beam, s, 0.25, 0.7, material="Trim")
            stud(beam, s, 0.75, 0.7, material="Trim")
    beam.plate("Beam return", "Hide dark", 0, 1, 0, 0.05, 3, 0.5, 0.6)


def console():
    collection("04  |  Hooded console")
    shade = [(88, 402), (160, 385), (163, 371.2), (173, 371.2), (173, 387), (474, 387), (474, 370.4), (485, 370.4), (488, 385), (560, 402)]
    shade += [(560, 450), (88, 450)]
    slab("Console shade", "Channel", facing(1.28), shade, 2, 0)
    # The sill and the glazing channel cross behind the hood.
    sill = Band([at(146, 411, 1.50), at(498, 411, 1.50)], [at(167, 383, 1.43), at(479, 383, 1.43)])
    sill.plate("Windshield sill", "Hide", 0, 1, 0, 1, 3, 0.5)
    glazing = Band([at(167, 383, 1.43), at(479, 383, 1.43)], [at(171, 370, 1.47), at(476, 369, 1.47)])
    glazing.plate("Glazing plate", "Hide", 0, 1, 0, 0.38, 2, 0.25)
    glazing.plate("Glazing bead", "Bright trim", 0, 1, 0.38, 0.46, 1.4, 0.12, 0.4)
    glazing.plate("Glazing channel", "Channel", 0, 1, 0.46, 0.64, 1, 0, -0.3)
    glazing.plate("Glazing plate", "Hide dark", 0, 1, 0.64, 1, 2, 0.25)
    ridge = ((92, 431, 1.33), (164, 408, 1.33), (211, 362, 1.31), (439, 362, 1.31), (480, 408, 1.33), (553, 431, 1.33))
    rear = ((92, 431, 1.33), (146, 411, 1.50), (213, 354, 1.34), (436, 354, 1.34), (498, 411, 1.50), (553, 431, 1.33))
    for i in range(5):
        hood = Band([at(*ridge[i]), at(*ridge[i + 1])], [at(*rear[i]), at(*rear[i + 1])])
        if i in (0, 4):
            cap = [at(*ridge[i]), at(*ridge[i + 1]), at(*(rear[1] if i == 0 else rear[4]))]
            mesh("Hood gusset", "Hood", cap, [[0, 1, 2]])
        else:
            hood.plate("Glare hood", "Hood", 0, 1, -0.02, 1, 3, 0.7)

    upper = Deck(((33, 0), at(211, 362, 1.31)), ((96, 0), at(439, 362, 1.31)), ((20, 21), at(164, 408, 1.33)))
    slab("Upper face", "Hide", upper, [(33, 0), (96, 0), (108.4, 21.4), (20, 21.4)], 4, 0.5)
    seam(upper, (34.4, 1.8), (95, 1.8), (106, 20.8), (22, 20.8), (34.4, 1.8), size=0.6)
    for u in (54.8, 73.8):
        seam(upper, (u, 4), (u, 18.4), size=0.6)
    slab("Selector bay", "Well", upper, cut(56.4, 4, 15.8, 14.6, 0.4), 1, 0, 0.5)
    lugs(upper)
    selector(upper, 64.4, 11.2, 4.5)
    for u, w in ((36.2, 7.6), (45, 7.8), (76.4, 17.6)):
        strip(upper, u, 5.4, w, 4.6)
        strip(upper, u, 12.6, w, 5)
    for path in ([(33.6, 12.4), (33.6, 17.6), (29.2, 17.6)], [(97.4, 12.4), (97.4, 17.6), (101.8, 17.6)]):
        slab("Corner wedge", "Well", upper, path, 0.8, 0, 0.6)
        seam(upper, path[0], path[1], path[2], size=0.5)

    lower = Deck(((20, 21), at(164, 408, 1.33)), ((108, 21), at(480, 408, 1.33)), ((22, 64), at(157, 502, 1.21)))
    wing = [(0, 32), (20, 21), (108, 21), (128, 31.5), (107, 66), (21, 66)]
    slab("Lower face", "Hide", lower, wing, 8, 0.6)
    seam(lower, (21, 22), (107, 22), size=0.6)
    for a, b in ((5, 41.5), (86.5, 124)):
        seam(lower, (a, 34), (b, 34), size=0.6)
    for u in (41.5, 86.5):
        seam(lower, (u, 22.4), (u, 63), size=0.6)
    seam(lower, (5, 34), (24, 63), (104, 63), (124, 34), size=0.6)
    recess(lower, [(20.4, 25), (39.4, 25), (39.4, 31.8), (9, 31.8)])
    recess(lower, [(88.6, 25), (108, 25), (119.4, 31.8), (88.6, 31.8)])
    recess(lower, [(10.4, 36.4), (39.6, 36.4), (39.6, 61.4), (25.8, 61.4)])
    recess(lower, [(88.4, 36.4), (118.6, 36.4), (103, 61.4), (88.4, 61.4)])
    recess(lower, cut(43.6, 24.6, 41, 37, 0.6))
    guard(lower, 20.8, 26, 5, 4.6)
    keys(lower, 29.4, 25.8, 8.6, 5.4, 4, 3)
    keys(lower, 89.4, 26.2, 20.4, 5, 10, 2)
    monitor(lower, 56, 32.6, 16.4, 22.6, 4.4, "sweep")
    monitor(lower, 24.2, 40.6, 12.8, 13.6, 1.4, "bearing")
    monitor(lower, 91, 40.6, 12.8, 13.6, 1.4, "bearing")
    tabs(lower, 24.4, 56.8, 12.4, 2.4, 3)
    tabs(lower, 91.2, 56.8, 12.4, 2.4, 3)
    tabs(lower, 46, 28, 2.8, 29.6, 6, True)
    tabs(lower, 79, 28, 2.8, 29.6, 6, True)
    for path in ([(11.8, 38.6), (20.8, 38.6), (20.8, 52.4)], [(108.4, 52.4), (108.4, 38.6), (117.4, 38.6)]):
        slab("Corner wedge", "Well", lower, path, 0.8, 0, 0.8)
        seam(lower, path[0], path[1], path[2], size=0.55)


def lugs(deck):
    """Four cast lugs around the selector bay."""
    for u in (57, 69):
        for v in (4.6, 15.6):
            slab("Selector lug", "Trim", deck, cut(u, v, 2.6, 2.4, 0.5), 1.4, 0.3, 1.5)


def bench(side):
    collection("05  |  Port bench" if side < 0 else "06  |  Starboard bench")
    foot = ((157, 502, 1.21), (92, 431, 1.33)) if side < 0 else ((486, 502, 1.21), (553, 431, 1.33))
    if side < 0:
        pins = ((250, 32), at(*foot[0])), ((256, 1), at(*foot[1])), ((6, 0), behind(-1.06, -0.33, 0.44))
    else:
        pins = ((6, 32), at(*foot[0])), ((0, 1), at(*foot[1])), ((250, 0), behind(1.07, -0.32, 0.43))
    face = Deck(*pins)
    slab("Bench core", "Hide", face, [(-1, 0), (257, 0), (251, 34), (4, 34)], 14, 0.6)
    seam(face, (0, 3.6), (256, 3.6), size=0.7)
    for start in (0, 128):

        def lay(u):
            return start + u

        for u in (1.6, 25.6, 74.6, 120):
            seam(face, (lay(u), 3.8), (lay(u), 32), size=0.7)
        seam(face, (lay(1.8), 16.4), (lay(25.4), 16.4), size=0.7)
        for v in (5.2, 18.4):
            recess(face, cut(lay(3.6), v, 20, 9.6, 0.8))
        slab("Lamp block", "Well", face, cut(lay(5.6), 6.4, 9.6, 6.8, 0.4), 0.6, 0, 0.7)
        for u, tone in ((6.8, "Pilot green"), (11.4, "Pilot red")):
            slab("Pilot lamp", tone, face, cut(lay(u), 7.4, 3, 4.8, 0.5), 1.4, 0.3, 2)
        slab("Socket", "Well", face, cut(lay(17.4), 6.4, 4.4, 7.2, 0.4), 0.6, 0, 0.7)
        slab("Socket edge", "Trim", face, cut(lay(20.8), 6.6, 0.9, 7, 0.1), 1, 0.15, 1.5)
        for u in (9.2, 18.6):
            button(face, lay(u), 23.4, 3, "Pilot yellow")
        recess(face, cut(lay(27.6), 5.4, 45, 24.6, 0.8), [(lay(u), v) for u in (31, 71) for v in (7.6, 27.6)])
        for u in (33.8, 38.6):
            keys(face, lay(u), 8, 2.8, 17.6, 1, 5)
        keys(face, lay(44.4), 7.4, 23.6, 6, 10, 2)
        slider(face, lay(43.4), 18.2, 26.4, 0.88)
        slider(face, lay(43.4), 23.8, 26.4, 0.62)
        recess(face, cut(lay(76.8), 5.4, 41.4, 24.6, 0.8), [(lay(u), v) for u in (80, 115.4) for v in (7.6, 27.6)])
        keys(face, lay(82.4), 8, 17.4, 17.8, 3, 3)
        guard(face, lay(102), 8, 11.6, 17.6, True)


def assemble(*, wide=False):
    palette()
    plating()
    finish("Hood", (0.044, 0.021, 0.013), 0.2, 0.55, 0.8, 0.4)
    overhead()
    for side in (-1, 1):
        pillars(side)
        bench(side)
        if wide:
            quarter_frame(side)
    console()
    studio("Warhammer 71", (0.060, 0.056, 0.052), 0.85, -0.1)
    area("Canopy light", (1, 0.92, 0.82), (0.1, 0.5, -0.10), (0, -0.10, -1.0), 9, 0.5, 0.24)
    area("Dash light", (1, 0.92, 0.82), (0, 0.10, -0.40), (0, -0.30, -1.05), 1.7, 0.4, 0.1)
    for side in (-1, 1):
        # Each pillar takes a soft return from the far side of the canopy.
        tone = (1, 0.90, 0.78) if side < 0 else (0.90, 0.90, 1)
        area("Pillar return", tone, (-0.40 * side, 0.04, -0.36), (0.3 * side, 0.02, -0.9), 4, 0.4)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :], builder=assemble)
