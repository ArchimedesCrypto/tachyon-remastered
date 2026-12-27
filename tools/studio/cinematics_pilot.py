"""E15 production pilot. Thirteen Cycles keyframes for the intro, gate jump and departure.

python tools/studio/cinematics_pilot.py all            4K, 64 samples, into the study folder
python tools/studio/cinematics_pilot.py tcg_gate_2 --draft     quick proof under .local/

The host half needs Pillow. It starts one fresh Blender 3.3.1 process per frame and
strips every ancillary PNG chunk. The scene half runs inside Blender. Measurements and
timings behind the staging are in docs/cinematics-pilot.md.
"""

import argparse
from math import atan2, cos, pi, radians, sin, tau
from pathlib import Path
from random import Random
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
LOCAL = ROOT / ".local/cinematics-pilot"
PACK = ROOT / "assets/studies/cinematics_pilot/r01"
SAMPLES = 64

try:
    import bpy
except ImportError:  # Host Python imports only the shot list and the exporter.
    bpy, Kit = None, object
else:
    from mathutils import Euler, Matrix, Vector

    from tools.studio import briefing, debris, picture, stage
    from tools.studio.celestial import Shader, plane
    from tools.studio.parts import Kit


# --------------------------------------------------------------------------- gate clock
# Seconds from the open request. The rig is posed from this table, never by eye.
CHARGE = 6.0  # flare ignition and first vortex light
HINGE = (6.0, 9.5, 60.0)
BOOM = (9.75, 11.75, 15.0)
BLADE = ((9.75, 11.75, 15.0), (11.75, 13.75, 38.5))
IRIS = (6.0, 9.5, 0.1, 1.0)


def between(t, start, end):
    return min(1.0, max(0.0, (t - start) / (end - start)))


def gate_pose(t):
    """Hinge, boom and blade angles in degrees plus the vortex scale at one instant."""
    hinge = HINGE[2] * between(t, *HINGE[:2])
    boom = BOOM[2] * between(t, *BOOM[:2])
    first, last = BLADE
    blade = first[2] * between(t, *first[:2])
    blade += (last[2] - first[2]) * between(t, *last[:2])
    low, high = IRIS[2:]
    iris = 0.0 if t < CHARGE else low + (high - low) * between(t, *IRIS[:2])
    return hinge, boom, blade, iris


# --------------------------------------------------------------------------- materials
def metal(name, a, b, *, scale=0.5, metallic=0.55, rough=0.47, dirt=0.6, lit=None):
    """Riveted plate: two panel lattices, soot, streaks and optional lit portholes."""
    old = bpy.data.materials.get(name)
    if old:
        return old
    mat = bpy.data.materials.new(name)
    g = Shader(mat)
    uv = g.node("TexCoord").outputs["UV"]
    obj = g.node("TexCoord").outputs["Object"]

    def bricks(rate, gap, width, row):
        n = g.node("TexBrick")
        g.wire(n.inputs["Vector"], uv)
        n.offset, n.offset_frequency = 0.31, 3
        for key, value in (
            ("Color1", (0, 0, 0, 1)),
            ("Color2", (1, 1, 1, 1)),
            ("Mortar", (0, 0, 0, 1)),
            ("Scale", rate),
            ("Mortar Size", gap),
            ("Mortar Smooth", 0.1),
            ("Brick Width", width),
            ("Row Height", row),
        ):
            n.inputs[key].default_value = value
        return n

    large = bricks(scale, 0.0055, 2.3, 0.8)
    small = bricks(scale * 2.9, 0.012, 3.1, 0.9)
    tone = g.op(
        "ADD",
        g.op("MULTIPLY", large.outputs["Color"], 0.4),
        g.op("MULTIPLY", small.outputs["Color"], 0.2),
    )
    paint = g.blend("MIX", (*a, 1), (*b, 1), g.op("ADD", tone, 0.2))
    broad = g.noise(obj, scale * 0.9, 8, 0.67, 0.6)
    fine = g.noise(g.vector("MULTIPLY", uv, (6, 1.1, 1)), scale * 4, 7, 0.72, 0.2)
    soot = g.ramp(
        g.op("ADD", g.op("MULTIPLY", broad, 0.6), g.op("MULTIPLY", fine, 0.4)),
        [(0.33, (0.13, 0.12, 0.115)), (0.5, (0.66, 0.65, 0.635)), (0.68, (1.12, 1.11, 1.09))],
    )
    paint = g.blend("MULTIPLY", paint, soot, dirt)
    seams = g.op("MAXIMUM", large.outputs["Fac"], g.op("MULTIPLY", small.outputs["Fac"], 0.3))
    paint = g.blend("MIX", paint, (0.006, 0.006, 0.007, 1), g.op("MULTIPLY", seams, 0.6))
    bump = g.node("Bump")
    bump.invert = True
    g.wire(bump.inputs["Strength"], 0.5)
    g.wire(bump.inputs["Distance"], 0.05 / scale)
    g.wire(bump.inputs["Height"], g.op("ADD", seams, g.op("MULTIPLY", fine, 0.18 * dirt)))
    skin = g.node("BsdfPrincipled")
    g.wire(skin.inputs["Base Color"], paint)
    skin.inputs["Metallic"].default_value = metallic
    g.wire(skin.inputs["Roughness"], g.op("ADD", rough - 0.16, g.op("MULTIPLY", fine, 0.34)))
    g.wire(skin.inputs["Normal"], bump.outputs[0])
    if lit:
        color, power, rate, share = lit
        cells = bricks(rate, 0.24, 0.8, 0.8)
        g.wire(skin.inputs["Emission"], (*color, 1))
        on = g.ramp(cells.outputs["Color"], [(1 - share, (0, 0, 0)), (1.02 - share, (1, 1, 1))])
        on = g.op("MULTIPLY", on, g.op("SUBTRACT", 1, cells.outputs["Fac"], True))
        # Whole decks go dark so the pattern never reads as a printed grid.
        deck = g.ramp(g.noise(g.vector("MULTIPLY", uv, (0.16, 1.1, 1)), rate, 3, 0.5), [(0.53, (0, 0, 0)), (0.56, (1, 1, 1))])
        g.wire(skin.inputs["Emission Strength"], g.op("MULTIPLY", g.op("MULTIPLY", on, deck), power))
    g.wire(g.node("OutputMaterial").inputs[0], skin.outputs[0])
    return mat


def lamp(name, color, power):
    old = bpy.data.materials.get(name)
    if old:
        return old
    mat = bpy.data.materials.new(name)
    g = Shader(mat)
    g.wire(g.node("OutputMaterial").inputs[0], g.glow((*color, 1), power))
    return mat


def satin(name, color):
    """Unpanelled interior paint with faint handling marks."""
    mat = bpy.data.materials.new(name)
    g = Shader(mat)
    marks = g.noise(g.node("TexCoord").outputs["Object"], 0.55, 8, 0.62, 0.4)
    skin = g.node("BsdfPrincipled")
    g.wire(skin.inputs["Base Color"], g.ramp(marks, [(0.3, tuple(v * 0.55 for v in color)), (0.7, tuple(v * 1.25 for v in color))]))
    g.wire(skin.inputs["Roughness"], g.op("ADD", 0.4, g.op("MULTIPLY", marks, 0.3)))
    g.wire(g.node("OutputMaterial").inputs[0], skin.outputs[0])
    return mat


def additive(g, color, power):
    """Light over the background, as the original blended sheets behave."""
    n = g.node("AddShader")
    g.wire(n.inputs[0], g.node("BsdfTransparent").outputs[0])
    g.wire(n.inputs[1], g.glow(color, power))
    g.wire(g.node("OutputMaterial").inputs[0], n.outputs[0])


FINISH = {
    # Hypergate: umber steel, dull copper ribs, pale blades
    "Umber": lambda: metal("Umber", (0.115, 0.098, 0.082), (0.25, 0.22, 0.19), scale=0.2),
    "Casting": lambda: metal("Casting", (0.17, 0.155, 0.135), (0.33, 0.3, 0.265), scale=0.42),
    "Blade": lambda: metal("Blade", (0.27, 0.262, 0.262), (0.42, 0.405, 0.4), scale=0.26, dirt=0.75),
    "Copper": lambda: metal("Copper", (0.24, 0.12, 0.085), (0.38, 0.2, 0.145), scale=0.9, metallic=0.85),
    "Void": lambda: metal("Void", (0.012, 0.012, 0.014), (0.03, 0.03, 0.034), scale=0.8, rough=0.6),
    "Emitter": lambda: lamp("Emitter", (0.2, 0.16, 1), 7),
    "Hot": lambda: lamp("Hot", (0.75, 0.78, 1), 16),
    "Sodium": lambda: lamp("Sodium", (1, 0.4, 0.07), 5),
    # Sol architecture
    "Pale": lambda: metal("Pale", (0.3, 0.3, 0.29), (0.5, 0.49, 0.47), scale=0.33, dirt=0.85),
    "Slate": lambda: metal("Slate", (0.1, 0.105, 0.115), (0.2, 0.205, 0.22), scale=0.45),
    "Wall": lambda: metal(
        "Wall", (0.17, 0.16, 0.14), (0.34, 0.32, 0.275), scale=0.3, dirt=0.8, lit=((1, 0.9, 0.72), 3.5, 1.7, 0.45)
    ),
    "Tower wall": lambda: metal(
        "Tower wall", (0.12, 0.122, 0.125), (0.25, 0.25, 0.245), scale=0.24, dirt=0.8, lit=((1, 0.86, 0.62), 2.6, 2.3, 0.24)
    ),
    "Solar": lambda: metal("Solar", (0.012, 0.022, 0.1), (0.03, 0.055, 0.21), scale=1.6, rough=0.3, dirt=0.3),
    "Green glass": lambda: lamp("Green glass", (0.6, 1, 0.84), 0.45),
    "White strip": lambda: lamp("White strip", (0.86, 0.95, 1), 9),
    # Frontier battle station
    "Rust": lambda: metal("Rust", (0.14, 0.078, 0.048), (0.27, 0.16, 0.1), scale=0.3, metallic=0.3, rough=0.62),
    "Iron": lambda: metal("Iron", (0.075, 0.08, 0.09), (0.19, 0.19, 0.2), scale=0.4),
    "Hatch": lambda: metal(
        "Hatch", (0.2, 0.075, 0.03), (0.34, 0.13, 0.05), scale=0.8, metallic=0.2, lit=((1, 0.5, 0.2), 3, 1.6, 0.35)
    ),
    # Star Patrol
    "Patrol white": lambda: metal("Patrol white", (0.5, 0.51, 0.55), (0.72, 0.73, 0.76), scale=0.9, dirt=0.7),
    "Patrol blue": lambda: metal("Patrol blue", (0.03, 0.075, 0.27), (0.075, 0.16, 0.46), scale=1.3, metallic=0.4),
    "Bronze": lambda: metal("Bronze", (0.24, 0.14, 0.07), (0.4, 0.25, 0.14), scale=1.8, metallic=0.9),
    # Interiors
    "Bulkhead": lambda: satin("Bulkhead", (0.012, 0.0125, 0.014)),
    "Trim": lambda: satin("Trim", (0.05, 0.047, 0.048)),
    "Deck": lambda: metal("Deck", (0.065, 0.07, 0.078), (0.125, 0.13, 0.14), scale=0.32, rough=0.42),
    "Hazard": lambda: metal("Hazard", (0.42, 0.27, 0.02), (0.55, 0.36, 0.04), scale=0.9, metallic=0.1),
    "Bay blue": lambda: metal("Bay blue", (0.018, 0.04, 0.085), (0.04, 0.08, 0.15), scale=0.5),
}


