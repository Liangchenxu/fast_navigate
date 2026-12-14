"""Tests for independent backup directory, pruning, auto-backup on change, and download security."""

from __future__ import annotations

import os
import tarfile
import time


def test_backup_run_pruning_auto_change_and_download(make_test_app):
    app, client, test_settings = make_test_app(
        backup_keep_count=2,
        backup_auto_on_change=True,
        backup_include_env=False,
    )
    backup_events: list[dict] = []

    async def on_event(name: str, payload: dict):
        if name == "on_backup_created":
            backup_events.append(payload)

    app.state.event_bus.subscribe(on_event)
    assert client.post("/api/auth/login", json={"password": "TestPass#2026"}).status_code == 200

    # Baseline load
    assert client.get("/api/status").status_code == 200

    # 1. Manual backup
    r1 = client.post("/api/backup/run")
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["ok"] is True and b1["included_env"] is False

    archive1 = test_settings.backup_dir / b1["filename"]
    assert archive1.is_file()
    assert (test_settings.backup_dir / "latest" / "config.yaml").is_file()
    assert not (test_settings.backup_dir / "latest" / ".env").exists()
    with tarfile.open(archive1, "r:gz") as tar:
        names = tar.getnames()
        assert "config.yaml" in names and "backup_meta.json" in names and ".env" not in names

    # 2. Modify config.yaml -> auto backup triggers
    test_settings.config_path.write_text(
        test_settings.config_path.read_text(encoding="utf-8") + "\n# auto backup trigger\n",
        encoding="utf-8",
    )
    future = time.time() + 10
    os.utime(test_settings.config_path, (future, future))
    assert client.get("/api/status").status_code == 200
    assert len(list(test_settings.backup_dir.glob("fn-backup-*.tar.gz"))) == 2
    assert "auto backup trigger" in (test_settings.backup_dir / "latest" / "config.yaml").read_text(encoding="utf-8")

    # 3. Third backup -> pruned to keep_count=2
    r3 = client.post("/api/backup/run")
    assert r3.status_code == 200
    assert r3.json()["kept_count"] == 2
    assert len(list(test_settings.backup_dir.glob("fn-backup-*.tar.gz"))) == 2

    # 4. Download endpoint returns config.yaml only, never .env
    dl = client.get("/api/backup/download")
    assert dl.status_code == 200
    assert "OMV" in dl.text and "PANEL_PASSWORD" not in dl.text

    time.sleep(0.05)
    assert len(backup_events) >= 2
