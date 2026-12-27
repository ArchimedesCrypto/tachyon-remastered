"""Sculpt camera-space plates for close portrait work in Blender 3.3.1.

Authors work on an 896 unit square, seven units to one pixel of a 128 pixel comm
window. X runs right, Y runs down and height runs toward the camera. Each Sheet
owns a dense height grid with matching colour, roughness and metal maps, so wear
follows the sculpted edges. Placement cancels the lens perspective: a point drawn at
(x, y) stays there in the picture whatever its height.
"""

from math import cos, pi, sin, tau

import numpy as np

SIZE = 896
CELLS = 1024
PAD = 32  # Cells kept outside the picture so defocused edges stay covered
STEP = SIZE / CELLS
UNIT = 0.01
DISTANCE = 4200


def curve(points, closed=False, count=10):
    """Catmull-Rom samples through points of any dimension."""
    p = np.asarray(points, float)
    if closed:
        q = np.vstack((p[-1], p, p[:2]))
    else:
        q = np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    t = np.linspace(0, 1, count, endpoint=False)[:, None]
    rows = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        rows.append(
            0.5
            * (
                2 * b
                + (c - a) * t
                + (2 * a - 5 * b + 4 * c - d) * t**2
                + (3 * b - a - 3 * c + d) * t**3
            )
        )
    if not closed:
        rows.append(p[-1:])
    return np.vstack(rows)


