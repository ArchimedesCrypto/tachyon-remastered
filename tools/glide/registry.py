"""Audit bundled SHP1 packets offline against the driver's C++ reader."""

import argparse
from dataclasses import dataclass
import os
from pathlib import Path
import struct
import subprocess
import tempfile
from unittest import SkipTest
import zlib

from tools.studio import library
from tools.studio.contract import check
from . import fleet_packs, model


# Keep installer inventory independent of the offline NumPy authoring tools.
ROOMS = {
    "europa_hangar": "AGTHANG.PAK", "alpha_hangar": "HUBHANG.PAK",
    "olympus_hangar": "GALHNGA.PAK", "hellas_hangar": "GALHNGB.PAK",
    "freedom_hangar": "BHANGA.PAK", "new_vegas_hangar": "FRNTHANG.PAK",
    "deep_fringe_hangar": "MYSTHANG.PAK", "liberty_hangar": "BHANGB.PAK",
}
SUBSYSTEMS = {
    "cap_turret_single": "FRGTRT.PAK", "cap_turret_double": "FRGTRTD.PAK",
    "cap_beam_a": "FRGTRTBA.PAK", "cap_beam_c": "FRGTRTBC.PAK",
    "cap_beam_d": "FRGTRTBD.PAK", "cap_weapon_gen": "WGENTR.PAK",
    "cap_shield_gen": "SGENTR.PAK", "cap_power_gen": "GENRTR.PAK",
    "cap_tycho_tower": "FRIGTWR.PAK",
}
NATIVE_BRIDGE = {**SUBSYSTEMS, "sat2_spy_probe": "SAT2.PAK"}


def room_spec(name):
    from tools.studio import hangars_core as core, hangars_fringe as fringe
    spec = fringe.design(name) if name in fringe.ROOMS else core.spec(name.removesuffix("_hangar"))
    retail = spec["retail"]
    check((retail.get("pak") or retail["package"] + ".PAK") == ROOMS[name], "Room binding changed")
    return spec


def native_spec(name):
    from tools.studio import cap_subsystems
    spec = cap_subsystems.specification(name)
    check(spec["reference"] == NATIVE_BRIDGE[name], "Native study binding changed")
    return spec


GROUPS = {
    "flyable": library.FLYABLE,
    "craft": (
        "armon_patroli", "baronial_shuttle", "bora_carrier", "bora_cruiser", "bora_dagger",
        "bora_destroyer", "bora_frigate", "bora_leviathan", "bora_minelayer", "bora_miner",
        "cassitor_drone", "claw_fighter", "deliverance", "galspan_carrier", "galspan_cruiser",
        "galspan_destroyer", "galspan_miner", "hajod_barracuda", "hajod_fighter", "haven", "heavy_freighter", "ibis",
        "independent_piranha", "light_freighter", "luxury_liner", "manta_fighter", "merc_corvus", "merc_dart",
        "merc_piranha", "minelayer_vessel", "mineral_mining_vessel", "pirate_demon", "pirate_manta", "pirate_shrike",
        "ripper_fighter", "science_vessel", "shuttle_medium", "shuttle_small", "sistine_barge", "sol_shuttle_exile",
        "spy_probe", "star_patrol_capital", "star_patrol_enforcer", "tern", "tns_inquirer",
        "tycho_brahe", "valiant_fighter", "void_pirate", "worker_drone", "zeus_carrier",
    ),
    "structure": (
        "accelerator_ring", "alpha_starbase", "atlantic_casino", "baron_hajod_station",
        "bora_station", "cassitor_station", "colony_station", "frontier_starbase",
        "galspan_station", "ganymede_station", "gun_platform", "halley_research", "mad_pirate_station",
        "malkar_sistine_chapel", "medical_facility", "mega_gate", "mira_vista_shipyard",
        "mystery_starbase", "orbital_shipyard", "redship_casino", "relay", "repair_platform",
        "singularity_array", "sol_starbase", "starbase_tower",
    ),
    "scenery": (
        "asteroid_brown", "asteroid_green", "asteroid_grey", "asteroid_ice", "space_junk",
        "tunnel_asteroid",
        "asteroid_field_a", "asteroid_field_b", "asteroid_field_e",
        "asteroid_field_f", "asteroid_field_h", "asteroid_field_i",
        "asteroid_field_k", "asteroid_field_n", "asteroid_ice_2",
        "asteroid_mover", "asteroid_belt_cluster", "asteroid_crystal_7",
        "asteroid_crystal_8", "asteroid_gravity_1", "asteroid_gravity_2",
        "asteroid_gravity_3", "asteroid_city_tunnel", "space_junk_03",
        "space_junk_04", "space_junk_05", "space_junk_07",
        "space_junk_08", "space_junk_09", "space_junk_10",
    ),
    "prop": (
        "boo_special_object", "cargo_crate", "cargo_medical", "comms_satellite", "credit_crystal",
        "credit_dropoff", "mars_billboard", "mission_core_crystal", "nav_buoy", "training_beacon",
    ),
    "ordnance": (
        "laser_mine", "space_mine", "space_torpedo",
        "inertial_mine", "power_mine", "remote_mine", "shield_mine", "training_mine",
    ),
    "debris": (
        "debris_hull_1", "debris_hull_2", "debris_hull_3",
        "debris_shard_1", "debris_shard_2", "debris_shard_3",
        "debris_shard_4", "debris_small_1", "debris_small_2",
        "debris_rock_1", "debris_rock_2",
    ),
    "pickup": ("powerup_core",),
}
REGISTRY = {name: group for group, studies in GROUPS.items() for name in studies}


