"""Run only inside a factory-startup, background Blender process from probe.py."""

from pathlib import Path
import sys

import bpy


def export(output: Path):
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Run tools/probe.py instead of opening this script interactively")
    if output.exists():
        raise FileExistsError(output)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # A clipped corner makes reflections and axis swaps observable in the readback.
    ring = [(-0.75, -0.5), (0.75, -0.5), (0.75, 0.15), (0.4, 0.5), (-0.75, 0.5)]
    vertices = [(x, depth, z) for depth in (0.125, -0.125) for x, z in ring]
    faces = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)]
    for i in range(5):
        nxt = (i + 1) % 5
        faces.append((i, nxt, nxt + 5, i + 5))
    mesh = bpy.data.meshes.new("Gauge")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    plate = bpy.data.objects.new("ProbePlate", mesh)
    bpy.context.scene.collection.objects.link(plate)

    material = bpy.data.materials.new("ProbeFinish")
    material.use_nodes = True
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (0.2, 0.55, 0.9, 1.0)
    shader.inputs["Metallic"].default_value = 0.55
    shader.inputs["Roughness"].default_value = 0.42
    mesh.materials.append(material)

    for name, origin in (("Port", (-0.5, -0.125, 0.25)), ("Forward", (0, -1, 0))):
        locator = bpy.data.objects.new(name, None)
        bpy.context.scene.collection.objects.link(locator)
        locator.parent = plate
        locator.location = origin
    result = bpy.ops.export_scene.gltf(
        filepath=str(output), export_format="GLB", export_yup=True, export_animations=False
    )
    if "FINISHED" not in result or not output.is_file():
        raise RuntimeError("Blender did not produce a GLB")


if __name__ == "__main__":
    export(Path(sys.argv[sys.argv.index("--") + 1]))
