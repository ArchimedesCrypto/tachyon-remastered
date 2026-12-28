"""Build and replace an explicit set of lab-owned visuals after a clean quit."""

from hashlib import sha256
from io import BytesIO
from itertools import chain
from tarfile import TarFile, TarInfo

from tools.glide import (
    briefings, build, cabin, encyclopedia_pack, fleet_packs, media_pack, model, plates, portraits, rooms,
    shipyard_views, ui_icons, ui_widgets, worlds,
)


STREAMS = (portraits, ui_icons, encyclopedia_pack, media_pack)
STEAM_STREAMS = (*STREAMS, shipyard_views, ui_widgets)
ROOM_FILES = {slot: f"LabRoom{slot}.pack" for slot in rooms.ROOMS}


def steam_plates():
    # SYV1 owns Orion/Mako loadouts and ICN1 owns WIRE_MAK. A missing
    # stream must fall through to stock, never to a second replacement.
    _, plan = plates.SHIPYARD
    return tuple(p for p in plates.study("enamel") if p not in (plates.KITE, plates.SABLE, plan))


def artwork(viewer, *, kite_revision=None, sable_revision=None, streamed_views=False):
    """Require every new input for an update. Never silently discard an existing map."""
    yield "Glide2x.dll", build.load_build(playback=viewer)[build.DRIVER]
    art = steam_plates() if streamed_views else plates.study("enamel")
    yield "LabArt.pack", plates.pack(art)
    yield "LabShape.pack", model.pack("kite", kite_revision)[1]
    yield "LabSable.pack", model.pack("sable", sable_revision)[1]
    for study, name in fleet_packs.HULL_FILES.items():
        yield name, fleet_packs.pack(study)
    yield "LabCabin.pack", cabin.pack()
    yield "LabSableCabin.pack", cabin.pack(cabin.SABLE)
    for name, path in cabin.FULL_PACKS.items():
        yield name, cabin.pack_full(path)
    for index in briefings.PICTURES:
        yield f"LabBrief{index}.pack", briefings.pack(index)
    for index, filename in ROOM_FILES.items():
        yield filename, rooms.pack(index)
    for index, (name, _, _) in worlds.MAPS.items():
        yield f"LabWorld{index}.pack", worlds.pack(index, worlds.ROOT / (name + ".png"))


FILES = (
    "Glide2x.dll",
    "LabArt.pack",
    "LabShape.pack",
    "LabSable.pack",
    *fleet_packs.HULL_FILES.values(),
    "LabCabin.pack",
    "LabSableCabin.pack",
    *cabin.FULL_PACKS,
    *ROOM_FILES.values(),
    *(f"LabBrief{i}.pack" for i in briefings.PICTURES),
    *(f"LabWorld{i}.pack" for i in worlds.MAPS),
)
# Reserve 32 MiB per hull, plus space for the driver, cabin, paint and tar headers. Every
# room, world and illustration has a known uncompressed RGB size. A fixed 160 MiB transfer limit
# stopped a clean refresh once the Earth, Moon and cobalt sky were added.
MAX_COMPONENT = 32 * 1024 * 1024
# Budget every CAB2 separately from the two banded CAB1 images above.
FULL_CABIN_SIZE = cabin.HEADER.size + 4 * cabin.WIDTH * cabin.HEIGHT
FULL_CABINS = len(cabin.FULL_PACKS) * FULL_CABIN_SIZE
MAX_ARCHIVE = (4 + len(fleet_packs.HULL_FILES)) * MAX_COMPONENT + FULL_CABINS + sum(
    worlds.HEADER.size + 3 * w * h
    for _, w, h in (*worlds.MAPS.values(), *rooms.ROOMS.values(), *briefings.PICTURES.values())
)


WIDE_FILES = {slot: f"LabRoomWide{slot}.pack" for slot in rooms.WIDE_ROOMS}


