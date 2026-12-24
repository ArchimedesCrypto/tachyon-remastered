"""Drive and receiver hardware for original transport studies."""

from math import cos, sin, tau


def thruster(k, origin, radius, shroud="Pearl", flutes=12):
    """The reference point is the center of the exit plane. Discharge is along +Y."""
    x, y, z = origin
    r = radius

    def axial(d):
        return x, y + d * r, z

    def sleeve(material, d, outer, inner, length, bevel=0):
        k.ring(material, axial(d), outer * r, inner * r, length * r, "y", bevel * r, count=24)

    k.lathe(
        "Ink",
        origin,
        "y",
        [
            (a * r, b * r)
            for a, b in (
                (-2.824, 0.748),
                (-2.51, 1.101),
                (-1.69, 1.115),
                (-0.871, 0.833),
                (-0.144, 0.967),
            )
        ],
        24,
        0.032 * r,
        False,
    )
    sleeve(shroud, -2.19, 1.16, 1.016, 0.71, 0.026)
    sleeve("Copper", -1.761, 1.136, 0.961, 0.14, 0.017)
    sleeve("Titanium", -0.31, 1.022, 0.922, 0.493, 0.018)
    sleeve("Ink", -0.103, 0.973, 0.863, 0.127, 0.025)
    sleeve("Drive", -0.042, 1.0, 0.951, 0.048)
    k.drum("Drive", axial(-0.121), 0.768 * r, 0.081 * r, "y", count=24)
    k.drum("Ink", axial(-0.072), 0.491 * r, 0.089 * r, "y", count=20)
    k.drum("Drive", axial(-0.04), 0.347 * r, 0.06 * r, "y", count=20)
    if not k.fine:
        return
    for i in range(flutes):
        a = tau * i / flutes

        def at(d, rad):
            return x + rad * r * cos(a), y + d * r, z + rad * r * sin(a)

        k.beam("Titanium", at(-1.632, 1.06), at(-0.447, 0.984), 0.167 * r, 0.135 * r, 0.013 * r)
        k.beam("Brass", at(-1.611, 1.116), at(-1.023, 1.088), 0.082 * r, 0.076 * r, 0.009 * r)
        k.beam("Ink", at(-0.061, 0.452), at(-0.061, 0.812), 0.061 * r, 0.072 * r, 0.007 * r)


def receiver(k, x, y, z, r=1):
    k.drum("Titanium", (x, y, z), 0.478 * r, 0.579 * r, bevel=0.048 * r)
    k.drum("Ink", (x, y, z + 0.317 * r), 0.346 * r, 0.273 * r, count=12)
    k.box("Titanium", (x, y, z + 0.966 * r), (0.226 * r, 0.226 * r, 1.344 * r), 0.035 * r)
    k.box("Pearl", (x, y, z + 1.584 * r), (1.343 * r, 0.329 * r, 0.33 * r), 0.043 * r)
    k.box("Signal", (x, y, z + 1.855 * r), (0.217 * r, 0.246 * r, 0.234 * r), 0.043 * r)
    for s in (-1, 1):
        k.box(
            "Drive", (x + s * 0.651 * r, y, z + 1.584 * r), (0.162 * r, 0.349 * r, 0.26 * r), 0.022 * r
        )
        if k.fine:
            k.beam(
                "Ink",
                (x + s * 0.44 * r, y, z + 0.106 * r),
                (x, y, z + 1.294 * r),
                0.131 * r,
                0.089 * r,
                0.014 * r,
            )
            k.drum("Ink", (x + s * 0.407 * r, y, z + 1.956 * r), 0.034 * r, 0.68 * r, count=8)
