"""Generate engine_catalog.h from local, read-only retail metadata and study exports.

Coordinates are uncentred runtime PAK units (16.16 divided by 65536). At 0x4B43B0
the local float triplet at +24h,+28h,+2Ch feeds successive columns of the
matrix at 0x62C100. Translation is added afterwards. Do not apply the
screen-space horizontal reflection used by the Glide replay fixtures.
"""
from collections import defaultdict
from pathlib import Path
import re

import numpy as np

from tools.probe import unpack_glb
from tools.studio import library, ocf_probe as probe
from . import fleet_packs, registry, world_packs as world

HEADER = Path(__file__).with_suffix(".h")
FLY = dict(kite="ORION", sable="WASP", poseidon="CLAW", pegasus="BLADE",
           phoenix="PHOENIX", archangel="PEGASUS", cutlass="CUTLESS",
           battleaxe="MOHAWK", mace="MACE", claymore="SCARAB", warhammer="WARHAMMR")
FILES = dict(world.HULL_FILES, **fleet_packs.HULL_FILES, kite="LabShape.pack", sable="LabSable.pack")
# Conservative protection includes doors and docking modules.
BAYS = set("BAYCLSD GCBAY2 IBDOCK IBDBAY GCBAY1 HANGER FRNTHANG MYSTHANG BHANGB BHANGA "
           "IHUBBAY HUBHANG BLANDBAY BAYOPEN IVGBAY GALSTBAY ILANDBAY BDBAY AGTHANG GALHNGA GALHNGB".split())


RETAIL_DRIVES = world.RETAIL_DRIVES


def near(name):
    """Read the float positions copied by model.geometry with registry's binary divisor."""
    directory = world.HERE.parents[1] / "assets/studies" / name / "r01"
    doc, blob = unpack_glb((directory / "near.glb").read_bytes())
    points = []
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            a = doc["accessors"][prim["attributes"]["POSITION"]]
            view = doc["bufferViews"][a["bufferView"]]
            if (a["componentType"], a["type"], view.get("byteStride", 12)) != (5126, "VEC3", 12):
                raise ValueError(name)
            start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
            points.append(np.frombuffer(blob, "<f4", 3*a["count"], start).reshape(-1, 3))
    return np.concatenate(points).astype(float) / registry.metres_per_unit(world.packet_bounds(name))


def center(v):
    return (v.min(0) + v.max(0)) / 2


def axes(name, v):
    # Same chord and beam landmarks as the #36 fleet alignment replay.
    x, _, z = v.T
    tail = v[z < z.min() + .01]
    nose = v[z > z.max() - .01]
    tip = np.unique(nose, axis=0).mean(0) if name == "sable" else center(nose)
    if name == "kite":
        beam = center(tail[tail[:, 0] > 0]) - center(tail[tail[:, 0] < 0])
    else:
        beam = center(v[x > x.max() - .01]) - center(v[x < x.min() + .01])
    return np.array([beam, tip - center(tail)])


def angles(name, vectors):
    b, c = vectors
    return np.arctan2([b[1], c[1], c[0] if name == "kite" else -b[2]],
                      [b[0], c[2], c[2] if name == "kite" else b[0]])


def fleet_basis(name, points, ref):
    """Solve three angles and three spans simultaneously, keeping columns orthogonal."""
    from scipy.optimize import root
    from scipy.spatial import ConvexHull
    from scipy.spatial.transform import Rotation

    beam = axes(name, points)
    target = angles(name, axes(name, ref))
    span = np.ptp(ref, axis=0)
    hull = points[ConvexHull(points).vertices]

    def matrix(x):
        return Rotation.from_rotvec(x[:3]).as_matrix() * np.exp(x[3:])

    def residual(x):
        m = matrix(x)
        return np.r_[angles(name, beam @ m.T) - target, np.ptp(hull @ m.T, axis=0)/span - 1]

    fit = root(residual, np.r_[np.zeros(3), np.log(span / np.ptp(points, axis=0))])
    if np.max(abs(residual(fit.x))) > 1e-7:
        raise ValueError((name, fit.message))
    result = matrix(fit.x)
    result[abs(result) < 1e-10] = 0
    return result


