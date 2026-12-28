import configparser
from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Thread
import unittest

from tools.multiplayer import build_ibrowse, novaworld_html
from tools.probe import compiler_environment


HARNESS = r"""
#include <windows.h>
#include <stdio.h>
#include <string.h>
int main(int argc, char** argv) {
    HMODULE dll = LoadLibraryA("Ibrowse.dll");
    if (!dll || argc != 3) return 100;
    for (int i = 1; i <= 29; ++i) {
        FARPROC proc = GetProcAddress(dll, MAKEINTRESOURCEA(i));
        if (!proc) return i;
        if (i == 21) {
            using Open = const char* (__cdecl *)(const char*);
            auto open = reinterpret_cast<Open>(GetProcAddress(dll, "ibrowse_OpenURL"));
            if (!open) return i;
            const char* url = open(argv[1]);
            if (strcmp(url, argv[2])) return i;
            puts(url);
        } else {
            using Forward = int (__cdecl *)(int, int);
            auto call = reinterpret_cast<Forward>(proc);
            if (call(77, 12) != i * 100 + 65) return i;
        }
    }
    return 0;
}
"""

MOCK = r"""
#include <string.h>
extern "C" const char* __cdecl ibrowse_OpenURL(const char* url) {
    static char seen[1024];
    strcpy_s(seen, url);
    return seen;
}
"""


def build_browser_harness(root, env, exports):
    compiler = shutil.which("cl", path=env["PATH"])
    mock = MOCK + "".join(
        f'extern "C" int __cdecl {name}(int a, int b) {{ return {i} * 100 + a - b; }}\n'
        for i, name in exports.items() if i != 21
    )
    (root / "mock.cpp").write_text(mock, encoding="ascii")
    (root / "probe.cpp").write_text(HARNESS, encoding="ascii")
    (root / "mock.def").write_text(
        build_ibrowse.DEFINITION.read_text().replace("LIBRARY Ibrowse", ""), encoding="ascii"
    )
    for args in [
        ["mock.cpp", "/LD", "/Fe:Ibrowse.original.dll", "/link",
         "/DEF:mock.def"],
        ["probe.cpp"],
    ]:
        subprocess.run([compiler, "/nologo", "/MT", *args], env=env,
                       cwd=root, check=True, timeout=60)


@unittest.skipUnless(os.name == "nt", "Requires x86 MSVC and Windows")
class Proxy(unittest.TestCase):
    def test_proxy(self):
        from tools.studio.ocf_probe import locate

        env = compiler_environment()
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            dll = build_ibrowse.build(root, env)
            exports = build_ibrowse.validate(dll)
            try:
                retail = locate() / "Ibrowse.dll"
            except FileNotFoundError:
                retail = None
            if retail and retail.is_file():
                self.assertEqual(exports, build_ibrowse.exports(retail))

            build_browser_harness(root, env, exports)

            def check(url, expected):
                subprocess.run([root / "probe.exe", url, expected], cwd=root, check=True, timeout=10,
                               stdout=subprocess.PIPE)

            legacy = "http://www.novalogic.com/games/tachyon/index.html"
            local = "http://127.0.0.1:8767/novaworld"
            check(legacy, local)
            backup = root / "tachyon-remastered.original"
            backup.mkdir()
            (root / "Ibrowse.original.dll").rename(backup / "Ibrowse.dll")
            for url in ["HTTPS://NovaWorld.COM:80/", "http://server.NOVAWORLD.net?x",
                        "http://www.novalogic.com/redirect/ttfdrev1.htm"]:
                check(url, local)
            for url in [local, "http://example.org/novalogic.com", "http://notnovaworld.com/",
                        "http://novalogic.com.example.org/", "http://novaworld.com@other.org/"]:
                check(url, url)
            custom = "http://127.0.0.1:8888/index.html"
            ini = root / "LabMultiplayer.ini"
            for settings, expected in [
                ("browser_url=" + custom, custom), ("browser_url=", legacy),
                ("novaworld_browser=0\nbrowser_url=" + custom, legacy),
            ]:
                ini.write_text("[multiplayer]\n" + settings + "\n", encoding="ascii")
                check(legacy, expected)


@contextmanager
def serving(server):
    with server:
        worker = Thread(target=server.serve_forever, args=(0.02,))
        worker.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            worker.join()


class Signaling(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/api/rooms":
            return self.send_error(404)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"rooms": self.server.rooms}).encode())

    def log_message(self, *args):
        pass


class Browser(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.ini = Path(work.name) / "LabMultiplayer.ini"
        self.joined = []
        self.server = novaworld_html.make_server(port=0, game_dir=work.name, on_join=self.joined.append)
        self.port = self.enterContext(serving(self.server))

    def get(self, path, status=200, **headers):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=4)
        try:
            conn.request("GET", path, headers=headers)
            response = conn.getresponse()
            body = response.read()
            self.assertEqual(response.status, status)
            self.assertEqual(response.version, 10)
            self.assertEqual(response.getheader("Content-Length"), str(len(body)))
            self.assertEqual(response.getheader("Connection"), "close")
            return body.decode("ascii")
        finally:
            conn.close()

    def test_live_empty_and_offline(self):
        signal = ThreadingHTTPServer(("127.0.0.1", 0), Signaling)
        signal.rooms = [
            dict(room_code="BORA-7492", name="Bora <Fleet> & Co", game_type="Base Wars",
                 player_count=3, max_players=16, has_password=True, public=True),
            dict(code="SOL-0001", name="Private", public=False),
            dict(code="<bad>", name="Invalid"),
        ]
        with serving(signal) as port:
            self.ini.write_text(f"[multiplayer]\nsignaling_url=http://127.0.0.1:{port}\n")
            for path in ["/novaworld", "/", "/index.html"]:
                page = self.get(path)
                for value in ["<title>TACHYON", '<meta name="status"', "<table", "Base Wars",
                              "Bora &lt;Fleet&gt; &amp; Co", "3/16", "[KEY]",
                              'href="/join?code=BORA-7492">[JOIN]']:
                    self.assertIn(value, page)
                for value in ["Private", "Invalid", "<script", "<style"]:
                    self.assertNotIn(value, page)
            self.assertEqual(json.loads(self.get("/status"))["rooms"], 1)
            signal.rooms = []
            self.assertIn("No public rooms", self.get("/"))
        self.assertIn("offline", self.get("/novaworld"))
        self.assertFalse(json.loads(self.get("/status"))["online"])

    def test_join(self):
        self.ini.write_text("[other]\nkeep=yes\n[multiplayer]\nplayer_name=Pilot\nmode=off\n")
        page = self.get("/join?code=BORA-7492")
        self.assertIn("Connected to BORA-7492!", page)
        self.assertIn("Sessions Found!", page)
        self.assertEqual(self.joined, ["BORA-7492"])
        config = configparser.ConfigParser()
        config.read(self.ini)
        self.assertEqual(config["other"]["keep"], "yes")
        self.assertEqual(dict(config["multiplayer"]),
                         dict(player_name="Pilot", mode="client", room_code="BORA-7492"))

    def test_join_rejections(self):
        self.get("/join?code=BORA-7492%0Amode=host", 400)
        self.get("/join?code=BORA-7492", 403, Origin="https://example.org")
        self.get("/join?code=BORA-7492", 403, Host="example.org")
        self.assertEqual(self.joined, [])
        self.server.on_join = lambda code: False
        self.get("/join?code=BORA-7492", 503)
        self.assertFalse(self.ini.exists())
