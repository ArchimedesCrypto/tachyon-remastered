"""Original physically based Blender finishes. No external maps or photographs."""

import bpy
import numpy as np

# Display sRGB, metallic, microsurface roughness.
FINISHES = {
    "Ceramic": ("c7c5b9", 0.31, 0.38),
    "Ink": ("27303a", 0.74, 0.34),
    "Pearl": ("edeadf", 0.22, 0.30),
    "Lagoon": ("176178", 0.46, 0.29),
    "Titanium": ("8d98a0", 0.86, 0.38),
    "Copper": ("f26625", 0.48, 0.30),
    "Ochre": ("c48028", 0.43, 0.414),
    "Vermilion": ("ed4528", 0.43, 0.414),
    "Brass": ("b08450", 0.83, 0.365),
    "Glass": ("184154", 0.59, 0.128),
    "Drive": ("73f6ff", 0.15, 0.24),
    "Signal": ("ff8130", 0.19, 0.24),
}


def rgb(code):
    return tuple(x / 255 for x in bytes.fromhex(code))


def linear(values):
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v >= 0.04045 else v / 12.92 for v in values)


def texture(name, values, *, color=True):
    h, w, _ = values.shape
    bitmap = bpy.data.images.new(name, width=w, height=h, alpha=True, float_buffer=False)
    bitmap.colorspace_settings.name = "sRGB" if color else "Non-Color"
    pixels = np.empty((h, w, 4), np.float32)
    pixels[:, :, :3] = np.clip(values, 0.0, 1.0)
    pixels[:, :, 3] = 1.0
    bitmap.pixels.foreach_set(pixels.ravel())
    bitmap.update()
    bitmap.file_format = "PNG"
    bitmap.pack()
    return bitmap


def brushed(size):
    # A periodic brushed finish with small changes of rolling direction.
    rng = np.random.default_rng(40217)
    y, x = np.mgrid[0:size, 0:size] / size

    def band(rows, cols):
        a = rng.normal(0, 1, (rows, cols))
        for axis, coord, n in ((1, x[0], cols), (0, y[:, 0], rows)):
            p = coord * n
            i = p.astype(np.int32)
            t = p - i
            t = t * t * (3 - 2 * t)
            if axis == 0:
                t = t[:, None]
            a = np.take(a, i, axis=axis) * (1 - t) + np.take(a, (i + 1) % n, axis=axis) * t
        return a

    mill = 0.29 * band(5, 3) + 0.21 * band(34, 12) + 0.23 * band(size, 3) + 0.16 * band(size, 32)
    grain = rng.normal(0, 0.15, (size, size))
    blemish = np.zeros_like(grain)
    for _ in range(50):
        px, py = rng.integers(size, size=2)
        for n in range(rng.integers(1, 26)):
            blemish[(py + n // 9) % size, (px + n) % size] = rng.uniform(-1.15, 0.84)
    return (mill + grain + blemish)[:, :, None]


def freight_paint(hexcode):
    """Tileable baked enamel, scuffed to dull metal along fine tool marks."""
    size = 1024
    rng = np.random.default_rng(18023)
    grit = brushed(size)
    stain = np.zeros_like(grit)
    # A sum of periodic low harmonics gives broad patches of oxide beneath the fine dust.
    axis = np.arange(size) * (2 * np.pi / size)
    for n in (3, 5, 8, 13, 21, 34, 55, 89):
        phase = rng.uniform(0, 2 * np.pi, 2)
        strength = 1 / n**0.35
        stain[:, :, 0] += (
            strength
            * np.sin(axis[None, :] * n + phase[0] + 0.84 * np.sin(axis[:, None] * 2))
            * np.cos(axis[:, None] * (n + 2) + phase[1] + 0.75 * np.sin(axis[None, :] * 3))
        )
    cut = np.zeros_like(stain)
    for _ in range(560):
        x, y = rng.integers(0, size, 2)
        # Local chips and dragged scratches. Wrap at all four borders.
        angle = rng.uniform(0, 2 * np.pi)
        length = max(2, int(min(rng.exponential(8), 69)))
        run = np.arange(length)
        u = (x + np.rint(run * np.cos(angle)).astype(int)) % size
        v = (y + np.rint(run * np.sin(angle)).astype(int)) % size
        cut[v, u, 0] = rng.uniform(0.38, 0.97) * rng.uniform(0.51, 1, length)
    chips = np.clip((0.96 * grit + stain * 0.78 - 1.32) * 2.8, 0, 0.95)
    exposed = np.maximum(cut, chips)
    coat = np.array(rgb(hexcode)) * (1 + grit * 0.115 - np.abs(stain) * 0.094)
    metal = np.array([0.34, 0.31, 0.275]) * (1 + grit * 0.135)
    albedo = (1 - exposed) * coat + exposed * metal
    roughness = 0.414 + grit * 0.134 + stain * 0.063 - exposed * 0.104
    metallic = 0.43 + exposed * 0.48
    return albedo, np.concatenate([np.ones_like(grit), roughness, metallic], axis=2)


def finishes(names):
    base = brushed(512)
    paints = {}
    for key, (hexcode, metal, rough) in FINISHES.items():
        if key not in names:
            continue
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        shader = nodes.get("Principled BSDF")
        color = linear(rgb(hexcode))
        mat.diffuse_color = (*color, 1)
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough
        if key in {"Ceramic", "Lagoon", "Titanium", "Ochre", "Vermilion", "Brass"}:
            diffuse = nodes.new("ShaderNodeTexImage")
            diffuse.location = (-560, 300)
            amount = 0.093 if key == "Titanium" else 0.048
            if key in {"Ochre", "Vermilion"}:
                colour, wear = freight_paint(hexcode)
            else:
                colour = np.array(rgb(hexcode)) * (1 + base * amount)
            diffuse.image = texture(key + " base", colour)
            links.new(diffuse.outputs["Color"], shader.inputs["Base Color"])
            if key in {"Titanium", "Ochre", "Vermilion"}:
                mr = nodes.new("ShaderNodeTexImage")
                mr.location = (-840, -55)
                mr.image = texture(
                    {"Ochre": "Freight enamel MR", "Vermilion": "Rescue enamel MR"}.get(key, "Rolled alloy MR"),
                    wear
                    if key in {"Ochre", "Vermilion"}
                    else np.concatenate([base * 0 + 1, rough + base * 0.114, metal + base * 0.03], axis=2),
                    color=False,
                )
                channels = nodes.new("ShaderNodeSeparateRGB")
                channels.location = (-455, -35)
                links.new(mr.outputs["Color"], channels.inputs[0])
                links.new(channels.outputs["G"], shader.inputs["Roughness"])
                links.new(channels.outputs["B"], shader.inputs["Metallic"])
        if key == "Glass":
            shader.inputs["Alpha"].default_value = 0.88
            mat.blend_method = "BLEND"
            mat.show_transparent_back = False
        if key in {"Drive", "Signal"}:
            lamp = nodes.new("ShaderNodeTexImage")
            lamp.location = (-550, -80)
            y, x = np.mgrid[:32, :32]
            led = (0.86 + 0.14 * np.cos(2 * np.pi * x / 4.0) * np.cos(2 * np.pi * y / 4.0))[:, :, None]
            lamp.image = texture(key + " phosphor", led * np.array(rgb(hexcode)))
            links.new(lamp.outputs["Color"], shader.inputs["Emission"])
            shader.inputs["Emission Strength"].default_value = 4.5 if key == "Drive" else 3.1
        paints[key] = mat
    return paints
