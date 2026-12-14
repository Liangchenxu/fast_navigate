"""Built-in local directory daily rotating wallpaper provider."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from ...core.interfaces import BaseWallpaperProvider, PluginMeta, WallpaperResult
from ...settings import PROJECT_ROOT

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".avif"}


def resolve_local_wallpaper_dir(raw_dir: str) -> Path:
    val = (raw_dir or "").strip() or "./wallpapers"
    p = Path(val)
    if not p.is_absolute():
        p = (PROJECT_ROOT / p).resolve()
    return p


class LocalDirWallpaperProvider(BaseWallpaperProvider):
    meta = PluginMeta(
        name="local_dir",
        version="2.0.0",
        author="fast_navigate",
        description="从挂载的本地图片目录按自然日轮换选取壁纸（纯离线可用）",
        kind="wallpaper",
    )

    async def fetch(self, config: dict[str, Any]) -> WallpaperResult:
        today = datetime.now().strftime("%Y-%m-%d")
        target_dir = resolve_local_wallpaper_dir(str(config.get("local_dir") or "./wallpapers"))

        if not target_dir.is_dir():
            return WallpaperResult(
                ok=False,
                url=None,
                provider="local_dir",
                date=today,
                fallback=True,
            )

        images = sorted(
            p
            for p in target_dir.iterdir()
            if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
        )
        if not images:
            return WallpaperResult(
                ok=False,
                url=None,
                provider="local_dir",
                date=today,
                fallback=True,
            )

        day_index = datetime.now().timetuple().tm_yday % len(images)
        chosen = images[day_index]
        return WallpaperResult(
            ok=True,
            url=f"/api/wallpaper/local/{quote(chosen.name)}",
            title=chosen.stem,
            copyright=f"本地壁纸 ({day_index + 1}/{len(images)})",
            provider="local_dir",
            date=today,
            fallback=False,
        )
