"""Exercise the x86 proxy entirely in disposable directories on loopback."""

from contextlib import contextmanager
from functools import partial
import os
from pathlib import Path
import shutil
import socket
import struct
import subprocess
import tempfile
import unittest

from unittest.mock import patch
from urllib.parse import urljoin
from urllib.request import urlopen

from tests.test_ibrowse_novaworld import build_browser_harness
from tests.test_multiplayer_p2p import eventually
from tools.multiplayer import app, build_ibrowse, build_netsock, p2p, protocol, stage
from tools.multiplayer.signaling_server import SignalingServer


HARNESS = r"""
#include <winsock2.h>
#include <windows.h>
#include <stdlib.h>
#include <stdio.h>

int main(int argc, char** argv) {
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
    HMODULE m = LoadLibraryW(L".\\Netsock.dll");
    if (!m || argc != 3) return 1;
    if (argv[1][0] == 'r') {
        // Supply writable storage and spare zeroed cdecl slots. Never join or host.
        typedef void (__cdecl *Call)(int,int,int,int,int,int,int,int);
        const char* names[] = {"netsock_Init", "netsock_InitTCPIP", "netsock_Close"};
        for (auto name : names) {
            Call call = (Call)GetProcAddress(m, name);
            if (!call) return 2;
            static char scratch[65536];
            call((int)scratch,0,0,0,0,0,0,0);
        }
        return GetModuleHandleW(L"Netsock.original.dll") ? 0 : 3;
    }
    typedef int (__cdecl *Run)(char, int);
    Run run = (Run)GetProcAddress(m, MAKEINTRESOURCEA(18));
    if (!run) return 4;
    int rc = run(argv[1][0], atoi(argv[2]));
    if (rc != 12345) {
        fprintf(stderr, "mock failure at line %d, WSA %d\n", rc, WSAGetLastError());
        return 5;
    }
    for (int ordinal = 1; ordinal <= 30; ++ordinal) {
        if (ordinal == 18) continue;
        typedef int (__cdecl *Probe)(int);
        Probe probe = (Probe)GetProcAddress(m, MAKEINTRESOURCEA(ordinal));
        if (!probe || probe(100) != 100 + ordinal) return 8;
    }
    // Even in bridge mode the executable's own WSOCK32 imports remain ordinary.
    WSADATA w;
    if (WSAStartup(MAKEWORD(2,2), &w)) return 6;
    SOCKET s = socket(AF_INET, SOCK_DGRAM, 0);
    sockaddr_in addr = {};
    addr.sin_family = AF_INET;
    int n = sizeof(addr);
    if (bind(s, (sockaddr*)&addr, n) || getsockname(s, (sockaddr*)&addr, &n)
        || addr.sin_addr.s_addr != INADDR_ANY) return 7;
    closesocket(s);
    WSACleanup();
    return 0;
}
"""

