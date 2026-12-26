"""Offline region studies. Run python -m tools.studio.skies OUTPUT --blender PATH."""

import argparse
from math import pi
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MAPS = ROOT / "assets/studies/orbit/r01"
ASPECT = 9 / 16

# Dust stops and limb tint in sRGB. Positions from bottom left, radii in frame widths.
# The last vector points from the sphere to its key light (+Y is away from camera).
VIEWS = {
    "sol": (17, "13243a", "43586c", "a2caff", "giant", (0.96, 0.26, 0.35), (-0.91, 0.37, 0.58)),
    "hub": (29, "223450", "6a889f", "84bbef", "giant", (0.285, 0.44, 0.148), (0.8, 1.4, 0.45)),
    "bora": (41, "494429", "b96932", "ffad6d", "rust", (0.052, 0.18, 0.292), (0.64, 0.6, 0.76)),
    "galspan": (63, "29285b", "81548f", "65c0ff", "ocean", (0.79, 0.58, 0.191), (-0.8, 0.21, 0.54)),
    "frontier": (74, "372128", "ab422a", "ff8353", "ash", (0.71, -0.39, 0.49), (-0.54, 1.25, 0.72)),
    "twilight": (82, "372547", "35846c", "85eed4", "slate", (0.313, 0.56, 0.158), (0.11, 1, 0.08)),
}


def linear(hex_color, gain=1):
    return tuple(gain * ((v / 255 + 0.055) / 1.055) ** 2.4 for v in bytes.fromhex(hex_color))


def sky(scene, name, seed, low, high, rim, position, light):
    import bpy
    from celestial import Shader

    scene.world = bpy.data.worlds.new(name)
    g = Shader(scene.world)
    window = g.node("TexCoord").outputs["Window"]
    uv = g.vector("MULTIPLY", window, (1, ASPECT, 0))
    point = g.vector("ADD", uv, (seed * 0.13, seed * 0.41, seed * 0.07))
    # Stretch the emission front, then extinguish it behind a finer layer of dust.
    drift = g.vector("MULTIPLY", point, (1, 1.85, 1))
    gas = g.noise(drift, 2.8, 9, 0.66, 0.78)
    dust = g.noise(point, 6.8, 9, 0.69, 0.53)
    density = g.op("MULTIPLY", gas, dust)
    color = g.ramp(
        density,
        [
            (0.16, (0.00055, 0.00085, 0.0021)),
            (0.224, (0.0012, 0.0017, 0.0036)),
            (0.28, linear(low, 0.25)),
            (0.352, linear(low)),
            (0.445, linear(high)),
            (0.58, linear(high, 1.42)),
        ],
    )
    for scale, width, tone in [
        (128, 0.046, (0.17, 0.22, 0.33)),
        (61, 0.031, (0.78, 0.91, 1.2)),
        (19, 0.019, (2.8, 2.6, 2.4)),
    ]:
        stars = g.node("TexVoronoi")
        stars.voronoi_dimensions = "2D"
        stars.inputs["Scale"].default_value = scale
        g.wire(stars.inputs["Vector"], point)
        core = g.ramp(stars.outputs["Distance"], [(0, tone), (width, (0, 0, 0))])
        flux = g.op("POWER", stars.outputs["Color"], 2.4)
        color = g.blend("ADD", color, core, flux)

    x, y, radius = position
    offset = g.vector("SUBTRACT", uv, (x, y * ASPECT, 0))
    distance = g.vector("DOT_PRODUCT", offset, offset)
    radial = g.op("SQRT", distance, 0)
    height = g.op("SUBTRACT", g.op("DIVIDE", radial, radius), 1)
    incidence = g.vector("DOT_PRODUCT", offset, (light[0], light[2], 0))
    sunward = g.op("DIVIDE", incidence, radius)
    eclipse = name == "twilight"
    weight = g.op("ADD", 0.32 if eclipse else 0.015, g.op("MULTIPLY", 5 if eclipse else 1, sunward), True)
    halo = g.ramp(
        height,
        [
            (0, linear(rim, 0.52)),
            (0.004, linear(rim, 0.14)),
            (0.014, linear(rim, 0.027)),
            (0.05, linear(rim, 0.004)),
            (0.14, (0, 0, 0)),
        ],
    )
    color = g.blend("ADD", color, halo, weight)
    if name == "hub" or eclipse:
        center = (x + 0.795 * radius, y * ASPECT + 0.58 * radius, 0) if eclipse else (0.777, 0.405, 0)
        delta = g.vector("SUBTRACT", uv, center)
        r = g.op("SQRT", g.vector("DOT_PRODUCT", delta, delta), 0)
        sun = g.ramp(r, [(0.0058, (1.4, 1.5, 1.6)), (0.0066, (0, 0, 0))])
        for width, power in ((0.009, 0.93), (0.021, 0.14), (0.059, 0.018)):
            t = g.op("DIVIDE", r, width)
            falloff = g.op("EXPONENT", g.op("MULTIPLY", -1, g.op("MULTIPLY", t, t)), 0)
            sun = g.blend("ADD", sun, (*linear("88bcff", power), 1), falloff)
        color = g.blend("ADD", color, sun)
    g.wire(g.node("OutputWorld").inputs[0], g.glow(color))


