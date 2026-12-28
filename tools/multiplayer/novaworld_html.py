"""Loopback NovaWorld pages for the original Ibrowse HTML renderer."""

import argparse
import configparser
from html import escape
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import tempfile
from threading import Lock
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

SIGNALING = "http://127.0.0.1:8766"
TITLE = "TACHYON: THE FRINGE — COMMUNITY P2P BROWSER"


def _config(path):
    ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
    ini.read(path, encoding="utf-8-sig")
    if not ini.has_section("multiplayer"):
        ini.add_section("multiplayer")
    return ini


def _code(value):
    if isinstance(value, str):
        match = re.fullmatch(r"([A-Za-z]{2,12})[- ]?([0-9]{4})", value.strip())
        if match:
            return f"{match[1].upper()}-{match[2]}"
    return None


def _rooms(base):
    url = base.rstrip("/") + "/api/rooms"
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Invalid signaling URL")
    with urlopen(url, timeout=1.5) as response:
        data = json.loads(response.read(512 * 1024))
    rooms = data.get("rooms") if isinstance(data, dict) else data
    if not isinstance(rooms, list):
        raise ValueError("Invalid room list")
    for room in rooms:
        if not isinstance(room, dict) or not room.get("public", True) or room.get("private"):
            continue
        code = _code(room.get("code", room.get("room_code")))
        if code:
            yield code, room


def _row(code, room):
    def field(value):
        return escape(str(value)[:48])

    name = field(room.get("name", room.get("room_name", code)))
    mode = field(room.get("game_type", room.get("mode", "Arena Match")))
    players = field(room.get("player_count", room.get("players", 0)))
    capacity = field(room.get("max_players", 16))
    locked = room.get("password_required") or room.get("has_password") or room.get("password")
    return (
        f'<tr bgcolor="#102235"><td>{name}</td><td>{code}</td><td>{mode}</td>'
        f'<td>{players}/{capacity}</td><td>{"[KEY]" if locked else "-"}</td>'
        f'<td><a href="/join?code={code}">[JOIN]</a></td></tr>'
    )


def _page(content, status):
    return f"""<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.01 Transitional//EN"
 "http://www.w3.org/TR/html4/loose.dtd">
<html><head><title>{TITLE}</title>
<meta name="status" content="{status}"></head>
<body bgcolor="#050b14" text="#d8f3ff" link="#38e8c6" vlink="#38e8c6">
<font color="#38e8c6" size="4"><b>{TITLE}</b></font>
<p><a href="/novaworld">[Refresh]</a> &nbsp; Host a room in the multiplayer companion.</p>
{content}
</body></html>""".encode("ascii", "xmlcharrefreplace")


class BrowserServer(ThreadingHTTPServer):
    def __init__(self, host, port, game_dir, signaling_url, on_join):
        if host not in ("127.0.0.1", "localhost"):
            raise ValueError("NovaWorld requires loopback")
        self.ini = Path(game_dir).resolve() / "LabMultiplayer.ini"
        self.signaling_url = signaling_url
        self.on_join = on_join
        self.join_lock = Lock()
        self.room_code = None
        super().__init__((host, port), BrowserHandler)

    def rooms(self):
        base = self.signaling_url or _config(self.ini)["multiplayer"].get("signaling_url", SIGNALING)
        return list(_rooms(base))

    def join(self, code):
        with self.join_lock:
            if self.on_join and self.on_join(code) is False:
                raise ValueError("Room rejected")
            # The companion may have written fresh bridge settings during on_join.
            ini = _config(self.ini)
            ini["multiplayer"].update(mode="client", room_code=code)
            stream = tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.ini.parent, delete=False
            )
            pending = Path(stream.name)
            try:
                with stream:
                    ini.write(stream, space_around_delimiters=False)
                pending.replace(self.ini)
            finally:
                pending.unlink(missing_ok=True)
            self.room_code = code


class BrowserHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *args):
        pass  # Keep room codes out of logs.

    def reply(self, body, status=200, mime="text/html"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=us-ascii")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Connection", "close")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
        self.close_connection = True

    def local_request(self):
        # Allow HTTP/1.0 without Host, reject cross-site joins from modern browsers.
        port = self.server.server_port
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        if port == 80 or self.request_version == "HTTP/1.0":
            hosts.update(("127.0.0.1", "localhost"))
        host = self.headers.get("Host")
        if host and host.lower() not in hosts:
            return False
        if self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin"):
            return False
        for key in ("Origin", "Referer"):
            if key in self.headers and urlsplit(self.headers[key]).netloc.lower() not in hosts:
                return False
        return True

    def do_GET(self):
        try:
            request = urlsplit(self.path)
            if request.path == "/join":
                if not self.local_request():
                    return self.reply(_page("Local requests only.", "blocked"), 403)
                values = parse_qs(request.query, keep_blank_values=True).get("code", [])
                code = _code(values[0]) if len(values) == 1 else None
                if not code:
                    return self.reply(_page("Invalid room code.", "invalid"), 400)
                try:
                    self.server.join(code)
                except Exception:
                    return self.reply(_page("Could not join. Check the companion.", "error"), 503)
                return self.reply(_page(
                    f"<p>Connected to {code}! Exit NovaWorld -&gt; click TCPIP / LAN -&gt; "
                    "Join -&gt; select the host in Sessions Found!</p>", "connected"
                ))
            if request.path not in ("/", "/index.html", "/novaworld", "/status"):
                return self.reply(_page("Page not found.", "missing"), 404)
        except ValueError:
            return self.reply(_page("Invalid request.", "invalid"), 400)
        try:
            rooms = self.server.rooms()
        except (OSError, HTTPException, ValueError, configparser.Error):
            rooms = None
        if request.path == "/status":
            data = dict(online=rooms is not None, rooms=len(rooms or []), room_code=self.server.room_code)
            return self.reply(json.dumps(data).encode("ascii"), mime="application/json")
        if rooms is None:
            return self.reply(_page("<p>Signaling offline. Check the companion and refresh.</p>", "offline"))
        if not rooms:
            return self.reply(_page("<p>No public rooms available.</p>", "empty"))
        rows = "\n".join(_row(code, room) for code, room in rooms)
        self.reply(_page(
            '<table width="100%" cellpadding="3" cellspacing="1" border="0">'
            '<tr bgcolor="#18405a"><th>Room Name</th><th>Code</th><th>Mode</th>'
            f'<th>Players</th><th>Password</th><th>Join</th></tr>{rows}</table>', "online"
        ))


def make_server(host="127.0.0.1", port=8767, *, game_dir=".", signaling_url=None, on_join=None):
    """Return an unstarted server. on_join(code) runs on an HTTP worker thread."""
    return BrowserServer(host, port, game_dir, signaling_url, on_join)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--game-dir", type=Path, default=Path.cwd())
    parser.add_argument("--signaling-url")
    with make_server(**vars(parser.parse_args())) as server:
        server.serve_forever()
