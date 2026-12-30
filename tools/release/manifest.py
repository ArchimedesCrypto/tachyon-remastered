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
ROOT_FILES = {"README.md": "docs", "README_DEV.md": "docs", "Play-Tachyon.cmd": "code"}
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
    "tools/multiplayer/ibrowse.def",
    "tools/multiplayer/netsock.def",
    "tools/multiplayer/deploy/Dockerfile",
    "tools/multiplayer/deploy/fly.toml",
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
    for name, group in REGISTRY.items():
        files[f"art/{name}.json"] = "models"
        base = f"assets/studies/{name}/r01"
        for leaf in ("near.glb", "far.glb", "review.png", "source.blend"):
            files[f"{base}/{leaf}"] = "models"
        if group == "flyable" or name in ("hajod_barracuda", "independent_piranha", "mineral_mining_vessel", "sistine_barge"):
            for plate in ("catalog", "loadout", "plan"):
                files[f"{base}/{plate}.png"] = "stills"
        if name == "kite":
            for leaf in ("inspect.json", "render.json", "sheet.png", "turnaround.png", "wireframe.png"):
                files[f"{base}/{leaf}"] = "stills" if leaf.endswith(".png") else "models"
        if group == "flyable":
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
        "ui_widgets/r01",
        "icons",
        """
        agldspr7 ggldspr7 gld_spr7 gld_spr1 gld_spr2 gld_spr3 gld_spr4
        scr1_spr scr2_spr scr3_spr scr4_spr scr5_spr scr6_spr bsc1_spr bsc2_spr
        slt_spr1 slt_spr2 slt_spr3 slt_spr4 slt_spr5
        lgt1_spr lgt2_spr lgt3_spr lgt4_spr lgt5_spr lgt6_spr
    """,
    )
    pictures(
        "shipyard_views/r01",
        "stills",
        """
        archangl btlax claymr cutlas mace mako orion pegasus phoenx poseid warhmr blade claw
        cutlass mohawk warhammr
    """,
    )
    pictures(
        "comm_stills/r01",
        "stills",
        """
        fagtspk fbernspk fborafsp fboramsp fbosdspk fcathspk fcelspek fdemnspk fdorspk fgalgen
        fixu3spk fixu4spk fixuspek fjakefac fkcspek fmadspk fmercspk fmishspk fnoltspk fpiraspk
        fpixispk frandspk fryanspk fsuspk ftaraspk ftoraspk
    """,
    )
    pictures(
        "briefings/r01",
        "stills",
        """
        blockade combat convoy europa hospital hub letzer mines rescue security span
    """,
    )
    pictures(
        "briefings_arena/r01",
        "stills",
        """
        JOBB05T JOBB09T JOBDI08T JOBDI09T JOBDI10T JOBFR25T JOBFR27T JOBG07T JOBI34T
        JOBI35T JOBI36T JOBI37T JOBI38T JOBI39T JOBI40T JOBI41T
    """,
    )
    pictures(
        "briefings_bora/r01",
        "stills",
        """
        JOBBC01T JOBBC03T JOBBC04T JOBBC05T JOBBC06T JOBBC07T JOBBC08T JOBBC09T
        JOBBC10T JOBBC11T JOBBC12T JOBBC41T JOBBOR7T JOBBOR8T JOBBOR9T
    """,
    )
    pictures(
        "briefings_galspan/r01",
        "stills",
        """
        JOBGAL7T JOBGAL8T JOBGAL9T JOBGC01T JOBGC02T JOBGC03T JOBGC04T JOBGC05T
        JOBGC06T JOBGC07T JOBGC08T JOBGC10T JOBGC41T JOBGC51T
    """,
    )
    pictures(
        "briefings_large/r01",
        "stills",
        """
        JOBBC01 JOBBC05 JOBGC01 JOBGC04 JOBI01B JOBI03 JOBI06 JOBI19 JOBI25 JOB_BDST
        JOB_GDST JOB_GFRG JOB_GSCV JPC_I02 JPC_I21 JPICBURK
    """,
    )
    pictures(
        "briefings_story/r01",
        "stills",
        """
        JOBFR24T JOBI12T JOBI14T JOBI19T JOBI25T JOBI27T JOBI28T JOBI29T JOBI30T
        JOBI33T JOBI47T JOBI48T JPC_I06T JPICFRIG JPICHALY JPICKUIP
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
        "cargo_icons/r01",
        "icons",
        """
        BORA_CD CMP_CORE DATAPACK DROID ENG_CORE IVNT_ITM IVNT_TMP I_ART I_B_CRYS
        I_CARGO1 I_CARGO2 I_CARGO3 I_CARGO4 I_CONTRA I_FOOD I_G_CRYS I_KC2 I_LASER
        I_MED I_MINING I_O_CRYS I_R_CRYS I_SENSOR I_SPARE I_SPCJNK I_TCOIL I_TRADE
        I_V_CRYS I_W_CRYS KC2_CASE LASER PROCESS RIPSTAR STEALTH VACUUM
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
        "jake_strips/r01",
        "stills",
        """
        face jake_keyframe_amber jake_keyframe_green jake_keyframe_violet
        jake_strip_sheet_amber jake_strip_sheet_green jake_strip_sheet_violet tns_fina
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
    speakers = """
        agtspk bernspk borafsp boramsp bosdspk cathspk celspek demnspk dorspk galgen
        ixu3spk ixu4spk ixuspek kcspek madspk mercspk mishspk noltspk obuspk piraspk
        pixispk randspk ryanspk samspk solcom solman suspk taraspk toraspk wing1sp
    """
    for speaker in speakers.split():
        for frame in range(1, 5):
            files[f"assets/studies/portraits/r01/{speaker}{frame}.png"] = "stills"
    pictures("portraits/r01", "stills", "wing2spa wing2spb wing2spc wing2spd jakeface")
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
        "tns_news/r01",
        "stills",
        """
        NWS_BORA NWS_BURK NWS_FRON NWS_GALS NWS_HAL NWS_HUB NWS_JUMP NWS_LUX NWS_NEP
        NWS_PR NWS_RIP NWS_SHUT NWS_SOL NWS_TRAD NWS_TWI NWS_VEG2
    """,
    )
    pictures(
        "tns_news_bulletins/r01",
        "stills",
        """
        nws_009 nws_bih nws_clas nws_cmi nws_cult nws_gat nws_gsbn nws_lit nws_lsl
        nws_mwb1 nws_mwb2 nws_navi nws_neb nws_ober nws_pps nws_vict
    """,
    )
    pictures(
        "tns_news_charts/r01",
        "stills",
        """
        NWS_011A NWS_012 NWS_013B NWS_015A NWS_018A NWS_018B NWS_019A NWS_080 NWS_APTI
        NWS_BOR2 NWS_CHMP NWS_MACH NWS_OPEN NWS_TECH NWS_VGRA
    """,
    )
    pictures(
        "tns_news_extra_a/r01",
        "stills",
        """
        NWS_022B NWS_025 NWS_040A NWS_075A NWS_075B NWS_075C NWS_076 NWS_076B NWS_077
        NWS_077B NWS_BOR NWS_GAL1 NWS_IMG1 NWS_IMG2 NWS_IMG3 NWS_IMG4 NWS_IMG5
    """,
    )
    pictures(
        "tns_news_extra_b/r01",
        "stills",
        """
        NWS_IMG6 NWS_JWIN NWS_LAB NWS_LUXA NWS_LUXB NWS_OLD NWS_ONRL NWS_RRY1 NWS_SG1
        NWS_SG2 NWS_SIS NWS_SIS2 NWS_SOLG NWS_SUSN NWS_TKBK NWS_TYCO NWS_VTER
    """,
    )
    pictures(
        "tns_news_fleet/r01",
        "stills",
        """
        NWS_001 NWS_003 NWS_004 NWS_005 NWS_006 NWS_007 NWS_008 NWS_010 NWS_011B
        NWS_013A NWS_014 NWS_015B NWS_016 NWS_017 NWS_019B NWS_020 NWS_021 NWS_022
        NWS_023 NWS_024
    """,
    )
    pictures(
        "tns_news_story/r01",
        "stills",
        """
        nws_000 nws_002 nws_040b nws_anna nws_atkn nws_brix nws_cass nws_exil nws_hajd
        nws_jake nws_lorn nws_malk nws_oblu nws_rory nws_suit nws_virs
    """,
    )
    pictures(
        "wingmen/r01",
        "stills",
        """
        wing00 wing01 wing01a wing02 wing03 wing04 wing05 wing06 wing07 wing08 wing09
        wing10 wing11 wing12 wing13 wing14 wing15 wing16 wing17 wing18 wing19 wing20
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
    pictures(
        "briefings_large_a/r01",
        "stills",
        """
        jobb09 jobbc03b jobbc03c jobbc03d jobbc07 jobbor07 jobbor08 jobbor09 jobcass
        jobcassb jobcngrt jobdis08 jobdis09 jobdis10 jobfog jobfrn24 jobfrn25 jobfrn26
    """,
    )
    pictures(
        "briefings_large_b/r01",
        "stills",
        """
        jobfrn27 jobg16 jobgal07 jobgal08 jobgal09 jobgc01b jobgc06 jobgc51 jobi11 jobi34a
        jobi34b jobi35a jobi35b jobi36 jobi37 jobi38 jobi39
    """,
    )
    pictures(
        "briefings_large_c/r01",
        "stills",
        """
        job_gaia job_void jobi40a jobi40b jobi41 jobmys08 jobmys09 jobneu24 jobneu25
        jobneu26 jobsing jobsing2 jobsing3 jobwing jpc_i06 jpc_lak1 jpichal2
    """,
    )
    pictures(
        "briefings_small_a/r01",
        "stills",
        """
        jobb10t jobb13t jobb18t jobb24t jobb31t jobfr26t jobg16t jobg22t jobg23t jobg26t
        jobg32t jobgc51b jobi20t jobi21t jobmys8t jobmys9t
    """,
    )
    pictures(
        "briefings_small_b/r01",
        "stills",
        """
        jobne24t jobne25t jobne26t jpc_g17 jpc_i11 jpc_malt jpc_rory jpic_haj jpic_lak
        jpic_lor jpic_mal jpic_onr jpicbase jpicbora jpictring jpictrng
    """,
    )
    pictures(
        "cinematics_intro/r01",
        "cinematics",
        """
        cut_01 cut_02 cut_03 cut_04 cut_05 cut_06 cut_07 cut_08
    """,
    )
    pictures(
        "cinematics_pilot/r01",
        "cinematics",
        """
        departure_1 departure_2 departure_3 departure_4 intro_hero_16x9 intro_shot1
        intro_shot2 intro_shot3 intro_shot4 tcg_gate_1 tcg_gate_2 tcg_gate_3 tcg_gate_4
    """,
    )
    pictures(
        "cinematics_regions/r01",
        "cinematics",
        """
        bora_intro exile_megagate_1 exile_megagate_2 frontier_intro galspan_intro hub_intro
        mystery_intro sol_intro
    """,
    )
    pictures(
        "cinematics_stations/r01",
        "cinematics",
        """
        alpha_dock alpha_leave bora_dock bora_leave frontier_leave galspan_dock galspan_leave
        mystery_leave sol_dock
    """,
    )
    pictures(
        "equip_extra/r01",
        "icons",
        """
        AFTRBRN BLAST BLOSSM BURSTL CLOAK CLOAKB CLUSTERR CORONA CORONAM EMP EMPMENU EMPPOD
        EXAFTERB GABLAST GAT GBLAST GFORTIS GHEAVYL GHELIOS GLIGHTL GMEDL GSECO GSHIELD
        HEAVYL HELIOS HELOSMSL KEYSIG KYSIGSC LIGHTL LIMPM LPIP LPIPB MEDL PLASMA RADDEC
        RAIL REMMINE SARGGEN SCRAM SCRAMB SECO SGPOD SMARTG SMRTDF SMRTSLD SMRTSLDB STING
        TARG TARGB TRACWV
    """,
    )
    pictures(
        "misc_2d/r01",
        "stills",
        """
        cl1b dispstn dispute marsrena megagate mp_prv1a mp_prv1b mp_prv2a mp_prv2b mp_prv3a
        mp_prv3b mp_prv4a mp_prv4b mp_prv5a mp_prv6a venuster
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
    if path.parts[0] == "docs" and (path.suffix == ".md" or (len(path.parts) == 3 and path.parts[1] == "images" and path.suffix == ".png")):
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
