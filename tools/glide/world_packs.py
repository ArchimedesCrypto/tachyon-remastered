"""Local world pack inventory and read-only retail signature audit."""
from pathlib import Path
import re

from . import registry

HERE = Path(__file__).resolve().parent
DEPLOYED = {
    "inertial_mine": "MINEINRT.PAK", "power_mine": "MINEPWER.PAK",
    "remote_mine": "MINEREMT.PAK", "shield_mine": "MINESHLD.PAK",
    "training_mine": "SGPOD.PAK",
}
HULL_FILES = {n: f"Lab_{n}.pack" for n, group in registry.BUNDLED_STUDIES.items() if group != "flyable"}
PROFILES = {n: path for n, path in HULL_FILES.items() if n not in registry.BRIDGE_ONLY}
STATION_KITS = ("mira_vista_shipyard", "atlantic_casino", "ganymede_station")
# Shared exteriors have one default. Tern is an alternative freighter study.
VARIANTS = {"zeus_carrier": "galspan_carrier", "manta_fighter": "pirate_manta",
            "tern": "light_freighter", "claw_fighter": "poseidon",
            # All three use the same opaque DB1_H mesh. Their overlays belong to combat VFX.
            "debris_hull_2": "debris_hull_1", "debris_hull_3": "debris_hull_1"}
ASSEMBLIES = """
armon_patroli EDDIE
bora_carrier BORCARRI
bora_cruiser BORCRUIS
bora_destroyer BORADEST
bora_frigate BORAFRIG
bora_minelayer BORMINEL
deliverance DELIVER
galspan_carrier GALCARRI
galspan_cruiser GALCRUIS
galspan_destroyer GALDEST
galspan_miner GALMINE
haven MEDFRIG
heavy_freighter HVYFRTR
ibis GALFRIG
light_freighter LTEFRGHT
luxury_liner LUXLINER
minelayer_vessel GENMINEL
mineral_mining_vessel GENMINET
science_vessel SCIVESS
sistine_barge SCBARGE
star_patrol_capital THREGATON
tycho_brahe TYCHO
valiant_fighter VALIANT
alpha_starbase SBASE_N
liberty_starbase SBASE_DB
hellas_starbase SBASE_DG
independent_shipyard SHIPYRD3
independent_construction CONSTRC1
pirate_landing_platform PLTFRM1
galspan_space_station GSTATN1
independence_base INDPNDCE
galspan_research GRSRCH1
atlantic_casino ATLCITY
baron_hajod_station HAJOD
bora_station SBASE_B
cassitor_station CASSTAT
colony_station COLONY1
frontier_starbase SBASE_F
galspan_station SBASE_G
ganymede_station GANYMEDE
gun_platform GUNPLAT1
halley_research HALIRES
mad_pirate_station MPIRATES
medical_facility MEDICAL1
mira_vista_shipyard MIRVISTA
mystery_starbase SBASE_M
orbital_shipyard SHIPYRD1
redship_casino RCASINO
repair_platform ILPLTFR3
singularity_array CASARRAY
sol_starbase SBASE_E
starbase_tower SPSTATN
tunnel_asteroid ROIDHO1
credit_dropoff GOAL
mars_billboard MARSBB
asteroid_city_tunnel BGROID
"""
PACKAGES = """
baronial_shuttle BARSHUT
bora_dagger TERMITE
bora_leviathan TANK
bora_miner DRONE
cassitor_drone BOTB
hajod_barracuda HAJOD2
hajod_fighter HAJOD1
independent_piranha INDH
merc_corvus CORVUS
merc_dart DART
merc_piranha PIRANHA
pirate_demon DEMON
pirate_manta MANTA
pirate_shrike RIPPER
ripper_fighter PIR2
shuttle_medium SHUTTLE
shuttle_small EPOD
sol_shuttle_exile SOLSHUT
spy_probe SAT1
star_patrol_enforcer SOLPATRL
tns_inquirer INQUIRER
void_pirate PIRATE
worker_drone BOTA
accelerator_ring ACLRNG
malkar_sistine_chapel SISTINE
mega_gate MEGAGATE
relay STARGATE
asteroid_brown ROIDD
asteroid_green ROIDJ
asteroid_grey ROIDC
asteroid_ice ICEROID1
space_junk JNK06
boo_special_object SBOO
cargo_crate CRATE6
cargo_medical CRATE5
comms_satellite SENSORBX
credit_crystal GCRYSTAL
mission_core_crystal WCRYSTAL
nav_buoy BOUY
training_beacon EBEACON
laser_mine POWRMINE
space_mine INRTMINE
space_torpedo SECOTORP
powerup_core PWRUPHUL
debris_hull_1 DEBRIS1
debris_hull_2 DEBRIS2
debris_hull_3 DEBRIS3
debris_shard_1 DBSHARD1
debris_shard_2 DBSHARD2
debris_shard_3 DBSHARD3
debris_shard_4 DBSHARD4
debris_small_1 SDEBRIS1
debris_small_2 SDEBRIS2
debris_rock_1 RDEBRIS1
debris_rock_2 RDEBRIS2
asteroid_field_a ROIDA
asteroid_field_b ROIDB
asteroid_field_e ROIDE
asteroid_field_f ROIDF
asteroid_field_h ROIDH
asteroid_field_i ROIDI
asteroid_field_k ROIDK
asteroid_field_n ROIDN
asteroid_ice_2 ICEROID2
asteroid_mover MOVEROID
asteroid_belt_cluster ROIDBELT
asteroid_crystal_7 CROID7
asteroid_crystal_8 CROID8
asteroid_gravity_1 MPGROID1
asteroid_gravity_2 MPGROID2
asteroid_gravity_3 MPGROID3
space_junk_03 JNK03
space_junk_04 JNK04
space_junk_05 JNK05
space_junk_07 JNK07
space_junk_08 JNK08
space_junk_09 JNK09
space_junk_10 JNK10
"""
SOURCES = {name: stem + ext for table, ext in ((ASSEMBLIES, ".OCF"), (PACKAGES, ".PAK"))
           for name, stem in map(str.split, table.strip().splitlines())}


