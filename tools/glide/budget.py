"""Count staged bytes and budget two RGBA8 + padded depth scene layers."""

from struct import unpack_from

from tools.lab import revisions
from . import build, rooms

LIMIT = 2**31
RESERVE = LIMIT // 2
UHD = 2160


def wide_rooms():
    for slot in rooms.WIDE_ROOMS:
        yield f"LabWideRoom{slot}.pack", rooms.pack(slot, wide=True)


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
    """Charge every packet once, including headers. Replace the DLL with SizeOfImage."""
    expected = set(revisions.FILES)
    if width == 3840:
        expected.update(f"LabWideRoom{i}.pack" for i in rooms.WIDE_ROOMS)
    if (
        width not in (2880, 3840)
        or sizes.keys() != expected
        or min(sizes.values()) <= 0
    ):
        raise ValueError("Expected a complete UHD staging inventory")
    attachments = 2 * width * UHD * (4 + 4)
    total = sum(sizes.values()) - sizes["Glide2x.dll"] + mapped + attachments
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
            for name, data in wide_rooms():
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
