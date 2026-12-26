"""Build or verify an E18.2 project inventory from tracked working-tree bytes."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

from tools.glide.registry import GROUPS, REGISTRY
from tools.release import installer
from tools.studio import scrub

ROOT = Path(__file__).resolve().parents[2]
ROOT_FILES = {"README.md": "docs", "Play-Tachyon.cmd": "code"}
SCOPES = (*ROOT_FILES, "tools", "tachyon", "docs", "plan", "assets/studies", "art")
BANNED = scrub.RETAIL | {".dll", ".sav", ".plt"}
CODE_EXTRAS = {
    "tools/lab/.dockerignore",
    "tools/lab/Dockerfile",
    "tools/lab/Dockerfile.gpu",
    "tools/lab/review.html",
    "tools/play/.dockerignore",
    "tools/play/Dockerfile",
    "tools/play/requirements.txt",
}
CATEGORIES = (
    "models",
    "cockpits",
    "rooms",
    "stills",
    "encyclopedia",
    "icons",
    "wireframes",
    "cinematics",
    "docs",
    "code",
)


def study_files():
    """Exact approved design and export names. New studies require review."""
    files = {}
    for name in REGISTRY:
        files[f"art/{name}.json"] = "models"
        base = f"assets/studies/{name}/r01"
        for leaf in ("near.glb", "far.glb", "review.png", "source.blend"):
            files[f"{base}/{leaf}"] = "models"
        if name in GROUPS["flyable"]:
            for plate in ("catalog", "loadout", "plan"):
                files[f"{base}/{plate}.png"] = "stills"
            cabin = "assets/studies/cabin/r01" if name == "kite" else f"{base}/cabin"
            for leaf in ("forward.png", "source.blend"):
                files[f"{cabin}/{leaf}"] = "cockpits"
            files[f"{cabin}/wide/forward.png"] = "cockpits"
            if name in ("kite", "sable"):
                files[f"{cabin}/wide/source.blend"] = "cockpits"

    def pictures(folder, category, names):
        for name in names.split():
            files[f"assets/studies/{folder}/{name}.png"] = category

    pictures(
        "briefings/r01",
        "stills",
        """
        blockade combat convoy europa hospital hub letzer mines rescue security span
    """,
    )
    pictures(
        "campaign_stills/r01",
        "stills",
        """
        arena_boost baronial_convoy cassitor_swarm colony_orbital defense_perimeter
        luxury_escort medical_orbit pirate_ambush shipyard_drydock singularity_ripstar
        spy_sat_ops star_patrol_raid starbase_bora starbase_galspan tns_broadcast tunnel_run
    """,
    )
    pictures(
        "cinematics/r01",
        "cinematics",
        """
        intro_shot_16x9 intro_shot_4x3
        shot01_gate_approach_16x9 shot01_gate_approach_4x3
        shot02_galspan_patrol_16x9 shot02_galspan_patrol_4x3
        shot03_bora_raiders_16x9 shot03_bora_raiders_4x3
        shot04_dogfight_flash_16x9 shot04_dogfight_flash_4x3
        shot05_finale_horizon_16x9 shot05_finale_horizon_4x3
    """,
    )
    pictures(
        "encyclopedia/r01",
        "encyclopedia",
        """
        a_archangel a_battleaxe a_bora_carrier a_bora_cruiser a_bora_destroyer a_bora_frigate
        a_bora_miner a_claymore a_cutlass a_galspan_carrier a_galspan_cruiser
        a_galspan_destroyer a_galspan_miner a_haven a_ibis a_kite a_mace a_pegasus a_phoenix
        a_poseidon a_sable a_science_vessel a_tern a_warhammer b_archangel b_battleaxe
        b_bora_carrier b_bora_cruiser b_bora_destroyer b_bora_frigate b_bora_miner b_claymore
        b_cutlass b_galspan_carrier b_galspan_cruiser b_galspan_destroyer b_galspan_miner
        b_haven b_ibis b_kite b_mace b_pegasus b_phoenix b_poseidon b_sable b_science_vessel
        b_tern b_warhammer
    """,
    )
    pictures(
        "encyclopedia_locations/r01",
        "encyclopedia",
        """
        a_agt a_bora a_brdisp a_gsdisp a_gspan a_hub a_myst a_vegas b_agt b_bora b_brdisp
        b_gsdisp b_gspan b_hub b_myst b_vegas
    """,
    )
    pictures(
        "frontend/r01",
        "stills",
        """
        casino_slots credits_bg title_splash
    """,
    )
    pictures(
        "icons/r01",
        "icons",
        """
        AMMOHOLD BURNCARD BURNDEVC CRNADEVC CUTLASER DEIMSLSR EMPBURST ENCMBSCN ENFOGRDR
        EWJAMING EXAFBURN FISTMISL GLINTLSR HELOSRKT ICN_BLAST ICN_HLASR ICN_LLASR ICN_RAIL
        ICN_SECO ICN_STNGR ICN_TCANN INDUSLSR INRTMINE KYSIGSCN LATTHRST LOCKDEFN LOCKWARN
        MNINGLSR MSLHEAVY MSLSWARM PIPCARD PLASBOLT PLASBOMB PLASCHRG PLASRCKT POWRMINE
        PULSRLSR RADSCREN RAIL_GUN RMOTMINE SECOTORP SHLDDIRP SHLDMINE SHLDMNGT SLAGMISL
        SMRTSHLD SPEDINCR TARGCARD TESLADRT TITBLAST TRACWAVE TRCKENHN WEPNMGMT XCMBTLSR
    """,
    )
    pictures(
        "orbit/r01",
        "models",
        """
        ash cinder cobalt coronet earth ember furnace giant luna night ocean ochre pearl rust
        shoal slate spire veil violet
    """,
    )
    pictures(
        "portraits/r01",
        "stills",
        """
        agtspk1 agtspk2 agtspk3 agtspk4 cathspk1 galgen1 jakeface piraspk1 solcom1
    """,
    )
    rooms = "alpha bora bora_dispatch chart europa galspan galspan_dispatch quarantine vegas"
    pictures("rooms/r01", "rooms", rooms)
    pictures("rooms/r01/wide", "rooms", rooms)
    pictures(
        "skies/r01",
        "models",
        """
        bora frontier galspan hub sol twilight
    """,
    )
    pictures(
        "stills/r01",
        "stills",
        """
        loading_arena loading_bora loading_galspan loading_quarantine loading_sol loading_vegas
        news_carrier_fleet news_hypergate news_pirate_raid
        nws_bora_fleet nws_galspan_fleet nws_medical nws_megagate nws_mining nws_science
    """,
    )
    pictures(
        "surfaces/r01",
        "models",
        """
        ceramic copper lagoon
    """,
    )
    pictures(
        "surfaces/r02",
        "models",
        """
        ceramic copper glass ink ivory lagoon rail
    """,
    )
    pictures(
        "wireframes/r01",
        "wireframes",
        """
        WIRE_ARC WIRE_CLY WIRE_CUT WIRE_MAK WIRE_MHK WIRE_MSE WIRE_ORN WIRE_PEG WIRE_PHX
        WIRE_PSD WIRE_WHM
    """,
    )
    files["assets/studies/cinematics/r01/intro_shot.blend"] = "cinematics"
    return files


STUDIES = study_files()


def category(name):
    path = Path(name)
    if not path.parts or path.anchor or ".." in path.parts or path.as_posix() != name:
        raise ValueError("Unsafe release path")
    if any(Path(part).suffix.lower() in BANNED for part in path.parts):
        raise ValueError("Banned retail, driver or profile file")
    issues = list(scrub.findings(path, b"/" + os.fsencode(name)))
    if issues:
        raise ValueError(f"Rejected candidate ({', '.join(issues)})")
    if name in ROOT_FILES:
        return ROOT_FILES[name]
    if name in STUDIES:
        return STUDIES[name]
    if name in CODE_EXTRAS:
        return "code"
    if path.parts[0] == "tools" and path.suffix in {".py", ".cpp", ".h"}:
        return "code"
    if path.parts[0] == "tachyon" and path.suffix == ".py":
        return "code"
    if path.parts[0] == "docs" and path.suffix == ".md":
        return "docs"
    if path.parts[0] == "plan" and path.suffix in {".md", ".csv"}:
        return "docs"
    raise ValueError(f"Unlisted release file: {name}")


def candidates(root):
    def names(mode):
        data = subprocess.check_output(
            ["git", "ls-files", "-z", mode, "--", *SCOPES], cwd=root
        )
        return {os.fsdecode(item) for item in data.split(b"\0") if item}

    # Include ignored files in this check, even retail extensions in .gitignore.
    for name in sorted(names("--others")):
        path = Path(name)
        if path.parent.name == "__pycache__" and path.suffix == ".pyc":
            continue
        raise ValueError("Untracked file in release inputs")
    tracked = names("--cached")
    # Non-study references and concept art are outside the package.
    tracked -= {
        "art/geography/README.md",
        "art/geography/ne_50m_land.geojson.gz",
        "art/surface-bindings.csv",
        "docs/concepts/orion-concept-01.png",
    }
    if not tracked:
        raise ValueError("No tracked inputs")
    checked = set()
    for name in sorted(tracked):
        kind = category(name)
        path = root / name
        for parent in path.relative_to(root).parents:
            directory = root / parent
            if directory in checked:
                break
            if directory.is_symlink() or directory.is_junction():
                raise ValueError(f"Unsafe directory for {name}")
            checked.add(directory)
        installer.regular(path)
        yield name, kind


def build(root=ROOT, *, include_blend=False):
    totals = {kind: {"count": 0, "bytes": 0} for kind in CATEGORIES}
    files = {}
    issues = []
    size = 0
    for name, kind in candidates(root):
        path = root / name
        if path.suffix == ".blend" and not include_blend:
            continue
        data = path.read_bytes()
        scan = scrub.contents(path) if path.suffix == ".blend" else data
        for reason in scrub.findings(Path(name), scan):
            issues.append(f"{name} ({reason})")
        files[name] = {
            "category": kind,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
        totals[kind]["count"] += 1
        totals[kind]["bytes"] += len(data)
        size += len(data)
    if issues:
        raise ValueError(
            f"Blocked {len(files)} candidates ({size} bytes), {len(issues)} findings\n"
            + "\n".join(issues)
        )
    return {
        "format": 1,
        "steam_build": "19321",
        "include_blend": include_blend,
        "count": len(files),
        "bytes": size,
        "categories": totals,
        "files": files,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--output", type=Path, help="Write a new JSON file outside release inputs"
    )
    modes.add_argument(
        "--verify", type=Path, help="Compare with canonical JSON for this mode"
    )
    parser.add_argument(
        "--include-blend",
        "--include-sources",
        action="store_true",
        help="Include editable sources",
    )
    parser.add_argument(
        "--game-dir", type=Path, help="Check Steam edition and install state read-only"
    )
    args = parser.parse_args(argv)
    try:
        if args.output and any(
            args.output.resolve().is_relative_to(ROOT / scope) for scope in SCOPES
        ):
            raise ValueError("Keep output outside release inputs")
        if args.game_dir:
            if args.output and args.output.resolve().is_relative_to(
                args.game_dir.resolve()
            ):
                raise ValueError("Keep output outside the game directory")
            installer.operate("status", args.game_dir)
        result = build(ROOT, include_blend=args.include_blend)
        encoded = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
        if args.verify:
            if args.verify.read_bytes() != encoded:
                raise ValueError("Release manifest mismatch")
            print(f"Verified {result['count']} files ({result['bytes']} bytes)")
        elif args.output:
            with args.output.open("xb") as stream:
                stream.write(encoded)
        else:
            print(encoded.decode(), end="")
    except (OSError, subprocess.SubprocessError, ImportError) as exc:
        parser.exit(
            1, f"Cannot inspect or write release files ({type(exc).__name__})\n"
        )
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