# --------------------------------------------------------------------------- geometry
class Slip(Kit):
    """Kit with raised, irregular armour on every flat side of a lofted hull."""

    def __init__(self, seed):
        super().__init__(True)
        self.rng = Random(seed)

    def armour(self, finish, a, b, c, d, pitch, lift, spare=None):
        a, b, c, d = map(Vector, (a, b, c, d))
        normal = (b - a).cross(d - a)
        if normal.length < 1e-7:
            normal = (c - b).cross(d - b)
        normal.normalize()
        rng = self.rng

        def at(u, v):
            return a.lerp(b, u).lerp(d.lerp(c, u), v)

        def split(u0, v0, u1, v1, depth):
            w = (at(u1, v0) - at(u0, v0)).length + (at(u1, v1) - at(u0, v1)).length
            h = (at(u0, v1) - at(u0, v0)).length + (at(u1, v1) - at(u1, v0)).length
            if depth < 9 and max(w, h) / 2 > pitch * rng.uniform(0.7, 2.1):
                m = rng.uniform(0.35, 0.65)
                if w > h:
                    m = u0 + (u1 - u0) * m
                    split(u0, v0, m, v1, depth + 1)
                    split(m, v0, u1, v1, depth + 1)
                else:
                    m = v0 + (v1 - v0) * m
                    split(u0, v0, u1, m, depth + 1)
                    split(u0, m, u1, v1, depth + 1)
                return
            if min(w, h) < pitch * 0.12 or rng.random() < 0.1:
                return
            gap = pitch * 0.018
            gu, gv = min(0.2, gap / max(w / 2, 1e-6)), min(0.2, gap / max(h / 2, 1e-6))
            du, dv = (u1 - u0) * gu, (v1 - v0) * gv
            high = normal * lift * rng.choice((0.12, 0.12, 0.2, 0.2, 0.3, 0.45, 1.1))
            base = [at(u, v) for u, v in ((u0 + du, v0 + dv), (u1 - du, v0 + dv), (u1 - du, v1 - dv), (u0 + du, v1 - dv))]
            mid = sum(base, Vector()) / 4
            top = [mid + (p - mid) * 0.975 + high for p in base]
            paint = spare if spare and rng.random() < 0.1 else finish
            self.loft(paint, [[tuple(p - normal * lift * 0.2) for p in base], [tuple(p) for p in top]])
            if rng.random() < 0.16:  # service louvre
                for i in range(4):
                    s = (i + 0.5) / 5
                    p, q = top[0].lerp(top[3], s + 0.08), top[1].lerp(top[2], s + 0.08)
                    self.beam("Void", tuple(p.lerp(q, 0.2)), tuple(p.lerp(q, 0.8)), lift * 0.5, lift * 0.5)

        split(0, 0, 1, 1, 0)

    def clad(self, finish, rings, pitch, lift, spare=None, sides=None, caps=True):
        self.loft(finish, rings)
        n = len(rings[0])
        for r, s in zip(rings, rings[1:]):
            middle = sum((Vector(p) for p in (*r, *s)), Vector()) / (2 * n)
            for i in range(n):
                j = (i + 1) % n
                quad = [r[i], r[j], s[j], s[i]]
                self.outward(quad, middle)
                self.armour((sides or {}).get(i, finish), *quad, pitch, lift, spare)
        if caps and n == 4:
            for ring, other in ((rings[0], rings[1]), (rings[-1], rings[-2])):
                quad = list(ring)
                self.outward(quad, sum((Vector(p) for p in other), Vector()) / 4)
                self.armour(finish, *quad, pitch, lift, spare)

    @staticmethod
    def outward(quad, middle):
        a, b, c, d = map(Vector, quad)
        if (c - a).cross(d - b).dot((a + b + c + d) / 4 - middle) < 0:
            quad.reverse()

    def girder(self, finish, a, b, size, bays=8, thick=0.13):
        """Open four-chord lattice between two points."""
        a, b = Vector(a), Vector(b)
        axis = (b - a).normalized()
        u = axis.cross(Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((0, 1, 0))).normalized() * size / 2
        v = axis.cross(u).normalized() * size / 2
        w = size * thick
        corners = [u + v, u - v, -u - v, v - u]
        for c in corners:
            self.beam(finish, tuple(a + c), tuple(b + c), w, w)
        for i in range(bays):
            p, q = a.lerp(b, i / bays), a.lerp(b, (i + 1) / bays)
            for j in range(4):
                c, d = corners[j], corners[(j + 1) % 4]
                self.beam(finish, tuple(p + (c if i % 2 else d)), tuple(q + (d if i % 2 else c)), w * 0.6, w * 0.6)
                self.beam(finish, tuple(p + c), tuple(p + d), w * 0.7, w * 0.7)


def realize(kit, parent=None):
    """Meshes with box-projected UVs in source units and a small machined edge."""
    made = []
    for (section, finish, bevel), body in kit.bodies.items():
        mesh = bpy.data.meshes.new(f"{section} | {finish}")
        mesh.from_pydata(body.points, [], body.faces)
        mesh.validate()
        mesh.update()
        layer = mesh.uv_layers.new(name="UVMap").data
        for face in mesh.polygons:
            n = [abs(v) for v in face.normal]
            i = n.index(max(n))
            u, v = ((1, 2), (0, 2), (0, 1))[i]
            for corner in face.loop_indices:
                p = mesh.vertices[mesh.loops[corner].vertex_index].co
                layer[corner].uv = (p[u], p[v])
        mesh.materials.append(FINISH[finish]())
        obj = stage.item(mesh.name, mesh, bpy.context.scene.collection)
        obj.parent = parent
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        obj.select_set(False)
        if bevel:
            mod = obj.modifiers.new("Edge", "BEVEL")
            mod.width, mod.segments, mod.limit_method = bevel, 2, "ANGLE"
        made.append(obj)
    return made


def rig(name="Rig"):
    return stage.item(name, None, bpy.context.scene.collection)


def sheet(name, quads, material, parent=None, uv=True):
    mesh = bpy.data.meshes.new(name)
    points = [p for q in quads for p in q]
    mesh.from_pydata(points, [], [tuple(range(4 * i, 4 * i + 4)) for i in range(len(quads))])
    if uv:
        layer = mesh.uv_layers.new(name="UVMap").data
        for i in range(len(quads)):
            for j, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                layer[4 * i + j].uv = c
    mesh.materials.append(material)
    obj = stage.item(name, mesh, bpy.context.scene.collection)
    obj.parent = parent
    for ray in ("visible_shadow", "visible_diffuse", "visible_glossy"):
        setattr(obj, ray, False)
    return obj


# --------------------------------------------------------------------------- hypergate
def pylon_base():
    """One of three free-floating pylons, inner face at radius 25 and rear at 41."""
    k = Slip(4101)
    k.group = "Gate spine"
    # Long bow whose blunt ends reach 17 units either side of the hinge.
    rows = [(-17, 25.6, 26.5, 1.2), (-15.5, 25.5, 28.1, 2.6), (-7, 25.4, 31.4, 5.4), (0, 25.4, 32, 5.9)]
    rows += [(-z, a, b, h) for z, a, b, h in rows[-2::-1]]
    k.clad(
        "Umber",
        [
            [(-a, -h * 0.55, z), (-a - 0.5, -h, z), (-b, -h, z), (-b - 0.4, 0, z), (-b, h, z), (-a - 0.5, h, z), (-a, h * 0.55, z)]
            for z, a, b, h in rows
        ],
        2.1,
        0.2,
        "Casting",
    )
    k.group = "Gate block"
    k.clad(
        "Casting",
        [
            [(-x, -y, -z), (-x, y, -z), (-x, y, z), (-x, -y, z)]
            for x, y, z in ((30, 5.7, 6.6), (34, 5.2, 7.3), (38.2, 4.4, 7.4), (41, 2.2, 3.7))
        ],
        1.5,
        0.24,
        "Umber",
    )
    for s in (-1, 1):
        # Swept shoulder from the rear block out to each end of the bow.
        k.clad(
            "Umber",
            [
                [(-38, -3.4, s * 6.8), (-38, 3.4, s * 6.8), (-31, 4.6, s * 6.2), (-31, -4.6, s * 6.2)],
                [(-32, -2.4, s * 11), (-32, 2.4, s * 11), (-28, 3.3, s * 11), (-28, -3.3, s * 11)],
                [(-27.2, -0.8, s * 16), (-27.2, 0.8, s * 16), (-26, 1, s * 16), (-26, -1, s * 16)],
            ],
            1.4,
            0.16,
            "Casting",
        )
        k.beam("Sodium", (-33.5, s * 5.0, -5.2), (-28, s * 4.9, -11.5), 0.28, 0.2)
        k.beam("Copper", (-37, s * 3.8, 5), (-28.5, s * 3.6, 12.3), 0.5, 0.4)
        k.box("Void", (-29.8, s * 5.9, 0), (6.6, 1.2, 7.4), 0.2)
        for i in range(7):
            k.box("Casting", (-32.4 + i * 0.9, s * 6.55, 0), (0.24, 0.25, 6.4), 0.03)
        k.box("Sodium", (-29.8, s * 6.45, 3.95), (5.6, 0.12, 0.16))
        k.beam("Umber", (-26.6, s * 1.4, 14), (-25.6, s * 4.4, 19.6), 0.1, 0.1)
    for z in (-4.5, -1.5, 1.5, 4.5):
        k.box("Hot", (-25.32, 0, z), (0.18, 2.5, 0.5))
        k.box("Void", (-25.4, 0, z), (0.2, 3.3, 1.0), 0.06)
    for i in range(5):
        k.box("Sodium", (-40.9, 0, -2.4 + i * 1.2), (0.3, 1.8, 0.24))
    return k


def hinge_house():
    """Bow-tie housing in hinge coordinates. Local X points at the gate axis."""
    k = Slip(4102)
    k.group = "Hinge"

    def ring(x, low, high, w):
        return [(x, low, 0), (x, low + 1.1, -w), (x, high, -w * 0.86), (x, high, w * 0.86), (x, low + 1.1, w)]

    k.clad(
        "Casting",
        [ring(-5.4, -2.4, 0.4, 1.2), ring(-4.2, -3.4, 1.4, 3.5), ring(1.2, -4.7, 1.0, 4.0), ring(6.4, -5.4, 0.2, 3.9), ring(8.8, -5.0, -1.4, 1.6)],
        1.15,
        0.15,
        "Umber",
    )
    k.drum("Copper", (-3, 0.6, 0), 1.35, 7.4, "z", 0.1, 32)
    k.drum("Void", (-3, 0.6, 0), 0.7, 7.9, "z", 0.05, 24)
    for z in (-2.35, 2.35):
        k.beam("Copper", (-2, -3.7, z), (7.2, -4.9, z), 0.36, 0.4)
        k.box("Void", (3, -4.6, z * 0.72), (3.4, 0.7, 0.7), 0.06)
    return k


def boom():
    """Copper-jawed rack that carries each blade, still in hinge coordinates."""
    k = Slip(4103)
    k.group = "Boom"
    for z in (-0.62, 0.62):
        k.beam("Copper", (6, -3.6, z), (21.6, -0.6, z * 0.75), 0.42, 0.62)
    k.beam("Void", (6, -3.5, 0), (21.6, -0.5, 0), 0.9, 0.35)
    for i in range(24):
        u = i / 24
        k.box("Casting", (6.6 + 14.8 * u, -3.62 + 2.86 * u, 0), (0.26, 0.26, 1.2 - 0.3 * u), 0.03)
    return k


def blade():
    """Folded wing pair with a violet inner lens on each trailing face."""
    k = Slip(4104)
    k.group = "Blade"
    for s in (-1, 1):
        root, heel = (5.4, -2.4, s * 0.5), (21.4, -0.4, s * 0.25)
        tip, shoulder = (22.8, 3.2, s * 8.0), (24.4, 3.0, s * 5.3)
        lip = (22.0, 1.4, s * 1.5)
        thick = Vector((0.05, 0.34, 0))

        def wing(points, finish, lift):
            low = [tuple(Vector(p)) for p in points]
            high = [tuple(Vector(p) + thick) for p in points]
            k.loft(finish, [low, high], 0.05)
            for face in (low, high):
                quad = list(face)
                k.outward(quad, sum((Vector(p) for p in (low if face is high else high)), Vector()) / 4)
                k.armour(finish, *quad, 1.7, lift, "Casting")

        wing([root, heel, shoulder, tip], "Blade", 0.05)
        k.beam("Casting", root, tip, 0.42, 0.5, 0.06)
        k.beam("Casting", tip, shoulder, 0.5, 0.6, 0.06)
        k.beam("Umber", (17.6, 1.4, s * 5.3), (20.6, 2.6, s * 6.4), 1.15, 0.7, 0.08)
        # Triangular emitter with a hot centre facing the axis.
        a, b, c, d = map(Vector, (tip, shoulder, (23.4, 1.2, s * 1.0), lip))
        out = Vector((0.5, -0.1, 0))
        k.loft("Emitter", [[tuple(p + out * q) for p in (a, b, c, d)] for q in (0.1, 0.42)])
        mid = (a + b + c + d) / 4
        core = [mid + (p - mid) * 0.36 for p in (a, b, c, d)]
        k.loft("Hot", [[tuple(p + out * q) for p in core] for q in (0.4, 0.6)])
        k.beam("Casting", tuple(b), tuple(c), 0.3, 0.5, 0.05)
        k.beam("Casting", tuple(a), tuple(d), 0.3, 0.5, 0.05)
    k.box("Casting", (22.9, -0.2, 0), (2.6, 1.5, 1.7), 0.15)
    for z in (-0.42, 0, 0.42):
        k.box("Hot", (24.25, -0.2, z), (0.14, 0.9, 0.2))
    return k


HINGE_AT = (-29.2, -5.9, 0)
BOOM_PIVOT, BLADE_PIVOT = (8.2, 22.2, 0), (9.7, 28.5, 0)


def hypergate(t):
    """Three pylons and six telescoping claws. Local Y is the transit axis."""
    root = rig("Hypergate")
    angles = gate_pose(t)
    meshes, emitters = [], []

    def swing(pivot, degrees):
        pivot = Vector(pivot)
        return Matrix.Translation(pivot) @ Matrix.Rotation(-radians(degrees), 4, "Z") @ Matrix.Translation(-pivot)

    kits = [("base", pylon_base()), ("house", hinge_house()), ("boom", boom()), ("blade", blade())]
    sources = {name: realize(kit) for name, kit in kits}
    fold = Matrix.Translation(Vector(HINGE_AT)) @ swing((0, 0, 0), angles[0])
    local = {
        "house": fold,
        "boom": fold @ swing(BOOM_PIVOT, angles[1]),
        "blade": fold @ swing(BLADE_PIVOT, angles[2]),
    }
    for i in range(3):
        turn = Matrix.Rotation(i * tau / 3, 4, "Y")
        placed = [("base", turn)]
        for s in (1, -1):
            mirror = turn @ Matrix.Scale(s, 4, (0, 1, 0))
            placed += [(name, mirror @ m) for name, m in local.items()]
            for z in (-4.2, 0, 4.2):
                emitters.append(mirror @ local["blade"] @ Vector((24.3, 0.9 + abs(z) * 0.35, z)))
        for name, matrix in placed:
            for source in sources[name]:
                obj = source.copy()
                bpy.context.scene.collection.objects.link(obj)
                obj.parent = root
                obj.matrix_basis = matrix
                meshes.append(obj)
    for objects in sources.values():
        for obj in objects:
            bpy.data.objects.remove(obj)
    bpy.context.view_layer.update()
    return root, meshes, emitters, angles[3]


