"""Daily wallpaper proxy with per-day caching and graceful fallback."""

from __future__ import annotations

import asyncio
import json
import logging
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .config_loader import WallpaperConfig

logger = logging.getLogger("fast_navigate.wallpaper")

BING_DAILY_API = (
    "https://cn.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=zh-CN"
)
BING_HOST = "https://cn.bing.com"
PICSUM_URL = "https://picsum.photos/1920/1080"
REQUEST_TIMEOUT_SEC = 4.0


@dataclass(frozen=True)
class WallpaperResult:
    ok: bool
    url: str | None
    title: str
    copyright: str
    provider: str
    date: str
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


def _extract_json_field(data: Any, field_path: str) -> str | None:
    current = data
    for key in field_path.split("."):
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return None
    return current if isinstance(current, str) and current.strip() else None


def _fetch_url_json(url: str) -> Any:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; fast_navigate/1.1)",
            "Accept": "application/json, text/plain, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw)


def _resolve_picsum_url(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; fast_navigate/1.1)"},
    )
    with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_SEC) as resp:
        return resp.geturl()


def _fetch_sync(cfg: WallpaperConfig, today: str) -> WallpaperResult:
    provider = (cfg.provider or "bing").strip().lower()

    if provider == "direct_url" and cfg.custom_url:
        return WallpaperResult(
            ok=True,
            url=cfg.custom_url,
            title="自定义每日壁纸",
            copyright="",
            provider="direct_url",
            date=today,
            fallback=False,
        )

    if provider == "picsum":
        target = cfg.custom_url or PICSUM_URL
        resolved = _resolve_picsum_url(target)
        return WallpaperResult(
            ok=True,
            url=resolved,
            title="Picsum 每日精选",
            copyright="Photos by Lorem Picsum",
            provider="picsum",
            date=today,
            fallback=False,
        )

    if provider == "custom_json" and cfg.custom_url:
        data = _fetch_url_json(cfg.custom_url)
        img_url = _extract_json_field(data, cfg.json_url_field or "url")
        if not img_url:
            raise ValueError(f"Field '{cfg.json_url_field}' not found in custom JSON response")
        title = _extract_json_field(data, "title") or "每日壁纸"
        copyright_text = _extract_json_field(data, "copyright") or ""
        return WallpaperResult(
            ok=True,
            url=img_url,
            title=title,
            copyright=copyright_text,
            provider="custom_json",
            date=today,
            fallback=False,
        )

    # Default: Bing Daily Wallpaper (same source as Microsoft Edge)
    data = _fetch_url_json(cfg.custom_url or BING_DAILY_API)
    images = data.get("images") if isinstance(data, dict) else None
    if not images or not isinstance(images, list) or not isinstance(images[0], dict):
        raise ValueError("Unexpected Bing API response format")

    item = images[0]
    raw_url = str(item.get("url") or "").strip()
    if not raw_url:
        raise ValueError("Empty image url from Bing API")

    full_url = raw_url if raw_url.startswith(("http://", "https://")) else f"{BING_HOST}{raw_url}"
    title = str(item.get("title") or "必应每日一图").strip()
    copyright_text = str(item.get("copyright") or "").strip()

    return WallpaperResult(
        ok=True,
        url=full_url,
        title=title,
        copyright=copyright_text,
        provider="bing",
        date=today,
        fallback=False,
    )


class DailyWallpaperService:
    """Caches daily wallpaper per calendar date + provider config."""

    def __init__(self) -> None:
        self._cache_key: tuple[str, str, str, str] | None = None
        self._cached_result: WallpaperResult | None = None
        self._lock = asyncio.Lock()

    async def get_daily(self, cfg: WallpaperConfig) -> WallpaperResult:
        today = datetime.now().strftime("%Y-%m-%d")
        key = (today, cfg.provider, cfg.custom_url, cfg.json_url_field)

        if self._cache_key == key and self._cached_result is not None and self._cached_result.ok:
            return self._cached_result

        async with self._lock:
            if self._cache_key == key and self._cached_result is not None and self._cached_result.ok:
                return self._cached_result

            try:
                result = await asyncio.to_thread(_fetch_sync, cfg, today)
                self._cache_key = key
                self._cached_result = result
                logger.info("Cached daily wallpaper (%s) for %s", result.provider, today)
                return result
            except Exception as exc:
                logger.warning("Failed to fetch daily wallpaper (%s): %s", cfg.provider, exc)
                # Graceful fallback — do not poison cache permanently so next request can retry
                return WallpaperResult(
                    ok=False,
                    url=None,
                    title="",
                    copyright="",
                    provider=cfg.provider,
                    date=today,
                    fallback=True,
                )
