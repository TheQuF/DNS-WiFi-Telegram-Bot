from __future__ import annotations

import socket
import ssl
import time
from urllib.parse import urlparse

import dns.exception
import dns.message
import dns.query
import dns.rdatatype

from .config import TEST_TIMEOUT
from . import storage


def _resolve(domain: str, server: str, protocol: str) -> tuple[list[str], float]:
    query = dns.message.make_query(domain, dns.rdatatype.A)
    started = time.perf_counter()
    if protocol == "UDP":
        response = dns.query.udp(query, server, timeout=TEST_TIMEOUT)
    elif protocol == "TCP":
        response = dns.query.tcp(query, server, timeout=TEST_TIMEOUT)
    elif protocol == "DoH":
        response = dns.query.https(query, "https://cloudflare-dns.com/dns-query",
                                  timeout=TEST_TIMEOUT)
    elif protocol == "DoT":
        response = dns.query.tls(query, server, port=853, timeout=TEST_TIMEOUT)
    else:
        raise ValueError("Unsupported protocol")
    elapsed = (time.perf_counter() - started) * 1000
    ips = [item.address for rrset in response.answer for item in rrset
           if item.rdtype == dns.rdatatype.A for item in rrset]
    if not ips:
        raise RuntimeError(f"No IPv4 A answer (rcode={response.rcode()})")
    return ips, elapsed


def _site_check(url: str, ip: str) -> str:
    parsed = urlparse(url if "://" in url else "https://" + url)
    host = parsed.hostname
    if not host:
        raise ValueError("Invalid URL")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    raw = socket.create_connection((ip, port), timeout=TEST_TIMEOUT)
    try:
        if parsed.scheme == "https":
            context = ssl.create_default_context()
            conn = context.wrap_socket(raw, server_hostname=host)
        else:
            conn = raw
        try:
            path = parsed.path or "/"
            if parsed.query:
                path += "?" + parsed.query
            request = f"HEAD {path} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\nUser-Agent: DNS-WiFi-Telegram-Bot/0.1\r\n\r\n"
            conn.sendall(request.encode("ascii", "ignore"))
            status = conn.recv(512).split(b"\r\n", 1)[0].decode("ascii", "replace")
            return status or "Connected (no status line)"
        finally:
            conn.close()
    except Exception:
        raw.close()
        raise


def run_test(device: str) -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    for server, name in storage.dns_servers():
        for url in storage.sites():
            parsed = urlparse(url if "://" in url else "https://" + url)
            domain = parsed.hostname or url
            for protocol in ("UDP", "TCP", "DoH", "DoT"):
                try:
                    ips, latency = _resolve(domain, server, protocol)
                    site_status = _site_check(url, ips[0])
                    detail = f"DNS {ips[0]} | {site_status}"
                    success = site_status.startswith("HTTP/")
                except Exception as exc:
                    latency = None
                    detail = f"{type(exc).__name__}: {exc}"[:240]
                    success = False
                storage.save_result(device, name, server, domain, protocol, latency, success, detail)
                results.append({"dns": name, "ip": server, "domain": domain,
                                "protocol": protocol, "latency": latency,
                                "success": success, "detail": detail})
    return results