def rings(body, radius, light):
    """Attenuate the briefing debris bands inside the planet's shadow cylinder."""
    from celestial import Shader, belt
    from mathutils import Vector

    belt(body, radius, 38, (0.135, 0.157, 0.19))
    body.rotation_euler = (0.24, -0.31, 0)
    for band in body.children:
        g = Shader(band.data.materials[0])
        pos = g.node("NewGeometry").outputs["Position"]
        delta = g.vector("SUBTRACT", pos, body.location)
        length2 = g.vector("DOT_PRODUCT", delta, delta)
        axial = g.vector("DOT_PRODUCT", delta, Vector(light).normalized())
        behind = g.op("MINIMUM", axial, 0)
        radial2 = g.op("SUBTRACT", length2, g.op("MULTIPLY", behind, behind))
        shade = g.ramp(
            g.op("DIVIDE", radial2, radius**2), [(0.93, (0.006, 0.008, 0.014)), (1.07, (0.21, 0.24, 0.29))]
        )
        grain = g.noise(length2, 9, 4, 0.59)
        g.wire(g.node("OutputMaterial").inputs[0], g.glow(shade, g.op("POWER", grain, 2.25)))


def planet(name, surface, position, light, rim, weather):
    import bpy
    from celestial import Shader
    from mathutils import Vector

    x, y, radius = position
    center = (10 * (x - 0.5), 0, 10 * ASPECT * (y - 0.5))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=10 * radius, location=center)
    body = bpy.context.object
    body.modifiers.new("Smooth limb", "SUBSURF").render_levels = 1
    bpy.ops.object.shade_smooth()
    body.rotation_euler = (0.17, 0.26 if name == "sol" else -0.32, 0.16)
    mat = bpy.data.materials.new(surface)
    body.data.materials.append(mat)
    g = Shader(mat)
    tex = g.node("TexImage")
    tex.image = bpy.data.images.load(str(MAPS / (surface + ".png")))
    albedo = tex.outputs[0]
    if name == "hub":
        rings(body, radius * 10, light)
        albedo = g.blend("MULTIPLY", albedo, (0.14, 0.32, 0.57, 1))
    if name == "galspan":
        cirrus = g.node("TexImage")
        cirrus.image = bpy.data.images.load(str(weather))
        cirrus.image.colorspace_settings.name = "Non-Color"
        albedo = g.blend("MIX", albedo, (0.64, 0.81, 1, 1), g.op("MULTIPLY", cirrus.outputs[0], 0.38))
    geo = g.node("NewGeometry")
    normal = geo.outputs["Normal"]
    facing = g.vector("DOT_PRODUCT", normal, geo.outputs["Incoming"])
    sun = g.vector("DOT_PRODUCT", normal, Vector(light).normalized())
    day = g.op("MAXIMUM", sun, 0)
    strength = g.op("ADD", 0.001, g.op("MULTIPLY", day, 0.69))
    color = g.blend("MULTIPLY", albedo, strength)
    if name == "frontier":
        point = g.node("TexCoord").outputs["Generated"]
        warp = g.noise(point, 9, 8, 0.68, 0.38)
        faults = g.node("TexVoronoi")
        faults.feature = "DISTANCE_TO_EDGE"
        faults.inputs["Scale"].default_value = 8
        g.wire(faults.inputs[0], g.vector("ADD", point, g.op("MULTIPLY", warp, 0.068)))
        fissure = g.ramp(
            faults.outputs["Distance"],
            [(0, (0.9, 0.16, 0.024)), (0.002, (0.21, 0.025, 0.004)), (0.006, (0, 0, 0))],
        )
        color = g.blend("ADD", color, fissure, g.op("MULTIPLY", warp, warp))
    edge = g.ramp(
        facing,
        [
            (0, linear(rim, 1.3)),
            (0.09, linear(rim, 0.42)),
            (0.21, linear(rim, 0.078)),
            (0.38, linear(rim, 0.009)),
            (0.68, (0, 0, 0)),
        ],
    )
    intensity = g.op(
        "ADD",
        0.25 if name == "twilight" else 0.006,
        g.op("MULTIPLY", 5 if name == "twilight" else 1.4, day),
        True,
    )
    g.wire(g.node("OutputMaterial").inputs[0], g.glow(g.blend("ADD", color, edge, intensity)))


