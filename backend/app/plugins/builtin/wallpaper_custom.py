"""Built-in custom URL / JSON API / Picsum wallpaper provider."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import httpx

from ...core.interfaces import BaseWallpaperProvider, PluginMeta, WallpaperResult

logger = logging.getLogger("fast_navigate.wallpaper.custom_url")

PICSUM_URL = "https://picsum.photos/1920/1080"


def _extract_json_field(data: Any, field_path: str) -> str | None:
    current = data
    for key in field_path.split("."):
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return None
    return current if isinstance(current, str) and current.strip() else None


class CustomUrlWallpaperProvider(BaseWallpaperProvider):
    meta = PluginMeta(
        name="custom_url",
        version="2.0.0",
        author="fast_navigate",
        description="自定义壁纸源（支持图片直链、JSON 图床 API 或 Picsum 随机图）",
        kind="wallpaper",
    )

    def __init__(self) -> None:
        self._cache_key: tuple[str, str, str, str] | None = None
        self._cached: WallpaperResult | None = None

    async def fetch(self, config: dict[str, Any]) -> WallpaperResult:
        today = datetime.now().strftime("%Y-%m-%d")
        custom_url = str(config.get("custom_url") or "").strip()
        mode = str(config.get("mode") or "").strip().lower()
        json_field = str(config.get("json_url_field") or "url").strip()

        key = (today, custom_url, mode, json_field)
        if self._cache_key == key and self._cached is not None and self._cached.ok:
            return self._cached

        try:
            # 1. Explicit Picsum or empty custom_url -> Picsum daily image
            if mode == "picsum" or not custom_url:
                target = custom_url or PICSUM_URL
                async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
                    resp = await client.get(target)
                    final_url = str(resp.url)
                res = WallpaperResult(
                    ok=True,
                    url=final_url,
                    title="Picsum 每日精选",
                    copyright="Photos by Lorem Picsum",
                    provider="custom_url",
                    date=today,
                )
                self._cache_key = key
                self._cached = res
                return res

            # 2. JSON API mode
            if mode == "custom_json" or config.get("json_url_field") not in (None, "", "url"):
                async with httpx.AsyncClient(timeout=4.0, follow_redirects=True) as client:
                    resp = await client.get(custom_url)
                    resp.raise_for_status()
                    data = resp.json()
                img_url = _extract_json_field(data, json_field)
                if not img_url:
                    raise ValueError(f"JSON 字段 '{json_field}' 不存在或为空")
                res = WallpaperResult(
                    ok=True,
                    url=img_url,
                    title=_extract_json_field(data, "title") or "自定义壁纸",
                    copyright=_extract_json_field(data, "copyright") or "",
                    provider="custom_url",
                    date=today,
                )
                self._cache_key = key
                self._cached = res
                return res

            # 3. Direct image URL
            res = WallpaperResult(
                ok=True,
                url=custom_url,
                title="自定义壁纸",
                copyright="",
                provider="custom_url",
                date=today,
            )
            self._cache_key = key
            self._cached = res
            return res
        except Exception as exc:
            logger.warning("Custom wallpaper fetch failed: %s", exc)
            return WallpaperResult(
                ok=False,
                url=None,
                provider="custom_url",
                date=today,
                fallback=True,
            )
