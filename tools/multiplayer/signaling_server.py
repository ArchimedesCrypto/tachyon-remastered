"""Run python -m tools.multiplayer.signaling_server --host 0.0.0.0.

Single-process, in-memory rendezvous. Expose TCP 8766 behind HTTPS and
forward UDP 8767 to the same instance. Keep query strings out of access logs.
"""

import argparse
import asyncio
from dataclasses import dataclass, field
from http import HTTPStatus
from ipaddress import IPv4Address
import json
import secrets
import time
from urllib.parse import urlsplit, parse_qs

from .protocol import (
    RELAY,
    REGISTER,
    PUNCH,
    PUNCH_ACK,
    GAME,
    LEAVE,
    MAX_PEERS,
    generate_room_code,
    normalize_room_code,
    room_hash,
    verified,
)


def endpoints(values):
    if not isinstance(values, list) or not 1 <= len(values) <= 8:
        raise ValueError
    result = []
    for value in values:
        if isinstance(value, dict):
            ip, port = value["ip"], value["port"]
        elif isinstance(value, str):
            ip, port = value.split(":")
        else:
            ip, port = value
        ip = IPv4Address(ip)
        port = int(port)
        if (
            ip.is_multicast
            or ip.is_unspecified
            or int(ip) == 0xFFFFFFFF
            or not 1 <= port <= 65535
        ):
            raise ValueError
        result.append((str(ip), port))
    return result


@dataclass
class Room:
    token: str = field(default_factory=lambda: secrets.token_hex(24))
    info: dict = field(default_factory=dict)
    peers: dict = field(default_factory=dict)
    routes: dict = field(default_factory=dict)
    updated: float = field(default_factory=time.monotonic)


