"""Read-only Tachyon assembly inspection. See docs/starbase-workflow.md."""

from contextlib import contextmanager
from struct import unpack_from
import numpy as np

from tachyon.archive import FormatError, Region, directory
from tachyon.inventory import locate


@contextmanager
def retail():
    path = locate() / "TACHYON.PFF"
    with path.open("rb") as stream:
        yield directory(Region(stream, path.name, 0, path.stat().st_size))[1]


def config(entry):
    """Read CBIN groups in order, preserving repeated fields like PAK."""
    magic, offset, size, count, key = entry.fields(0, "4s4I")
    if magic != b"CBIN" or offset + size != entry.size:
        raise FormatError(entry.name)
    data = bytearray(entry.read(20, entry.size - 20))
    # Standard CBIN byte encoding, using the file's own header field.
    for i in range(len(data)):
        key = ((key << 7) | (key >> 25)) & 0xFFFFFFFF
        data[i] ^= key & 255
    strings = [""] + data[offset - 20 :].decode("latin1").split("\0")
    pos = 0

    def read(fmt):
        nonlocal pos
        result = unpack_from("<" + fmt, data, pos)
        pos += len(result) * 4
        return result

    groups = [read("II") for _ in range(read("I")[0])]
    fields = {}
    for index, n in groups:
        fields[strings[index].upper()] = [read("II") for _ in range(n)]
        if n:
            pos += 8

    def value():
        v, kind = read("iI")
        if kind == 4:
            return strings[v]
        if kind == 2:
            return unpack_from("<f", data, pos - 8)[0]
        if kind != 1:
            raise FormatError(f"{entry.name}: type {kind} at {pos}")
        return v

    result = {
        group: [(strings[k].upper(), [value() for _ in range(n)]) for k, n in rows]
        for group, rows in fields.items()
    }
    if pos != offset - 20 or len(strings) < count + 1:
        raise FormatError(f"{entry.name}: inconsistent CBIN table lengths")
    return result


def xyz(rows):
    return rows[:, [0, 2, 1]] * np.array([1.0, 1.0, -1.0]) / 65536


def rotation(angles):
    a, b, c = np.radians(angles)
    x, y, z = np.cos([a, b, c])
    u, v, w = np.sin([a, b, c])
    return (
        np.array([[x, 0, u], [0, 1, 0], [-u, 0, x]])
        @ np.array([[1, 0, 0], [0, y, v], [0, -v, y]])
        @ np.array([[z, -w, 0], [w, z, 0], [0, 0, 1]])
    )


def pixels(r, palette):
    (at,) = r.fields(60, "I")
    if not at:
        return
    (count,) = r.fields(at, "I")
    at += 4
    for _ in range(count):
        name, embedded, _, w, h, size = r.fields(at, "12sHHIII")
        at += 28
        it = iter(r.read(at, size))
        at += size
        rgb = r.read(at, 768) if embedded else palette
        if embedded:
            at += 768
        indices = bytearray()
        for i in it:
            if i < 192:
                indices.append(i)
            else:
                indices.extend([next(it)] * (i & 63))
        if len(indices) != w * h:
            raise FormatError(f"{r.name} {name}: {len(indices)} vs {w * h}")
        yield (
            name.split(b"\0")[0],
            np.frombuffer(rgb, "u1").reshape(256, 3)[
                np.frombuffer(indices, "u1").reshape(h, w)
            ],
        )


