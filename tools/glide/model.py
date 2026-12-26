"""Transport checked, independently authored Blender studies into the 32-bit lab driver."""

from hashlib import sha256
from io import BytesIO
import struct
import zlib

from tools.probe import accessor, unpack_glb
from tools.studio.contract import EXTENSION, check, png_size
from tools.studio import library

HEADER = struct.Struct("<4sII")
META = struct.Struct("<II")
IMAGE = struct.Struct("<II")
COUNT = struct.Struct("<I")
BATCH = struct.Struct("<6I9f")
VERTEX = struct.Struct("<8f")
MAX_PAYLOAD = 32 * 1024 * 1024
MAX_MAPS = 16


def pixels(doc, blob, image, *, half_size=False):
    try:
        from PIL import Image
    except ImportError as exc:
        raise ValueError("Decoding the studio maps requires Pillow") from exc
    view = doc["bufferViews"][image["bufferView"]]
    begin = view.get("byteOffset", 0)
    data = blob[begin : begin + view["byteLength"]]
    size = png_size(data, 1024)
    with Image.open(BytesIO(data), formats=["PNG"]) as source:
        check(source.size == size and source.mode in {"RGB", "RGBA"}, "Unexpected color map")
        rgba = source.convert("RGBA")
        if half_size:
            check(size == (1024, 1024), "Expected a 1024 px fleet map")
            rgba = rgba.resize((512, 512), Image.Resampling.BOX)
        return IMAGE.pack(*rgba.size) + rgba.tobytes()


def material(doc, mat, slots):
    pbr = mat["pbrMetallicRoughness"]

    def slot(owner, key):
        if key not in owner:
            return 0
        tex = doc["textures"][owner[key]["index"]]
        sampling = doc.get("samplers", [])[tex["sampler"]] if "sampler" in tex else {}
        check(
            all(sampling.get(k, 10497) == 10497 for k in ("wrapS", "wrapT")),
            "The current renderer expects tiling maps",
        )
        return slots[doc["images"][tex["source"]]["name"]]

    check(
        "normalTexture" not in mat and "occlusionTexture" not in mat,
        "Baked vertex normals only in this prototype",
    )
    strength = mat.get("extensions", {}).get(EXTENSION, {}).get("emissiveStrength", 1)
    emission = [strength * c for c in mat.get("emissiveFactor", [0, 0, 0])]
    return (
        slot(pbr, "baseColorTexture"),
        slot(pbr, "metallicRoughnessTexture"),
        slot(mat, "emissiveTexture"),
        int(mat.get("alphaMode") == "BLEND"),
        *pbr.get("baseColorFactor", [1, 1, 1, 1]),
        pbr.get("metallicFactor", 1),
        pbr.get("roughnessFactor", 1),
        *emission,
    )


def geometry(doc, blob, mesh, slots):
    (primitive,) = mesh["primitives"]
    attrs = primitive["attributes"]
    pos = accessor(doc, blob, attrs["POSITION"], "VEC3")
    norms = accessor(doc, blob, attrs["NORMAL"], "VEC3")
    uvs = accessor(doc, blob, attrs["TEXCOORD_0"], "VEC2")
    indices = accessor(doc, blob, primitive["indices"], "SCALAR")
    factors = material(doc, doc["materials"][primitive["material"]], slots)
    data = bytearray(BATCH.pack(len(pos), len(indices), *factors))
    for point, normal, uv in zip(pos, norms, uvs, strict=True):
        data.extend(VERTEX.pack(*point, *normal, *uv))
    data.extend(struct.pack(f"<{len(indices)}I", *(i for (i,) in indices)))
    return data


def encode(spec, directory, stats, *, half_size_maps=()):
    """Read bytes checked by the studio. Spot a change between audit and packing."""
    near = spec["levels"][0]["min_height_px"]
    check(type(near) is int and 1 <= near <= 4096, "Invalid distance threshold")
    out = bytearray()
    slots = {}
    for level, triangle_cap in zip(("near", "far"), (120000, 9000)):
        audit = stats[level]
        check(
            audit["triangles"] <= triangle_cap and audit["vertices"] <= 3 * triangle_cap,
            "Model exceeds the live study budget",
        )
        raw = (directory / (level + ".glb")).read_bytes()
        check(
            len(raw) == audit["bytes"] and sha256(raw).hexdigest() == audit["sha256"],
            f"Changed {level} export. Revalidate before loading.",
        )
        doc, blob = unpack_glb(raw)
        if level == "near":
            check(1 <= len(doc["images"]) <= MAX_MAPS, "Too many maps for the flight study")
            out.extend(META.pack(len(doc["images"]), near))
            for i, image in enumerate(doc["images"], start=1):
                slots[image["name"]] = i
                out.extend(pixels(doc, blob, image, half_size=image["name"] in half_size_maps))
                check(len(out) <= MAX_PAYLOAD, "Model pack exceeds 32 MiB")
        out.extend(COUNT.pack(len(doc["meshes"])))
        for mesh in doc["meshes"]:
            out.extend(geometry(doc, blob, mesh, slots))
            check(len(out) <= MAX_PAYLOAD, "Model pack exceeds 32 MiB")
    return HEADER.pack(b"SHP1", len(out), zlib.crc32(out)) + out


def pack(key, token=None):
    """Explicit review revisions must load exactly or fail before staging."""
    spec = library.specification(key)
    if token is None:
        token, directory, stats = library.selection(spec)
    else:
        directory, stats = library.audited(spec, token)
    return token, encode(spec, directory, stats)