def files(widescreen, *, include_portraits=False, include_icons=False,
          include_encyclopedia=False, include_media=False):
    """Wide cockpits join as their renders arrive. The driver centers the others."""
    names = (*FILES, *WIDE_FILES.values(), *cabin.wide_names()) if widescreen else FILES
    if include_portraits:
        names = (*names, portraits.FILENAME)
    if include_icons:
        names = (*names, ui_icons.FILENAME)
    if include_encyclopedia:
        names = (*names, encyclopedia_pack.FILENAME)
    return (*names, media_pack.FILENAME) if include_media else names


def bundle(records, *, widescreen=False, include_portraits=False, include_icons=False,
           include_encyclopedia=False, include_media=False):
    """A private, deterministic, flat transfer. No disk walks or game inputs."""
    allowed = files(widescreen, include_portraits=include_portraits, include_icons=include_icons,
                    include_encyclopedia=include_encyclopedia, include_media=include_media)
    limit = MAX_ARCHIVE
    if widescreen:
        cockpits = cabin.wide_names()
        records = chain(
            records,
            ((name, rooms.pack(slot, wide=True)) for slot, name in WIDE_FILES.items()),
            ((name, cabin.pack_named(name)) for name in cockpits),
        )
        limit += (len(WIDE_FILES) + len(cockpits)) * MAX_COMPONENT
    # Streamed separately by the driver. An empty index retires stale art.
    streams = [module for module in STREAMS if module.FILENAME in allowed]
    maxima = {module.FILENAME: module.MAX_BYTES for module in streams}
    records = chain(records, ((module.FILENAME, module.pack()) for module in streams))
    limit += sum(maxima.values())
    output = BytesIO()
    names = []
    with TarFile(mode="w", fileobj=output) as archive:
        for name, data in records:
            if name not in allowed or name in names or not data:
                raise ValueError("Invalid or duplicate renderer component")
            maximum = maxima.get(name, MAX_COMPONENT)
            if len(data) > maximum or output.tell() + len(data) > limit:
                raise ValueError("Oversized renderer component")
            names.append(name)
            info = TarInfo(name=name)
            info.mode = 0o600
            info.size = len(data)
            archive.addfile(info, BytesIO(data))
    if set(names) != set(allowed):
        raise ValueError("Incomplete visual refresh")
    if output.tell() > limit:
        raise ValueError("Oversized rendering archive")
    payload = output.getvalue()
    return payload, sha256(payload).hexdigest()


# This branch is entered only while the common launch guard holds flight-active.
# Stage under the destination filesystem, validate before unpacking and retain
# each prior file until all installs have succeeded. The list is passed as
# positional arguments from FILES, never from a container listing or user path.
UPDATE = r"""
if ! test -f LabShape.kite || ! test -f LabArt.enabled || ! test -f OpenGLid.ini ||
   ! test -f Glide2x.dll || ! test -f LabShape.pack || ! test -f LabArt.pack; then
    echo 'Visual refresh needs an existing Kite study' >&2; exit 1
fi
expected="$3"
shift 3
for name do
    if test -L "$name" || { test -e "$name" && ! test -f "$name"; }; then
        echo 'Unexpected file type in the visual study' >&2; exit 1
    fi
done
umask 077
stage=$(mktemp -d ./visuals.XXXXXXXX)
cleanup_visuals() {
    for name do
        if test -f "$stage/old-$name"; then
            mv -fT "$stage/old-$name" "$name"
        elif test -f "$stage/new-$name" && ! test -e "$stage/$name"; then
            unlink "$name"
        fi
    done
    clear_stage
    rmdir /tmp/flight-active
}
clear_stage() {
    for part in "$stage"/*; do
        if test -f "$part"; then unlink "$part"; fi
    done
    rmdir "$stage"
}
trap 'cleanup_visuals "$@"' EXIT
cat > "$stage/transfer"
echo "$expected  $stage/transfer" | sha256sum -c --status
tar --no-same-owner --no-same-permissions -xf "$stage/transfer" -C "$stage" -- "$@"
for name do
    test -s "$stage/$name" && ! test -L "$stage/$name" || exit 1
done
for name do
    if test -f "$name"; then
        mv -T "$name" "$stage/old-$name"
    else
        : > "$stage/new-$name"
    fi
    mv -T "$stage/$name" "$name"
done
trap 'rmdir /tmp/flight-active' EXIT
clear_stage
"""
