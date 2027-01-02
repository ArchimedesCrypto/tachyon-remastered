"""Regenerate the complete combat table with in-flight mesh and beacon overrides."""

from tools.glide import combat_vfx_keys as kit, world_packs


class FlightKeys(dict):
    """Retain P8 lookup semantics and keep the paired format independent."""

    def __init__(self, entries):
        super().__init__(kit.signatures(entries))
        self.ap88 = kit.explosion_pairs(entries)


def signatures(entries):
    keys = FlightKeys(entries)
    blocked = kit.blocked()
    for stem in (*world_packs.BEACONS, "TRACTOR"):
        for name, (tag, w, h) in world_packs.textures(entries[stem + ".PAK"]):
            if stem == "TRACTOR":
                # Two cylindrical shells. The original 32-frame strips loop.
                assert name.startswith((b"TSMK", b"TSMG")) and (w, h) == (32, 32)
                row = w, h, 9, int(name.startswith(b"TSMG")), int(name[4:8]) / 32
                if tag in keys and keys[tag][2] == 0:
                    del keys[tag]
            elif name.startswith(b"BCN"):
                if tag == 0xA3AD233B0D78BA2F:
                    # The raw buoy plane already has a live driver predicate
                    # in light.h. Reuse it instead of duplicating the key.
                    continue
                color = (b"WHT", b"BLU", b"RED", b"YEL").index(name[3:6])
                if tag in (0x19ED3AA9F15CB5F6, 0x21151B8EEA9A9FE2):
                    color = 4
                row = w, h, 8, color, 0.0
            else:
                continue
            if tag in blocked or keys.setdefault(tag, row) != row:
                raise ValueError(f"Shared flight effect {name!r} {tag:016x}")
    if keys.ap88.keys() & (keys.keys() | blocked):
        raise ValueError("Shared AP88 explosion identity")
    return keys


def effect_header(entries):
    """Annotate the world_packs keys using selector order, including MGWAY2_8 down to _1."""
    selectors = {}
    palettes = {"GATE_WAY": 0xae191379, "GATE_FLR": 0xa297b655,
                "MGATEWAY": 0xddb54e37, "MGATEFLR": 0xbe14eb17}
    for stem, palette in palettes.items():
        strips = {}
        for name, key in world_packs.textures(entries[stem+".PAK"]):
            strip = strips.setdefault(name[:4], {})
            ordinal = strip.setdefault(name, len(strip))
            count = 1 if key[2] == 32 else 16 if name.startswith(b"MIST") else 8
            row = int(stem.startswith("M")), ordinal, count, palette
            if ordinal >= count or selectors.setdefault(key, row) != row:
                raise ValueError(f"Ambiguous portal selector {stem} {name!r}")
    lines = ["// world_packs index signatures, annotated in source selector order.",
             "// tag, width, height, effect [, mega, ordinal, count, canonical palette]"]
    for key, effect in sorted(world_packs.effect_keys(entries).items()):
        tag, width, height = key
        metadata = "0,0,0,0"
        if effect in (0, 4):
            mega, ordinal, count, palette = selectors.pop(key)
            metadata = f"{mega},{ordinal},{count},0x{palette:08x}"
        lines.append(f"{{0x{tag:016x}ULL,{width},{height},{effect},{metadata}}},")
    if selectors:
        raise ValueError("Portal signature collision")
    return "\n".join(lines)+"\n"


def header(keys):
    return kit.key_header(keys).replace("tools.glide.combat_vfx_keys", "tools.studio.flight_vfx")


if __name__ == "__main__":
    from tools.studio.ocf_probe import retail

    with retail() as entries:
        (kit.HERE / "effect_keys.h").write_text(effect_header(entries), encoding="ascii")
        (kit.HERE / "combat_vfx_keys.h").write_text(header(signatures(entries)), encoding="ascii")
