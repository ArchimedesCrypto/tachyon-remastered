"""Tachyon multiplayer session controller and optional Tk front end."""

import asyncio
import configparser
from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
from threading import Thread
from urllib.parse import urlsplit

from tachyon.inventory import APP, locate, manifest_location, steam_libraries
from . import firewall


def _optional(name):
    try:
        return import_module(f".{name}", __package__)
    except ModuleNotFoundError as exc:
        if exc.name != f"{__package__}.{name}":
            raise
        return None


protocol = _optional("protocol")
p2p = _optional("p2p")
signaling_server = _optional("signaling_server")
novaworld_html = _optional("novaworld_html")
SIGNALING = "http://127.0.0.1:8766"
INI = "LabMultiplayer.ini"
DEFAULTS = dict(mode="off", room_code="", bridge_port=27660, game_port=2766,
                host_virtual_ip="127.0.0.1", signaling_url=SIGNALING,
                direct_host="", direct_port=2766,
                browser_url="http://127.0.0.1:8767/novaworld", player_name="Pilot")


def read_config(folder):
    if protocol:
        return protocol.read_config(folder)
    ini = configparser.ConfigParser(interpolation=None)
    ini.read(folder / INI, encoding="utf-8-sig")
    values = {**DEFAULTS, **ini["multiplayer"]} if "multiplayer" in ini else DEFAULTS.copy()
    for key in ("bridge_port", "game_port", "direct_port"):
        values[key] = int(values[key])
    return values


def write_config(folder, **fields):
    if protocol:
        return protocol.write_config(folder, **fields)
    ini = configparser.ConfigParser(interpolation=None)
    ini["multiplayer"] = {**DEFAULTS, **fields}
    with (folder / INI).open("w", encoding="utf-8") as stream:
        ini.write(stream, space_around_delimiters=False)


def game_directory(folder=None):
    supplied = folder or os.getenv("TACHYON_DIR")
    if supplied:
        path = Path(supplied).expanduser().resolve()
        if not path.is_dir():
            raise FileNotFoundError("Choose the game folder containing space.exe")
        return path
    # ocf_probe imports this same locator, along with optional graphics dependencies.
    try:
        return locate()
    except FileNotFoundError:
        for root in (".steam/steam", ".local/share/Steam", ".var/app/com.valvesoftware.Steam/data/Steam"):
            for apps in steam_libraries(Path.home() / root):
                match = manifest_location(apps)
                if match and match[0].is_dir():
                    return match[0].resolve()
        raise FileNotFoundError("Choose the game folder or set TACHYON_DIR") from None


def _files(folder):
    return {p.name.lower(): p for p in folder.iterdir() if p.is_file()}


def check_game(folder):
    files = _files(folder)
    checks = {name: name.lower() in files for name in ("space.exe", "Glide2x.dll")}
    for name in ("Netsock.dll", "Ibrowse.dll"):
        path = files.get(name.lower())
        marker = "LabMultiplayer.ini".encode("utf-16le" if name == "Netsock.dll" else "ascii")
        checks[name + " proxy"] = bool(path and marker in path.read_bytes())
    cfg = files.get("tachyon.cfg")
    text = cfg.read_text(encoding="latin1") if cfg else ""
    for key, value in (("HW_TYPE", "1"), ("PORT", "2766")):
        checks[f"Tachyon.cfg   {key}={value}"] = bool(
            re.search(rf"(?im)^\s*{key}\s*=\s*{value}\s*(?:[;#].*)?$", text))
    return checks


def signaling_url(value):
    value = value.strip().rstrip("/")
    url = urlsplit(value)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.query or url.fragment or url.port == 0 or re.search(r"[\s\x00]", value)):
        raise ValueError("Enter an HTTP or HTTPS signaling address without credentials.")
    return value


def endpoint(value):
    host, _, port = value.strip().partition(":")
    if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.-]*", host)
            or not re.fullmatch(r"[0-9]{1,5}", port) or not 1 <= int(port) <= 65535):
        raise ValueError("Expected HOST:PORT, for example 192.168.1.20:2766")
    return host, int(port)


def room_code(value):
    if protocol:
        return protocol.normalize_room_code(value)
    match = re.fullmatch(r"([a-zA-Z]{2,12})[- ]?([0-9]{4})", value.strip())
    if not match:
        raise ValueError("Expected a room code like BORA-7492")
    return f"{match[1].upper()}-{match[2]}"


