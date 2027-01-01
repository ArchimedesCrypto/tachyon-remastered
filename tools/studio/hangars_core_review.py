"""Cycles review cameras in the same Y-up coordinates as the survey."""

import os

from tools.studio.hangars_core import AXES, ROOMS, directory, run


def render(name, folder):
    from tools.studio.alpha_starbase import capture, open_model
    from tools.studio.special_mission_props import aim, lamp
    from tools.studio.hangars_core import stations
    import bpy

    room = ROOMS[name]
    scene = open_model(
        directory(name) / "near.glb", int(os.getenv("HANGAR_SAMPLES", "12"))
    )
    scene.cycles.max_bounces = 3
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.denoiser = "OPTIX"
    scene.render.use_persistent_data = True
    scene.world = bpy.data.worlds.new("Indirect fill")
    scene.world.color = (0.012, 0.02, 0.034)
    x, z = room.hub
    top, back = room.high[1], room.low[2]

    def light(a, b, power, size, color):
        lamp(scene, power, AXES @ a, AXES @ b, size, color)

    for i, (origin, basis, w) in enumerate(stations(room)):
        a, c, u, v = room.pads[i]
        mid = [(a + u) / 2, 0, (v + c) / 2]
        light([mid[0], min(top - 10, 33), mid[2]], mid, 25500, 16, (0.71, 0.84, 1))
        light(
            origin + basis @ [0, 18, -21],
            origin + [0, 12, 0],
            12700,
            13,
            (1, 0.72, 0.45),
        )
        light(
            origin + basis @ [0, 19, -26],
            origin + basis @ [0, top, -17],
            9800,
            16,
            (0.63, 0.77, 1),
        )
    light((x, 20, z - 8), (x, 0, z + 30), 32000, 26, (1, 0.82, 0.65))
    light((x, 11, z + 21), (x, 10, back), 37000, 22, (0.55, 0.75, 1))

    def shot(key, eye, focus, lens, width=1920, ortho=None):
        cam = aim(scene, AXES @ eye, AXES @ focus, lens, ortho=ortho)
        if ortho:
            cam.rotation_euler = (0, 0, 0)
        capture(scene, folder / (key + ".png"), width, width * 9 // 16)
        bpy.data.objects.remove(cam, do_unlink=True)

    shot(
        "review",
        (x, min(27, top * 0.58), back + 9),
        (x, 9, z + 51),
        13 if name != "olympus" else 17,
        3840,
    )
    depth = (room.high[2] + back) / 2
    shot("plan", (x, 17, depth), (x, 0, depth), 50, 3840, (room.high[2] - back) * 1.81)
    for i, k in enumerate((0, 1, 3, 4)):
        a, c, u, v = room.pads[k]
        shot("bay" + str(i), (x, 8, z - 8), ((a + u) / 2, 10, (c + v) / 2), 24)
    shot("centre", (x, 6, z + 12), (x, 13, room.high[2]), 25)
    shot("deck", (x + 17, 12, z + 27), (x, 0, z + 56), 29)
    shot("reverse", (x, 10, room.high[2] - 12), (x, 11, z - 3), 17)
    shot("loft", (x - 27, 15, z + 6), (x + 21, top * 0.65, z + 46), 20)


def review(name, folder):
    from PIL import Image
    from tools.studio.special_mission_props import install

    run("render", name, folder)
    for key, names in {
        "sheet": ["centre", "deck", "reverse", "loft"],
        "turnaround": ["bay0", "bay1", "bay2", "bay3"],
    }.items():
        out = Image.new("RGB", (3840, 2160))
        for j, stem in enumerate(names):
            with Image.open(folder / (stem + ".png")) as tile:
                out.paste(tile, (1920 * (j % 2), 1080 * (j // 2)))
        out.save(folder / (key + ".png"))
    for key in ("plan", "review"):
        path = folder / (key + ".png")
        with Image.open(path) as im:
            rgb = im.convert("RGB")
        rgb.save(path)
    for key in ("plan", "review", "sheet", "turnaround"):
        file = key + ".png"
        install(folder / file, directory(name) / file, True)
