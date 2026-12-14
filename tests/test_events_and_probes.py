"""Tests for pure TCP probe, EventBus transitions, and Webhook hook delivery."""

from __future__ import annotations

import asyncio
import socket
import time

import httpx

from backend.app.plugins.builtin.hook_webhook import WebhookHook
from backend.app.plugins.builtin.probe_tcp import TcpHandshakeProbe


def test_pure_tcp_probe_online_and_offline():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(2)
    open_port = srv.getsockname()[1]

    closed_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    closed_sock.bind(("127.0.0.1", 0))
    closed_port = closed_sock.getsockname()[1]
    closed_sock.close()

    probe = TcpHandshakeProbe()
    try:
        ok_res = asyncio.run(probe.check({"host": "127.0.0.1", "port": open_port}, timeout=1.0))
        assert ok_res.status == "online"
        assert ok_res.latency_ms is not None and ok_res.latency_ms >= 0

        fail_res = asyncio.run(probe.check({"host": "127.0.0.1", "port": closed_port}, timeout=0.5))
        assert fail_res.status == "offline"
        assert fail_res.latency_ms is None
    finally:
        srv.close()


def test_node_offline_and_recovered_events(make_test_app):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(2)
    port = srv.getsockname()[1]

    cfg = f"""
schema_version: 2
site:
  title: "fast_navigate"
  poll_interval: 0
  probe_timeout: 0.4
nodes:
  - name: "OMV Web"
    host: "127.0.0.1"
    port: {port}
    probe: "tcp"
    check_enabled: true
groups: []
"""
    app, client, _ = make_test_app(config_text=cfg)
    seen: list[tuple[str, dict]] = []

    async def listener(event_name: str, payload: dict):
        seen.append((event_name, payload))

    app.state.event_bus.subscribe(listener)
    assert client.post("/api/auth/login", json={"password": "TestPass#2026"}).status_code == 200

    # 1. Online baseline
    r1 = client.get("/api/status").json()
    assert r1["nodes"][0]["status"] == "online"

    # 2. Close socket -> transitions online -> offline -> triggers on_node_offline
    srv.close()
    r2 = client.get("/api/status").json()
    assert r2["nodes"][0]["status"] == "offline"
    time.sleep(0.05)
    assert any(name == "on_node_offline" and p["node"] == "OMV Web" for name, p in seen)

    # 3. Rebind socket -> transitions offline -> online -> triggers on_node_recovered
    srv2 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv2.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv2.bind(("127.0.0.1", port))
        srv2.listen(2)
        r3 = client.get("/api/status").json()
        assert r3["nodes"][0]["status"] == "online"
        time.sleep(0.05)
        assert any(name == "on_node_recovered" and p["node"] == "OMV Web" for name, p in seen)
    finally:
        srv2.close()


def test_webhook_hook_template_and_post(monkeypatch):
    sent_requests: list[dict] = []

    class DummyClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, json=None, headers=None):
            sent_requests.append({"url": url, "json": json, "headers": headers})
            return httpx.Response(200)

    monkeypatch.setattr(httpx, "AsyncClient", DummyClient)

    hook = WebhookHook()
    cfg = {
        "enabled": True,
        "url": "https://hook.example.com/notify",
        "events": ["on_node_offline"],
        "headers": {"X-Custom": "fn"},
        "payload_template": {"title": "Alert {event}", "body": "Node {node} down"},
    }

    # Unsubscribed event is ignored
    asyncio.run(hook.handle("on_backup_created", {"event": "on_backup_created"}, cfg, None))
    assert len(sent_requests) == 0

    # Subscribed event renders template and posts
    asyncio.run(
        hook.handle(
            "on_node_offline",
            {"event": "on_node_offline", "node": "OMV"},
            cfg,
            None,
        )
    )
    assert len(sent_requests) == 1
    assert sent_requests[0]["url"] == "https://hook.example.com/notify"
    assert sent_requests[0]["json"] == {"title": "Alert on_node_offline", "body": "Node OMV down"}
    assert sent_requests[0]["headers"]["X-Custom"] == "fn"
