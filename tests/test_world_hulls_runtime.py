"""Project local PAK/OCF faces to the real x86 placement bridge over stdin only."""
from collections import defaultdict
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import unittest

from tests.test_fleet_runtime import CACHE, HERE, INCLUDE, archive_path, mesh, project
from tools.glide import budget, build, fleet_packs, registry, sources, world_packs as world
from tools.lab import revisions
from tools.probe import compiler_environment
from tools.release import installer

def replay(entries, name, *, source=None, by_module=False, view=None, levels=None):
    import numpy as np
    from tools.studio import ocf_probe as probe
    source = source or world.SOURCES[name]
    if source.endswith(".OCF"):
        if name == "armon_patroli":
            entries = {**entries, "TRENG.PAK": entries["TRENGN.PAK"]}
        parts = probe.assemble(entries, source)
        files = {k.upper(): path.upper() for _, (k, path, *_) in probe.config(entries[source])["PAKS"]}
    else:
        parts = {source: dict(key=source, meshes=probe.model(entries[source], {})[0],
                              matrix=np.eye(3), origin=np.zeros(3))}
        files = {source: source}
    tags = {}
    details = {}
    groups = defaultdict(list)
    blocked = world.reserved()
    for module, part in enumerate(parts.values()):
        path = files[part["key"]]
        if path not in tags:
            tags[path] = dict(sorted(world.textures(entries[path])))
        meshes = part["meshes"]
        if levels and path in levels:
            if path not in details:
                details[path] = probe.model(entries[path], {}, level=levels[path])[0]
            meshes = details[path]
        for mesh in meshes:
            points, _, faces, slots, materials = mesh
            visible = probe.visible(mesh)
            for i, (texture, _, _, flags) in enumerate(materials):
                key = tags[path].get(texture)
                # Beacon and mine lights have their own pass. Other luminous
                # materials can be the entire object (e.g. the powerup core).
                if texture.startswith(b"BCN") or (path in world.DEPLOYED.values()
                                                  and texture.startswith(world.MINE_LIGHTS)):
                    continue
                if not key or key[0] in blocked or flags & 0x2000 or (path.startswith("DEBRIS") and flags & 0x4000):
                    continue
                tris = points[faces[(slots == i) & visible]]
                if len(tris):
                    groups[module if by_module else 0, key].append(tris @ part["matrix"].T + part["origin"])
    t = world.reference(entries, source)
    center = (t.min((0, 1))+t.max((0, 1)))/2
    depth = max(20, np.linalg.norm(np.ptp(t, axis=(0, 1)))*2.6)
    records = []
    for (_, key), chunks in groups.items():
        points = np.concatenate(chunks)-center
        if view is None:
            x, y, z = points.transpose(2, 0, 1)
            if name == "mars_billboard":  # Its two triangles face the other way.
                x, z = -x, -z
            q = 1/(depth + .6*x - .8*z)
            u, v = 320+686.21*(.8*x+.6*z)*q, 240-686.21*y*q
        else:
            axes, origin = view
            x, y, z = (points @ axes + origin).transpose(2, 0, 1)
            q = -1/z
            u, v = 320+686.21*x*q, 240-686.21*y*q
        area = (u[:, 1]-u[:, 0])*(v[:, 2]-v[:, 0]) - (v[:, 1]-v[:, 0])*(u[:, 2]-u[:, 0])
        keep = area > 0
        if view is not None:
            if np.linalg.det(axes) < 0:
                keep = area < 0
            keep &= ((u > 2) & (u < 638) & (v > 2) & (v < 478)).all(1)
            u, v = np.rint(u*16)/16, np.rint(v*16)/16
        batch = np.stack((u, v, q, np.ones_like(q)), axis=-1)[keep].astype("<f4")
        for i in range(0, len(batch), 1000):
            chunk = batch[i:i+1000]
            records.append(struct.pack("<QIII", *key, len(chunk)) + chunk.tobytes())
    return struct.pack("<II", list(world.HULL_FILES).index(name), len(records)) + b"".join(records)


