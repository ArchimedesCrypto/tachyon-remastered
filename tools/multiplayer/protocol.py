"""Shared Netsock loopback framing, launcher configuration and peer addresses."""

import configparser
import hmac
import ipaddress
from pathlib import Path
import re
import secrets
import socket
import struct
from typing import NamedTuple
import zlib

DATA, BROADCAST_DISCOVERY, CONTROL_REGISTER, CONTROL_ACK = range(1, 5)
HEADER = struct.Struct("<4sBBHIHH")
MAX_PAYLOAD = 65507 - HEADER.size
HOST_IP = "127.0.0.1"
MAX_PEERS = 32

# WAN framing. Host ID is zero. A 16-byte authenticator follows the header
# in signaled rooms. The hash routes packets and is never an access token.
RELAY = struct.Struct("!4sIBBH")
REGISTER, PUNCH, PUNCH_ACK, GAME, LEAVE = range(5)


def room_hash(code):
    return zlib.crc32(code.encode("ascii"))


class Frame(NamedTuple):
    kind: int
    port: int
    peer_ip: str
    payload: bytes


def encode_frame(kind, port=2766, peer_ip=HOST_IP, payload=b""):
    if kind not in (DATA, BROADCAST_DISCOVERY, CONTROL_REGISTER, CONTROL_ACK):
        raise ValueError("invalid TMP1 kind")
    if not 0 <= port <= 65535 or len(payload) > MAX_PAYLOAD:
        raise ValueError("invalid TMP1 size or port")
    packed = ipaddress.IPv4Address(peer_ip).packed
    return (
        HEADER.pack(
            b"TMP1", kind, 0, port, int.from_bytes(packed, "little"), len(payload), 0
        )
        + payload
    )


def decode_frame(packet):
    if not HEADER.size <= len(packet) <= 65507:
        raise ValueError("invalid TMP1 size")
    magic, kind, flags, port, ip, length, reserved = HEADER.unpack_from(packet)
    if (
        magic != b"TMP1"
        or kind not in range(1, 5)
        or flags
        or reserved
        or length != len(packet) - HEADER.size
    ):
        raise ValueError("invalid TMP1 frame")
    return Frame(
        kind, port, socket.inet_ntoa(ip.to_bytes(4, "little")), packet[HEADER.size :]
    )


WORDS = ("BORA", "SOL", "GALSPAN", "FRINGE", "ORION", "TACHYON", "PAX", "VEGA")


def generate_room_code():
    return f"{secrets.choice(WORDS)}-{secrets.randbelow(10000):04d}"


def normalize_room_code(code):
    match = re.fullmatch(r"([A-Za-z]{2,12})[- ]?([0-9]{4})", code.strip())
    if not match:
        raise ValueError("expected a room code like BORA-4821")
    return f"{match[1].upper()}-{match[2]}"


def validate_room_code(code):
    try:
        normalize_room_code(code)
    except (AttributeError, ValueError):
        return False
    return True


DEFAULTS = dict(
    mode="off",
    room_code="",
    bridge_port=27660,
    game_port=2766,
    host_virtual_ip=HOST_IP,
    signaling_url="http://127.0.0.1:8766",
    direct_host="",
    direct_port=2766,
    browser_url="http://127.0.0.1:8767/novaworld",
    player_name="Pilot",
)


def _path(path):
    path = Path(path)
    return path / "LabMultiplayer.ini" if path.is_dir() else path


def _config(values):
    config = DEFAULTS.copy()
    for key, default in DEFAULTS.items():
        if key not in values:
            continue
        value = str(values[key])
        if any(c in value for c in "\r\n\0"):
            raise ValueError("invalid INI value")
        if isinstance(default, int):
            value = int(value)
            if not 1 <= value <= 65535:
                raise ValueError("invalid port")
        config[key] = value
    if config["mode"] not in ("off", "host", "client", "direct"):
        raise ValueError("invalid multiplayer mode")
    if config["room_code"]:
        config["room_code"] = normalize_room_code(config["room_code"])
    if not ipaddress.IPv4Address(config["host_virtual_ip"]).is_loopback:
        raise ValueError("expected loopback host")
    return config


def read_config(path):
    ini = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=(";",))
    ini.read(_path(path), encoding="utf-8-sig")
    return _config(ini["multiplayer"] if "multiplayer" in ini else {})


def write_config(path, config=None, **kwargs):
    path = _path(path)
    ini = configparser.ConfigParser(interpolation=None)
    ini["multiplayer"] = _config({**(config or {}), **kwargs})
    with path.open("w", encoding="utf-8") as stream:
        ini.write(stream, space_around_delimiters=False)
    return path


def clear_config(path):
    _path(path).unlink(missing_ok=True)


class VirtualPeerTable:
    def __init__(self):
        self.addresses = {}

    def assign(self, peer_id):
        if peer_id not in self.addresses:
            if len(self.addresses) >= MAX_PEERS:
                raise ValueError("peer table full")
            used = set(self.addresses.values())
            self.addresses[peer_id] = next(
                f"127.0.0.{n}" for n in range(2, 255) if f"127.0.0.{n}" not in used
            )
        return self.addresses[peer_id]

    def release(self, peer_id):
        self.addresses.pop(peer_id, None)

    def lookup(self, ip):
        return next((p for p, addr in self.addresses.items() if addr == ip), None)


def authenticate(header, payload, key):
    """Authenticate both routing fields and payload in signaled rooms."""
    return hmac.digest(key.encode("ascii"), header + payload, "sha256")[:16]


def verified(packet, key):
    cut = RELAY.size + 16
    return len(packet) >= cut and hmac.compare_digest(
        packet[RELAY.size : cut], authenticate(packet[: RELAY.size], packet[cut:], key)
    )
