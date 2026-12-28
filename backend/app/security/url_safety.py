import ipaddress
import socket
from urllib.parse import urlparse

from backend.app.crawler.normalizer import UrlNormalizer


class UnsafeUrlError(ValueError):
    """Raised when a crawler URL could reach a private or unsafe network."""


BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata",
}
BLOCKED_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("100.100.100.200"),
    ipaddress.ip_address("169.254.170.2"),
}


def _is_public_address(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address)
    except ValueError as exc:
        raise UnsafeUrlError(f"DNS returned an invalid address for {address}") from exc

    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
        or ip in BLOCKED_IPS
    )


def _resolved_addresses(hostname: str, port: int) -> list[str]:
    try:
        records = socket.getaddrinfo(
            hostname,
            port,
            family=socket.AF_UNSPEC,
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as exc:
        raise UnsafeUrlError(f"Could not resolve crawler host: {hostname}") from exc

    addresses = {record[4][0] for record in records}
    if not addresses or not all(_is_public_address(address) for address in addresses):
        raise UnsafeUrlError(
            f"Crawler host resolves to a private or unsafe network: {hostname}"
        )
    return sorted(addresses)


def validate_public_url(url: str, *, resolve: bool = True) -> str:
    """Normalize and validate a URL before any server-side network request.

    DNS is resolved and every returned address must be globally routable. This
    blocks loopback, private, link-local, multicast, reserved, unspecified, and
    common cloud metadata addresses. Callers must still validate every redirect.
    """
    try:
        normalized = UrlNormalizer.normalize(url)
        parsed = urlparse(normalized)
    except (TypeError, ValueError) as exc:
        raise UnsafeUrlError("Invalid crawler URL") from exc

    if parsed.scheme not in {"http", "https"}:
        raise UnsafeUrlError("Only http and https crawler URLs are allowed")
    if parsed.username or parsed.password:
        raise UnsafeUrlError("Crawler URLs cannot contain credentials")
    if not parsed.hostname:
        raise UnsafeUrlError("Crawler URL must include a hostname")

    hostname = parsed.hostname.rstrip(".").lower()
    if hostname in BLOCKED_HOSTNAMES:
        raise UnsafeUrlError(f"Crawler host is blocked: {hostname}")

    try:
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
    except ValueError as exc:
        raise UnsafeUrlError("Crawler URL contains an invalid port") from exc

    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        ip = None

    if ip is not None:
        if not _is_public_address(str(ip)):
            raise UnsafeUrlError(f"Crawler IP address is blocked: {hostname}")
    elif resolve:
        _resolved_addresses(hostname, port)

    return normalized
