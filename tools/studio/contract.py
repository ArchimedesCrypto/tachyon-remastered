"""Static study profile 1. Independent of Blender, the game, and any graphics driver."""

from hashlib import sha256
import json
import math
from pathlib import Path
import re
import struct
import zlib

from tools.probe import accessor, unpack_glb

PROFILE = 1
LIMIT = 64 * 1024 * 1024
EXTENSION = "KHR_materials_emissive_strength"
ERRORS = (
    KeyError,
    IndexError,
    TypeError,
    ValueError,
    AttributeError,
    OverflowError,
    struct.error,
    zlib.error,
    RecursionError,
)


class AssetError(ValueError):
    """A candidate failed the study profile and cannot become active."""


def check(condition, message):
    if not condition:
        raise AssetError(message)


def index(rows, i, description):
    check(type(i) is int and 0 <= i < len(rows), f"bad {description} reference {i}")
    return rows[i]


def text_id(value):
    return isinstance(value, str) and re.fullmatch("[a-z][a-z0-9_-]{0,35}", value)


def numbers(values, n, low=-math.inf, high=math.inf):
    return (
        isinstance(values, (list, tuple))
        and len(values) == n
        and all(type(v) in (int, float) and math.isfinite(v) and low <= v <= high for v in values)
    )


def read_design(path):
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
        check(
            spec["schema"] == PROFILE and text_id(spec["id"]) and text_id(spec["revision"]),
            "unknown profile or ID",
        )
        check(
            spec["units"] == "m" and spec["axes"] == {"forward": "+Z", "up": "+Y"},
            "unexpected axes or units",
        )
        check(numbers(spec["bounds_m"], 3, 0.001, 10000), "invalid size limits")
        check(
            type(spec["max_texture"]) is int and 1 <= spec["max_texture"] <= 4096,
            "texture budget is invalid",
        )
        if "loadout_px" in spec:
            plate = spec["loadout_px"]
            check(
                numbers(plate, 2, 1, 4096)
                and all(type(n) is int for n in plate)
                and plate[0] * plate[1] <= 4194304,
                "invalid loadout dimensions",
            )
        anchors = spec["anchors"]
        check(
            0 < len(anchors) <= 128
            and all(
                re.fullmatch("[a-z][a-z0-9.]{0,39}", key) and numbers(p, 3, -10000, 10000)
                for key, p in anchors.items()
            ),
            "invalid anchor list",
        )
        mats = spec["required_materials"]
        # Inert scenery has no drive, navigation lamps or cockpit.
        roles = {
            "asteroid": {"Stone"},
            "cargo": {"Titanium", "Ochre", "Drive"},
            "beacon": {"Titanium", "Ochre", "Drive", "Signal"},
            "scenery-study": set(),
        }.get(spec.get("type"), {"Glass", "Drive", "Signal"})
        check(
            isinstance(mats, list)
            and all(isinstance(m, str) and m for m in mats)
            and len(mats) == len(set(mats))
            and len(mats) > 0
            and roles <= set(mats),
            "material roles missing",
        )
        levels = spec["levels"]
        check([level["id"] for level in levels] == ["near", "far"], "expected near and far")
        check(
            all(type(level[k]) is int for level in levels for k in ("triangles", "min_height_px"))
            and 0 < levels[1]["triangles"] < levels[0]["triangles"] <= 500000
            and levels[0]["min_height_px"] > levels[1]["min_height_px"] == 0,
            "invalid detail budgets",
        )
        return spec
    except ERRORS as exc:
        raise AssetError(f"{path.name}: {exc}") from exc