def vortex(parent, scale, power=1.0, haze=0.3, depth=18.8):
    """Cyan rim, violet interior weather and a shallow funnel, blended as light."""
    if scale <= 0:
        return
    radius = 26.6
    rows, spokes = 48, 192
    points, faces = [], []
    for j in range(rows + 1):
        r = j / rows
        for i in range(spokes):
            a = tau * i / spokes
            points.append((radius * r * cos(a), depth * (1 - r) ** 1.6 if r else depth, radius * r * sin(a)))
    for j in range(rows):
        for i in range(spokes):
            n = (i + 1) % spokes
            faces.append((j * spokes + i, j * spokes + n, (j + 1) * spokes + n, (j + 1) * spokes + i))
    mesh = bpy.data.meshes.new("Transit field")
    mesh.from_pydata(points, [], faces)
    mat = bpy.data.materials.new("Tachyon field")
    mesh.materials.append(mat)
    g = Shader(mat)
    p = g.node("TexCoord").outputs["Object"]
    axes = g.node("SeparateXYZ")
    g.wire(axes.inputs[0], p)
    flat = g.node("CombineXYZ")
    g.wire(flat.inputs[0], axes.outputs["X"])
    g.wire(flat.inputs[1], axes.outputs["Z"])
    size = g.node("VectorMath")
    size.operation = "LENGTH"
    g.wire(size.inputs[0], flat.outputs[0])
    r = g.op("DIVIDE", size.outputs["Value"], radius)
    # Swirl the sample point with radius so the weather winds toward the throat.
    twist = g.node("VectorRotate")
    twist.rotation_type = "Z_AXIS"
    g.wire(twist.inputs["Vector"], flat.outputs[0])
    g.wire(twist.inputs["Angle"], g.op("MULTIPLY", g.op("SUBTRACT", 1, r), 0.9))
    weather = g.noise(twist.outputs[0], 0.13, 7, 0.55, 0.6)
    curl = g.noise(twist.outputs[0], 0.2, 8, 0.52, 0.9)
    edge = g.op("ADD", r, g.op("MULTIPLY", g.op("SUBTRACT", weather, 0.5), 0.2))
    rim = g.ramp(
        edge,
        [
            (0.0, tuple(haze * v for v in (0.2, 0.15, 0.7))),
            (0.1, tuple(haze * v for v in (0.04, 0.025, 0.17))),
            (0.45, tuple(haze * v for v in (0.02, 0.01, 0.08))),
            (0.7, tuple(haze * v for v in (0.1, 0.035, 0.32))),
            (0.82, (0.008 + haze * 0.05, 0.03, 0.2)),
            (0.89, (0.07, 0.27, 0.85)),
            (0.92, (0.22, 0.68, 1.6)),
            (0.95, (0.03, 0.13, 0.48)),
            (1.0, (0, 0, 0)),
        ],
    )
    wisps = g.op("POWER", g.op("MULTIPLY", curl, 1.9), 3.4)
    fade = g.ramp(r, [(0.95, (1, 1, 1)), (1.0, (0, 0, 0))])
    color = g.blend("MULTIPLY", rim, fade)
    additive(g, color, g.op("MULTIPLY", g.op("ADD", 0.1, wisps), 1.3 * power))
    field = stage.item("Transit field", mesh, bpy.context.scene.collection)
    field.parent = parent
    field.scale = (scale,) * 3
    for ray in ("visible_shadow", "visible_diffuse"):
        setattr(field, ray, False)
    return field


def sprite(name, color, power, spikes=0.0, hardness=2.6):
    """Soft disc, optionally with the four-point cross of the ignition flare."""
    mat = bpy.data.materials.new(name)
    g = Shader(mat)
    uv = g.vector("SUBTRACT", g.node("TexCoord").outputs["UV"], (0.5, 0.5, 0))
    size = g.node("VectorMath")
    size.operation = "LENGTH"
    g.wire(size.inputs[0], uv)
    r = g.op("MULTIPLY", size.outputs["Value"], 2)
    falloff = g.op("POWER", g.op("SUBTRACT", 1, r, True), hardness)
    if spikes:
        axes = g.node("SeparateXYZ")
        g.wire(axes.inputs[0], uv)
        x, y = (g.node("Math") for _ in range(2))
        for n, side in ((x, "X"), (y, "Y")):
            n.operation = "ABSOLUTE"
            g.wire(n.inputs[0], axes.outputs[side])

        def ray(across, along, fine):
            thin = g.op("POWER", g.op("SUBTRACT", 1, g.op("MULTIPLY", across.outputs[0], fine), True), 3)
            return g.op("MULTIPLY", thin, g.op("POWER", g.op("SUBTRACT", 1, g.op("MULTIPLY", along.outputs[0], 2), True), 2.2))

        cross = g.op("ADD", ray(y, x, 34), g.op("MULTIPLY", ray(x, y, 80), 0.6))
        falloff = g.op("ADD", falloff, g.op("MULTIPLY", cross, spikes))
    additive(g, (*color, 1), g.op("MULTIPLY", falloff, power))
    return mat


def billboard(points, material, name="Glow"):
    """World-space sprites facing the camera, as (position, width, height)."""
    camera = bpy.context.scene.camera
    basis = camera.matrix_world.to_3x3()
    right, up = basis @ Vector((1, 0, 0)), basis @ Vector((0, 1, 0))
    quads = []
    for p, w, h in points:
        x, y = right * w / 2, up * h / 2
        quads.append([tuple(p - x - y), tuple(p + x - y), tuple(p + x + y), tuple(p - x + y)])
    return sheet(name, quads, material)


def charge(root, emitters, amount, count=26, seed=3):
    """Blue and violet motes drawn from all eighteen blade lenses to the center."""
    rng = Random(seed)
    size = root.matrix_world.to_scale().x
    center = root.matrix_world.translation
    blue, violet = [], []
    for j, e in enumerate(emitters):
        source = root.matrix_world @ e
        for _ in range(count):
            u = rng.random() ** 0.8
            spread = Vector([rng.gauss(0, 1) for _ in range(3)]) * size * 1.5 * (u * (1 - u) * 2 + 0.12)
            p = source.lerp(center, u) + spread
            w = size * rng.uniform(0.35, 1.25) * (0.5 + 0.8 * u) * amount
            (violet if j % 3 == 1 else blue).append((p, w, w))
    billboard(blue, sprite("Blue mote", (0.16, 0.38, 1), 3.4 * amount), "Blue motes")
    billboard(violet, sprite("Violet mote", (0.36, 0.13, 1), 3.4 * amount), "Violet motes")
    glow = [(root.matrix_world @ e, size * 5, size * 5) for e in emitters]
    billboard(glow, sprite("Lens halo", (0.24, 0.2, 1), 0.9 * amount), "Lens halos")


def flare(position, size, power, color=(0.42, 0.6, 1)):
    billboard([(position, size * 2, size)], sprite("Ignition", color, power, 0.45, 8), "Ignition flare")
    lamp_data = bpy.data.lights.new("Ignition light", "POINT")
    lamp_data.energy, lamp_data.color, lamp_data.shadow_soft_size = power * size * size * 0.5, color, size * 0.05
    node = stage.item("Ignition light", lamp_data, bpy.context.scene.collection)
    node.location = position


# --------------------------------------------------------------------------- star patrol
def patrol():
    """Escort hull with a broad open bow and four long engine booms. Bow at -Y."""
    k = Slip(884)
    k.group = "Patrol bow"
    ring = lambda y, w, low, high, x=0: [  # noqa: E731
        (x - w, y, low * 0.45), (x - w * 0.6, y, low), (x + w * 0.6, y, low),
        (x + w, y, low * 0.45), (x + w, y, high * 0.45), (x + w * 0.6, y, high), (x - w * 0.6, y, high), (x - w, y, high * 0.45),
    ]
    k.clad("Patrol white", [ring(-1.9, 1.1, -0.35, 0.3), ring(-1.2, 1.5, -0.8, 0.75), ring(0.4, 1.35, -0.75, 0.85), ring(1.7, 0.7, -0.5, 0.6)], 0.42, 0.045)
    k.box("Void", (0, -1.55, 0.35), (1.5, 0.9, 0.5), 0.1)
    for s in (-1, 1):
        k.clad(
            "Patrol white",
            [ring(-1.85, 0.62, -0.25, 0.25, s * 3.0), ring(-0.9, 1.0, -1.35, 1.35, s * 2.65), ring(0.5, 0.95, -1.7, 1.7, s * 2.6), ring(1.3, 0.8, -1.5, 1.5, s * 2.55)],
            0.45,
            0.05,
        )
        k.box("Void", (s * 2.75, 1.25, 0), (1.5, 1.4, 1.35), 0.1)
        k.beam("Slate", (s * 0.8, -0.2, 0), (s * 2.2, -0.2, 0), 1.1, 0.7, 0.06)
        for t in (-1, 1):
            z = t * 1.55
            k.clad(
                "Patrol blue",
                [
                    [(s * 2.6 + a * w, y, z * lift + b * h) for a, b in ((-1, -0.6), (0, -1), (1, -0.6), (1, 0.6), (0, 1), (-1, 0.6))]
                    for y, w, h, lift in ((0.3, 0.72, 0.36, 0.94), (2.3, 0.98, 0.42, 1.1), (3.9, 0.7, 0.36, 1.02), (4.8, 0.3, 0.2, 0.86))
                ],
                0.4,
                0.04,
            )
            k.lathe("Bronze", (s * 2.6, 0, z * 0.8), "y", [(2.9, 0.34), (3.6, 0.5), (4.5, 0.56), (4.62, 0.48), (3.9, 0.3)], 32)
            k.drum("Hot", (s * 2.6, 4.3, z * 0.8), 0.36, 0.1, "y")
    k.lathe("Bronze", (0, 0, 0.05), "y", [(1.4, 0.4), (2.3, 0.62), (2.45, 0.5), (1.7, 0.35)], 32)
    k.drum("Hot", (0, 2.1, 0.05), 0.42, 0.1, "y")
    k.drum("Patrol white", (-1.6, -1.9, 0.75), 0.24, 1.5, "y", 0.03)
    k.drum("Patrol white", (1.6, -1.9, 0.75), 0.24, 1.5, "y", 0.03)
    root = rig("Escort")
    nozzles = [Vector((s * 2.6, 4.6, t * 1.24)) for s in (-1, 1) for t in (-1, 1)] + [Vector((0, 2.4, 0.05))]
    return root, realize(k, root), nozzles


def jet(parent, at, length, radius, core, tail, power=20):
    """Streaked exhaust along the parent's +Y, transparent toward the edge and end."""
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=radius, radius2=radius * 0.16, depth=length, end_fill_type="NOTHING")
    cone = bpy.context.object
    cone.name = "Exhaust"
    cone.parent = parent
    cone.rotation_euler.x = radians(-90)
    cone.location = Vector(at) + Vector((0, length / 2, 0))
    bpy.ops.object.shade_smooth()
    for ray in ("visible_shadow", "visible_glossy"):
        setattr(cone, ray, False)
    mat = bpy.data.materials.new("Exhaust")
    cone.data.materials.append(mat)
    g = Shader(mat)
    made = g.node("TexCoord").outputs["Generated"]
    axes = g.node("SeparateXYZ")
    g.wire(axes.inputs[0], made)
    t = axes.outputs["Z"]
    streak = g.noise(g.vector("MULTIPLY", made, (13, 13, 0.7)), 1, 5, 0.7)
    geo = g.node("NewGeometry")
    facing = g.op("ABSOLUTE", g.vector("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"]), 0)
    fade = g.op("MULTIPLY", g.op("POWER", g.op("SUBTRACT", 1, t, True), 1.6), g.op("POWER", facing, 1.8))
    fade = g.op("MULTIPLY", fade, g.op("POWER", g.op("MULTIPLY", streak, 1.9), 4.5))
    color = g.ramp(t, [(0, core), (0.2, tuple((a + b) / 2 for a, b in zip(core, tail))), (0.6, tail)])
    additive(g, color, g.op("MULTIPLY", fade, power * 0.14))
    return cone


AMBER = ((1, 0.62, 0.2), (1, 0.2, 0.02))
GOLD = ((1, 0.78, 0.36), (1, 0.42, 0.07))
AZURE = ((0.72, 0.88, 1), (0.1, 0.27, 1))


def craft(scene, key, angle, roll, xy, width, depth=0, burn=0.0, tint=AMBER, radius=0.5, power=20):
    """A bundled near GLB framed by screen position, with exhaust on its own anchors."""
    root = briefing.place(scene, *briefing.model(key), angle, roll, xy, width, depth)
    for anchor in list(root.children):
        if burn and anchor.name.startswith("anchor.exhaust") and ".pod" not in anchor.name:
            jet(anchor, (0, -0.1, 0), burn, radius, *tint, power)
    return root


# --------------------------------------------------------------------------- stations
def octagon(radius, z, cut=0.414, squash=1.0):
    c = radius * cut
    return [
        (x * squash, y, z)
        for x, y in ((-c, -radius), (c, -radius), (radius, -c), (radius, c), (c, radius), (-c, radius), (-radius, c), (-radius, -c))
    ]


