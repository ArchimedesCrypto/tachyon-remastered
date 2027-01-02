"""Run python -m tools.studio.ocf_industrial_stations stock|build|compare|sheet [study ...].

Only local bounds and placement transforms cross into the CAD builder.
Decoded imagery stays in the private review directory.
"""

from contextlib import contextmanager
from pathlib import Path
import sys
from math import tau
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import ocf_bora_fleet as mounts  # noqa: E402
from tools.studio import library, ocf_probe as probe, ocf_starbases_b as base  # noqa: E402
from tools.studio.ocf_starbases_b import STEEL, DARK, FACIA, TRIM, PAINT, PRIVATE  # noqa: E402
from tools.studio.parts import Kit  # noqa: E402

STATIONS = {
    "medical_facility": "MEDICAL1",
    "orbital_shipyard": "SHIPYRD1",
    "cassitor_station": "CASSTAT",
    "starbase_tower": "SPSTATN",
    "minelayer_vessel": "GENMINEL",
}


@contextmanager
def pavement(kit, active=True, bay=False):
    """Keep the existing closed loft and isolate its UV chart from other Ink."""
    group = kit.group
    if active:
        kit.group = "Bay pavement" if bay else "Platform pavement"
    try:
        yield
    finally:
        kit.group = group


def deck_mask(bay):
    """Integrate the union of measured L strokes over each pixel in linear light."""
    # Chart centre, then left/right X, aft/forward Z, widths and arm spans.
    if bay:
        cx, cz = -0.011, -42.1133
        xs, zs = (82.134,), (130.156,)
        side_x, side_z = (135.578,), (2.546,)
        width, depth, length, reach = 16.445, 13.155, 60.297, 42.097
        bw, bd, bl, br = 13.704, 5.262, 43.852, 31.489
    else:
        cx = cz = 0
        xs, zs = (23.30145, 23.21289), (48.07741, 47.73254)
        side_x, side_z = (48.3249, 48.1412), (1.2418, 1.2329)
    # Ink has a black gutter around each chart. Supersample the thin joined
    # strokes before sRGB encoding, so partial pixels retain their light.
    span = 768 if bay else 384
    axis = ((np.arange(2048) + 0.5) / 2048 - 0.5) * span
    x = axis[None, :] - cx
    z = -axis[:, None] - cz
    if not bay:
        width = bw = np.where(x < 0, 6.67291, 6.64756)
        depth = np.where(z < 0, 6.41583, 6.36981)
        reach, bd, bl, br = depth * 3.2, depth * 0.4, bw * 3, depth * 2.4
    ax = np.where(x < 0, xs[0], xs[-1]) + width / 2
    az = np.where(z < 0, zs[0], zs[-1]) + depth / 2
    bx = np.where(x < 0, side_x[0], side_x[-1]) + bw / 2
    bz = np.where(z < 0, side_z[0], side_z[-1]) + bd / 2
    x, z = abs(x), abs(z)
    outer = (x <= ax) & (z <= az) & (z >= az - reach)
    if bay:
        outer &= x >= ax - length
    outer &= (x >= ax - width) | (z >= az - depth)
    side = (x <= bx) & (x >= bx - bl) & (z <= br)
    side &= (x >= bx - bw) | (z <= bz)
    return (outer | side).reshape(512, 4, 512, 4).mean(axis=(1, 3))


