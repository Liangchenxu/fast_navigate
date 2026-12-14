"""Shared pytest fixtures for fast_navigate (FN) v2.0 test suite."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable

import pytest
from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.settings import Settings


@pytest.fixture
def sample_v2_yaml() -> str:
    return """
schema_version: 2
site:
  title: "fast_navigate"
  short_name: "FN"
  subtitle: "Test Panel"
  poll_interval: 0
  probe_timeout: 0.8
wallpaper:
  provider: "bing"
nodes: []
widgets:
  gateway_runtime:
    enabled: true
  backup_status:
    enabled: true
hooks:
  webhook:
    enabled: false
groups:
  - name: "Core"
    services:
      - name: "OMV"
        desc: "NAS Admin"
        icon: "HardDrive"
        ext_url: "https://omv.example.com"
        int_url: "http://192.168.1.10:8080"
"""


@pytest.fixture
def make_test_app(tmp_path: Path, sample_v2_yaml: str) -> Callable[..., tuple]:
    """Factory creating an isolated FastAPI app + TestClient with temp config/backups/plugins."""

    def _factory(
        config_text: str | None = None,
        password: str = "TestPass#2026",
        use_sha256: bool = False,
        backup_keep_count: int = 10,
        backup_auto_on_change: bool = True,
        backup_include_env: bool = False,
        plugins_dir: Path | None = None,
    ):
        cfg_file = tmp_path / "config.yaml"
        cfg_file.write_text(
            config_text if config_text is not None else sample_v2_yaml,
            encoding="utf-8",
        )
        env_file = tmp_path / ".env"
        env_file.write_text(f"PANEL_PASSWORD={password}\n", encoding="utf-8")

        backup_dir = tmp_path / "backups"
        ext_plugins_dir = plugins_dir or (tmp_path / "plugins")
        ext_plugins_dir.mkdir(parents=True, exist_ok=True)

        stored_pwd = (
            "sha256:" + hashlib.sha256(password.encode("utf-8")).hexdigest()
            if use_sha256
            else password
        )

        test_settings = Settings(
            panel_password=stored_pwd,
            secret_key="pytest_secret_key_fast_navigate_v2",
            port=3002,
            session_expire_days=30,
            cookie_secure=False,
            trust_proxy=True,
            config_path=cfg_file,
            example_config_path=cfg_file,
            env_file_path=env_file,
            static_dir=tmp_path / "static_empty",
            backup_dir=backup_dir,
            backup_keep_count=backup_keep_count,
            backup_auto_on_change=backup_auto_on_change,
            backup_include_env=backup_include_env,
            plugins_dir=ext_plugins_dir,
        )
        app = create_app(test_settings)
        client = TestClient(app)
        return app, client, test_settings

    return _factory
