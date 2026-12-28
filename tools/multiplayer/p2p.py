"""Async Netsock bridges. Await start() before launch and close() on exit.

Signaled rooms authenticate traffic but do not encrypt game data. Use HTTPS
for Internet signaling. Direct IP uses retail-compatible raw UDP on the wire.
"""

import asyncio
from collections import deque
from contextlib import suppress
from dataclasses import dataclass, field
from http.client import HTTPException
import json
import secrets
import socket
import time
from urllib import request, parse

from . import stun, upnp as igd
from .protocol import (
    DATA,
    BROADCAST_DISCOVERY,
    CONTROL_REGISTER,
    CONTROL_ACK,
    RELAY,
    REGISTER,
    PUNCH,
    PUNCH_ACK,
    GAME,
    LEAVE,
    HOST_IP,
    DEFAULTS,
    MAX_PEERS,
    MAX_PAYLOAD,
    VirtualPeerTable,
    encode_frame,
    decode_frame,
    authenticate,
    verified,
    room_hash,
    generate_room_code,
    normalize_room_code,
)
from .signaling_server import endpoints


def _http(url, method, data):
    req = request.Request(
        url,
        None if data is None else json.dumps(data).encode(),
        {"Content-Type": "application/json"},
        method=method,
    )
    with request.build_opener(request.ProxyHandler({})).open(
        req, timeout=4
    ) as response:
        return json.loads(response.read(65536))


def _local_ip(remote):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((remote, 8766))
        return sock.getsockname()[0]


class _Receiver(asyncio.DatagramProtocol):
    def __init__(self, callback):
        self.datagram_received = callback


@dataclass
class Peer:
    id: int
    name: str
    ip: str
    candidates: list
    key: str = field(default="", repr=False)
    address: tuple | None = None
    transport: str = "connecting"
    rtt_ms: float | None = None
    created: float = field(default_factory=time.monotonic)
    seen: float = field(default_factory=time.monotonic)
    last_ack: float = 0
    direct_ack: float | None = None
    next_probe: float = 0
    probes: dict = field(default_factory=dict)
    pending: deque = field(default_factory=lambda: deque(maxlen=64))


