"""Keep test saves and all display input inside a private, offline Wine desktop."""

from hashlib import sha256
import json
import os
from pathlib import PurePosixPath
import re
import shutil
import subprocess
from time import monotonic, sleep

from tachyon.inventory import locate, scan
from tachyon.tracker import check_installation, check_plan, ROOT
from tools.glide import build as renderer
from tools.glide import briefings, cabin, fleet_packs, model, plates, rooms, worlds
from . import draw_formats, revisions

IMAGE = "tachyon-lab:wine32"
VIEWER_IMAGE = "tachyon-lab:viewer"
GPU_IMAGE = "tachyon-lab:gpu11"
GPU_DIRS = ("/usr/lib/wsl/lib", "/usr/lib/wsl/drivers")
GPU_DEVICE = {"PathOnHost": "/dev/dxg", "PathInContainer": "/dev/dxg", "CgroupPermissions": "rw"}
DESKTOP = "/home/pilot"
LABEL = "org.tachyon-remastered.offline-flight"
CAPTURES = ROOT / ".local" / "lab"
WIDTH, HEIGHT = 640, 480
UHD = (3840, 2160)
UHD_VIEW = (2880, 2160)
SHAPES = ("marker", "roundtrip", "solid", "kite")
# Never expose the whole Steam directory, player data, user config or account files.
# The other inputs come only from the checked resource register.
RUNTIME = frozenset(
    """
    SPACE.EXE BINKPLAY.EXE TACHYON.PFF TACHYON.CD
    HW_D3D.DLL HW_3DFX.DLL IBROWSE.DLL MCP.DLL MSS16.DLL MSS32.DLL NETCOMM.DLL NETSOCK.DLL
    MP3DEC.ASI MSSA3D.M3D MSSA3D2.M3D MSSDOLBY.M3D MSSDS3DH.M3D MSSDS3DS.M3D
    MSSDX7SH.M3D MSSDX7SL.M3D MSSDX7SN.M3D MSSEAX.M3D MSSEAX2.M3D MSSFAST.M3D MSSRSX.M3D
    2JAKE350.WAV BASE0.BIN DISPUTED.BIN FRONT.BIN HELPTEXT.BIN ITEMS.BIN JOBS.BIN
    MPGAMES.BIN SPACEMNU.BIN TTFMUSIC.BIN FACE.DEF
    ADHAG.SCR AQUAR.SCR ATKIN.SCR HAJOD.SCR MERCY.SCR MINE.SCR PLAYER.SCR
    RRORY.SCR SUSAN.SCR TINS.SCR TORAE.SCR
""".split()
) | {f"GLOBAL{i:02}.WNG" for i in (0, 1, 2, 3, 10, 11, 12, 13, *range(18, 26))}

VIDEO = """[VIDEO]
WINDOWED=0
USE_HARDWARE={hardware}
NO_VSYNC=0
RES={res}
HW_TYPE={driver}
DEVICE=1
DEF_GAMMA=100
DEF_BRIGHT=70

[AUDIO]
DEVICE=0
A3D_DEVICE=2
RATE=3
A3D_CHANNELS=24
SFX_CHANNELS=24
"""


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def session_name(value):
    require(re.fullmatch(r"[a-z][a-z0-9-]{0,23}", value), "Use a short lowercase session name")
    return "ttf-lab-" + value


def pick_files(root, inventory):
    allowed = RUNTIME | {name for name, meta in inventory.catalog.items() if "loose_bytes" in meta}
    files = {}
    for path in root.iterdir():
        key = path.name.upper()
        if key not in allowed:
            continue
        require(re.fullmatch(r"[A-Z0-9_]+\.[A-Z0-9]+", key), f"Unexpected filename {key}")
        require(
            key not in files
            and path.is_file()
            and not path.is_symlink()
            and path.resolve().parent == root,
            f"Invalid or duplicate test input {key}",
        )
        require(
            path.suffix.lower() not in {".cfg", ".sav", ".log", ".dat", ".vdf"}, "Private file in inputs"
        )
        files[key] = path
    require(
        {"TACHYON.PFF", "SPACE.EXE"} <= files.keys(), "This test needs the retail game and its archive"
    )
    return {f"{DESKTOP}/{path.name}": path for _, path in sorted(files.items())}