def paint_decks(parts, reference, *, amber=False):
    """Project both LODs through the same near calibration as the bridge."""
    import bpy
    from tools.studio.finishes import texture

    platforms = [
        p for p in parts.values() if "ILPLTFRM" in p["key"] or "BPLTFRM1" in p["key"]
    ]
    bays = [p for p in parts.values() if "ILANDBAY" in p["key"]]
    if not platforms:
        return
    ref = reference.reshape(-1, 3)
    points = np.array(
        [
            v.co[:]
            for obj in bpy.data.collections["near"].objects
            for v in obj.data.vertices
        ]
    )[:, [0, 2, 1]] * [1, 1, -1]
    scale = np.ptp(ref, axis=0) / np.ptp(points, axis=0)
    offset = ref.min(0) - points.min(0) * scale
    masks = [deck_mask(False)]
    if bays:
        masks.append(deck_mask(True))
    tint = (0.95, 0.46, 0.008) if amber else (0.018, 0.95, 0.012)
    light = np.vstack(masks)[:, :, None] * tint
    srgb = np.where(
        light <= 0.0031308, light * 12.92, 1.055 * light ** (1 / 2.4) - 0.055
    )
    tree = bpy.data.materials[DARK].node_tree
    shader = tree.nodes["Principled BSDF"]
    lamp = tree.nodes.new("ShaderNodeTexImage")
    lamp.location = (-600, -360)
    lamp.image = texture("Landing guidance", srgb)
    tree.links.new(lamp.outputs[0], shader.inputs["Emission"])
    shader.inputs["Emission Strength"].default_value = 1
    # Preserve the existing metal finish in the corner reserved for non-deck UVs.
    wear = np.full((64 * len(masks), 64, 3), [1.0, 0.7, 0.0])
    wear[:8, :8, 1] = shader.inputs["Roughness"].default_value
    wear[:8, :8, 2] = shader.inputs["Metallic"].default_value
    mr = tree.nodes.new("ShaderNodeTexImage")
    mr.location = (-850, -50)
    mr.image = texture("Pavement MR", wear, color=False)
    split = tree.nodes.new("ShaderNodeSeparateColor")
    split.location = (-430, -50)
    tree.links.new(mr.outputs[0], split.inputs[0])
    tree.links.new(split.outputs[1], shader.inputs["Roughness"])
    tree.links.new(split.outputs[2], shader.inputs["Metallic"])

    for level in ("near", "far"):
        for obj in bpy.data.collections[level].objects:
            if obj.active_material.name != DARK:
                continue
            mesh = obj.data
            uv = mesh.uv_layers.active.data
            for loop in uv:
                loop.uv = (0.0625, 0.0625 / len(masks))
            bay = obj.name.startswith("Bay pavement")
            if not bay and not obj.name.startswith("Platform pavement"):
                continue
            frames = bays if bay else platforms
            count = 0
            for face in mesh.polygons:
                center = np.array(face.center[:])[[0, 2, 1]] * [160, 160, -160]
                part = min(frames, key=lambda p: np.linalg.norm(p["origin"] - center))
                normal = np.array(face.normal[:])[[0, 2, 1]] * [1, 1, -1]
                if normal @ part["matrix"][:, 1] < 0.999:
                    continue
                count += 1
                for j in face.loop_indices:
                    v = mesh.vertices[mesh.loops[j].vertex_index].co
                    point = np.array([v.x, v.z, -v.y]) * scale + offset
                    x, _, z = np.linalg.solve(part["matrix"], point - part["origin"])
                    span = 768 if bay else 384
                    uv[j].uv = (0.5 + x / span, (bay + 0.5 - z / span) / len(masks))
            if count != len(frames):
                raise ValueError((obj.name, count, len(frames)))


def measure(parts):
    for part in parts.values():
        if part["key"].startswith("GML") and mounts.live(part):
            continue
        # Restrict the dimensional survey to visible components.
        t = probe.triangles(
            {"module": dict(part, matrix=np.eye(3), origin=np.zeros(3))}
        )
        if t.size:
            yield (
                part["key"].split(".")[0],
                part["origin"],
                part["matrix"],
                t.min((0, 1)),
                t.max((0, 1)),
            )


def build(measurements, fine, scale):
    k = Industrial(fine)
    k.scale = scale
    k.colony = False
    k.array = False
    for key, k.origin, k.matrix, lo, hi in measurements:
        k.group = key
        k.enamel = "Vermilion" if key.startswith("MED") else "Ochre"
        if key.startswith("GML"):
            k.ship(key[3:], lo, hi)
        elif key.startswith("HSL") or key == "SPSPLOGO":
            k.patrol(key[3:], lo, hi)
        else:
            for prefix in ("MED", "SP3", "CASS_", "CASS-"):
                key = key.removeprefix(prefix)
            if key.startswith(("B", "CJOINT")) and not key.startswith(
                ("BEACN", "BMEDICAL")
            ):
                key = "I" + key[1:]
            k.works(key, lo, hi)
    return k


