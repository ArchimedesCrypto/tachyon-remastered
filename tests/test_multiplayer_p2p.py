"""Offline protocol and UDP integration tests. No public STUN servers or SSDP."""

import asyncio
import socket
import struct
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

from tools.multiplayer import protocol as wire, stun, upnp
from tools.multiplayer.p2p import HostBridge, ClientBridge, _http
from tools.multiplayer.signaling_server import SignalingServer


class Protocol(unittest.TestCase):
    def test_tmp1(self):
        data = wire.encode_frame(wire.DATA, 2766, "127.0.0.2", b"abc")
        self.assertEqual(
            data, bytes.fromhex("544d5031 01 00 ce0a 7f000002 0300 0000") + b"abc"
        )
        self.assertEqual(wire.decode_frame(data), (1, 2766, "127.0.0.2", b"abc"))
        for bad in [
            b"",
            data[:-1],
            data + b"x",
            *(data[:i] + b"\xff" + data[i + 1 :] for i in (0, 4, 5, 12, 14)),
        ]:
            with self.assertRaises(ValueError):
                wire.decode_frame(bad)
        with self.assertRaises(ValueError):
            wire.encode_frame(1, payload=bytes(wire.MAX_PAYLOAD + 1))
        self.assertEqual(wire.RELAY.size, 12)

    def test_config(self):
        with tempfile.TemporaryDirectory() as folder:
            config = dict(
                wire.DEFAULTS,
                mode="client",
                room_code="SOL-1234",
                player_name="Pilot %",
            )
            path = wire.write_config(folder, config)
            self.assertEqual(wire.read_config(path), config)
            self.assertIn("bridge_port=27660", path.read_text())
            with self.assertRaises(ValueError):
                wire.write_config(folder, player_name="foo\nmode=direct")
            wire.clear_config(folder)
            self.assertFalse(path.exists())
            self.assertEqual(wire.read_config(folder)["mode"], "off")

    def test_room_codes(self):
        self.assertEqual(wire.normalize_room_code(" bora 4821 "), "BORA-4821")
        for _ in range(50):
            self.assertTrue(wire.validate_room_code(wire.generate_room_code()))
        for invalid in (
            "",
            "AB-32",
            "!a-1234",
            "SOL/1234",
            "SOL-12345",
            "SOL-０１２３",
        ):
            self.assertFalse(wire.validate_room_code(invalid))

    def test_peer_table(self):
        table = wire.VirtualPeerTable()
        ips = [table.assign(p) for p in range(32)]
        self.assertEqual(ips, [f"127.0.0.{n}" for n in range(2, 34)])
        self.assertEqual(table.assign(17), ips[17])
        with self.assertRaises(ValueError):
            table.assign(32)
        table.release(17)
        self.assertEqual(table.assign(99), ips[17])
        self.assertEqual(table.lookup(ips[17]), 99)

    def test_stun_attributes(self):
        _, xid = stun.binding_request()
        attr = struct.pack(
            "!HH4sHHBBH4s", 0x8022, 1, b"x\0\0\0", 1, 8, 0, 1, 8765, b"\x7f\0\0\1"
        )
        response = stun.HEADER.pack(257, len(attr), stun.COOKIE, xid) + attr
        self.assertEqual(stun.parse_response(response, xid), ("127.0.0.1", 8765))
        for bad in (
            response[:-1],
            response[:8] + bytes(12) + attr,
            response[:22] + b"\xff\xff" + response[24:],
        ):
            with self.assertRaises(ValueError):
                stun.parse_response(bad, xid)

    def test_igd(self):
        location = "http://192.168.0.1:5000/root.xml"
        reply = f"HTTP/1.1 200 OK\r\nLoCation: {location}\r\n\r\n"
        self.assertEqual(upnp.parse_ssdp(reply.encode()), location)
        service = "urn:schemas-upnp-org:service:WANIPConnection:2"
        desc = f'<root xmlns="urn:test"><service><serviceType>{service}</serviceType><controlURL>/wan</controlURL></service></root>'
        kind, url = upnp.parse_description(desc.encode(), location)
        self.assertEqual((kind, url), (service, "http://192.168.0.1:5000/wan"))
        gateway = upnp.Gateway(kind, url, "192.168.0.2")
        with patch.object(
            upnp,
            "_fetch",
            return_value=b"<root><NewExternalIPAddress>192.0.2.1</NewExternalIPAddress></root>",
        ) as fetch:
            gateway.add_port_mapping(2766)
            root = ET.fromstring(fetch.call_args.args[0].data)
            self.assertEqual(root.findtext(".//NewProtocol"), "UDP")
            self.assertEqual(root.findtext(".//NewInternalClient"), gateway.client)
            self.assertEqual(gateway.external_ip(), "192.0.2.1")
            gateway.delete_port_mapping(2766)
            self.assertIn(b"DeletePortMapping", fetch.call_args.args[0].data)
        with self.assertRaises(ValueError):
            upnp._check_url("http://127.0.0.1/", "192.168.0.1")


