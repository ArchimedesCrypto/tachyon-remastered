"""Cutlass 26 cockpit with a split skylight beam and low wraparound console."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.bora_cockpit import (
    header,
    light,
    plotter,
    render,
    shell,
    spar,
    start,
    switchbank,
)
from tools.studio.bulkhead import (
    Deck,
    button,
    eye,
    keys,
    monitor,
    recess,
    seam,
    selector,
    strip,
    tabs,
)
from tools.studio.cabin import collection, cut, facing, slab


def canopy():
    collection("01  |  Skylight and visor")
    shell(
        "Roof",
        [
            (-110, -50),
            (92, -50),
            (146, 15),
            (509, 15),
            (570, -50),
            (750, -50),
            (750, 108),
            (-110, 108),
        ],
    )
    shell("Brow", [(-70, 32), (720, 32), (720, 77), (-70, 77)], 1.01, "Hide dark")
    header(329, 62, 440, 31, 0.98, 1)
    spar((48, 80, 1), (595, 80, 1), (60, 105, 1.12), (582, 105, 1.12), dark=True)
    for right in (False, True):
        x = (lambda u: 644 - u) if right else (lambda u: u)
        shell("Roof return", [(x(-95), 65), (x(76), 65), (x(-95), 303)])
        spar(
            (x(30), 71, 0.91), (x(-84), 230, 0.76), (x(63), 78, 1), (x(-69), 259, 0.84)
        )
        face = facing(0.88)
        slab(
            "Latch housing",
            "Hide",
            face,
            [(x(-38), -22), (x(76), -22), (x(107), 33), (x(35), 74), (x(-38), 50)],
            6,
            1,
        )
        u = x(41)
        recess(face, cut(u - 29, 6, 58, 39, 5))
        for i, tone in enumerate(("Pilot red", "Guard red", "Pilot green")):
            button(face, u + (i - 1) * 15, 25, 5, tone)

    collection("02  |  Raked windshield posts")
    for a, b, c, d in [
        ((40, 115), (217, 347), (112, 108), (239, 329)),
        ((604, 115), (419, 347), (533, 108), (397, 329)),
    ]:
        shell("Post casting", [(a[0], 76), a, b, d, c, (c[0], 76)], 1.24)
        spar((*a, 0.97), (*b, 1.18), (*c, 1.02), (*d, 1.2), dark=True)


def returns():
    collection("05  |  Outer posts and side vents")
    for right in (False, True):
        x = (lambda u: 644 - u) if right else (lambda u: u)
        shell(
            "Side casting",
            [
                (x(-130), -10),
                (x(-55), -10),
                (x(-55), 235),
                (x(-89), 337),
                (x(-130), 350),
            ],
            0.86,
            "Hide dark",
        )
        spar(
            (x(-115), 139, 0.73),
            (x(-124), 363, 0.68),
            (x(-50), 216, 0.77),
            (x(-92), 367, 0.71),
        )
        spar(
            (x(-127), 46, 0.81),
            (x(-24), 46, 0.85),
            (x(-127), 85, 0.84),
            (x(-24), 75, 0.88),
            seams=(0.48,),
        )
        deck = Deck(
            ((0, 0), eye(x(-19), 359, 0.88)),
            ((100, 0), eye(x(-119), 335, 0.79)),
            ((0, 60), eye(x(-19), 418, 0.87)),
        )
        slab("Vent housing", "Hide", deck, cut(0, 0, 105, 62, 4), 5, 1)
        recess(deck, cut(8, 8, 80, 43, 3))
        for y in range(14, 47, 8):
            strip(deck, 15, y, 65, 5)


def console():
    collection("03  |  Instrument hood")
    shell(
        "Glare shield",
        [
            (-120, 319),
            (178, 395),
            (216, 346),
            (239, 329),
            (397, 329),
            (420, 346),
            (465, 395),
            (760, 320),
            (760, 530),
            (-120, 530),
        ],
        1.26,
    )
    shell(
        "Coaming",
        [
            (-120, 340),
            (191, 405),
            (231, 342),
            (404, 342),
            (451, 406),
            (760, 338),
            (760, 520),
            (-120, 520),
        ],
        1.17,
        "Hide dark",
    )
    face = facing(1.05)
    slab(
        "Console",
        "Hide",
        face,
        [(177, 423), (240, 353), (396, 353), (458, 419), (458, 480), (177, 480)],
        6,
        1,
    )
    plotter(325, 401, 90, 87, 1.05)
    recess(face, cut(198, 392, 50, 52, 3))
    monitor(face, 213, 405, 27, 24, 4, "bearing")
    tabs(face, 210, 436, 32, 4, 4)
    recess(face, cut(238, 360, 38, 27, 2))
    selector(face, 257, 374, 8)
    keys(face, 256, 395, 16, 46, 2, 7)
    keys(face, 378, 365, 22, 24, 3, 3)
    for y in (396, 407):
        strip(face, 378, y, 25, 7)
    keys(face, 381, 426, 55, 13, 8, 2)
    seam(face, (375, 420), (445, 420))
    for x in (416, 426, 436):
        button(face, x, 406, 2.5, "Pilot yellow")
    collection("04  |  Side benches and crash pad")
    switchbank((190, 406, 1.02), (5, 367, 0.89), (188, 449, 1.01))
    switchbank((450, 406, 1.02), (635, 368, 0.89), (453, 449, 1.01))
    shell(
        "Crash pad",
        [(-120, 425), (189, 449), (454, 449), (760, 425), (760, 510), (-120, 510)],
        0.83,
        "Oxide",
    )
    for x in range(-80, 750, 44):
        y = 453 - max(0, abs(x - 320) - 125) * 0.07
        slab("Bolster", "Hide dark", facing(0.82), cut(x, y, 43.5, 21, 2), 5, 1.4)


def assemble(*, wide=False):
    start()
    canopy()
    console()
    if wide:
        returns()
    light("Cutlass 26")


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :], builder=assemble)
