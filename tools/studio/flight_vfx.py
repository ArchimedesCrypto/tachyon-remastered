"""Regenerate the complete combat table with in-flight mesh and beacon overrides."""

from tools.glide import combat_vfx_keys as kit, world_packs


def signatures(entries):
    keys = kit.signatures(entries)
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
    return keys


def header(keys):
    return kit.key_header(keys).replace("tools.glide.combat_vfx_keys", "tools.studio.flight_vfx")


if __name__ == "__main__":
    from tools.studio.ocf_probe import retail

    with retail() as entries:
        (kit.HERE / "combat_vfx_keys.h").write_text(header(signatures(entries)), encoding="ascii")
