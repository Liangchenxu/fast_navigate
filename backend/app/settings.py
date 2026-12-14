"""Application environment settings loaded from .env and process env."""

from __future__ import annotations

import logging
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger("fast_navigate.settings")

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int, minimum: int = 1) -> int:
    if value is None or not value.strip():
        return default
    try:
        parsed = int(value.strip())
        return max(parsed, minimum)
    except ValueError:
        return default


def _resolve_path(raw: str, default_rel: str) -> Path:
    val = (raw or "").strip() or default_rel
    p = Path(val)
    if not p.is_absolute():
        p = (PROJECT_ROOT / p).resolve()
    return p


@dataclass(frozen=True)
class Settings:
    panel_password: str
    secret_key: str
    port: int
    session_expire_days: int
    cookie_secure: bool
    trust_proxy: bool
    config_path: Path
    example_config_path: Path
    env_file_path: Path
    static_dir: Path
    backup_dir: Path
    backup_keep_count: int
    backup_auto_on_change: bool
    backup_include_env: bool
    plugins_dir: Path
    max_login_attempts: int = 5
    lockout_seconds: int = 300


def load_settings() -> Settings:
    env_file = (PROJECT_ROOT / ".env").resolve()
    if env_file.is_file():
        load_dotenv(env_file, override=False)

    panel_password = os.getenv("PANEL_PASSWORD", "").strip()
    if not panel_password:
        logger.warning(
            "PANEL_PASSWORD is not set! Login will be rejected until PANEL_PASSWORD is configured in .env."
        )

    secret_key = os.getenv("SECRET_KEY", "").strip()
    if not secret_key or secret_key == "replace_with_a_long_random_secret_key":
        secret_key = secrets.token_hex(32)
        logger.warning(
            "SECRET_KEY is not configured or uses default placeholder; generated an ephemeral key. "
            "Set SECRET_KEY in .env to keep sessions valid across restarts."
        )

    config_path = _resolve_path(os.getenv("CONFIG_PATH", ""), "config/config.yaml")
    example_config_path = (PROJECT_ROOT / "config" / "config.example.yaml").resolve()
    backup_dir = _resolve_path(os.getenv("BACKUP_DIR", ""), "backups")
    plugins_dir = _resolve_path(os.getenv("PLUGINS_DIR", ""), "plugins")

    raw_static = os.getenv("STATIC_DIR", "").strip()
    if raw_static:
        static_dir = Path(raw_static).resolve()
    else:
        prod_static = (PROJECT_ROOT / "static").resolve()
        dev_dist = (PROJECT_ROOT / "frontend" / "dist").resolve()
        static_dir = prod_static if prod_static.is_dir() else dev_dist

    return Settings(
        panel_password=panel_password,
        secret_key=secret_key,
        port=_parse_int(os.getenv("PORT"), default=3002, minimum=1),
        session_expire_days=_parse_int(os.getenv("SESSION_EXPIRE_DAYS"), default=30, minimum=1),
        cookie_secure=_parse_bool(os.getenv("COOKIE_SECURE"), default=False),
        trust_proxy=_parse_bool(os.getenv("TRUST_PROXY"), default=False),
        config_path=config_path,
        example_config_path=example_config_path,
        env_file_path=env_file,
        static_dir=static_dir,
        backup_dir=backup_dir,
        backup_keep_count=_parse_int(os.getenv("BACKUP_KEEP_COUNT"), default=10, minimum=1),
        backup_auto_on_change=_parse_bool(os.getenv("BACKUP_AUTO_ON_CHANGE"), default=True),
        backup_include_env=_parse_bool(os.getenv("BACKUP_INCLUDE_ENV"), default=False),
        plugins_dir=plugins_dir,
    )


settings = load_settings()
