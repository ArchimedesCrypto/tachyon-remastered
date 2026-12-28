"""IPv4 STUN binding discovery (RFC 5389 sections 6 and 15)."""

import secrets
import socket
import struct
import time

DEFAULT_SERVERS = (("stun.l.google.com", 19302), ("stun.cloudflare.com", 3478))
COOKIE = 0x2112A442
HEADER = struct.Struct("!HHI12s")


def binding_request():
    transaction = secrets.token_bytes(12)
    return HEADER.pack(1, 0, COOKIE, transaction), transaction


def parse_response(data, transaction):
    if len(data) < HEADER.size:
        raise ValueError("short STUN header")
    kind, length, cookie, xid = HEADER.unpack_from(data)
    if (
        kind != 0x0101
        or cookie != COOKIE
        or transaction != xid
        or length % 4
        or length != len(data) - HEADER.size
    ):
        raise ValueError("invalid STUN response")
    offset = HEADER.size
    addresses = {}
    while offset < len(data):
        attr, size = struct.unpack_from("!HH", data, offset)
        offset += 4
        if offset + size > len(data):
            raise ValueError("truncated attribute")
        if attr in (1, 0x20) and size == 8 and data[offset + 1] == 1:
            port, address = struct.unpack_from("!HI", data, offset + 2)
            if attr == 0x20:
                port ^= COOKIE >> 16
                address ^= COOKIE
            if port:
                addresses[attr] = socket.inet_ntoa(address.to_bytes(4, "big")), port
        offset += (size + 3) & ~3
    if not addresses:
        raise ValueError("missing IPv4 mapping")
    return addresses.get(0x20) or addresses[1]


def discover(sock, servers=DEFAULT_SERVERS, timeout=0.8):
    """Call before passing the bound UDP socket to asyncio."""
    previous = sock.gettimeout()
    try:
        for host, port in servers:
            try:
                server = socket.gethostbyname(host), port
                request, xid = binding_request()
                deadline = time.monotonic() + timeout
                retry = 0
                while (now := time.monotonic()) < deadline:
                    if now >= retry:
                        sock.sendto(request, server)
                        retry = now + 0.5
                    sock.settimeout(min(retry, deadline) - now)
                    try:
                        data, source = sock.recvfrom(65535)
                    except TimeoutError:
                        continue
                    if source == server:
                        try:
                            return parse_response(data, xid)
                        except ValueError:
                            continue
            except OSError:
                continue
        return None
    finally:
        sock.settimeout(previous)