SOURCES.update(DEPLOYED)
# These BAS rooms have descriptor-local origins and never participate in
# world landmark matching or whole-assembly substitution.
HANGARS = registry.ROOMS
SUBSYSTEMS = dict(zip(
    "FRGTRT FRGTRTD FRGTRTBA FRGTRTBC FRGTRTBD WGENTR SGENTR GENRTR FRIGTWR".split(),
    "turret_single turret_double beam_a beam_c beam_d weapon_gen shield_gen power_gen tycho_tower".split(),
    strict=True))
# Keep study references for offline sizing, but never substitute the dust billboard.
PASSTHROUGH = {"MOVEROID.PAK"}
NPC_HULLS = {"GALSHUTT.PAK": "shuttle_medium", "BORASHUT.PAK": "shuttle_medium",
             "SUSANB.PAK": "warhammer"}
# Descriptor exterior PAK/PAL pairs. The runtime hashes the uploaded index
# plane, so a palette substitution matters only when indices are translated.
TRAINING = {"PIRANHA.PAK": "PIRANHA.PAL", "SGPOD.PAK": "SGPOD.PAL",
            "DRONE.PAK": "DRONE.PAL", "EBEACON.PAK": "EBEACON.PAL"}
MINE_LIGHTS = (b"GPLAS_", b"MINEPZ", b"ESMRTD", b"REMTMT2", b"REMTL2")
BEACONS = "BOUY BEACN2 BEACN3 BEACN4 BEACNBLU BEACNRED BEACNWHT BEACNYEL".split()


def reserved(*, combat=True):
    from . import media_pack, ui_icons
    tags = {tag for module in (media_pack, ui_icons) for _, tag, _ in module.SLOTS}
    tags.add(media_pack.FINA_CLEAR)
    tables = ("deck", "map_keys", "terminal_keys", "frontend_keys", "sky_keys",
              "shipyard_views_keys", "ui_widgets_keys",
              "portrait_keys", "encyclopedia_keys", "fleet_hulls", "sable", "registration", "light")
    if combat:
        tables += ("combat_vfx_keys",)
    for table in tables:
        tags.update(int(tag, 16) for tag in re.findall(r"0x([\da-f]+)ULL", (HERE/(table+".h")).read_text(), re.I))
    tags.update(int(line.split(",")[1], 16) for line in
                (HERE.parents[1]/"art/surface-bindings.csv").read_text().splitlines()[1:])
    return tags