def _server(*args):
    if not signaling_server:
        raise RuntimeError("The signaling server module is not installed.")
    return signaling_server.SignalingServer(*args)


def run_server(host, port, relay_port):
    async def serve():
        server = await _server(host, port, relay_port).start()
        try:
            print(f"Listening on {server.url}, UDP {server.relay_port}. Ctrl+C to stop.", flush=True)
            await server.http.serve_forever()
        finally:
            await server.close()

    asyncio.run(serve())


class MultiplayerController:
    """One active game session. The local signaling service can outlive it."""

    def __init__(self, game_dir=None):
        try:
            self.game_dir = game_directory(game_dir)
        except FileNotFoundError:
            if game_dir:
                raise
            self.game_dir = None
        self.mode = "off"
        self.room_code = ""
        self.bridge = self.server = self.web = None
        self.loop = None
        self.warning = ""

    def _run(self, coro):
        # Keep network coroutines alive between synchronous CLI / Tk actions.
        if self.loop is None:
            self.loop = asyncio.new_event_loop()
            self.thread = Thread(target=self.loop.run_forever, daemon=True)
            self.thread.start()
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        try:
            return future.result()
        except KeyboardInterrupt:
            # Let an in-flight start or cleanup finish before closing the event loop.
            future.result()
            raise

    def diagnostics(self, folder=None):
        path = game_directory(folder or self.game_dir)
        checks = check_game(path)
        lines = [("✓  " if ok else "×  ") + label for label, ok in checks.items()]
        return "\n".join(lines + [firewall.check(path)])

    def toggle_server(self):
        if self.server:
            self._run(self.server.close())
            self.server = None
        else:
            self.server = self._run(_server().start())

    def _prepare(self, folder, player_name):
        if self.mode != "off":
            raise RuntimeError("Stop the current session first.")
        self.game_dir = game_directory(folder or self.game_dir)
        if not player_name.strip() or any(c in player_name for c in "\r\n\x00"):
            raise ValueError("Enter a single-line player name.")
        self.player = player_name.strip()
        self.warning = ""

    def host(self, name="Tachyon", mode="basewars", max_players=16, signaling=SIGNALING,
             direct=False, upnp=False, public=False, *, folder=None, player_name="Pilot"):
        self._prepare(folder, player_name)
        mode = {"basewars": "Base Wars", "arena": "Arena Match"}.get(mode, mode)
        if mode not in ("Base Wars", "Arena Match") or not name.strip():
            raise ValueError("Choose a game mode and room name.")
        if not 2 <= int(max_players) <= 32:
            raise ValueError("Max players must be 2 to 32.")
        if direct and public:
            raise ValueError("Public listing needs room-code hosting.")
        if direct:
            self._activate("direct", upnp=upnp)
            return
        code = protocol.generate_room_code() if protocol else f"BORA-{secrets.randbelow(10000):04d}"
        self._activate("host", code, signaling_url(signaling), name=name.strip(), game_type=mode,
                       max_players=int(max_players), public=public, upnp=upnp)

    def _connect(self, mode, code, url, **options):
        factory = p2p.ClientBridge if mode == "client" else p2p.HostBridge
        bridge = factory(mode=mode, room_code=code, signaling_url=url,
                         player_name=self.player, **options)
        try:
            self._run(bridge.start())
        except KeyboardInterrupt:
            self._run(bridge.close())
            raise
        self.bridge = bridge
        if options.get("upnp") and not bridge.gateway:
            self.warning = "UPnP mapping unavailable."

    def direct(self, address, *, folder=None, player_name="Pilot"):
        self._prepare(folder, player_name)
        host, port = endpoint(address)
        self._activate("direct", direct_host=host, direct_port=port)

    def join(self, code, signaling=SIGNALING, *, folder=None, player_name="Pilot"):
        self._prepare(folder, player_name)
        self._activate("client", room_code(code), signaling_url(signaling))

    def browser(self, signaling=SIGNALING, folder=None, player_name="Pilot"):
        if not novaworld_html or not p2p:
            raise RuntimeError("Install the NovaWorld and P2P modules to browse rooms.")
        self._prepare(folder, player_name)
        url = signaling_url(signaling)

        def join_room(code):
            # BrowserServer holds join_lock through its final INI update.
            if self.web is None or self.mode != "browser":
                return False
            self._connect("client", code, url)
            self.room_code = code
            self.mode = "client"
            return True

        web = novaworld_html.make_server(game_dir=self.game_dir, signaling_url=url, on_join=join_room)
        try:
            # Netsock reads mode at load time, before the pilot selects a room.
            write_config(self.game_dir, mode="client", signaling_url=url, player_name=self.player)
            self.mode = "browser"
            self.web = web
            Thread(target=web.serve_forever, daemon=True).start()
        except BaseException:
            web.server_close()
            self.web = None
            self.stop()
            raise

    def _activate(self, mode, code="", url=SIGNALING, *, direct_host="", direct_port=2766, **options):
        proxy_mode = mode
        if p2p and not direct_host:
            self._connect(mode, code, url, **options)
            # A raw UDP host bridge owns 2766. The DLL must use loopback to reach it.
            if mode == "direct":
                proxy_mode = "host"
        elif mode != "direct":
            self.warning = "Configuration only. P2P module missing, no connection."
        elif options.get("upnp"):
            self.warning = "UPnP unavailable without the P2P module."
        self.mode, self.room_code = mode, code
        try:
            write_config(self.game_dir, mode=proxy_mode, room_code=code, signaling_url=url,
                         direct_host=direct_host, direct_port=direct_port, player_name=self.player)
        except BaseException:
            self.stop()
            raise

    def peers(self):
        if not self.bridge:
            return []
        labels = {"direct": "P2P", "relayed": "Relay", "connecting": "Connecting"}
        return [(p["name"], p["virtual_ip"], labels.get(p["transport"], p["transport"]),
                 round(p["rtt_ms"]) if p["rtt_ms"] is not None else "—")
                for p in self.bridge.snapshot()["peers"]]

    def badge(self):
        if self.mode == "direct":
            return "Direct IP"
        if not self.bridge:
            return "Offline"
        if self.mode == "host":
            return "Hosting"
        return {"direct": "P2P Direct", "relayed": "Relayed"}.get(
            self.bridge.snapshot()["transport"], "Punching NAT…")

    def status(self):
        if self.mode == "browser":
            return "Open NovaWorld in Tachyon and choose a room."
        if self.mode == "off":
            return "Local signaling running on 127.0.0.1:8766" if self.server else "Offline"
        if self.mode == "direct":
            text = "Direct IP • Launch Tachyon and select TCPIP."
        elif not self.bridge:
            return self.warning
        else:
            state = self.bridge.snapshot()
            if state["error"]:
                return "Signaling error • " + state["error"]
            if self.mode == "host":
                text = "Hosting • Create the matching TCPIP session in Tachyon."
            elif state["connected"]:
                route = "Relay" if state["transport"] == "relayed" else "P2P Direct"
                ping = state["rtt_ms"]
                text = "Connected via " + route + (f" ({ping:.0f} ms)" if ping is not None else "")
            else:
                text = "Punching NAT…" if state["peers"] else "Host lost. Disconnect and reconnect."
        return (text + " " + self.warning).strip()

    def launch(self):
        if self.mode == "off":
            raise RuntimeError("Host, connect or start the browser first.")
        if self.mode in ("host", "client") and not self.bridge:
            raise RuntimeError(self.warning)
        exe = _files(self.game_dir).get("space.exe")
        if not exe:
            raise FileNotFoundError("space.exe missing in the selected game folder.")
        args = [str(exe)] if sys.platform == "win32" else ["steam", "-applaunch", APP]
        subprocess.Popen(args, cwd=self.game_dir)

    def stop(self):
        if self.web:
            web = self.web
            web.shutdown()
            with web.join_lock:
                self.web = None
            web.server_close()
        try:
            if self.bridge:
                self._run(self.bridge.close())
        finally:
            self.bridge = None
            if self.mode != "off":
                write_config(self.game_dir, mode="off")
                self.mode, self.room_code = "off", ""

    def close(self):
        try:
            self.stop()
        finally:
            try:
                if self.server:
                    self.toggle_server()
            finally:
                if self.loop:
                    self.loop.call_soon_threadsafe(self.loop.stop)
                    self.thread.join()
                    self.loop.close()
                    self.loop = None