class Industrial(base.Station):
    def raw(self, finish, vertices, faces, bevel=0):
        points = np.asarray(vertices) @ self.matrix.T + self.origin
        Kit.raw(
            self,
            "Brass" if finish == PAINT else finish,
            (points[:, [0, 2, 1]] * [1, -1, 1] / self.scale).tolist(),
            faces,
        )

    def works(self, key, lo, hi):
        if key in ("ILPLTFRM", "IPLTFRM1"):
            with pavement(self, not self.fine):
                self.square(STEEL if self.fine else DARK, [(0, 176), (32, 148)])
            for x in (-1, 1):
                for z in (-1, 1):
                    self.box(self.enamel, (x * 173, 9, z * 173), (65, 18, 65))
            if self.fine:
                with pavement(self):
                    self.turn(DARK, [(31, 142), (33, 142)], 16)
                self.turn(
                    TRIM, [(33, 111), (34, 111), (34, 106), (33, 106)], 16, loop=True
                )
        elif key == "INODE3":
            self.loft(
                FACIA,
                [
                    [(-w, y, -101), (w, y, -101), (w, y, 104), (-w, y, 104)]
                    for y, w in [(0, 95), (95, 76)]
                ],
            )
            self.box(STEEL, (0, 19, 10), (270, 38, 94))
            if self.fine:
                for z in range(-80, 95, 27):
                    self.box(PAINT, (0, 95, z), (137, 3, 17))
                self.box("Glass", (0, 68, 105), (146, 13, 3))
        elif key == "IGENTOP":
            self.box(STEEL, (0, -75, 0), (272, 150, 254))
            self.loft(
                FACIA,
                [
                    [(-w, y, -d), (w, y, -d), (w, y, d), (-w, y, d)]
                    for y, w, d in [(0, 136, 174), (180, 136, 97), (236, 74, 71)]
                ],
            )
            for x in [-54, 54]:
                self.box(self.enamel, (x, 242, 5), (41, 40, 102))
            self.box(DARK, (0, 27, 177), (54, 54, 110))
        elif key == "ITURRET":
            self.turn(PAINT, [(0, 74), (41, 33)], 8, angle=tau / 16)
        elif key == "BMEDICAL":
            self.box(STEEL, (0, 69, 0), (211, 122, 500))
            for z in (-86, 86):
                self.loft(
                    FACIA,
                    [
                        [
                            (-w, y, z - 68),
                            (w, y, z - 68),
                            (w, y, z + 68),
                            (-w, y, z + 68),
                        ]
                        for y, w in [(9, 200), (130, 155)]
                    ],
                )
                if self.fine:
                    self.box(PAINT, (0, 130, z), (292, 4, 106))
                    for x in range(-117, 120, 26):
                        self.box(DARK, (x, 133, z), (14, 4, 77))
        elif key == "IDOMESHL":
            self.module(key, lo, hi)
            self.turn(PAINT, [(-30, 393), (35, 370)], 10)
        elif key == "INODE2":
            self.square(STEEL, [(0, 159), (65, 210), (137, 220), (175, 127)])
            self.turn(PAINT, [(174, 130), (302, 69), (332, 31)])
        elif key == "GENCAP":
            self.turn(STEEL, [(-310, 127), (-206, 193), (-138, 177)], 8, (0, 0, -20))
        elif key == "IRESRCH":
            self.box(FACIA, (64, 32, 0), (417, 299, 418))
            self.box(STEEL, (-115, -144, 0), (633, 109, 436))
            self.box(TRIM, (102, -120, 16), (116, 153, 470))
            self.box(STEEL, (0, 71, -240), (210, 85, 104))
            self.box(STEEL, (118, -46, -192), (139, 73, 75))
            self.box(FACIA, (15, -106, 243), (112, 186, 57))
            self.box(PAINT, (-115, 219, 165), (117, 76, 276))
            self.box(PAINT, (-180, 194, -132), (136, 32, 160))
            self.box(DARK, (-354, -77, 0), (455, 32, 272))
            self.box(PAINT, (-130, 166, 0), (156, 183, 143))
            self.box(STEEL, (0, 3, -270), (410, 52, 224))
            self.box(PAINT, (0, 109, 236), (180, 89, 102))
            for s in (-1, 1):
                self.box("Drive", (0, 142, s * 209), (376, 12, 10))
                self.box("Signal", (-178, 266, s * 119), (10, 63, 10))
            if self.fine:
                for i in range(-180, 181, 24):
                    self.box(TRIM, (i, 31, -288), (8, 5, 152))
                for y in range(-90, 126, 39):
                    self.box("Glass", (274, y, 0), (5, 11, 408))
        elif key == "MEDLOGO":
            self.box("Signal", (0, 0, 0), (89, 24, 4))
            self.box("Signal", (0, 0, 0), (24, 91, 4))
        else:
            self.module(key, lo, hi)

    def patrol(self, key, lo, hi):
        from tools.studio.ocf_starbases_a import sol

        if key.startswith("ASQR"):
            h = hi[1]
            for sign in (-1, 1):
                for axis in (0, 2):
                    p = [0, 0, 0]
                    d = [hi[0] - lo[0], 2 * h, hi[2] - lo[2]]
                    p[axis] = lo[axis] + 78 if axis == 0 else hi[axis] - 83
                    d[axis] = 156 if axis == 0 else 166
                    if sign == 1:
                        self.box(FACIA if axis else STEEL, p, d)
                    if self.fine or sign == 1:
                        for i, m in enumerate(
                            ["Glass", PAINT, "Drive", DARK, TRIM]
                            if self.fine
                            else ["Glass"]
                        ):
                            self.box(
                                m,
                                [p[0], sign * h * (0.68 - 0.12 * i), p[2]],
                                np.array(d) * [1.01, 0.028 if i != 2 else 0.009, 1.01],
                            )
                    if self.fine:
                        for j in range(-4, 5):
                            q = p.copy()
                            q[2 - axis] = j * 58
                            q[1] = sign * h
                            dims = [144, 6, 49] if axis == 0 else [49, 6, 150]
                            self.box(PAINT, q, dims)
                            q[1] += sign * 4
                            self.box(DARK, q, np.array(dims) * [0.73, 0.5, 0.72])
            self.box(self.enamel, (-196, h, 191), (60, 6, 57))
            self.box("Drive", (-197, h, 191), (46, 8, 44))
        elif key in ("ANODE", "AHUBC"):
            sol(self, "AGT" + key)
        elif key == "ARING":
            self.beam(STEEL, (0, -84, 86), (0, -31, 47), 414, 71)
            self.beam(PAINT, (0, -39, 49), (0, 74, -95), 94, 89)
        elif key == "AARM":
            self.loft(
                STEEL,
                [
                    [(-w, y, z), (w, y, z), (w, 45, z), (-w, 45, z)]
                    for z, w, y in [
                        (-90, 29, 16),
                        (34, 37, -9),
                        (65, 37, -45),
                        (90, 37, -45),
                    ]
                ],
            )
        else:
            self.works(key, lo, hi)

    def ship(self, key, lo, hi):
        if key.startswith("MINELAYERMID"):
            self.loft(
                STEEL,
                [
                    [
                        (x, y, z)
                        for x, y in [
                            (-46, -8),
                            (-35, -24),
                            (0, -31),
                            (35, -24),
                            (46, -8),
                            (46, 9),
                            (35, 27),
                            (0, 34),
                            (-35, 27),
                            (-46, 9),
                        ]
                    ]
                    for z in (-40, 40)
                ],
            )
            for s in (-1, 1):
                self.box(DARK, (s * 45, 0, 0), (6, 20, 80))
                self.box(self.enamel, (0, 3 + s * 29, 0), (14, 9, 80))
                self.box(FACIA, (0, 3 + s * 34, 0), (14, 11, 53))
                if self.fine:
                    for j in range(-30, 31, 15):
                        self.box(PAINT, (s * 48, 0, j), (1, 18, 12))
                        self.box("Signal", (s * 48.6, 0, j), (0.5, 2, 8))
                    for t in (-1, 1):
                        for j in (-26, 0, 26):
                            self.beam(
                                FACIA,
                                (s * 9, 2 + t * 30, j),
                                (s * 34, 2 + t * 25, j),
                                3,
                                21,
                            )
                    self.box(TRIM, (0, 3 + s * 40, 0), (9, 1, 43))
        elif key == "MINELAYERHEAD":
            for s in (-1, 1):
                self.loft(
                    FACIA,
                    [
                        [
                            (-w, 3 + s * a, z),
                            (w, 3 + s * a, z),
                            (w - 4, 3 + s * b, z),
                            (4 - w, 3 + s * b, z),
                        ]
                        for z, w, a, b in [
                            (-31, 39, 0, 28),
                            (26, 39, 4, 25),
                            (59, 31, 11, 15),
                        ]
                    ],
                )
                self.box("Glass", (s * 38, 3, 0), (3, 11, 41))
                self.box("Drive", (s * 24, 16, 59), (9, 2, 2))
        elif key == "MINELAYERENGINE":
            self.box(DARK, (0, 0, -5), (24, 57, 81))
            for s in (-1, 1):
                for t in (-1, 1):
                    self.box(PAINT, (s * 20, t * 22, -3), (23, 19, 77))
                    self.drum(STEEL, (s * 20, t * 22, -40), 9, 12, axis="z")
                    self.drum("Drive", (s * 20, t * 22, -46), 7, 1, axis="z")
        elif key == "FRIGATETOWER":
            self.turn(TRIM, [(-9, 1.7), (3, 1.1), (12, 0.25)], 4)
            self.box(PAINT, (0, 4, 0), (14, 0.9, 1))
            self.box("Signal", (0, 11, 0), (1, 2, 1))
        else:
            self.box(DARK, (lo + hi) / 2, hi - lo)