def textures(entry, palette=None, *, per_texture=False):
    """Index hashes only. Include original indices and known reserved-colour remaps."""
    offset, = entry.fields(60, "I")
    if not offset:
        return
    count, = entry.fields(offset, "I")
    offset += 4
    tables = {bytes(range(256))}
    for i in range(count):
        name, embedded, flags, w, h, size = entry.fields(offset, "12sHHIII")
        offset += 28
        runs = iter(entry.read(offset, size))
        offset += size
        if embedded:
            if not i or per_texture:
                # Some multi-image modules use a different embedded palette
                # for every index plane. Do not reuse the previous translation.
                tables = {bytes(range(256))}
                import numpy as np
                rgb = np.frombuffer(entry.read(offset, 768), "u1").astype("i4").reshape(256, 3)
                for limit in (216, 218, 234):
                    d = rgb[limit:, None] - rgb[None, 1:limit]
                    tables.add(bytes(range(limit)) + bytes((1 + (d*d).sum(2).argmin(1)).tolist()))
                if palette is not None:
                    external = np.frombuffer(palette.read(palette.size-768, 768), "u1").astype("i4").reshape(256, 3)
                    if not np.array_equal(rgb, external):
                        for limit in (216, 218, 234, 256):
                            d = rgb[1:, None] - external[None, 1:limit]
                            tables.add(b"\0" + bytes((1 + (d*d).sum(2).argmin(1)).tolist()))
                            if limit < 256:
                                d = external[limit:, None] - external[None, 1:limit]
                                tables.add(bytes(range(limit)) + bytes((1 + (d*d).sum(2).argmin(1)).tolist()))
            offset += 768
        pixels = bytearray()
        for value in runs:
            if value >= 192:
                pixels.extend([next(runs)] * (value-192))
            else:
                pixels.append(value)
            if len(pixels) >= w*h:
                break
        # v2002 SDEBRIS counts a PCX palette marker in the encoded length.
        # Check the trailer only after decoding the complete index plane.
        trailer = bytes(runs)
        if trailer and not (embedded and trailer == b"\x0c" and entry.fields(4, "I") == (0x2002,)):
            continue
        if len(pixels) != w*h:
            continue  # Some animation descriptors contain no index plane.
        for data in {bytes(pixels.translate(t)) for t in tables}:
            tag = 14695981039346656037
            for value in data:
                tag = ((tag ^ value) * 1099511628211) & 0xffffffffffffffff
            yield name.split(b"\0", 1)[0], (tag, w, h)


def surfaces(entries):
    from tools.studio.ocf_probe import config
    table = {}
    blocked = reserved()
    # Beacon cards are additive draws, even when included in station assemblies.
    blocked.update(key[0] for stem in BEACONS for name, key in textures(entries[stem+".PAK"])
                   if name.startswith(b"BCN"))
    cache = {}
    mira = {row[1].upper(): row[2].upper() for _, row in config(entries["MIRVISTA.OCF"])["PAKS"]}
    for study, source in SOURCES.items():
        if source in PASSTHROUGH or study in registry.BRIDGE_ONLY:
            continue
        owner = VARIANTS.get(study, study)
        # One kit can be installed with different palettes on different stations.
        # Cache the pair or a previous assembly silently wins.
        files = ([(row[1].upper(), row[2].upper()) for _, row in config(entries[source])["PAKS"]]
                 if source.endswith(".OCF") else [(source, TRAINING.get(source))])
        if source == "EDDIE.OCF":
            files.append(("TRENGN.PAK", None))  # Additional engine sockets on the Armon assembly.
        if source == "GANYMEDE.OCF":
            # A module already loaded with another yard's palette keeps
            # that binding. Only share hashes for the very same retail PAK.
            files += [(path, mira[path]) for path, palette in files
                      if path in mira and palette != mira[path]]
            files.append(("IGENTOP.PAK", "SHIPYRD3.PAL"))
        for path, palette in files:
            if (path, palette) not in cache:
                cache[path, palette] = list(textures(entries[path], entries.get(palette)))
                if palette == "MIRVISTA.PAL" and path in ("INODE3.PAK", "ARENAANT.PAK"):
                    cache[path, palette].extend(textures(entries[path], entries[palette], per_texture=True))
            for name, key in cache[path, palette]:
                if path in DEPLOYED.values() and name.startswith(MINE_LIGHTS):
                    continue
                if source.startswith("DEBRIS") and name != b"DB1_H.PCX":
                    continue
                if key[0] not in blocked:
                    table.setdefault(key, set()).add(owner)
    return table

