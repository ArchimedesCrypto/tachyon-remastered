"""Claymore canopy, broad sill and recessed three-part command console."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.bora_cockpit import (
    light,
    plotter,
    render,
    shell,
    spar,
    start,
    switchbank,
)
from tools.studio.bulkhead import (
    button,
    keys,
    monitor,
    recess,
    screw,
    selector,
    strip,
    tabs,
)
from tools.studio.cabin import collection, cut, facing, slab


def canopy():
    collection("01  |  Splayed canopy")
    shell(
        "Port casting",
        [
            (-120, -64),
            (105, -64),
            (174, 206),
            (186, 258),
            (202, 318),
            (205, 339),
            (202, 380),
            (107, 353),
            (78, 303),
            (34, 253),
            (-120, 61),
        ],
        1.26,
    )
    shell(
        "Starboard casting",
        [
            (567, -64),
            (760, -64),
            (760, 104),
            (575, 304),
            (547, 353),
            (445, 380),
            (444, 338),
            (448, 318),
            (483, 200),
        ],
        1.26,
    )
    for head, waist, foot, outer, elbow, shoe, lip, toe in (
        (
            (29, -64),
            (147, 304),
            (167, 366),
            (-110, -38),
            (92, 306),
            (125, 365),
            (107, -50),
            (205, 338),
        ),
        (
            (652, -64),
            (506, 304),
            (482, 366),
            (760, -38),
            (560, 306),
            (529, 365),
            (561, -50),
            (444, 338),
        ),
    ):
        # The inner reveal falls away from the grooved face to the windshield.
        spar((*head, 0.79), (*foot, 1.12), (*lip, 0.92), (*toe, 1.19), dark=True)
        spar((*head, 0.78), (*waist, 1.03), (*outer, 0.74), (*elbow, 1.01))
        spar((*waist, 1.03), (*foot, 1.08), (*elbow, 1.01), (*shoe, 1.07), seams=(0.6,))
        sign = 1 if head[0] < 320 else -1
        spar(
            (*head, 0.77),
            (*foot, 1.05),
            (head[0] + 26 * sign, head[1], 0.79),
            (foot[0] + 10 * sign, foot[1], 1.06),
        )
    collection("02  |  Window sills")
    shell(
        "Lower rim",
        [
            (-120, 409),
            (107, 353),
            (205, 338),
            (444, 338),
            (547, 353),
            (760, 404),
            (760, 525),
            (-120, 525),
        ],
        1.29,
    )
    spar((164, 348, 1.11), (488, 348, 1.11), (164, 369, 1.06), (488, 369, 1.06))
    for edge, inner, end in ((-120, 125, 155), (760, 529, 497)):
        spar((edge, 440, 0.85), (inner, 364, 1.05), (edge, 487, 0.84), (end, 387, 1.02))


def quarter_windows():
    collection("06  |  Quarter window uprights and sill returns")
    for x, sign, y in ((-108, 1, 55), (748, -1, 94)):
        shell(
            "Quarter casting",
            [
                (x - 20 * sign, -10),
                (x + 38 * sign, -10),
                (x + 14 * sign, 425),
                (x - 20 * sign, 425),
            ],
            1.2,
        )
        spar(
            (x, -18, 0.73),
            (x - 26 * sign, 443, 0.76),
            (x + 49 * sign, y, 0.78),
            (x + 15 * sign, 425, 0.83),
        )
        spar(
            (x, 408, 0.84),
            (x + 104 * sign, 383, 0.93),
            (x, 436, 0.83),
            (x + 104 * sign, 404, 0.91),
            seams=(0.48,),
            dark=True,
        )
        u = x if sign > 0 else x - 84
        face = facing(0.76)
        slab("Sill end cap", "Hide dark", face, cut(u, 455, 84, 50, 5), 5, 1)
        recess(face, cut(u + 7, 462, 70, 32, 3))
        strip(face, u + 12, 468, 60, 9)


def console():
    collection("03  |  Raised switch housing")
    shell("Upper cowl", [(219, 390), (277, 336), (365, 336), (421, 390)], 1.03, "Hide")
    top = facing(1.01)
    recess(top, [(261, 365), (281, 345), (362, 345), (382, 365)])
    for x in (293, 326):
        keys(top, x, 349, 25, 12, 4, 2)
    for x in (282, 361):
        screw(top, x, 357, 1.8)

    collection("04  |  Wing consoles")
    switchbank((148, 383, 0.99), (4, 440, 0.81), (141, 454, 0.93), lamps=True)
    switchbank((501, 383, 0.99), (637, 437, 0.81), (506, 454, 0.93), lamps=True)
    for x, sign in ((152, 1), (496, -1)):
        for i in range(8):
            y = 374 + i * 8
            width = 47 - i * 5
            u = x if sign > 0 else x - width
            slab(
                "Demister vane",
                "Charcoal",
                facing(1.02),
                cut(u, y, width, 4, 1),
                3,
                0.7,
            )

    collection("05  |  Instrument well")
    face = facing(0.91)
    slab(
        "Main fascia",
        "Hide",
        face,
        [(146, 455), (204, 370), (438, 370), (504, 455)],
        6,
        1,
    )
    plotter(317, 412, 112, 75, 0.91)
    recess(face, [(196, 395), (209, 375), (255, 375), (255, 395)])
    selector(face, 229, 385, 7)
    recess(face, [(161, 449), (195, 400), (255, 400), (255, 449)])
    keys(face, 189, 426, 24, 19, 4, 3)
    strip(face, 197, 407, 22, 6)
    keys(face, 233, 405, 14, 39, 2, 6)
    for x in (198, 206, 214):
        button(face, x, 419, 2, "Pilot yellow")
    recess(face, [(379, 375), (434, 375), (475, 428), (379, 428)])
    monitor(face, 395, 388, 41, 28, 5, "bearing")
    tabs(face, 445, 400, 8, 22, 4, True)
    keys(face, 385, 435, 84, 13, 12, 2)
    shell(
        "Knee bolster",
        [(-90, 509), (147, 454), (504, 454), (740, 514), (740, 550), (-90, 550)],
        0.81,
        "Hide dark",
    )
    for x in range(140, 500, 60):
        slab("Wear pad", "Panel", facing(0.8), cut(x, 465, 59, 34, 3), 5, 1)


def assemble(*, wide=False):
    start()
    canopy()
    console()
    if wide:
        quarter_windows()
    light("Claymore")


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :], builder=assemble)
