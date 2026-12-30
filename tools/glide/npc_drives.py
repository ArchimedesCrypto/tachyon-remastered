"""Generate reviewed axial bell sockets in the same coordinates as SHP1 packets."""
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from tools.probe import accessor, unpack_glb
from tools.studio import ocf_probe as probe
from . import engine_catalog as catalog, registry, world_packs as world


# Number of aft Drive islands, reviewed against the study authors' geometry.
# Ignore forward running lights and secondary concentric rings.
BELLS = {
    "armon_patroli": 2, "bora_carrier": 2, "bora_cruiser": 3, "bora_destroyer": 2,
    "bora_frigate": 2, "bora_minelayer": 2, "galspan_carrier": 6, "galspan_cruiser": 3,
    "galspan_destroyer": 4, "galspan_miner": 2, "haven": 3, "heavy_freighter": 2,
    "ibis": 4, "light_freighter": 2, "luxury_liner": 2, "minelayer_vessel": 4,
    "science_vessel": 3, "star_patrol_capital": 4, "tycho_brahe": 2,
    "baronial_shuttle": 4, "bora_dagger": 4, "bora_leviathan": 2, "bora_miner": 2,
    "cassitor_drone": 2, "hajod_fighter": 3, "merc_corvus": 6, "merc_dart": 4,
    "merc_piranha": 2, "pirate_demon": 3, "pirate_manta": 2, "pirate_shrike": 4,
    "ripper_fighter": 2, "shuttle_medium": 4, "shuttle_small": 3,
    "star_patrol_enforcer": 6, "void_pirate": 4, "worker_drone": 2, "manta_fighter": 2,
}

# x, height, aft lip Z, clear radius in authored metres. These use the actual
# bell recesses instead of indicators, overlapping sleeves or the camera ring.
OVERRIDES = {
    "mineral_mining_vessel": [(x, y, -92.45, 3.8) for x in (-10, 10) for y in (-6.65, 8.45)],
    "sistine_barge": [(x, -26.1, -105.84, 2.4) for x in (-31.75, 31.75)],
    "sol_shuttle_exile": [(x, y, -13.7, .45) for x in (-1.3, 1.3) for y in (-1.04, .94)],
    "tns_inquirer": [(0, 1, -16.3, 1.55)],
    "deliverance": [(x, -54.43, -75.2, 16) for x in (-159.88, 157.98)],
    "valiant_fighter": [(x, -54.11, -97.76, 19) for x in (-161, 159.1)],
    "tern": [(0, 1.6184, -14.87, .68), (-1.896, -1.666, -14.87, .68),
             (1.896, -1.666, -14.87, .68)],
    "independent_piranha": [(x, -.05, -3.75, .25) for x in (-.48, .48)],
    "hajod_barracuda": [(x, .55, -8.60, .65) for x in (-1.15, 1.15)],
    "warhammer": [(x, .38, -7.9, .365) for x in (-.5, .5)] +
                 [(x, 0, -1.81, .307) for x in (-2.16, 2.16)],
}


def geometry(name, level):
    path = world.HERE.parents[1] / "assets/studies" / name / "r01" / (level + ".glb")
    doc, blob = unpack_glb(path.read_bytes())
    for mesh in doc["meshes"]:
        prim, = mesh["primitives"]
        points = np.asarray(accessor(doc, blob, prim["attributes"]["POSITION"], "VEC3"))
        faces = np.asarray(accessor(doc, blob, prim["indices"], "SCALAR")).reshape(-1, 3)
        yield doc["materials"][prim["material"]]["name"], points[faces]


