"""Built-in backup_status widget (shows latest backup timestamp & archive count)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ...core.interfaces import BaseWidget, PluginContext, PluginMeta, WidgetPayload


class BackupStatusWidget(BaseWidget):
    meta = PluginMeta(
        name="backup_status",
        version="2.0.0",
        author="fast_navigate",
        description="展示独立备份目录最近一次备份时间与当前保留归档数量",
        kind="widget",
    )

    async def render(
        self, config: dict[str, Any], ctx: PluginContext
    ) -> WidgetPayload | None:
        bm = ctx.backup_manager
        if bm is None:
            return None

        stats = bm.get_stats()
        count = stats["archive_count"]
        latest_ts = stats["latest_mtime"]

        if count == 0 or latest_ts is None:
            return WidgetPayload(
                id="backup_status",
                title=str(config.get("title") or "配置备份状态"),
                value="暂无归档",
                unit=None,
                status="warn",
                subtitle="点击顶部「备份」可立即归档",
                icon="Archive",
                href=None,
            )

        dt_str = datetime.fromtimestamp(latest_ts).strftime("%m-%d %H:%M")
        return WidgetPayload(
            id="backup_status",
            title=str(config.get("title") or "配置备份状态"),
            value=str(count),
            unit="份归档",
            status="ok",
            subtitle=f"最近备份 {dt_str}",
            icon="Archive",
            href=None,
        )
