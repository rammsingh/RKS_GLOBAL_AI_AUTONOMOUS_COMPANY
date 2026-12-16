"""SSRF protection for outbound HTTP adapter calls."""

import ipaddress
from urllib.parse import urlparse


def validate_outbound_url(url: str, allow_internal: bool = False) -> str:
    """Validate URL scheme and block private/link-local/metadata IP ranges unless explicitly allowed."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError(f"Unsafe or malformed URL: {url}")

    host = parsed.hostname.lower()
    if not allow_internal:
        if host in {"localhost", "127.0.0.1", "::1"} or host.endswith(".local"):
            raise PermissionError(f"SSRF blocked loopback/internal host: {host}")
        try:
            ip = ipaddress.ip_address(host)
            if (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
            ):
                raise PermissionError(f"SSRF blocked non-public IP: {host}")
        except ValueError:
            pass
    return url