def starbase():
    """Sol starbase: octagonal core, four tapered towers on paired arms, solar vanes."""
    k = Slip(1701)
    k.group = "Core"
    profile = [(-19.9, 9), (-18.6, 12.8), (-13, 14.3), (2, 12.4), (4, 14.5), (6.6, 14.5), (8, 12.2), (20, 12.2), (22, 9.2), (29.4, 9.2)]
    k.clad("Pale", [octagon(r, z) for z, r in profile], 2.0, 0.24, "Slate")
    k.clad("Pale", [octagon(r, z) for z, r in ((29.4, 13.2), (31, 14.6), (37, 14.6), (39, 12.6))], 1.9, 0.28, "Slate")
    for z, r in ((-10, 14), (-7, 13.7), (11, 12.3), (14.5, 12.3), (17.5, 12.3), (34, 14.6)):
        for j in range(8):
            a = tau * (j + 0.5) / 8 + tau / 16
            face = r * 1.0
            u, v = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))
            for i in range(9):
                if k.rng.random() < 0.72:
                    p = u * (face + 0.22) + v * ((i - 4) * 0.95) + Vector((0, 0, z))
                    k.box("Sodium", tuple(p), (0.35, 0.55, 0.62), 0, a)
    # Bay mouth in the keel and the reactor crown
    k.ring("Hazard", (0, 0, -20.1), 8.6, 7.2, 1.0, "z", 0.1, 8)
    k.drum("Sodium", (0, 0, -18.8), 6.9, 0.4, "z", 0, 32)
    k.ring("Slate", (0, 0, 39.6), 10, 7, 1.8, "z", 0.1, 8)
    k.drum("Sodium", (0, 0, 39.2), 6.9, 0.7, "z", 0, 8)
    for h, r in ((41, 5.6), (43.2, 3.4), (45, 1.4)):
        k.lathe("Pale", (0, 0, h), "z", [(-1.2, r * 1.25), (1.1, r)], 24, 0.06, False)
    k.girder("Slate", (0, 0, 45), (0, 0, 56), 0.9, 12)
    for j in range(4):
        k.group = f"Tower {j}"
        a = j * tau / 4
        u, v = Vector((cos(a), sin(a), 0)), Vector((-sin(a), cos(a), 0))

        def at(r, t, z):
            return tuple(u * r + v * t + Vector((0, 0, z)))

        def section(z, near, far, w):
            return [at(near, -w, z), at(far, -w * 0.8, z), at(far, w * 0.8, z), at(near, w, z)]

        rows = [(-20, 45, 60, 5.4), (-16, 41, 68.5, 7.6), (-6, 40.6, 68, 7.8), (12, 41, 58, 6.6), (30, 41.4, 51, 5), (38, 42, 48.6, 4.4)]
        k.clad("Pale", [section(*r) for r in rows], 2.3, 0.28, "Slate", {0: "Tower wall", 2: "Tower wall"})
        for t in (-1, 1):
            # Recessed amber service trench up both broad faces.
            for i in range(26):
                z = -14 + i * 1.75
                w = 7.7 - max(0, z + 6) * 0.075
                near = 45.6 + max(0, -z) * 0.05
                if k.rng.random() < 0.85:
                    k.box("Sodium", at(near + 1.4, t * (w * 0.965 + 0.18), z), (1.5, 0.4, 0.75), 0, a)
                k.box("Slate", at(near + 3.4, t * (w * 0.94 + 0.1), z + 0.5), (0.5, 1, 1.3), 0.05, a)
        for z in (-14.6, 34):
            for t in (-3.1, 3.1):
                hub = at(13 if z < 0 else 14, t * 0.8, z + (0 if z < 0 else -0.5))
                k.girder("Pale", hub, at(42.5, t, z + (4 if z < 0 else -3)), 2.3, 9, 0.2)
            k.clad(
                "Pale",
                [
                    [at(r, -w, y - h), at(r, w, y - h), at(r, w, y + h), at(r, -w, y + h)]
                    for r, w, h, y in ((12.5, 2.6, 1.5, z), (27, 1.5, 0.9, z + (2 if z < 0 else -1.6)), (42, 3, 1.8, z + (4 if z < 0 else -3)))
                ],
                1.6,
                0.18,
                "Slate",
            )
        k.group = f"Vanes {j}"
        for z in (-9, 1, 11):
            root = 68.4 if z < 0 else 64 - (z - 1) * 0.55
            k.drum("Slate", at(root + 1.4, 0, z), 0.8, 1.4, "z", 0.05)
            k.beam("Slate", at(root, 0, z), at(root + 28, 0, z), 0.42, 0.42)
            for s in (-1, 1):
                pts = [at(root + 3, s * 0.35, z), at(root + 28, s * 0.35, z), at(root + 28, s * 3.9, z + 0.4), at(root + 3, s * 1.3, z + 0.1)]
                k.loft("Solar", [[(x, y, h + e) for x, y, h in pts] for e in (-0.06, 0.06)])
                k.beam("Pale", pts[3], pts[2], 0.16, 0.16)
        k.box("White strip", at(47, 0, 38.6), (0.4, 0.4, 0.7))
    root = rig("Sol starbase")
    return root, realize(k, root)


def orbital():
    """Two-deck habitat on a mast above a dry dock, for the opening reveal."""
    k = Slip(486)

    def plan(z, grow=0.0):
        g = grow
        return [(-19 - g, -8 - g, z), (13 + g * 0.6, -8 - g, z), (21 + g, 4, z), (13 + g * 0.6, 15 + g, z), (-19 - g, 15 + g, z), (-26 - g, 4, z)]

    k.group = "Habitat"
    for low, high in ((0, 9.4), (11.6, 21)):
        k.clad("Wall", [plan(low), plan(high)], 1.7, 0.2, "Pale")
        for z in (low, high):
            for a, b in zip(plan(z, 0.35), plan(z, 0.35)[1:] + plan(z, 0.35)[:1]):
                k.beam("Pale", a, b, 0.55, 0.5, 0.05)
        for a, b in zip(plan(low, 0.3), plan(high, 0.3)):
            k.beam("Pale", a, b, 1.1, 1.1, 0.08)
        for f, (a, b) in enumerate(zip(plan(low, 0.25), plan(low, 0.25)[1:])):
            if f > 1:
                break
            a, b = Vector(a), Vector(b)
            n = (b - a).cross(Vector((0, 0, 1))).normalized()
            for c in (0.13, 0.5, 0.87):
                p = a.lerp(b, c) + Vector((0, 0, (high - low) / 2)) + n * 0.1
                yaw = atan2((b - a).y, (b - a).x)
                if c == 0.5:
                    # Tapered service hatch and dark intake at the middle of each wall
                    s = (b - a).normalized()
                    k.loft("Slate", [[tuple(p + s * x + Vector((0, 0, y)) + n * e) for x, y in ((-2.4, -4), (2, -4), (3, 4), (-3.2, 4))] for e in (0, 0.45)], 0.08)
                    k.box("Slate", tuple(p + n * 0.45), (2.9, 0.5, 2.9), 0.9, yaw)
                    k.box("Void", tuple(p + n * 0.62), (1.9, 0.5, 1.9), 0.7, yaw)
                else:
                    for i in range(7):
                        k.box("Pale", tuple(p + Vector((0, 0, -3.6 + i * 1.2)) + n * 0.2), (2.5, 0.4, 0.34), 0.04, yaw)
    k.clad("Slate", [plan(9.2, -2.6), plan(11.8, -2.6)], 1.5, 0.2)
    k.group = "Trusses"
    for z, high in ((-1.6, -0.25), (21.3, 22.4)):
        ring = plan(z, 0.9)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            k.beam("Pale", a, b, 0.24, 0.24)
            k.beam("Pale", (a[0], a[1], high), (b[0], b[1], high), 0.24, 0.24)
            n = max(3, int((Vector(b) - Vector(a)).length / 1.7))
            for i in range(n):
                p, q = Vector(a).lerp(Vector(b), i / n), Vector(a).lerp(Vector(b), (i + 1) / n)
                p2, q2 = Vector((p.x, p.y, high)), Vector((q.x, q.y, high))
                k.beam("Pale", tuple(p), tuple(q2), 0.14, 0.14)
                k.beam("Pale", tuple(p), tuple(p2), 0.14, 0.14)
    k.plate("Green glass", [(x * 0.94, y * 0.94 + 0.3) for x, y, _ in plan(0)], -1.35, -1.2)
    for i in range(15):
        x = -22 + i * 3
        k.beam("Slate", (x, -7, -1.5), (x, 14, -1.5), 0.3, 0.35)
    k.group = "Mast"
    k.girder("Pale", (-10, 3, -34), (-10, 3, 36), 1.9, 52, 0.18)
    k.drum("Slate", (-10, 3, -6), 0.55, 60, "z")
    k.group = "Dock hub"
    k.clad("Slate", [[(x - 10, y + 3, z) for x, y, _ in octagon(r, 0)] for r, z in ((2.6, -13), (3.6, -15.5), (3.9, -18), (10.4, -24), (9.4, -27), (5.4, -28.4))], 1.15, 0.2, "Pale")
    for i in range(8):
        a = tau * (i + 0.5) / 8 + tau / 16
        for j in range(5):
            k.box("Hot", (-10 + 9.6 * cos(a) - (j - 2) * 0.9 * sin(a), 3 + 9.6 * sin(a) + (j - 2) * 0.9 * cos(a), -24.7), (0.24, 0.24, 0.3), 0, a)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        foot = (-10 + sx * 11, 3 + sy * 9, -32)
        k.girder("Pale", (-10 + sx * 6, 3 + sy * 5, -26), foot, 1.6, 8, 0.24)
        k.lathe("Casting", foot, "x", [(-3.1, 1.6), (-2.2, 2.5), (2.2, 2.5), (3.1, 1.6)], 10, 0.1, False)
        k.beam("Casting", foot, (foot[0] + 16, foot[1], -32.4), 1.4, 1.4, 0.1)
    k.group = "Dry dock"
    for i in range(6):
        x = 5 + i * 3.6
        k.clad("Pale", [[(x + o, y, z) for o in (-0.75, 0.75)] + [(x + o + 0.3, y + 2.4, z - 0.4) for o in (0.75, -0.75)] for y, z in ((-13, -36), (-12.4, -31), (-8, -28.6))], 1.2, 0.12, "Casting")
        k.beam("Casting", (x, -13, -36), (x + 2, 10, -36), 1.1, 1.1, 0.08)
    k.clad("Slate", [[(0, -14, z), (25, -14, z), (29, 10, z), (0, 10, z)] for z in (-38, -34)], 2.1, 0.24, "Casting")
    k.group = "Berthed cruiser"
    k.clad("Slate", [[(x, -w, a), (x, w, a), (x, w * 0.8, b), (x, -w * 0.8, b)] for x, w, a, b in ((-2, 2, -20.5, -17.5), (6, 3.6, -22.5, -16), (13, 4.6, -25, -14.6), (20, 4, -26.5, -18.4), (25, 2, -26, -21.5))], 1.5, 0.22, "Casting")
    for i in range(3):
        x = 11.5 + i * 3.1
        k.clad("Pale", [[(x + z * -0.2 + o, y, -14.5 + z) for o, y in ((-0.8, -5.6), (0.8, -5.6), (0.8, 5.6), (-0.8, 5.6))] for z in (-11, -4, 1.6)], 1.4, 0.15, "Casting")
    k.clad("Casting", [[(x, -r, -23.5 - r), (x, r, -23.5 - r), (x, r, -23.5 + r), (x, -r, -23.5 + r)] for x, r in ((23, 1.7), (26, 2.6), (28.6, 1.2))], 1.1, 0.16, "Pale")
    for i in range(6):  # overhead gantry and mooring booms
        x = -3 + i * 3.6
        k.beam("Casting", (x, -4.6, -12.6), (x + 2.6, -4.6, -12.2), 1.0, 0.9, 0.1)
        k.beam("Pale", (x, -4.9, -12.6), (x + 1.2, -4.9, -15.4), 0.22, 0.22)
        k.box("Slate", (x + 1, -4.7, -11.6), (1.3, 1.2, 0.8), 0.12)
    k.beam("Pale", (-6, -5, -11.8), (18, -5, -11.3), 0.3, 0.3)
    for x, z in ((8.5, -19), (17.8, -20.6), (21.5, -22)):
        k.box("Void", (x, -4.7, z), (1.6, 0.7, 1.1), 0.15)
        k.box("Pale", (x, -5.0, z - 1.4), (2.1, 0.4, 0.4), 0.08)
    k.beam("Casting", (4, -5.2, -26.6), (24, -4.4, -26.8), 0.7, 0.7, 0.1)
    k.beam("White strip", (28.7, -1.1, -24.4), (28.7, -1.1, -22.4), 0.3, 0.3)
    root = rig("Orbital")
    return root, realize(k, root)


