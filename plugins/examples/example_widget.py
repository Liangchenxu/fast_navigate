"""
fast_navigate (FN) 服务端驱动小组件示例（BaseWidget — Server-Driven UI）
===================================================================
使用方式：
1. 将本文件复制到外部插件目录（默认 ./plugins/）。
2. 重启 FN，前端会自动调用 /api/widgets 并在顶部遥测栏下方渲染该毛玻璃微卡片，
   完全不需要修改任何一行前端 React 代码！
3. 可在 config/config.yaml 的 widgets 段下配置开关与自定义参数：
   widgets:
     example_clock:
       enabled: true
       title: "服务器本地时间"
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.core.interfaces import (
    BaseWidget,
    PluginContext,
    PluginMeta,
    WidgetPayload,
)


class ExampleServerClockWidget(BaseWidget):
    meta = PluginMeta(
        name="example_clock",
        version="1.0.0",
        author="community",
        description="示例小组件：展示服务端当前日期与时间（Server-Driven UI 演示）",
        kind="widget",
    )

    async def render(
        self, config: dict[str, Any], ctx: PluginContext
    ) -> WidgetPayload | None:
        now = datetime.now()
        return WidgetPayload(
            id="example_clock",
            title=str(config.get("title") or "网关本地时间"),
            value=now.strftime("%H:%M"),
            unit=None,
            status="neutral",
            subtitle=now.strftime("%Y-%m-%d %A"),
            icon="Calendar",
            href=None,
        )
