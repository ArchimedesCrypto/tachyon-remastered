"""Battleaxe double arch and freestanding binnacle."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio.bora_cockpit import header, light, plotter, render, shell, spar, start
from tools.studio.bulkhead import keys, monitor, recess, selector, tabs
from tools.studio.cabin import collection, cut, facing, slab


def crown():
    collection("01  |  Upper arch")
    shell(
        "Lintel",
        [
            (103, 3),
            (534, 3),
            (607, 46),
            (582, 125),
            (514, 85),
            (123, 85),
            (64, 125),
            (39, 46),
        ],
    )
    shell(
        "Sun visor",
        [
            (103, 3),
            (534, 3),
            (607, 46),
            (566, 81),
            (518, 56),
            (120, 56),
            (79, 81),
            (39, 46),
        ],
        1.04,
        "Hide dark",
    )
    header(319, 36, 399, 39, 0.98, -1)
    spar((120, 58, 1.01), (518, 58, 1.01), (124, 84, 1.13), (514, 84, 1.13), dark=True)
    for x in (124, 461):
        face = facing(0.98)
        recess(face, cut(x, 24, 53, 24, 2))
        for y in (28, 38):
            tabs(face, x + 4, y, 45, 6, 3)


def arches(wide):
    collection("02  |  Roof returns and windshield uprights")
    for outer, inner, shoulder, heel, head, foot in (
        ((39, 46), (79, 82), (64, 125), (128, 347), (123, 85), (169, 304)),
        ((607, 46), (563, 82), (582, 127), (517, 347), (514, 85), (469, 304)),
    ):
        left = outer[0] < 320
        end = -80 if left else 720
        drop = 245 if left else 231
        lower = 428 if left else 420
        if wide:
            # Continue the two slopes beyond the wide crop.
            end += -48 if left else 48
            drop += 80 if left else 79
            lower += 101 if left else 105
        shell(
            "Outer bow",
            [outer, (end, drop), (end, lower), shoulder, inner],
            1.19,
            "Hide dark",
        )
        spar((*outer, 1), (end, drop, 0.76), (*inner, 1.03), (end, lower, 0.82))
        cap = (104, 5) if left else (534, 5)
        joint = (120, 56) if left else (518, 56)
        spar((*cap, 1), (*outer, 1), (*joint, 1.03), (*inner, 1.03), seams=(0.55,))
        shell("Pillar", [inner, shoulder, heel, foot, head, joint], 1.28)
        spar((*shoulder, 1), (*heel, 1.17), (*head, 1.04), (*foot, 1.21), dark=True)


def bridge(wide):
    collection("03  |  Lower arch and kick panels")
    shell(
        "Crossbar",
        [
            (128, 347),
            (169, 304),
            (469, 304),
            (517, 347),
            (484, 377),
            (458, 354),
            (181, 354),
            (159, 376),
        ],
        1.26,
    )
    spar(
        (169, 305, 1.21),
        (469, 305, 1.21),
        (173, 323, 1.16),
        (465, 323, 1.16),
        dark=True,
    )
    header(319, 334, 276, 22, 1.09, 1)
    for knee, turn, corner, toe, base, edge, top in (
        ((128, 347), (95, 422), (159, 376), (126, 474), (148, 510), -80, 127),
        ((517, 347), (548, 422), (484, 377), (516, 474), (492, 510), 720, 134),
    ):
        if wide:
            edge += -48 if edge < 0 else 48
            top -= 81 if edge < 0 else 80
        shell(
            "Footwell",
            [knee, turn, (edge, top), (edge, 540), (base[0], 540), base, toe, corner],
            1.31,
        )
        left = edge < 0
        joint = (104, 480) if left else (539, 480)
        peak = (173, 323) if left else (465, 323)
        lip = (181, 345) if left else (457, 345)
        spar((*peak, 1.14), (*knee, 1.15), (*lip, 1.13), (*corner, 1.15), seams=(0.7,))
        spar((*knee, 1.15), (*joint, 0.94), (*corner, 1.15), (*toe, 0.98))
        spar(
            (edge, top + 47, 0.84),
            (turn[0], 449, 0.98),
            (edge, top + 119, 0.77),
            (*joint, 0.94),
        )
        shell(
            "Padded side",
            [(edge, top + 104), joint, base, (base[0], 540), (edge, 540)],
            1.04,
            "Charcoal",
        )
        spar(
            (edge, top + 110, 0.8),
            (*joint, 0.94),
            (edge, top + 130, 0.79),
            (joint[0], 500, 0.93),
            seams=(0.35, 0.75),
        )

        if wide:
            # The diagonal kick rail terminates against a padded service panel.
            x = -74 if left else 714
            face = facing(0.75)
            slab("Service panel", "Hide dark", face, cut(x - 42, 352, 84, 155, 8), 5, 1)
            recess(face, cut(x - 32, 366, 64, 84, 4))
            for y in range(375, 443, 11):
                tabs(face, x - 26, y, 52, 6, 2)


def binnacle():
    collection("04  |  Isolated instrument hood")
    shell("Glare hood", [(141, 505), (191, 412.5), (450, 412.5), (502, 505)], 1.13)
    shell(
        "Leather roll", [(155, 505), (194, 426), (446, 426), (488, 505)], 1.08, "Oxide"
    )
    face = facing(1.02)
    slab("Panel", "Hide", face, [(168, 508), (206, 434), (435, 434), (473, 508)], 6, 1)
    plotter(322, 479, 108, 84, 1.02)
    recess(face, cut(207, 442, 54, 50, 3))
    monitor(face, 216, 451, 36, 23, 5, "bearing")
    recess(face, cut(384, 442, 54, 48, 3))
    selector(face, 411, 458, 10)
    keys(face, 392, 473, 39, 16, 6, 2)


def assemble(*, wide=False):
    start()
    crown()
    arches(wide)
    bridge(wide)
    binnacle()
    light("Battleaxe")


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :], builder=assemble)