def model(r, textures, *, level=0):
    from tachyon.archive import package

    package(r, detail=True)
    (lod,) = r.fields(56, "I")
    if not 0 <= level < r.fields(44, "I")[0]:
        raise ValueError(f"{r.name}: unavailable detail level {level}")
    (block,) = r.fields(lod + 8 * level + 4, "I")
    _, count, start = r.fields(block, "III")
    meshes = []
    offsets = {0: np.zeros(3)}
    for i in range(count):
        (base,) = r.fields(block + start + 44 * i, "I")
        nt, nv, nf, _, nm, nh, t, v, f, _, m, h = r.fields(base + 44, "12I")

        def rows(at, n, width):
            return np.frombuffer(r.read(base + at, n * width * 4), "<i4").reshape(
                n, width
            )

        if i == 0:
            sockets = xyz(rows(h, nh, 4))
        (child,) = r.fields(block + start + 44 * i + 36, "I")
        first = child // 44 if child else 1
        for j, delta in enumerate(xyz(rows(m, nm, 3))):
            offsets[first + j] = offsets[i] + delta
        verts = rows(v, nv, 11)
        faces = rows(f, nf, 8)
        # PIRATE.PAK ends with an empty, unattached slot. Preserve all joint indices.
        if not nv and not nf and i == count - 1 and i not in offsets:
            continue
        points = xyz(verts) + offsets[i]
        materials = []
        for j in range(nt):
            name, alpha, color, flags = r.fields(base + t + 28 * j, "12s3xB3s3xH")
            name = name.split(b"\0")[0]
            materials.append((name, alpha, color, flags))
        meshes.append(
            (
                points,
                verts[:, 8:10] / 65536,
                faces[:, 2:5] // 44,
                faces[:, 1] // 28,
                materials,
            )
        )
    return meshes, sockets, textures


def assemble(entries, name="SBASE_N.OCF", textured=False):
    c = config(entries[name.upper()])
    models = {}
    for _, (key, filename, palette, *_) in c["PAKS"]:
        r = entries[filename.upper()]
        pal = entries.get(palette.upper())
        rgb = pal.read(pal.size - 768, 768) if pal else None
        models[key.upper()] = model(r, dict(pixels(r, rgb)) if textured else {})
    parts = {}
    for group, fields in c.items():
        if not group.startswith("PART_"):
            continue
        row = dict(fields)
        key = row["PAK"][0].upper()
        meshes, sockets, textures = models[key]
        matrix = rotation(row["ANGLES"]) * row["SCALE"][0]
        origin = np.zeros(3)
        if "ATTACH" in row:
            parent, a, b = row["ATTACH"]
            if not (
                0 <= a < len(parts[parent.upper()]["sockets"]) and 0 <= b < len(sockets)
            ):
                raise FormatError(
                    f"{name}: {group} invalid attachment {parent}[{a}] to {key}[{b}]"
                )
            origin = parts[parent.upper()]["sockets"][a] - matrix @ sockets[b]
        parts[row["NAME"][0].upper()] = dict(
            key=key,
            origin=origin,
            matrix=matrix,
            sockets=origin + sockets @ matrix.T,
            fields=row,
            meshes=meshes,
            textures=textures,
        )
    return parts


VIEWS = {
    "hero": (0.54, 0.55, 1),
    "front": (0, 0, 1),
    "side": (1, 0, 0),
    "top": (0, 1, 0),
}


def visible(mesh):
    _, _, _, ids, materials = mesh
    return np.array(
        [not (a == 128 and f & 256) and n != b"IZERO.PCX" for n, a, _, f in materials],
        bool,
    )[ids]


def triangles(parts):
    return np.concatenate(
        [
            v[f[visible(mesh)]] @ p["matrix"].T + p["origin"]
            for p in parts.values()
            for mesh in p["meshes"]
            for v, _, f, _, _ in [mesh]
        ]
    )


def frame(tris, direction, aspect=16 / 9):
    normal = np.array(direction) / np.linalg.norm(direction)
    right = np.cross([0, 1, 0], normal) if abs(normal[1]) < 1 else np.array([1.0, 0, 0])
    right /= np.linalg.norm(right)
    basis = np.stack((right, np.cross(normal, right), normal))
    xy = tris.reshape(-1, 3) @ basis.T
    low, high = xy.min(0), xy.max(0)
    w, h, _ = high - low
    return basis, (high + low) @ basis / 2, max(w, h * aspect) * 1.09