class Inbox(asyncio.DatagramProtocol):
    def __init__(self):
        self.queue = asyncio.Queue()

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        self.queue.put_nowait((data, addr))

    def send(self, payload=b"", ip=wire.HOST_IP, kind=wire.DATA):
        self.transport.sendto(wire.encode_frame(kind, 2766, ip, payload), self.bridge)

    async def receive(self):
        packet, addr = await asyncio.wait_for(self.queue.get(), 3)
        if addr != self.bridge:
            raise AssertionError("unexpected sender")
        return wire.decode_frame(packet)


class BlockedClient(ClientBridge):
    blocked = True

    def _remote(self, packet, addr):
        if not self.blocked or addr == self.relay:
            super()._remote(packet, addr)

    def _send(self, peer, kind, payload, addr):
        if not self.blocked or addr == self.relay:
            super()._send(peer, kind, payload, addr)


class MissingAckClient(ClientBridge):
    def _send(self, peer, kind, payload, addr):
        if kind != wire.PUNCH_ACK or addr == self.relay:
            super()._send(peer, kind, payload, addr)


async def eventually(predicate, timeout=5):
    async with asyncio.timeout(timeout):
        while not predicate():
            await asyncio.sleep(0.02)


class Network(unittest.IsolatedAsyncioTestCase):
    async def udp(self):
        transport, inbox = await asyncio.get_running_loop().create_datagram_endpoint(
            Inbox, local_addr=(wire.HOST_IP, 0)
        )
        self.addCleanup(transport.close)
        return inbox

    async def test_stun_socket(self):
        inbox = await self.udp()
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.bind((wire.HOST_IP, 0))
            server = inbox.transport.get_extra_info("sockname")
            task = asyncio.create_task(asyncio.to_thread(stun.discover, sock, [server]))
            req, addr = await asyncio.wait_for(inbox.queue.get(), 2)
            self.assertEqual(req[:8], bytes.fromhex("000100002112a442"))
            self.assertEqual(addr, sock.getsockname())
            attr = struct.pack(
                "!HHBBHI", 32, 8, 0, 1, addr[1] ^ 0x2112, 0x7F000001 ^ 0x2112A442
            )
            inbox.transport.sendto(bytes.fromhex("0101000c") + req[4:] + attr, addr)
            self.assertEqual(await task, addr)
            self.assertIsNone(sock.gettimeout())

    async def server(self):
        server = await SignalingServer(port=0, relay_port=0).start()
        self.addAsyncCleanup(server.close)
        return server

    async def test_api(self):
        server = await self.server()

        async def call(path, method="GET", data=None):
            return await asyncio.to_thread(_http, server.url + path, method, data)

        root = "/api/rooms"
        room = root + "/SOL-1234"
        meta = dict(
            room_code="SOL-1234", host_endpoints=[["127.0.0.1", 1234]], public=False
        )
        token = (await call(root, "POST", meta))["host_token"]
        self.assertEqual((await call(root))["rooms"], [])
        self.assertNotIn("host_token", await call(room))
        for path, method, data in (
            (room, "DELETE", None),
            (root, "POST", meta),
            (room + "/peers", "GET", None),
        ):
            with self.assertRaises(HTTPError):
                await call(path, method, data)
        await call(root, "POST", dict(meta, public=True, host_token=token))
        listed = (await call(root))["rooms"][0]
        self.assertNotIn("host_endpoints", listed)
        self.assertNotIn("host_token", listed)
        self.assertEqual(listed["room_code"], "SOL-1234")
        self.assertEqual(await call("/health"), dict(ok=True, rooms=1))
        server.ttl = 0
        self.assertEqual(await call("/health"), dict(ok=True, rooms=0))

    async def bridge(self, cls, server=None, **kwargs):
        options = dict(
            bridge_port=0,
            stun_servers=(),
            bind_host=wire.HOST_IP,
            poll_interval=0.06,
            punch_timeout=kwargs.pop("punch_timeout", 0.5),
        )
        if server:
            options.update(room_code="BORA-4821", signaling_url=server.url)
        else:
            options.update(mode="direct")
        bridge = await cls(**options, **kwargs).start()
        self.addAsyncCleanup(bridge.close)
        game = await self.udp()
        game.bridge = wire.HOST_IP, bridge.bridge_port
        game.send(kind=wire.CONTROL_REGISTER)
        self.assertEqual((await game.receive()).kind, wire.CONTROL_ACK)
        return bridge, game

    async def test_four_direct_clients(self):
        server = await self.server()
        host, game = await self.bridge(
            HostBridge, server, game_port=0, punch_timeout=2.5
        )
        players = await asyncio.gather(
            *(
                self.bridge(
                    ClientBridge, server, player_name=f"P{i}", punch_timeout=2.5
                )
                for i in range(4)
            )
        )
        await eventually(
            lambda: all(c.snapshot()["transport"] == "direct" for c, _ in players)
            and len(host.peers) == 4
            and all(p.transport == "direct" for p in host.peers.values())
        )
        ips = set()
        for i, (client, proxy) in enumerate(players):
            self.assertIsNotNone(client.snapshot()["rtt_ms"])
            proxy.send(bytes([i]), kind=wire.BROADCAST_DISCOVERY)
            frame = await game.receive()
            self.assertEqual(
                (frame.kind, frame.payload), (wire.BROADCAST_DISCOVERY, bytes([i]))
            )
            ips.add(frame.peer_ip)
            game.send(b"session", frame.peer_ip)
            self.assertEqual(
                await proxy.receive(), (wire.DATA, 2766, wire.HOST_IP, b"session")
            )
            proxy.send(b"\0action")
            self.assertEqual((await game.receive()).payload, b"\0action")
            game.send(b"reply", frame.peer_ip)
            self.assertEqual((await proxy.receive()).payload, b"reply")
        self.assertEqual(ips, {f"127.0.0.{i}" for i in range(2, 6)})
        self.assertEqual(server.forwarded, 0)
        await players[0][0].close()
        await eventually(lambda: len(host.peers) == 3)
        await host.close()
        self.assertFalse(server.rooms)

    async def test_relay_and_upgrade(self):
        server = await self.server()
        host, game = await self.bridge(HostBridge, server, game_port=0)
        client, proxy = await self.bridge(BlockedClient, server)
        proxy.send(b"early discovery", kind=wire.BROADCAST_DISCOVERY)
        frame = await game.receive()
        self.assertEqual(frame.payload, b"early discovery")
        await eventually(
            lambda: host.snapshot()["transport"]
            == client.snapshot()["transport"]
            == "relayed"
        )
        for i in range(20):
            proxy.send(bytes([i]))
            self.assertEqual((await game.receive()).payload, bytes([i]))
            game.send(bytes([i, 0]), frame.peer_ip)
            self.assertEqual((await proxy.receive()).payload, bytes([i, 0]))
        self.assertGreaterEqual(server.forwarded, 41)
        client.blocked = False
        await eventually(
            lambda: host.snapshot()["transport"]
            == client.snapshot()["transport"]
            == "direct"
        )
        # Both probes go out in the same tick. A direct ACK can win the
        # race while a relay probe or its ACK is still in flight.
        await eventually(lambda: not any(
            relayed for bridge in (host, client) for peer in bridge.peers.values()
            for _, relayed in peer.probes.values()
        ))
        count = server.forwarded
        for i in range(5):
            proxy.send(bytes([i]))
            self.assertEqual((await game.receive()).payload, bytes([i]))
            game.send(bytes([i, 0]), frame.peer_ip)
            self.assertEqual((await proxy.receive()).payload, bytes([i, 0]))
        self.assertEqual(server.forwarded, count)

    async def test_one_sided_ack_and_mixed_routes(self):
        server = await self.server()
        host, game = await self.bridge(HostBridge, server, game_port=0)
        client, proxy = await self.bridge(MissingAckClient, server)
        other, direct = await self.bridge(ClientBridge, server)
        await eventually(
            lambda: client.snapshot()["transport"] == "relayed"
            and other.snapshot()["transport"] == "direct"
            and {p.transport for p in host.peers.values()} == {"direct", "relayed"}
        )
        game.send(b"all", kind=wire.BROADCAST_DISCOVERY)
        self.assertEqual((await proxy.receive()).payload, b"all")
        self.assertEqual((await direct.receive()).payload, b"all")

    async def test_bad_udp_authentication(self):
        server = await self.server()
        host, game = await self.bridge(HostBridge, server, game_port=0)
        client, proxy = await self.bridge(ClientBridge, server)
        await eventually(lambda: host.snapshot()["connected"])
        packet = wire.RELAY.pack(b"TPR1", host.room_id, client.peer_id, 0, wire.GAME)
        client.wan.sendto(
            packet + bytes(16) + b"\x01forged", (wire.HOST_IP, host.wan_port)
        )
        register = wire.RELAY.pack(b"TPR1", host.room_id, 0, 0, wire.REGISTER)
        client.wan.sendto(register + bytes(16), client.relay)
        proxy.send(b"legitimate")
        self.assertEqual((await game.receive()).payload, b"legitimate")
        self.assertNotIn(0, server.rooms[host.room_id].routes)

    async def test_optional_mapping(self):
        with patch.object(upnp, "discover") as discover:
            router = discover.return_value
            router.external_ip.return_value = "192.0.2.10"
            host, _ = await self.bridge(HostBridge, game_port=0, upnp=True)
            self.assertEqual(host.external_endpoint, ("192.0.2.10", host.game_port))
            router.add_port_mapping.assert_called_once_with(host.game_port)
            await host.close()
            router.delete_port_mapping.assert_called_once_with(host.game_port)
            router.add_port_mapping.side_effect = TimeoutError()
            host, _ = await self.bridge(HostBridge, game_port=0, upnp=True)
            self.assertIsNone(host.gateway)

    async def test_zero_server(self):
        host, game = await self.bridge(HostBridge, game_port=0)
        client, proxy = await self.bridge(
            ClientBridge, direct_host=wire.HOST_IP, direct_port=host.game_port
        )
        proxy.send(b"discover", kind=wire.BROADCAST_DISCOVERY)
        frame = await game.receive()
        self.assertEqual((frame.peer_ip, frame.payload), ("127.0.0.2", b"discover"))
        game.send(b"found", frame.peer_ip)
        self.assertEqual((await proxy.receive()).payload, b"found")
        self.assertEqual(client.snapshot()["transport"], "direct")
        self.assertEqual(host.snapshot()["transport"], "direct")