def dress(materials, name):
    # Reuse the panel shader, with brass cladding and separate safety enamel.
    palettes = {
        "medical_facility": "mystery_starbase",
        "orbital_shipyard": "frontier_starbase",
        "cassitor_station": "singularity_array",
        "starbase_tower": "colony_station",
        "minelayer_vessel": "frontier_starbase",
    }
    # Medical shares the red beacon palette, with just one lamp circuit.
    base.dress(
        dict(materials, Lagoon=materials["Brass"], Amber=materials["Signal"]),
        palettes[name],
    )

    # Blender 3.3's glTF writer loses the packed freight_paint channels
    # through SeparateRGB. Use the same Separate Color path as the panels.
    enamel = "Vermilion" if name == "medical_facility" else "Ochre"
    tree = materials[enamel].node_tree
    shader = tree.nodes["Principled BSDF"]
    old = shader.inputs["Metallic"].links[0].from_node
    split = tree.nodes.new("ShaderNodeSeparateColor")
    split.location = old.location
    tree.links.new(old.inputs[0].links[0].from_socket, split.inputs[0])
    tree.links.new(split.outputs[1], shader.inputs["Roughness"])
    tree.links.new(split.outputs[2], shader.inputs["Metallic"])
    tree.nodes.remove(old)


def render_plates(scene, reference, out):
    base.render(scene, out / "review.png")
    for label, direction in [
        ("plan", (0, 1, 0)),
        ("front", (0, 0, 1)),
        ("side", (1, 0, 0)),
        ("aft", (0, 0, -1)),
        ("port", (-1, 0, 0)),
    ]:
        path = (
            out / "plan.png"
            if label == "plan"
            else PRIVATE / f"{out.parent.name}_{label}.png"
        )
        base.render(
            base.stage(reference, direction, 3840 if label == "plan" else 1920, 24),
            path,
        )