def bastion():
    """Rust-roofed frontier fortress, girder rack, transfer pipes and refinery spine."""
    k = Slip(834)
    k.group = "Keep"

    def plan(s, z, dy=0.0):
        return [(x * s, y * s + dy, z) for x, y in ((-19, -9), (3, -12), (21, -7), (21, 9), (-19, 9), (-24, 0))]

    k.clad("Iron", [plan(1, 0), plan(1, 7.6)], 2.1, 0.2, "Slate")
    k.clad("Rust", [plan(1.05, 8), plan(1.02, 9), plan(0.72, 19), plan(0.68, 24)], 2.7, 0.18, "Iron")
    k.clad("Iron", [plan(0.6, -5.5), plan(0.62, 0)], 1.6, 0.18, "Hatch")
    for x, y, z, a in ((-10, -10.6, 3.6, -0.135), (12, -9.9, 4.4, 0.27), (12, -8.7, 12.4, 0.27)):
        k.box("Slate", (x, y, z), (5.2, 0.9, 5.4), 0.15, a)
        k.box("Hatch", (x, y - 0.45, z), (4.1, 0.6, 4.3), 0.1, a)
        k.box("Sodium", (x, y - 0.6, z + 2.4), (3.8, 0.4, 0.16), 0, a)
    k.group = "Rack"
    for i in range(9):
        x = 3 + i * 3.1
        k.clad("Pale", [[(x - 0.9, -13, z), (x + 0.9, -13, z), (x + 0.9, -10, z), (x - 0.9, -10, z)] for z in (-1.6, 3.4)], 0.9, 0.14, "Slate")
        k.beam("Iron", (x, -11.5, 3.6), (x + 3, -11.5, 2.6), 0.7, 0.7, 0.05)
    for x in (1.5, 6.8, 13):
        k.girder("Pale", (x, -12.4, -13), (x, -12.4, -1), 1.9, 9, 0.3)
        k.box("Slate", (x, -12.4, -7), (1.2, 1.2, 12), 0.1)
    for x in (12, 16, 20):
        k.lathe("Casting", (x, -12, -13.6), "x", [(-1.7, 1.4), (-1.3, 2.3), (1.3, 2.3), (1.7, 1.4)], 10, 0.08, False)
    k.group = "Transfer pipes"
    for y, reach in ((-12, 29), (-7, 36)):
        path = [(20, y, 2.2), (reach - 4, y, 1.6), (reach, y, -3.5), (reach, y, -19)]
        for a, b in zip(path, path[1:]):
            k.beam("Casting", a, b, 0.85, 0.85, 0.2)
            for i in range(1, 8):
                p = Vector(a).lerp(Vector(b), i / 8)
                k.box("Slate", tuple(p), (1.15, 1.15, 0.25), 0.05)
        for p in path[:3]:
            k.drum("Pale", p, 1.15, 1.5, "y", 0.1, 10)
    k.girder("Casting", (-4, -12, -17), (22, -12, -17), 0.9, 20, 0.25)
    k.clad("Slate", [[(x, -10 - w, -20.4), (x, -10 + w, -20.4), (x, -10 + w, -19), (x, -10 - w, -19)] for x, w in ((30, 1), (36, 2.6), (42, 2.4), (47, 0.5))], 1.2, 0.14, "Pale")
    k.group = "Refinery"
    for i in range(20):
        x = -24 + i * 2.05
        h = k.rng.uniform(1.6, 4.2)
        d = k.rng.uniform(2.6, 5)
        k.clad(k.rng.choice(("Pale", "Slate", "Casting")), [[(x - 0.95, -10 - d, z), (x + 0.95, -10 - d, z), (x + 0.95, -10 + d, z), (x - 0.95, -10 + d, z)] for z in (-16.5 - h, -16.5 + h * 0.8)], 0.8, 0.2, "Iron")
        if i % 3 == 0:
            k.beam("Slate", (x, -11, -16.5), (x, -11, -11 + k.rng.random() * 2), 0.14, 0.14)
            k.box("Sodium", (x, -10 - d - 0.3, -16.5 + h * 0.4), (0.7, 0.2, 0.2))
    for z in (-15.5, -18.5):
        k.beam("Casting", (-42, -10, z), (-22, -10, z), 0.7, 0.7, 0.1)
        for x in (-29, -36):
            k.lathe("Pale", (x, -10, z), "x", [(-1, 0.8), (0, 1.3), (1, 0.8)], 12, 0, False)
    for x, z, r in ((-43, -16.5, 4.2), (-55, -15, 4.6), (-63, -12, 3.9)):
        k.lathe("Casting", (x, -10, z), "x", [(-r, r * 0.5), (-r * 0.6, r), (r * 0.6, r), (r, r * 0.5)], 12, 0.12, False)
        k.lathe("Slate", (x, -10, z), "x", [(-r * 0.35, r * 1.08), (r * 0.35, r * 1.08)], 12, 0.1, False)
        k.girder("Pale", (x, -10, z + r * 0.8), (x + 2, -10, z + r + 2), 1, 4, 0.2)
    root = rig("Bastion")
    return root, realize(k, root)


# --------------------------------------------------------------------------- skies
def sky(scene, clouds=(), seed=1, stars=1.0, fill=(0.03, 0.036, 0.05), streak=1.0, speck=1.0):
    """Near-black space, small stars and soft gas placed by screen position.

    Each cloud is ((x, y), reach, hot color, cool color, strength). A streak above one
    drags every star horizontally for a tracking shot.
    """
    scene.world = bpy.data.worlds.new("Deep field")
    g = Shader(scene.world)
    ray = g.vector("MULTIPLY", g.node("TexCoord").outputs["Normal"], (-1, -1, -1))
    color = None
    for hot, cool, rough, far, power, aim in [
        (c[2], c[3], c[5] if len(c) > 5 else 0.75, c[1], c[4], (plane(scene, *c[0], 0)[0] - scene.camera.location).normalized()) for c in clouds
    ]:
        distance = g.node("VectorMath")
        distance.operation = "DISTANCE"
        g.wire(distance.inputs[0], ray)
        distance.inputs[1].default_value = aim
        shifted = g.vector("ADD", ray, (seed * 1.7, seed * 0.31, seed * 2.9))
        billow = g.noise(shifted, 5.5, 9, 0.62, 0.5)
        reach = g.op("ADD", g.op("DIVIDE", distance.outputs["Value"], far), g.op("MULTIPLY", g.op("SUBTRACT", billow, 0.5), rough))
        gas = g.ramp(reach, [(0, tuple(v * power for v in hot)), (0.42, tuple(v * power for v in cool)), (0.95, (0, 0, 0))])
        grain = g.ramp(g.noise(shifted, 16, 8, 0.7, 0.9), [(0.3, (0.55, 0.55, 0.55)), (0.7, (1.1, 1.1, 1.1))])
        gas = g.blend("MULTIPLY", gas, grain)
        color = gas if color is None else g.blend("ADD", color, gas)
    axes = g.node("SeparateXYZ")
    g.wire(axes.inputs[0], ray)
    flat = g.node("CombineXYZ")
    g.wire(flat.inputs[0], g.op("DIVIDE", axes.outputs["X"], streak))
    g.wire(flat.inputs[1], axes.outputs["Z"])
    for rate, size, power in ((58, 0.05, 0.5), (31, 0.034, 1.1), (12, 0.016, 2.6)):
        dots = g.node("TexVoronoi")
        dots.voronoi_dimensions = "2D"
        g.wire(dots.inputs["Vector"], g.vector("ADD", flat.outputs[0], (seed * 0.77, seed * 1.31, 0)))
        dots.inputs["Scale"].default_value = rate
        power *= stars
        dot = g.ramp(dots.outputs["Distance"], [(0, (power,) * 3), (size * 0.62 * speck, (0, 0, 0))])
        shade = g.node("SeparateRGB")
        g.wire(shade.inputs[0], dots.outputs["Color"])
        dot = g.blend("MULTIPLY", dot, g.op("ADD", 0.05, g.op("POWER", shade.outputs[2], 2.2)))
        tint = g.blend("MIX", (0.9, 0.95, 1, 1), dots.outputs["Color"], 0.35)
        star = g.blend("MULTIPLY", dot, tint)
        color = star if color is None else g.blend("ADD", color, star)
    camera = g.node("LightPath").outputs["Is Camera Ray"]
    g.wire(g.node("OutputWorld").inputs[0], g.mix(camera, g.glow((*fill, 1)), g.glow(color)))


# Coarse public-domain coastlines as (longitude, latitude), enough for a night-side globe.
COASTS = [
    [(-81, 8), (-72, 12), (-60, 9), (-50, 1), (-35, -6), (-39, -16), (-48, -26), (-57, -36), (-65, -44), (-69, -54), (-74, -50), (-72, -30), (-76, -14), (-81, -4)],
    [(-17, 15), (-9, 32), (10, 37), (32, 31), (43, 12), (51, 11), (40, -5), (38, -18), (27, -34), (18, -33), (12, -15), (9, 3), (-7, 5)],
    [(-165, 62), (-125, 70), (-82, 72), (-56, 52), (-70, 43), (-81, 28), (-97, 27), (-94, 17), (-83, 9), (-106, 22), (-124, 40), (-133, 57)],
    [(-10, 37), (-4, 48), (8, 57), (28, 71), (70, 72), (60, 45), (36, 36), (22, 38)],
    [(-52, 60), (-22, 70), (-20, 82), (-60, 81)],
]


def earth(scene, xy, diameter, depth, spin, tilt, sun):
    """Night-side Earth with city light, cloud and a blue limb."""
    import numpy as np

    height, width = 1024, 2048
    lat, lon = np.mgrid[90 : -90 : height * 1j, -180 : 180 : width * 1j]
    land = np.zeros((height, width), bool)
    for coast in COASTS:
        inside = np.zeros_like(land)
        for (x0, y0), (x1, y1) in zip(coast, coast[1:] + coast[:1]):
            cross = (y0 > lat) != (y1 > lat)
            if y0 != y1:
                inside ^= cross & (lon < (x1 - x0) * (lat - y0) / (y1 - y0) + x0)
        land |= inside
    blur = land.astype(np.float32)
    for _ in range(5):
        for axis in (0, 1):
            blur = sum(np.roll(blur, s, axis) for s in range(-6, 7)) / 13
    image = bpy.data.images.new("Coast", width, height, float_buffer=True)
    image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(np.dstack([blur[::-1]] * 3 + [np.ones_like(blur)]).astype(np.float32).ravel())
    center, span = plane(scene, *xy, depth)
    radius = diameter * span / 2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=radius, location=center)
    body = bpy.context.object
    body.name = "Earth"
    body.rotation_euler = Euler((radians(tilt[0]), radians(tilt[1]), radians(spin)), "ZXY")
    bpy.ops.object.shade_smooth()
    body.visible_shadow = False
    mat = bpy.data.materials.new("Earth")
    body.data.materials.append(mat)
    g = Shader(mat)
    co = g.node("TexCoord").outputs
    texture = g.node("TexImage")
    texture.image = image
    g.wire(texture.inputs[0], co["UV"])
    p = g.vector("MULTIPLY", co["Normal"], (1, 1, 1))
    rough = g.op("SUBTRACT", g.noise(p, 9, 10, 0.68, 0.3), 0.5)
    shore = g.op("ADD", texture.outputs[0], g.op("MULTIPLY", rough, 1.9))
    mask = g.ramp(shore, [(0.47, (0, 0, 0)), (0.52, (1, 1, 1))])
    ground = g.ramp(g.noise(p, 6, 9, 0.7, 0.4), [(0.35, (0.02, 0.05, 0.018)), (0.52, (0.05, 0.065, 0.03)), (0.7, (0.14, 0.12, 0.07))])
    surface = g.blend("MIX", (0.012, 0.07, 0.25, 1), ground, mask)
    swirl = g.noise(g.vector("MULTIPLY", p, (1, 1, 1.7)), 3.4, 12, 0.66, 0.35)
    cloud = g.ramp(g.op("ADD", g.op("MULTIPLY", swirl, 0.7), g.op("MULTIPLY", g.noise(p, 2.2, 5, 0.5), 0.3)), [(0.5, (0, 0, 0)), (0.64, (0.9, 0.9, 0.9))])
    surface = g.blend("MIX", surface, (0.82, 0.87, 0.93, 1), cloud)
    geo = g.node("NewGeometry")
    day = g.vector("DOT_PRODUCT", geo.outputs["Normal"], Vector(sun).normalized())
    lit = g.ramp(day, [(0.0, (0.0025, 0.004, 0.008)), (0.08, (0.05, 0.065, 0.11)), (0.6, (2.1, 2.05, 2.0))])
    color = g.blend("MULTIPLY", surface, lit)
    grain = g.op("POWER", g.op("MULTIPLY", g.noise(p, 95, 5, 0.7), 1.75), 9)
    towns = g.op("MULTIPLY", grain, g.ramp(g.noise(p, 7, 5, 0.6), [(0.46, (0, 0, 0)), (0.6, (1, 1, 1))]))
    coastal = g.ramp(shore, [(0.455, (0, 0, 0)), (0.49, (1, 1, 1)), (0.53, (0.05, 0.05, 0.05)), (0.7, (0.006, 0.006, 0.006))])
    night = g.ramp(day, [(0, (1, 1, 1)), (0.05, (0, 0, 0))])
    town = g.op("MULTIPLY", g.op("MULTIPLY", towns, coastal), g.op("MULTIPLY", night, 3.0))
    color = g.blend("ADD", color, g.blend("MIX", (0, 0, 0, 1), (1, 0.62, 0.3, 1), town))
    facing = g.vector("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"])
    limb = g.ramp(facing, [(0, (0.34, 0.75, 1.9)), (0.2, (0.05, 0.16, 0.55)), (0.55, (0, 0, 0))])
    air = g.ramp(day, [(0.0, (0.03, 0.03, 0.03)), (0.45, (1, 1, 1))])
    color = g.blend("ADD", color, g.blend("MULTIPLY", limb, air))
    emit(g, color, 1.0)
    halo(center, radius, sun, (0.1, 0.34, 1), 0.85)
    return center, radius


def emit(g, color, power):
    camera = g.node("LightPath").outputs["Is Camera Ray"]
    g.wire(g.node("OutputMaterial").inputs[0], g.mix(camera, g.node("BsdfTransparent").outputs[0], g.glow(color, power)))


def halo(center, radius, sun, color, power, grow=1.22):
    """Scattered light outside the limb, strongest on the day side."""
    w = 2 * radius * grow
    mat = bpy.data.materials.new("Limb scatter")
    g = Shader(mat)
    uv = g.vector("SUBTRACT", g.node("TexCoord").outputs["UV"], (0.5, 0.5, 0))
    size = g.node("VectorMath")
    size.operation = "LENGTH"
    g.wire(size.inputs[0], uv)
    r = g.op("MULTIPLY", size.outputs["Value"], 2 * grow)
    ring = g.ramp(g.op("DIVIDE", r, 2), [(0.485, (0.35,) * 3), (0.5, (1, 1, 1)), (0.53, (0.24,) * 3), (0.5 * grow, (0, 0, 0))])
    s = Vector((sun[0], sun[2], 0)).normalized()
    side = g.op("ADD", 0.5, g.vector("DOT_PRODUCT", uv, s * 1.0), True)
    additive(g, g.blend("MULTIPLY", ring, (*color, 1)), g.op("MULTIPLY", g.op("POWER", side, 2.6), power * 1.6))
    billboard([(center + Vector((0, radius * 0.4, 0)), w, w)], mat, "Limb scatter")