def png_size(data, limit):
    """Accept non-interlaced RGB(A) textures with intact chunks and bounded scan lines."""
    check(data.startswith(b"\x89PNG\r\n\x1a\n"), "invalid embedded PNG signature")
    cursor = 8
    compressed = bytearray()
    width = height = channels = 0
    ended = False
    while cursor + 12 <= len(data):
        length, kind = struct.unpack_from(">I4s", data, cursor)
        end = cursor + 8 + length
        check(end + 4 <= len(data), "truncated PNG chunk")
        check(
            zlib.crc32(data[cursor + 4 : end]) == struct.unpack_from(">I", data, end)[0],
            "PNG checksum mismatch",
        )
        chunk = data[cursor + 8 : end]
        if kind == b"IHDR":
            check(cursor == 8 and length == 13, "invalid PNG header")
            width, height, depth, mode, codec, method, interlace = struct.unpack(">2I5B", chunk)
            check(0 < width <= limit and 0 < height <= limit, "texture is outside the size budget")
            check(
                depth == 8 and mode in (2, 6) and not (codec or method or interlace),
                "unsupported PNG encoding",
            )
            channels = 4 if mode == 6 else 3
        elif kind == b"IDAT":
            check(width, "missing PNG header")
            compressed.extend(chunk)
        elif kind == b"IEND":
            check(not length and end + 4 == len(data), "invalid PNG end")
            ended = True
            break
        else:
            check(kind[0] & 32, "unknown mandatory PNG chunk")
        cursor = end + 4
    check(ended and compressed, "incomplete embedded PNG")
    stride = 1 + width * channels
    expected = height * stride
    decoder = zlib.decompressobj()
    rows = decoder.decompress(compressed, expected + 1)
    check(
        decoder.eof and not decoder.unused_data and len(rows) == expected and max(rows[::stride]) <= 4,
        "invalid PNG scan lines",
    )
    return width, height


def textures(doc, payload, spec):
    images = doc["images"]
    check(0 < len(images) <= 32, "expected 1–32 embedded maps")
    budgets = {}
    for image in images:
        name = image.get("name", "")
        check(
            name and name not in budgets and "uri" not in image and image["mimeType"] == "image/png",
            f"{name}: expected a uniquely named embedded PNG",
        )
        view = index(doc["bufferViews"], image["bufferView"], "texture view")
        start = view.get("byteOffset", 0)
        size = view["byteLength"]
        check(
            view["buffer"] == 0 and 0 <= start < start + size <= len(payload),
            f"{name}: invalid texture extent",
        )
        data = payload[start : start + size]
        w, h = png_size(data, spec["max_texture"])
        budgets[name] = {"width": w, "height": h, "sha256": sha256(data).hexdigest()}
    texture_ids = set()
    for entry in doc["textures"]:
        index(images, entry["source"], "map")
        texture_ids.add(entry["source"])
        if "sampler" in entry:
            index(doc["samplers"], entry["sampler"], "sampler")
    check(texture_ids == set(range(len(images))), "unreferenced map")
    return budgets


def materials(doc, spec):
    seen = set()
    maps = set()
    for mat in doc["materials"]:
        name = mat["name"]
        check(isinstance(name, str) and name and name not in seen, "unnamed or duplicate finish")
        seen.add(name)
        pbr = mat["pbrMetallicRoughness"]
        color = pbr.get("baseColorFactor", [1] * 4)
        check(
            numbers(color, 4, 0, 1)
            and numbers([pbr.get("metallicFactor", 1), pbr.get("roughnessFactor", 1)], 2, 0, 1),
            f"{name}: PBR factor outside [0,1]",
        )
        alpha = mat.get("alphaMode", "OPAQUE")
        if name == "Glass":
            check(alpha == "BLEND" and 0 < color[3] < 1, "glass needs blended alpha")
        else:
            check(alpha == "OPAQUE" and color[3] == 1, f"{name}: unexpected transparency")
        if name in {"Signal", "Drive"}:
            emission = mat.get("emissiveFactor", [0, 0, 0])
            strength = mat.get("extensions", {}).get(EXTENSION, {}).get("emissiveStrength", 1)
            check(
                numbers(emission, 3, 0, 1)
                and max(emission) > 0
                and "emissiveTexture" in mat
                and numbers([strength], 1, 0.001, 100),
                f"{name}: incomplete emissive map or invalid strength",
            )
        if name in ("Stone", "Ceramic", "Titanium", "Lagoon", "Brass", "Ochre", "Vermilion"):
            check("baseColorTexture" in pbr, f"{name}: paint map is missing")
        if name in {"Stone", "Titanium", "Ochre", "Vermilion"}:
            check("metallicRoughnessTexture" in pbr, f"{name}: missing metal and roughness map")
        for field, owner in [
            ("baseColorTexture", pbr),
            ("metallicRoughnessTexture", pbr),
            ("emissiveTexture", mat),
            ("normalTexture", mat),
            ("occlusionTexture", mat),
        ]:
            if field in owner:
                slot = owner[field]
                check(
                    slot.get("texCoord", 0) == 0 and not slot.get("extensions"), f"{name}: expected UV0"
                )
                index(doc["textures"], slot["index"], field)
                maps.add(slot["index"])
    check(maps == set(range(len(doc["textures"]))), "unassigned texture")
    check(set(spec["required_materials"]) <= seen, "required finish missing")
    return sorted(seen)


