"""Client IP extraction behind a trusted reverse proxy."""

from __future__ import annotations

from fastapi import Request


def client_ip(request: Request, trusted_proxy_hops: int = 0) -> str:
    """Return the client IP, trusting only the configured number of proxies.

    ``X-Forwarded-For`` grows from left (client) to right (nearest proxy).
    With N trusted hops the client address is the Nth entry from the right.
    A client-supplied header is ignored when no proxy is trusted.
    """
    direct = request.client.host if request.client else "unknown"
    if trusted_proxy_hops <= 0:
        return direct

    forwarded = request.headers.get("x-forwarded-for")
    if not forwarded:
        return direct

    parts = [part.strip() for part in forwarded.split(",") if part.strip()]
    if len(parts) < trusted_proxy_hops:
        return direct
    return parts[-trusted_proxy_hops]
