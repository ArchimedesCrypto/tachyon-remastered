"""Check offline E16-E18 evidence or print the remaining live verification plan."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch
import zlib

from tachyon import tracker
from tools.glide import registry, rooms, ui_audit
from tools.lab import checkpoints
from tools.release import installer, manifest
from tools.studio import library, triage


def result(ok, summary, **metrics):
    return {"status": "pass" if ok else "blocked", "summary": summary, "metrics": metrics}


def plan():
    epics, tables, _ = tracker.check_plan()
    counts = dict(
        epics=len(epics),
        hours=sum(e.hours for e in epics.values()),
        fleet=len(tables["fleet"]),
        objects=len(tables["objects"]),
        resources=len(tables["resources"]),
        checks=len(tables["coverage"]),
    )
    expected = dict(epics=18, hours=13536, fleet=11, objects=239, resources=4825, checks=105)
    return result(counts == expected, ", ".join(f"{n:,} {k}" for k, n in counts.items()), **counts)


def studies():
    # Use the same GLB magic and UHD review checks as the object register.
    triage.check_studies()
    for name in registry.REGISTRY:
        if library.specification(name)["revision"] != "r01":
            raise ValueError("Unexpected bundled revision")
    count = len(registry.REGISTRY)
    return result(
        count == 142, f"{count}/142 SHP1 studies (spec, near/far GLBs, 4K review)", studies=count
    )


def plate_pair(path):
    for image, width in ((path, 2880), (path.parent / "wide" / path.name, 3840)):
        try:
            with image.open("rb") as stream:
                header = stream.read(24)
        except OSError:
            return False
        if header != b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR" + struct.pack(">II", width, 2160):
            return False
    return True


def plates():
    root = library.ROOT / "assets/studies"
    cabins = {
        name: (root / "cabin/r01" if name == "kite" else root / name / "r01/cabin") / "forward.png"
        for name in registry.GROUPS["flyable"]
    }
    decks = {name: rooms.ROOT / f"{name}.png" for name, _, _ in rooms.ROOMS.values()}
    bad_cabins = [name for name, path in cabins.items() if not plate_pair(path)]
    bad_rooms = [name for name, path in decks.items() if not plate_pair(path)]
    invalid = bad_cabins + bad_rooms
    ships = len(cabins) - len(bad_cabins)
    halls = len(decks) - len(bad_rooms)
    summary = f"{ships}/11 cockpits, {halls}/9 rooms in 4:3 and 16:9"
    if invalid:
        summary += " (check " + ", ".join(invalid) + ")"
    return result(
        not invalid and (ships, halls) == (11, 9),
        summary,
        cockpits=ships,
        rooms=halls,
        invalid=invalid,
    )


def ui():
    src = ui_audit.sources()
    pages = ui_audit.signatures(src)  # Raises on any non-allowlisted collision.
    unique = len({tag for tags in pages.values() for tag in tags})
    shared = sum(map(len, pages.values())) - unique
    palettes = ui_audit.palettes(src)
    ratio = min(min(palettes[theme + " terminal"]) for theme in ui_audit.THEMES)
    return result(
        len(pages) == 54 and ratio >= 7,
        f"{len(pages)} screens, {shared} shared tiles, 0 collisions, CRT minimum {ratio:.2f}:1",
        screens=len(pages),
        shared=shared,
        collisions=0,
        min_contrast=ratio,
    )


def register():
    rows = list(triage.read_rows())
    triage.validate(rows)
    return result(len(rows) == 239, f"{len(rows)}/239 labels reconciled", labels=len(rows))


def campaign():
    data = checkpoints.reconcile()
    return result(
        data["jobs"] == 93, f"{data['jobs']}/93 JOB records, {data['passes']} passes", **data
    )


def privacy():
    # Isolate Blender diagnostics and matched filenames from both report formats.
    run = subprocess.run(
        [sys.executable, "-m", "tools.studio.scrub", "audit"], cwd=tracker.ROOT, capture_output=True
    )
    match = re.search(
        rb"(\d+) tracked files, (\d+) Blender files, (\d+) findings$", run.stdout.strip()
    )
    if not match:
        return result(
            False, "Incomplete audit. Check Git, zstandard and Blender 3.3.1", findings=None
        )
    tracked, blends, findings = map(int, match.groups())
    if run.returncode != int(findings > 0):
        return result(False, "Audit exit code disagrees with report", findings=None)
    return result(
        tracked > 0 and findings == 0,
        f"{findings} findings in {tracked} tracked files",
        findings=findings,
        tracked=tracked,
        blends=blends,
    )


def inventory(include_blend):
    try:
        data = manifest.build(include_blend=include_blend)
    except ValueError as exc:
        match = re.match(r"Blocked (\d+) candidates .*?, (\d+) findings\n", str(exc))
        if not match:
            return result(False, "E18.2 input rejected. Check the allowlist and working tree")
        count, findings = map(int, match.groups())
        return result(
            False,
            f"E18.2 blocked by {findings} findings in {count} candidates",
            count=count,
            findings=findings,
        )
    return result(
        True, f"E18.2 generated for {data['count']} files", count=data["count"], findings=0
    )


def roundtrip():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        game, source = root / "game", root / "build"
        game.mkdir()
        source.mkdir()
        for name in ("TACHYON.PFF", "Space.exe", installer.DLL, "pilot.sav", "game.cfg"):
            (game / name).write_bytes(b"synthetic " + name.encode())
        original = {p.name: p.read_bytes() for p in game.iterdir()}
        baseline = json.loads(installer.BASELINE.read_bytes())
        baseline["archive"]["sha256"] = installer.digest(game / "TACHYON.PFF")
        fixture = root / "baseline.json"
        fixture.write_text(json.dumps(baseline), encoding="utf-8")
        driver = source / installer.DLL
        driver.write_bytes(b"MZ synthetic")
        payload = b"fixture"
        (source / "LabShape.pack").write_bytes(
            struct.pack("<4sII", b"SHP1", len(payload), zlib.crc32(payload)) + payload
        )

        def expect(action, expected, package=None):
            if installer.operate(action, game, package) != expected:
                raise ValueError(action)

        # Substitute only the fixture fingerprint, retaining the production edition and checks.
        with patch.object(installer, "BASELINE", fixture):
            expect("status", "absent")
            expect("install", "enabled", source)
            expect("verify", "verified")
            driver.write_bytes(b"MZ update")
            expect("install", "enabled", source)
            expect("verify", "verified")
            if (game / installer.DLL).read_bytes() != driver.read_bytes():
                raise ValueError("Update missing")
            expect("disable", "disabled")
            expect("verify", "verified")
            expect("install", "enabled")
            expect("verify", "verified")
            expect("uninstall", "absent")
            expect("status", "absent")
        identical = original == {p.name: p.read_bytes() for p in game.iterdir()}
        return result(
            identical,
            "Synthetic Steam 19321 rollback " + ("byte-identical" if identical else "differs"),
            byte_identical=identical,
            files=len(original),
        )


def evaluate(check, *args):
    try:
        return check(*args)
    except Exception as exc:
        # Gate boundary. Continue independent checks without exposing paths or file contents.
        return result(False, f"Check failed ({type(exc).__name__})")


def offline():
    gates = {
        fn.__name__: evaluate(fn)
        for fn in (plan, studies, plates, ui, register, campaign, roundtrip)
    }
    # Run the independent whole-tree scans concurrently, preserving report order.
    with ThreadPoolExecutor(max_workers=3) as pool:
        scans = {
            "privacy": pool.submit(evaluate, privacy),
            "runtime_manifest": pool.submit(evaluate, inventory, False),
            "source_manifest": pool.submit(evaluate, inventory, True),
        }
        gates.update((key, task.result()) for key, task in scans.items())
    blocked = sum(g["status"] == "blocked" for g in gates.values())
    return {"mode": "offline", "gates": gates, "blocked": blocked, "live_required": True}


def live_plan():
    start = "start --viewer --gpu --glide --uhd --survey --study enamel --shape kite"
    sol = "python -m tools.lab --session verify-sol"
    alpha = "python -m tools.lab --session verify-alpha"
    wide = "python -m tools.lab --session verify-wide"
    timing = []
    last = None
    for number, state in enumerate(("on", "off", "off", "on"), 1):
        if state != last:
            timing.append(f"{sol} art {state}")
        timing.append(f"{sol} timing berth-{number}-{state} --frames 360")
        last = state
    return [
        (
            "Steam Build 19321 and RTX 3090 preflight after local setup",
            ["python -m tachyon scan --check", "python -m tools.lab.gpu"],
        ),
        (
            "Sol Orion. Start a fresh pilot and reach a stable berth. Disconnect only the viewer",
            [f"{sol} {start}", "python -m tools.play --session verify-sol"],
        ),
        ("E17 frame timing. Repeat with fresh labels in F1 and F2", timing),
        (
            "Reconnect. Fly through Neptune and exile to Alpha. Quit via title and confirm the checkpoint",
            ["python -m tools.play --session verify-sol", f"{sol} history"],
        ),
        (
            "Alpha Mako. Restore the latest post-exile pilot. Compare berth, F1, F2 and reload",
            [
                f"{alpha} {start}",
                f"{alpha} restore --from-session verify-sol",
                "python -m tools.play --session verify-alpha",
            ],
        ),
        (
            "Widescreen flight trial. Check side coverage and centered fallback from the same save",
            [
                f"{wide} {start} --widescreen",
                f"{wide} restore --from-session verify-sol",
                "python -m tools.play --session verify-wide",
            ],
        ),
        (
            "E16 campaign checkpoints. Set PFF and closed profile directories in PowerShell",
            [
                "python -m tools.lab.checkpoints audit",
                'python -m tools.lab.checkpoints audit --archive "$env:PFF"',
                'python -m tools.lab.checkpoints snapshot "$env:BEFORE"',
                *[
                    f'python -m tools.lab.checkpoints compare "$env:{a}" "$env:{b}"'
                    for a, b in (
                        ("BEFORE", "TOGGLE_OFF"),
                        ("BEFORE", "RELOADED"),
                        ("RETAIL_RELOADED", "CLEAN_RELOADED"),
                    )
                ],
            ],
        ),
    ]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--offline", action="store_true", help="Run repository and synthetic checks (default)"
    )
    modes.add_argument(
        "--live-plan", action="store_true", help="Print PowerShell steps without running them"
    )
    parser.add_argument("--json", action="store_true", help="Emit one JSON report")
    args = parser.parse_args(argv)
    if args.live_plan:
        steps = [{"task": title, "commands": commands} for title, commands in live_plan()]
        report = {"mode": "live-plan", "steps": steps}
    else:
        report = offline()
    if args.json:
        print(json.dumps(report, indent=2))
    elif args.live_plan:
        for step in steps:
            print("#", step["task"])
            print(*step["commands"], sep="\n")
    else:
        for name, gate in report["gates"].items():
            print(f"{gate['status'].upper():7} {name:17} {gate['summary']}")
        print(
            f"Offline gates blocked {report['blocked']}/{len(report['gates'])}. Live verification required."
        )
    return int(bool(report.get("blocked")))


if __name__ == "__main__":
    raise SystemExit(main())
