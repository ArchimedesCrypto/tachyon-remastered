"""Offline companion tests. Never touch a real installation, network or policy."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
from threading import Lock
import unittest
from unittest.mock import AsyncMock, Mock, patch

from tools.multiplayer import __main__ as cli, app, firewall


class Arguments(unittest.TestCase):
    def parse(self, *args):
        return cli.parser().parse_args(args)

    def test_gui_and_help(self):
        with patch.object(app, "run_gui") as gui, redirect_stdout(StringIO()) as out:
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(cli.main(["--headless"]), 0)
            gui.assert_called_once_with()
            self.assertIn("join", out.getvalue())

    def test_host(self):
        args = self.parse("host", "--name", "Flight", "--mode", "arena", "--max-players", "32",
                          "--signaling", "http://lan", "--direct", "--upnp", "--game-dir", ".")
        self.assertEqual((args.name, args.mode, args.max_players), ("Flight", "arena", 32))
        self.assertTrue(args.direct and args.upnp)
        self.assertEqual(args.signaling, "http://lan")
        self.assertEqual(args.game_dir, Path("."))
        self.assertEqual(self.parse("host").max_players, 16)

    def test_join_direct_status(self):
        args = self.parse("join", "SOL-1234", "--signaling", "http://lan")
        self.assertEqual((args.room_code, args.signaling), ("SOL-1234", "http://lan"))
        self.assertEqual(self.parse("direct", "lan:2766").endpoint, "lan:2766")
        self.assertEqual(self.parse("status", "--game-dir", "game").game_dir, Path("game"))

    def test_server(self):
        args = self.parse("server")
        self.assertEqual((args.host, args.port, args.relay_port), ("0.0.0.0", 8766, 8767))
        with patch.object(app, "run_server") as serve:
            cli.main(["server", "--host", "localhost", "--port", "9000", "--relay-port", "9001"])
            serve.assert_called_once_with("localhost", 9000, 9001)


class Session(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.ini = self.folder / app.INI
        self.network = self.enterContext(patch.object(app, "p2p"))
        for factory in (self.network.HostBridge, self.network.ClientBridge):
            factory.return_value = Mock(start=AsyncMock(), close=AsyncMock())
            factory.return_value.snapshot.return_value = dict(error="", peers=[])
        self.controller = app.MultiplayerController(self.folder)
        self.addCleanup(self.controller.close)

    def config(self):
        return app.read_config(self.folder)

    def test_host_and_cleanup(self):
        self.assertEqual(self.controller.mode, "off")
        self.controller.host("Wing", "arena", 4, "https://example.org", player_name="Ada")
        config = self.config()
        self.assertEqual(config["mode"], "host")
        self.assertRegex(config["room_code"], r"^[A-Z]+-\d{4}$")
        self.assertEqual(config["player_name"], "Ada")
        self.assertEqual(config["signaling_url"], "https://example.org")
        self.assertEqual(config["bridge_port"], 27660)
        self.assertEqual(config["game_port"], 2766)
        self.assertIn("Hosting", self.controller.status())
        with self.assertRaises(RuntimeError):
            self.controller.direct("lan:2766")
        self.controller.stop()
        self.assertIn("mode=off", self.ini.read_text())
        self.assertEqual(self.config()["room_code"], "")
        self.assertEqual(self.controller.badge(), "Offline")

    def test_join_normalizes_code(self):
        self.controller.join(" bora 7492 ")
        self.assertEqual(self.config()["mode"], "client")
        self.assertEqual(self.config()["room_code"], "BORA-7492")
        self.assertEqual(self.network.ClientBridge.call_args.kwargs["room_code"], "BORA-7492")
        self.controller.close()
        self.assertEqual(self.config()["mode"], "off")

    def test_direct(self):
        self.controller.direct("192.168.1.20:7777")
        self.assertEqual(self.controller.badge(), "Direct IP")
        config = self.config()
        self.assertEqual((config["mode"], config["direct_host"], config["direct_port"]),
                         ("direct", "192.168.1.20", 7777))
        self.controller.stop()
        self.assertEqual(self.config()["direct_host"], "")
        self.assertEqual(self.config()["mode"], "off")

    def test_upnp_only_when_requested(self):
        bridge = Mock(start=AsyncMock(), close=AsyncMock())
        with patch.object(app, "p2p", Mock()) as network:
            network.HostBridge.return_value = bridge
            self.controller.host(direct=True, upnp=True)
            self.assertEqual(self.config()["mode"], "host")
            self.assertFalse(self.config()["direct_host"])
            self.assertTrue(network.HostBridge.call_args.kwargs["upnp"])
            self.assertEqual(network.HostBridge.call_args.kwargs["mode"], "direct")
            self.controller.stop()
            bridge.close.assert_awaited_once()

    def test_live_transport(self):
        peer = dict(name="Host", virtual_ip="127.0.0.1", transport="connecting", rtt_ms=None)
        state = dict(peers=[peer], connected=False, error="", **peer)
        bridge = Mock(start=AsyncMock(), close=AsyncMock(), snapshot=lambda: state)
        with patch.object(app, "p2p", Mock(ClientBridge=Mock(return_value=bridge))):
            self.controller.join("BORA-7492")
            self.assertIn("Punching", self.controller.status())
            for transport, badge in (("direct", "P2P Direct"), ("relayed", "Relayed")):
                peer.update(transport=transport, rtt_ms=24.1)
                state.update(connected=True, **peer)
                self.assertEqual(self.controller.badge(), badge)
                self.assertIn("24 ms", self.controller.status())
                self.assertEqual(self.controller.peers()[0][-1], 24)
            self.controller.stop()
            bridge.close.assert_awaited_once()

    def test_failed_start_does_not_write_config(self):
        bridge = Mock(start=AsyncMock(side_effect=OSError("offline")))
        with patch.object(app, "p2p", Mock(ClientBridge=Mock(return_value=bridge))):
            with self.assertRaises(OSError):
                self.controller.join("SOL-1234")
        self.assertFalse(self.ini.exists())
        self.assertEqual(self.controller.mode, "off")

    def test_browser_prepares_proxy_and_accepts_one_join(self):
        web = Mock(join_lock=Lock())
        bridge = Mock(start=AsyncMock(), close=AsyncMock())
        with (patch.object(app, "novaworld_html", Mock()) as browser,
              patch.object(app, "p2p", Mock(ClientBridge=Mock(return_value=bridge)))):
            browser.make_server.return_value = web
            self.controller.browser("http://lan:8766")
            self.assertEqual(self.config()["mode"], "client")
            join = browser.make_server.call_args.kwargs["on_join"]
            self.assertTrue(join("SOL-1234"))
            self.assertFalse(join("SOL-9999"))
            self.assertEqual(self.controller.room_code, "SOL-1234")
            self.controller.close()
            self.assertFalse(join("SOL-1234"))
            web.shutdown.assert_called_once()
            web.server_close.assert_called_once()
            bridge.close.assert_awaited_once()
            self.assertEqual(self.config()["mode"], "off")

    def test_local_server_outlives_session(self):
        server = Mock(close=AsyncMock())
        server.start = AsyncMock(return_value=server)
        with patch.object(app.signaling_server, "SignalingServer", return_value=server):
            self.controller.toggle_server()
            self.controller.direct("lan:2766")
            self.controller.stop()
            server.close.assert_not_awaited()
            self.controller.close()
            server.close.assert_awaited_once()

    def test_bridge_released_if_ini_write_fails(self):
        bridge = Mock(start=AsyncMock(), close=AsyncMock())
        with (patch.object(app, "p2p", Mock(HostBridge=Mock(return_value=bridge))),
              patch.object(app, "write_config", side_effect=[OSError("read-only"), None])):
            with self.assertRaises(OSError):
                self.controller.host()
            bridge.close.assert_awaited_once()
            self.assertEqual(self.controller.mode, "off")

    def test_invalid_input_leaves_disk_alone(self):
        for value in ("localhost", ":22", "example.org:0", "host:65536", "a\nb:10"):
            with self.assertRaises(ValueError):
                self.controller.direct(value)
        for size in (1, 33):
            with self.assertRaises(ValueError):
                self.controller.host(max_players=size)
        with self.assertRaises(ValueError):
            self.controller.join("not a code")
        with self.assertRaises(ValueError):
            self.controller.join("SOL-1234", "file:///tmp")
        with self.assertRaises(ValueError):
            self.controller.host(player_name="Pilot\nmode=off")
        self.assertFalse(self.ini.exists())

    def test_cli_interrupt(self):
        with patch.object(cli.time, "sleep", side_effect=KeyboardInterrupt), redirect_stdout(StringIO()):
            self.assertEqual(cli.main(["direct", "lan:2766", "--game-dir", str(self.folder)]), 0)
        self.assertEqual(self.config()["mode"], "off")

    def test_diagnostics_and_case(self):
        with patch.dict("os.environ", TACHYON_DIR=str(self.folder)):
            self.assertEqual(app.game_directory(), self.folder.resolve())
        for name in ("Space.exe", "glide2x.dll", "NETSOCK.dll", "IBrowse.dll"):
            (self.folder / name).touch()
        self.assertFalse(app.check_game(self.folder)["Netsock.dll proxy"])
        (self.folder / "NETSOCK.dll").write_bytes(app.INI.encode("utf-16le"))
        (self.folder / "IBrowse.dll").write_bytes(app.INI.encode())
        (self.folder / "TACHYON.cfg").write_text("[Video]\nhw_type = 1\nPORT=2766 ; UDP\n")
        self.assertTrue(all(app.check_game(self.folder).values()))
        with (patch.object(firewall, "check", return_value="checked"),
              patch.object(app.dplay_check, "check", return_value=["DirectPlay missing"]),
              redirect_stdout(StringIO()) as out):
            self.assertEqual(cli.main(["status", "--game-dir", str(self.folder)]), 0)
        self.assertIn("checked", out.getvalue())
        self.assertIn("DirectPlay missing", out.getvalue())
        self.assertFalse(self.ini.exists())

    def test_launch(self):
        (self.folder / "space.exe").touch()
        self.controller.direct("lan:2766")
        with patch.object(app.subprocess, "Popen") as run, patch.object(app.sys, "platform", "linux"):
            self.controller.launch()
            run.assert_called_once_with(["steam", "-applaunch", "32760"], cwd=self.folder.resolve())


class Firewall(unittest.TestCase):
    def test_parse(self):
        rule = ("Rule Name: Any name\nEnabled: Yes\nDirection: In\nProtocol: UDP\n"
                "LocalPort: 2766\nProgram: game\\space.exe\nAction: Allow\n")
        parse = lambda text: firewall.parse_rules(text, "Game/space.exe")
        self.assertEqual(parse(rule + rule.replace(": In", ": Out")), {"in", "out"})
        for key, replacement in (("Yes", "No"), ("UDP", "TCP"), ("2766", "12766"),
                                 ("Allow", "Block"), ("game", "wrong")):
            self.assertFalse(parse(rule.replace(key, replacement)))
        self.assertIsNone(parse("localized output"))

    @patch.object(firewall.sys, "platform", "win32")
    def test_powershell(self):
        add, remove = firewall.commands(Path("Pilot's $game"))
        self.assertEqual(add.count(firewall.TITLE), 2)
        self.assertIn("Pilot''s $game", add)
        self.assertEqual(add.count("-Protocol UDP -LocalPort 2766"), 2)
        self.assertIn("-Direction Outbound", add)
        self.assertIn("-Direction Inbound", add)
        self.assertEqual(remove.count("Remove-NetFirewallRule -Name"), 2)
        self.assertNotIn("*", remove)
        with patch.object(firewall.subprocess, "run") as run:
            run.return_value = Mock(stdout="No rules match", returncode=0)
            self.assertIn("missing", firewall.check(Path(".")))
            self.assertIn("show", run.call_args.args[0])

    @patch.object(firewall.sys, "platform", "linux")
    def test_noop(self):
        with patch.object(firewall.subprocess, "run") as run:
            self.assertIn("does not apply", firewall.check("."))
            self.assertEqual(firewall.commands("."), (firewall.OTHER_OS, ""))
            run.assert_not_called()