def nodes(doc, spec):
    check(len(doc["scenes"]) == 1 and doc["scene"] == 0, "expected one active scene")
    (root_id,) = doc["scenes"][0]["nodes"]
    tree = doc["nodes"]
    root = index(tree, root_id, "root")
    check(
        root["name"] == spec["id"]
        and root["extras"].get("contract") == PROFILE
        and root["extras"].get("revision") == spec["revision"],
        "incorrect asset ID, profile or revision",
    )
    check(
        not {"matrix", "scale", "rotation", "translation", "mesh"}.intersection(root),
        "root must be at the origin",
    )
    check(
        len(root["children"]) + 1 == len(tree)
        and set(root["children"]) == set(range(len(tree))) - {root_id},
        "orphan, duplicate or cyclic node",
    )
    anchors = set()
    meshes = set()
    for child in root["children"]:
        part = index(tree, child, "node")
        name = part["name"]
        check(
            not {"matrix", "scale", "rotation", "children", "skin", "camera"}.intersection(part),
            f"{name}: bake child transforms",
        )
        if "mesh" in part:
            check(
                "translation" not in part and part["mesh"] not in meshes,
                f"{name}: unexpected mesh transform or instance",
            )
            index(doc["meshes"], part["mesh"], "mesh")
            meshes.add(part["mesh"])
        else:
            key = name.removeprefix("anchor.")
            check(
                name.startswith("anchor.") and key in spec["anchors"] and key not in anchors,
                f"unexpected anchor {name}",
            )
            x, y, z = spec["anchors"][key]
            actual = part.get("translation", [0, 0, 0])
            check(numbers(actual, 3) and math.dist(actual, [x, z, -y]) <= 1e-4, f"{name}: anchor drift")
            anchors.add(key)
    check(
        anchors == set(spec["anchors"]),
        "missing attachment " + str(sorted(set(spec["anchors"]) - anchors)),
    )
    check(meshes == set(range(len(doc["meshes"]))), "unreferenced mesh")


def array(doc, blob, ref, kind, cap):
    definition = index(doc["accessors"], ref, kind)
    check(
        type(definition["count"]) is int and definition["count"] <= cap,
        "accessor larger than geometry budget",
    )
    return accessor(doc, blob, ref, kind)