def render(folder, weather, names):
    import bpy

    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Run the sky study from a fresh background Blender process")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        if not any(card.type == "OPTIX" for card in prefs.devices):
            raise RuntimeError("OptiX unavailable")
        for card in prefs.devices:
            card.use = card.type == "OPTIX"
        scene.cycles.device = "GPU"
        scene.cycles.samples = 16
        scene.cycles.use_denoising = False
        scene.cycles.use_adaptive_sampling = False
        scene.render.resolution_x = 3840
        scene.render.resolution_y = 2160
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"
        scene.render.image_settings.color_mode = "RGB"
        scene.render.dither_intensity = 1.35
        scene.view_settings.view_transform = "Standard"
        bpy.ops.object.camera_add(location=(0, -16, 0), rotation=(pi / 2, 0, 0))
        scene.camera = bpy.context.object
        scene.camera.data.type = "ORTHO"
        scene.camera.data.ortho_scale = 10
        seed, low, high, rim, surface, position, light = VIEWS[name]
        sky(scene, name, seed, low, high, rim, position, light)
        planet(name, surface, position, light, rim, weather)
        if name == "sol":
            planet("moon", "luna", (0.314, 0.673, 0.046), light, "626972", weather)
        scene.render.filepath = str(folder / (name + ".png"))
        bpy.ops.render.render(write_still=True)


def main():
    from PIL import Image
    from tools.studio.atmosphere import coordinates
    from tools.studio.library import blender
    from tools.studio.terra import weather

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--blender", type=Path)
    parser.add_argument("--view", choices=VIEWS, action="append")
    args = parser.parse_args()
    names = args.view or list(VIEWS)
    if len(names) != len(set(names)):
        parser.error("Choose each view once")
    dest = args.output.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory() as tmp:
        cloud = Path(tmp) / "cirrus.png"
        if "galspan" in names:
            Image.fromarray((255 * weather(*coordinates(2048))).astype("uint8")).save(cloud)
        blender("skies.py", [dest, cloud, *names], Path(tmp) / "render.log", path=args.blender, timeout=900)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        output, mask, *views = sys.argv[sys.argv.index("--") + 1 :]
        render(Path(output), Path(mask), views)
    else:
        main()