def run_gui():
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
    except ImportError as exc:
        raise RuntimeError("Install Python Tk support or use --headless for CLI help.") from exc
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise RuntimeError("Open a desktop session or use --headless for CLI help.") from exc

    root.title("Tachyon   /   Multiplayer")
    bg, panel, ink, teal = "#0b121c", "#152334", "#e4edf7", "#2dd4bf"
    root.configure(bg=bg)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=bg, foreground=ink, fieldbackground=panel,
                    bordercolor=panel, lightcolor=panel, darkcolor=panel, padding=4)
    style.configure("TButton", background=panel, padding=(12, 8))
    style.map("TButton", background=[("active", "#254055")])
    style.configure("Go.TButton", background=teal, foreground=bg)
    style.map("Go.TButton", background=[("active", "#70efdd")])
    style.configure("TNotebook.Tab", padding=(20, 8))
    style.map("TNotebook.Tab", background=[("selected", panel)], foreground=[("selected", teal)])
    style.map("TCheckbutton", background=[("active", panel)])
    style.map("TCombobox", fieldbackground=[("readonly", panel)], foreground=[("readonly", ink)])
    style.configure("Treeview", background=panel, rowheight=26)
    style.configure("Treeview.Heading", foreground=teal)
    style.configure("TEntry", insertcolor=ink)
    header = ttk.Frame(root, padding=(18, 12))
    header.pack(fill="x")
    ttk.Label(header, text="TACHYON   /   MULTIPLAYER", font=("TkDefaultFont", 14, "bold")).pack(side="left")
    badge = ttk.Label(header, text="Offline", foreground=teal, background=panel, padding=(14, 6))
    badge.pack(side="right")
    tabs = ttk.Notebook(root)
    tabs.pack(fill="both", expand=True, padx=14)
    host, join, setup = [ttk.Frame(tabs, padding=12) for _ in range(3)]
    for page, label in zip((host, join, setup), ("Host", "Join", "Setup / Diagnostics")):
        tabs.add(page, text=label)
    note = ttk.Label(root, text="Ready", wraplength=650, padding=(18, 10), foreground=teal)
    note.pack(fill="x")

    def row(parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", pady=2)
        return frame

    def entry(parent, label, variable):
        line = row(parent)
        ttk.Label(line, text=label, width=20).pack(side="left")
        ttk.Entry(line, textvariable=variable, width=42).pack(side="left", fill="x", expand=True)
        return line

    def button(parent, title, action, primary=False):
        item = ttk.Button(parent, text=title, command=action, style="Go.TButton" if primary else "TButton")
        item.pack(side="left", padx=3)
        return item

    def toggle(parent, title):
        value = tk.BooleanVar()
        ttk.Checkbutton(parent, text=title, variable=value).pack(side="left", padx=3)
        return value

    def copy(text):
        root.clipboard_clear()
        root.clipboard_append(text)
        note.configure(text="Copied to clipboard")

    controller = MultiplayerController()
    folder = tk.StringVar(value=str(controller.game_dir or ""))
    url = tk.StringVar(value=SIGNALING)
    name = tk.StringVar(value="Tachyon")
    mode = tk.StringVar(value="Base Wars")
    limit = tk.StringVar(value="16")
    target = tk.StringVar()
    pilot = tk.StringVar(value="Pilot")
    worker = ThreadPoolExecutor(max_workers=1)
    pending = None
    closing = False

    def submit(action, *args, message="Working…", **kwargs):
        nonlocal pending
        if pending is not None or closing:
            return
        note.configure(text=message)
        pending = worker.submit(action, *args, **kwargs)

    def start(hosting):
        if controller.mode != "off":
            note.configure(text="Stop the current session first.")
            return
        options = dict(folder=folder.get(), player_name=pilot.get())
        if hosting:
            submit(controller.host, name.get(), mode.get(), limit.get(), url.get(),
                   direct_hosting.get(), upnp.get(), public.get(), message="Starting host…", **options)
        elif by_ip.get():
            submit(controller.direct, target.get(), **options)
        else:
            submit(controller.join, target.get(), url.get(), message="Punching NAT…", **options)

    def session_buttons(parent, hosting):
        line = row(parent)
        button(line, "Start Hosting" if hosting else "Connect", lambda: start(hosting), True)
        button(line, "Launch Tachyon (space.exe)", lambda: submit(controller.launch))
        button(line, "Stop Hosting" if hosting else "Disconnect", lambda: submit(controller.stop))

    entry(host, "Room name", name)
    line = row(host)
    ttk.Label(line, text="Game mode", width=20).pack(side="left")
    ttk.Combobox(line, values=("Base Wars", "Arena Match"), state="readonly",
                 textvariable=mode, width=16).pack(side="left")
    ttk.Label(line, text="    Max players").pack(side="left")
    ttk.Spinbox(line, from_=2, to=32, width=5, textvariable=limit).pack(side="left")
    line = row(host)
    public = toggle(line, "Public listing")
    upnp = toggle(line, "Auto-UPnP")
    direct_hosting = toggle(line, "Direct IP host")
    entry(host, "Signaling server", url)
    session_buttons(host, True)
    line = row(host)
    code = ttk.Label(line, text="—", foreground=teal, font=("Consolas", 26, "bold"))
    code.pack(side="left", expand=True)
    copy_button = button(line, "Copy Code", lambda: copy(controller.room_code))
    peers = ttk.Treeview(host, columns=("Name", "Virtual IP", "Transport", "Ping ms"),
                         show="headings", height=5)
    for column in peers["columns"]:
        peers.heading(column, text=column)
        peers.column(column, width=140, anchor="center")
    scrollbar = ttk.Scrollbar(host, command=peers.yview)
    peers.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="right", fill="y")
    peers.pack(fill="both", expand=True)

    ttk.Label(join, text="Join a session", font=("TkDefaultFont", 18, "bold")).pack(anchor="w", pady=12)
    by_ip = toggle(row(join), "Direct IP:Port instead of room code")
    entry(join, "Code or host:port", target)
    entry(join, "Signaling server", url)
    session_buttons(join, False)
    ttk.Label(join, text="Multiplayer → TCPIP → Join → click host in Sessions Found",
              foreground=teal).pack(anchor="w", pady=14)

    def refresh():
        submit(controller.diagnostics, folder.get(), message="Checking installation…")

    def browse():
        path = filedialog.askdirectory(parent=root)
        if path:
            folder.set(path)
            refresh()

    def rules():
        try:
            add, remove = firewall.commands(game_directory(folder.get()))
        except (ValueError, OSError) as exc:
            messagebox.showerror("Firewall", str(exc))
            return
        if not remove:
            messagebox.showinfo("Firewall", add)
            return
        dialog = tk.Toplevel(root, bg=bg)
        dialog.title(firewall.TITLE)
        ttk.Label(dialog, text="Review and run in administrator PowerShell on a private network.").pack()
        for title, script in (("Add", add), ("Remove", remove)):
            box = tk.Text(dialog, width=76, height=6, bg=panel, fg=ink, wrap="word")
            box.insert("1.0", script)
            box.configure(state="disabled")
            box.pack(padx=10, pady=6)
            button(row(dialog), f"Copy {title}", lambda s=script: copy(s))

    button(entry(setup, "Game directory", folder), "Browse", browse)
    entry(setup, "Player name", pilot)
    entry(setup, "Signaling server", url)
    line = row(setup)
    button(line, "Refresh", refresh)
    button(line, "Firewall helper", rules)
    report = ttk.Label(setup, wraplength=610, justify="left")
    report.pack(anchor="w", pady=6)
    line = row(setup)
    server_button = button(line, "Start Local Signaling Server", lambda: submit(controller.toggle_server))
    button(line, "Start NovaWorld browser", lambda: submit(controller.browser, url.get(), folder.get(), pilot.get()))

    def poll():
        nonlocal pending
        if pending is not None and pending.done():
            try:
                result = pending.result()
                if isinstance(result, str):
                    report.configure(text=result)
                note.configure(text=controller.status())
            except Exception as exc:
                note.configure(text=str(exc))
                messagebox.showerror("Multiplayer", str(exc), parent=root)
            pending = None
        if pending is None:
            if closing:
                root.quit()
                return
            display_code = controller.room_code if controller.mode == "host" and controller.bridge else ""
            code.configure(text=display_code or "—")
            copy_button.configure(state="normal" if display_code else "disabled")
            badge.configure(text=controller.badge())
            server_button.configure(text=("Stop" if controller.server else "Start") + " Local Signaling Server")
            if controller.mode != "off":
                note.configure(text=controller.status())
                rows = controller.peers()
                if rows != poll.rows:
                    peers.delete(*peers.get_children())
                    for values in rows:
                        peers.insert("", "end", values=values)
                    poll.rows = rows
            elif poll.rows:
                peers.delete(*peers.get_children())
                poll.rows = []
        root.after(300, poll)

    def close():
        nonlocal closing
        closing = True
        note.configure(text="Closing session…")

    poll.rows = []
    root.protocol("WM_DELETE_WINDOW", close)
    if controller.game_dir:
        refresh()
    else:
        tabs.select(setup)
        note.configure(text="Browse to the folder containing space.exe.")
    poll()
    try:
        root.mainloop()
    finally:
        worker.shutdown()
        root.destroy()
        controller.close()