def body(scene, xy, diameter, depth, kind, sun, seed=5, tilt=(0.1, -0.3, 0), power=1.0):
    """Moon, Jupiter or Europa with a true terminator."""
    center, span = plane(scene, *xy, depth)
    radius = diameter * span / 2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=radius, location=center)
    obj = bpy.context.object
    obj.name = kind
    obj.rotation_euler = tilt
    obj.visible_shadow = False
    bpy.ops.object.shade_smooth()
    mat = bpy.data.materials.new(kind)
    obj.data.materials.append(mat)
    g = Shader(mat)
    p = g.node("TexCoord").outputs["Normal"]
    axes = g.node("SeparateXYZ")
    g.wire(axes.inputs[0], p)
    if kind == "Jupiter":
        wide = g.vector("MULTIPLY", p, (1.6, 1.6, 7))
        eddy = g.noise(wide, 2.4, 11, 0.64, 1.7)
        fine = g.noise(g.vector("MULTIPLY", p, (3, 3, 24)), 2, 8, 0.66, 0.8)
        lat = g.op("ADD", axes.outputs["Z"], g.op("MULTIPLY", g.op("SUBTRACT", eddy, 0.5), 0.1))
        lat = g.op("ADD", g.op("MULTIPLY", lat, 0.5), 0.5)
        cream, tan, rust, grey = (0.6, 0.5, 0.38), (0.42, 0.27, 0.16), (0.25, 0.115, 0.06), (0.24, 0.23, 0.23)
        pigment = g.ramp(lat, [(0.05, grey), (0.16, tan), (0.24, cream), (0.32, rust), (0.38, tan), (0.42, cream), (0.53, cream), (0.57, rust), (0.64, rust), (0.68, cream), (0.77, tan), (0.86, grey)])
        pigment = g.blend("MULTIPLY", pigment, g.ramp(fine, [(0.3, (0.55, 0.5, 0.46)), (0.62, (1.2, 1.18, 1.14))]))
        spot = g.node("VectorMath")
        spot.operation = "DISTANCE"
        g.wire(spot.inputs[0], g.vector("MULTIPLY", p, (1, 1, 1.9)))
        spot.inputs[1].default_value = (-0.42, -0.83, -0.72)
        oval = g.ramp(g.op("ADD", spot.outputs["Value"], g.op("MULTIPLY", g.op("SUBTRACT", eddy, 0.5), 0.12)), [(0.12, (1, 1, 1)), (0.2, (0, 0, 0))])
        pigment = g.blend("MIX", pigment, (0.4, 0.13, 0.06, 1), oval)
    elif kind == "Europa":
        base = g.ramp(g.noise(p, 3, 9, 0.6, 0.6), [(0.35, (0.3, 0.24, 0.19)), (0.6, (0.62, 0.6, 0.57))])
        cracks = g.node("TexVoronoi")
        cracks.feature = "DISTANCE_TO_EDGE"
        g.wire(cracks.inputs["Vector"], g.vector("ADD", p, g.vector("MULTIPLY", g.node("TexNoise").outputs["Color"], (0.35, 0.35, 0.35))))
        cracks.inputs["Scale"].default_value = 3.6
        pigment = g.blend("MIX", (0.2, 0.09, 0.045, 1), base, g.ramp(cracks.outputs[0], [(0, (0, 0, 0)), (0.035, (1, 1, 1))]))
    else:
        pigment = g.ramp(g.noise(p, 5, 11, 0.68, 0.3), [(0.35, (0.1, 0.1, 0.105)), (0.62, (0.5, 0.49, 0.47))])
    geo = g.node("NewGeometry")
    day = g.vector("DOT_PRODUCT", geo.outputs["Normal"], Vector(sun).normalized())
    lit = g.ramp(day, [(0, (0.003, 0.003, 0.004)), (0.12, (0.05, 0.05, 0.055)), (0.75, (1.05, 1.03, 1))])
    emit(g, g.blend("MULTIPLY", pigment, lit), power)
    return obj


# --------------------------------------------------------------------------- lighting
def key(scene, direction, color, energy=6.0, size=0.6):
    data = bpy.data.lights.new("Key", "SUN")
    data.energy, data.color, data.angle = energy, color, radians(size)
    node = stage.item("Key", data, scene.collection)
    node.location = Vector(direction) * 40
    picture.look(node, Vector())


def spot(scene, at, aim, color, energy, size):
    data = bpy.data.lights.new("Practical", "AREA")
    data.shape, data.size, data.energy, data.color = "DISK", size, energy, color
    node = stage.item("Practical", data, scene.collection)
    node.location = at
    picture.look(node, Vector(aim))


def rocks(scene, seed, places):
    rng = Random(seed)
    mat = debris.regolith()
    for x, y, width, depth in places:
        debris.fragment(scene, rng, mat, x, y, width, depth)


def explosion(scene, xy, depth, size, streak=True):
    """Billowed fireball, thrown sparks and the anamorphic streak of the original cut."""
    at, span = plane(scene, *xy, depth)
    radius = span * size
    rng = Random(8)
    for i, (dx, dz, w, h) in enumerate(((0, 0.55, 2.5, 3.2), (-0.35, -0.3, 2.7, 2.6), (0.25, 0.1, 1.9, 2.3))):
        mat = bpy.data.materials.new("Fireball")
        g = Shader(mat)
        uv = g.vector("SUBTRACT", g.node("TexCoord").outputs["UV"], (0.5, 0.5, 0))
        size_ = g.node("VectorMath")
        size_.operation = "LENGTH"
        g.wire(size_.inputs[0], uv)
        seed = g.vector("ADD", uv, (i * 3.1, i * 1.7, 0))
        billow = g.op("SUBTRACT", g.noise(seed, 5.5, 10, 0.58, 0.9), 0.5)
        heat = g.op("SUBTRACT", g.op("ADD", 1, g.op("MULTIPLY", billow, 2.1)), g.op("MULTIPLY", size_.outputs["Value"], 2.25))
        fire = g.ramp(heat, [(0.02, (0, 0, 0)), (0.16, (0.3, 0.012, 0.001)), (0.36, (1.6, 0.2, 0.012)), (0.6, (4, 1.5, 0.16)), (0.88, (9, 6.2, 2.4))])
        additive(g, fire, 0.55)
        spot_ = at + Vector((dx * radius, -radius * (0.9 + 0.1 * i), dz * radius))
        billboard([(spot_, radius * w, radius * h)], mat, "Fireball")
    front = at + Vector((0, -radius * 1.7, 0))
    billboard([(front, radius * 5.4, radius * 5.4)], sprite("Blast halo", (1, 0.42, 0.1), 0.7, 0, 3), "Blast halo")
    billboard([(front + Vector((0, -radius * 0.15, 0)), radius * 1.9, radius * 1.9)], sprite("Blast core", (1, 0.86, 0.6), 5, 0, 2.4), "Blast core")
    if streak:
        billboard([(front + Vector((0, -radius * 0.3, 0)), radius * 13, radius * 0.4)], sprite("Lens streak", (0.25, 0.4, 1), 2.4, 0, 2.2), "Lens streak")
    sparks = []
    for _ in range(90):
        d = Vector((rng.gauss(0, 1), rng.gauss(-0.2, 0.5), rng.gauss(0, 1)))
        w = radius * rng.uniform(0.015, 0.06)
        sparks.append((at + d * radius * rng.uniform(0.8, 2.0), w, w))
    billboard(sparks, sprite("Spark", (1, 0.45, 0.12), 26, 0, 1.4), "Sparks")
    data = bpy.data.lights.new("Blast light", "POINT")
    data.energy, data.color, data.shadow_soft_size = 480 * radius**2, (1, 0.36, 0.08), radius * 0.5
    node = stage.item("Blast light", data, scene.collection)
    node.location = at + Vector((-0.1 * radius, -1.5 * radius, 0.4 * radius))
    return at, radius


def molten(rock, blast, reach):
    """Dark ore whose fractures glow with proximity to the strike."""
    mat = bpy.data.materials.new("Struck ore")
    g = Shader(mat)
    place = g.node("NewGeometry").outputs["Position"]
    p = g.vector("SCALE", place, (0, 0, 0))
    p.node.inputs["Scale"].default_value = 1 / reach
    crust = g.noise(p, 0.8, 12, 0.68, 0.7)
    ridge = g.node("Math")
    ridge.operation = "ABSOLUTE"
    g.wire(ridge.inputs[0], g.op("SUBTRACT", g.noise(p, 0.95, 9, 0.6, 1.1), 0.5))
    away = g.node("VectorMath")
    away.operation = "DISTANCE"
    g.wire(away.inputs[0], place)
    away.inputs[1].default_value = blast
    near = g.ramp(g.op("DIVIDE", away.outputs["Value"], reach * 5.2), [(0.12, (1, 1, 1)), (0.8, (0, 0, 0))])
    seam = g.ramp(ridge.outputs[0], [(0, (1, 1, 1)), (0.035, (0.42, 0.42, 0.42)), (0.1, (0, 0, 0))])
    skin = g.node("BsdfPrincipled")
    g.wire(skin.inputs["Base Color"], g.ramp(crust, [(0.35, (0.012, 0.01, 0.009)), (0.52, (0.075, 0.064, 0.056)), (0.7, (0.25, 0.23, 0.21))]))
    skin.inputs["Roughness"].default_value = 0.52
    bump = g.node("Bump")
    g.wire(bump.inputs["Strength"], 0.9)
    g.wire(bump.inputs["Distance"], reach * 0.35)
    g.wire(bump.inputs["Height"], g.op("ADD", crust, g.op("MULTIPLY", ridge.outputs[0], 1.6)))
    g.wire(skin.inputs["Normal"], bump.outputs[0])
    g.wire(skin.inputs["Emission"], g.ramp(seam, [(0.1, (0.35, 0.02, 0.001)), (0.6, (1, 0.13, 0.008)), (1, (1, 0.3, 0.03))]))
    g.wire(skin.inputs["Emission Strength"], g.op("MULTIPLY", g.op("MULTIPLY", seam, near), 3.2))
    g.wire(g.node("OutputMaterial").inputs[0], skin.outputs[0])
    for obj in rock.children_recursive:
        if obj.type == "MESH":
            obj.data.materials.clear()
            obj.data.materials.append(mat)


# --------------------------------------------------------------------------- cinematic 1
def intro_shot1(s):
    """Frame 486, 32.4 s. Habitat, dry dock and live gate over the night side."""
    sun = (0.94, 0.22, 0.2)
    sky(s, [((0.2, 0.2), 0.5, (0.006, 0.006, 0.016), (0.002, 0.002, 0.006), 1)], 3, 1.5, (0.018, 0.021, 0.028))
    earth(s, (0.538, 0.757), 0.366, 300, -12, (14, 10), sun)
    body(s, (0.745, 0.87), 0.062, 380, "Moon", sun)
    root, meshes = orbital()
    briefing.place(s, root, meshes, (0.3, -1, -0.06), 0, (0.17, 0.505), 0.6, 40)
    gate, parts, lenses, iris = hypergate(30)
    briefing.place(s, gate, parts, (-0.2, -1, 0.08), 180, (0.754, 0.232), 0.236, 30)
    vortex(gate, iris, 1.3, 0.12)
    charge(gate, lenses[::3], 0.5, 5)
    billboard([(gate.matrix_world.translation, 2.4, 2.4)], sprite("Transit glint", (0.6, 0.76, 1), 5, 0.5, 7))
    key(s, (0.98, -0.12, 0.3), (1, 0.9, 0.72), 8.5)
    key(s, (-0.5, -0.9, 0.1), (0.5, 0.55, 0.66), 0.4, 20)


def cabin_window(s):
    """Observation port, sill and phosphor console at camera distance."""
    k = Slip(184)
    k.group = "Port"

    def at(x, y, depth):
        return plane(s, x, y, depth)[0]

    near, far = -66, -58
    # A frame of overlapping wedges leaves the pane itself open.
    walls = [
        [(-0.5, -0.4), (0.262, 0.36), (0.152, 1.35), (-0.5, 1.6)],
        [(-0.5, -0.4), (1.6, -0.4), (1.35, 0.318), (0.275, 0.334), (0.262, 0.36)],
    ]
    for wall in walls:
        k.loft("Bulkhead", [[tuple(at(x, y, d)) for x, y in wall] for d in (near, far)])
    path = [(0.146, 1.35), (0.243, 0.375)]
    path += [(0.243 + 0.004 * u + 0.055 * u * u, 0.375 - 0.106 * u + 0.05 * u * u) for u in (0.17, 0.33, 0.5, 0.67, 0.83, 1.0)] + [(1.35, 0.306)]
    trim = []
    for i, p in enumerate(path):
        before, after = Vector(path[max(i - 1, 0)]), Vector(path[min(i + 1, len(path) - 1)])
        way = Vector(((after - before).x * 4 / 3, (after - before).y)).normalized()
        side = Vector((way.y * 0.75, -way.x)) * 0.011
        p = Vector(p)
        trim.append([tuple(at(*(p + side * u), near - d)) for u, d in ((-1, 0.02), (-0.7, 0.2), (0.7, 0.2), (1, -1))])
    k.loft("Trim", trim)
    k.box("Bulkhead", tuple(at(0.45, 0.16, near)), (0.8, 0.06, 0.38), 0.02)
    # Tilted console housing and seat back
    k.group = "Console"
    quad = [at(0.632, -0.03, -69), at(0.93, -0.05, -69), at(0.915, 0.205, -66.6), at(0.645, 0.222, -66.6)]
    k.loft("Slate", [[tuple(p + Vector((0, q, -q * 0.3))) for p in quad] for q in (0.05, 0.3)], 0.03)
    k.loft("Bulkhead", [[tuple(at(x, y, d)) for x, y in ((0.74, -0.1), (1.1, -0.1), (1.1, 0.34), (0.95, 0.24), (0.86, 0.13))] for d in (-70, -69.4)], 0.04)
    realize(k)
    rng = Random(17)
    mat = bpy.data.materials.new("Phosphor glass")
    g = Shader(mat)
    uv = g.node("TexCoord").outputs["UV"]
    lines = g.node("TexWave")
    lines.bands_direction = "Y"
    lines.inputs["Scale"].default_value = 52
    g.wire(lines.inputs["Vector"], uv)
    g.wire(g.node("OutputMaterial").inputs[0], g.glow(g.blend("MIX", (0.0002, 0.002, 0.0004, 1), (0.0008, 0.012, 0.002, 1), lines.outputs[1]), 1))
    inset = [quad[0].lerp(quad[2], 0.05), quad[1].lerp(quad[3], 0.05), quad[2].lerp(quad[0], 0.05), quad[3].lerp(quad[1], 0.05)]
    lift = Vector((0, -0.04, 0.01))
    sheet("Phosphor", [[tuple(p + lift) for p in inset]], mat)
    strokes = []

    def mark(u, v, w, h):
        a, b, c, d = inset

        def on(x, y):
            return tuple(a.lerp(b, x).lerp(d.lerp(c, x), y) + lift * 1.6)

        strokes.append([on(u, v), on(u + w, v), on(u + w, v + h), on(u, v + h)])

    for row in range(17):
        v = 0.92 - row * 0.05
        if row in (2, 3):
            for i in range(24):
                mark(0.14 + i * 0.032, v - 0.04, 0.007, rng.uniform(0.01, 0.055))
            continue
        # Unreadable telemetry in short clusters, boxed fields on the left
        u = 0.06
        while u < (0.4 if 3 < row < 14 else rng.uniform(0.4, 0.85)):
            w = rng.uniform(0.012, 0.03)
            mark(u, v, w, 0.018)
            if rng.random() < 0.5:
                mark(u, v - 0.012, 0.006, 0.03)
            u += w + rng.choice((0.01, 0.012, 0.04))
        if 4 < row < 14:
            mark(0.05, v + 0.026, 0.36, 0.0035)
    for u, v, w, h in ((0.05, 0.27, 0.0035, 0.45), (0.41, 0.27, 0.0035, 0.45), (0.05, 0.72, 0.36, 0.0035), (0.05, 0.27, 0.36, 0.0035)):
        mark(u, v, w, h)
    sheet("Telemetry", strokes, lamp("Phosphor ink", (0.05, 0.7, 0.07), 0.6))
    spot(s, at(0.8, 0.02, -70.3), at(0.62, 0.3, -64), (0.13, 1, 0.16), 0.55, 0.8)
    spot(s, at(0.95, 1.2, -73), at(0.2, 0.3, -64), (0.7, 0.74, 0.85), 0.45, 3)