def path_distance(x, y, points):
    best = np.full(x.shape, 1e12)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(
            ((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1
        )
        np.minimum(best, (x - ax - t * dx) ** 2 + (y - ay - t * dy) ** 2, out=best)
    return np.sqrt(best)


def inside(x, y, points):
    """Distance to a closed outline, positive within it."""
    p = [tuple(map(float, q[:2])) for q in points]
    ring = p + p[:1]
    odd = np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(ring, ring[1:]):
        if ay != by:
            odd ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return np.where(odd, 1, -1) * path_distance(x, y, ring)


def ramp(value, low, high):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def dome(t):
    """Quarter-round edge profile, zero at the edge and one after the bevel."""
    t = np.clip(t, 0, 1)
    return np.sqrt(1 - (1 - t) ** 2)


def ellipsoid(cx, cy, a, b, c, low=0, power=2.2, below=None):
    def height(x, y):
        half = np.where(y > cy, below or b, b)
        r = np.abs((x - cx) / a) ** power + np.abs((y - cy) / half) ** power
        return low + c * np.maximum(1 - r, 0) ** (1 / power)

    return height


def plane(height, across=0, down=0, cx=448, cy=448):
    return lambda x, y: height + across * (x - cx) + down * (y - cy)


def bump(x, y, cx, cy, sx, sy, turn=0):
    c, s = cos(turn), sin(turn)
    u, v = (x - cx) * c + (y - cy) * s, (y - cy) * c - (x - cx) * s
    return np.exp(-0.5 * ((u / sx) ** 2 + (v / sy) ** 2))


_noise = {}


def noise(seed, scale, octaves=4, stretch=1.0):
    """Padded full-canvas fractal value noise in the range zero to one."""
    key = seed, scale, octaves, stretch
    if key not in _noise:
        rng = np.random.default_rng(seed)
        total = np.zeros((CELLS + 1, CELLS + 1))
        weight = 0
        for octave in range(octaves):
            size = scale / 2**octave
            if size < 1.5 * STEP:
                break
            u = np.arange(CELLS + 1) * STEP / (size * stretch)
            v = np.arange(CELLS + 1) * STEP / size
            iu, iv = u.astype(int), v.astype(int)
            fu, fv = u - iu, v - iv
            fu, fv = fu * fu * (3 - 2 * fu), (fv * fv * (3 - 2 * fv))[:, None]
            g = rng.random((iv[-1] + 2, iu[-1] + 2))
            top = g[iv][:, iu] * (1 - fu) + g[iv][:, iu + 1] * fu
            low = g[iv + 1][:, iu] * (1 - fu) + g[iv + 1][:, iu + 1] * fu
            total += (top * (1 - fv) + low * fv) * 0.55**octave
            weight += 0.55**octave
        total = np.clip((total / weight - 0.5) * 1.7 + 0.5, 0, 1)
        _noise[key] = np.pad(total, PAD, "reflect")
    return _noise[key]


def blur(a, radius):
    n = max(1, int(radius / STEP))
    for _ in range(2):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (n + 1, n)
            c = np.cumsum(np.pad(a, pad, "edge"), axis)
            hi = c[2 * n + 1 :] if axis == 0 else c[:, 2 * n + 1 :]
            lo = c[: -2 * n - 1] if axis == 0 else c[:, : -2 * n - 1]
            a = (hi - lo) / (2 * n + 1)
    return a


class Sheet:
    """One plate. Edit h, then paint, then build it into a Rig."""

    def __init__(self, outline, base, bevel=6, drop=None, smooth=False, holes=()):
        p = np.asarray(outline, float)
        if smooth:
            p = curve(p, True)
        lo = np.floor(p.min(0) / STEP).astype(int) - 4
        hi = np.ceil(p.max(0) / STEP).astype(int) + 5
        self.i0, self.j0 = np.clip(lo, -PAD, CELLS)
        self.i1, self.j1 = np.clip(hi, 1, CELLS + PAD + 1)
        self.x, self.y = np.meshgrid(
            np.arange(self.i0, self.i1) * STEP, np.arange(self.j0, self.j1) * STEP
        )
        self.edge = inside(self.x, self.y, p)
        for hole in holes:
            self.edge = np.minimum(self.edge, -inside(self.x, self.y, hole))
        self.h = np.broadcast_to(base(self.x, self.y), self.x.shape).astype(float)
        if bevel:
            self.h -= (bevel if drop is None else drop) * (1 - dome(self.edge / bevel))
        self.color = np.zeros(self.x.shape + (3,))
        self.metal = np.zeros(self.x.shape)
        self.rough = np.full(self.x.shape, 0.5)
        self.glow = np.zeros(self.x.shape)

    def shape(self, points, smooth=False):
        return inside(self.x, self.y, curve(points, True) if smooth else points)

    def oval(self, x, y, a, b=None):
        b = b or a
        r = np.hypot((self.x - x) / a, (self.y - y) / b)
        return (1 - r) * min(a, b)

    def path(self, points, smooth=False):
        return path_distance(self.x, self.y, curve(points) if smooth else points)

    def noise(self, *args):
        rows, cols = slice(self.j0 + PAD, self.j1 + PAD), slice(self.i0 + PAD, self.i1 + PAD)
        return noise(*args)[rows, cols]

    def lift(self, points, height, bevel=4, smooth=False):
        """Raise or sink a panel. A finished mask can replace its outline."""
        d = points if isinstance(points, np.ndarray) else self.shape(points, smooth)
        self.h += height * dome(d / bevel)
        return d

    def groove(self, points, width=2.5, depth=3, smooth=False):
        d = self.path(points, smooth)
        self.h -= depth * (1 - ramp(d, width * 0.4, width))
        return d

    def bolt(self, x, y, r=5, height=2.5):
        d = self.oval(x, y, r)
        self.h += height * dome(d / (r * 0.5)) - 1.5 * ramp(d, -2.5, -0.5) * (d < 0)
        self.h -= height * 0.7 * ramp(1.2 - np.abs(self.x - x + self.y - y) / 1.4, 0, 1) * (d > 0)

    def coat(self, color, metal=0.0, rough=0.5, mask=None, glow=0.0):
        """Coat a distance or 0..1 mask with one finish."""
        if mask is None:
            mask = np.ones(self.x.shape)
        m = np.clip(mask, 0, 1)
        self.color += (np.asarray(color, float) - self.color) * m[..., None]
        for name, value in (("metal", metal), ("rough", rough), ("glow", glow)):
            a = getattr(self, name)
            a += (value - a) * m

    def inlay(self, points, color, metal=0.0, rough=0.5, glow=0.0, smooth=False, fray=0):
        d = points if isinstance(points, np.ndarray) else self.shape(points, smooth)
        if fray:
            d = d - fray * ramp(self.noise(77, 22, 5), 0.42, 0.85)
        self.coat(color, metal, rough, d / 1.4 + 0.5, glow)
        return d

    def age(self, seed, bare=(0.42, 0.41, 0.4), wear=0.5, grime=0.6, scratches=26):
        """Chip exposed edges, darken recesses, stain and scratch the finish."""
        broad, fine = self.noise(seed, 130, 6), self.noise(seed + 1, 24, 5)
        self.color *= (0.72 + 0.5 * broad)[..., None]
        self.rough = np.clip(self.rough + 0.22 * (fine - 0.5) + 0.1 * (broad - 0.5), 0.05, 1)
        relief = self.h - blur(self.h, 5)
        hollow = ramp(-relief, 0.3, 3.2)
        self.color *= (1 - grime * hollow)[..., None]
        self.rough += 0.2 * grime * hollow * (1 - self.rough)
        rim = np.maximum(ramp(relief, 0.3, 1.8), 0.8 * ramp(-self.edge, -3.5, -0.5))
        limit = 1.42 - 0.2 * wear
        chips = ramp(rim * 0.6 + fine * 0.9 + broad * 0.35, limit, limit + 0.06)
        rng = np.random.default_rng(seed)
        for _ in range(scratches):
            j, i = (rng.random(2) * self.x.shape).astype(int)
            turn, length = rng.normal(0.8, 0.5), rng.uniform(8, 46)
            n = int(length / STEP) + 3
            box = slice(max(j - n, 0), j + n), slice(max(i - n, 0), i + n)
            x, y = self.x[box], self.y[box]
            cx, cy = self.x[j, i], self.y[j, i]
            dx, dy = cos(turn) * length / 2, sin(turn) * length / 2
            d = path_distance(x, y, [(cx - dx, cy - dy), (cx + dx, cy + dy)])
            chips[box] = np.maximum(chips[box], 0.34 * wear * ramp(-d, -1.0, -0.2))
        self.h -= 0.5 * chips
        keep = 1 - np.clip(self.glow, 0, 1)
        self.coat(np.asarray(bare) * 0.95, 0.9, 0.36, chips * keep * (self.metal < 2), 0)
        self.h += 0.35 * (fine - 0.5)

    def at(self, x, y):
        j = int(np.clip(round(y / STEP) - self.j0, 2, self.x.shape[0] - 3))
        i = int(np.clip(round(x / STEP) - self.i0, 2, self.x.shape[1] - 3))
        return j, i

    def normal(self, x, y):
        j, i = self.at(x, y)
        gx = (self.h[j, i + 2] - self.h[j, i - 2]) / (4 * STEP)
        gy = (self.h[j + 2, i] - self.h[j - 2, i]) / (4 * STEP)
        n = np.array((-gx, -gy, 1))
        return n / np.linalg.norm(n), np.array((x, y, self.h[j, i]))


def place(points):
    """Canvas units to world space with the perspective divided out."""
    p = np.asarray(points, float).reshape(-1, 3)
    s = UNIT * (DISTANCE - p[:, 2]) / DISTANCE
    return np.stack(((p[:, 0] - 448) * s, -p[:, 2] * UNIT, (448 - p[:, 1]) * s), 1)


class Rig:
    """Camera, reflections, lamps and a poseable head for one portrait."""

    def __init__(self, scene, exposure=0.0, ambient=(0.05, 0.06, 0.08)):
        import bpy

        self.bpy, self.scene = bpy, scene
        self.head = bpy.data.objects.new("Head", None)
        scene.collection.objects.link(self.head)
        self.jaw = bpy.data.objects.new("Jaw", None)
        self.jaw.parent = self.head
        scene.collection.objects.link(self.jaw)
        data = bpy.data.cameras.new("Comm camera")
        data.sensor_width = 36
        data.lens = 36 * DISTANCE / SIZE
        data.clip_end = 200
        self.camera = bpy.data.objects.new("Comm camera", data)
        self.camera.location = (0, -DISTANCE * UNIT, 0)
        self.camera.rotation_euler = (pi / 2, 0, 0)
        scene.collection.objects.link(self.camera)
        scene.camera = self.camera
        data.dof.use_dof = True
        data.dof.focus_distance = (DISTANCE - 200) * UNIT
        data.dof.aperture_fstop = 0.5
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "High Contrast"
        scene.view_settings.exposure = exposure
        world = bpy.data.worlds.new("Cabin bounce")
        world.use_nodes = True
        tree = world.node_tree
        coord = tree.nodes.new("ShaderNodeTexCoord")
        wave = tree.nodes.new("ShaderNodeTexNoise")
        wave.inputs["Scale"].default_value = 2.6
        tone = tree.nodes.new("ShaderNodeValToRGB")
        tone.color_ramp.elements[0].position = 0.36
        tone.color_ramp.elements[1].position = 0.72
        tone.color_ramp.elements[0].color = (*[c * 0.25 for c in ambient], 1)
        tone.color_ramp.elements[1].color = (*[c * 2.4 for c in ambient], 1)
        tree.links.new(coord.outputs["Generated"], wave.inputs["Vector"])
        tree.links.new(wave.outputs["Fac"], tone.inputs["Fac"])
        tree.links.new(tone.outputs[0], tree.nodes["Background"].inputs[0])
        scene.world = world
        self.finishes = {}

    def image(self, name, rgb, color):
        h, w, _ = rgb.shape
        image = self.bpy.data.images.new(name, w, h, float_buffer=True)
        image.colorspace_settings.name = "Linear" if color else "Non-Color"
        data = np.ones((h, w, 4), np.float32)
        data[..., :3] = rgb[::-1]
        image.pixels.foreach_set(data.ravel())
        image.pack()
        return image

    def mesh(self, name, points, faces, material, uv=None, head=True, smooth=True):
        bpy = self.bpy
        mesh = bpy.data.meshes.new(name)
        faces = np.asarray(faces, np.int32)
        mesh.vertices.add(len(points))
        mesh.vertices.foreach_set("co", place(points).astype(np.float32).ravel())
        mesh.loops.add(faces.size)
        mesh.loops.foreach_set("vertex_index", faces.ravel())
        mesh.polygons.add(len(faces))
        mesh.polygons.foreach_set("loop_start", np.arange(len(faces)) * faces.shape[1])
        mesh.polygons.foreach_set("loop_total", np.full(len(faces), faces.shape[1]))
        mesh.polygons.foreach_set("use_smooth", np.full(len(faces), smooth))
        if uv is not None:
            layer = mesh.uv_layers.new(name="Canvas")
            layer.data.foreach_set("uv", uv[faces.ravel()].astype(np.float32).ravel())
        mesh.update(calc_edges=True)
        mesh.validate()
        mesh.use_auto_smooth = True
        mesh.auto_smooth_angle = 0.9
        mesh.materials.append(material)
        obj = bpy.data.objects.new(name, mesh)
        self.scene.collection.objects.link(obj)
        if head:
            obj.parent = self.jaw if head == "jaw" else self.head
        return obj

    def add(self, sheet, name, skirt=30, head=True, gloss=0.0, skin=0.0, glow=6.0, matte=False):
        """Mesh the visible cells and wrap their boundary back into the scene.

        head parents the plate to the head, or to the breather when it is "jaw".
        """
        bpy, s = self.bpy, sheet
        d, h = s.edge, s.h.copy()
        gy, gx = np.gradient(d, STEP)
        size = np.maximum(np.hypot(gx, gy), 1e-6)
        out = np.minimum(d, 0)
        x = s.x - out * gx / size
        y = s.y - out * gy / size
        far = d < -1.45 * STEP
        h[far] -= skirt
        used = d > -3 * STEP
        quads = np.ones((d.shape[0] - 1, d.shape[1] - 1), bool)
        near = np.zeros_like(quads)
        for corner in np.ndindex(2, 2):
            cell = tuple(slice(k, k - 1 or None) for k in corner)
            quads &= used[cell]
            near |= ~far[cell]
        quads &= near
        index = np.arange(d.size).reshape(d.shape)
        faces = np.stack(
            (index[1:, :-1], index[1:, 1:], index[:-1, 1:], index[:-1, :-1]), -1
        )[quads]
        keep = np.unique(faces)
        remap = np.zeros(d.size, np.int64)
        remap[keep] = np.arange(len(keep))
        points = np.stack((x, y, h), -1).reshape(-1, 3)[keep]
        rows, cols = d.shape
        j, i = np.divmod(keep, cols)
        uv = np.stack(((i + 0.5) / cols, 1 - (j + 0.5) / rows), 1)

        material = bpy.data.materials.new(name)
        material.use_nodes = True
        tree = material.node_tree
        shader = tree.nodes["Principled BSDF"]
        base = tree.nodes.new("ShaderNodeTexImage")
        base.image = self.image(name + " colour", np.clip(s.color, 0, 1), True)
        maps = tree.nodes.new("ShaderNodeTexImage")
        maps.image = self.image(
            name + " maps", np.stack((s.glow, np.clip(s.rough, 0.03, 1), np.clip(s.metal, 0, 1)), -1), False
        )
        split = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(maps.outputs[0], split.inputs[0])
        tree.links.new(base.outputs[0], shader.inputs["Base Color"])
        tree.links.new(split.outputs[1], shader.inputs["Roughness"])
        tree.links.new(split.outputs[2], shader.inputs["Metallic"])
        if s.glow.any():
            power = tree.nodes.new("ShaderNodeMath")
            power.operation = "MULTIPLY"
            power.inputs[1].default_value = glow
            power.name = "Glow"
            tree.links.new(split.outputs[0], power.inputs[0])
            tree.links.new(power.outputs[0], shader.inputs["Emission Strength"])
            tree.links.new(base.outputs[0], shader.inputs["Emission"])
        if gloss:
            shader.inputs["Clearcoat"].default_value = gloss
            shader.inputs["Clearcoat Roughness"].default_value = 0.045
        if skin:
            shader.inputs["Subsurface"].default_value = skin
            shader.inputs["Subsurface Radius"].default_value = (0.12, 0.04, 0.022)
            shader.inputs["Specular"].default_value = 0.38
            tree.links.new(base.outputs[0], shader.inputs["Subsurface Color"])
        if matte:
            shader.inputs["Specular"].default_value = 0
        return self.mesh(name, points, remap[faces], material, uv, head)

    def finish(self, color, metal=0.0, rough=0.5, gloss=0.0):
        """Plain finish with grain, for hoses, wire and hair."""
        key = (*color, metal, rough, gloss)
        if key not in self.finishes:
            material = self.bpy.data.materials.new("Finish")
            material.use_nodes = True
            tree = material.node_tree
            shader = tree.nodes["Principled BSDF"]
            grain = tree.nodes.new("ShaderNodeTexNoise")
            coord = tree.nodes.new("ShaderNodeTexCoord")
            grain.inputs["Scale"].default_value = 5
            grain.inputs["Detail"].default_value = 9
            grain.inputs["Roughness"].default_value = 0.68
            tone = tree.nodes.new("ShaderNodeValToRGB")
            tone.color_ramp.elements[0].position = 0.3
            tone.color_ramp.elements[1].position = 0.72
            tone.color_ramp.elements[0].color = (*[c * 0.45 for c in color], 1)
            tone.color_ramp.elements[1].color = (*[min(c * 1.4, 1) for c in color], 1)
            tree.links.new(coord.outputs["Object"], grain.inputs["Vector"])
            tree.links.new(grain.outputs["Fac"], tone.inputs["Fac"])
            tree.links.new(tone.outputs[0], shader.inputs["Base Color"])
            shader.inputs["Metallic"].default_value = metal
            shader.inputs["Roughness"].default_value = rough
            shader.inputs["Clearcoat"].default_value = gloss
            self.finishes[key] = material
        return self.finishes[key]

    def tube(self, points, radius, finish, ribs=0, depth=0.2, head=True, sides=36, flat=1.0):
        """Smooth swept hose, or a bellows hose when ribs gives its fold count."""
        rows = max(24, ribs * 14)
        p = curve(points, count=40)
        length = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        t = np.linspace(0, 1, rows + 1)
        p = np.stack([np.interp(t * length[-1], length, p[:, k]) for k in range(3)], 1)
        tangent = np.gradient(p, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1)[:, None]
        side = np.cross(tangent, (0.02, 0.03, 1))
        side /= np.linalg.norm(side, axis=1)[:, None]
        front = np.cross(side, tangent)
        r = np.broadcast_to(np.interp(t, np.linspace(0, 1, np.size(radius)), np.ravel(radius)), t.shape)
        if ribs:
            r = r * (1 - depth * (1 - np.abs(np.sin(pi * ribs * t)) ** 0.55))
        a = np.arange(sides) * tau / sides
        points = (
            p[:, None]
            + (r[:, None] * np.cos(a))[..., None] * side[:, None]
            + (r[:, None] * np.sin(a) * flat)[..., None] * front[:, None]
        ).reshape(-1, 3)
        i = np.arange(rows * sides).reshape(rows, sides)
        j = np.roll(i, -1, 1)
        faces = np.stack((i, j, j + sides, i + sides), -1).reshape(-1, 4)
        return self.mesh("Hose", points, faces, finish, head=head)

    def hair(self, strands, width, finish, head=True):
        """Tapered ribbons. Each strand is a sequence of canvas points."""
        points, faces = [], []
        for strand in strands:
            p = curve(strand, count=3)
            t = np.linspace(0, 1, len(p))
            along = np.gradient(p, axis=0)
            side = np.stack((-along[:, 1], along[:, 0], np.zeros(len(p))), 1)
            side /= np.maximum(np.linalg.norm(side, axis=1), 1e-6)[:, None]
            w = width * (1 - t**2 * 0.9)[:, None]
            start = len(points)
            points.extend(np.stack((p - side * w, p + side * w), 1).reshape(-1, 3))
            for k in range(len(p) - 1):
                a = start + 2 * k
                faces.append((a, a + 1, a + 3, a + 2))
        return self.mesh("Hair", np.array(points), faces, finish, head=head)

    def lamp(self, start, target, color, energy, size, reflection=False, gloss=True):
        from mathutils import Vector

        data = self.bpy.data.lights.new("Lamp", "AREA")
        data.energy, data.color = energy, color
        data.shape = "ELLIPSE"
        data.size, data.size_y = (size if isinstance(size, tuple) else (size, size))
        data.size *= UNIT
        data.size_y *= UNIT
        obj = self.bpy.data.objects.new("Lamp", data)
        a, b = (Vector((p[0] - 448, -p[2], 448 - p[1])) * UNIT for p in (start, target))
        obj.location = a
        obj.rotation_euler = (b - a).to_track_quat("-Z", "Y").to_euler()
        obj.visible_diffuse = not reflection
        obj.visible_glossy = gloss
        self.scene.collection.objects.link(obj)
        return obj

    def glint(self, sheet, x, y, color, energy, size, away=900):
        """Place a reflection-only card so its highlight lands on (x, y)."""
        n, p = sheet.normal(x, y)
        ray = 2 * n[2] * n - (0, 0, 1)
        return self.lamp(p + ray * away, p, color, energy, size, True)

    def pose(self, dx, dy, yaw, nod, roll=0.0, jaw=(0, 0), body=(0, 0)):
        """Shift the head in canvas units and turn it about the neck, in radians.

        The jaw offset moves breather parts within the head. The body offset moves
        the whole picture, as a small camera shake does.
        """
        from mathutils import Euler, Matrix, Vector

        neck = Vector((0, 0, (448 - 700) * UNIT))
        turn = Euler((nod, roll, yaw)).to_matrix().to_4x4()
        shift = Vector((dx * UNIT, 0, -dy * UNIT))
        self.head.matrix_world = (
            Matrix.Translation(neck + shift) @ turn @ Matrix.Translation(-neck)
        )
        self.jaw.location = (jaw[0] * UNIT, 0, -jaw[1] * UNIT)
        self.camera.data.shift_x = -body[0] / SIZE
        self.camera.data.shift_y = body[1] / SIZE