class SignalingServer(asyncio.DatagramProtocol):
    def __init__(
        self, host="127.0.0.1", port=8766, relay_port=8767, ttl=45, relay_host=None
    ):
        self.host, self.port = host, port
        self.relay_host, self.relay_port = relay_host or host, relay_port
        self.ttl = ttl
        self.rooms = {}
        self.forwarded = 0
        self.http = self.udp = None

    @property
    def url(self):
        return f"http://{self.host}:{self.port}"

    async def start(self):
        self.udp, _ = await asyncio.get_running_loop().create_datagram_endpoint(
            lambda: self, local_addr=(self.relay_host, self.relay_port)
        )
        self.relay_port = self.udp.get_extra_info("sockname")[1]
        try:
            self.http = await asyncio.start_server(
                self._request, self.host, self.port, limit=8192
            )
        except BaseException:
            self.udp.abort()
            raise
        self.port = self.http.sockets[0].getsockname()[1]
        return self

    async def close(self):
        if self.udp:
            self.udp.abort()
        if self.http:
            self.http.close()
            await self.http.wait_closed()
        self.rooms.clear()

    def datagram_received(self, packet, addr):
        if len(packet) < RELAY.size + 16:
            return
        magic, rid, src, dst, kind = RELAY.unpack_from(packet)
        room = self.rooms.get(rid)
        if magic != b"TPR1" or not room or time.monotonic() - room.updated >= self.ttl:
            return
        if kind == REGISTER:
            key = room.token if not src else room.peers.get(src, {}).get("key")
            if key and verified(packet, key):
                room.routes[src] = addr
            return
        # Only host <-> member traffic. Never send to arbitrary HTTP candidates.
        if (
            kind not in (PUNCH, PUNCH_ACK, GAME, LEAVE)
            or bool(src) == bool(dst)
            or room.routes.get(src) != addr
            or dst not in room.routes
        ):
            return
        member = room.peers.get(src or dst)
        if member and verified(packet, member["key"]):
            self.udp.sendto(packet, room.routes[dst])
            self.forwarded += 1

    def _create(self, data):
        code = normalize_room_code(data.get("room_code") or generate_room_code())
        rid = room_hash(code)
        room = self.rooms.get(rid)
        if room:
            if room.info["room_code"] != code or room.token != data.get("host_token"):
                return 409, {"error": "room in use"}
        elif len(self.rooms) >= 4096:
            return 503, {"error": "server full"}
        else:
            room = Room()
        info = {**room.info, **data}
        game = info.get("game_type", "Arena Match")
        limit = int(info.get("max_players", 16))
        count = int(info.get("player_count", 1))
        if (
            game not in ("Arena Match", "Base Wars")
            or not 1 <= count <= limit <= MAX_PEERS + 1
        ):
            raise ValueError
        room.info = dict(
            room_code=code,
            name=str(info.get("name", code))[:64],
            game_type=game,
            max_players=limit,
            player_count=count,
            has_password=bool(info.get("has_password")),
            public=bool(info.get("public", True)),
            host_endpoints=endpoints(info["host_endpoints"]),
        )
        room.updated = time.monotonic()
        self.rooms[rid] = room
        return 200, dict(
            room_code=code, relay_port=self.relay_port, host_token=room.token
        )

    def api(self, method, target, data):
        now = time.monotonic()
        for rid, room in list(self.rooms.items()):
            if now - room.updated >= self.ttl:
                del self.rooms[rid]
        url = urlsplit(target)
        query = parse_qs(url.query, max_num_fields=40)
        parts = url.path.strip("/").split("/")
        if method == "GET" and parts == ["health"]:
            return 200, dict(ok=True, rooms=len(self.rooms))
        missing = 404, {"error": "room or route not found"}
        if parts[:2] != ["api", "rooms"] or len(parts) > 4:
            return missing
        if len(parts) == 2:
            if method == "POST":
                return self._create(data)
            if method == "GET":
                return 200, {
                    "rooms": [
                        {k: v for k, v in r.info.items() if k != "host_endpoints"}
                        for r in self.rooms.values()
                        if r.info["public"]
                    ]
                }
            return missing
        code = normalize_room_code(parts[2])
        rid = room_hash(code)
        room = self.rooms.get(rid)
        if not room or room.info["room_code"] != code:
            return missing
        info = room.info
        route = parts[3] if len(parts) == 4 else ""
        if not route and method == "GET":
            return 200, dict(info, relay_port=self.relay_port)
        if route == "join" and method == "POST":
            if max(len(room.peers) + 1, info["player_count"]) >= info["max_players"]:
                return 409, {"error": "room full"}
            pid = next(n for n in range(1, MAX_PEERS + 1) if n not in room.peers)
            key = secrets.token_hex(24)
            candidates = endpoints(data.get("endpoints", data.get("client_endpoints")))
            room.peers[pid] = dict(
                peer_id=pid,
                endpoints=candidates,
                key=key,
                player_name=str(data.get("player_name", "Pilot"))[:48],
            )
            return 200, dict(
                peer_id=pid,
                host_endpoints=info["host_endpoints"],
                key=key,
                relay_port=self.relay_port,
            )
        if query.get("token") != [room.token]:
            return 403, {"error": "host token required"}
        if route == "peers" and method == "GET":
            count = int(query.get("player_count", [len(room.peers) + 1])[0])
            if not 1 <= count <= info["max_players"]:
                raise ValueError
            for pid in map(int, query.get("drop", [])):
                if pid in room.peers:
                    del room.peers[pid]
                    room.routes.pop(pid, None)
            info["player_count"] = count
            room.updated = now
            # Idempotent polling survives a lost HTTP response.
            return 200, {"peers": list(room.peers.values())}
        if not route and method == "DELETE":
            del self.rooms[rid]
            return 200, {"ok": True}
        return missing

    async def _request(self, reader, writer):
        try:
            async with asyncio.timeout(5):
                try:
                    header = (
                        (await reader.readuntil(b"\r\n\r\n"))
                        .decode("ascii")
                        .split("\r\n")
                    )
                    method, target, _ = header[0].split()
                    fields = {
                        k.lower(): v.strip()
                        for k, v in (line.split(":", 1) for line in header[1:-2])
                    }
                    length = int(fields.get("content-length", 0))
                    if not 0 <= length <= 16384 or "transfer-encoding" in fields:
                        raise ValueError
                    data = (
                        json.loads(await reader.readexactly(length)) if length else {}
                    )
                    if not isinstance(data, dict):
                        raise ValueError
                    status, result = self.api(method, target, data)
                except (
                    ValueError,
                    KeyError,
                    AttributeError,
                    TypeError,
                    OverflowError,
                    RecursionError,
                    asyncio.LimitOverrunError,
                ):
                    status, result = 400, {"error": "invalid request"}
                body = json.dumps(result).encode()
                writer.write(
                    (
                        f"HTTP/1.1 {status} {HTTPStatus(status).phrase}\r\n"
                        "Content-Type: application/json\r\nConnection: close\r\nCache-Control: no-store\r\n"
                        f"Content-Length: {len(body)}\r\n\r\n"
                    ).encode()
                    + body
                )
                await writer.drain()
        except (OSError, asyncio.IncompleteReadError):
            pass
        finally:
            writer.close()


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--relay-host")
    parser.add_argument("--relay-port", type=int, default=8767)
    parser.add_argument("--ttl", type=float, default=45)
    server = await SignalingServer(**vars(parser.parse_args())).start()
    try:
        print(f"Listening on {server.url}, UDP {server.relay_port}", flush=True)
        await server.http.serve_forever()
    finally:
        await server.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
