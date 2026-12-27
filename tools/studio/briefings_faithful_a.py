"""Restage Job Board illustrations 1-6 with the project's independent models.

Every scene repeats the framing of the card it replaces: subject, camera side, tilt,
extent within the picture and the position of each coloured cloud. Positions are
fractions of the frame measured from its lower left corner. No retail data is read.

blender --background --factory-startup --disable-autoexec --python-exit-code 1 \
    --python tools/studio/briefings_faithful_a.py -- hub OUTPUT.png 96 OPTIX
"""

from math import cos, radians, sin, tau
from pathlib import Path
from random import Random
import sys

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.studio import celestial, picture, stage
from tools.studio.parts import Kit

STUDIES = Path(__file__).resolve().parents[2] / "assets/studies"
WIDTH, HEIGHT = 768, 576


def linear(code):
    """An sRGB hex colour as linear light, so palettes can be read off the page."""
    parts = (int(code[i : i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in parts)


# Backdrops


class Sky(celestial.Shader):
    """Clouds are painted in window space and never light the subject."""

    def __init__(self, scene, seed, base="000003"):
        scene.world = bpy.data.worlds.new("Briefing sky")
        super().__init__(scene.world)
        rng = Random(seed)
        window = self.node("TexCoord").outputs["Window"]
        self.flat = self.vector("MULTIPLY", window, (1, HEIGHT / WIDTH, 0))
        self.point = self.vector("ADD", self.flat, (rng.uniform(-9, 9), rng.uniform(-9, 9), 0))
        # Curl the outlines of all clouds together, so neighbours share their edges.
        warp = self.node("TexNoise")
        self.wire(warp.inputs["Vector"], self.point)
        warp.inputs["Scale"].default_value = 3.4
        warp.inputs["Detail"].default_value = 7
        warp.inputs["Roughness"].default_value = 0.6
        curl = self.vector("SUBTRACT", warp.outputs["Color"], (0.5, 0.5, 0.5))
        self.curl = self.vector("MULTIPLY", curl, (0.42, 0.42, 0))
        self.color = self.rgb(base)

    def rgb(self, code):
        n = self.node("RGB")
        n.outputs[0].default_value = (*linear(code), 1)
        return n.outputs[0]

    def pool(self, x, y, rx, ry, turn=0, soft=1.0, ragged=1.0):
        """A soft ellipse: one in the middle, zero on its rim."""
        drift = self.vector("MULTIPLY", self.curl, (ragged, ragged, 0))
        moved = self.vector("ADD", self.flat, drift)
        shifted = self.vector("SUBTRACT", moved, (x, y * HEIGHT / WIDTH, 0))
        spin = self.node("VectorRotate")
        spin.rotation_type = "Z_AXIS"
        self.wire(spin.inputs["Vector"], shifted)
        spin.inputs["Angle"].default_value = -radians(turn)
        local = self.vector("DIVIDE", spin.outputs[0], (rx, ry * HEIGHT / WIDTH, 1))
        size = self.vector("DOT_PRODUCT", local, local)
        return self.op("POWER", self.op("SUBTRACT", 1, size, True), 1.5 * soft)

    def grain(self, scale, low, high, detail=9, roughness=0.62, distortion=0.35):
        n = self.noise(self.point, scale, detail, roughness, distortion)
        return self.op("DIVIDE", self.op("SUBTRACT", n, low), high - low, True)

    def cloud(self, where, code, power=1.0, scale=4.5, contrast=(0.3, 0.68), **shape):
        amount = self.op("MULTIPLY", self.pool(*where, **shape), self.grain(scale, *contrast))
        self.color = self.blend("ADD", self.color, self.rgb(code), self.op("MULTIPLY", amount, power))

    def veil(self, where, code, power=1.0, scale=4.5, contrast=(0.3, 0.68), **shape):
        """Cover what is behind, for dust and for clean changes of hue."""
        amount = self.op("MULTIPLY", self.pool(*where, **shape), self.grain(scale, *contrast))
        amount = self.op("MULTIPLY", amount, power, True)
        self.color = self.blend("MIX", self.color, self.rgb(code), amount)

    def threads(self, where, code, power=1.0, scale=3.0, sharp=22, **shape):
        """Bright filaments along the level line of a warped noise field."""
        n = self.noise(self.point, scale, 5, 0.5, 0.9)
        ridge = self.op("SUBTRACT", 1, self.op("ABSOLUTE", self.op("SUBTRACT", n, 0.5), 0))
        line = self.op("POWER", ridge, sharp)
        amount = self.op("MULTIPLY", self.op("MULTIPLY", line, self.pool(*where, **shape)), power)
        self.color = self.blend("ADD", self.color, self.rgb(code), amount)

    def stars(self, rate, radius, keep, power, tone="dfe4ff", mask=None):
        """Sparse round points. Only a share `keep` of the cells holds one."""
        dots = self.node("TexVoronoi")
        dots.voronoi_dimensions = "2D"
        dots.inputs["Scale"].default_value = rate
        self.wire(dots.inputs["Vector"], self.point)
        spark = self.op("SUBTRACT", 1, self.op("DIVIDE", dots.outputs["Distance"], radius), True)
        chance = self.node("SeparateRGB")
        self.wire(chance.inputs[0], dots.outputs["Color"])
        lit = self.op("LESS_THAN", chance.outputs[0], keep)
        size = self.op("ADD", 0.25, self.op("POWER", chance.outputs[1], 2))
        amount = self.op("MULTIPLY", self.op("MULTIPLY", spark, lit), self.op("MULTIPLY", size, power))
        if mask:
            amount = self.op("MULTIPLY", amount, mask)
        self.color = self.blend("ADD", self.color, self.rgb(tone), amount)

    def finish(self, fill, strength=1.0):
        rays = self.node("LightPath").outputs["Is Camera Ray"]
        ambient = self.glow((*linear(fill), 1), strength)
        self.wire(self.node("OutputWorld").inputs[0], self.mix(rays, ambient, self.glow(self.color)))


# Subjects


def model(key):
    old = set(bpy.data.objects)
    if "FINISHED" not in bpy.ops.import_scene.gltf(filepath=str(STUDIES / key / "r01" / "near.glb")):
        raise RuntimeError("Cannot read " + key)
    objects = set(bpy.data.objects) - old
    (root,) = [obj for obj in objects if obj.parent is None]
    return root, sorted((o for o in objects if o.type == "MESH"), key=lambda o: o.name)


def fit_out(scene, root, kit, scale=1.0):
    """Bolt a small kit to a model. Both then share one placement."""
    old = set(scene.objects)
    stage.realize(scene, kit)
    parts = sorted(set(scene.objects) - old, key=lambda o: o.name)
    for part in parts:
        part.parent = root
        part.scale = (scale,) * 3
    return parts


def repaint(meshes, finishes):
    """Grade base colours as (tint, saturation, value) and keep the baked wear."""
    for mat in {slot.material for mesh in meshes for slot in mesh.material_slots}:
        name = mat.name.partition(".")[0]
        if name not in finishes and "*" not in finishes:
            continue
        tint, saturation, value = finishes.get(name, finishes.get("*"))
        tree = mat.node_tree
        for shader in [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]:
            socket = shader.inputs["Base Color"]
            grade = tree.nodes.new("ShaderNodeHueSaturation")
            grade.inputs["Saturation"].default_value = saturation
            grade.inputs["Value"].default_value = value
            paint = tree.nodes.new("ShaderNodeMixRGB")
            paint.blend_type = "MULTIPLY"
            paint.inputs[0].default_value = 1
            paint.inputs[2].default_value = (*tint, 1)
            if socket.is_linked:
                tree.links.new(socket.links[0].from_socket, grade.inputs["Color"])
            else:
                grade.inputs["Color"].default_value = socket.default_value
            tree.links.new(grade.outputs[0], paint.inputs[1])
            tree.links.new(paint.outputs[0], socket)


def hull_plates(meshes, size=1.0, depth=0.5):
    """Break up plain fittings with three sizes of irregular, squared-off panels."""
    for mat in {slot.material for mesh in meshes for slot in mesh.material_slots}:
        tree = mat.node_tree
        for shader in [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]:
            socket = shader.inputs["Base Color"]
            if not socket.is_linked:
                continue
            color = socket.links[0].from_socket
            where = tree.nodes.new("ShaderNodeTexCoord").outputs["Object"]
            for stretch in ((0.4, 0.55, 1.1), (1.6, 1.3, 2.9), (4.7, 3.4, 6.1)):
                squash = tree.nodes.new("ShaderNodeVectorMath")
                squash.operation = "MULTIPLY"
                tree.links.new(where, squash.inputs[0])
                squash.inputs[1].default_value = Vector(stretch) / size
                cells = tree.nodes.new("ShaderNodeTexVoronoi")
                cells.distance = "CHEBYCHEV"
                cells.inputs["Scale"].default_value = 1
                cells.inputs["Randomness"].default_value = 0.28
                tree.links.new(squash.outputs[0], cells.inputs["Vector"])
                pick = tree.nodes.new("ShaderNodeSeparateRGB")
                tree.links.new(cells.outputs["Color"], pick.inputs[0])
                tone = tree.nodes.new("ShaderNodeMapRange")
                tree.links.new(pick.outputs[0], tone.inputs["Value"])
                tone.inputs["To Min"].default_value = 1 - depth
                tone.inputs["To Max"].default_value = 1 + 0.6 * depth
                layer = tree.nodes.new("ShaderNodeMixRGB")
                layer.blend_type = "MULTIPLY"
                layer.inputs[0].default_value = 1
                tree.links.new(color, layer.inputs[1])
                tree.links.new(tone.outputs["Result"], layer.inputs[2])
                color = layer.outputs[0]
            # Fine joints follow the length of the hull and wrap over its shoulders.
            axes = tree.nodes.new("ShaderNodeSeparateXYZ")
            tree.links.new(where, axes.inputs[0])
            wide = tree.nodes.new("ShaderNodeMath")
            wide.operation = "ABSOLUTE"
            tree.links.new(axes.outputs["X"], wide.inputs[0])
            girth = tree.nodes.new("ShaderNodeMath")
            girth.operation = "SUBTRACT"
            tree.links.new(axes.outputs["Z"], girth.inputs[0])
            tree.links.new(wide.outputs[0], girth.inputs[1])
            wrap = tree.nodes.new("ShaderNodeCombineXYZ")
            tree.links.new(axes.outputs["Y"], wrap.inputs[0])
            tree.links.new(girth.outputs[0], wrap.inputs[1])
            joints = tree.nodes.new("ShaderNodeTexBrick")
            joints.offset = 0.37
            joints.squash = 1.7
            joints.squash_frequency = 3
            tree.links.new(wrap.outputs[0], joints.inputs["Vector"])
            for name, value in (
                ("Scale", 1),
                ("Brick Width", 2.1 * size),
                ("Row Height", 1.15 * size),
                ("Mortar Size", 0.022 * size),
                ("Mortar Smooth", 0.3),
                ("Bias", 0),
            ):
                joints.inputs[name].default_value = value
            for name, value in (("Color1", 1), ("Color2", 0.82), ("Mortar", 0.4)):
                joints.inputs[name].default_value = (value, value, value, 1)
            layer = tree.nodes.new("ShaderNodeMixRGB")
            layer.blend_type = "MULTIPLY"
            layer.inputs[0].default_value = 1
            tree.links.new(color, layer.inputs[1])
            tree.links.new(joints.outputs["Color"], layer.inputs[2])
            tree.links.new(layer.outputs[0], socket)
            for name, value in (("Metallic", 0.3), ("Roughness", 0.52)):
                for link in list(shader.inputs[name].links):
                    tree.links.remove(link)
                shader.inputs[name].default_value = value


def slim(meshes, x, y, z):
    for mesh in meshes:
        mesh.data.transform(Matrix.Diagonal((x, y, z, 1)))


def dim(meshes, names, factor):
    for mat in {slot.material for mesh in meshes for slot in mesh.material_slots}:
        if mat.name.partition(".")[0] in names:
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    node.inputs["Emission Strength"].default_value *= factor


def turn(scene, view, roll):
    """Show the side that faces `view` in model axes. A positive roll is clockwise."""
    facing = (-Vector(view)).to_track_quat("-Z", "Y")
    return (
        Quaternion((0, 1, 0), radians(roll)) @ scene.camera.rotation_euler.to_quaternion() @ facing.inverted()
    )


def frame(scene, root, meshes, rotation, box, depth=0.0):
    """Fit the projected vertices to the width and centre of (left, bottom, right, top)."""
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = rotation
    root.location = (0, 0, 0)
    root.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    clouds = []
    for mesh in meshes:
        flat = np.empty(3 * len(mesh.data.vertices))
        mesh.data.vertices.foreach_get("co", flat)
        world = np.array(mesh.matrix_world)
        clouds.append(flat.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3])
    x, y, z = np.concatenate(clouds).T
    left, bottom, right, top = box
    center, span = celestial.plane(scene, (left + right) / 2, (bottom + top) / 2, depth)
    eye = scene.camera.location.y
    size = span * (right - left) / np.ptp(x)
    shift = center.copy()
    for _ in range(16):
        k = (depth - eye) / (depth + size * y - eye)
        xs, zs = (shift.x + size * x) * k, (shift.z + size * z) * k
        shift.x += center.x - (xs.max() + xs.min()) / 2
        shift.z += center.z - (zs.max() + zs.min()) / 2
        size *= span * (right - left) / np.ptp(xs)
    root.scale = (size,) * 3
    root.location = shift
    bpy.context.view_layer.update()
    height = np.ptp(zs) / (span * HEIGHT / WIDTH)
    print(f"FRAME {root.name} height {height:.3f} wanted {top - bottom:.3f}")
    return size


def sun(scene, name, toward, energy, tint, softness=2.0):
    """Parallel light arriving from the direction `toward` (x right, y away, z up)."""
    data = bpy.data.lights.new(name, "SUN")
    data.energy = energy
    data.angle = radians(softness)
    data.color = tint
    obj = stage.item(name, data, scene.collection)
    obj.location = Vector(toward) * 20
    picture.look(obj, Vector())


# Fittings that carry a silhouette from the old cards onto our hulls


def plating(kit, rng, side, x, ys, zs, count, finishes, proud=0.1):
    """Scatter shallow access panels over a flat flank."""
    for _ in range(count):
        length = rng.uniform(0.35, 1.5)
        height = rng.uniform(0.18, 0.8)
        y = rng.uniform(ys[0] + length / 2, ys[1] - length / 2)
        z = rng.uniform(zs[0] + height / 2, zs[1] - height / 2)
        thick = proud * rng.uniform(0.6, 1.8)
        kit.box(rng.choice(finishes), (side * x, y, z), (2 * thick, length, height), 0.025)


def hauler():
    """Forked ram bow, three saddle containers with ochre clamps, keel fin, tug and boom."""
    k = Kit(True)
    k.group = "Container rig"
    rng = Random(1301)
    greys = ("Hull light", "Ash light", "Pod light", "Ash", "Mono steel")
    darks = ("Ash dark", "Charred", "Pod shade")
    # Upper and lower jaw of the bow, with a dark slot between them.
    k.shell(
        "Ash light",
        [
            (-16.4, 2.3, 0.3, 0.9),
            (-13.4, 4.5, -0.5, 4.5),
            (-11.4, 4.7, -0.7, 4.9),
            (-9.6, 4.7, -0.7, 4.1),
            (-6.7, 4.5, -0.7, 3.7),
        ],
        0.07,
        0.34,
    )
    k.shell(
        "Pod light", [(-15.1, 1.9, -2.7, -1.9), (-12.4, 4.2, -4.1, -1.4), (-6.7, 4.4, -4.4, -1.4)], 0.07, 0.3
    )
    k.box("Charred", (0, -9.6, -1.05), (8.0, 6.6, 0.9), 0.03)
    for side in (-1, 1):
        plating(k, rng, side, 4.66, (-12.2, -6.8), (0.95, 2.4), 26, greys)
        plating(k, rng, side, 4.62, (-12.0, -6.8), (0.95, 2.4), 9, darks, 0.13)
        plating(k, rng, side, 4.34, (-12.2, -6.8), (-3.5, -2.3), 24, greys + darks)
        k.box("Copper", (side * 4.74, -9.4, 1.0), (0.16, 5.2, 0.12), 0.02)
        for i in range(9):
            y = -12.7 + 0.62 * i
            k.box("Pip", (side * (3.75 + 0.1 * rng.random()), y, 4.05 - 0.03 * i), (0.1, 0.13, 0.1))
    # Neck, long keel girder and engine shroud.
    k.box("Ash dark", (0, -6.2, 0), (7.6, 1.2, 6.2), 0.05)
    k.box("Mono steel", (0, 0.8, -2.95), (10.3, 14.6, 1.7), 0.08)
    for side in (-1, 1):
        plating(k, rng, side, 5.18, (-6.4, 8.0), (-3.7, -2.2), 62, greys + darks, 0.13)
        k.box("Hull light", (side * 5.2, 0.8, -2.02), (0.34, 14.4, 0.16), 0.03)
        for z in (-1.35, -0.55):
            k.drum("Pod steel", (side * 5.0, 0.8, z), 0.17, 14.0, "y", 0.02, 12)
    for i in range(3):
        y = -3.85 + 4.55 * i

        def section(at, grow=0.0):
            half = ((5.35, -0.9), (5.35, 1.55), (3.9, 4.75))
            right = [(u + grow, at, v + (grow if v > 0 else 0)) for u, v in half]
            return right + [(-u, at, v) for u, _, v in reversed(right)]

        k.loft("Drum bright", [section(y - 1.95), section(y + 1.95)], 0.12)
        for d in (-1.95, 1.95):
            k.loft("Rust brown", [section(y + d - 0.17, 0.14), section(y + d + 0.17, 0.14)], 0.04)
        for side in (-1, 1):
            # A recessed trapezoid and two lifting lugs on the leaning upper face.
            def lean(t, out=0.0):
                return side * (5.35 - 1.45 * t + 0.91 * out), 1.55 + 3.2 * t + 0.41 * out

            for name, low, high, half, out in (
                ("Ash", 0.12, 0.86, 1.4, 0.05),
                ("Hull light", 0.2, 0.76, 1.15, 0.12),
            ):
                rows = []
                for t, wide in ((low, half), (high, half * 0.66)):
                    (u, v), (m, n) = lean(t, -0.1), lean(t, out)
                    rows.append([(u, y - wide, v), (u, y + wide, v), (m, y + wide, n), (m, y - wide, n)])
                k.loft(name, rows, 0.03)
            for d in (-0.62, 0.62):
                (u, v), (m, n) = lean(0.27, 0.2), lean(0.62, 0.2)
                k.beam("Hull white", (u, y + d * 1.1, v), (m, y + d * 0.72, n), 0.4, 0.2, 0.04)
            k.box("Ochre", (side * 5.5, y, 1.35), (0.5, 3.35, 0.95), 0.05)
            k.box("Ochre", (side * 5.5, y, 0.0), (0.44, 1.35, 1.9), 0.05)
            k.box("Ochre", (side * 5.5, y, -1.3), (0.5, 2.4, 0.75), 0.05)
            for d in (-1.25, 1.25):
                k.box("Ash dark", (side * 5.35, y + d, 0.05), (0.24, 0.8, 1.1), 0.04)
                k.drum("Rust brown", (side * 5.78, y + d, 1.35), 0.15, 0.12, "x", 0.02, 10)
    k.box("Charred", (0, 9.3, -0.3), (10.6, 1.7, 7.0), 0.08)
    k.shell("Pod light", [(10.0, 4.7, -3.6, 4.0), (13.4, 4.2, -3.2, 3.2), (15.0, 3.7, -2.8, 2.6)], 0.08, 0.3)
    for side in (-1, 1):
        plating(k, rng, side, 4.5, (10.3, 13.6), (-1.5, 1.8), 34, greys + darks, 0.22)
        for z in (-1.7, 1.6):
            k.drum("Ash", (side * 2.05, 15.3, z), 1.75, 1.0, "y", 0.05, 28)
            k.drum("Tube", (side * 2.05, 15.9, z), 1.66, 0.8, "y", 0.02, 28)
    # Below the keel: fin, docked tug, hooked fender and the long boom.
    k.loft(
        "Pod light",
        [[(x, -5.2, -3.6), (x, -2.2, -3.6), (x, -3.7, -7.0), (x, -4.2, -7.0)] for x in (3.2, 3.6)],
        0.03,
    )
    k.box("Ash dark", (2.6, 3.0, -5.2), (3.0, 1.9, 3.9), 0.08)
    k.box("Pod light", (2.8, 5.1, -6.3), (3.4, 3.5, 2.5), 0.1)
    k.box("Hull light", (4.4, 5.2, -6.2), (0.7, 1.9, 1.5), 0.07)
    plating(k, rng, 1, 4.53, (3.5, 6.7), (-7.4, -5.2), 16, greys + darks, 0.1)
    path = [(3.0, -4.7, -7.4), (3.1, -2.8, -6.2), (3.1, 0.0, -5.6), (3.0, 3.2, -5.4)]
    for a, b, w in zip(path, path[1:], (0.28, 0.42, 0.55)):
        k.beam("Mono dark", a, b, w, w, 0.05)
    k.beam("Mono light", (3.4, 6.3, -4.5), (3.7, 11.6, -6.2), 0.34, 0.3, 0.04)
    k.beam("Trim bone", (3.7, 11.2, -6.05), (4.0, 17.2, -8.1), 0.17, 0.17, 0.02)
    return k


def slung_barge():
    """Launch slung below a frigate's bow, with a stepped ram and a lit gallery."""
    k = Kit(True)
    k.group = "Slung launch"
    k.shell(
        "Pod light",
        [(-9.0, 1.3, -6.2, -5.2), (-7.2, 2.9, -6.9, -4.7), (-0.5, 3.2, -6.9, -4.5), (1.2, 2.2, -6.3, -4.8)],
        0.07,
        0.36,
    )
    for i in range(4):
        k.shell(
            "Drum bright" if i % 2 else "Ash dark",
            [
                (-12.6 + i, 0.55 + 0.17 * i, -5.9 - 0.06 * i, -5.35 + 0.06 * i),
                (-11.7 + i, 0.72 + 0.17 * i, -5.95 - 0.06 * i, -5.3 + 0.06 * i),
            ],
            0.04,
        )
    for side in (-1, 1):
        k.beam("Hull light", (side * 1.7, -6.0, -4.9), (side * 1.5, -7.0, -3.2), 0.4, 0.5, 0.05)
        k.beam("Hull light", (side * 1.7, -1.6, -4.9), (side * 1.5, -2.4, -3.2), 0.4, 0.5, 0.05)
        for i in range(8):
            k.box("Charred", (side * 3.17, -6.3 + 0.75 * i, -5.45), (0.16, 0.34, 0.26), 0.02)
    return k


def satellite_bus():
    """Three-armed body: a hatched slab leads from the axis to the root of each wing."""
    k = Kit(True)
    k.group = "Bus shell"
    for a in (45, 165, 285):
        yaw = radians(a)
        along = Vector((cos(yaw), sin(yaw), 0))

        def slab(finish, near, far, z, h, thick, edge=0.03):
            c = along * (near + far) / 2
            k.box(finish, (c.x, c.y, z), (far - near, 2 * thick, h), edge, yaw)

        slab("Pod light", 0, 3.9, 0, 4.4, 0.5, 0.06)
        for z in (-2.05, 2.05):
            slab("Hull light", 0.2, 3.9, z, 0.36, 0.6)
        for low in (0.6, 3.58):
            slab("Hull light", low, low + 0.32, 0, 4.4, 0.6)
        slab("Ash dark", 1.0, 3.5, 0, 3.4, 0.54)
        slab("Pod light", 1.3, 3.2, 0, 2.75, 0.6)
        slab("Ash dark", 1.55, 2.0, 0.15, 1.9, 0.66)
        slab("Ash dark", 1.55, 2.9, -0.6, 0.42, 0.66)
        slab("Hull light", 2.35, 2.85, 0.65, 0.8, 0.66)
        k.drum("Hull light", tuple(along * 3.95), 0.3, 4.5, "z", 0.04, 12)
        slab("Ash dark", 3.8, 5.6, 0, 0.5, 0.22)
        slab("Pod light", 4.3, 4.9, 0, 0.9, 0.3)
        ridge = Vector((cos(yaw + tau / 6), sin(yaw + tau / 6), 0)) * 0.98
        k.beam("Trim bone", (ridge.x, ridge.y, -2.3), (ridge.x, ridge.y, 2.3), 0.3, 0.3, 0.04)
    return k


def lamps():
    """Continuous light tubes for the straight sides of the training gate."""
    k = Kit(True)
    k.group = "Gate tubes"
    for i in range(8):
        a = tau * i / 8
        for lane, y in ((22.4, -4.1), (20.4, -3.3)):
            u, v = Vector((cos(a), 0, sin(a))), Vector((-sin(a), 0, cos(a)))
            if i % 2 == 0 and lane < 22:
                continue
            reach = 6.4
            p, q = (u * lane + v * s * reach + Vector((0, y, 0)) for s in (-1, 1))
            k.beam("Lens", p, q, 0.95, 0.8, 0.2)
    return k


# Cards


def freighter(scene, view, roll, box, grey=(1, 0.96, 0.97), bright=1.6):
    root, meshes = model("tern")
    repaint(
        meshes, {"Lagoon": ((1, 1, 1), 0.1, 1.5), "Brass": ((1, 0.85, 0.7), 0.6, 0.9), "*": (grey, 0.4, 1.0)}
    )
    dim(meshes, ("Signal", "Drive"), 0.5)
    parts = fit_out(scene, root, hauler())
    hull_plates([p for p in parts if "Ochre" not in p.name and "Rust" not in p.name], 1.0, 0.45)
    repaint(
        parts,
        {
            "Ochre": ((0.95, 1.4, 2.4), 1.0, 1.15),
            "Trim bone": (grey, 0.6, 1.5),
            "Rust brown": ((1, 0.9, 0.8), 0.8, 1.2),
            "*": (grey, 0.8, bright),
        },
    )
    slim(meshes + parts, 0.74, 1, 0.72)
    frame(scene, root, meshes + parts, turn(scene, view, roll), box)
    return root


def hub(scene):
    sky = Sky(scene, 17)
    sky.cloud((0.22, 0.62, 0.36, 0.42), "0a1038", 0.8, 3)
    sky.cloud((0.90, 0.40, 0.40, 0.50), "5a3a5c", 0.75, 6, (0.3, 0.7))
    sky.cloud((0.52, 0.06, 0.46, 0.25, 24), "2a1c5c", 0.6, 3.6)
    sky.cloud((0.68, 0.70, 0.36, 0.34), "7c5048", 0.85, 7, (0.36, 0.68))
    sky.cloud((0.80, 0.90, 0.30, 0.22), "a8440e", 0.85, 10, (0.38, 0.66))
    sky.cloud((0.56, 0.76, 0.15, 0.20), "9088b0", 0.75, 9, (0.38, 0.64))
    sky.cloud((0.40, 0.72, 0.07, 0.08), "40409a", 0.8, 13)
    sky.cloud((0.68, 0.94, 0.12, 0.14), "ff8a18", 1.0, 10, (0.36, 0.62))
    sky.cloud((0.68, 0.945, 0.045, 0.055), "ffe884", 1.3, 14, (0.32, 0.56), ragged=0.5)
    sky.veil((0.84, 0.80, 0.34, 0.24, -30), "160605", 0.95, 11, (0.47, 0.6))
    sky.veil((0.62, 0.84, 0.18, 0.22, 60), "1c0806", 0.9, 13, (0.49, 0.62))
    sky.stars(24, 0.06, 0.36, 1.5, mask=sky.pool(0.12, 0.45, 0.62, 1.1, soft=0.4, ragged=0.2))
    sky.stars(15, 0.04, 0.35, 1.5)
    sky.finish("6a6070", 0.55)
    freighter(scene, (18, -4.5, 3.4), 9.5, (0.065, 0.24, 0.945, 0.66), (1, 0.93, 0.96), 2.6)
    sun(scene, "Key", (-0.5, -0.8, 0.9), 4.2, (1, 0.94, 0.93))
    sun(scene, "Core glow", (0.4, 0.5, 0.8), 2.2, (1, 0.6, 0.35))


def blockade(scene, key="ibis"):
    scene.camera.location.y = -34
    scene.camera.data.lens = 40
    sky = Sky(scene, 334, "020205")
    sky.cloud((0.10, 0.42, 0.24, 0.30), "10163c", 0.8, 5)
    sky.cloud((0.24, 0.10, 0.36, 0.34), "343c90", 0.9, 7, (0.34, 0.68))
    sky.threads((0.22, 0.12, 0.42, 0.32), "6fb4dc", 0.55, 2.6, 120)
    sky.threads((0.22, 0.10, 0.40, 0.26), "6a86d0", 0.4, 2.6, 24)
    sky.threads((0.30, 0.10, 0.30, 0.20), "e8dcc0", 0.6, 3.7, 140)
    sky.cloud((0.24, 0.155, 0.07, 0.04), "f0e0b8", 1.0, 10, ragged=0.5)
    sky.cloud((0.61, 0.07, 0.12, 0.15), "7c3a2a", 0.7, 12, (0.42, 0.66))
    sky.cloud((0.41, 0.15, 0.06, 0.12), "a04c30", 0.7, 11, (0.42, 0.66))
    sky.stars(13, 0.05, 0.4, 1.6, "f0d8c8")
    sky.finish("3c6468", 0.55)
    root, meshes = model(key)
    teal = (0.36, 0.95, 1.0)
    if key == "ibis":
        # The old card shows a blunt, deep bow, so fill out the wedge ahead of midships.
        for mesh in meshes:
            for v in mesh.data.vertices:
                t = min(max((-2 - v.co.y) / 12, 0), 1)
                nose = min(max((-10 - v.co.y) / 4.2, 0), 1) ** 2
                v.co.x *= (1 + 1.15 * t * (2 - t)) * (1 - 0.34 * nose)
                v.co.z += t * (0.75 + 0.22 * (v.co.z + 1.5))
                v.co.z += nose * (1.5 if v.co.z < -0.6 else 0.35)
        barge = fit_out(scene, root, slung_barge())
        for part in barge:
            part.location.z = 0.9
        meshes += barge
    repaint(meshes, {"*": (teal, 0.25, 1.25)})
    if key == "ibis":
        stripe(meshes, linear("3c0c0c"), ((-9, -11.8, -1.45), (9, 9, -0.75)))
        stripe(meshes, linear("5a1210"), ((-9, 1.0, 0), (9, 2.4, 9)))
        stripe(meshes, linear("5a1210"), ((-9, 5.0, 0), (9, 6.0, 9)))
    dim(meshes, ("Signal", "Drive"), 0.3)
    frame(scene, root, meshes, turn(scene, (13, -13, -0.5), -15), (0.18, 0.24, 0.955, 0.905))
    sun(scene, "Key", (-0.45, -0.75, 0.9), 5.6, (0.92, 1, 1))
    sun(scene, "Rim", (0.7, 0.4, 0.5), 2, (0.6, 0.95, 1))


def stripe(meshes, tint, box):
    """Paint a band given as two corners in model coordinates."""
    for mat in {slot.material for mesh in meshes for slot in mesh.material_slots}:
        tree = mat.node_tree
        for shader in [n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"]:
            socket = shader.inputs["Base Color"]
            if not socket.is_linked:
                continue
            where = tree.nodes.new("ShaderNodeSeparateXYZ")
            tree.links.new(tree.nodes.new("ShaderNodeTexCoord").outputs["Object"], where.inputs[0])
            inside = None
            for axis, low, high in zip(where.outputs, *box):
                for code, edge in (("GREATER_THAN", low), ("LESS_THAN", high)):
                    test = tree.nodes.new("ShaderNodeMath")
                    test.operation = code
                    tree.links.new(axis, test.inputs[0])
                    test.inputs[1].default_value = edge
                    if inside:
                        both = tree.nodes.new("ShaderNodeMath")
                        both.operation = "MULTIPLY"
                        tree.links.new(inside, both.inputs[0])
                        tree.links.new(test.outputs[0], both.inputs[1])
                        test = both
                    inside = test.outputs[0]
            paint = tree.nodes.new("ShaderNodeMixRGB")
            tree.links.new(inside, paint.inputs[0])
            tree.links.new(socket.links[0].from_socket, paint.inputs[1])
            paint.inputs[2].default_value = (*tint, 1)
            tree.links.new(paint.outputs[0], socket)


def span(scene):
    scene.camera.location.y = -30
    scene.camera.data.lens = 33
    sky = Sky(scene, 89)
    sky.cloud((0.55, 0.52, 0.48, 0.72), "553a72", 0.85, 5, (0.25, 0.68))
    sky.cloud((0.05, 0.22, 0.36, 0.46), "7c4a68", 0.85, 5, (0.27, 0.68))
    sky.cloud((0.30, 0.78, 0.17, 0.26), "4a2a50", 0.6, 5)
    sky.cloud((0.58, 0.82, 0.12, 0.36, 8), "9484a8", 0.55, 5, (0.26, 0.66))
    sky.cloud((0.80, 0.60, 0.14, 0.30, 20), "6c5088", 0.7, 5)
    sky.veil((0.38, 0.12, 0.28, 0.24), "10244c", 1.2, 6, (0.32, 0.62))
    sky.veil((0.58, 0.60, 0.20, 0.17), "162850", 1.2, 7, (0.32, 0.62))
    sky.veil((0.42, 0.97, 0.14, 0.15), "0c2246", 1.2, 7, (0.32, 0.62))
    sky.finish("50445c", 0.45)
    freighter(scene, (14, -11, 1.8), 19, (0.05, 0.10, 0.93, 0.71), (1, 0.93, 0.88), 1.9)
    sun(scene, "Key", (-0.2, -0.7, 0.9), 2.4, (1, 0.94, 0.9))
    sun(scene, "Haze", (0.6, 0.5, 0.6), 1.2, (0.7, 0.6, 1))


def hulk(scene, key, view, roll, x, y, w, depth, grade):
    root, meshes = model(key)
    repaint(meshes, {"*": grade})
    dim(meshes, ("Signal", "Drive"), 0.0)
    frame(scene, root, meshes, turn(scene, view, roll), (x - w / 2, y, x + w / 2, y), depth)


def hospital(scene):
    scene.camera.location.y = -46
    scene.camera.data.lens = 50
    sky = Sky(scene, 269, "000000")
    sky.stars(9, 0.034, 0.36, 2.4, "e8ecff")
    sky.finish("34302c", 0.5)
    wreck = ((1.0, 0.89, 0.74), 0.5, 0.62)
    root, meshes = model("haven")
    repaint(meshes, {"Vermilion": ((0.8, 0.5, 0.4), 0.6, 0.4), "*": wreck})
    dim(meshes, ("Signal", "Drive"), 0.12)
    frame(scene, root, meshes, turn(scene, (13, -14, 6), 84), (0.145, 0.30, 0.49, 0.99))
    rust = ((1.0, 0.8, 0.52), 0.45, 0.6)
    ash = ((0.95, 0.95, 1.0), 0.25, 0.7)
    rng = Random(46)
    trail = (
        ("space_junk", 0.20, 0.60, 0.21, -9, ash),
        ("space_junk", 0.44, 0.43, 0.20, -9, rust),
        ("space_junk", 0.19, 0.79, 0.14, 9, rust),
        ("space_junk", 0.31, 0.43, 0.17, -9, rust),
        ("space_junk", 0.38, 0.93, 0.09, -4, ash),
        ("space_junk", 0.45, 0.60, 0.09, 2, rust),
        ("asteroid_grey", 0.53, 0.69, 0.095, 4, rust),
        ("space_junk", 0.55, 0.52, 0.11, 6, ash),
        ("asteroid_brown", 0.70, 0.51, 0.10, 8, rust),
        ("asteroid_grey", 0.60, 0.375, 0.065, 4, ash),
        ("asteroid_brown", 0.665, 0.37, 0.05, 10, rust),
        ("space_junk", 0.585, 0.27, 0.06, 6, rust),
        ("asteroid_grey", 0.64, 0.235, 0.04, 6, ash),
        ("space_junk", 0.785, 0.275, 0.05, 10, ash),
        ("space_junk", 0.80, 0.135, 0.13, 8, rust),
        ("asteroid_brown", 0.695, 0.12, 0.055, 12, ash),
        ("asteroid_grey", 0.59, 0.025, 0.05, 9, ash),
        ("asteroid_brown", 0.82, 0.02, 0.05, 12, rust),
        ("asteroid_brown", 0.53, 0.35, 0.05, 9, rust),
        ("asteroid_grey", 0.66, 0.615, 0.025, 12, ash),
    )
    for key, x, y, w, depth, grade in trail:
        view = tuple(rng.uniform(-1, 1) for _ in range(3))
        hulk(scene, key, view, rng.uniform(-180, 180), x, y, w, depth, grade)
    # A ring frame has come loose, and one marine-blue beacon still works.
    k = Kit(True)
    k.group = "Loose frame"
    for i in range(16):
        a = tau * i / 16
        k.beam("Rail tan", (3 * cos(a), 0, 3 * sin(a)), (4 * cos(a), 0, 4 * sin(a)), 0.42, 0.4, 0.05)
    old = set(scene.objects)
    stage.realize(scene, k)
    parts = list(set(scene.objects) - old)
    root = stage.item("Loose frame", None, scene.collection)
    for part in parts:
        part.parent = root
    frame(scene, root, parts, turn(scene, (0.2, -1, 0.25), 0), (0.783, 0.51, 0.867, 0.51), 6)
    spot, width = celestial.plane(scene, 0.744, 0.288, 4)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=width * 0.004, location=spot)
    beacon = bpy.data.materials.new("Beacon")
    g = celestial.Shader(beacon)
    g.wire(g.node("OutputMaterial").inputs[0], g.glow((*linear("2434a0"), 1), 1.0))
    bpy.context.object.data.materials.append(beacon)
    sun(scene, "Key", (0.75, -0.55, 0.5), 4.2, (1, 0.8, 0.52), 1)
    sun(scene, "Cold edge", (-0.7, -0.2, 0.6), 0.9, (0.75, 0.85, 1), 1)


# Centre and width of each gate, nearest first. The apparent size sets its distance.
GATES = (
    (0.592, 0.645, 0.405),
    (0.423, 0.46, 0.23),
    (0.360, 0.385, 0.142),
    (0.318, 0.338, 0.115),
    (0.283, 0.300, 0.098),
    (0.256, 0.262, 0.084),
    (0.243, 0.220, 0.072),
    (0.255, 0.178, 0.062),
    (0.282, 0.143, 0.054),
    (0.314, 0.114, 0.048),
    (0.350, 0.093, 0.043),
    (0.388, 0.080, 0.039),
    (0.426, 0.073, 0.036),
    (0.463, 0.072, 0.033),
    (0.499, 0.077, 0.030),
    (0.534, 0.086, 0.028),
    (0.567, 0.099, 0.026),
    (0.597, 0.116, 0.024),
    (0.624, 0.137, 0.022),
    (0.647, 0.162, 0.021),
    (0.666, 0.190, 0.019),
    (0.680, 0.221, 0.018),
    (0.690, 0.254, 0.017),
)


def letzer(scene):
    sky = Sky(scene, 99)
    sky.cloud((0.42, 0.62, 0.36, 0.75), "504872", 0.7, 5, (0.22, 0.7))
    sky.cloud((0.33, 0.86, 0.12, 0.36), "6a5a90", 0.6, 5)
    sky.cloud((0.56, 0.36, 0.16, 0.28), "6e6496", 0.6, 5)
    sky.cloud((0.10, 0.80, 0.24, 0.50), "6c2406", 0.9, 5, (0.25, 0.65))
    sky.cloud((0.20, 0.36, 0.17, 0.42, 14), "cc6812", 1.15, 6, (0.25, 0.65))
    sky.cloud((0.30, 0.16, 0.30, 0.24), "a85418", 1.0, 6)
    sky.cloud((0.16, 0.06, 0.20, 0.17), "e08c18", 0.9, 6, (0.25, 0.6))
    sky.cloud((0.46, 0.17, 0.10, 0.14), "b07858", 0.6, 6)
    sky.veil((0.03, 0.36, 0.13, 0.17), "060206", 1.0, 5, (0.15, 0.4))
    sky.veil((0.56, 0.68, 0.17, 0.22), "141428", 0.75, 4, (0.2, 0.5))
    sky.stars(17, 0.04, 0.42, 1.5, mask=sky.pool(1.0, 0.5, 0.30, 1.4, soft=0.3, ragged=0.2))
    sky.finish("6a5038", 0.5)
    scene.camera.data.clip_end = 4000
    root, meshes = model("accelerator_ring")
    # Leave the hoop open like the old gates: remove the emitters that stand inside it.
    for mesh in meshes:
        edit = bmesh.new()
        edit.from_mesh(mesh.data)
        inner = [
            v
            for v in edit.verts
            if max(v.co.x * cos(tau * i / 8) + v.co.z * sin(tau * i / 8) for i in range(8)) < 18.6
        ]
        bmesh.ops.delete(edit, geom=inner, context="VERTS")
        edit.to_mesh(mesh.data)
        edit.free()
    repaint(meshes, {"*": ((1.0, 0.82, 0.56), 0.4, 0.42)})
    for mesh in [m for m in meshes if m.name.startswith(("near.Signal", "near.Drive"))]:
        meshes.remove(mesh)
        bpy.data.objects.remove(mesh)
    parts = fit_out(scene, root, lamps())
    tube = bpy.data.materials.new("Gate tube")
    g = celestial.Shader(tube)
    g.wire(g.node("OutputMaterial").inputs[0], g.glow((*linear("ffe08a"), 1), 1.25))
    for part in parts:
        part.data.materials.clear()
        part.data.materials.append(tube)
    hoop = meshes + parts
    eye = -scene.camera.location.y
    for i, (x, y, w) in enumerate(GATES):
        depth = eye * GATES[0][2] / w - eye
        if i:
            root = stage.item(f"Gate {i}", None, scene.collection)
            for mesh in hoop:
                if i > 5 and mesh in parts:
                    continue
                twin = bpy.data.objects.new(mesh.name, mesh.data)
                scene.collection.objects.link(twin)
                twin.parent = root
                twin.matrix_local = mesh.matrix_local
        centre, wide = celestial.plane(scene, x, y, depth)
        # The course banks: far gates turn edge-on along the bend, then open again.
        bend = min(i, 7) / 7
        root.rotation_mode = "QUATERNION"
        root.rotation_quaternion = turn(scene, (-3 - 10 * bend, -20, -4 - 6 * bend), 4 + 9 * i)
        root.location = centre
        root.scale = (w * wide / 50.4 * (1 + 0.03 * max(i - 4, 0)),) * 3
    sun(scene, "Key", (-0.6, -0.8, -0.1), 3.0, (1, 0.78, 0.5))
    sun(scene, "Haze", (0.5, -0.4, 0.8), 1.2, (0.85, 0.8, 1))


def security(scene):
    sky = Sky(scene, 6, "020206")
    sky.cloud((0.42, 0.45, 0.52, 0.70), "363a68", 0.9, 7, (0.34, 0.66))
    sky.cloud((0.50, 0.88, 0.32, 0.22), "5c5a88", 0.8, 8, (0.38, 0.64))
    sky.cloud((0.63, 0.88, 0.06, 0.12), "8480a8", 0.9, 9)
    sky.cloud((0.78, 0.85, 0.09, 0.24), "3c4478", 0.7, 6)
    sky.cloud((0.44, 0.62, 0.22, 0.20), "744c52", 0.7, 7, (0.34, 0.64))
    sky.cloud((0.20, 0.30, 0.16, 0.24), "50343c", 0.8, 7)
    sky.cloud((0.42, 0.12, 0.26, 0.20), "343c78", 0.6, 6)
    sky.veil((0.40, 0.55, 0.55, 0.60), "04040c", 1.0, 11, (0.5, 0.63))
    sky.stars(12, 0.05, 0.4, 1.8)
    sky.finish("8088c0", 0.7)
    root, meshes = model("comms_satellite")
    repaint(meshes, {"Glass": ((0.62, 0.8, 1.3), 1.0, 2.2), "*": ((0.86, 0.9, 1.25), 0.7, 1.2)})
    dim(meshes, ("Signal", "Drive"), 0.5)
    # The card shows an open, three-armed body and flat wings, so swap the drum for one.
    for mesh in meshes:
        edit = bmesh.new()
        edit.from_mesh(mesh.data)
        core = [v for v in edit.verts if v.co.xy.length < 4.6]
        bmesh.ops.delete(edit, geom=core, context="VERTS")
        for v in edit.verts:
            arm = max((Vector((cos(radians(a)), sin(radians(a)))) for a in (45, 165, 285)), key=v.co.xy.dot)
            on = arm * v.co.xy.dot(arm)
            v.co.xy = on + (v.co.xy - on) * 0.25
        edit.to_mesh(mesh.data)
        edit.free()
    parts = fit_out(scene, root, satellite_bus())
    hull_plates(parts, 0.7, 0.25)
    repaint(parts, {"*": ((0.82, 0.84, 1.2), 0.7, 0.95)})
    slim(meshes + parts, 1, 1, 1.12)
    # Pose solved from the corner positions of the three solar wings on the card.
    size = -scene.camera.location.y / 39.5
    scene.camera.data.lens = 1.737 * scene.camera.data.sensor_width
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = (0.8598, -0.3114, -0.1346, -0.3817)
    root.location = (-1.26 * size, 0, -1.25 * size)
    root.scale = (size,) * 3
    sun(scene, "Key", (0.15, -0.6, 1.0), 5.0, (0.86, 0.9, 1))
    sun(scene, "Rim", (0.7, 0.2, 0.5), 2, (0.8, 0.85, 1))


SCENES = {
    "hub": hub,
    "blockade": blockade,
    "span": span,
    "hospital": hospital,
    "letzer": letzer,
    "security": security,
}


def render(key, destination, samples=96, device="OPTIX", percent=100):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Start a fresh background Blender process")
    output = Path(destination).resolve()
    if output.suffix != ".png" or output.exists():
        raise FileExistsError("Choose an unused name for a PNG")
    if not 1 <= int(samples) <= 512:
        raise ValueError("Invalid samples")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, WIDTH, int(samples), device)
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = int(percent)
    scene.render.use_stamp = False
    # Palettes are given as display colours, so keep the display transform neutral.
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    camera = scene.camera
    camera.location = (0, -74, 0)
    camera.data.lens = 67
    camera.data.shift_y = 0
    camera.data.clip_end = 1024
    SCENES[key](scene)
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    render(*sys.argv[sys.argv.index("--") + 1 :])
