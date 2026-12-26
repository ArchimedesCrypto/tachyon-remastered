"""E14 campaign plates. Run in Blender 3.3.1 from the repository root.

blender -b --factory-startup --python-exit-code 1 -P tools/studio/campaign_stills.py -- all
Use --draft for proofs or substitute individual shot names for all.
Final reduction uses the host Python with Pillow on PATH. Full 3840 x 2880
frames stay under .local/campaign-stills. Only the RGB reductions ship.

Visual references only, with new casts and staging for the campaign briefs:
JOBB09/T and NWS_CHMP for the berth, JOBI04 for the medical approach,
JOBSING and NWS_RIP for the array, NWS_LUX/A for the liner, JOBI44T/46T
for course perspective and JOBBC07/GC06 for the Cassitor encounter.
No archive or retail files are needed to render these scenes.
"""

import argparse
from pathlib import Path
import subprocess
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from tools.studio import briefing, celestial, stage, stills  # noqa: E402

PROOFS = ROOT / ".local/campaign-stills"
OUTPUT = briefing.STUDIES / "campaign_stills/r01"
RUST = ((0.166, 0.043, 0.016), (0.89, 0.39, 0.076))
ICE = ((0.025, 0.075, 0.16), (0.29, 0.59, 0.91))
VIOLET = ((0.092, 0.025, 0.206), (0.56, 0.18, 0.64))
JADE = ((0.019, 0.115, 0.108), (0.29, 0.59, 0.43))


def sky(scene, seed, palette, planet=None, gas=False):
    celestial.space(scene, seed, *palette)
    if planet:
        colors = briefing.OCHRE if gas else briefing.PELAGIC
        celestial.globe(scene, seed + 51, *planet, 162, *colors, bands=gas)
    if palette in (ICE, JADE):
        briefing.light(scene, (0.86, 0.93, 1), (1, 0.5, 0.19))
    else:
        briefing.light(scene, (1, 0.78, 0.56), (0.29, 0.59, 1))


def craft(scene, key, x, y, width, angle, roll, depth=0, burn=0):
    """Screen center from lower left, projected width, view, bank and flight plane."""
    root = briefing.ship(scene, key, angle, roll, (x, y), width, depth)
    if burn:
        # Single drives use anchor.exhaust, paired drives carry port/starboard suffixes.
        engines = [
            a for a in root.children if a.name.split(".")[:2] == ["anchor", "exhaust"]
        ]
        if not engines:
            raise ValueError(f"No exhaust anchors on {key}")
        for engine in engines:
            radius = max(0.68 if len(engines) == 1 else 0.39, burn * 0.105)
            briefing.plume(engine, burn, radius)
    return root


def fire(attacker, target):
    for anchor in attacker.children:
        if anchor.name.startswith(("anchor.muzzle.", "anchor.optic", "anchor.bow")):
            a, b = anchor.matrix_world.translation, target.matrix_world.translation
            for start in (0.18, 0.55):
                briefing.pulse(a, b, 0.042, start, start + 0.125)
            break


def starbase_bora(s):
    sky(s, 89, RUST)
    stills.belt(s, 912, [(0.05, 0.85, 0.13, 42), (0.91, 0.13, 0.14, 50)])
    craft(s, "bora_station", 0.39, 0.59, 0.65, (-13, -21, 12), -9, 33)
    craft(s, "sable", 0.726, 0.26, 0.364, (12, 16, 10), 12, -12, 3)
    craft(s, "cutlass", 0.825, 0.69, 0.216, (12, 15, 6), 9, 4, 3)


def starbase_galspan(s):
    sky(s, 6, ICE, (0.02, 0.09, 0.95))
    craft(s, "galspan_station", 0.606, 0.585, 0.66, (17, -22, 9), 8, 36)
    craft(s, "poseidon", 0.32, 0.235, 0.401, (-15, 16, 9), -9, -11, 4)
    craft(s, "kite", 0.171, 0.681, 0.212, (-11, 14, 7), -16, 6, 4)


def colony_orbital(s):
    sky(s, 317, JADE, (1.1, 0.04, 1.12), True)
    craft(s, "colony_station", 0.36, 0.61, 0.60, (-18, -23, 12), 10, 33)
    craft(s, "shuttle_medium", 0.69, 0.225, 0.46, (15, -14, 8), 8, -10, 4)
    craft(s, "light_freighter", 0.805, 0.732, 0.275, (18, -15, 6), 4, 13, 6)


def shipyard_drydock(s):
    sky(s, 418, VIOLET)
    craft(s, "bora_dagger", 0.154, 0.805, 0.185, (-14, 17, 9), 8, 37, 3)
    craft(s, "cargo_crate", 0.803, 0.379, 0.084, (13, -19, 8), -12, 10)
    yard = craft(s, "orbital_shipyard", 0.474, 0.501, 0.666, (14, -20, 15), -11, 12)
    cruiser, _ = briefing.model("bora_cruiser")
    cruiser.parent = yard
    cruiser.scale = (0.83,) * 3
    cruiser.location = (0, -28, 5)
    craft(s, "worker_drone", 0.825, 0.188, 0.185, (10, -16, 6), 17, -14, 1)
    craft(s, "worker_drone", 0.69, 0.256, 0.082, (11, -12, 7), 5, -5, 1)


