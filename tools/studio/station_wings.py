"""Service bays just beyond the original station camera's left and right edges."""

from . import concourse, europa
from .sightline import FLOOR, facing, patch, point


def returns(kit, orbital):
    """Terminate each wall with a recessed ventilation stack and armored jamb."""
    kit.group = "Service returns"
    scale = 2.2 if orbital else 1
    shell = "Enamel dark" if orbital else "Drab"
    for right in (False, True):
        wall = europa.WALL if orbital else (concourse.RIGHT if right else concourse.LEFT)
        edge = 644 if right else -4
        sign = 1 if right else -1
        bottom = (185 if right else 224) if orbital else 297
        outer = [(edge, -20), (edge + sign * 122, -20), (edge + sign * 122, bottom + 4), (edge, bottom)]
        if not right:
            outer = [outer[1], outer[0], outer[3], outer[2]]
        kit.slab("Charred", wall, outer, scale * 0.07)
        for a, b in ((0, 0.28), (0.29, 0.73), (0.74, 1)):
            kit.slab(shell, wall, patch(outer, 0, a, 1, b), 0.1 * scale, 0.03, 0.16 * scale)
        for a, b in ((0.045, 0.145), (0.855, 0.955)):
            rib = patch(outer, a, 0, b, 1)
            kit.slab("Plate", wall, rib, 0.21 * scale, 0.04, 0.48 * scale)
            kit.slab(shell, wall, patch(rib, 0.15, 0.12, 0.85, 0.9), 0.14 * scale, 0.025, 0.55 * scale)
            for t in (0.18, 0.66, 0.82):
                kit.slab(
                    "Gunmetal",
                    wall,
                    patch(rib, -0.1, t, 1.1, t + 0.03),
                    0.16 * scale,
                    0.02,
                    0.63 * scale,
                )
        duct = patch(outer, 0.24, 0.39, 0.76, 0.68)
        kit.slab("Soot", wall, duct, 0.12 * scale, 0.02, 0.25 * scale)
        concourse.louvres(
            kit,
            wall.shifted(0.26 * scale),
            patch(duct, 0.05, 0.04, 0.95, 0.96),
            12,
            "Gunmetal",
            0.38,
            0.08 * scale,
        )
        concourse.lamps(
            kit,
            wall,
            patch(outer, 0.31, 0.31, 0.69, 0.34),
            0.52 * scale,
            "Tube dim" if orbital or right else "Ember dim",
        )
        kit.stripes(
            "Hazard faded", wall, patch(outer, 0.24, 0.77, 0.76, 0.8), 9, 0.46, (1, 0.7), 0.17 * scale
        )
        for u in (0.18, 0.81):
            kit.tube(
                "Gunmetal",
                [wall.at(*p, 0.32 * scale) for p in patch(outer, u, 0, u + 0.01, 0.99)[::2]],
                0.042 * scale,
            )


def extend(kit, room):
    if room == "alpha":
        returns(kit, False)
        # Fold the terminal hood around the starboard end of the rack.
        hood = facing(3.05)
        kit.slab("Plate", hood, [(675, 255), (690, 267), (706, 490), (670, 490)], 0.12, 0.025)
        kit.slab("Bone", hood, [(674, 255), (685, 259), (687, 317), (674, 314)], 0.12, 0.01, 0.04)
        for x in (-118, 694):
            kit.slab(
                "Floor plate dark",
                FLOOR,
                [(x, 313), (x + 56, 313), (x + 56, 500), (x, 500)],
                0.05,
                0.012,
                0.03,
            )
    elif room == "europa":
        returns(kit, True)
        europa.curb(kit, [(-19, 255), (-8, 255), (-8, 356), (-24, 361)], 20, (1, -0.5))
    elif room == "bora":
        # Continue the three coolant lines under the near lip of the pit.
        kit.group = "Port lower pit"
        for i, y in enumerate((402, 418, 440)):
            d = 5.6 + 0.1 * i
            kit.tube("Oil black", [point(-40, y, d), point(-120, y + 24, d - 0.35)], 0.04, 10)
            kit.tube("Rust dark", [point(-36, y - 1, d + 0.04), point(-44, y + 1, d - 0.04)], 0.055)
    elif room == "bora_dispatch":
        kit.group = "Landing return"
        kit.tube("Rail tan", [point(-90, v, 4.4) for v in (384, 424, 462, 504)], 0.037)
        kit.tube("Rail tan", [point(-72, 292, 6.31), point(-72, 370, 6.31)], 0.033)
        for v in (384, 424, 462):
            kit.ball("Rail tan", point(-90, v, 4.4), 0.052, 16)
        for v, end, radius in ((462, 491, 0.045), (448, 477, 0.03)):
            kit.tube("Rail tan", [point(-60, v, 4.6), point(-90, end, 4.4)], radius)
        wall = facing(7)
        kit.slab("Deck umber", wall, [(-116, 164), (-15, 164), (-15, 271), (-116, 271)], 0.1, 0.02)
        concourse.louvres(kit, wall, [(-93, 180), (-32, 180), (-32, 236), (-93, 236)], 9, "Gunmetal", 0.4, 0.07)
    elif room == "galspan_dispatch":
        kit.group = "Starboard hose couplings"
        for u, v, r in ((648, 214, 0.062), (690, 132, 0.07), (712, 124, 0.06)):
            kit.tube("Hose steel", [point(u, v, 5.65), point(u + 7, v + 11, 5.8), point(u + 8, v + 14, 7)], r, 16)
            kit.tube("Shaft", [point(u, v, 5.65), point(u + 4, v + 6, 5.73)], r * 1.4, 16)
