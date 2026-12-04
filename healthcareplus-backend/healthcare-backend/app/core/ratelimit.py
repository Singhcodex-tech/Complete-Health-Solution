"""Small in-memory sliding-window rate limiter.

Per process: with several workers each one counts separately (limits become
N x higher). Swap the store for Redis if you need exact limits.
Behind a reverse proxy (Render, nginx...) run uvicorn with
`--proxy-headers --forwarded-allow-ips=*` so request.client.host is the real
visitor. Without it every visitor looks like the proxy and shares ONE bucket.
"""
import time
from collections import defaultdict, deque
from threading import Lock

from fastapi import HTTPException, Request, status

from app.core.config import settings

_HITS: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_LOCK = Lock()
_PRUNE_AT = 20_000


def reset_rate_limits() -> None:
    with _LOCK:
        _HITS.clear()


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _trim(q: deque[float], now: float, per_seconds: int) -> None:
    while q and now - q[0] > per_seconds:
        q.popleft()


def _prune(now: float, per_seconds: int) -> None:
    if len(_HITS) < _PRUNE_AT:
        return
    for k in [k for k, q in _HITS.items() if not q or now - q[-1] > per_seconds]:
        del _HITS[k]


def _too_many(retry: int, message: str | None = None) -> HTTPException:
    return HTTPException(
        status.HTTP_429_TOO_MANY_REQUESTS,
        message or "Too many requests. Please wait a moment and try again.",
        headers={"Retry-After": str(retry)},
    )


def hit(name: str, key: str, max_calls: int, per_seconds: int = 60, message: str | None = None) -> None:
    """Count one call for `key`; raise 429 when it is over the limit."""
    if not settings.RATE_LIMIT_ENABLED:
        return
    now = time.monotonic()
    with _LOCK:
        _prune(now, per_seconds)
        q = _HITS[(name, key)]
        _trim(q, now, per_seconds)
        if len(q) >= max_calls:
            raise _too_many(max(1, int(per_seconds - (now - q[0]))), message)
        q.append(now)


def rate_limit(name: str, max_calls: int, per_seconds: int = 60):
    """FastAPI dependency: `Depends(rate_limit("geo", 20))` = 20 calls/min per IP."""

    def dependency(request: Request) -> None:
        hit(name, client_ip(request), max_calls, per_seconds)

    return dependency


# ── Failure counters (for login lockout): count only FAILED attempts ─────────
def check_blocked(name: str, key: str, max_failures: int, per_seconds: int, message: str) -> None:
    """Raise 429 if `key` already has `max_failures` recorded failures in the window."""
    if not settings.RATE_LIMIT_ENABLED:
        return
    now = time.monotonic()
    with _LOCK:
        q = _HITS.get((name, key))
        if not q:
            return
        _trim(q, now, per_seconds)
        if len(q) >= max_failures:
            raise _too_many(max(1, int(per_seconds - (now - q[0]))), message)


def record_failure(name: str, key: str) -> None:
    with _LOCK:
        _HITS[(name, key)].append(time.monotonic())


def clear(name: str, key: str) -> None:
    with _LOCK:
        _HITS.pop((name, key), None)