def medical_orbit(s):
    sky(s, 269, ICE, (0.075, 0.95, 0.58))
    craft(s, "science_vessel", 0.20, 0.71, 0.253, (-19, 14, 7), 5, 42, 12)
    craft(s, "medical_facility", 0.67, 0.718, 0.532, (16, -20, 11), -6, 37)
    craft(s, "haven", 0.381, 0.362, 0.574, (-22, 14, 9), -3, 0, 6)
    for i in range(3):
        craft(
            s,
            "cargo_medical",
            0.836 - i * 0.129,
            0.195 - i * 0.019,
            0.166 - i * 0.038,
            (13, -16, 10),
            -23 + i * 9,
            -15 + i * 5,
        )


def singularity_ripstar(s):
    sky(s, 26, ((0.19, 0.024, 0.012), (0.94, 0.19, 0.035)))
    craft(s, "galspan_destroyer", 0.792, 0.757, 0.264, (18, 15, 7), 7, 48, 20)
    craft(s, "singularity_array", 0.376, 0.593, 0.599, (11, -24, 13), -16, 35)
    craft(s, "galspan_carrier", 0.632, 0.269, 0.517, (19, 15, 7), 8, -7, 26)


def pirate_ambush(s):
    sky(s, 997, RUST)
    craft(s, "space_torpedo", 0.529, 0.408, 0.102, (-13, 16, 6), -24, -3, 1)
    target = craft(s, "tern", 0.631, 0.685, 0.59, (-19, -13, 8), -11, 26)
    fire(
        craft(s, "pirate_manta", 0.291, 0.267, 0.408, (-13, 18, 12), -18, -12, 4),
        target,
    )
    craft(s, "pirate_shrike", 0.179, 0.714, 0.207, (-11, 17, 7), 14, 7, 4)
    fire(craft(s, "pirate_demon", 0.809, 0.214, 0.241, (11, 18, 9), 12, 2, 4), target)


def star_patrol_raid(s):
    sky(s, 334, JADE, (1.04, 0.06, 0.68))
    craft(s, "space_junk", 0.466, 0.149, 0.163, (-10, 18, 8), -22, 32)
    craft(s, "star_patrol_capital", 0.377, 0.695, 0.627, (-19, -14, 8), 8, 37)
    target = craft(s, "void_pirate", 0.694, 0.272, 0.476, (-13, -15, 11), 18, -12, 4)
    fire(
        craft(s, "star_patrol_enforcer", 0.211, 0.286, 0.251, (-14, 17, 6), -7, 0, 4),
        target,
    )
    craft(s, "star_patrol_enforcer", 0.814, 0.757, 0.208, (13, -17, 7), -16, 16, 3)


def luxury_escort(s):
    sky(s, 14, RUST, (0.95, 0.92, 0.775), True)
    craft(s, "merc_piranha", 0.855, 0.427, 0.172, (14, -14, 7), -7, -3, 3)
    craft(s, "luxury_liner", 0.51, 0.522, 0.789, (19, -16, 8), -5, 12)
    craft(s, "merc_corvus", 0.716, 0.215, 0.365, (14, -14, 11), -5, -13, 4)
    craft(s, "merc_dart", 0.234, 0.777, 0.30, (11, -15, 8), -17, 24, 4)


def tunnel_run(s):
    sky(s, 145, RUST)
    craft(s, "asteroid_grey", 0.131, 0.696, 0.152, (8, 17, 4), 23, 52)
    craft(s, "asteroid_ice", 0.831, 0.119, 0.124, (17, 12, 4), -17, 50)
    craft(s, "tunnel_asteroid", 0.59, 0.557, 0.697, (-2, 22, 1), -14, 29)
    craft(s, "cutlass", 0.583, 0.554, 0.127, (-2, 18, 2), 24, 4, 5)
    craft(s, "sable", 0.306, 0.318, 0.351, (-11, 18, 9), -17, -16, 3.4)


def arena_boost(s):
    sky(s, 801, VIOLET, (0.997, 0.851, 0.572), True)
    craft(s, "training_beacon", 0.173, 0.135, 0.086, (11, -17, 6), 14, 24)
    craft(s, "powerup_core", 0.327, 0.141, 0.082, (14, -12, 6), -12, 17)
    for i in range(4):
        scale = 0.59**i
        craft(
            s,
            "accelerator_ring",
            0.87 - 0.54 * scale,
            0.76 - 0.221 * scale,
            0.523 * scale,
            (12, 21, 5),
            14 + i * 7,
            9 + 22 * i,
        )
    craft(s, "battleaxe", 0.675, 0.274, 0.362, (15, 16, 10), 9, -14, 3.3)
    craft(s, "claymore", 0.328, 0.536, 0.201, (8, 16, 5), -12, -4, 5)


