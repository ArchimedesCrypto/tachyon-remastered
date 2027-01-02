"""Read-only combat texture inventory and standalone driver tables."""
import json
import re
from pathlib import Path

from . import world_packs

HERE = Path(__file__).resolve().parent
HULLS = "kite sable archangel battleaxe claymore cutlass mace pegasus phoenix poseidon warhammer".split()
GROUPS = (
    "RAILBEAM BEAM_A BEAM_B BEAM_C BEAM_D BEAMEMIT BEAMHIT TRACTOR SBEAM",
    "PLASBOLT PLASCHRG PLASMA",
    "BULLET BLTTAIL FBLAST GAT",
    "HELOSMSL ROKTHELOS ROKTHLOS ROKTPLAS ROKTSPIR MISSLE MISSHEVY MISSSWRM MISSTIGR",
    "EXPLODE EXPLODE1 EXPLODE2 EXPLODE3 EXPLODE5 EXPLODE6 EXPLODE7 "
    "BFLASH BFLASH_A FLASH03 FIRE FIRE2 SMOKE WHT_SMK TORPBLST RED_PART GRN_PART VLT_PART",
    "BIGSHOCK SHOCKWAV BLSTSPHR BLSTFLSH",
    "SHIELD2 SHIELD3 SHIELD4 SHIELD5 SHIELD6 SHIELD7 SHLD_2 SHLD_3 TARGET",
    "LTNING LTNING1 LTNING2 F2ZAP R2ZAP S5ZAP GOLD4ZAP SINZAP DEBRIS1 DEBRIS2 DEBRIS3 "
    "SPRK2 SPRK3 SPRK4 FLARE ECMFLARE CORONA",
)


def blocked():
    tags = world_packs.reserved(combat=False)
    for path in (*HERE.glob("*.h"), *HERE.glob("*.cpp")):
        if path.name != "combat_vfx_keys.h":
            tags.update(int(x, 16) for x in re.findall(r"0x([0-9a-f]{16})", path.read_text(), re.I))
    return tags


def planes(entry):
    """Decode the index plane, allowing the optional PCX palette marker."""
    offset, = entry.fields(60, "I")
    if not offset:
        return
    count, = entry.fields(offset, "I")
    offset += 4
    palette = None
    for _ in range(count):
        name, embedded, _, w, h, size = entry.fields(offset, "12sHHIII")
        offset += 28
        runs = iter(entry.read(offset, size))
        offset += size
        if embedded:
            palette = entry.read(offset, 768)
            offset += 768
        indices = bytearray()
        for value in runs:
            if value >= 192:
                indices.extend([next(runs)] * (value-192))
            else:
                indices.append(value)
            if len(indices) >= w*h:
                break
        if len(indices) != w*h or bytes(runs) not in (b"", b"\x0c"):
            raise ValueError((entry.name, name))
        yield name.split(b".")[0].decode().upper(), w, h, bytes(indices), palette


def fnv(data):
    tag = 14695981039346656037
    for value in data:
        tag = ((tag ^ value) * 1099511628211) & 0xffffffffffffffff
    return tag


def eligible(effect, name):
    if effect == 1:
        return name.startswith("RGBOLT")
    if effect == 2:
        return name.startswith(("BULLET", "BLTTAIL", "FBLAST"))
    if effect == 3:
        return "THST" in name or name.endswith(("FLAM", "GLOW"))
    if effect == 6:
        return name.startswith(("SHLD", "PSHLD"))
    return name != "DB1_H" and not (effect == 7 and name.startswith("SHOCK"))


def layer(name):
    if name.startswith("SPRK"):
        return 1
    if name.startswith(("FLARE", "ECMFL", "CORONA")):
        return 2
    if name.endswith("GLOW") or name.startswith(("EMITHAZ", "BEAMEMIT", "BHIT")):
        return 3
    return 0


def series(name):
    # Parallel layers have independent clocks. Never use package order.
    return re.sub(r"\d+(A?)$", r"#\1", name)