MOCK = r"""
#include <winsock2.h>
#include <windows.h>
#include <string.h>

#define CHECK(expr) if (!(expr)) return __LINE__
extern "C" __declspec(dllexport) int __cdecl netsock_Init(char role, int port) {
    WSADATA w;
    CHECK(!WSAStartup(MAKEWORD(1,1), &w));
    SOCKET s = socket(AF_INET, SOCK_DGRAM, 0);
    CHECK(s != INVALID_SOCKET);
    BOOL yes = TRUE;
    CHECK(!setsockopt(s, SOL_SOCKET, SO_BROADCAST, (char*)&yes, sizeof(yes)));
    int optlen = sizeof(yes);
    yes = FALSE;
    CHECK(!getsockopt(s, SOL_SOCKET, SO_BROADCAST, (char*)&yes, &optlen) && yes);
    u_long nonblocking = 1;
    CHECK(!ioctlsocket(s, FIONBIO, &nonblocking));
    sockaddr_in a = {};
    a.sin_family = AF_INET;
    a.sin_addr.s_addr = inet_addr("192.0.2.77"); // simulate a stale adapter
    int size = sizeof(a);
    CHECK(!bind(s, (sockaddr*)&a, size));
    CHECK(!getsockname(s, (sockaddr*)&a, &size));
    bool bridge = role == 'h' || role == 'c';
    CHECK(bridge ? ntohs(a.sin_port) == port : a.sin_port != 0);
    CHECK(a.sin_addr.s_addr == (bridge ? inet_addr("127.0.0.1") : INADDR_ANY));
    char buf[32];
    auto send = [&](const char* ip, const char* msg) {
        a.sin_port = htons(role == 'd' ? 2766 : port);
        a.sin_addr.s_addr = inet_addr(ip);
        int len = (int)strlen(msg) + 1;
        return sendto(s, msg, len, 0, (sockaddr*)&a, sizeof(a)) == len;
    };
    auto receive = [&](const char* ip, const char* msg) {
        for (int flags = MSG_PEEK; ; flags = 0) {
            int count;
            for (int retry = 0; ; ++retry) {
                size = sizeof(a);
                count = recvfrom(s, buf, sizeof(buf), flags, (sockaddr*)&a, &size);
                if (count >= 0) break;
                if (WSAGetLastError() != WSAEWOULDBLOCK || retry > 5000) return false;
                Sleep(1);
            }
            if (count != strlen(msg)+1 || memcmp(buf, msg, count) ||
                size != sizeof(a) || a.sin_family != AF_INET ||
                a.sin_addr.s_addr != inet_addr(ip) || ntohs(a.sin_port) != port) return false;
            if (!flags) return true;
        }
    };
    if (role == 'h') {
        CHECK(receive("127.0.0.2", "discover"));
        CHECK(send("127.0.0.2", "found"));
        CHECK(receive("127.0.0.2", "ping"));
        CHECK(send("127.0.0.2", "pong"));
    } else if (role == 'c') {
        CHECK(send("255.255.255.255", "discover"));
        CHECK(receive("127.0.0.1", "found"));
        CHECK(send("127.0.0.1", "ping"));
        CHECK(receive("127.0.0.1", "pong"));
    } else {
        CHECK(send(role == 'd' ? "127.0.0.255" : "127.0.0.1", "raw"));
        CHECK(receive("127.0.0.1", "reply"));
    }
    CHECK(recvfrom(s, buf, sizeof(buf), MSG_PEEK, nullptr, nullptr) == SOCKET_ERROR);
    CHECK(WSAGetLastError() == WSAEWOULDBLOCK);
    CHECK(!closesocket(s));
    CHECK(!WSACleanup());
    return 12345;
}
"""

HEADER = struct.Struct("<4sBBH4sHH")
HOST = "127.0.0.1"
CLIENT = "127.0.0.2"


def frame(kind, ip, payload=b""):
    return HEADER.pack(b"TMP1", kind, 0, 2766, socket.inet_aton(ip), len(payload), 0) + payload


def local_socket():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((HOST, 0))
    sock.settimeout(6)
    return sock