def spy_sat_ops(s):
    sky(s, 51, JADE)
    stills.belt(s, 892, [(0.11, 0.844, 0.152, 39), (0.945, 0.108, 0.108, 40)])
    craft(s, "bora_miner", 0.639, 0.73, 0.585, (22, -13, 9), 6, 30, 9)
    craft(s, "comms_satellite", 0.239, 0.435, 0.354, (13, -16, 12), -21, 7)
    craft(s, "spy_probe", 0.668, 0.293, 0.394, (-11, 15, 8), 14, -14)


def defense_perimeter(s):
    sky(s, 145, VIOLET, (0.06, 0.055, 0.74))
    craft(s, "space_mine", 0.163, 0.86, 0.118, (11, 17, 8), 13, 30)
    craft(s, "gun_platform", 0.368, 0.517, 0.592, (15, -20, 13), -11, 5)
    craft(s, "repair_platform", 0.766, 0.754, 0.327, (-16, -19, 11), 8, 38)
    craft(s, "laser_mine", 0.825, 0.252, 0.251, (-9, -13, 9), -21, -14)
    craft(s, "laser_mine", 0.53, 0.151, 0.118, (10, 12, 6), 17, 8)


def baronial_convoy(s):
    sky(s, 17, ICE, (0.012, 0.82, 0.721), True)
    craft(s, "nav_buoy", 0.119, 0.574, 0.086, (12, -17, 8), -9, 17)
    craft(s, "baronial_shuttle", 0.524, 0.532, 0.617, (-17, 16, 9), -9, 9, 7)
    for x, y, w, d in (
        (0.265, 0.217, 0.329, -14),
        (0.343, 0.836, 0.246, 22),
        (0.863, 0.359, 0.165, 31),
    ):
        craft(s, "hajod_fighter", x, y, w, (-13, 16, 9), -5, d, 5)


def cassitor_swarm(s):
    sky(s, 99, JADE)
    target = craft(s, "archangel", 0.671, 0.693, 0.54, (13, -16, 9), -17, 23, 4)
    craft(s, "warhammer", 0.79, 0.239, 0.314, (14, -14, 11), 13, 2, 4)
    for i, (x, y, w) in enumerate(
        (
            (0.26, 0.33, 0.319),
            (0.173, 0.739, 0.185),
            (0.32, 0.845, 0.121),
            (0.532, 0.196, 0.143),
            (0.538, 0.39, 0.088),
        )
    ):
        drone = craft(
            s, "cassitor_drone", x, y, w, (-11, 15, 8), -26 + i * 14, -14 + i * 6, 4
        )
        if i < 2:
            fire(drone, target)


def tns_broadcast(s):
    sky(s, 113, ICE, (0.981, 0.092, 0.765))
    craft(s, "mega_gate", 0.212, 0.768, 0.195, (9, -19, 6), -14, 62)
    craft(s, "credit_dropoff", 0.71, 0.64, 0.421, (12, -18, 13), 12, 34)
    craft(s, "tns_inquirer", 0.363, 0.37, 0.608, (-17, -15, 9), -11, -9)
    craft(s, "credit_crystal", 0.793, 0.221, 0.210, (-12, 17, 13), -8, 3)


SCENES = {
    f.__name__: f
    for f in (
        starbase_bora,
        starbase_galspan,
        colony_orbital,
        shipyard_drydock,
        medical_orbit,
        singularity_ripstar,
        pirate_ambush,
        star_patrol_raid,
        luxury_escort,
        tunnel_run,
        arena_boost,
        spy_sat_ops,
        defense_perimeter,
        baronial_convoy,
        cassitor_swarm,
        tns_broadcast,
    )
}


def render(name, draft):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    stage.settings(scene, 384 if draft else 3840, 3 if draft else 48, "OPTIX")
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_auto_tile = False
    scene.view_settings.exposure = -1.16
    scene.camera.location = (0, -74, 0)
    scene.camera.data.lens = 67
    scene.camera.data.shift_y = 0
    scene.camera.data.clip_end = 1024
    SCENES[name](scene)
    path = PROOFS / (name + (".draft.png" if draft else ".png"))
    scene.render.filepath = str(path)
    if "FINISHED" not in bpy.ops.render.render(write_still=True):
        raise RuntimeError(name)
    if not draft:
        OUTPUT.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "python",
                "-c",
                "from PIL import Image; import sys; im=Image.open(sys.argv[1]).convert('RGB'); "
                "im.info.clear(); im.resize((768,576),Image.Resampling.LANCZOS).save(sys.argv[2])",
                str(path),
                str(OUTPUT / path.name),
            ],
            check=True,
        )


if __name__ == "__main__":
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Use background Blender with --factory-startup")
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+", choices=["all", *SCENES])
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in SCENES if "all" in args.names else args.names:
        render(name, args.draft)
