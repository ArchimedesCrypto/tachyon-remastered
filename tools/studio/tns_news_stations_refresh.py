"""Camera placements for the TNS station close-ups, in 256-unit plate space."""

from math import radians
from pathlib import Path
from tempfile import TemporaryDirectory


def installation(scene, key, x, y, scale, view, roll=0, depth=0, opened=False):
    """Frame on the assembly origin so that pylons stay concentric with the portal."""
    import bpy
    from mathutils import Quaternion, Vector
    from tools.studio import briefing

    if opened:
        # Static near.glb is the closed pose. Export the same near collection at
        # its authored transit stop, without modifying the runtime model.
        from tools.studio.tcg_gates_faithful import export_open

        with TemporaryDirectory() as folder:
            path = Path(folder) / "transit.glb"
            export_open(key, path)
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(path))
            (root,) = (o for o in set(bpy.data.objects) - before if o.parent is None)
    else:
        root, _ = briefing.model(key)
    camera = scene.camera
    factor = 1 if camera.data.type == "ORTHO" else 1 + depth / 600
    root.location = (
        camera.location.x + (x - 128) * factor,
        depth,
        camera.location.z
        + (128 * scene.render.resolution_y / scene.render.resolution_x - y) * factor,
    )
    root.rotation_mode = "QUATERNION"
    root.rotation_quaternion = (
        Quaternion((0, 1, 0), radians(roll))
        @ camera.rotation_euler.to_quaternion()
        @ (-Vector(view)).to_track_quat("-Z", "Y").inverted()
    )
    root.scale = (scale * factor,) * 3
    return root


def vegas(scene, x, y, scale):
    # Look across the long axis of SBASE_F at the central tower and hotel decks.
    from tools.studio.briefings_faithful_b import beam, paint

    tower = installation(
        scene, "frontier_starbase", x, y, scale, (1, -0.23, -0.04), depth=48
    )
    # Restore the strip lights along the actual square balcony lips. Coordinates
    # here are local to the near model, so the two views share the same signs.
    lamps = [
        paint("Marquee", c, 0.1, 2.8)
        for c in ((1, 0.03, 0.008), (0.04, 1, 0.09), (1, 0.62, 0.09), (1, 0.86, 0.67))
    ]
    for i, (z, r) in enumerate(
        ((2.48, 4.2), (6.82, 3.64), (7.23, 4.12), (10.83, 3.67), (11.3, 4.13))
    ):
        for j in range(18):
            u = r * (2 * j / 18 - 1)
            light = lamps[(i + j // 3) % 4]
            beam(
                scene.collection, (r, u, z), (r, u + r / 11, z), 0.084, 0.09, light
            ).parent = tower
    for j in range(-3, 4):
        for i in range(5):
            z = 7.86 + 0.44 * i
            beam(
                scene.collection,
                (1.98, 0.56 * j, z),
                (1.98, 0.56 * j, z + 0.18),
                0.086,
                0.082,
                lamps[(i + j) % 4],
            ).parent = tower


def refresh():
    """Rebuild the 23 plates with python -m tools.studio.tns_news_stations_refresh."""
    import subprocess
    import sys
    from io import BytesIO

    from PIL import Image
    from tools.probe import blender_path
    from tools.studio import scrub

    studio = Path(__file__).resolve().parent
    root = studio.parents[1]
    blender = blender_path()
    batches = {
        "plates": "BORA BURK HAL JUMP SHUT VEG2",
        "fleet": "003 004 007 008 010 014 017 020 021 022",
        "extra_a": "076 076B",
        "extra_b": "TYCO",
        "charts": "CHMP OPEN",
    }
    for family, names in batches.items():
        script = studio / f"tns_news_{family}.py"
        subprocess.run(
            [
                blender,
                "-b",
                "--factory-startup",
                "--python-exit-code",
                "1",
                "-P",
                script,
                "--",
                *names.split(),
            ],
            check=True,
        )
        if family == "charts":
            subprocess.run([sys.executable, script, *names.split()], check=True)
        if family == "plates":
            # Blender's compressed IDAT can contain a coincidental archive
            # signature. Use Pillow's optimized encoding for the Bora plate.
            path = root / "assets/studies/tns_news/r01/NWS_BORA.png"
            stream = BytesIO()
            with Image.open(path) as im:
                im.save(stream, "PNG", optimize=True)
            data = stream.getvalue()
            if list(scrub.findings(path.relative_to(root), data)):
                raise ValueError("Unexpected signature in Bora plate")
            path.write_bytes(data)
    for family, name in (("story", "nws_000"), ("bulletins", "nws_vict")):
        script = studio / f"tns_news_{family}.py"
        subprocess.run([sys.executable, script, "render", name], check=True)


if __name__ == "__main__":
    refresh()