def check_isolation(info, name, expected=None):
    require(info.get("Name") == "/" + name, "Container identity changed")
    config, host = info["Config"], info["HostConfig"]
    require(
        config["Labels"].get(LABEL) == name
        and config["Image"] in {IMAGE, VIEWER_IMAGE, GPU_IMAGE}
        and config["User"] == "pilot",
        "This is not the expected test desktop",
    )
    require(
        host["NetworkMode"] == "none" and not host["Privileged"],
        "The lab must be offline and unprivileged",
    )
    require(
        "ALL" in (host.get("CapDrop") or [])
        and not host.get("CapAdd")
        and any(
            x in ("no-new-privileges", "no-new-privileges=true") for x in (host.get("SecurityOpt") or [])
        ),
        "Missing sandbox settings",
    )
    accelerated = config["Image"] == GPU_IMAGE
    require(
        not host.get("DeviceRequests")
        and (host.get("Devices") or []) == ([GPU_DEVICE] if accelerated else []),
        "Unexpected graphics device",
    )
    graphics = GPU_DIRS if accelerated else ()
    mounts = []
    libraries = set()
    for entry in info["Mounts"]:
        if entry["Destination"] not in graphics:
            mounts.append(entry)
            continue
        require(
            entry["Type"] == "bind"
            and entry.get("Source") == entry["Destination"]
            and entry["RW"] is False
            and entry["Destination"] not in libraries,
            "Unexpected graphics library mount",
        )
        libraries.add(entry["Destination"])
    require(libraries == set(graphics), "Required WSL libraries are missing")
    require(
        bool(mounts)
        and all(
            m["Type"] == "bind"
            and m["RW"] is False
            and PurePosixPath(m["Destination"]).parent.as_posix() == DESKTOP
            for m in mounts
        ),
        "Unexpected or writable mount",
    )
    if expected is not None:
        require({m["Destination"] for m in mounts} == set(expected), "Test input list changed")
    return info["Id"]


def local_docker():
    binary = shutil.which("docker")
    if not binary:
        raise FileNotFoundError("The optional offline lab requires Docker Desktop and a Linux engine")
    require(not os.environ.get("DOCKER_HOST"), "Unset DOCKER_HOST for this local-only test")
    context = call([binary, "context", "show"]).strip()
    prefix = [binary, "--context", context]
    endpoint = call(
        [*prefix, "context", "inspect", context, "--format", "{{.Endpoints.docker.Host}}"]
    ).strip()
    require(
        endpoint.startswith(("npipe:////./pipe/", "unix:///")), "Remote Docker contexts are unsupported"
    )
    return prefix


def call(args, *, timeout=60, input_data=None, binary=False):
    result = subprocess.run(args, capture_output=True, input=input_data, timeout=timeout)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-800:] or f"{args[0]} failed")
    return result.stdout if binary else result.stdout.decode(errors="replace")


def video_settings(hardware, resolution, glide, uhd):
    require(resolution in (0, 1, 2), "Choose an original resolution preset")
    require(not uhd or glide, "The UHD lab display requires --glide")
    require(not glide or (hardware and resolution == 0), "Glide needs the hardware path and preset 0")
    text = VIDEO.format(hardware=int(hardware), res=resolution, driver=1 if glide else 2)
    return text.replace("\n", "\r\n").encode("ascii")


def start_args(docker, name, files, hardware=True, uhd=False, *, viewer=False, gpu=False, widescreen=False):
    require(hardware or not viewer, "Viewer needs the 24-bit desktop")
    require(hardware or not gpu, "GPU rendering needs the 24-bit desktop")
    args = [
        *docker,
        "run",
        "--pull=never",
        "--rm",
        "--detach",
        "--init",
        "--network=none",
        "--name",
        name,
        "--label",
        f"{LABEL}={name}",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=2g",
        "--pids-limit=384",
        "--cpus=4",
        "--shm-size=128m",
    ]
    if widescreen:
        args.extend(["--label", f"{LABEL}.widescreen=1"])
    if gpu:
        args.extend(["--device=/dev/dxg:/dev/dxg:rw", "--label", f"{LABEL}.viewer={int(viewer)}"])
        for path in GPU_DIRS:
            args.extend(["--mount", f"type=bind,src={path},dst={path},ro"])
    for target, source in files.items():
        require("," not in str(source), "A comma in the install path is unsupported")
        args.extend(["--mount", f"type=bind,src={source},dst={target},ro"])
    # Xvfb depth 24 provides Wine's 32-bit Direct3D display. Software needs 16.
    depth = 24 if hardware else 16
    width, height = UHD if uhd else (WIDTH, HEIGHT)
    args.extend(
        [
            GPU_IMAGE if gpu else VIEWER_IMAGE if viewer else IMAGE,
            "Xvfb",
            ":81",
            "-screen",
            "0",
            f"{width}x{height}x{depth}",
            "-nolisten",
            "tcp",
            "-noreset",
        ]
    )
    if os.name == "nt":
        require(
            len(subprocess.list2cmdline(args)) < 32760,
            "Installation path is too long for individual file mounts",
        )
    return args


