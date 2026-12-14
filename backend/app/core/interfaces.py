"""Standard plugin interfaces and data protocols for fast_navigate (FN) v2.0."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

PluginKind = Literal["probe", "wallpaper", "widget", "hook"]
WidgetStatus = Literal["ok", "warn", "error", "neutral"]


@dataclass(frozen=True)
class PluginMeta:
    """Standard metadata declared by every FN plugin."""

    name: str
    version: str
    author: str
    description: str
    kind: PluginKind


@dataclass(frozen=True)
class ProbeResult:
    """Unified result returned by BaseProbe implementations."""

    status: Literal["online", "offline", "disabled"]
    latency_ms: float | None = None
    detail: str = ""


@dataclass(frozen=True)
class WallpaperResult:
    """Unified result returned by BaseWallpaperProvider implementations."""

    ok: bool
    url: str | None
    title: str = ""
    copyright: str = ""
    provider: str = ""
    date: str = ""
    fallback: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "url": self.url,
            "title": self.title,
            "copyright": self.copyright,
            "provider": self.provider,
            "date": self.date,
            "fallback": self.fallback,
        }


@dataclass(frozen=True)
class WidgetPayload:
    """Server-Driven UI payload rendered automatically by the FN frontend."""

    id: str
    title: str
    value: str
    unit: str | None = None
    status: WidgetStatus = "neutral"
    subtitle: str | None = None
    icon: str = "Activity"
    href: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "value": self.value,
            "unit": self.unit,
            "status": self.status,
            "subtitle": self.subtitle,
            "icon": self.icon,
            "href": self.href,
        }


@dataclass
class PluginContext:
    """Shared runtime context passed to widgets and hooks."""

    started_at: float
    settings: Any
    backup_manager: Any
    plugin_manager: Any
    extra: dict[str, Any] = field(default_factory=dict)


class BaseProbe(ABC):
    """Interface for core node reachability and latency probes."""

    meta: PluginMeta

    @abstractmethod
    async def check(self, target: dict[str, Any], timeout: float) -> ProbeResult:
        """Probe target node and return ProbeResult."""


class BaseWallpaperProvider(ABC):
    """Interface for daily/dynamic wallpaper providers."""

    meta: PluginMeta

    @abstractmethod
    async def fetch(self, config: dict[str, Any]) -> WallpaperResult:
        """Fetch wallpaper metadata & URL."""


class BaseWidget(ABC):
    """Interface for Server-Driven UI dashboard widgets."""

    meta: PluginMeta

    @abstractmethod
    async def render(
        self, config: dict[str, Any], ctx: PluginContext
    ) -> WidgetPayload | None:
        """Return a WidgetPayload to render on the dashboard, or None to skip."""


class BaseHook(ABC):
    """Interface for asynchronous lifecycle event hooks."""

    meta: PluginMeta

    @abstractmethod
    async def handle(
        self,
        event_name: str,
        payload: dict[str, Any],
        config: dict[str, Any],
        ctx: PluginContext,
    ) -> None:
        """Handle a dispatched event asynchronously without blocking core flows."""