def calibrate(entries, name, pak):
    if name == "sat2_spy_probe":
        ref = world.opaque_reference(entries, pak).reshape(-1, 3)
        return np.eye(3), np.zeros(3), (ref.min(0), ref.max(0)), False
    if name in ("relay", "mega_gate"):
        from tools.studio.tcg_gates_faithful import assembled_closed_reference
        ref = assembled_closed_reference(entries, pak)
        return (
            np.eye(3, dtype="f") * (2 if name == "relay" else 4),
            np.zeros(3, dtype="f"),
            np.array([ref.min(0), ref.max(0)]),
            False,
        )
    points = near(name)
    if name in FLY or name == "claw_fighter" or pak in RETAIL_DRIVES:
        ref = world.opaque_reference(entries, pak).reshape(-1, 3)
    else:
        ref = world.reference(entries, pak).reshape(-1, 3)
    span = np.ptp(ref, axis=0)
    flat = span < .001 * span.max()
    if name in FLY and pak not in world.NPC_HULLS:
        basis = fleet_basis(name, points, ref)
    else:
        size = np.ptp(points, axis=0)
        scale = np.divide(span, size, where=~flat, out=np.full(3, np.linalg.norm(span)/np.linalg.norm(size)))
        basis = np.diag(scale)
    # probe.xyz already matches the loader at 0x4AFC90 (x, z, -y).
    basis = basis.astype("f")
    mapped = points @ basis.T
    offset = (center(ref) - center(mapped)).astype("f")
    offset[abs(offset) < 1e-10] = 0
    bounds = np.array([ref.min(0), ref.max(0)])
    measured = mapped + offset
    delta = abs(np.array([measured.min(0), measured.max(0)]) - bounds)
    if not (np.linalg.det(basis) > 0 and np.isfinite(delta).all()
            and delta[:, ~flat].max() < .0005):
        raise ValueError((name, delta))
    return basis, offset, bounds, flat.any()


def inventory(entries):
    # Count actual PART instances, not unused aliases in PAKS.
    owners = defaultdict(set)
    groups = {}
    for ocf in sorted(k for k in entries if k.endswith(".OCF")):
        config = probe.config(entries[ocf])
        keys = {key.upper(): pak.upper() for _, (key, pak, *_) in config["PAKS"]}
        parts = {}
        for group, fields in config.items():
            if group.startswith("PART_"):
                row = dict(fields)
                pak = keys[row["PAK"][0].upper()]
                parent = row["ATTACH"][0].upper() if "ATTACH" in row else None
                parts[row["NAME"][0].upper()] = (pak, parent)
                owners[pak].add(ocf)
        groups[ocf] = parts
    return groups, owners


def studies(groups):
    if set(FLY) != set(library.FLYABLE) or FILES.keys() != registry.BUNDLED_STUDIES.keys():
        raise ValueError("Study registry changed")
    sources = {k: v+".PAK" for k, v in FLY.items()}
    sources.update(world.SOURCES)
    for name, default in world.VARIANTS.items():
        sources.setdefault(name, sources[default])
    for name, key in sources.items():
        if key in groups and len(groups[key]) == 1:
            key = next(iter(groups[key].values()))[0]
        if key not in world.PASSTHROUGH:
            yield name, key
    for pak, name in world.NPC_HULLS.items():
        yield name, pak


STARBASES = {f"SBASE_{k}.OCF" for k in "BEFGMN"} | {"SBASE_DB.OCF", "SBASE_DG.OCF", "MIRVISTA.OCF", "GANYMEDE.OCF", "ATLCITY.OCF"}


def docking_sockets(ocf, assembled, parts):
    if ocf not in STARBASES:
        return
    for key, part in assembled.items():
        fields = part["fields"]
        for tag in ("DOCK", "LAND_DOCK", "LAUNCH_DOCK"):
            if tag in fields:
                index = fields[tag][0]
            elif ocf == "MIRVISTA.OCF" and parts[key][0] == "ILANDBAY.PAK" and tag == "DOCK":
                index = 1
            else:
                continue
            point = part["sockets"][index]
            # OCF gives a point and clearance, no normal. Infer outward from
            # the module centre, after applying its rotation and scale.
            axis = point - part["origin"]
            length = np.linalg.norm(axis)
            if not length > 0:
                raise ValueError((ocf, key, tag))
            yield point, axis / length


