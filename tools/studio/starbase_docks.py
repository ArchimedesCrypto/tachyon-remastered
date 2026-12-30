"""Register editable station studies against retail runway sockets in Blender.

The Sol, specialty and A-series generators call register before saving. For
freshly built Alpha, Frontier and Mystery sources run in factory-startup Blender
with -P tools/studio/starbase_docks.py -- STUDY ... before review and scrub.
"""

from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
from tools.studio import ocf_probe as probe, library  # noqa: E402

STATIONS = dict(
    sol_starbase="SBASE_E",
    mira_vista_shipyard="MIRVISTA",
    ganymede_station="GANYMEDE",
    atlantic_casino="ATLCITY",
    alpha_starbase="SBASE_N",
    bora_station="SBASE_B",
    galspan_station="SBASE_G",
    frontier_starbase="SBASE_F",
    mystery_starbase="SBASE_M",
)


def bays(parts):
    """Runways only. Peripheral cargo pads also carry LAND_DOCK fields."""
    for part in parts.values():
        fields = part["fields"]
        if part["key"] == "ILANDBAY.PAK":
            index = 1
        elif "DOCK" in fields:
            index = fields["DOCK"][0]
        elif part["key"] == "GANILANDBAY":
            index = (fields.get("LAND_DOCK") or fields["LAUNCH_DOCK"])[0]
        else:
            continue
        yaw = fields["ANGLES"][0] + (180 if part["key"] == "GALSTA3" else 0)
        yield part["sockets"][index], probe.rotation((yaw, 0, 0))


AXES = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])


def vertices(obj):
    xyz = np.empty(len(obj.data.vertices) * 3, dtype="f")
    obj.data.vertices.foreach_get("co", xyz)
    world = np.array(obj.matrix_world)
    return (xyz.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]) @ AXES


def calibration(ref):
    """Use evaluated near bounds, including bevels, for both flight meshes."""
    import bpy

    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    points = np.concatenate(
        [
            vertices(obj.evaluated_get(deps))
            for obj in bpy.data.collections["near"].objects
        ]
    )
    scale = np.ptp(ref, 0) / np.ptp(points, 0)
    return scale, ref.min(0) - points.min(0) * scale


# Longitudinal breaks in the retail pavement, measured relative to the locator.
# Alpha and Frontier have short pitched transitions at both ends of the deck.
PROFILES = {
    "alpha_starbase": [
        (-292.126, -18.21),
        (-283.122, -18.02),
        (-97.665, -17.925),
        (-89.14, -17.83),
        (-54.469, -17.83),
    ],
    "frontier_starbase": [
        (-260.697, -19.98),
        (-251.693, -19.79),
        (-66.236, -19.696),
        (-57.711, -19.601),
        (-23.04, -19.601),
    ],
    "bora_station": [(-364.083, -28.245), (-124.34, -28.245), (12.703, -29.398)],
}


def pavement(name, level, origin, basis, scale, offset):
    import bpy
    from tools.studio.author import item

    width = {"alpha_starbase": 56, "frontier_starbase": 55, "bora_station": 65}[name]
    profile = PROFILES[name]
    points = np.array([(x, y, z) for z, y in profile for x in (-width, width)])
    scene = ((points @ basis.T + origin - offset) / scale) @ AXES.T
    mesh = bpy.data.meshes.new("Runway." + level)
    mesh.from_pydata(
        scene.tolist(),
        [],
        [(i, i + 2, i + 3, i + 1) for i in range(0, len(scene) - 2, 2)],
    )
    mesh.materials.append(
        bpy.data.materials["Steel" if name == "alpha_starbase" else "Deck"]
    )
    uv = mesh.uv_layers.new(
        name=next(
            obj.data.uv_layers.active.name
            for obj in bpy.data.collections[level].objects
            if obj.active_material == mesh.materials[0]
        )
    )
    for loop in mesh.loops:
        uv.data[loop.index].uv = points[loop.vertex_index, [0, 2]] / 32
    item(mesh.name, mesh, bpy.data.collections[level], bpy.data.objects[name])


