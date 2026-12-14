"""Tests for Pydantic v2 config validation, v1 compatibility, and hot-reload error fallback."""

from __future__ import annotations

import os
import time


def test_v1_config_backward_compatibility(make_test_app):
    v1_yaml = """
site:
  title: "LegacyFN"
  short_name: "FN"
  poll_interval: 0
wallpaper:
  provider: "direct_url"
  custom_url: "https://img.example.com/bg.jpg"
nodes:
  - name: "Router"
    host: "127.0.0.1"
    port: 8080
    check_enabled: false
groups:
  - name: "Infra"
    services:
      - name: "Old Service"
        desc: "Has legacy check_* keys"
        icon: "Server"
        ext_url: "https://svc.example.com"
        int_url: "http://192.168.1.2"
        check_host: "127.0.0.1"
        check_port: 8080
        check_enabled: true
"""
    app, client, _ = make_test_app(config_text=v1_yaml)
    assert client.post("/api/auth/login", json={"password": "TestPass#2026"}).status_code == 200

    res = client.get("/api/status")
    assert res.status_code == 200
    body = res.json()
    assert body["schema_version"] == 2
    assert body["site"]["title"] == "LegacyFN"
    assert body["site"]["poll_interval"] == 0
    assert body["config_error"] is None
    svc = body["groups"][0]["services"][0]
    assert svc["name"] == "Old Service"
    assert "status" not in svc and "latency_ms" not in svc and "check_enabled" not in svc
    assert app.state.config_loader.get_config().wallpaper.provider == "custom_url"


def test_hot_reload_retains_last_valid_config_on_error(make_test_app):
    _, client, test_settings = make_test_app()
    assert client.post("/api/auth/login", json={"password": "TestPass#2026"}).status_code == 200

    first = client.get("/api/status").json()
    assert first["site"]["title"] == "fast_navigate"
    assert first["config_error"] is None

    # Write invalid Pydantic field (port out of range 99999) and bump mtime
    broken_yaml = """
schema_version: 2
site:
  title: "BrokenTitle"
nodes:
  - name: "Bad Node"
    host: "127.0.0.1"
    port: 99999
    check_enabled: true
groups: []
"""
    test_settings.config_path.write_text(broken_yaml, encoding="utf-8")
    future_mtime = time.time() + 10
    os.utime(test_settings.config_path, (future_mtime, future_mtime))

    second = client.get("/api/status").json()
    # Retains previous valid config instead of crashing!
    assert second["site"]["title"] == "fast_navigate"
    assert second["config_error"] is not None
    assert "port" in second["config_error"]

    # Write broken YAML syntax and bump mtime again
    test_settings.config_path.write_text("site:\n  title: [unclosed", encoding="utf-8")
    os.utime(test_settings.config_path, (future_mtime + 10, future_mtime + 10))

    third = client.get("/api/status").json()
    assert third["site"]["title"] == "fast_navigate"
    assert third["config_error"] is not None
    assert "YAML" in third["config_error"]
