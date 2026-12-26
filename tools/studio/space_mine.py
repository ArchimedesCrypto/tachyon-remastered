"""Six opposed contact fuzes around a faceted charge."""

from math import cos, sin, tau

from .ordnance import Store, TILING as TILING, enamel
from .parts import axis_point


def dress(paints):
    enamel(paints, 337, "ff400d", 0.098)
    # Preview the warning pulse in the editable source. Profile 1 exports
    # frame one only. In flight the game supplies the actual modulation.
    graph = paints["Drive"].node_tree
    strength = graph.nodes["Principled BSDF"].inputs["Emission Strength"]
    for frame, gain in ((0, 5), (1, 5), (12, 0.6), (24, 5)):
        strength.default_value = gain
        strength.keyframe_insert(data_path="default_value", frame=frame)
    graph.animation_data.action.fcurves[0].modifiers.new("CYCLES")


def build(fine):
    k = Store(fine)
    k.group = "Magazine"
    k.lathe(
        "Ink",
        (0, 0, 0),
        "z",
        [(-0.99, 0.54), (-0.51, 1.095), (0.51, 1.095), (0.99, 0.54)],
        8 if fine else 24,
        loop=False,
    )
    for i in range(8):
        a = tau * i / 8
        k.tile("Titanium", "z", a, 0, 0.794, 0.956, 0.89, 1.048, 0.04)
        # Diagonal plates carry the protected observation windows.
        if i % 2:
            k.tile("Ink", "z", a, 0, 0.61, 0.445, 1.02, 1.071, 0.02)
            k.tile("Glass", "z", a, 0, 0.518, 0.31, 1.05, 1.077)
            k.tile("Drive", "z", a, 0, 0.39, 0.074, 1.07, 1.081)
            for sign in (-1, 1):
                k.tile("Ochre", "z", a, sign * 0.345, 0.735, 0.136, 1.02, 1.054)
                if fine:
                    for j in range(5):
                        w = -0.325 + j * 0.138
                        k.panel(
                            "Ink",
                            "z",
                            a,
                            [
                                (w, sign * 0.276),
                                (w + 0.062, sign * 0.276),
                                (w + 0.138, sign * 0.414),
                                (w + 0.076, sign * 0.414),
                            ],
                            1.051,
                            1.058,
                        )
                    for j in range(3):
                        k.tile("Titanium", "z", a, sign * (0.093 + j * 0.048), 0.53, 0.024, 1.067, 1.099)
        for sign in (-1, 1):
            k.loft(
                "Titanium",
                [
                    [
                        (r * cos(a + b), r * sin(a + b), sign * z)
                        for b, r in [
                            (-0.37, radius - 0.09),
                            (0.37, radius - 0.09),
                            (0.37, radius),
                            (-0.37, radius),
                        ]
                    ]
                    for z, radius in [(0.515, 1.136), (0.977, 0.607)]
                ],
                0.014,
            )

    for axis in "xyz":
        for sign in (-1, 1):

            def hub(d):
                return axis_point((0, 0, 0), axis, 0, 0, sign * d)

            # Load-bearing collars, a telescoping stem and a recessed hot contact.
            k.group = "Contacts"
            for mat, d, r, length in [
                ("Ink", 1.014, 0.516, 0.155),
                ("Ochre", 1.117, 0.46, 0.106),
                ("Titanium", 1.186, 0.396, 0.078),
                ("Ink", 1.31, 0.287, 0.21),
                ("Vermilion", 1.33, 0.304, 0.058),
                ("Titanium", 1.441, 0.331, 0.104),
                ("Ochre", 1.546, 0.247, 0.128),
                ("Ink", 1.66, 0.209, 0.115),
                ("Pearl", 1.688, 0.214, 0.031),
                ("Signal", 1.798, 0.102, 0.16),
                ("Drive", 1.87, 0.066, 0.06),
            ]:
                k.drum(mat, hub(d), r, length, axis, count=24)
            k.lathe(
                "Titanium",
                hub(0),
                axis,
                [
                    (sign * d, r)
                    for d, r in [
                        (1.706, 0.233),
                        (1.775, 0.234),
                        (1.925, 0.153),
                        (1.925, 0.112),
                        (1.781, 0.106),
                        (1.706, 0.114),
                    ]
                ],
                24,
            )
            k.studs(axis, sign * 1.224, 0.35, 0.021, 12)
            if fine:
                for j in range(8):
                    a = tau * j / 8
                    k.tile("Ink", axis, a, sign * 1.114, 0.079, 0.11, 0.426, 0.474, 0.007)
                    k.tile("Titanium", axis, a, sign * 1.32, 0.044, 0.188, 0.278, 0.321, 0.007)
                    k.tile("Ink", axis, a, sign * 1.542, 0.04, 0.087, 0.228, 0.255)
    return k