def effect_keys(entries):
    blocked = reserved()
    keys = {}
    for effect, stems in enumerate(("GATE_WAY MGATEWAY", "BURNCARD", "MISLSMOK SMISSMOK TMISSMOK HROKSMOK SROKSMOK",
                                    "EMPBURST", "GATE_FLR MGATEFLR")):
        for stem in stems.split():
            for name, key in textures(entries[stem+".PAK"]):
                role = 4 if effect == 0 and name.startswith((b"GFLARE", b"MFLARE")) else effect
                if key[0] not in blocked:
                    if keys.setdefault(key, role) != role:
                        raise ValueError("Shared effect texture")
    return keys


# Ship exhaust and dedicated jet modules. Other additive PAKs include
# station signage, gate effects, mines and crystals.
RETAIL_DRIVES = set(NPC_HULLS) | {stem+".PAK" for stem in (
    "TERMITE BARSHUT TANK DRONE BOTB HAJOD1 HAJOD2 INDH CORVUS DART PIRANHA DEMON MANTA RIPPER PIR2 SHUTTLE EPOD "
    "SOLSHUT SOLPATRL INQUIRER PIRATE BOTA BCARTRS BCTHRST BDTHST BMFTHRST BMTHRST FRIGTHR "
    "GCARTRS GCTHRST GDTHSTA GDTHSTB GMFTST1 GMFTST2 GMTHRST HVYFRJET LTFRTJET LUXJET "
    "MFTHRST MNLAYJET MTTHRST SCITRS SINTRS SISBRG TRTHR TYTRS"
).split()}


def engine_card(pak, tag, flags):
    return bool(flags & 0x2000) or (
        pak == "TERMITE.PAK" and flags == 8 and tag in (b"ITHRH.PCX", b"FGLOWGRN.PCX"))


def opaque_reference(entries, pak):
    import numpy as np
    from tools.studio import ocf_probe as probe

    meshes = probe.model(entries[pak], None)[0]
    # Reused fleet packets fit the rigid exterior only, as in fleet_basis.
    if pak in NPC_HULLS:
        meshes = meshes[:1]
    return np.concatenate([v[f[np.array([bool(tag) and not engine_card(pak, tag, flags)
                                         for tag, _, _, flags in mats], bool)[ids]]]
                           for v, _, f, ids, mats in meshes])


def assemble(entries, source):
    if source == "SBASE_DB.OCF":
        from tools.studio.liberty_starbase import liberty_parts
        return liberty_parts(entries)
    if source == "CONSTRC1.OCF":
        from tools.studio.ocf_wave55_bases_a import construction
        return construction(entries)
    from tools.studio import ocf_probe as probe
    return probe.assemble(entries, source)


def reference(entries, source):
    """Measured assembly in the studio frame. Geometry stays in process."""
    from tools.studio import ocf_probe as probe
    import numpy as np
    if source.endswith(".OCF"):
        if source == "EDDIE.OCF":
            entries = {**entries, "TRENG.PAK": entries["TRENGN.PAK"]}
        return probe.triangles(assemble(entries, source))
    if source in RETAIL_DRIVES:
        return opaque_reference(entries, source)
    meshes, _, _ = probe.model(entries[source], {})
    # EBEACON's animated DEBE panels form the lantern itself. Keep them in
    # the measured envelope regardless of the descriptor's palette binding.
    if (source in DEPLOYED.values() or source in ("PIRANHA.PAK", "DRONE.PAK", "BOUY.PAK", "MOVEROID.PAK")
            or source.startswith("DEBRIS")):
        # Additive engine cards and light billboards can extend far past
        # the opaque hull, displacing the landmark origin and inflating scale.
        return np.concatenate([v[f[np.array([not (flags & 0x6000) for _, _, _, flags in mats])[ids]]]
                               for v, _, f, ids, mats in meshes])
    return np.concatenate([v[f] for v, _, f, _, _ in meshes])


