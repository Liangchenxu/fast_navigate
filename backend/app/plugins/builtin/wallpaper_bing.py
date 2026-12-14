"""Built-in Bing Daily Wallpaper provider (cached per calendar day)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

import httpx

from ...core.interfaces import BaseWallpaperProvider, PluginMeta, WallpaperResult

logger = logging.getLogger("fast_navigate.wallpaper.bing")

BING_DAILY_API = (
    "https://cn.bing.com/HPImageArchive.aspx?format=js&idx=0&n=1&mkt=zh-CN"
)
BING_HOST = "https://cn.bing.com"


class BingWallpaperProvider(BaseWallpaperProvider):
    meta = PluginMeta(
        name="bing",
        version="2.0.0",
        author="fast_navigate",
        description="必应每日一图壁纸源（与 Edge 同源，按自然日缓存，国内访问稳定）",
        kind="wallpaper",
    )

    def __init__(self) -> None:
        self._cache_key: tuple[str, str] | None = None
        self._cached: WallpaperResult | None = None
        self._lock = asyncio.Lock()

    async def fetch(self, config: dict[str, Any]) -> WallpaperResult:
        today = datetime.now().strftime("%Y-%m-%d")
        api_url = str(config.get("custom_url") or "").strip() or BING_DAILY_API
        key = (today, api_url)

        if self._cache_key == key and self._cached is not None and self._cached.ok:
            return self._cached

        async with self._lock:
            if self._cache_key == key and self._cached is not None and self._cached.ok:
                return self._cached
            try:
                async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
                    resp = await client.get(
                        api_url,
                        headers={"User-Agent": "Mozilla/5.0 (compatible; fast_navigate/2.0)"},
                    )
                    resp.raise_for_status()
                    data = resp.json()

                images = data.get("images") if isinstance(data, dict) else None
                if not images or not isinstance(images, list) or not isinstance(images[0], dict):
                    raise ValueError("Unexpected Bing API response")

                item = images[0]
                raw_url = str(item.get("url") or "").strip()
                if not raw_url:
                    raise ValueError("Empty Bing image url")

                full_url = (
                    raw_url
                    if raw_url.startswith(("http://", "https://"))
                    else f"{BING_HOST}{raw_url}"
                )
                result = WallpaperResult(
                    ok=True,
                    url=full_url,
                    title=str(item.get("title") or "必应每日一图").strip(),
                    copyright=str(item.get("copyright") or "").strip(),
                    provider="bing",
                    date=today,
                    fallback=False,
                )
                self._cache_key = key
                self._cached = result
                return result
            except Exception as exc:
                logger.warning("Bing daily wallpaper fetch failed: %s", exc)
                return WallpaperResult(
                    ok=False,
                    url=None,
                    provider="bing",
                    date=today,
                    fallback=True,
                )
