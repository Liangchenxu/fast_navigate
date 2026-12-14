"""Tests for authentication wall, password hashing, sessions, and 429 rate limiting."""

from __future__ import annotations

import time


def test_unauthenticated_api_wall(make_test_app):
    _, client, _ = make_test_app()
    assert client.get("/api/ping").status_code == 200
    assert client.get("/api/status").status_code == 401
    assert client.get("/api/widgets").status_code == 401
    assert client.get("/api/plugins").status_code == 401
    assert client.post("/api/backup/run").status_code == 401
    assert client.get("/api/backup/download").status_code == 401
    assert client.post("/api/auth/logout").status_code == 401


def test_login_logout_with_sha256_password(make_test_app):
    _, client, _ = make_test_app(password="Secret#FN2", use_sha256=True)

    res = client.post("/api/auth/login", json={"password": "Secret#FN2"})
    assert res.status_code == 200
    assert "fn_session=" in res.headers.get("set-cookie", "")
    assert "httponly" in res.headers.get("set-cookie", "").lower()

    status_res = client.get("/api/status")
    assert status_res.status_code == 200
    assert status_res.json()["site"]["title"] == "fast_navigate"

    logout_res = client.post("/api/auth/logout")
    assert logout_res.status_code == 200
    assert client.get("/api/status").status_code == 401


def test_rate_limit_429_and_on_auth_locked_event(make_test_app):
    app, client, _ = make_test_app(password="CorrectPass")
    events: list[tuple[str, dict]] = []

    async def capture(event_name: str, payload: dict):
        events.append((event_name, payload))

    app.state.event_bus.subscribe(capture)
    headers = {"X-Forwarded-For": "10.10.10.42"}

    for _ in range(4):
        r = client.post("/api/auth/login", json={"password": "wrong"}, headers=headers)
        assert r.status_code == 401

    r5 = client.post("/api/auth/login", json={"password": "wrong"}, headers=headers)
    assert r5.status_code == 429
    assert int(r5.headers["retry-after"]) >= 290

    # Wait briefly for fire-and-forget async event task
    time.sleep(0.05)
    locked_events = [p for name, p in events if name == "on_auth_locked"]
    assert len(locked_events) == 1
    assert locked_events[0]["ip"] == "10.10.10.42"