def literal(v):
    s = format(v, ".9g")
    return s+"f" if "." in s or "e" in s else s


def vector(a):
    return "{" + ",".join(map(literal, np.asarray(a).flatten())) + "}"


PREAMBLE = """// Generated by python -m tools.glide.engine_catalog. Metadata only.
#pragma once
#include <stdint.h>
#include <string.h>

namespace engine_catalog {
enum Kind : uint8_t { SingleFlyable, SingleWorld, MultiPartUnique, MultiPartShared, LaunchBay };
enum Flag : uint8_t { LaunchBayInterior=1, Flat=2, HasVariants=4, Root=8, RetailDrive=16 };
// Singles only: runtime PAK units = row-major basis * SHP1 position + offset.
// Multiply by FixedOne for 16.16 coordinates. Bounds exclude separate drive effects.
// Multi-part entries identify assemblies only. Shared or unregistered owners
// have null study and packFile. Never draw a whole assembly for a child.
constexpr float FixedOne = 65536.f;
struct Entry {
    const char* pak;
    const char* study;
    const char* packFile;
    Kind kind;
    uint8_t flags;
    float basis[9], offset[3], retailMin[3], retailMax[3];
};
struct OwnerMask { uint64_t bits[2]; };
// Indices into entries and parts. Parent is an absolute part index, -1 for roots.
// origin is in assembly space, local is in the parent's unscaled local frame.
struct Part { int pak, parent; double origin[3], local[3]; };
struct Dock { float point[3], outward[3]; };
struct Assembly {
    const char *ocf, *study, *packFile;
    int first, count;
    float scale[3], offset[3], rootScale;
    int firstDock, dockCount;
};
// Restore only the exact binary packet divisor. Never center a BAS room.
struct HangarRoom { const char *pak, *packFile; float scale; };
constexpr HangarRoom hangarRooms[] = {
@ROOMS@
};
struct Subsystem { const char *pak, *packFile; };
constexpr Subsystem subsystems[] = {
@SUBSYSTEMS@
};
static inline const HangarRoom* findRoom(const char* name) {
    if (!name) return nullptr;
    for (const auto& room:hangarRooms) {
        const char* p=name;
        const char* key=room.pak;
        while (*p && (*p>='a' && *p<='z' ? *p-'a'+'A' : *p)==*key) { ++p; ++key; }
        if (!*p && !*key) return &room;
    }
    return nullptr;
}

// Opt out only after both LODs clear the launch and arrival sightlines.
struct DockPolicy { const char* ocf; bool certified; };
constexpr DockPolicy dockPolicies[] = {
    {"SBASE_E.OCF",true}, {"SBASE_N.OCF",true}, {"SBASE_G.OCF",true},
    {"SBASE_B.OCF",true}, {"SBASE_F.OCF",true}, {"SBASE_M.OCF",true},
    {"SBASE_DB.OCF",true}, {"SBASE_DG.OCF",true},
};
static inline bool certifiedDock(const Assembly& a) {
    for (const auto& policy:dockPolicies)
        if (!strcmp(policy.ocf,a.ocf)) return policy.certified;
    return false;
}
"""

LOOKUP = """
static inline const Entry* find(const char* pakName) {
    if (!pakName || !*pakName) return nullptr;
    char key[32];
    unsigned n=0;
    for (; *pakName; ++pakName) {
        if (n >= sizeof(key)-1) return nullptr;
        const char c=*pakName;
        key[n++]=char(c>='a' && c<='z' ? c-'a'+'A' : c);
    }
    key[n]=0;
    if (!strchr(key,'.')) {
        if (n+5 > sizeof(key)) return nullptr;
        memcpy(key+n,".PAK",5);
    }
    // Study-name compatibility alias. The Mako's retail filename is WASP.
    if (!strcmp(key,"SABLE.PAK")) memcpy(key,"WASP.PAK",9);
    int lo=0, hi=ENTRY_COUNT;
    while (lo<hi) {
        const int mid=lo+(hi-lo)/2;
        const int cmp=strcmp(key,entries[mid].pak);
        if (!cmp) return &entries[mid];
        if (cmp<0) hi=mid;
        else lo=mid+1;
    }
    return nullptr;
}
} // namespace engine_catalog
"""