def bells(name, far):
    if name in OVERRIDES:
        return OVERRIDES[name]
    vertices, ids = np.unique(far["Drive"].reshape(-1, 3).round(5), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges = coo_matrix((np.ones(ids.size), (ids.flatten(), np.roll(ids, 1, 1).flatten())),
                       shape=(len(vertices), len(vertices)))
    count, labels = connected_components(edges, directed=False)
    islands = sorted((vertices[labels == k] for k in range(count)), key=lambda v: v[:, 2].min())
    if count < BELLS[name]:
        raise ValueError(name)
    return [(*catalog.center(v)[:2], v[:, 2].min(), .42 * min(np.ptp(v, 0)[:2]))
            for v in islands[:BELLS[name]]]


def aft_surface(tris, x, y):
    """Outermost intersection along -Z, including shared triangle edges."""
    a, b, c = tris.transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0]*v[:, 1] - u[:, 1]*v[:, 0]
    dx, dy = x - a[:, 0], y - a[:, 1]
    with np.errstate(divide="ignore", invalid="ignore"):
        s = (dx*v[:, 1] - dy*v[:, 0])/det
        t = (dy*u[:, 0] - dx*u[:, 1])/det
        hit = (s >= -1e-7) & (t >= -1e-7) & (s+t <= 1.0000001)
    return (a[hit, 2] + s[hit]*u[hit, 2] + t[hit]*v[hit, 2]).min(initial=np.inf)


def sockets(name):
    far = dict(geometry(name, "far"))
    tris = np.concatenate([*far.values(), *(v for _, v in geometry(name, "near"))])
    points = tris.reshape(-1, 3)
    unit = registry.metres_per_unit(world.packet_bounds(name))
    span = np.ptp(points[:, 2])
    for x, y, z, r in bells(name, far):
        # Clear the recessed face AND its surrounding lip on both meshes.
        local = points[(points[:, 0]-x)**2 + (points[:, 1]-y)**2 <= (1.6*r)**2]
        lip = min(z, aft_surface(tris, x, y), local[:, 2].min(initial=np.inf))
        if r <= 0 or not np.isfinite(lip):
            raise ValueError(name)
        idle = max(2*r, .045*span)
        travel = max(6*r, .33*span)
        yield (x/unit, y/unit, (lip-.06*r)/unit, 0, 0, -1, r/unit, idle/unit, travel/unit)


def materials(entries):
    tags = set()
    for pak in world.RETAIL_DRIVES | {stem+".PAK" for stem in catalog.FLY.values()}:
        entry = entries[pak]
        for level in range(entry.fields(44, "I")[0]):
            for *_, ids, mats in probe.model(entry, None, level=level)[0]:
                for j, (tag, _, _, flags) in enumerate(mats):
                    if j in ids and world.engine_card(pak, tag, flags):
                        tags.add(tag.decode().split(".")[0])
    return sorted(t for t in tags if not t.startswith(("OIRING", "DISCLIT")))


def generate(entries):
    groups, _ = catalog.inventory(entries)
    names = {name for name, source in catalog.studies(groups)
             if source in world.RETAIL_DRIVES or any(p in world.RETAIL_DRIVES
                                                     for p, _ in groups.get(source, {}).values())}
    # ZEUS uses the GALCARRI packet, including its normalized coordinates.
    names.remove("zeus_carrier")
    if names != BELLS.keys() | OVERRIDES.keys():
        raise ValueError(names ^ (BELLS.keys() | OVERRIDES.keys()))
    rows = ["""// Generated by python -m tools.glide.npc_drives. Metadata only.
#ifndef TACHYON_NPC_DRIVES_H
#define TACHYON_NPC_DRIVES_H
#include <cstring>
namespace npc_drives {
struct Socket { double x,y,z,dx,dy,dz,bore,idleLength,travelLength; };
struct Hull { const char* name; unsigned count; Socket sockets[8]; };
constexpr Hull hulls[] = {"""]
    for name in sorted(names):
        data = list(sockets(name))
        rows.append(f'    {{"{name}",{len(data)},{{')
        for values in data:
            rows.append("        {" + ",".join(f"{v:.9g}" for v in values) + "},")
        rows.append("    }},")
    rows.extend(["};", "constexpr const char* materials[] = {"])
    rows.extend(f'    "{tag}",' for tag in materials(entries))
    rows.append("""};
inline const Hull* find(const char* study) {
    if (!study) return nullptr;
    if (!std::strcmp(study,"zeus_carrier")) study="galspan_carrier";
    for (const auto& h:hulls) if (!std::strcmp(h.name,study)) return &h;
    return nullptr;
}
}
#endif""")
    return "\n".join(rows)+"\n"


if __name__ == "__main__":
    with probe.retail() as archive:
        Path(__file__).with_suffix(".h").write_bytes(generate(archive).encode("ascii"))
