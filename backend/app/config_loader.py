"""Pydantic v2 validated YAML configuration engine with v1 compat and hot-reload resilience."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Callable

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

logger = logging.getLogger("fast_navigate.config")


class SiteConfigModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    title: str = Field(default="fast_navigate", min_length=1, max_length=80)
    short_name: str = Field(default="FN", min_length=1, max_length=12)
    subtitle: str = Field(default="Homelab 轻量导航与核心节点延迟监控", max_length=160)
    poll_interval: int = Field(default=0, ge=0, le=3600)
    probe_timeout: float = Field(default=1.5, ge=0.3, le=10.0)

    @field_validator("poll_interval", mode="before")
    @classmethod
    def normalize_poll_interval(cls, value: Any) -> int:
        if value is None or value == "":
            return 0
        parsed = int(value)
        if parsed <= 0:
            return 0
        return max(parsed, 5)


class WallpaperConfigModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    provider: str = Field(default="bing", min_length=1)
    custom_url: str = Field(default="")
    json_url_field: str = Field(default="url")
    local_dir: str = Field(default="./wallpapers")

    @field_validator("provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: Any) -> str:
        raw = str(value or "bing").strip().lower()
        # Smooth compatibility with v1 wallpaper provider names
        if raw in {"direct_url", "custom_json", "picsum"}:
            return "custom_url"
        return raw or "bing"


class NodeConfigModel(BaseModel):
    model_config = ConfigDict(extra="allow")

    name: str = Field(min_length=1, max_length=64)
    host: str = Field(default="")
    port: int | None = Field(default=None, ge=1, le=65535)
    url: str = Field(default="")
    probe: str = Field(default="tcp", min_length=1)
    check_enabled: bool = Field(default=True)

    @model_validator(mode="after")
    def validate_probe_target(self) -> "NodeConfigModel":
        if not self.check_enabled:
            return self
        probe_name = self.probe.strip().lower()
        if probe_name == "tcp":
            if not self.host.strip() or self.port is None:
                raise ValueError("TCP 探测节点必须同时填写 host 和 port (1-65535)")
        elif probe_name == "http_head":
            if not self.url.strip() and not self.host.strip():
                raise ValueError("http_head 探测节点必须填写 url 或 host")
        return self


class ServiceConfigModel(BaseModel):
    # Safely ignore legacy v1 check_host / check_port / check_enabled fields
    model_config = ConfigDict(extra="ignore")

    name: str = Field(min_length=1, max_length=80)
    desc: str = Field(default="", max_length=240)
    icon: str = Field(default="Globe", min_length=1, max_length=64)
    ext_url: str = Field(default="")
    int_url: str = Field(default="")


class GroupConfigModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str = Field(default="未分组", min_length=1, max_length=64)
    services: list[ServiceConfigModel] = Field(default_factory=list)


class AppConfigModel(BaseModel):
    model_config = ConfigDict(extra="ignore")

    schema_version: int = Field(default=2, ge=1, le=2)
    site: SiteConfigModel = Field(default_factory=SiteConfigModel)
    wallpaper: WallpaperConfigModel = Field(default_factory=WallpaperConfigModel)
    nodes: list[NodeConfigModel] = Field(default_factory=list)
    groups: list[GroupConfigModel] = Field(default_factory=list)
    widgets: dict[str, dict[str, Any]] = Field(default_factory=dict)
    hooks: dict[str, dict[str, Any]] = Field(default_factory=dict)
    using_example: bool = Field(default=False)


def _format_validation_error(exc: ValidationError) -> str:
    parts: list[str] = []
    for err in exc.errors()[:3]:
        loc = ".".join(str(x) for x in err.get("loc", ())) or "root"
        msg = err.get("msg", "校验失败")
        parts.append(f"{loc}: {msg}")
    suffix = " ..." if len(exc.errors()) > 3 else ""
    return "配置字段校验失败 -> " + "；".join(parts) + suffix


def _normalize_legacy_raw(raw: dict[str, Any]) -> dict[str, Any]:
    """Smoothly upgrade v1 configs (no schema_version) to v2 structure."""
    data = dict(raw)
    if "schema_version" not in data:
        data["schema_version"] = 2

    # Preserve original v1 wallpaper mode hints for custom_url provider
    wp = data.get("wallpaper")
    if isinstance(wp, dict):
        wp_copy = dict(wp)
        orig_provider = str(wp_copy.get("provider") or "bing").strip().lower()
        if orig_provider in {"direct_url", "custom_json", "picsum"}:
            wp_copy.setdefault("mode", orig_provider)
            wp_copy["provider"] = "custom_url"
        data["wallpaper"] = wp_copy

    return data


def parse_config_dict(raw: dict[str, Any], using_example: bool = False) -> AppConfigModel:
    normalized = _normalize_legacy_raw(raw)
    normalized["using_example"] = using_example
    return AppConfigModel.model_validate(normalized)


class ConfigLoader:
    """
    Loads YAML config with Pydantic v2 validation and mtime-based hot reload.
    If a reload fails (YAML syntax or schema error), retains the last valid config
    and records a precise human-readable error message instead of crashing.
    """

    def __init__(
        self,
        primary_path: Path,
        example_path: Path,
        on_primary_change: Callable[[Path], None] | None = None,
    ) -> None:
        self._primary_path = primary_path
        self._example_path = example_path
        self._on_primary_change = on_primary_change
        self._cached_path: Path | None = None
        self._cached_mtime: float | None = None
        self._cached_config: AppConfigModel | None = None
        self._last_error: str | None = None
        self._last_error_mtime: float | None = None

    @property
    def last_error(self) -> str | None:
        return self._last_error

    def _resolve_active_path(self) -> tuple[Path | None, bool]:
        if self._primary_path.is_file():
            return self._primary_path, False
        if self._example_path.is_file():
            return self._example_path, True
        return None, False

    def get_config(self) -> AppConfigModel:
        active_path, using_example = self._resolve_active_path()
        if active_path is None:
            self._last_error = None
            return AppConfigModel(using_example=True)

        try:
            mtime = active_path.stat().st_mtime
        except OSError as exc:
            self._last_error = f"无法读取配置文件状态：{exc}"
            return self._cached_config or AppConfigModel(using_example=using_example)

        # Already up-to-date (either valid cache or same broken file mtime)
        if self._cached_path == active_path and self._cached_mtime == mtime and self._cached_config is not None:
            return self._cached_config
        if self._last_error is not None and self._last_error_mtime == mtime and self._cached_config is not None:
            return self._cached_config

        had_previous = self._cached_config is not None

        try:
            with active_path.open("r", encoding="utf-8") as fp:
                raw = yaml.safe_load(fp)
            if raw is None:
                raw = {}
            if not isinstance(raw, dict):
                raise ValueError("配置文件根节点必须是 YAML 映射（key: value）")

            parsed = parse_config_dict(raw, using_example=using_example)
            self._cached_path = active_path
            self._cached_mtime = mtime
            self._cached_config = parsed
            self._last_error = None
            self._last_error_mtime = None
            logger.info(
                "Loaded configuration from %s (schema_v%d, example=%s)",
                active_path,
                parsed.schema_version,
                using_example,
            )

            if not using_example and had_previous and self._on_primary_change is not None:
                try:
                    self._on_primary_change(active_path)
                except Exception as hook_exc:
                    logger.warning("Auto-backup hook failed: %s", hook_exc)

            return parsed
        except yaml.YAMLError as exc:
            err_msg = f"YAML 语法错误：{str(exc).splitlines()[0]}"
            logger.error("Config reload failed (%s): %s", active_path, err_msg)
            self._last_error = err_msg
            self._last_error_mtime = mtime
        except ValidationError as exc:
            err_msg = _format_validation_error(exc)
            logger.error("Config validation failed (%s): %s", active_path, err_msg)
            self._last_error = err_msg
            self._last_error_mtime = mtime
        except Exception as exc:
            err_msg = f"配置加载失败：{exc}"
            logger.error("Config reload failed (%s): %s", active_path, err_msg)
            self._last_error = err_msg
            self._last_error_mtime = mtime

        if self._cached_config is not None:
            return self._cached_config
        return AppConfigModel(using_example=using_example)
