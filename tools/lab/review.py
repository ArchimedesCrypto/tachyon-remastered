"""Capture the lab display in both art settings and restore the entry state."""

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from tools.studio.contract import png_size
from .revisions import FILES
from .session import CAPTURES, HEIGHT, UHD, WIDTH, require


def requested(desktop):
    line = desktop.artwork("status").partition("\n")[0].strip()
    require(line in ("Requested on", "Requested off"), "Unknown display request")
    return line.split()[1]


def wait_for_art(desktop, state):
    """The driver acknowledges only after a full frame has passed a swap."""
    desktop.run(
        "timeout",
        "12",
        "sh",
        "-ec",
        r"""
        for tries in $(seq 1 60); do
            test -d /tmp/flight-active && test OpenGLid.log -nt /tmp/flight-generation ||
                { echo 'Launch the study first' >&2; exit 1; }
            line=$(grep -aE '^Art( ready)?: (on|off)' OpenGLid.log | tail -1 | tr -d '\r')
            if test "$line" = "Art ready: $1"; then exit 0; fi
            sleep .12
        done
        echo 'No completed frame reported. Check the display and driver revision.' >&2
        exit 1
        """,
        "view",
        state,
        timeout=15,
    )
    require(requested(desktop) == state, "The art setting changed during capture")


def components(desktop):
    """Hash the fixed list of optional visuals, without reading pilot or game data."""
    output = desktop.run(
        "sh",
        "-ec",
        """
        for file do
            if test -f "$file"; then sha256sum -- "$file"; fi
        done
        """,
        "study",
        *FILES,
    )
    result = {}
    for line in output.splitlines():
        digest, _, name = line.partition("  ")
        require(
            name in FILES and name not in result and re.fullmatch("[0-9a-f]{64}", digest),
            "Unexpected component report",
        )
        result[name] = digest
    require("Glide2x.dll" in result and "LabArt.pack" in result, "Missing driver or art pack")
    return result


def display(desktop):
    data = desktop.run(
        "sh", "-ec", "scrot -o /tmp/study-pair.png && cat /tmp/study-pair.png", binary=True
    )
    size = png_size(data, 4096)
    require(size in (UHD, (WIDTH, HEIGHT)), "Unexpected desktop size")
    return size, data


def capture(desktop, folder):
    entry = requested(desktop)
    wait_for_art(desktop, entry)
    loaded = components(desktop)
    record = {
        "schema": 1,
        "started_utc": datetime.now(timezone.utc).isoformat(),
        "requested": entry,
        "components": loaded,
        "frames": {},
    }
    # Starting with the opposite state ensures the first mark in the log
    # cannot stand in for a new frame. Always capture the entry state last.
    try:
        for state in ("off" if entry == "on" else "on", entry):
            desktop.artwork(state)
            wait_for_art(desktop, state)
            size, data = display(desktop)
            require(requested(desktop) == state, "The art setting changed during capture")
            require(record.setdefault("size", size) == size, "Desktop changed size between views")
            record["frames"][state] = sha256(data).hexdigest()
            (folder / (state + ".png")).write_bytes(data)
    except BaseException:
        # A failed screenshot, cancelled command or changed display must
        # leave the previous request in place even before a swap completes.
        desktop.artwork(entry)
        raise

    require(components(desktop) == loaded, "Study changed during capture")
    return record


def pair(desktop, title):
    """Save adjacent, unedited PNGs and a local viewer as one private directory."""
    require(re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", title), "Use a short name for this pair")
    parent = CAPTURES / desktop.name / "reviews"
    parent.mkdir(parents=True, exist_ok=True)
    dest = parent / title
    require(not dest.exists() and not dest.is_symlink(), "Choose a new name for the pair")
    desktop.run("mkdir", "/tmp/study-pair-active")
    try:
        with TemporaryDirectory(dir=parent, prefix="pair-") as stage:
            folder = Path(stage)
            data = capture(desktop, folder)
            (folder / "record.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            template = Path(__file__).with_name("review.html").read_text(encoding="utf-8")
            w, h = data["size"]
            status = (
                "Both captured frames are identical."
                if data["frames"]["off"] == data["frames"]["on"]
                else "Animated lights and orbit cameras can move between frames."
            )
            page = (
                template.replace("@title@", title)
                .replace("@size@", f"{w} × {h}")
                .replace("@status@", status)
            )
            (folder / "index.html").write_text(page, encoding="utf-8")
            folder.rename(dest)
    finally:
        desktop.run("rmdir", "/tmp/study-pair-active")
    return dest / "index.html"
