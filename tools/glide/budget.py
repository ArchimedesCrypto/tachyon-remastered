"""Count staged bytes and budget scene layers and optional scaled presentation."""

from struct import unpack_from

from tools.lab import revisions
from . import build, cabin, fleet_packs, rooms, world_packs

LIMIT = 2**31
RESERVE = LIMIT // 2
UHD = 2160


def wide_rooms():
    for slot in rooms.WIDE_ROOMS:
        yield f"LabWideRoom{slot}.pack", rooms.pack(slot, wide=True)


def wide_cabins():
    for name in cabin.wide_names():
        yield name, cabin.pack_named(name)


def image_size(driver):
    build.check_driver(driver)
    pe = unpack_from("<I", driver, 60)[0]
    if pe + 84 > len(driver):
        raise ValueError("Truncated PE image header")
    size = unpack_from("<I", driver, pe + 24 + 56)[0]
    if not size:
        raise ValueError("Empty PE image")
    return size


def budget(sizes, mapped, width, *, scaled=False):
    """Charge staged images and one on-demand SHP1 payload at a time. Replace the DLL with SizeOfImage.

    With wide cockpits staged, the driver frees every other cabin once a ship appears.
    Charge the two largest: the current one and its successor while that loads.
    """
    expected = set(revisions.FILES)
    world = sizes.keys() & set(world_packs.HULL_FILES.values())
    if world:
        expected.update(world_packs.HULL_FILES.values())
    wide = set()
    if width == 3840:
        expected.update(f"LabWideRoom{i}.pack" for i in rooms.WIDE_ROOMS)
        wide = sizes.keys() & {*cabin.WIDE_PACKS, *cabin.WIDE_FULL_PACKS}
    if (
        width not in (2880, 3840)
        or sizes.keys() != expected | wide
        or min(sizes.values()) <= 0
    ):
        raise ValueError("Expected a complete UHD staging inventory")
    attachments = (2 + int(scaled)) * width * UHD * (4 + 4)
    total = sum(sizes.values()) - sizes["Glide2x.dll"] + mapped + attachments
    # Keep the original two-study allowance as a floor. The twelve-slot
    # world LRU holds GPU objects. Only one CPU packet is parsed at a time.
    pinned = sizes["LabShape.pack"] + sizes["LabSable.pack"]
    additional = [sizes[name] for name in fleet_packs.HULL_FILES.values()]
    additional.extend(sizes[name] for name in world)
    total -= sum(additional)
    # Steam loads all world classes. Peak CPU use includes both the
    # encoded file and decoded model during parse. No staging overlaps
    # the next draw. Texture and mesh objects live on the GPU.
    peak = 2*max(additional) if world else max(additional)
    total += max(0, peak - pinned)
    from . import worlds
    skies = [sizes[f"LabWorld{i}.pack"] for i in worlds.SLOTS if f"LabWorld{i}.pack" in sizes]
    if skies:
        # rgb.h uploads one SKY1 map into a transient CPU buffer, then frees it.
        total -= sum(skies) - max(skies)
    if wide:
        cockpits = sorted(
            sizes[name] for name in {"LabCabin.pack", "LabSableCabin.pack", *cabin.FULL_PACKS, *wide}
        )
        total -= sum(cockpits[:-2])
    if mapped <= 0 or total > LIMIT - RESERVE:
        raise ValueError("Insufficient x86 address space reserve")
    return attachments, total, LIMIT - total


def steam(directory, width):
    """Budget a validated Steam directory, including the optional wide renders."""
    sizes = {n: (directory/n).stat().st_size for n in (*revisions.FILES, *world_packs.HULL_FILES.values())}
    if width == 3840:
        for slot, name in revisions.WIDE_FILES.items():
            sizes[f"LabWideRoom{slot}.pack"] = (directory/name).stat().st_size
        for name in cabin.wide_names():
            sizes[name] = (directory/name).stat().st_size
    # All streamed caches upload synchronously. Charge the largest incoming
    # RGBA plate (a tall Shipyard canvas), not the GPU-resident LRU textures.
    from . import shipyard_views, ui_widgets
    scratch = max(
        max(4*w*h for _, _, (w, h) in shipyard_views.SLOTS),
        max(4*s.width*s.height*ui_widgets.SCALE**2 for s in ui_widgets.SLOTS),
    )
    mapped = scratch + image_size((directory/"Glide2x.dll").read_bytes())
    return budget(sizes, mapped, width, scaled=True)


def main():
    sizes = {}
    mapped = 0
    for name, data in revisions.artwork(False):
        sizes[name] = len(data)
        if name == "Glide2x.dll":
            mapped = image_size(data)
            print("SizeOfImage", mapped)
        print(name, len(data))
    for study, name in world_packs.HULL_FILES.items():
        sizes[name] = len(world_packs.registry.pack_study(study))
    for width in (2880, 3840):
        if width == 3840:
            for name, data in (*wide_rooms(), *wide_cabins()):
                sizes[name] = len(data)
                print(name, len(data))
        print(
            width,
            "staged",
            sum(sizes.values()),
            "attachments, total, free",
            *budget(sizes, mapped, width),
        )


if __name__ == "__main__":
    main()
