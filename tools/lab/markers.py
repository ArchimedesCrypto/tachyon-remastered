"""Generate an original diagnostic plate in memory for one isolated slot at a time."""

from itertools import groupby
from struct import pack_into
from .session import require

# Only resource names and image dimensions from the reference scan.
PLATES = {
    "loadout-a": ("A_ORION.PCX", 256),
    "loadout-b": ("B_ORION.PCX", 256),
    "loadout": ("ORION.PCX", 256),
    "shield": ("ORIOSHLD.PCX", 128),
    "wire": ("WIRE_ORN.PCX", 256),
}


def encode_row(row):
    """Run-length codes stay inside the scan line and never exceed six bits."""
    out = bytearray()
    for value, run in groupby(row):
        length = sum(1 for _ in run)
        while length:
            count = min(63, length)
            if count > 1 or value >= 192:
                out.append(192 | count)
            out.append(value)
            length -= count
    return out


def indexed_pcx(side, pixels, palette):
    require(0 < side <= 4096 and side % 2 == 0, "Expected an even, square test image")
    require(len(pixels) == side * side and len(palette) == 768, "Invalid PCX fixture size")
    data = bytearray(128)
    pack_into("<4B6H", data, 0, 10, 5, 1, 8, 0, 0, side - 1, side - 1, side, side)
    pack_into("<BHH", data, 65, 1, side, 1)
    for offset in range(0, len(pixels), side):
        data.extend(encode_row(pixels[offset : offset + side]))
    return bytes(data) + b"\x0c" + bytes(palette)


def plate(side):
    """A cyan open square, a magenta notch and a bright diagonal on a dark field."""
    palette = bytearray(768)
    palette[3:15] = bytes((8, 24, 51, 25, 244, 235, 255, 45, 151, 252, 249, 236))

    def sample(x, y):
        if 3 <= x <= 8 and 3 <= y <= 8:
            return 3
        if x >= 23 and 11 <= y <= 18:
            return 1
        if min(x, y, 31 - x, 31 - y) in (2, 3):
            return 2
        if abs(x + y - 31) <= 1 and 5 <= x <= 26:
            return 4
        return 1

    pixels = bytes(sample(x * 32 // side, y * 32 // side) for y in range(side) for x in range(side))
    return indexed_pcx(side, pixels, palette)


def stage_plate(desk, key):
    require(key in PLATES, "Choose a known diagnostic slot")
    name, side = PLATES[key]
    data = plate(side)
    # Can only write one fixed-name fixture on a fresh desktop. No user-supplied path,
    # no file upload and no replacing an existing loose file of any spelling.
    desk.run(
        "sh",
        "-ec",
        r'''test ! -d /tmp/flight-started
test -z "$(find . -maxdepth 1 -iname "$1" -print -quit)"
mkdir /tmp/plate-staged
set -C
cat > "$1"
test "$(wc -c < "$1")" -eq "$2"''',
        "plate",
        name,
        str(len(data)),
        input_data=data,
    )
    print(f"Staged {name} in {desk.name} only ({side} x {side}).")
