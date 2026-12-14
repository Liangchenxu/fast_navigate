"""Tests for plugin auto-discovery (builtin + external dir), widgets protocol, and /api/plugins."""

from __future__ import annotations

from pathlib import Path


def test_builtin_and_external_plugin_discovery_and_widgets(make_test_app, tmp_path: Path):
    ext_dir = tmp_path / "ext_plugins"
    ext_dir.mkdir(parents=True, exist_ok=True)

    # Drop an external widget plugin into PLUGINS_DIR
    (ext_dir / "custom_ping_widget.py").write_text(
        """
from backend.app.core.interfaces import BaseWidget, PluginContext, PluginMeta, WidgetPayload

class CustomExternalWidget(BaseWidget):
    meta = PluginMeta(
        name="ext_demo_widget",
        version="1.2.3",
        author="tester",
        description="External demo widget",
        kind="widget",
    )

    async def render(self, config, ctx: PluginContext):
        return WidgetPayload(
            id="ext_demo_widget",
            title="外部插件卡片",
            value="42",
            unit="ops",
            status="ok",
            subtitle="自动发现生效",
            icon="Zap",
        )
""",
        encoding="utf-8",
    )

    _, client, _ = make_test_app(plugins_dir=ext_dir)
    assert client.post("/api/auth/login", json={"password": "TestPass#2026"}).status_code == 200

    # Verify /api/plugins lists builtin + external plugins accurately
    plugins_res = client.get("/api/plugins")
    assert plugins_res.status_code == 200
    pdata = plugins_res.json()
    assert pdata["load_errors"] == []

    probe_names = {p["name"] for p in pdata["categories"]["probe"]}
    wallpaper_names = {p["name"] for p in pdata["categories"]["wallpaper"]}
    widget_map = {p["name"]: p for p in pdata["categories"]["widget"]}
    hook_names = {p["name"] for p in pdata["categories"]["hook"]}

    assert {"tcp", "http_head"}.issubset(probe_names)
    assert {"bing", "custom_url", "local_dir"}.issubset(wallpaper_names)
    assert {"gateway_runtime", "backup_status", "ext_demo_widget"}.issubset(widget_map.keys())
    assert widget_map["ext_demo_widget"]["source"] == "external"
    assert widget_map["gateway_runtime"]["source"] == "builtin"
    assert "webhook" in hook_names

    # Verify /api/widgets returns Server-Driven UI payloads for builtin + external widgets
    widgets_res = client.get("/api/widgets")
    assert widgets_res.status_code == 200
    widgets = {w["id"]: w for w in widgets_res.json()["widgets"]}
    assert "gateway_runtime" in widgets
    assert "backup_status" in widgets
    assert "ext_demo_widget" in widgets
    assert widgets["ext_demo_widget"]["value"] == "42"
    assert widgets["ext_demo_widget"]["unit"] == "ops"