def intro_shot2(s):
    """Frame 184, 12.267 s. Patrol flight and gate through the observation port."""
    sky(s, [((0.2, 0.95), 0.5, (0.014, 0.012, 0.028), (0.006, 0.006, 0.01), 1), ((0.7, 0.4), 1.2, (0.009, 0.009, 0.0095), (0.007, 0.007, 0.0075), 1, 0.3)], 8, 1.7, (0.05, 0.055, 0.07))
    root, meshes, nozzles = patrol()
    briefing.place(s, root, meshes, (-0.7, -0.2, 0.68), 3, (0.617, 0.785), 0.212, 10)
    for i, p in enumerate(nozzles):
        jet(root, p, 7.2 if i < 4 else 5, 0.62 if i < 4 else 0.5, *AZURE, 26)
    gate, parts, _, iris = hypergate(30)
    briefing.place(s, gate, parts, (0.1, -1, 0.1), 2, (0.85, 0.767), 0.077, 70)
    vortex(gate, iris, 1.1, 0.12)
    key(s, (0.55, -0.75, 0.75), (1, 0.98, 0.95), 5)
    key(s, (-0.9, -0.2, -0.3), (0.3, 0.45, 1), 0.7, 10)
    cabin_window(s)


def intro_shot3(s):
    """Frame 533, 35.533 s. The Pegasus pair crosses in front of the red limb."""
    sky(s, [((1.1, 0.98), 0.31, (0.5, 0.006, 0.001), (0.085, 0.001, 0.0003), 1.0, 0.28)], 12, 1.9, (0.045, 0.042, 0.046), 2.6, 0.8)
    for x, y, width, depth, lean in ((330, 224, 210, 40, 11), (394, 322, 324, 0, 16)):
        craft(s, "pegasus", (-60, -9, lean), 2, ((x + 5) / 640, 1 - y / 480), width / 640, depth, 14, GOLD, 0.62, 13)
    key(s, (-0.25, -0.9, 0.55), (1, 0.97, 0.93), 6.6)
    key(s, (0.95, 0.3, 0.35), (1, 0.12, 0.04), 2.4, 8)
    key(s, (-0.6, 0.6, -0.4), (0.3, 0.5, 0.7), 0.5, 12)


def intro_shot4(s):
    """Frame 834, 55.6 s. The strike on the frontier fortress."""
    clouds = [((-0.1, 1.05), 0.36, (1.0, 0.3, 0.02), (0.3, 0.02, 0.001), 1.0, 0.3), ((0.1, 0.72), 0.34, (0.1, 0.004, 0.0006), (0.035, 0.001, 0.0002), 1, 0.35)]
    sky(s, clouds, 21, 0.75, (0.04, 0.022, 0.017))
    root, meshes = bastion()
    briefing.place(s, root, meshes, (0.02, -1, -0.16), 0, (0.29, 0.8), 1.1, 40)
    craft(s, "bora_carrier", (34, -13, -4), 0, (0.785, 0.816), 0.2, 44)
    rock = craft(s, "asteroid_grey", (0.5, -1, 0.3), 58, (0.612, 0.52), 0.31, -14)
    for obj in rock.children_recursive:
        if obj.type == "MESH":
            obj.scale = (1, 1, 1.18)
    at, blast = explosion(s, (0.555, 0.405), -27, 0.052)
    molten(rock, at + Vector((0.6, 5, 1.2)), blast)
    spot(s, at + Vector((3, -6, 4)), at + Vector((2, 14, 2)), (1, 0.24, 0.03), 1800, 4)
    places = [(0.825, 0.44, 0.04, -8), (0.913, 0.425, 0.022, 4), (0.3, 0.285, 0.036, -4), (0.56, 0.245, 0.034, -8), (0.375, 0.2, 0.021, 4), (0.668, 0.1, 0.076, -16), (0.298, 0.585, 0.034, 10), (0.273, 0.465, 0.018, 12), (0.075, 0.555, 0.03, 20), (0.42, 0.69, 0.036, 6), (0.41, 0.8, 0.045, 8), (0.99, 0.08, 0.03, -10), (0.13, 0.61, 0.13, 30)]
    rng = Random(40)
    places += [(rng.uniform(0, 0.7), rng.gauss(0.47, 0.09), rng.uniform(0.004, 0.014), rng.uniform(6, 40)) for _ in range(70)]
    places += [(rng.random(), rng.uniform(0.02, 0.6), rng.uniform(0.003, 0.009), rng.uniform(-10, 40)) for _ in range(50)]
    rocks(s, 834, places)
    craft(s, "cutlass", (30, -12, 8), 12, (0.158, 0.502), 0.075, 8, 3.5, GOLD, 0.5)
    key(s, (0.5, -0.62, 0.6), (1, 0.9, 0.78), 4.2)
    key(s, (-0.95, 0.45, 0.25), (1, 0.22, 0.04), 1.4, 6)


# --------------------------------------------------------------------------- cinematic 2
def gate_sky(s, seed=31):
    sky(s, [((0.12, 0.88), 0.6, (0.013, 0.008, 0.032), (0.004, 0.003, 0.011), 1), ((0.95, 0.12), 0.45, (0.003, 0.008, 0.02), (0.001, 0.002, 0.006), 1)], seed, 1.4, (0.028, 0.03, 0.042))


def gate_light(s, warm=4.4):
    key(s, (-0.55, -0.6, 0.75), (1, 0.93, 0.84), warm)
    key(s, (0.9, 0.35, -0.1), (0.32, 0.45, 1), 0.9, 8)


def tcg_gate_1(s):
    """T+2 s. Closed claws, first motes, and an Orion on the approach line."""
    gate_sky(s)
    body(s, (0.93, 0.93), 0.3, 420, "Europa", (-0.75, -0.3, 0.55), power=0.55)
    gate, parts, lenses, _ = hypergate(2)
    briefing.place(s, gate, parts, (-0.56, -1, 0.24), 0, (0.565, 0.565), 0.66, 40)
    charge(gate, lenses, 0.62, 9)
    craft(s, "kite", (-6, 15, 6.4), -7, (0.27, 0.205), 0.3, -26, 6, AMBER, 0.42, 26)
    gate_light(s, 5)


def tcg_gate_2(s):
    """T+6 s. All eighteen lenses feed the center as GATE_FLR ignites."""
    gate_sky(s, 32)
    gate, parts, lenses, _ = hypergate(5.98)
    briefing.place(s, gate, parts, (-0.3, -1, 0.14), 0, (0.5, 0.5), 1.05, 10)
    charge(gate, lenses, 1.0, 44)
    size = gate.matrix_world.to_scale().x
    flare(gate.matrix_world.translation + Vector((0, -size * 15, 0)), size * 44, 13)
    gate_light(s, 2.6)


def tcg_gate_3(s):
    """T+13.75 s. The field is full and all six claws are home on three free pylons."""
    gate_sky(s, 33)
    gate, parts, _, iris = hypergate(13.75)
    briefing.place(s, gate, parts, (-0.22, -1, 0.1), 0, (0.5, 0.505), 0.69, 0)
    vortex(gate, iris, 1.7, 0.34)
    size, heart = gate.matrix_world.to_scale().x, gate.matrix_world.translation
    deep = gate.matrix_world @ Vector((0, 13, 0))
    billboard([(deep, size * 21, size * 21)], sprite("Throat", (0.42, 0.5, 1), 1.5, 0, 3))
    billboard([(deep + Vector((0, -size, 0)), size * 7, size * 7)], sprite("Throat core", (0.85, 0.9, 1), 5, 0.4, 3))
    data = bpy.data.lights.new("Field light", "AREA")
    data.shape, data.size, data.energy, data.color = "DISK", size * 48, 1500, (0.2, 0.42, 1)
    node = stage.item("Field light", data, s.collection)
    node.location = heart
    picture.look(node, heart + Vector((0, -20, 0)))
    craft(s, "kite", (-3, 17, 5), -5, (0.535, 0.4), 0.13, -30, 6, AMBER, 0.42, 30)
    gate_light(s, 5.5)


def around(g, angle, radius, along):
    """Texture position on a cylinder, continuous through a full turn."""
    n = g.node("CombineXYZ")
    g.wire(n.inputs[0], g.op("MULTIPLY", g.op("COSINE", angle, 0), radius))
    g.wire(n.inputs[1], g.op("MULTIPLY", g.op("SINE", angle, 0), radius))
    g.wire(n.inputs[2], along)
    return n.outputs[0]


def tcg_gate_4(s):
    """HYPER1.SEN. Chase view inside two counter-moving light tubes."""
    s.world = bpy.data.worlds.new("Tube fill")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.003, 0.012, 1)
    s.camera.data.lens = 34
    eye = s.camera.location
    axis = Vector((0.015, 1, 0.03)).normalized()

    def tube(radius, seed, kind, power):
        bpy.ops.mesh.primitive_cylinder_add(vertices=256, radius=radius, depth=900, end_fill_type="NOTHING")
        obj = bpy.context.object
        obj.rotation_mode = "QUATERNION"
        obj.rotation_quaternion = axis.to_track_quat("Z", "Y")
        obj.location = eye + axis * 440 + Vector((0.6, 0, 1.6))
        bpy.ops.object.shade_smooth()
        obj.visible_shadow = False
        mat = bpy.data.materials.new(kind)
        obj.data.materials.append(mat)
        g = Shader(mat)
        axes = g.node("SeparateXYZ")
        g.wire(axes.inputs[0], g.node("TexCoord").outputs["Object"])
        angle = g.op("ARCTAN2", axes.outputs["Y"], axes.outputs["X"])
        z = axes.outputs["Z"]
        near = g.op("DIVIDE", g.op("ADD", z, 440), 900)
        if kind == "Star streaks":
            cell = g.node("TexVoronoi")
            cell.inputs["Scale"].default_value = 1
            g.wire(cell.inputs["Vector"], around(g, angle, 74 / tau, g.op("MULTIPLY", z, 0.021)))
            dash = g.ramp(cell.outputs["Distance"], [(0, (1, 1, 1)), (0.18, (0.3, 0.3, 0.3)), (0.33, (0, 0, 0))])
            hue = g.node("SeparateRGB")
            g.wire(hue.inputs[0], cell.outputs["Color"])
            tint = g.ramp(hue.outputs[0], [(0, (0.1, 0.42, 1.4)), (0.45, (0.25, 0.85, 1.6)), (0.78, (0.4, 0.2, 1.6))])
            color = g.blend("MULTIPLY", dash, tint)
        else:
            # Winding filaments follow the original low-amplitude wave sheets.
            wave = g.op("SINE", g.op("ADD", g.op("MULTIPLY", z, 0.05), seed), 0)
            turn = g.op("ADD", angle, g.op("ADD", g.op("MULTIPLY", wave, 0.29), g.op("MULTIPLY", z, 0.0063)))
            wind = around(g, turn, 6 / tau, g.op("MULTIPLY", z, 0.008))
            rough = g.noise(wind, 1.5, 6, 0.55, 0.7)
            line = g.node("Math")
            line.operation = "ABSOLUTE"
            g.wire(line.inputs[0], g.op("SUBTRACT", rough, 0.5))
            thread = g.ramp(line.outputs[0], [(0, (0.5, 0.9, 2.4)), (0.012, (0.05, 0.14, 1.1)), (0.05, (0.03, 0.012, 0.19)), (0.17, (0, 0, 0))])
            haze = g.ramp(g.noise(wind, 1.1, 8, 0.6, 0.6), [(0.42, (0, 0, 0)), (0.7, (0.02, 0.013, 0.095))])
            color = g.blend("ADD", thread, haze)
        fade = g.ramp(near, [(0.0, (0.16, 0.16, 0.16)), (0.06, (0.8, 0.8, 0.8)), (0.3, (1.1, 1.1, 1.1)), (0.6, (0.5, 0.5, 0.5)), (0.85, (0, 0, 0))])
        additive(g, g.blend("MULTIPLY", color, fade), power)

    tube(17, 0.4, "Star streaks", 1.3)
    tube(21, 1.9, "Phase filaments", 0.5)
    tube(25, 4.1, "Phase filaments", 0.3)
    end = eye + axis * 700 + Vector((0.6, 0, 1.6))
    billboard([(end, 190, 190)], sprite("Tunnel haze", (0.12, 0.2, 1), 0.75, 0, 2.6))
    billboard([(end - axis * 20, 130, 130)], sprite("Tunnel mouth", (0.55, 0.74, 1), 16, 0.2, 4))
    craft(s, "kite", (-1.4, 17, 4.3), -9, (0.5, 0.41), 0.37, -30, 5.5, AMBER, 0.42, 30)
    data = bpy.data.lights.new("Mouth light", "AREA")
    data.shape, data.size, data.energy, data.color = "DISK", 14, 9000, (0.36, 0.55, 1)
    node = stage.item("Mouth light", data, s.collection)
    node.location = eye + axis * 78 + Vector((0, 0, 9))
    picture.look(node, eye + axis * 44)
    spot(s, eye + Vector((-14, 22, 14)), eye + axis * 44, (0.55, 0.6, 1), 16000, 9)
    spot(s, eye + Vector((12, 10, -10)), eye + axis * 44, (0.4, 0.6, 1), 6000, 8)