class WorldRuntime(unittest.TestCase):
    def test_all_runtime_pack_names(self):
        flyable = dict(kite="LabShape.pack", sable="LabSable.pack", **fleet_packs.HULL_FILES)
        self.assertEqual(set(flyable), {k for k, group in registry.REGISTRY.items() if group == "flyable"})
        self.assertEqual(set(flyable.values()), set(re.findall(
            r'"(Lab\w+\.pack)"', (INCLUDE / "airframe.cpp").read_text())))
        self.assertLessEqual(set(flyable.values()), set(revisions.FILES))
        files = set(flyable.values()) | set(world.HULL_FILES.values())
        self.assertEqual(len(files), 142)
        self.assertLessEqual(files, set(installer.FILES))

    @unittest.skipUnless(os.name == "nt" and archive_path() and (CACHE/sources.ARCHIVE.name).exists(),
                         "Requires Windows, cached x86 inputs and local retail archive")
    def test_p8_uploads(self):
        from tests.test_fleet_runtime import tags
        from tools.studio.ocf_probe import retail
        with tempfile.TemporaryDirectory() as tmp, retail() as entries:
            work = Path(tmp)
            sources.prepare(work, False)
            env = compiler_environment()
            exe = work/"upload.exe"
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
                "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
                "/Iplatform/windows", f"/I{INCLUDE}", str(HERE/"renderer/world_upload.cpp"),
                str(INCLUDE/"materials.cpp"), f"/Fe:{exe}", "/link", *build.LIBRARIES,
            ], cwd=work, env=env, check=True, timeout=120)
            data = bytearray()
            for name, stem in (("sol_starbase", "ANODE"), ("ganymede_station", "INODE3"),
                               ("relay", "STARGATE"), ("accelerator_ring", "ACLRNG"),
                               ("asteroid_brown", "ROIDD"), ("bora_miner", "DRONE"),
                               ("nav_buoy", "BOUY"), ("training_mine", "SGPOD"), ("merc_piranha", "PIRANHA")):
                planes = {}
                keys = tags(entries[stem+".PAK"], 218, uploads=planes)
                owner = list(world.HULL_FILES).index(name)
                for label, key in keys.items():
                    if label.encode("ascii").startswith((b"BCN", *world.MINE_LIGHTS)):
                        continue
                    data.extend(struct.pack("<IQII", owner, *key))
                    data.extend(planes[label])
            subprocess.run([exe], cwd=work, check=True, input=data, timeout=30)

    def test_inventory(self):
        self.assertEqual(len(world.HULL_FILES), 131)
        self.assertEqual(len(installer.FILES), 222)
        self.assertEqual(len(set(installer.FILES)), len(installer.FILES))
        self.assertEqual(world.SOURCES.keys() | world.VARIANTS.keys(), world.HULL_FILES.keys())
        self.assertLessEqual(set(world.HULL_FILES.values()), set(installer.FILES))
        rows = (INCLUDE/"world_keys.h").read_text()
        tags = [int(t, 16) for t in re.findall(r"\{0x(\w+)ULL,\d+,\d+,", rows)]
        self.assertEqual(tags, sorted(set(tags)))
        effects = [int(t, 16) for t in re.findall(r"0x(\w+)ULL", (INCLUDE/"effect_keys.h").read_text())]
        self.assertEqual((len(tags), len(effects)), (23457, 107))
        self.assertEqual(len(set(tags+effects)), len(tags)+len(effects))
        self.assertFalse(set(tags+effects) & world.reserved())
        self.assertEqual(list(world.HULL_FILES.values()), re.findall(r'"(Lab_\w+.pack)"', rows))
        sizes = {n: 1 for n in revisions.FILES}
        sizes.update(dict.fromkeys(world.HULL_FILES.values(), 32*1024**2))
        for width in (2880, 3840):
            if width == 3840:
                sizes.update({f"LabWideRoom{i}.pack": 1 for i in revisions.rooms.WIDE_ROOMS})
            self.assertGreater(budget.budget(sizes, 1, width)[2], budget.RESERVE)

    @unittest.skipUnless(archive_path(), "Local retail archive required")
    def test_signatures(self):
        from tools.studio.ocf_probe import retail
        with retail() as entries:
            small = [set(world.textures(entries[f"SDEBRIS{i}.PAK"])) for i in (1, 2)]
            self.assertEqual(small[0], small[1])
            self.assertEqual(len(small[0]), 4)
            self.assertEqual({(n, w, h) for n, (_, w, h) in small[0]}, {(b"DB3.PCX", 128, 128)})
            # Verify the shared opaque hull independent of triangle ordering.
            def faces(i):
                return sorted(sorted(map(tuple, face)) for face in
                              world.reference(entries, f"DEBRIS{i}.PAK"))
            for i in (2, 3):
                self.assertEqual(faces(1), faces(i))
            # Include the complete Orion and Mako high-detail exterior sets,
            # even where the original driver tests only a subset of the keys.
            art = (INCLUDE/"world_keys.h").read_text() + (INCLUDE/"effect_keys.h").read_text()
            keys = {int(t, 16) for t in re.findall(r"0x(\w+)ULL,\d+,\d+,", art)}
            for path, palette in (("ANODE.PAK", "SBASE_E.PAL"), ("INODE3.PAK", "INDEPEND.PAL")):
                original = set(world.textures(entries[path]))
                translated = set(world.textures(entries[path], entries[palette])) - original
                self.assertTrue(translated)
                self.assertLessEqual({k[0] for _, k in translated} - world.reserved(), keys)
            # Palette reuse must retain the correct station owner, not
            # just a matching hash belonging to the previous assembly.
            owners = {int(tag, 16): int(mask, 16) for tag, mask in re.findall(
                r"\{0x(\w+)ULL,\d+,\d+,\{0x(\w+)ULL,", art)}
            for path, palette, per_image in (("INODE2", "MIRVISTA", False),
                                             ("INODE3", "MIRVISTA", True),
                                             ("IGENTOP", "SHIPYRD3", False)):
                pak, pal = entries[path+".PAK"], entries[palette+".PAL"]
                translated = set(world.textures(pak, pal, per_texture=per_image))
                extra = translated - set(world.textures(pak, pal if per_image else entries["INDEPEND.PAL"]))
                self.assertTrue(extra)
                for _, (tag, _, _) in extra:
                    self.assertTrue(owners[tag] & (1 << list(world.HULL_FILES).index("ganymede_station")))
            for name, (tag, _, _) in world.textures(entries["MOVEROID.PAK"]):
                self.assertEqual(tag in keys, name == b"MOVROIDH.PCX")
            for pak, limit in (("ORION", 218), ("WASP", 234)):
                self.assertFalse(keys & {k[0] for k in mesh(entries[pak+".PAK"], limit)})
            for filename, rows in world.headers(entries):
                self.assertEqual((INCLUDE/filename).read_text().splitlines(), rows)

    @unittest.skipUnless(os.name == "nt" and archive_path() and (CACHE/sources.ARCHIVE.name).exists(),
                         "Requires Windows, cached x86 compiler inputs and retail archive")
    def test_x86_world(self):
        from tools.studio.ocf_probe import retail
        with tempfile.TemporaryDirectory() as temp, retail() as entries:
            work = Path(temp)
            sources.prepare(work, False)
            env = compiler_environment()
            exe = work/"world_replay.exe"
            subprocess.run([
                shutil.which("cl.exe", path=env["PATH"]), "/nologo", "/EHsc", "/O2", "/W2",
                "/DCPPDLL", "/DWIN32", "/D_WINDOWS", "/D_CRT_SECURE_NO_WARNINGS", "/I.",
                "/Iplatform/windows", f"/I{INCLUDE}", str(HERE/"renderer/world_runtime.cpp"),
                str(INCLUDE/"bolts.cpp"), str(INCLUDE/"drive.cpp"), str(INCLUDE/"scene.cpp"), f"/Fe:{exe}", "/link", *build.LIBRARIES,
            ], cwd=work, env=env, check=True, timeout=180)
            (work/"LabShape.kite").touch()
            records = []
            for name in world.HULL_FILES:
                packet, row, _ = registry._pack(name)
                filename = world.HULL_FILES[name]
                self.assertIn(f'"{filename}",{row.metres_per_unit},', (INCLUDE/"world_keys.h").read_text())
                installer.check_pack(filename, memoryview(packet))
                (work/filename).write_bytes(packet)
                source = name if name in world.SOURCES else world.VARIANTS[name]
                if source == "poseidon":
                    data = project(mesh(entries["CLAW.PAK"], 218))
                else:
                    data = replay(entries, source)[4:]
                records.append(struct.pack("<I", list(world.HULL_FILES).index(name)) + data)
            # One continuous camera, including direct fighter-to-world transitions.
            sector = []
            for i, (name, pak) in enumerate((("poseidon", "CLAW"), ("pegasus", "BLADE"))):
                (work/fleet_packs.HULL_FILES[name]).write_bytes(fleet_packs.pack(name))
                sector.append(struct.pack("<I", len(world.HULL_FILES)+i) + project(mesh(entries[pak+".PAK"], 218)))
                sector.append(records[list(world.HULL_FILES).index(("sol_starbase", "ganymede_station")[i])])
            for name in ("worker_drone", "asteroid_green", "laser_mine", "light_freighter",
                         "nav_buoy", "asteroid_ice", "space_mine", "cargo_crate"):
                sector.append(records[list(world.HULL_FILES).index(name)])
            subprocess.run([exe], cwd=work, input=b"".join(records+[records[0]]+sector),
                           check=True, timeout=180)