def mask(tris, camera, width=2048):
    import cv2

    basis, center, span = camera
    xy = (tris - center) @ basis[:2].T * [width / span, -width / span] + [
        width / 2,
        width * 9 / 32,
    ]
    out = np.zeros((width * 9 // 16, width), "uint8")
    for face in np.rint(xy * 256).astype("int32"):
        cv2.fillConvexPoly(out, face, 1, shift=8)
    return out


def scores(reference, candidate, width=2048):
    results = {}
    for key, direction in VIEWS.items():
        camera = frame(reference, direction)
        a, b = (mask(t, camera, width) for t in (reference, candidate))
        results[key] = float((a & b).sum() / (a | b).sum())
    return results


def glb_triangles(path):
    """Profile 1 meshes have identity transforms and indexed triangles."""
    from tools.probe import unpack_glb, accessor

    doc, data = unpack_glb(path.read_bytes())
    result = []
    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            v = np.array(list(accessor(doc, data, p["attributes"]["POSITION"], "VEC3")))
            i = np.array(list(accessor(doc, data, p["indices"], "SCALAR")))
            result.append(v[i.reshape(-1, 3)])
    return np.concatenate(result)


def preview(parts):
    """Build a transient Blender reference scene. Never save this scene."""
    import bpy
    from tools.studio.finishes import texture

    bpy.ops.wm.read_factory_settings(use_empty=True)
    cache = {}
    for name, p in parts.items():
        for j, mesh in enumerate(p["meshes"]):
            v, uv, f, ids, materials = mesh
            keep = visible(mesh)
            if not keep.any():
                continue
            data = bpy.data.meshes.new(name)
            positions = v @ p["matrix"].T + p["origin"]
            data.from_pydata(
                (positions[:, [0, 2, 1]] * [1, -1, 1]).tolist(), [], f[keep].tolist()
            )
            data.update()
            layer = data.uv_layers.new()
            uvs = uv[f[keep].flatten()] * [1, -1] + [0, 1]
            layer.data.foreach_set("uv", uvs.astype("f").ravel())
            for n, a, color, flags in materials:
                key = p["key"], n, color
                if key not in cache:
                    mat = bpy.data.materials.new(n.decode("latin1") or "Flat")
                    mat.use_nodes = True
                    bs = mat.node_tree.nodes["Principled BSDF"]
                    bs.inputs["Specular"].default_value = 0.16
                    if n in p["textures"]:
                        img = mat.node_tree.nodes.new("ShaderNodeTexImage")
                        img.image = texture("Reference", p["textures"][n][::-1] / 255.0)
                        mat.node_tree.links.new(img.outputs[0], bs.inputs[0])
                    else:
                        bs.inputs[0].default_value = [x / 255 for x in color] + [1]
                    cache[key] = mat
                data.materials.append(cache[key])
            data.polygons.foreach_set("material_index", ids[keep].astype("i"))
            bpy.context.scene.collection.objects.link(bpy.data.objects.new(name, data))


def summary(entries, stem):
    main = dict(config(entries[stem + ".DES"])["MAIN"])
    filename = main["OCF_FILE"][0].upper()
    groups = config(entries[filename])
    header = dict(groups["HEADER"])
    rows = [dict(v) for k, v in groups.items() if k.startswith("PART_")]
    return (
        main["OBJECT_NAME"][0].upper(),
        filename,
        header["NAME"][0],
        len(groups["PAKS"]),
        len({r["PAK"][0] for r in rows}),
        header["NUMPARTS"][0],
        len(rows),
    )


if __name__ == "__main__":
    import sys

    with retail() as entries:
        if len(sys.argv) == 1:
            for name in sorted(entries):
                if name.startswith("SBASE_") and name.endswith(".DES"):
                    print(*summary(entries, name[:-4]))
        else:
            parts = assemble(entries, sys.argv[1])
            geometry = triangles(parts)
            print(len(parts), "parts", len(geometry), "triangles")
            print("bounds", geometry.min((0, 1)), geometry.max((0, 1)))
            if len(sys.argv) > 2:
                from pathlib import Path

                print(scores(geometry, glb_triangles(Path(sys.argv[2]))))
