"""Authentication, HMAC signed session cookies, and IP brute-force rate limiting."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from fastapi import Request, Response

from .settings import Settings

SESSION_COOKIE_NAME = "fn_session"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def verify_password(candidate: str, configured: str) -> bool:
    """Verify candidate password against plaintext, sha256:<hex>, or pbkdf2_sha256:<iters>:<salt>:<hex>."""
    if not configured or not candidate:
        return False

    if configured.startswith("sha256:"):
        expected_hex = configured[len("sha256:") :].strip().lower()
        actual_hex = hashlib.sha256(candidate.encode("utf-8")).hexdigest().lower()
        return hmac.compare_digest(actual_hex, expected_hex)

    if configured.startswith("pbkdf2_sha256:"):
        parts = configured.split(":")
        if len(parts) != 4:
            return False
        _, raw_iters, salt, expected_hex = parts
        try:
            iterations = int(raw_iters)
        except ValueError:
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            candidate.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()
        return hmac.compare_digest(dk.lower(), expected_hex.strip().lower())

    return hmac.compare_digest(candidate.encode("utf-8"), configured.encode("utf-8"))


def create_session_token(secret_key: str, expire_days: int) -> str:
    now = int(time.time())
    payload = {
        "sub": "fn_admin",
        "iat": now,
        "exp": now + expire_days * 86400,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = _b64url_encode(payload_bytes)
    sig = hmac.new(secret_key.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64url_encode(sig)}"


def verify_session_token(token: str | None, secret_key: str) -> bool:
    if not token or "." not in token:
        return False
    parts = token.split(".", 1)
    if len(parts) != 2:
        return False
    payload_b64, sig_b64 = parts
    expected_sig = hmac.new(
        secret_key.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    try:
        provided_sig = _b64url_decode(sig_b64)
    except Exception:
        return False
    if not hmac.compare_digest(provided_sig, expected_sig):
        return False
    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        exp = int(payload.get("exp", 0))
        sub = payload.get("sub")
    except Exception:
        return False
    return sub == "fn_admin" and exp > int(time.time())


def set_session_cookie(response: Response, settings: Settings) -> None:
    token = create_session_token(settings.secret_key, settings.session_expire_days)
    max_age = settings.session_expire_days * 86400
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


def get_client_ip(request: Request, trust_proxy: bool) -> str:
    if trust_proxy:
        xff = request.headers.get("x-forwarded-for")
        if xff:
            first_ip = xff.split(",")[0].strip()
            if first_ip:
                return first_ip
        xri = request.headers.get("x-real-ip")
        if xri and xri.strip():
            return xri.strip()
    return request.client.host if request.client else "unknown"


@dataclass
class _AttemptRecord:
    failures: int = 0
    locked_until: float = 0.0
    last_seen: float = 0.0


class LoginRateLimiter:
    """In-memory per-IP brute-force protection: lock for lockout_seconds after max_attempts failures."""

    def __init__(self, max_attempts: int = 5, lockout_seconds: int = 300) -> None:
        self._max_attempts = max_attempts
        self._lockout_seconds = lockout_seconds
        self._records: dict[str, _AttemptRecord] = {}

    def _prune(self, now: float) -> None:
        if len(self._records) < 256:
            return
        stale_threshold = now - max(self._lockout_seconds * 4, 1800)
        stale_ips = [
            ip
            for ip, rec in self._records.items()
            if rec.locked_until < now and rec.last_seen < stale_threshold
        ]
        for ip in stale_ips:
            self._records.pop(ip, None)

    def check_locked(self, ip: str) -> int:
        """Returns remaining lockout seconds (>0) if locked, else 0."""
        now = time.monotonic()
        rec = self._records.get(ip)
        if rec is None:
            return 0
        if rec.locked_until > now:
            return int(rec.locked_until - now) + 1
        if rec.locked_until > 0 and rec.locked_until <= now:
            # Lockout expired; reset counter
            self._records.pop(ip, None)
        return 0

    def record_failure(self, ip: str) -> tuple[int, int]:
        """Record a failed attempt. Returns (remaining_attempts, lockout_seconds)."""
        now = time.monotonic()
        self._prune(now)
        rec = self._records.get(ip)
        if rec is None or (rec.locked_until > 0 and rec.locked_until <= now):
            rec = _AttemptRecord()
            self._records[ip] = rec

        rec.failures += 1
        rec.last_seen = now
        if rec.failures >= self._max_attempts:
            rec.locked_until = now + self._lockout_seconds
            return 0, self._lockout_seconds
        return self._max_attempts - rec.failures, 0

    def reset(self, ip: str) -> None:
        self._records.pop(ip, None)