def landmarks(entries, source):
    """Like fleet_hulls, keep only isolated edge triples and rounded centroids."""
    import numpy as np
    faces = reference(entries, source)
    lo, hi = faces.min((0, 1)), faces.max((0, 1))
    span = np.linalg.norm(hi-lo)
    edges = np.sort(np.linalg.norm(faces-np.roll(faces, 1, axis=1), axis=2), axis=1)
    scale = 50000/span
    signatures = np.rint(edges*scale).astype(int)
    centers = np.rint((faces.mean(1)-(lo+hi)/2)*scale).astype(int)
    marks = []
    ordered = np.argsort(signatures[:, 0], kind="stable")
    by_short = signatures[ordered]
    if source == "MIRVISTA.OCF":
        # All eight isolated faces are on ILANDBAY, a shared, independently
        # placeable kit. Keep *all* occurrences of a few repeated signatures
        # on the towers, arrays and hubs. Runtime resolves them by separation.
        from tools.studio import ocf_probe as probe
        parts = probe.assemble(entries, source)
        keys = np.concatenate([np.repeat(p["key"], len(probe.triangles({k: p})))
                               for k, p in parts.items()])
        for key, copies, limit in (("ICOMTWR.PAK", 3, 6), ("ICOMARAY.PAK", 4, 2),
                                   ("INODE2.PAK", 2, 3)):
            for i in ordered[::-1]:
                if keys[i] != key:
                    continue
                a, b = np.searchsorted(by_short[:, 0], signatures[i, 0] + np.array([-3, 4]))
                group = ordered[a:b][np.abs(by_short[a:b]-signatures[i]).max(1) <= 3]
                if (len(group) != copies or i != group.min() or np.any(keys[group] != key)
                        or np.any(signatures[group] != signatures[i])):
                    continue
                marks.extend((*signatures[j], *centers[j]) for j in group)
                limit -= 1
                if not limit:
                    break
            if limit:
                raise ValueError(f"Missing Mira Vista signatures for {key}")
        return len(faces), span, marks
    for i in ordered[::-1]:
        if signatures[i, 0] < 20:
            break
        a, b = np.searchsorted(by_short[:, 0], signatures[i, 0] + np.array([-3, 4]))
        if np.count_nonzero(np.abs(by_short[a:b]-signatures[i]).max(1) <= 3) == 1:
            marks.append((*signatures[i], *centers[i]))
            if len(marks) == 32:
                break
    return len(faces), span, marks


def station_marks(entries, source):
    """Independent rigid solve when the original tower/platform is clipped."""
    from tools.studio import ocf_probe as probe
    import numpy as np

    parts = probe.assemble(entries, source)
    paths = {k.upper(): path.upper() for _, (k, path, *_) in probe.config(entries[source])["PAKS"]}
    faces = probe.triangles(parts)
    keys = np.concatenate([np.repeat(paths[p["key"]], len(probe.triangles({k: p})))
                           for k, p in parts.items()])
    center = (faces.min((0, 1)) + faces.max((0, 1))) / 2
    scale = 50000 / np.linalg.norm(np.ptp(faces, axis=(0, 1)))
    edges = np.rint(np.sort(np.linalg.norm(faces - np.roll(faces, 1, axis=1), axis=2), axis=1) * scale).astype(int)
    centers = np.rint((faces.mean(1) - center) * scale).astype(int)
    result = []
    # Keep complete signature families, including both landing bays. No
    # observation can be assigned to a particular copy by arrival order.
    if source == "MIRVISTA.OCF":
        plan = (("IHABMAIN", 7, 2), ("IARRAY", 2, 2), ("ILANDBAY", 1, 8), ("INODE2", 2, 3))
    else:
        plan = (("ILANDBAY", 2, 8), ("INODE2", 1, 4), ("ICOMTWR", 1, 12))
    for stem, copies, limit in plan:
        indices = np.flatnonzero(keys == stem + ".PAK")
        for i in indices[np.argsort(-edges[indices, 0], kind="stable")]:
            group = np.flatnonzero(np.abs(edges - edges[i]).max(1) <= 3)
            if (len(group) != copies or i != group.min() or np.any(keys[group] != keys[i])
                    or np.any(edges[group] != edges[i])):
                continue
            result.extend((*edges[j], *centers[j]) for j in group)
            limit -= 1
            if not limit:
                break
        if limit:
            raise ValueError(f"Missing {source} signatures for {stem}")
    return result