def mesh_stats(doc, blob, spec, limits):
    mins = [math.inf] * 3
    maxs = [-math.inf] * 3
    count = verts = 0
    drawn = set()
    check(1 <= len(doc["meshes"]) <= 32, "invalid number of batches")
    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        finish = index(doc["materials"], primitive["material"], "material")["name"]
        check(
            finish not in drawn and mesh["name"] == limits["id"] + "." + finish,
            "unexpected material batch " + finish,
        )
        drawn.add(finish)
        check(
            primitive.get("mode", 4) == 4 and not ({"targets", "extensions"} & primitive.keys()),
            "expected static triangles",
        )
        attrs = primitive["attributes"]
        check(
            set(attrs) == {"POSITION", "NORMAL", "TEXCOORD_0"},
            f"{finish}: expected positions, normals and UVs",
        )
        cap = 3 * (limits["triangles"] - count)
        points = array(doc, blob, attrs["POSITION"], "VEC3", cap)
        normals = array(doc, blob, attrs["NORMAL"], "VEC3", cap)
        uv = array(doc, blob, attrs["TEXCOORD_0"], "VEC2", cap)
        indices = array(doc, blob, primitive["indices"], "SCALAR", cap)
        check(
            len(indices) % 3 == 0 and len(normals) == len(uv) == len(points),
            f"{finish}: inconsistent arrays",
        )
        check(all(numbers(p, 3) for p in points), f"{finish}: non-finite position")
        check(all(abs(math.hypot(*n) - 1) < 0.001 for n in normals), f"{finish}: invalid unit normal")
        check(
            all(numbers(pair, 2, -4096, 4096) for pair in uv) and len(set(uv)) > 1,
            f"{finish}: invalid UVs",
        )
        check(all(i < len(points) for (i,) in indices), f"{finish}: index outside vertex buffer")
        check(
            all(len(set(indices[i : i + 3])) == 3 for i in range(0, len(indices), 3)),
            f"{finish}: collapsed triangle",
        )
        count += len(indices) // 3
        verts += len(points)
        for i, values in enumerate(zip(*points)):
            mins[i] = min(mins[i], min(values))
            maxs[i] = max(maxs[i], max(values))
    check(len(drawn) == len(doc["materials"]), "unused material slot")
    for low, high, budget in zip(mins, maxs, spec["bounds_m"]):
        check(
            low < 0 < high and high - low <= budget and max(abs(low), abs(high)) <= budget * 0.75,
            "off-center or oversize mesh",
        )
    return {
        "triangles": count,
        "vertices": verts,
        "batches": len(drawn),
        "minimum": mins,
        "maximum": maxs,
    }


def inspect_glb(data, spec, level):
    label = f"{spec['id']} {spec['revision']} {level['id']}"
    try:
        check(len(data) <= LIMIT, "GLB exceeds the per-file size budget")
        doc, blob = unpack_glb(data)
        check(doc["asset"]["version"] == "2.0", "expected glTF 2.0")
        check(
            not any(field in doc for field in ("skins", "animations", "cameras")),
            "expected a static study",
        )
        check(
            set(doc.get("extensionsUsed", []) + doc.get("extensionsRequired", [])) <= {EXTENSION},
            "unsupported extension",
        )
        (buffer,) = doc["buffers"]
        size = buffer["byteLength"]
        check(
            "uri" not in buffer and type(size) is int and 0 <= len(blob) - size <= 3,
            "expected one embedded buffer",
        )
        blob = blob[:size]
        nodes(doc, spec)
        maps = textures(doc, blob, spec)
        finishes = materials(doc, spec)
        stats = mesh_stats(doc, blob, spec, level)
        return dict(
            stats, textures=maps, materials=finishes, sha256=sha256(data).hexdigest(), bytes=len(data)
        )
    except ERRORS as exc:
        raise AssetError(f"{label}: {exc}") from exc


def verify_pair(directory: Path, spec):
    stats = {}
    for level in spec["levels"]:
        name = level["id"]
        path = directory / (name + ".glb")
        check(
            path.is_file() and path.stat().st_size <= LIMIT,
            f"{spec['id']}: missing or oversize {name}.glb",
        )
        stats[name] = inspect_glb(path.read_bytes(), spec, level)
    near, far = stats["near"], stats["far"]
    check(near["triangles"] > far["triangles"], f"{spec['id']}: detail levels are reversed or identical")
    for key in ("materials", "textures"):
        check(near[key] == far[key], f"{spec['id']}: inconsistent {key} across distance levels")
    for i in range(3):
        extent = near["maximum"][i] - near["minimum"][i]
        for key in ("minimum", "maximum"):
            check(
                abs(near[key][i] - far[key][i]) <= 0.05 * extent,
                f"{spec['id']}: silhouette changes at distance",
            )
    return stats