def shape_bay(name, group, material, a):
    """Edit bay-local vertices in place, retaining the source UVs and finishes."""
    x, y, z = a.T
    if group == "ILANDBAY":
        # Both opposed bays share a mesh. Only edit this half.
        here = z > -390
        if material == "Ink":
            deck = here & (abs(x) < 110) & (y < 2)
            y[deck] = np.where(y[deck] > y[deck].mean(), 0.3266, -5)
            z[deck] = np.where(z[deck] > 0, 322.925, -313.603)
        if material in ("Drive", "Pearl"):
            lights = here & (abs(x) < 100) & (y < 6)
            y[lights] += 7.2 if material == "Pearl" else 7
        if material == "Glass":
            back = here & (z < -200)
            if back.any():
                z[back] = np.where(z[back] > z[back].mean(), -313.61, -321.61)
    elif name in ("mira_vista_shipyard", "ganymede_station", "atlantic_casino"):
        end = (abs(x) < 85) & (abs(y) < 90) & (z > -325) & (z < -290)
        z[end] = np.minimum(z[end], -314.2 + (z[end] + 302) * 0.05)
    elif name == "galspan_station" and (group.startswith("CRATE") or group == "CRANE1"):
        cargo = (abs(x) < 24) & (z > -350) & (z < -180)
        x[cargo] += np.sign(x[cargo]) * 22
    elif name == "mystery_starbase" and group == "IBDOCK":
        # Stretch the outer gallery with its lights and jambs.
        z[:] += np.clip((z + 245) / 111.5, 0, 1) * 103.35
        floor = (y > -26) & (y < -25.5) & (abs(x) < 125) & (z > -600)
        y[floor] = -25.812 + (y[floor] + 25.69) * (0.32 if material != "Deck" else 1)
        if material == "Deck":
            z[floor & (z > -50)] = -30.009
            z[floor & (z < -500) & (z > -600)] = -547.91
    elif name == "sol_starbase" and group == "AGTAHUBC2":
        floor = (abs(x) < 45) & (y > -19) & (y < -13.5)
        if material == "Deck":
            y[floor & (y > -15)] = -14.16
            z[floor & (z > -13)] = -10.334
            z[floor & (z < -470)] = -483.727
        elif material in ("Brass", "Ceramic", "Drive", "Signal", "Ink"):
            y[floor & (y > -15) & (y < -13.8)] -= 0.14
    elif name == "galspan_station" and group == "GALSTA3":
        floor = (y > -1.6) & (y < 0.1) & (z > -350)
        y[floor] -= 1.35
        marking = floor & (y > -1.68) & (y < -1.55)
        y[marking] = -1.68 + 0.3 * (y[marking] + 1.68)
        if material == "Deck":
            z[floor & (z > -6)] = -5.444
            z[floor & (z < -330)] = -344.478
    elif name == "bora_station" and group == "BMB-BAYOPEN":
        floor = (y > -30) & (y < -29) & (z > -375)
        if material != "Deck":
            y[floor] = np.interp(z[floor], *zip(*PROFILES[name])) + 0.3 * (
                y[floor] + 29.51
            )
    elif name == "frontier_starbase" and group == "IBDMAIN":
        floor = (y > -20) & (y < -19.3) & (z > -263) & (z < -20)
        if material == "Deck":
            y[floor & (y < -19.56)] -= 0.65
        elif material == "Titanium":
            y[(y > -19.9) & (y < -19.7)] -= 0.25
        elif material != "Ink":
            floor &= abs(x) < 80
            y[floor] = np.interp(z[floor], *zip(*PROFILES[name])) + 0.02
    elif name == "alpha_starbase" and group == "core":
        floor = (abs(x) < 180) & (y > -18.2) & (y < -15) & (z > -294) & (z < -50)
        x[floor & (abs(x) > 80)] += np.sign(x[floor & (abs(x) > 80)]) * 2.5
        y[floor] -= 2.5


def register(name, parts):
    import bpy

    ref = probe.triangles(parts).reshape(-1, 3)
    scale, offset = calibration(ref)
    # Keep the studio throat in its original local gauge as well as aligning
    # the in-game surface. Ease the small registration correction into the
    # upper and lower hull away from the aperture.
    shift = {
        "alpha_starbase": 2.24,
        "sol_starbase": 0.22,
        "frontier_starbase": 0.72,
        "bora_station": 2.1,
    }.get(name, 0)
    docks = list(bays(parts))
    socket, axis = docks[0]
    fit_ends = name in ("mira_vista_shipyard", "mystery_starbase")
    if fit_ends:
        # Oversize end fittings change the runtime Z calibration for the whole
        # station. Ease the correction into just the last 200 units of hull.
        z = ref[:, 2]
        ends = np.array([z.min(), z.max()])
        old = (ends - offset[2]) * 160 / scale[2]
        scale[2], offset[2] = 160, 0
    hull = ref[:, 1]
    lo, hi = hull.min(), hull.max()
    offset[1] += shift
    for level in ("near", "far"):
        for obj in list(bpy.data.collections[level].objects):
            group, material, *_ = obj.name.split(" | ")
            v = vertices(obj)
            points = v * scale + offset
            if fit_ends:
                for end, previous in zip(ends, old):
                    points[:, 2] += (end - previous) * np.clip(
                        1 - abs(points[:, 2] - previous) / 200, 0, 1
                    )
            if shift:
                height = points[:, 1] - shift
                edge = np.minimum(height - lo, hi - height)
                points[:, 1] -= shift * np.clip(1 - edge / 50, 0, 1)
            for origin, basis in docks:
                a = (points - origin) @ basis
                shape_bay(name, group, material, a)
                points = a @ basis.T + origin
            xyz = (points - offset) / scale
            if np.max(abs(xyz - v)) < 1e-7:
                continue
            if obj.data.users > 1:
                obj.data = obj.data.copy()
            world = np.array(obj.matrix_world)
            local = (xyz @ AXES.T - world[:3, 3]) @ np.linalg.inv(world[:3, :3]).T
            obj.data.vertices.foreach_set("co", local.astype("f").ravel())
            obj.data.update()
        if name in PROFILES:
            pavement(name, level, socket, axis, scale, offset)


def upgrade(name):
    import bpy
    from tools.studio import author, ocf_starbases_b as base

    spec = library.specification(name)
    out = library.location(spec, library.BUNDLED)
    bpy.ops.wm.open_mainfile(filepath=str(out / "source.blend"), use_scripts=False)
    with probe.retail() as entries:
        parts = probe.assemble(entries, STATIONS[name] + ".OCF")
    if bpy.data.objects.get("Runway.near") or (
        name == "mystery_starbase"
        and any(
            obj.name.startswith("IBDOCK | Deck")
            and vertices(obj)[:, 2].max() * 160 > 1100
            for obj in bpy.data.collections["near"].objects
        )
    ):
        raise ValueError(f"{name}: expected a freshly generated source")
    register(name, parts)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "source.blend"), compress=True)
    base.prepare_export()
    for level in ("near", "far"):
        author.export_level(spec, level, out / (level + ".glb"))


if __name__ == "__main__":
    for study in sys.argv[sys.argv.index("--") + 1 :]:
        if study not in {"alpha_starbase", "frontier_starbase", "mystery_starbase"}:
            raise ValueError(f"Use the station generator for {study}")
        upgrade(study)