@unittest.skipUnless(os.name == "nt", "requires Windows and MSVC x86")
class NetsockProxy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = build_netsock.compiler_environment()
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        cls.dll, cls.browser_dll = stage.stage(cls.root)
        compiler = shutil.which("cl", path=cls.env["PATH"])
        probes = "".join(
            f'extern "C" __declspec(dllexport) int __cdecl {name}(int v) {{ return v + {n}; }}\n'
            for n, name in build_netsock.exports().items() if n != 18
        )
        for name, code, flags in [
            ("mock.cpp", MOCK + probes, ["/LD", "/Fe:Netsock.original.dll"]),
            ("harness.cpp", HARNESS, []),
        ]:
            (cls.root / name).write_text(code, encoding="ascii")
            subprocess.run([compiler, "/nologo", "/MT", "/O2", *flags, name,
                            "/link", "/MACHINE:X86", "wsock32.lib"],
                           cwd=cls.root, env=cls.env, check=True, timeout=60)

    def test_exports(self):
        table = build_netsock.validate(self.dll, self.env)
        self.assertEqual(list(sorted(table)), list(range(1, 31)))
        self.assertEqual(table[18], "netsock_Init")

    def test_retail(self):
        from tools.studio.ocf_probe import locate

        try:
            original = locate() / "Netsock.dll"
            if not original.is_file():
                self.skipTest("Retail DLL unavailable")
        except FileNotFoundError:
            self.skipTest("No local game installation")
        self.assertEqual(build_netsock.validate(original, self.env),
                         build_netsock.validate(self.dll, self.env))
        with local_socket() as sock:
            ini = f"mode=host\nbridge_port={sock.getsockname()[1]}"
            with self.process("retail", ini, original=original):
                self.assertEqual(sock.recv(2048), frame(3, HOST))

    @contextmanager
    def process(self, role, ini, port=2766, original=None):
        with tempfile.TemporaryDirectory(dir=self.root) as tmp:
            cwd = Path(tmp)
            for name in ("Netsock.dll", "harness.exe"):
                shutil.copyfile(self.root / name, cwd / name)
            if original:
                shutil.copyfile(original, cwd / "Netsock.original.dll")
            else:
                folder = cwd / "tachyon-remastered.original"
                folder.mkdir()
                shutil.copyfile(self.root / "Netsock.original.dll", folder / "Netsock.dll")
            if isinstance(ini, dict):
                protocol.write_config(cwd, ini)
            elif ini:
                (cwd / "LabMultiplayer.ini").write_text("[multiplayer]\n" + ini, encoding="ascii")
            with subprocess.Popen([cwd / "harness.exe", role, str(port)], cwd=cwd) as proc:
                try:
                    yield
                    self.assertEqual(proc.wait(timeout=10), 0)
                finally:
                    if proc.poll() is None:
                        proc.kill()

    def test_bridge(self):
        with local_socket() as sock:
            config = f"\nbridge_port={sock.getsockname()[1]}"

            def register():
                packet, addr = sock.recvfrom(2048)
                self.assertEqual(packet, frame(3, HOST))
                self.assertEqual(addr[0], HOST)
                sock.sendto(frame(4, HOST), addr)
                sock.sendto(frame(1, HOST, b"truncated")[:-1], addr)
                return addr

            def relay(sender, recipient, kind, src, dst, payload):
                packet, addr = sock.recvfrom(2048)
                self.assertEqual(addr, sender)
                self.assertEqual(packet, frame(kind, dst, payload))
                sock.sendto(frame(kind, src, payload), recipient)

            with self.process("host", "mode=host" + config):
                host = register()
                with self.process("client", "mode=client" + config):
                    client = register()
                    self.assertNotEqual(client, host)
                    relay(client, host, 2, CLIENT, HOST, b"discover\0")
                    relay(host, client, 1, HOST, CLIENT, b"found\0")
                    relay(client, host, 1, CLIENT, HOST, b"ping\0")
                    relay(host, client, 1, HOST, CLIENT, b"pong\0")

    def test_novaworld_to_game(self):
        # Use real proxies and bridges. Only the game's two retail libraries
        # and the user clicking the HTML link are simulated.
        build_browser_harness(self.root, self.env, build_ibrowse.validate(self.browser_dll))
        controller = app.MultiplayerController(self.root)
        self.addCleanup(controller.close)
        server = controller._run(SignalingServer(port=0, relay_port=0).start())
        self.addCleanup(lambda: controller._run(server.close()))
        options = dict(bridge_port=0, stun_servers=(), bind_host=HOST)
        host = p2p.HostBridge(room_code="BORA-7492", public=True, game_port=0,
                              signaling_url=server.url, **options)
        controller._run(host.start())
        self.addCleanup(lambda: controller._run(host.close()))
        self.addCleanup(controller.stop)

        # Allocate separate loopback ports so two players can share one PC.
        browser = partial(app.novaworld_html.make_server, port=0)
        client = partial(p2p.ClientBridge, **options)
        with (patch.object(app.novaworld_html, "make_server", browser),
              patch.object(p2p, "ClientBridge", client)):
            controller.browser(server.url)
            url = f"http://{HOST}:{controller.web.server_port}/novaworld"
            config = protocol.read_config(self.root)
            protocol.write_config(self.root, config, browser_url=url)
            redirected = subprocess.check_output(
                [self.root / "probe.exe", "http://www.novaworld.com/", url],
                cwd=self.root, timeout=10, text=True,
            ).strip()
            with urlopen(redirected, timeout=5) as page:
                html = page.read().decode("ascii")
            link = f"/join?code={host.room_code}"
            self.assertIn(f'href="{link}"', html)
            with urlopen(urljoin(redirected, link), timeout=5) as page:
                self.assertIn(b"Connected to BORA-7492!", page.read())
        config = protocol.read_config(self.root)
        self.assertEqual(config["room_code"], host.room_code)
        config["bridge_port"] = controller.bridge.bridge_port
        controller._run(eventually(lambda: controller.badge() == "P2P Direct"
                                   and host.snapshot()["transport"] == "direct"))
        hosting = dict(mode="host", bridge_port=host.bridge_port, game_port=host.game_port)
        with self.process("host", hosting, host.game_port):
            controller._run(eventually(lambda: host.proxy is not None))
            with self.process("client", config):
                pass  # Harness checks discovery, session reply, ping and pong.
        self.assertEqual(server.forwarded, 0)
        controller.stop()
        self.assertEqual(protocol.read_config(self.root)["mode"], "off")

    def test_raw_udp(self):
        for mode in ("absent", "off", "direct"):
            with self.subTest(mode=mode), local_socket() as sock:
                port = sock.getsockname()[1]
                config = f"mode={mode}\ndirect_host={HOST}\ndirect_port={port}"
                with self.process(mode, None if mode == "absent" else config, port):
                    data, addr = sock.recvfrom(2048)
                    self.assertEqual(data, b"raw\0")
                    sock.sendto(b"reply\0", addr)