# --------------------------------------------------------------------------- cinematic 3
JOVIAN = (-0.72, -0.42, 0.38)


def departure_1(s):
    """Launch bay with its segmented doors parting on Jupiter."""
    s.camera.data.lens = 40
    s.camera.location = (-3.4, -74, 4.2)
    s.camera.rotation_euler = (radians(88), 0, radians(-2.5))
    bpy.context.view_layer.update()
    sky(s, [], 41, 0.8, (0.01, 0.011, 0.013))
    target = Vector((0, 260, 26))
    span = 36 / 40 * 334
    # The body helper frames by the level camera, so place this one directly.
    s.camera.rotation_euler = (radians(90), 0, 0)
    bpy.context.view_layer.update()
    body(s, (0.5 + (target.x + 3.4) / span, 0.52), 0.42, 260, "Jupiter", (-0.8, -0.35, 0.3), power=0.8)
    s.camera.rotation_euler = (radians(88), 0, radians(-2.5))
    k = Slip(909)

    def frame(y, w, h, low=-7.0):
        c = 4.4
        return [(-w, y, low + c), (-w + c, y, low), (w - c, y, low), (w, y, low + c), (w, y, h - c), (w - c, y, h), (-w + c, y, h), (-w, y, h - c)]

    length = 22
    k.group = "Bay shell"
    for y in range(-80, 24, 8):
        a, b = frame(y, 18, 15), frame(y + 8, 18, 15)
        middle = Vector((0, y + 4, 4))
        for i in range(8):
            j = (i + 1) % 8
            finish = "Deck" if i == 1 else "Bay blue" if i in (3, 7) else "Slate"
            quad = [a[i], a[j], b[j], b[i]]
            k.outward(quad, middle)
            quad.reverse()  # face the interior
            k.raw(finish, quad, [(0, 1, 2, 3)])
            k.armour(finish, *quad, 2.6, 0.12 if i == 1 else 0.3, "Slate" if i != 1 else None)
        rib, inner = frame(y, 18.1, 15.1, -7.1), frame(y, 16.6, 13.7, -6.9)
        for i in range(8):
            j = (i + 1) % 8
            if i == 1:
                continue
            quad = [rib[i], rib[j], inner[j], inner[i]]
            k.loft("Pale" if y % 16 else "Casting", [[(x, yy + e, z) for x, yy, z in quad] for e in (-0.7, 0.7)], 0.08)
        for sgn in (-1, 1):
            k.box("White strip", (sgn * 17.3, y + 4, 9.2), (0.16, 4.8, 0.3))
            k.box("Sodium", (sgn * 13.4, y + 4, -6.75), (0.24, 1.0, 0.1))
            k.box("Hazard", (sgn * 11.6, y + 4, -6.83), (0.3, 6.6, 0.06))
        k.box("White strip", (0, y + 4, 14.4), (3.4, 0.7, 0.16))
        k.box("Hazard", (0, y + 2.2, -6.83), (0.34, 3.4, 0.05))
    k.group = "Side plant"
    for sgn in (-1, 1):
        for y in (-52, -36, -20, -4, 12):
            x = sgn * 15.2
            k.clad("Casting", [[(x - 1.6, y - 2.6, z), (x + 1.6, y - 2.6, z), (x + 1.6, y + 2.6, z), (x - 1.6, y + 2.6, z)] for z in (-7, -3.4)], 1.0, 0.15, "Slate")
            k.lathe("Pale", (x, y + 4.4, -4.6), "z", [(-2.4, 0.9), (2, 0.9), (2.5, 0.5)], 24, 0.05, False)
            k.box("Sodium", (x - sgn * 1.75, y, -4.2), (0.1, 1.6, 0.24))
        k.beam("Copper", (sgn * 16.6, -80, 5.8), (sgn * 16.6, length, 5.8), 0.6, 0.6, 0.1)
        k.beam("Slate", (sgn * 16.4, -80, 7.0), (sgn * 16.4, length, 7.0), 0.9, 0.5, 0.1)
    # Interlocked door leaves, four tenths open. Teeth meet on the center line.
    k.group = "Launch doors"
    opened = 7.6
    for sgn in (-1, 1):
        for i in range(6):
            z0, z1 = -7 + i * 3.7, -7 + (i + 1) * 3.7 - 0.12
            tooth = 0.9 if (i % 2 == 0) == (sgn > 0) else -0.9
            x0, x1 = sgn * (opened - tooth), sgn * 20
            leaf = [[(x, 22.4, z0), (x, 24, z0), (x, 24, z1), (x, 22.4, z1)] for x in (x0, x1)]
            k.clad("Casting", leaf, 1.9, 0.2, "Pale")
            for n in range(5):
                edge = x0 - sgn * 0.02
                k.beam("Hazard" if n % 2 else "Void", (edge, 22.2, z0 + 0.35 + n * 0.62), (edge + sgn * 1.3, 22.2, z0 + 0.35 + n * 0.62 + 0.62), 0.5, 0.18)
        k.beam("Sodium", (sgn * 8.8, 21.9, 14.0), (sgn * 15, 21.9, 14.0), 0.3, 0.3)
        k.drum("Sodium", (sgn * 16, 21.4, 12.2), 0.55, 0.6, "y")
    realize(k)
    root, meshes = briefing.model("kite")
    root.rotation_mode = "XYZ"
    root.rotation_euler = (radians(3), 0, pi)
    root.location = (-0.6, -36, -0.6)
    root.scale = (1.0,) * 3
    for anchor in list(root.children):
        if anchor.name.startswith("anchor.exhaust"):
            jet(anchor, (0, -0.1, 0), 2.4, 0.36, *AMBER, 26)
    for y in (-60, -36, -12, 12):
        spot(s, (0, y, 14), (0, y, -7), (0.82, 0.92, 1), 620, 5)
    spot(s, (-14, -30, 9), (0, -22, -2), (1, 0.7, 0.4), 700, 3)
    spot(s, (6, 60, 18), (0, -20, -4), (1, 0.86, 0.7), 15000, 9)
    spot(s, (0, -70, 10), (0, -24, 0), (0.6, 0.75, 1), 700, 6)


def lens_world(s):
    s.camera.data.clip_end = 2000


def station_at(s, view, roll, xy, width, depth):
    root, meshes = starbase()
    return briefing.place(s, root, meshes, view, roll, xy, width, depth)


def departure_2(s):
    """Bow-on as the Orion drops clear of the keel bay between the docking towers."""
    lens_world(s)
    sky(s, [((0.85, 0.2), 0.5, (0.01, 0.012, 0.03), (0.003, 0.004, 0.012), 1)], 43, 1.5, (0.03, 0.033, 0.042))
    base = station_at(s, (0.36, -0.86, -0.72), 4, (0.53, 0.7), 1.5, 62)
    size = base.matrix_world.to_scale().x
    bay = base.matrix_world @ Vector((0, 0, -21.5))
    billboard([(bay, size * 19, size * 19)], sprite("Bay glow", (1, 0.5, 0.16), 0.75, 0, 2.6))
    craft(s, "kite", (9, -14, 5), -9, (0.43, 0.285), 0.43, -22, 7, AMBER, 0.42, 26)
    key(s, (-0.6, -0.72, 0.3), (1, 0.93, 0.83), 4.6)
    key(s, (0.8, 0.2, -0.6), (0.85, 0.42, 0.2), 0.75, 12)


def departure_3(s):
    """The pan rises past the towers with Jupiter and Europa behind."""
    lens_world(s)
    sky(s, [], 44, 1.5, (0.024, 0.024, 0.03))
    body(s, (0.23, 0.6), 0.74, 900, "Jupiter", JOVIAN, tilt=(0.12, -0.34, 0.5), power=0.7)
    body(s, (0.72, 0.9), 0.066, 700, "Europa", JOVIAN, power=0.95)
    station_at(s, (0.42, -1, 0.3), -5, (0.6, 0.52), 1.0, 60)
    craft(s, "kite", (-12, 13, 8), -14, (0.23, 0.2), 0.27, -20, 7, AMBER, 0.42, 26)
    key(s, (-0.78, -0.5, 0.4), (1, 0.92, 0.8), 4.8)
    key(s, (0.6, 0.4, 0.3), (0.5, 0.62, 1), 0.4, 10)


def departure_4(s):
    """Full burn outbound. The gate that ends the Sol career is a far blue ring."""
    lens_world(s)
    sky(s, [((0.72, 0.7), 0.5, (0.014, 0.009, 0.036), (0.004, 0.003, 0.013), 1), ((0.05, 0.1), 0.45, (0.024, 0.009, 0.005), (0.006, 0.002, 0.002), 1)], 45, 1.6, (0.03, 0.032, 0.044))
    body(s, (0.02, 0.98), 0.44, 700, "Jupiter", (-0.1, -0.7, 0.55), tilt=(0.2, -0.4, 1), power=0.6)
    gate, parts, _, iris = hypergate(30)
    briefing.place(s, gate, parts, (-0.12, -1, 0.05), 0, (0.71, 0.655), 0.062, 200)
    vortex(gate, iris, 1.5, 0.2)
    billboard([(gate.matrix_world.translation, 9, 9)], sprite("Gate glint", (0.4, 0.6, 1), 3, 0.5, 9))
    craft(s, "kite", (-7.4, 14, 5), -13, (0.44, 0.44), 0.6, -20, 11, AMBER, 0.5, 34)
    key(s, (-0.5, -0.45, 0.85), (1, 0.93, 0.86), 6.5)
    key(s, (0.85, 0.5, 0.2), (0.35, 0.5, 1), 1.6, 6)


SHOTS = {
    "intro_shot1": "4:3",
    "intro_shot2": "4:3",
    "intro_shot3": "4:3",
    "intro_shot4": "4:3",
    "intro_hero_16x9": "16:9",
    **{f"tcg_gate_{i}": "4:3" for i in range(1, 5)},
    **{f"departure_{i}": "4:3" for i in range(1, 5)},
}
EXPOSURE = {"tcg_gate_4": -0.95, "departure_1": -0.35, "intro_shot2": -0.35}


def scene_main(name, draft):
    if bpy.app.version[:2] != (3, 3) or not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use Blender 3.3 with -b --factory-startup")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    wide = SHOTS[name] == "16:9"
    # Stage every shot in the centered 4:3 frame, then open the sensor for 16:9.
    stage.settings(scene, 2880, 6 if draft else SAMPLES, "OPTIX")
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_auto_tile = False
    scene.cycles.max_bounces = 6
    scene.cycles.transparent_max_bounces = 96
    scene.view_settings.exposure = EXPOSURE.get(name, -0.45)
    camera = scene.camera
    camera.location = (0, -74, 0)
    camera.data.lens, camera.data.shift_y, camera.data.clip_end = 67, 0, 2000
    camera.data.clip_start = 0.05
    bpy.context.view_layer.update()
    globals()["intro_shot1" if wide else name](scene)
    if wide:
        camera.data.sensor_width = 48
        scene.render.resolution_x = 3840
    scene.render.resolution_percentage = 33 if draft else 100
    scene.render.filepath = str(LOCAL / ("draft" if draft else "raw") / f"{name}.png")
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(name)


def export(name):
    """Re-encode RGB pixels alone. Blender writes scene paths into text chunks."""
    from PIL import Image

    PACK.mkdir(parents=True, exist_ok=True)
    with Image.open(LOCAL / "raw" / f"{name}.png") as raw:
        clean = Image.frombytes("RGB", raw.size, raw.convert("RGB").tobytes())
    clean.save(PACK / f"{name}.png", optimize=True)


def host_main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("shots", nargs="+", choices=["all", *SHOTS])
    parser.add_argument("--draft", action="store_true", help="one-third size and six samples, kept local")
    args = parser.parse_args()
    from tools.probe import blender_path

    for name in SHOTS if "all" in args.shots else args.shots:
        command = [str(blender_path()), "-b", "--factory-startup", "--python-exit-code", "1", "-P", __file__, "--", name]
        log = LOCAL / "logs" / f"{name}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("w", encoding="utf-8") as stream:
            result = subprocess.run(command + ["--draft"] * args.draft, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            sys.exit(f"{name} failed, see {log.relative_to(ROOT)}")
        if not args.draft:
            export(name)
        print(name, flush=True)


if __name__ == "__main__":
    if bpy and "--" in sys.argv:
        rest = sys.argv[sys.argv.index("--") + 1 :]
        scene_main(rest[0], "--draft" in rest)
    else:
        host_main()