def yard_medium_marks(entries):
    """Mixed LOD Mira Vista. Require the same assignments at every matching detail level."""
    import numpy as np
    from tools.studio import ocf_probe as probe

    parts = probe.assemble(entries, "MIRVISTA.OCF")
    ref = probe.triangles(parts)
    center = (ref.max((0, 1)) + ref.min((0, 1))) / 2
    scale = 50000 / np.linalg.norm(np.ptp(ref, axis=(0, 1)))
    chunks, names, levels = [], [], []
    for key, part in parts.items():
        name = part["key"]
        for level in range(min(3, entries[name].fields(44, "I")[0])):
            meshes = probe.model(entries[name], {}, level=level)[0]
            faces = probe.triangles({key: dict(part, meshes=meshes)})
            chunks.append(faces)
            names.extend([name] * len(faces))
            levels.extend([level] * len(faces))
    faces, names, levels = np.concatenate(chunks), np.array(names), np.array(levels)
    edges = np.linalg.norm(faces - np.roll(faces, 1, axis=1), axis=2)
    edges = np.rint(np.sort(edges, axis=1) * scale).astype(int)
    centers = np.rint((faces.mean(1) - center) * scale).astype(int)
    for name, copies, limit in (("ICOMARAY.PAK", 4, 4), ("INODE3.PAK", 8, 2)):
        indices = np.flatnonzero((names == name) & (levels == 1))
        for i in indices[np.argsort(-edges[indices, 0], kind="stable")]:
            near = np.flatnonzero(np.abs(edges - edges[i]).max(1) <= 3)
            group = near[levels[near] == 1]
            if (len(group) != copies or i != group[0] or np.any(names[near] != name)
                    or np.any(edges[near] != edges[i]) or len(set(map(tuple, centers[group]))) != copies
                    or len(set(map(tuple, centers[near]))) != copies):
                continue
            yield from ((*edges[j], *centers[j]) for j in group)
            limit -= 1
            if not limit:
                break
        if limit:
            raise ValueError(f"Missing medium signatures for {name}")


def station_anchors(entries, source):
    """Coarse module centres for an independent check of the entire projection."""
    import numpy as np
    from tools.studio import ocf_probe as probe

    parts = probe.assemble(entries, source)
    faces = probe.triangles(parts)
    center = (faces.min((0, 1)) + faces.max((0, 1))) / 2
    span = np.linalg.norm(np.ptp(faces, axis=(0, 1)))
    modules = [probe.triangles({k: part}) for k, part in parts.items()]
    points = np.array([(m.mean((0, 1)) - center) / span for m in modules if len(m) >= 36])
    # Spread the probes across the assembly, independent of edge uniqueness.
    distance = np.ones(len(points))
    for _ in range(24):
        point = points[distance.argmax()]
        if distance.max() < .075:
            raise ValueError(f"Insufficient separated modules for {source}")
        yield np.rint(point * 100).astype(int)
        distance = np.minimum(distance, np.linalg.norm(points - point, axis=1))


def packet_bounds(name):
    """Use the same bounds and binary divisor as the audited packet writer."""
    from tools.probe import unpack_glb
    bounds = {}
    for level in ("near", "far"):
        doc, _ = unpack_glb((HERE.parents[1]/"assets/studies"/name/"r01"/(level+".glb")).read_bytes())
        positions = [doc["accessors"][p["attributes"]["POSITION"]]
                     for mesh in doc["meshes"] for p in mesh["primitives"]]
        bounds[level] = {key: [fn(a[field][i] for a in positions) for i in range(3)]
                         for key, field, fn in (("minimum", "min", min), ("maximum", "max", max))}
    return bounds


def dimensions(name):
    import math
    bounds = packet_bounds(name)
    return registry.metres_per_unit(bounds), math.dist(bounds["near"]["minimum"], bounds["near"]["maximum"])