def finish_plates(out):
    from PIL import Image

    for stem in ("review", "plan"):
        base.clean_review(out / (stem + ".png"))
    for name, views in [
        ("sheet", ("review", "plan", "front", "side")),
        ("turnaround", ("front", "side", "aft", "port")),
    ]:
        plate = Image.new("RGB", (3840, 2160))
        for i, view in enumerate(views):
            path = (
                out / (view + ".png")
                if view in ("review", "plan")
                else PRIVATE / f"{out.parent.name}_{view}.png"
            )
            with Image.open(path) as image:
                plate.paste(
                    image.resize((1920, 1080), Image.Resampling.LANCZOS),
                    (1920 * (i % 2), 1080 * (i // 2)),
                )
        plate.save(out / (name + ".png"))


def hull(name, parts, fine, scale):
    kit = build(measure(parts), fine, scale)
    if name == "minelayer_vessel":
        # Preserve the r01 beam with lateral aerials on the centre
        # section. The removed generators sat one section forward.
        kit.group = "Navigation aerials"
        kit.origin, kit.matrix = np.zeros(3), np.eye(3)
        for sign, reach in ((-1, 40.026355), (1, 41.335082)):
            kit.lathe(
                STEEL, (0, 1, -12), "x",
                [(sign * 37, .55), (sign * reach, .12)], count=8, loop=False,
            )
        mounts.sockets(kit, parts, DARK, scale)
    return kit


def worker(name, action):
    import bpy
    from tools.studio import author

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    scale = spec["ocf_units_per_m"]
    with probe.retail() as entries:
        parts = mounts.assembly(entries, spec["reference"], textured=action == "stock")
    ref = probe.triangles(parts)
    if action in ("stock", "compare"):
        if action == "stock":
            probe.preview(parts)
        else:
            bpy.ops.wm.open_mainfile(
                filepath=str(out / "source.blend"), use_scripts=False
            )
            ref = ref / scale
        for key, direction in probe.VIEWS.items():
            base.render(
                base.stage(ref, direction, 960, 8),
                PRIVATE / f"{name}_{action}_{key}.png",
            )
        return
    author.make_source(
        spec,
        lambda fine: hull(name, parts, fine, scale),
        {m: 0.63 for m in spec["required_materials"]},
        lambda mats: dress(mats, name),
    )
    paint_decks(parts, ref, amber=name == "orbital_shipyard")
    base.station_glass(name)
    scene = base.stage(ref / scale, (0.87, 0.55, 0.48), 3840, 128)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))
    render_plates(scene, ref / scale, out)