def generate(entries):
    groups, owners = inventory(entries)
    # Parse all available PAKs, including standalone effects. Four gate
    # animation containers have no supported mesh block in the archive reader.
    from tachyon.archive import FormatError
    for pak in sorted(k for k in entries if k.endswith(".PAK")):
        try:
            meshes = probe.model(entries[pak], None)[0]
            if pak in RETAIL_DRIVES and not any(world.engine_card(pak, t, f) for *_, mats in meshes for t, _, _, f in mats):
                raise ValueError(f"No propulsion in {pak}")
        except FormatError:
            if not re.fullmatch("[SM]GAT(OPEN|CLSD)[.]PAK", pak):
                raise
    protected = {stem+".PAK" for stem in BAYS}
    for ocf, parts in groups.items():
        for group, fields in probe.config(entries[ocf]).items():
            row = dict(fields)
            if group.startswith("PART_") and row.keys() & {"DOCK", "LAND_DOCK", "LAUNCH_DOCK"}:
                protected.add(parts[row["NAME"][0].upper()][0])
    by_source = defaultdict(list)
    for name, source in studies(groups):
        by_source[source].append(name)
    # SAT2 and the subsystem kit use native PAK units and origin. They
    # remain optional until their independently authored packets are staged.
    by_source["SAT2.PAK"].append("sat2_spy_probe")
    singles = {s for s in by_source if s.endswith(".PAK")}
    multi = by_source.keys() - singles
    roots = {pak for ocf in multi for pak, parent in groups[ocf].values() if parent is None}
    names = sorted(singles | protected | owners.keys())
    index = {pak: i for i, pak in enumerate(names)}
    ocfs = list(groups)
    if len(ocfs) > 128:
        raise ValueError("Owner mask overflow")
    rows, variants, masks, parts, assemblies = [], [], [], [], []
    counts = defaultdict(int)

    def identity(name):
        if name == "sat2_spy_probe":
            return '"sat2_spy_probe","Lab_sat2_spy_probe.pack"'
        return f'"{name}","{FILES[name]}"' if name else "nullptr,nullptr"

    for pak in names:
        drive = 16 if pak in RETAIL_DRIVES else 0
        parents = owners[pak]
        mask = sum(1 << ocfs.index(o) for o in parents)
        masks.append(f'    {{{{0x{mask & ((1<<64)-1):016x}ULL,0x{mask>>64:016x}ULL}}}}, // {pak}')
        if pak in singles:
            for i, name in enumerate(by_source[pak]):
                basis, offset, bounds, flat = calibrate(entries, name, pak)
                kind = "SingleFlyable" if name in FLY and pak not in world.NPC_HULLS else "SingleWorld"
                flags = drive + 2*int(flat) + 4*(len(by_source[pak]) > 1)
                values = ",".join(map(vector, (basis, offset, *bounds)))
                (variants if i else rows).append(
                    f'    {{"{pak}",{identity(name)},{kind},{flags},{values}}},')
                counts[kind] += 1
        else:
            kind = "LaunchBay" if pak in protected else (
                "MultiPartShared" if len(parents) > 1 else "MultiPartUnique")
            flags = drive + int(pak in protected) + 8*(pak in roots)
            choices = by_source.get(next(iter(parents)), []) if len(parents) == 1 else []
            flags += 4*(len(choices) > 1)
            who = identity(choices[0] if choices else None)
            rows.append(f'    {{"{pak}",{who},{kind},{flags},{{}},{{}},{{}},{{}}}},')
            counts[kind] += 1

    docks = []
    for ocf in sorted(multi):
        # Follow world.reference's TRENG socket correction, keeping the
        # original PAK name for lookup and ownership.
        archive = {**entries, "TRENG.PAK": entries["TRENGN.PAK"]} if ocf == "EDDIE.OCF" else entries
        assembled = world.assemble(archive, ocf)
        first_dock = len(docks)
        for point, axis in docking_sockets(ocf, assembled, groups[ocf]):
            docks.append(f'    {{{vector(point)},{vector(axis)}}}, // {ocf}')
        root_scale = next(iter(assembled.values()))["fields"]["SCALE"][0]
        first = len(parts)
        ids = {}
        for key, (pak, parent) in groups[ocf].items():
            origin = assembled[key]["origin"]
            local = origin
            if parent:
                base = assembled[parent]
                local = np.linalg.solve(base["matrix"], origin - base["origin"])
            ids[key] = len(parts)
            parts.append(f'    {{{index[pak]},{ids[parent] if parent else -1},'
                         f'{vector64(origin)},{vector64(local)}}},')
        ref = probe.triangles(assembled).reshape(-1, 3)
        for name in by_source[ocf]:
            # The bridge skips the default row for ZEUS.DES. Keep its selector
            # distinct but use the same GalSpan packet and fit for both rows.
            hull = "galspan_carrier" if name == "zeus_carrier" else name
            points = near(hull)
            scale = np.ptp(ref, axis=0) / np.ptp(points, axis=0)
            offset = center(ref) - center(points * scale)
            selector = f'"{name}","{FILES[hull]}"'
            assemblies.append(f'    {{"{ocf}",{selector},{first},{len(ids)},{vector(scale)},{vector(offset)},'
                              f'{literal(root_scale)},{first_dock},{len(docks)-first_dock}}},')

    # Library counts include offline studies. Extra NPC bindings reuse studies.
    counts = dict(STUDY_COUNT=len(FILES), SINGLE_PAK_COUNT=len(singles),
                  SINGLE_STUDY_COUNT=len(FILES)-len(assemblies), MULTI_PAK_COUNT=len(assemblies),
                  ASSEMBLY_COUNT=len(multi), ENTRY_COUNT=len(rows), PART_COUNT=len(parts),
                  OCF_COUNT=len(ocfs), SINGLE_FLYABLE_COUNT=counts["SingleFlyable"],
                  SINGLE_WORLD_COUNT=counts["SingleWorld"], UNIQUE_COUNT=counts["MultiPartUnique"],
                  SHARED_COUNT=counts["MultiPartShared"], LAUNCH_BAY_COUNT=counts["LaunchBay"])
    rooms = []
    for name, pak in world.HANGARS.items():
        scale = world.dimensions(name)[0] / registry.room_spec(name)["retail"]["m_per_unit"]
        rooms.append(f'    {{"{pak}","{FILES[name]}",{literal(scale)}}},')
    subsystems = [f'    {{"{pak}.PAK","Lab_cap_{study}.pack"}},'
                  for pak, study in world.SUBSYSTEMS.items()]
    preamble = PREAMBLE.replace("@ROOMS@", "\n".join(rooms)).replace("@SUBSYSTEMS@", "\n".join(subsystems))
    lines = [preamble] + [f"constexpr int {k} = {v};" for k, v in counts.items()]
    for declaration, data in [("Entry entries", rows), ("Entry variants", variants),
                              ("const char* ocfs", [f'    "{s}",' for s in ocfs]),
                              ("OwnerMask owners", masks), ("Part parts", parts),
                              ("Dock docks", docks), ("Assembly assemblies", assemblies)]:
        lines += [f"constexpr {declaration}[] = {{", *data, "};"]
    # The isolated x86 build stages engine_catalog.h as a single metadata
    # unit. Embed the generated socket header so its bytes are pinned too.
    drives = HEADER.with_name("npc_drives.h").read_text("ascii")
    return "\n".join([*lines, LOOKUP, drives])


def vector64(v):
    return "{" + ",".join(format(x, ".17g") for x in v) + "}"


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare without writing")
    args = parser.parse_args()
    with probe.retail() as archive:
        generated = generate(archive).encode("ascii")
    if args.check:
        if generated != HEADER.read_bytes():
            parser.error("Stale engine catalog")
    else:
        HEADER.write_bytes(generated)