# Shared palettes in the retail PAK binding tables (including 0x53ec10).
def palette_name(stem):
    if stem.startswith("EXPLODE"):
        return "EXPLODE"
    if stem in ("ROKTHLOS", "ROKTPLAS", "ROKTSPIR", "MISSHEVY", "MISSSWRM", "MISSTIGR"):
        return "MISSILES"
    if stem in ("BLSTFLSH", "BULLET", "ECMFLARE", "CORONA"):
        return "WEAPMISC"
    if stem in ("TORPBLST", "BLSTSPHR"):
        return "TORPEDOS"
    if stem in ("BEAM_A", "BEAM_C", "BEAM_D", "SBEAM"):
        return "BEAMS"
    return "SHOCKWAV" if stem == "BIGSHOCK" else stem


def remaps(rgb, external):
    """world_packs.textures translations for planes with optional PCX markers."""
    import numpy as np

    def colors(data):
        return np.frombuffer(data, "u1").astype("i4").reshape(256, 3)

    def nearest(source, target, limit):
        delta = source[:, None] - target[None, 1:limit]
        return bytes((1 + (delta*delta).sum(2).argmin(1)).tolist())

    yield bytes(range(256))
    if not rgb:
        return
    source = colors(rgb)
    for limit in (216, 218, 234):
        yield bytes(range(limit)) + nearest(source[limit:], source, limit)
    if external and rgb != external:
        target = colors(external)
        for limit in (216, 218, 234, 256):
            yield b"\0" + nearest(source[1:], target, limit)
            if limit < 256:
                yield bytes(range(limit)) + nearest(target[limit:], target, limit)


def signatures(entries):
    from collections import defaultdict
    from io import BytesIO
    from PIL import Image
    excluded = blocked()
    candidates = defaultdict(set)
    for effect, group in enumerate(GROUPS):
        for stem in group.split():
            # Loose namesakes are equipment icons. Reserve their index hashes.
            if icon := entries.get(stem+".PCX"):
                with Image.open(BytesIO(icon.read(0, icon.size))) as image:
                    excluded.add(fnv(image.tobytes()))
            if stem == "BLTTAIL":  # embedded in BULLET
                continue
            # PLASBOLT / PLASCHRG contain only opaque DBT / DGFORT hulls.
            # Reserve rejected planes too, even when another strip shares them.
            pak = entries[stem+".PAK"]
            palette = entries.get(palette_name(stem)+".PAL")
            external = palette.read(palette.size-768, 768) if palette else None
            strips = defaultdict(list)
            previous = object()
            for name, w, h, data, rgb in planes(pak):
                if rgb != previous:
                    tables = set(remaps(rgb, external))
                    previous = rgb
                variants = {data.translate(table) for table in tables}
                if stem in ("SHIELD2", "SHIELD3", "SHIELD4", "SHIELD6", "SHIELD7"):
                    variants.add(data.replace(b"\xff", b"\xfe"))
                tags = {fnv(plane) for plane in variants if len(set(plane)) > 1}
                if not eligible(effect, name) or len(set(data)) <= 1:
                    excluded.update(tags)
                    continue
                strips[series(name)].append((name, w, h, tags))
            for rows in strips.values():
                for i, (name, w, h, tags) in enumerate(sorted(rows)):
                    part = layer(name)
                    if stem in ("SMOKE", "WHT_SMK"):
                        part = 1
                    elif stem in ("BFLASH", "BFLASH_A", "FLASH03"):
                        part = 2
                    elif stem.endswith("_PART"):
                        part = {"RED_PART": 4, "GRN_PART": 5, "VLT_PART": 6}[stem]
                    elif stem in ("SHIELD2", "SHIELD3", "SHIELD4", "SHIELD6", "SHIELD7"):
                        part = int(stem[-1])
                    for tag in tags:
                        candidates[tag].add((w, h, effect, part, i/max(1, len(rows)-1)))
    # A shared plane cannot select a unique phase or family.
    return {tag: next(iter(values)) for tag, values in candidates.items()
            if len(values) == 1 and tag not in excluded}


def explosion_pairs(entries):
    """AP88 combines the index with its unmodified companion alpha byte."""
    frames = list(planes(entries["EXPLODE.PAK"]))
    assert len(frames) == 16
    pairs = {}
    for i, (color, alpha) in enumerate(zip(frames[::2], frames[1::2])):
        assert color[:3] == (f"EX3_000{i+1}", 64, 64)
        assert alpha[:3] == (f"EX3_00{i+1}A", 64, 64)
        packed = bytearray(8192)
        packed[::2], packed[1::2] = color[3], alpha[3]
        pairs[fnv(packed)] = (64, 64, 4, 0, i/7)
    assert len(pairs) == 8
    return pairs