# Keep the historical survey/triage register and P8 profile indices stable.
# Descriptor-only studies are staged after the original world profiles.
BRIDGE_ONLY = {**dict.fromkeys(ROOMS, "hangar"),
               **dict.fromkeys(SUBSYSTEMS, "subsystem"),
               "sat2_spy_probe": "craft",
               "liberty_starbase": "structure", "hellas_starbase": "structure",
               "independent_shipyard": "structure", "independent_construction": "structure",
               "pirate_landing_platform": "structure", "galspan_space_station": "structure",
               "independence_base": "structure", "galspan_research": "structure"}
BUNDLED_STUDIES = {**REGISTRY, **BRIDGE_ONLY}


def _check_inventory():
    expected = set(BUNDLED_STUDIES)
    check(len(expected) == len(BRIDGE_ONLY) + sum(map(len, GROUPS.values())), "Duplicate registry entry")
    specs = {p.stem for p in (library.ROOT / "art").glob("*.json")}
    check(specs | ROOMS.keys() | NATIVE_BRIDGE.keys() == expected, f"Registry/spec mismatch: {sorted(specs ^ expected)}")
    for level in ("near", "far"):
        paths = (library.ROOT / "assets/studies").glob(f"*/r01/{level}.glb")
        names = {p.parents[1].name for p in paths}
        check(names == expected, f"Registry/{level} mismatch: {sorted(names ^ expected)}")


@dataclass(frozen=True)
class Result:
    name: str
    near: int
    far: int
    batches: int
    size: int
    metres_per_unit: int
    reduced: tuple[str, ...]