def sheet():
    """Two rows per assembly, with matched cameras side by side."""
    from PIL import Image, ImageDraw, ImageFont

    board = Image.new("RGB", (4 * 960, len(STATIONS) * 1220), "#0a1420")
    draw = ImageDraw.Draw(board)
    font = ImageFont.load_default(size=28)
    for row, name in enumerate(STATIONS):
        for column, key in enumerate(probe.VIEWS):
            x = column % 2 * 1920
            y = row * 1220 + column // 2 * 610
            draw.text(
                (x + 22, y + 21),
                f"{name.replace('_', ' ').title()}  /  {key.upper()}",
                font=font,
                fill="#a5d8e6",
            )
            for index, (mode, label) in enumerate(
                [("stock", "Decoded reference"), ("compare", "4K remaster")]
            ):
                top = y + 70
                left = x + index * 960
                with Image.open(PRIVATE / f"{name}_{mode}_{key}.png") as frame:
                    board.paste(frame, (left, top))
                draw.text((left + 618, y + 21), label, font=font, fill="#ffffff")
    board.save(PRIVATE / "wave21h_industrial_stations_compare.png")


def main(action, *names):
    import subprocess
    from tools.probe import blender_path
    from tools.studio import scrub

    PRIVATE.mkdir(parents=True, exist_ok=True)
    if action == "sheet":
        return sheet()
    for name in names or STATIONS:
        if name not in STATIONS or action not in ("stock", "compare", "build"):
            raise ValueError((name, action))
        with (PRIVATE / f"{name}_{action}.log").open("w") as log:
            subprocess.run(
                [
                    blender_path(),
                    "-b",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--python-exit-code",
                    "1",
                    "--python",
                    __file__,
                    "--",
                    name,
                    action,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if action == "build":
            out, _ = library.audited(library.specification(name), library.BUNDLED)
            scrub.clean(out / "source.blend")
            finish_plates(out)


if __name__ == "__main__":
    if "bpy" in sys.modules:
        worker(*sys.argv[sys.argv.index("--") + 1 :])
    else:
        main(*sys.argv[1:])
