from __future__ import annotations

import socket
import ssl
import time
from datetime import datetime, timezone
from typing import Any
from urllib import request
from urllib.error import HTTPError, URLError

from .events import build_event


def run_check(check: dict[str, Any]) -> dict[str, Any]:
    check_type = check["type"]
    if check_type == "tcp":
        return check_tcp(check)
    if check_type == "http":
        return check_http(check)
    if check_type == "ssl":
        return check_ssl(check)
    raise ValueError(f"unsupported check type: {check_type}")


def check_tcp(check: dict[str, Any]) -> dict[str, Any]:
    started = time.monotonic()
    timeout = float(check.get("timeout_seconds", 5))
    host = check["host"]
    port = int(check["port"])

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return build_event(
                check=check,
                status="up",
                meta={"host": host, "port": port, "latency_ms": _latency_ms(started)},
            )
    except OSError as exc:
        return build_event(
            check=check,
            status="down",
            meta={"host": host, "port": port, "latency_ms": _latency_ms(started), "error": str(exc)},
        )


def check_http(check: dict[str, Any]) -> dict[str, Any]:
    started = time.monotonic()
    timeout = float(check.get("timeout_seconds", 5))
    url = check["url"]
    expected_status = int(check.get("expected_status", 200))

    try:
        req = request.Request(url, method="GET", headers={"User-Agent": "hermes-monitor/0.2"})
        with request.urlopen(req, timeout=timeout) as response:
            status_code = response.status
            status = "up" if status_code == expected_status else "down"
            return build_event(
                check=check,
                status=status,
                meta={
                    "url": url,
                    "status_code": status_code,
                    "expected_status": expected_status,
                    "latency_ms": _latency_ms(started),
                },
            )
    except HTTPError as exc:
        status = "up" if exc.code == expected_status else "down"
        return build_event(
            check=check,
            status=status,
            meta={
                "url": url,
                "status_code": exc.code,
                "expected_status": expected_status,
                "latency_ms": _latency_ms(started),
            },
        )
    except (OSError, URLError) as exc:
        return build_event(
            check=check,
            status="down",
            meta={"url": url, "latency_ms": _latency_ms(started), "error": str(exc)},
        )


def check_ssl(check: dict[str, Any]) -> dict[str, Any]:
    started = time.monotonic()
    timeout = float(check.get("timeout_seconds", 5))
    host = check["host"]
    port = int(check.get("port", 443))
    alert_days = int(check.get("alert_days", 7))

    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=host) as tls:
                cert = tls.getpeercert()

        not_after = cert["notAfter"]
        expires_at = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
        days_left = (expires_at - datetime.now(timezone.utc)).total_seconds() / 86400
        return build_event(
            check=check,
            status="down" if days_left < alert_days else "up",
            meta={
                "host": host,
                "port": port,
                "expires_at": expires_at.isoformat(),
                "days_left": round(days_left, 2),
                "alert_days": alert_days,
                "latency_ms": _latency_ms(started),
            },
        )
    except (KeyError, OSError, ssl.SSLError, ValueError) as exc:
        return build_event(
            check=check,
            status="down",
            meta={"host": host, "port": port, "latency_ms": _latency_ms(started), "error": str(exc)},
        )


def _latency_ms(started: float) -> float:
    return round((time.monotonic() - started) * 1000, 2)