def _reductions(name, stats):
    if name in library.FLYABLE:
        return fleet_packs.HALF_SIZE.get(name, ())
    maps = stats["near"]["textures"]
    size = model.HEADER.size + model.META.size
    size += sum(model.IMAGE.size + 4 * t["width"] * t["height"] for t in maps.values())
    for level in stats.values():
        size += model.COUNT.size + model.BATCH.size * level["batches"]
        size += model.VERTEX.size * level["vertices"] + 3 * model.COUNT.size * level["triangles"]
    # Each BOX reduction saves exactly 3 MiB. Prefer wear maps, then accent paint.
    candidates = [key for key, t in maps.items() if t["width"] == t["height"] == 1024]

    def priority(key):
        if key.endswith((" MR", " wear")):
            return 0
        return 1 if key.startswith(("Vermilion ", "Brass ", "Copper ")) else 2

    count = max(0, (size - model.MAX_PAYLOAD) // (3 * 1024 * 1024) + 1)
    check(count <= len(candidates), "Insufficient reducible maps")
    return tuple(sorted(candidates, key=priority)[:count])


def metres_per_unit(stats):
    # SHP1 accepts coordinates in [-32, 32]. Use one exact binary scale for
    # both LODs, leaving the origin, normals, UVs and index buffers untouched.
    extent = max(abs(x) for level in stats.values()
                 for bound in ("minimum", "maximum") for x in level[bound])
    unit = 1
    while extent > 32 * unit:
        unit *= 2
    return unit


def _fit_positions(packet, stats):
    unit = metres_per_unit(stats)
    if unit == 1:
        return packet, unit

    data = bytearray(packet)
    offset = model.HEADER.size
    maps, _ = model.META.unpack_from(data, offset)
    offset += model.META.size
    for _ in range(maps):
        width, height = model.IMAGE.unpack_from(data, offset)
        offset += model.IMAGE.size + 4 * width * height
    position = struct.Struct("<3f")
    for _ in range(2):
        (parts,) = model.COUNT.unpack_from(data, offset)
        offset += model.COUNT.size
        for _ in range(parts):
            vertices, indices, *_ = model.BATCH.unpack_from(data, offset)
            offset += model.BATCH.size
            for _ in range(vertices):
                x, y, z = position.unpack_from(data, offset)
                position.pack_into(data, offset, x / unit, y / unit, z / unit)
                offset += model.VERTEX.size
            offset += indices * model.COUNT.size
    check(offset == len(data), "Unexpected SHP1 geometry length")
    payload = memoryview(data)[model.HEADER.size:]
    model.HEADER.pack_into(data, 0, b"SHP1", len(payload), zlib.crc32(payload))
    return bytes(data), unit


def _pack(name):
    check(name in BUNDLED_STUDIES, f"Unknown bundled study: {name}")
    if name in ROOMS:
        spec = room_spec(name)
    elif name in NATIVE_BRIDGE:
        spec = native_spec(name)
    else:
        spec = library.specification(name)
    directory, stats = library.audited(spec, library.BUNDLED)
    reduced = _reductions(name, stats)
    packet = model.encode(spec, directory, stats, half_size_maps=reduced)
    check(len(packet) < model.MAX_PAYLOAD, "Packet reaches 32 MiB")
    packet, unit = _fit_positions(packet, stats)
    near, far = stats["near"], stats["far"]
    result = Result(name, near["triangles"], far["triangles"], near["batches"],
                    len(packet), unit, reduced)
    return packet, result, (len(near["textures"]), spec["levels"][0]["min_height_px"])


def pack_study(name):
    """Return a bundled packet, independent of local review selections."""
    return _pack(name)[0]


def verify_all(names=None, *, report=None):
    """Compile once and round-trip each packet, retaining only the audit rows."""
    from tests.test_renderer import HERE, compile_fixture

    if names is None:
        _check_inventory()
        names = BUNDLED_STUDIES
    results = []
    failures = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        reader = root / ("shape.exe" if os.name == "nt" else "shape")
        compile_fixture(HERE / "renderer" / "shape.cpp", reader)
        path = root / "study.pack"
        for name in names:
            try:
                packet, row, metadata = _pack(name)
                path.write_bytes(packet)
                del packet
                run = subprocess.run([reader, path.name], cwd=root, check=True,
                                     capture_output=True, text=True, timeout=30)
                check(tuple(map(int, run.stdout.split())) == (*metadata, row.near, row.far),
                      "C++ reader disagrees with GLB audit")
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                failures.append(f"{name}: {exc}")
                if report:
                    report(f"FAIL {BUNDLED_STUDIES.get(name, 'unknown')} {name} {exc}")
                continue
            results.append(row)
            if report:
                report(f"PASS {BUNDLED_STUDIES[name]} {name} {row.near} {row.far} {row.batches} "
                       f"{row.size} {row.metres_per_unit} {', '.join(row.reduced) or '-'}")
    check(not failures, "\n".join(failures))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["audit"])
    parser.parse_args()
    print("Status Category Study Near Far Batches Bytes Metres/unit Reduced")
    try:
        rows = verify_all(report=print)
    except (SkipTest, ValueError, AssertionError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Audit failed: {exc}\n")
    sizes = [row.size for row in rows]
    print(f"{len(rows)}/{len(BUNDLED_STUDIES)} passed, bytes min {min(sizes)} "
          f"max {max(sizes)} total {sum(sizes)}")


if __name__ == "__main__":
    main()
