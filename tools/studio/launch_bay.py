"""Recessed launch hardware. All dimensions are in module-local OCF units."""

import numpy as np


def deck_finish(mat, faction="sol"):
    """Sixteen metres of staggered armour, grip slots and exhaust streaks."""
    from tools.studio.finishes import texture

    y, x = np.mgrid[:512, :512]
    rng = np.random.default_rng(2202)
    col = (x + 64 * (y // 256)) % 512
    u, v = col % 128, y % 256
    edge = np.minimum.reduce([u, 127 - u, v, 255 - v])
    tone = (
        rng.normal(1, 0.045, x.shape)
        + rng.normal(0, 0.08, (2, 4))[y // 256, col // 128]
    )
    tone -= 0.24 * np.exp(-(((x % 128 - 64) / 18) ** 2)) * rng.random((1, 512))
    tone[edge < 2] *= 0.25
    tone[edge == 3] *= 1.35
    tone[(np.minimum(u, 127 - u) - 9) ** 2 + (np.minimum(v, 255 - v) - 9) ** 2 < 8] *= (
        0.24
    )
    grate = (u > 19) & (u < 109) & (v > 24) & (v < 232)
    tone[grate & ((v + u // 12 * 4) % 8 < 3) & (u % 12 < 10)] *= 0.52
    tint = {
        "sol": (0.49, 0.54, 0.59),
        "bora": (0.41, 0.37, 0.32),
        "galspan": (0.55, 0.63, 0.73),
        "frontier": (0.47, 0.44, 0.39),
        "mystery": (0.32, 0.35, 0.38),
    }[faction]
    if faction in ("bora", "mystery"):
        tone[grate & ((u % 12) < 8) & ((v % 12) < 9)] *= 0.36
    elif faction == "galspan":
        tone[grate] = 0.96 + 0.18 * (tone[grate] - 0.8)
    elif faction == "frontier":
        tone *= rng.uniform(0.75, 1.1, (1, 512))
    nodes = mat.node_tree.nodes
    paint = nodes.new("ShaderNodeTexImage")
    paint.location = (-560, 300)
    paint.image = texture("Grip plates", tone[:, :, None] * np.array(tint))
    mat.node_tree.links.new(
        paint.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"]
    )


def runway(k, faction, start, end, floor, width, bays):
    """Build from the back toward the lip, including negative-Z launch axes."""
    span = abs(end - start)
    step = (end - start) / bays
    mid = (start + end) / 2
    corporate = faction == "galspan"
    paint = "Brass" if faction in ("bora", "galspan") else "Pearl"
    lamp = "Signal" if faction in ("frontier", "mystery") else "Drive"
    if not k.fine and faction in ("frontier", "mystery"):
        # A single upward face fits even the eight-triangle reserve on Mystery.
        k.raw(
            "Deck",
            [
                (x, floor, z)
                for x, z in [
                    (-width, min(start, end)),
                    (-width, max(start, end)),
                    (width, max(start, end)),
                    (width, min(start, end)),
                ]
            ],
            [(0, 1, 2, 3)],
        )
        return
    k.box("Deck", (0, floor - 0.04, mid), (2 * width, 0.08, span))

    if not k.fine:
        return

    def stripe(mat, x, z, w, length, height, skew=0):
        k.loft(
            mat,
            [
                [
                    (x + dx + skew * t, floor + y, z + t * length)
                    for dx, y in [
                        (-w / 2, 0),
                        (w / 2, 0),
                        (w / 2, height),
                        (-w / 2, height),
                    ]
                ]
                for t in (-0.5, 0.5)
            ],
        )

    for side in (-1, 1):
        x = side * width
        stripe(paint, x * 0.54, mid, width * 0.014, span, 0.04)
        stripe("Ink", x * 0.74, mid, width * 0.112, span, 0.025)
        for i in range(bays):
            z = start + (i + 0.5) * step
            stripe("Ink", x * 0.89, z, width * 0.06, step * 0.62, 0.03)
            stripe(lamp, x * 0.89, z, width * 0.027, step * 0.48, 0.08)
            stripe(
                "Drive" if corporate else paint,
                x * 0.1,
                z,
                width * 0.049,
                -step * 0.32,
                0.07,
                x * 0.2,
            )
            if corporate:
                k.loft(
                    "Brass",
                    [
                        [
                            (x * u, floor + h, z + step * v)
                            for u, v in [(0.69, -0.24), (0.79, -0.24), (0.74, 0.24)]
                        ]
                        for h in (0, 0.06)
                    ],
                )
            else:
                for j in (-1, 0, 1):
                    stripe(
                        paint,
                        x * 0.74,
                        z + j * step / 3,
                        width * 0.042,
                        step * 0.235,
                        0.055,
                        x * 0.067,
                    )
            if faction == "mystery":
                stripe("Amber", x * 0.58, z, width * 0.012, step * 0.23, 0.05)


def bulkheads(k, faction, start, end, bottom, top, foot, head, bays):
    """Follow the wall batter. Foot and head measure the innermost rib faces."""
    if not k.fine:
        return
    step = (end - start) / bays
    lamp = "Signal" if faction == "frontier" else "Drive"
    trim = "Ceramic" if faction == "galspan" else "Titanium"
    for i in range(bays):
        z = start + step * (i + 0.5)
        for s in (-1, 1):

            def panel(mat, lo, hi, offset, length, inset, rake=0):
                bend = 20.26 / (top - bottom) if faction == "galspan" else 1
                levels = [lo, bend, hi] if lo < bend < hi else [lo, hi]
                k.loft(
                    mat,
                    [
                        [
                            (
                                s
                                * (
                                    foot
                                    + (head - foot) * (min(t / bend, 1))
                                    + inset
                                    + x
                                ),
                                bottom + (top - bottom) * t,
                                z + step * (offset + d + rake * (t - 0.5)),
                            )
                            for x, d in [
                                (0, -length / 2),
                                (1, -length / 2),
                                (1, length / 2),
                                (0, length / 2),
                            ]
                        ]
                        for t in levels
                    ],
                )

            panel("Deck", 0, 1, 0, 0.99, 0.18)
            panel("Ink", 0.18, 0.82, 0, 0.56, 0.13)
            panel(trim, 0.22, 0.78, 0, 0.41, 0.09)
            for d in (-1, 1):
                panel(lamp, 0.26, 0.74, d * 0.24, 0.038, 0.07)
                panel(trim, 0, 1, d * 0.38, 0.074, 0, -d * 0.15)
            panel("Titanium", 0, 1, 0.47, 0.055, 0.02)
            k.box("Ink", (s * head * 0.51, top + 0.6, z), (head * 0.17, 1, step * 0.89))
            k.box(lamp, (s * head * 0.51, top + 0.5, z), (head * 0.077, 1, step * 0.75))
            k.box(
                trim,
                (s * head / 2, top + 0.53, z + step * 0.46),
                (head, 1, step * 0.066),
            )