def key_header(keys):
    lines = ["// Generated by tools.glide.combat_vfx_keys. Original and remapped index hashes only.",
             "#pragma once", "namespace combat_vfx {",
             "struct Key { unsigned long long tag; int width, height, effect, layer; float u; };",
             "constexpr const char* packages[] = {"]
    for group in GROUPS:
        lines.append("    " + ",".join(f'"{stem}.PAK"' for stem in group.split() if stem != "BLTTAIL") + ",")
    lines += ["};", "constexpr Key keys[] = {"]
    for tag, (w, h, effect, part, u) in sorted(keys.items()):
        lines.append(f"    {{0x{tag:016x}ULL,{w},{h},{effect},{part},{u:.8f}f}},")
    if hasattr(keys, "ap88"):
        lines.append("};\nconstexpr Key ap88[] = {")
        for tag, (_, _, _, _, u) in sorted(keys.ap88.items()):
            lines.append(f"    {{0x{tag:016x}ULL,64,64,4,0,{u:.8f}f}},")
    return "\n".join(lines + ["};", "} // namespace combat_vfx", ""])


def bore(hull, anchor):
    """Inner lip from each tools/studio model and its shared bell profile."""
    if hull == "kite":
        return .1496 if anchor.endswith(".lower") else .286
    unit = .01104  # sable.UNIT in metres
    if hull in ("cutlass", "mace"):
        radius = 6.2*5.7 if hull == "cutlass" else 6.8*7
        if hull == "mace" and anchor != "exhaust.center":
            radius = 21  # smaller wing bells
        return round(radius*unit*.85, 8)  # bora.Deck.burner
    heavy = {
        "battleaxe": {"center": 30, "ventral": 31, "main": 35},
        "claymore": {"center": 44, "main": 52},
        "warhammer": {"hip": 32, "main": 38},
    }
    suffix = anchor.split(".")[-1]
    if hull in heavy:
        bells = heavy[hull]
        return round(bells.get(suffix, bells["main"])*unit*.87, 8)  # bora_heavy.Forge.exhaust
    main, outer = {"archangel": (.225, .170), "pegasus": (.37, .285),
                   "phoenix": (.36, .265), "poseidon": (.50, .43)}[hull]
    return round((outer if suffix in ("outer", "pod", "boom") else main)*.88, 8)  # galspan.bell


def fleet_header():
    lines = ["// Generated by tools.glide.combat_vfx_keys. Studio metres, before instance fitting.",
             "#pragma once", "namespace fleet_drives {",
             "struct Socket { double x, aft, up, bore; };",
             "struct Hull { const char* name; double idle, travel; unsigned count; Socket sockets[4]; };",
             "// Length = idle + travel * power. Kite and Sable use drive.h / drive.cpp.",
             "// Other bores use studio bell geometry. Length curves are provisional.",
             "constexpr Hull hulls[] = {"]
    for hull in HULLS:
        doc = json.loads((HERE.parents[1]/"art"/(hull+".json")).read_text())
        points = {k: p for k, p in doc["anchors"].items() if k.startswith("exhaust")}
        idle, travel = 1.6, 3.5
        if hull == "sable":
            idle, travel = 1.2, 1.7
            sockets = [(*points["exhaust."+side], .233 if side == "center" else .195)
                       for side in ("starboard", "center", "port")]
        else:
            sockets = [(*p, bore(hull, k)) for k, p in points.items()]
        lines.append(f'    {{"{hull}",{idle},{travel},{len(sockets)},{{')
        lines.extend("        {" + ",".join(map(str, p)) + "}," for p in sockets)
        lines.append("    }},")
    return "\n".join(lines + ["};", "} // namespace fleet_drives", ""])


if __name__ == "__main__":
    from tools.studio.ocf_probe import retail
    with retail() as entries:
        (HERE/"combat_vfx_keys.h").write_text(key_header(signatures(entries)), encoding="ascii")
    (HERE/"fleet_drives.h").write_text(fleet_header(), encoding="ascii")
