"""Count staged bytes and budget two RGBA8 + padded depth scene layers."""

from struct import unpack_from

from tools.lab import revisions
from . import build, cabin, fleet_packs, rooms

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


def budget(sizes, mapped, width):
    """Charge staged images and one on-demand SHP1 payload at a time. Replace the DLL with SizeOfImage.

    With wide cockpits staged, the driver frees every other cabin once a ship appears.
    Charge the two largest: the current one and its successor while that loads.
    """
    expected = set(revisions.FILES)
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
    attachments = 2 * width * UHD * (4 + 4)
    total = sum(sizes.values()) - sizes["Glide2x.dll"] + mapped + attachments
    # Keep the original two-study allowance as a floor. Only one file is
    # read at a time and no CPU mesh survives upload. As before, transient
    # copies are charged to the 1 GiB reserve, GPU residency is separate.
    pinned = sizes["LabShape.pack"] + sizes["LabSable.pack"]
    additional = [sizes[name] for name in fleet_packs.HULL_FILES.values()]
    total -= sum(additional)
    total += max(0, max(additional) - pinned)
    if wide:
        cockpits = sorted(
            sizes[name] for name in {"LabCabin.pack", "LabSableCabin.pack", *cabin.FULL_PACKS, *wide}
        )
        total -= sum(cockpits[:-2])
    if mapped <= 0 or total > LIMIT - RESERVE:
        raise ValueError("Insufficient x86 address space reserve")
    return attachments, total, LIMIT - total


def main():
    sizes = {}
    mapped = 0
    for name, data in revisions.artwork(False):
        sizes[name] = len(data)
        if name == "Glide2x.dll":
            mapped = image_size(data)
            print("SizeOfImage", mapped)
        print(name, len(data))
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