class _Bridge:
    hosting = False

    def __init__(
        self,
        config=None,
        *,
        mode=None,
        signaling_url=None,
        room_code=None,
        bridge_port=None,
        game_port=None,
        direct_host=None,
        direct_port=None,
        player_name=None,
        name=None,
        game_type="Arena Match",
        max_players=16,
        public=True,
        has_password=False,
        upnp=False,
        stun_servers=stun.DEFAULT_SERVERS,
        punch_timeout=2.5,
        poll_interval=0.5,
        bind_host="0.0.0.0",
        host_virtual_ip=None,
        browser_url=None,
    ):
        cfg = {**DEFAULTS, **(config or {})}
        self.mode = mode or cfg["mode"]
        self.direct = self.mode == "direct"
        self.signaling_url = (signaling_url or cfg["signaling_url"]).rstrip("/")
        self.room_code = room_code or cfg["room_code"]
        if not self.direct:
            self.room_code = normalize_room_code(
                self.room_code or (generate_room_code() if self.hosting else "")
            )
        self.room_id = room_hash(self.room_code)
        self.bridge_port = cfg["bridge_port"] if bridge_port is None else bridge_port
        self.game_port = cfg["game_port"] if game_port is None else game_port
        self.direct_host = direct_host or cfg["direct_host"]
        self.direct_port = direct_port or cfg["direct_port"]
        self.host_ip = host_virtual_ip or cfg["host_virtual_ip"]
        self.player_name = player_name or cfg["player_name"]
        self.metadata = dict(
            name=name or self.player_name,
            game_type=game_type,
            max_players=max_players,
            public=public,
            has_password=has_password,
        )
        self.bind_host = bind_host
        self.stun_servers, self.use_upnp = stun_servers, upnp
        self.punch_timeout, self.poll_interval = punch_timeout, poll_interval
        self.table = VirtualPeerTable()
        self.peers = {}
        self.dropped = set()
        self.tasks = []
        self.gateway = self.relay = self.local = self.wan = self.proxy = None
        self.external_endpoint = None
        self.host_token = ""
        self.peer_id = 0
        self.error = ""

    def snapshot(self):
        rows = [
            dict(
                peer_id=p.id,
                player_name=p.name,
                name=p.name,
                virtual_ip=p.ip,
                transport=p.transport,
                rtt_ms=p.rtt_ms,
            )
            for p in self.peers.copy().values()
        ]
        connected = [p for p in rows if p["transport"] != "connecting"]
        return dict(
            room_code=self.room_code,
            peers=rows,
            connected=bool(connected),
            transport=rows[0]["transport"] if rows else "connecting",
            rtt_ms=rows[0]["rtt_ms"] if rows else None,
            bridge_port=self.bridge_port,
            game_port=self.game_port,
            external_endpoint=self.external_endpoint,
            error=self.error,
        )

    status = snapshot

    async def _api(self, path="", method="GET", data=None):
        return await asyncio.to_thread(
            _http, self.signaling_url + "/api/rooms" + path, method, data
        )

    async def start(self):
        loop = asyncio.get_running_loop()
        try:
            self.local, _ = await loop.create_datagram_endpoint(
                lambda: _Receiver(self._local), local_addr=(HOST_IP, self.bridge_port)
            )
            self.bridge_port = self.local.get_extra_info("sockname")[1]
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                sock.bind((self.bind_host, self.game_port if self.hosting else 0))
                self.wan_port = sock.getsockname()[1]
                if self.hosting and not self.game_port:
                    self.game_port = self.wan_port
                if not self.direct and self.stun_servers:
                    self.external_endpoint = await asyncio.to_thread(
                        stun.discover, sock, self.stun_servers
                    )
                sock.setblocking(False)
                self.wan, _ = await loop.create_datagram_endpoint(
                    lambda: _Receiver(self._remote), sock=sock
                )
            except BaseException:
                sock.close()
                raise

            if self.use_upnp and self.hosting:
                gateway = await asyncio.to_thread(igd.discover)
                if gateway:
                    with suppress(*igd.ERRORS):
                        await asyncio.to_thread(gateway.add_port_mapping, self.wan_port)
                        self.gateway = gateway
                        self.tasks.append(asyncio.create_task(self._renew()))
                        self.external_endpoint = (
                            await asyncio.to_thread(gateway.external_ip),
                            self.wan_port,
                        )
            if self.direct:
                if not self.hosting:
                    if not self.direct_host:
                        raise ValueError("direct_host required")
                    host = await asyncio.to_thread(
                        socket.gethostbyname, self.direct_host
                    )
                    self.peers[0] = Peer(
                        0,
                        "Host",
                        self.host_ip,
                        [],
                        address=(host, self.direct_port),
                        transport="direct",
                    )
            else:
                await self._signal()
                if self.hosting:
                    self.tasks.append(asyncio.create_task(self._poll()))
            self.tasks.append(asyncio.create_task(self._maintain()))
            return self
        except BaseException:
            await self.close()
            raise

    async def _renew(self):
        while True:
            await asyncio.sleep(igd.LEASE / 2)
            with suppress(*igd.ERRORS):
                await asyncio.to_thread(self.gateway.add_port_mapping, self.wan_port)

    async def _signal(self):
        host = parse.urlsplit(self.signaling_url).hostname
        server = await asyncio.to_thread(socket.gethostbyname, host)
        local = _local_ip(server) if self.bind_host == "0.0.0.0" else self.bind_host
        candidates = [(local, self.wan_port)]
        if self.external_endpoint and self.external_endpoint not in candidates:
            candidates.append(self.external_endpoint)
        if self.hosting:
            result = await self._api(
                "",
                "POST",
                dict(
                    self.metadata, room_code=self.room_code, host_endpoints=candidates
                ),
            )
            self.host_token = result["host_token"]
        else:
            result = await self._api(
                f"/{self.room_code}/join",
                "POST",
                dict(endpoints=candidates, player_name=self.player_name),
            )
            self.peer_id = result["peer_id"]
            self.peers[0] = Peer(
                0,
                "Host",
                self.host_ip,
                endpoints(result["host_endpoints"]),
                result["key"],
            )
        self.relay = server, int(result["relay_port"])

    async def _poll(self):
        while True:
            drops = self.dropped.copy()
            count = 1 + sum(p.transport != "connecting" for p in self.peers.values())
            query = parse.urlencode(
                dict(token=self.host_token, player_count=count, drop=list(drops)),
                doseq=True,
            )
            try:
                result = await self._api(f"/{self.room_code}/peers?{query}")
                self.dropped.difference_update(drops)
                for item in result["peers"]:
                    pid = item["peer_id"]
                    if pid not in self.peers and pid not in self.dropped:
                        candidates = endpoints(item["endpoints"])
                        self.peers[pid] = Peer(
                            pid,
                            item["player_name"],
                            self.table.assign(pid),
                            candidates,
                            item["key"],
                        )
                self.error = ""
            except (OSError, HTTPException, ValueError, KeyError, TypeError) as exc:
                self.error = str(exc)
            await asyncio.sleep(self.poll_interval)

    def _drop(self, peer):
        del self.peers[peer.id]
        self.table.release(peer.id)
        if self.hosting and not self.direct:
            self.dropped.add(peer.id)

    def _send(self, peer, kind, payload, addr):
        header = RELAY.pack(b"TPR1", self.room_id, self.peer_id, peer.id, kind)
        key = self.host_token if kind == REGISTER and self.hosting else peer.key
        self.wan.sendto(header + authenticate(header, payload, key) + payload, addr)

    def _probe(self, peer, now):
        if peer.address and now - peer.last_ack > 4:
            peer.address = None
            peer.transport = "connecting"
        if now < peer.next_probe:
            return
        peer.next_probe = now + (0.15 if not peer.address else 1)
        peer.probes = {k: v for k, v in peer.probes.items() if now - v[0] < 4}
        targets = (
            [peer.address] if peer.transport == "direct" else peer.candidates.copy()
        )
        if peer.transport != "direct" and now - peer.created >= self.punch_timeout:
            self._send(peer, REGISTER, b"", self.relay)
            targets.append(self.relay)
        for target in targets:
            nonce = secrets.token_bytes(8)
            peer.probes[nonce] = now, target == self.relay
            self._send(peer, PUNCH, nonce, target)

    async def _maintain(self):
        while True:
            now = time.monotonic()
            for peer in list(self.peers.values()):
                if now - peer.seen > (120 if self.direct else 20) and (
                    self.hosting or not self.direct
                ):
                    self._drop(peer)
                elif not self.direct:
                    self._probe(peer, now)
            await asyncio.sleep(0.05)

    def _local(self, packet, addr):
        if addr[0] != HOST_IP or addr[1] == self.bridge_port:
            return
        try:
            frame = decode_frame(packet)
        except ValueError:
            return
        if frame.kind == CONTROL_REGISTER:
            self.proxy = addr
            self.local.sendto(
                encode_frame(CONTROL_ACK, frame.port, frame.peer_ip), addr
            )
            return
        if frame.kind not in (DATA, BROADCAST_DISCOVERY):
            return
        self.proxy = addr
        for peer in self.peers.values():
            if self.hosting and frame.kind == DATA and peer.ip != frame.peer_ip:
                continue
            if self.direct:
                self.wan.sendto(frame.payload, peer.address)
            elif len(frame.payload) <= 65507 - RELAY.size - 17:
                payload = bytes([frame.kind]) + frame.payload
                if peer.address:
                    self._send(peer, GAME, payload, peer.address)
                else:
                    peer.pending.append(payload)

    def _deliver(self, peer, kind, payload):
        if self.proxy and len(payload) <= MAX_PAYLOAD:
            self.local.sendto(
                encode_frame(kind, self.game_port, peer.ip, payload), self.proxy
            )

    def _raw(self, packet, addr):
        peer = next((p for p in self.peers.values() if p.address == addr), None)
        if not peer:
            if not self.hosting or len(self.peers) >= MAX_PEERS:
                return
            pid = next(i for i in range(1, MAX_PEERS + 1) if i not in self.peers)
            peer = Peer(
                pid,
                "Pilot",
                self.table.assign(pid),
                [],
                address=addr,
                transport="direct",
            )
            self.peers[pid] = peer
        peer.seen = time.monotonic()
        self._deliver(peer, DATA, packet)

    def _remote(self, packet, addr):
        if self.direct:
            return self._raw(packet, addr)
        if len(packet) < RELAY.size + 16:
            return
        magic, rid, src, dst, kind = RELAY.unpack_from(packet)
        peer = self.peers.get(src)
        if (
            magic != b"TPR1"
            or rid != self.room_id
            or dst != self.peer_id
            or not peer
            or not verified(packet, peer.key)
        ):
            return
        payload = packet[RELAY.size + 16 :]
        now = time.monotonic()
        peer.seen = now
        if kind == PUNCH and len(payload) == 8:
            # Echo the nonce and tell the other end whether we too have
            # received a recent direct ACK. A one-sided path stays on relay.
            ready = peer.direct_ack is not None and now - peer.direct_ack < 4
            self._send(peer, PUNCH_ACK, payload + bytes([ready]), addr)
            # Learn a peer-reflexive candidate if its NAT changed the port.
            if addr != self.relay and addr not in peer.candidates:
                peer.candidates = peer.candidates[:7] + [addr]
                peer.next_probe = 0
        elif kind == PUNCH_ACK and len(payload) == 9:
            probe = peer.probes.pop(payload[:8], None)
            relayed = addr == self.relay
            if (
                not probe
                or probe[1] != relayed
                or (relayed and peer.transport == "direct")
            ):
                return
            if not relayed:
                peer.direct_ack = now
                if not payload[8]:
                    return
            peer.last_ack = now
            peer.address = addr
            peer.transport = "relayed" if relayed else "direct"
            peer.rtt_ms = round((now - probe[0]) * 1000, 2)
            while peer.pending:
                self._send(peer, GAME, peer.pending.popleft(), addr)
        elif kind == GAME and payload and payload[0] in (DATA, BROADCAST_DISCOVERY):
            self._deliver(peer, payload[0], payload[1:])
        elif kind == LEAVE:
            self._drop(peer)

    async def close(self):
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        self.tasks.clear()
        if self.wan:
            for peer in self.peers.values():
                if not self.direct and peer.address:
                    self._send(peer, LEAVE, b"", peer.address)
            # Let queued LEAVEs drain. On Windows Proactor, close() with an
            # outstanding datagram write can skip connection_lost entirely.
            deadline = time.monotonic() + 0.1
            while self.wan.get_write_buffer_size() and time.monotonic() < deadline:
                await asyncio.sleep(0.005)
            self.wan.abort()
            self.wan = None
        if self.local:
            self.local.abort()
            self.local = None
        self.peers.clear()
        self.table = VirtualPeerTable()
        if self.host_token:
            with suppress(OSError, HTTPException, ValueError):
                await self._api(f"/{self.room_code}?token={self.host_token}", "DELETE")
            self.host_token = ""
        if self.gateway:
            with suppress(*igd.ERRORS):
                await asyncio.to_thread(self.gateway.delete_port_mapping, self.wan_port)
            self.gateway = None

    stop = close


class HostBridge(_Bridge):
    hosting = True


class ClientBridge(_Bridge):
    pass