class Desktop:
    def __init__(self, name):
        self.name = session_name(name)
        self.docker = local_docker()
        self.id = None
        self.viewer = False
        self.gpu = False
        self.widescreen = self.wide_active = False

    def connect(self, expected=None):
        info = json.loads(call([*self.docker, "inspect", "--type", "container", self.name]))[0]
        self.id = check_isolation(info, self.name, expected)
        self.widescreen = info["Config"]["Labels"].get(f"{LABEL}.widescreen") == "1"
        self.gpu = info["Config"]["Image"] == GPU_IMAGE
        self.viewer = info["Config"]["Image"] == VIEWER_IMAGE or (
            self.gpu and info["Config"]["Labels"].get(f"{LABEL}.viewer") == "1"
        )
        return self

    def run(self, *args, **kwargs):
        require(self.id, "Connect to the test desktop first")
        return call([*self.docker, "exec", "-i", self.id, *args], **kwargs)

    def start(
        self,
        game=None,
        hardware=True,
        resolution=0,
        *,
        glide=False,
        uhd=False,
        widescreen=False,
        survey=False,
        mako_trace=False,
        station_studies=False,
        study=None,
        shape=None,
        kite_revision=None,
        sable_revision=None,
        viewer=False,
        gpu=False,
    ):
        require(not widescreen or (glide and uhd), "Widescreen needs --glide --uhd")
        require(not gpu or glide, "The GPU lab needs --glide")
        require(not viewer or glide, "The interactive viewer needs --glide")
        require(not survey or glide, "A frame survey requires --glide")
        require(
            study is None or (glide and study in plates.STUDIES), "Choose a known study with --glide"
        )
        require(
            shape is None or (shape in SHAPES and study == "enamel"),
            "The placement test requires --glide --study enamel",
        )
        require(not mako_trace or shape == "kite", "Mako replay needs --shape kite")
        require(not station_studies or shape == "kite", "Station studies need --shape kite")
        if kite_revision is not None or sable_revision is not None:
            require(shape == "kite", "Choose --shape kite to test ship revisions")
        cfg = video_settings(hardware, resolution, glide, uhd)
        driver = renderer.load_build(playback=viewer and not widescreen) if glide else None
        images = plates.pack(plates.study(study)) if study else None
        mesh = sable = None
        forward = courier = None
        if shape == "kite":
            token, mesh = model.pack(shape, kite_revision)
            print(f"Kite 07 revision {token}, {len(mesh):,} bytes including both levels.")
            try:
                token, sable = model.pack("sable", sable_revision)
                print(f"Sable 18 revision {token}, {len(sable):,} bytes including both levels.")
            except (OSError, ValueError) as exc:
                if sable_revision is not None:
                    raise
                print(f"Keeping the game's Mako ({exc})")
            try:
                forward = cabin.pack()
            except (OSError, ValueError) as exc:
                print(f"Keeping the game's cockpit ({exc})")
            try:
                courier = cabin.pack(cabin.SABLE)
            except (OSError, ValueError) as exc:
                print(f"Keeping the game's Mako cockpit ({exc})")
        root = locate(game)
        report = scan(root)
        _, tables, baseline = check_plan()
        check_installation(report, tables, baseline)
        files = pick_files(root, report)
        args = start_args(
            self.docker, self.name, files, hardware, uhd, viewer=viewer, gpu=gpu, widescreen=widescreen
        )
        identifier = call(args, timeout=150).strip()
        require(re.fullmatch("[a-f0-9]{64}", identifier), "No test container ID")
        try:
            self.connect(files)
            require(self.id == identifier, "Test desktop changed before startup")
            require(self.gpu == gpu, "The requested renderer and test image differ")
            limit = monotonic() + 12
            while self.run("sh", "-c", "xdpyinfo >/dev/null 2>&1 || echo waiting").strip():
                require(monotonic() < limit, "Xvfb did not start")
                sleep(0.2)
            if viewer:
                require(self.viewer, "Wrong image for interactive use")
                self.start_audio()
            else:
                self.run("sh", "-c", "printf 'pcm.!default { type null }\\n' > .asoundrc")
            self.run("sh", "-ec", "set -C; cat > Tachyon.cfg", input_data=cfg)
            if driver:
                if images:
                    self.run(
                        "sh", "-ec", "set -C; cat > LabArt.pack; : > LabArt.enabled", input_data=images
                    )
                    for stream in revisions.STREAMS:
                        self.run("sh", "-ec", f"set -C; cat > {stream.FILENAME}", input_data=stream.pack())
                if mesh or widescreen:
                    self.stage_rooms(widescreen)
                if mako_trace:
                    self.run("sh", "-ec", "set -C; : > LabMako.trace")
                if survey:
                    self.run("sh", "-ec", "set -C; : > LabSurvey.enabled")
                if shape:
                    if mesh:
                        self.run("sh", "-ec", "set -C; cat > LabShape.pack", input_data=mesh)
                    if sable:
                        self.run("sh", "-ec", "set -C; cat > LabSable.pack", input_data=sable)
                    if forward:
                        self.run("sh", "-ec", "set -C; cat > LabCabin.pack", input_data=forward)
                    if courier:
                        self.run("sh", "-ec", "set -C; cat > LabSableCabin.pack", input_data=courier)
                    if mesh:
                        for hull, name in fleet_packs.HULL_FILES.items():
                            try:
                                packet = fleet_packs.pack(hull)
                            except (OSError, ValueError) as exc:
                                print(f"Keeping the game's {hull.title()} ({exc})")
                                continue
                            self.run("sh", "-ec", f"set -C; cat > {name}", input_data=packet)
                            del packet
                        for name, path in cabin.FULL_PACKS.items():
                            try:
                                full = cabin.pack_full(path)
                            except (OSError, ValueError) as exc:
                                print(f"Keeping the game's cockpit for {name} ({exc})")
                                continue
                            self.run("sh", "-ec", f"set -C; cat > {name}", input_data=full)
                        if widescreen:
                            self.stage_wide_cabins()
                        if station_studies:
                            self.stage_station_studies()
                        for index, material in briefings.available():
                            self.run(
                                "sh", "-ec", f"set -C; cat > LabBrief{index}.pack", input_data=material
                            )
                        for index, material in worlds.available():
                            self.run(
                                "sh", "-ec", f"set -C; cat > LabWorld{index}.pack", input_data=material
                            )
                    self.run("sh", "-ec", f"set -C; : > LabShape.{shape}")
                self.run("sh", "-ec", "set -C; cat > Glide2x.dll", input_data=driver[renderer.DRIVER])
                self.run(
                    "sh",
                    "-ec",
                    "set -C; cat > OpenGLid.ini",
                    input_data=renderer.settings(driver[renderer.SETTINGS], uhd),
                )
            # Skip optional Mono and Gecko setup dialogs in the offline image.
            prefix = "WINEDLLOVERRIDES=mscoree,mshtml= " if gpu else ""
            if gpu:
                check = self.run("glxinfo", "-B")
                require(
                    "OpenGL renderer string: D3D12 (" in check, "WSL did not expose a D3D12 renderer"
                )
            self.run("sh", "-c", prefix + "wineboot --init > /tmp/startup.log 2>&1", timeout=90)
            print(f"Isolated {self.name} with {len(files)} read-only inputs and no network.")
        except BaseException:
            call([*self.docker, "stop", "-t", "2", identifier])
            raise

    def stage_rooms(self, widescreen=False):
        for wide in (False, True) if widescreen else (False,):
            prefix = "LabRoomWide" if wide else "LabRoom"
            for index, material in rooms.available(wide=wide):
                self.run("sh", "-ec", f"set -C; cat > {prefix}{index}.pack", input_data=material)
        if widescreen:
            self.run("sh", "-ec", "set -C; : > LabWidescreen.enabled")

    def stage_station_studies(self):
        from tools.glide import registry, world_packs

        for kit in world_packs.STATION_KITS:
            self.run("sh", "-ec", 'set -C; cat > "$1"', "station", world_packs.HULL_FILES[kit],
                     input_data=registry.pack_study(kit))

    def stage_wide_cabins(self):
        for name in cabin.wide_names():
            try:
                material = cabin.pack_named(name)
            except (OSError, ValueError) as exc:
                print(f"Keeping the centered cockpit for {name} ({exc})")
                continue
            self.run("sh", "-ec", f"set -C; cat > {name}", input_data=material)

    def start_audio(self):
        """Render only the virtual desktop's audio to its own output monitor."""
        require(self.viewer and self.id, "Connect to an interactive lab first")
        self.run(
            "sh",
            "-ec",
            r"""
            umask 077
            mkdir -m 700 /tmp/flight-pulse
            pulseaudio -n --daemonize=yes --exit-idle-time=-1 --log-target=file:/tmp/pulse.log \
                -L module-native-protocol-unix \
                -L 'module-null-sink sink_name=flight rate=44100 channels=2'
            pactl set-default-sink flight
            pactl list short sources | grep -q 'flight[.]monitor'
            printf 'pcm.!default { type pulse }\nctl.!default { type pulse }\n' > .asoundrc
            """,
        )

    def launch(
        self,
        *,
        resume=False,
        refresh_driver=False,
        refresh_art=False,
        formats=False,
        station_trace=False,
        kite_revision=None,
        sable_revision=None,
    ):
        """Start a fresh session or reopen the same private desktop after a normal quit."""
        require(self.id, "Connect to the test desktop first")
        require(resume or not (refresh_driver or refresh_art), "Use relaunch to refresh the lab")
        require(not (refresh_driver and refresh_art), "An art refresh includes the driver")
        if station_trace:
            require(not formats and self.run("sh", "-c", "if test -f Glide2x.dll; then echo glide; fi").strip() == "glide",
                    "Station tracing requires a Glide desktop")
        if kite_revision is not None or sable_revision is not None:
            require(refresh_art, "Ship revisions on relaunch require --refresh-art")
        if formats:
            require(not resume and not self.viewer, "Use a fresh Direct3D control without the viewer")
            settings = self.run("cat", "Tachyon.cfg").splitlines()
            require(
                "HW_TYPE=2" in settings and "USE_HARDWARE=1" in settings,
                "Draw format counts require a Direct3D control",
            )
        payload, digest, extra = None, "", ()
        if refresh_art:
            records = revisions.artwork(
                self.viewer and not self.widescreen, kite_revision=kite_revision, sable_revision=sable_revision
            )
            options = dict(widescreen=self.widescreen, include_portraits=True, include_icons=True,
                           include_encyclopedia=True, include_media=True)
            payload, checksum = revisions.bundle(records, **options)
            extra = (checksum, *revisions.files(**options))
        elif refresh_driver:
            payload = renderer.load_build(playback=self.viewer and not self.widescreen)[renderer.DRIVER]
            digest = sha256(payload).hexdigest()
        # Wine may keep a process alive after its window goes away. Wait for a clean
        # exit and never terminate the old client to gain access to a pilot's save.
        self.run(
            "sh",
            "-ec",
            """
            mkdir /tmp/flight-active || { echo 'Quit normally first or wait for the pilot transfer' >&2; exit 1; }
            trap 'rmdir /tmp/flight-active' EXIT
            if test "$1" = resume; then
                if ! test -d /tmp/flight-started || ! test -f /tmp/flight.log; then
                    echo 'Use launch first in this desktop' >&2; exit 1
                fi
                if ! timeout 4 wineserver -w; then
                    echo 'Quit normally first and wait for Wine to finish' >&2; exit 1
                fi
            else
                mkdir /tmp/flight-started || {
                    echo 'Use relaunch after quitting or start a fresh session' >&2; exit 1
                }
            fi
            if test "$#" -gt 2; then
            """
            + revisions.UPDATE
            + """
            elif test -n "$2"; then
                test -f Glide2x.dll && ! test -L Glide2x.dll && test -f OpenGLid.ini || {
                    echo 'Use an existing Glide lab to refresh the driver' >&2; exit 1
                }
                stage=$(mktemp ./renderer.XXXXXXXX)
                trap 'unlink "$stage"; rmdir /tmp/flight-active' EXIT
                cat > "$stage"
                echo "$2  $stage" | sha256sum -c --status
                mv -fT "$stage" Glide2x.dll
                trap 'rmdir /tmp/flight-active' EXIT
            fi
            : > /tmp/flight-generation
            trap - EXIT
            """,
            "flight",
            "resume" if resume else "first",
            digest,
            *extra,
            input_data=payload,
        )
        if refresh_art:
            print(f"Refreshed {len(extra) - 1} lab components from visual bundle {checksum}")
        if refresh_driver:
            print(f"Refreshed lab OpenGLide SHA-256 {digest}")
        cmd = "trap 'rmdir /tmp/flight-active' EXIT; WINEDEBUG=+loaddll wine ./space.exe > /tmp/flight.log 2>&1"
        script = [draw_formats.COMMAND, "formats", draw_formats.SUMMARY] if formats else [cmd]
        env = ["-e", "TACHYON_STATION_TRACE=1"] if station_trace else []
        call([*self.docker, "exec", "-d", *env, self.id, "sh", "-c", *script])
        self.focus_input()
        if self.run("sh", "-c", "if test -f Glide2x.dll; then echo glide; fi").strip():
            self.check_glide()

    def focus_input(self):
        # A Wine startup window can disappear between search and focus.
        # Re-select the titled game client only on that specific X11 race.
        find = ("timeout", "30", "xdotool", "search", "--sync", "--onlyvisible")
        try:
            self.run(*find, "--class", "^space[.]exe$", "windowfocus", timeout=35)
        except RuntimeError as exc:
            if "BadWindow" not in str(exc):
                raise
            self.run(*find, "--name", "^Tachyon:", "windowfocus", timeout=35)

    def check_glide(self):
        screen = self.run("xdotool", "getdisplaygeometry").strip()
        require(screen in {"640 480", "3840 2160"}, "Unexpected lab display")
        self.wide_active = False
        uhd = screen == "3840 2160"
        width, height = UHD_VIEW if uhd else (WIDTH, HEIGHT)
        target = ("xdotool", "search", "--onlyvisible", "--name")
        # Wine can expose a provisional window before the driver creates its
        # final surface. In WoW64 the renderer can initialize twice. Wait for
        # the named client's logical size before validating both windows.
        limit = monotonic() + 30
        while monotonic() < limit:
            ready = self.run(
                "sh",
                "-c",
                r"""
                if grep -iq 'loaddll.*loaded.*glide2x\.dll' /tmp/flight.log &&
                   test OpenGLid.log -nt /tmp/flight-generation &&
                   grep -q '^Renderer:' OpenGLid.log 2>/dev/null &&
                   xdotool search --onlyvisible --name '^Tachyon:' getwindowgeometry --shell 2>/dev/null |
                   grep -qx 'WIDTH=640'; then echo ready; fi
            """,
            )
            if ready.strip() == "ready":
                if self.gpu:
                    renderer = self.run("grep", "^Renderer:", "OpenGLid.log").strip().splitlines()[-1]
                    require(re.match(r"^Renderer:\s+D3D12 \(", renderer), "Wine did not use the WSL GPU")
                    print(renderer)
                geometry = self.run(*target, "^Tachyon:", "windowfocus", "getwindowgeometry", "--shell")
                require("X=0\nY=0\nWIDTH=640\nHEIGHT=480\n" in geometry, "Input window is misaligned")
                x = (UHD[0] - width) // 2 if uhd else 0
                if uhd:
                    backdrop = self.run(*target, "^Glide presentation$", "getwindowgeometry", "--shell")
                    require("X=0\nY=0\nWIDTH=3840\nHEIGHT=2160\n" in backdrop, "Invalid backdrop")
                    # Wine may recreate the context. Only its last verified child is active.
                    mode = self.run(
                        "sh", "-ec",
                        r"""
                        last=$(grep -a '^Presentation:' OpenGLid.log | tail -1 | tr -d '\r')
                        if printf '%s\n' "$last" | grep -qx "$1"; then exit 0; fi
                        test -f LabWidescreen.enabled && test "$last" = 'Presentation: 3840x2160+0+0' ||
                            { echo 'Unexpected Glide presentation' >&2; exit 1; }
                        echo wide
                        """,
                        "presentation", f"^Presentation: {width}x{height}+{x}+0",
                    ).strip()
                    if mode == "wide":
                        self.wide_active = True
                        width, height = UHD
                        x = 0
                print(
                    f"OpenGLide active. {width} x {height} at ({x}, 0) on {screen.replace(' ', ' x ')}."
                )
                return
            sleep(0.25)
        raise RuntimeError(
            "Glide did not report an active renderer and expected window. Check lab info."
        )

    def artwork(self, state):
        require(state in ("on", "off", "status"), "Choose on, off or status")
        return self.run(
            "sh",
            "-ec",
            """
            test -f LabArt.enabled || { echo 'Start with --glide --study first' >&2; exit 1; }
            case "$1" in
                off) : > LabArt.disabled ;;
                on) if test -f LabArt.disabled; then unlink LabArt.disabled; fi ;;
            esac
            if test -f LabArt.disabled; then echo 'Requested off'; else echo 'Requested on'; fi
            if test -f OpenGLid.log; then grep '^Art:' OpenGLid.log | tail -10; fi
            """,
            "art",
            state,
        ).strip()

    def foreground(self, state):
        """A survey request only. Other camera views keep their normal art settings."""
        require(state in ("original", "study", "status"), "Choose original, study or status")
        return self.run(
            "sh",
            "-ec",
            """
            test -f LabSurvey.enabled && test -f LabShape.kite && test -f LabArt.enabled ||
                { echo 'Start a Kite study with --survey first' >&2; exit 1; }
            case "$1" in
                original) if ! test -f LabPair.original; then set -C; : > LabPair.original; fi ;;
                study) if test -f LabPair.original; then unlink LabPair.original; fi ;;
            esac
            if test -f LabPair.original; then echo 'Requested original'; else echo 'Requested study'; fi
            if test -f OpenGLid.log; then grep -a '^Depth trial:' OpenGLid.log | tail -4; fi
            """,
            "foreground",
            state,
        ).strip()

    def mouse(self, x, y, click):
        require(0 <= x < WIDTH and 0 <= y < HEIGHT, "Pick a point on the test display")
        args = ["xdotool", "mousemove", str(x), str(y)]
        if click:
            # A single instantaneous click can fall between two input polls.
            args.extend(["sleep", "0.12", "mousedown", "1", "sleep", "0.14", "mouseup", "1"])
        self.run(*args)

    def key(self, key, hold=120):
        require(re.fullmatch(r"[a-zA-Z0-9_]{1,16}", key), "One X key name required")
        require(10 <= hold <= 3000, "Invalid hold duration")
        self.run("xdotool", "keydown", key, "sleep", str(hold / 1000), "keyup", key)

    def look(self, dx, dy, steps=1):
        """Send relative mouse travel to this desktop's centered flight control."""
        require(all(type(v) is int for v in (dx, dy, steps)), "Use integer mouse deltas")
        require(
            -320 <= dx <= 319 and -240 <= dy <= 239 and 1 <= steps <= 60,
            "Use a logical screen delta and 1 to 60 steps",
        )
        motion = ["mousemove_relative", "--", str(dx), str(dy), "sleep", "0.12"]
        self.run("xdotool", *(motion * steps))

    def screenshot(self, title):
        require(re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", title), "Use a short label for the capture")
        folder = CAPTURES / self.name
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / (title + ".png")
        data = self.run("sh", "-c", "scrot -o /tmp/frame.png && cat /tmp/frame.png", binary=True)
        require(data.startswith(b"\x89PNG\r\n\x1a\n"), "Display capture failed")
        with path.open("xb") as out:
            out.write(data)
        return path

    def stop(self):
        require(self.id, "Connect to the test desktop first")
        call([*self.docker, "stop", "-t", "3", self.id], timeout=45)