def fit_axes(entries, name):
    """Residual local scale after the renderer matches packet and retail diagonals."""
    import numpy as np

    source = VARIANTS.get(name, name)
    if source in ("poseidon", "independent_piranha", "hajod_barracuda"):
        # Exclude additive drive cards when comparing retail hull extents.
        pak = "CLAW.PAK" if source == "poseidon" else SOURCES[source]
        triangles = opaque_reference(entries, pak)
    else:
        triangles = reference(entries, SOURCES[source])
    retail = np.ptp(triangles, axis=(0, 1))
    bounds = packet_bounds(name)["near"]
    packet = np.subtract(bounds["maximum"], bounds["minimum"])
    # A billboard has no measurable thickness. Preserve the authored relief.
    if min(retail) < .001 * max(retail):
        return ()
    fitted = packet * (np.linalg.norm(retail) / np.linalg.norm(packet))
    if max(abs(fitted / retail - 1)) <= .10:
        return ()
    return tuple(retail / fitted)


def headers(entries):
    import numpy as np

    effects = effect_keys(entries)
    rows = ["// Generated by tools.glide.world_packs. Index hashes only."]
    for (tag, width, height), effect in sorted(effects.items()):
        rows.append(f"{{0x{tag:016x}ULL,{width},{height},{effect}}},")
    yield "effect_keys.h", rows
    table = surfaces(entries)
    names = list(PROFILES)
    rows = ["// Generated by tools.glide.world_packs. Index hashes only.",
            "constexpr Profile profiles[] = {"]
    for name in names:
        path = HULL_FILES[name]
        source = VARIANTS.get(name, name)
        index = names.index(source) if source in names else -1
        unit, span = dimensions(name)
        axes = fit_axes(entries, name)
        correction = ",{" + ",".join(f"{v:.9g}" for v in axes) + "}" if axes else ""
        rows.append(f'    {{"{name}","{path}",{unit},{index},{span:.10g}{correction}}},')
    rows += ["};", "constexpr Surface surfaces[] = {"]
    for (tag, width, height), owners in sorted(table.items()):
        if (tag, width, height) in effects:
            continue
        mask = sum(1 << names.index(n) for n in owners)
        words = ",".join(f"0x{(mask >> bit) & (2**64-1):x}ULL"
                         for bit in range(0, max(128, mask.bit_length()), 64))
        rows.append(f"    {{0x{tag:016x}ULL,{width},{height},{{{words}}}}},")
    rows += ["};", "constexpr Geometry geometry[] = {"]
    for name in names:
        if name in VARIANTS:
            rows.append("    {},")
            continue
        faces, span, marks = landmarks(entries, SOURCES[name])
        rows.append(f"    {{{faces},{span:.9g},{len(marks)},{{ // {name}")
        rows.extend("        {" + ",".join(map(str, mark)) + "}," for mark in marks)
        rows.append("    },true}," if name == "mira_vista_shipyard" else "    }},")
    rows += ["};", "constexpr Station stations[] = {"]
    for name in STATION_KITS:
        rows.append(f"    {{{names.index(name)},{{ // {name}")
        anchors = ["{" + ",".join(map(str, point)) + "}" for point in station_anchors(entries, SOURCES[name])]
        rows.extend("        " + ",".join(anchors[i:i+4]) + "," for i in range(0, len(anchors), 4))
        rows.append("    },{geometry[%d].faces,geometry[%d].span,32,{" % (names.index(name), names.index(name)))
        rows.extend("        {" + ",".join(map(str, mark)) + "}," for mark in station_marks(entries, SOURCES[name]))
        # Round the retail half extents outwards for conservative near-plane tests.
        half = np.ceil(np.ptp(reference(entries, SOURCES[name]), axis=(0, 1)) / 2).astype(int)
        row = "    },true},{" + ",".join(map(str, half)) + "}"
        if name == "mira_vista_shipyard":
            rows.append(row + ",{geometry[%d].faces,geometry[%d].span,32,{" % (names.index(name), names.index(name)))
            rows.extend("        {" + ",".join(map(str, mark)) + "}," for mark in yard_medium_marks(entries))
            row = "    },true}"
        rows.append(row + "},")
    yield "world_keys.h", rows + ["};"]


if __name__ == "__main__":
    from tools.studio.ocf_probe import retail
    with retail() as entries:
        for filename, rows in headers(entries):
            (HERE/filename).write_text("\n".join(rows)+"\n", encoding="ascii", newline="\n")
