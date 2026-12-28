"""Optional IPv4 UPnP IGD mapping. Run blocking operations with asyncio.to_thread."""

from dataclasses import dataclass
from http.client import HTTPException
from ipaddress import IPv4Address
import socket
import time
from urllib import request, parse
from xml.etree import ElementTree as ET

SSDP = ("239.255.255.250", 1900)
SEARCH = (
    b"M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\n"
    b'MAN: "ssdp:discover"\r\nMX: 1\r\n'
    b"ST: urn:schemas-upnp-org:device:InternetGatewayDevice:1\r\n\r\n"
)
SERVICES = {
    f"urn:schemas-upnp-org:service:WAN{kind}Connection:{version}"
    for kind in ("IP", "PPP")
    for version in (1, 2)
}
LEASE = 3600


def parse_ssdp(packet):
    lines = packet.decode("iso-8859-1").splitlines()
    if lines and lines[0].split()[:2] == ["HTTP/1.1", "200"]:
        for line in lines[1:]:
            key, _, value = line.partition(":")
            if key.lower() == "location":
                return value.strip()
    return None


def _xml(data):
    if len(data) > 256 * 1024 or b"<!DOCTYPE" in data:
        raise ValueError("unsafe IGD response")
    return ET.fromstring(data)


def parse_description(data, location):
    root = _xml(data)
    base = root.findtext("{*}URLBase") or location
    for service in root.iterfind(".//{*}service"):
        kind = service.findtext("{*}serviceType")
        control = service.findtext("{*}controlURL")
        if kind in SERVICES and control:
            return kind, parse.urljoin(base, control)
    raise ValueError("no WAN service")


class _NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _fetch(req, timeout):
    opener = request.build_opener(request.ProxyHandler({}), _NoRedirect())
    with opener.open(req, timeout=timeout) as response:
        return response.read(256 * 1024 + 1)


def _check_url(url, source):
    parsed = parse.urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname != source
        or parsed.username is not None
        or not IPv4Address(source).is_private
        or IPv4Address(source).is_loopback
    ):
        raise ValueError("IGD URL must point to the responding LAN device")


@dataclass
class Gateway:
    service: str
    url: str
    client: str
    timeout: float = 1.0

    def _soap(self, action, **arguments):
        ns = "http://schemas.xmlsoap.org/soap/envelope/"
        envelope = ET.Element(
            "s:Envelope",
            {
                "xmlns:s": ns,
                "s:encodingStyle": "http://schemas.xmlsoap.org/soap/encoding/",
            },
        )
        body = ET.SubElement(envelope, "s:Body")
        method = ET.SubElement(body, "u:" + action, {"xmlns:u": self.service})
        for key, value in arguments.items():
            ET.SubElement(method, "New" + key).text = str(value)
        req = request.Request(
            self.url,
            ET.tostring(envelope, encoding="utf-8"),
            {
                "Content-Type": 'text/xml; charset="utf-8"',
                "SOAPAction": f'"{self.service}#{action}"',
            },
        )
        root = _xml(_fetch(req, self.timeout))
        if root.find(".//{*}Fault") is not None:
            raise ValueError("IGD SOAP fault")
        return root

    def external_ip(self):
        root = self._soap("GetExternalIPAddress")
        return str(IPv4Address(root.findtext(".//{*}NewExternalIPAddress", "")))

    def add_port_mapping(self, port):
        self._soap(
            "AddPortMapping",
            RemoteHost="",
            ExternalPort=port,
            Protocol="UDP",
            InternalPort=port,
            InternalClient=self.client,
            Enabled=1,
            PortMappingDescription="Tachyon",
            LeaseDuration=LEASE,
        )

    def delete_port_mapping(self, port):
        self._soap(
            "DeletePortMapping", RemoteHost="", ExternalPort=port, Protocol="UDP"
        )


ERRORS = (OSError, ValueError, ET.ParseError, HTTPException, LookupError)


def discover(timeout=1.2):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
            sock.sendto(SEARCH, SSDP)
            deadline = time.monotonic() + timeout
            while (remaining := deadline - time.monotonic()) > 0:
                sock.settimeout(remaining)
                packet, source = sock.recvfrom(8192)
                location = parse_ssdp(packet)
                if not location:
                    continue
                try:
                    _check_url(location, source[0])
                    service, url = parse_description(
                        _fetch(location, remaining), location
                    )
                    _check_url(url, source[0])
                    sock.connect(source)
                    return Gateway(service, url, sock.getsockname()[0])
                except ERRORS:
                    continue
    except ERRORS:
        pass
    return None
