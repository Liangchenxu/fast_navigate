# fast_navigate (FN) 插件开发指南

**fast_navigate (FN) v2.0** 内置标准插件自动发现引擎（`PluginManager`），支持同时加载内置插件与外部挂载目录（默认 `./plugins`，Docker 容器内为 `/app/plugins`）。

开发者只需在外部插件目录放入一个 `.py` 文件并重启服务，即可扩展核心能力，**无需修改 FN 核心源码或重新构建 Docker 镜像**。

---

## 快速概览：4 大标准接口

所有插件均需声明 `meta = PluginMeta(name, version, author, description, kind)`，并继承对应抽象基类（位于 `backend.app.core.interfaces`）：

| 接口基类 | `kind` 值 | 能力说明 | 渲染/触发方式 |
| :--- | :--- | :--- | :--- |
| `BaseProbe` | `"probe"` | 核心节点连通性与延迟探测协议 | 在 `config.yaml` 的 `nodes[].probe` 指定插件名 |
| `BaseWallpaperProvider` | `"wallpaper"` | 每日/动态壁纸来源 | 在 `config.yaml` 的 `wallpaper.provider` 指定插件名 |
| `BaseWidget` | `"widget"` | **服务端驱动小组件（SDUI）** | 前端自动从 `/api/widgets` 渲染毛玻璃微卡片，零前端代码 |
| `BaseHook` | `"hook"` | **异步生命周期事件钩子** | `EventBus` 非阻塞分发核心事件 |

> 提示：外部插件请直接放在 `./plugins/` 根目录（`./plugins/examples/` 目录不会被自动加载，仅作模板参考）。文件名以 `_` 开头的 `.py` 文件也会被跳过。

---

## 1. 探测插件 (`BaseProbe`)

适用于扩展自定义协议（如 UDP、MQTT、游戏服务器查询或带 WOL 唤醒检查的探针）。

```python
# ./plugins/my_probe.py
from __future__ import annotations

import asyncio
import time
from typing import Any

from backend.app.core.interfaces import BaseProbe, PluginMeta, ProbeResult


class MyCustomProbe(BaseProbe):
    meta = PluginMeta(
        name="my_probe",
        version="1.0.0",
        author="your-name",
        description="自定义 TCP 协议探测插件示例",
        kind="probe",
    )

    async def check(self, target: dict[str, Any], timeout: float) -> ProbeResult:
        host = str(target.get("host") or "").strip()
        port = int(target.get("port") or 0)
        start = time.perf_counter()
        writer = None
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host, port),
                timeout=timeout,
            )
            ms = round((time.perf_counter() - start) * 1000.0, 1)
            return ProbeResult(status="online", latency_ms=ms)
        except Exception as exc:
            return ProbeResult(status="offline", latency_ms=None, detail=str(exc))
        finally:
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except Exception:
                    pass
```

在 `config/config.yaml` 中启用：

```yaml
nodes:
  - name: "自定义节点"
    host: "192.168.1.10"
    port: 8080
    probe: "my_probe"
    check_enabled: true
```

---

## 2. 壁纸源插件 (`BaseWallpaperProvider`)

```python
# ./plugins/my_wallpaper.py
from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.core.interfaces import BaseWallpaperProvider, PluginMeta, WallpaperResult


class MyWallpaperProvider(BaseWallpaperProvider):
    meta = PluginMeta(
        name="my_wallpaper",
        version="1.0.0",
        author="your-name",
        description="自定义每日壁纸源示例",
        kind="wallpaper",
    )

    async def fetch(self, config: dict[str, Any]) -> WallpaperResult:
        return WallpaperResult(
            ok=True,
            url="https://example.com/daily-wallpaper.jpg",
            title="今日壁纸",
            copyright="My Collection",
            provider="my_wallpaper",
            date=datetime.now().strftime("%Y-%m-%d"),
        )
```

在 `config/config.yaml` 中切换：

```yaml
wallpaper:
  provider: "my_wallpaper"
```

---

## 3. 服务端驱动小组件 (`BaseWidget` · Server-Driven UI)

**最大亮点**：只需返回标准 `WidgetPayload`，前端即可自动在顶部遥测栏下方以毛玻璃微卡片形式渲染，支持自定义 Lucide 图标、状态指示灯（`ok | warn | error | neutral`）与可选跳转链接，**无需修改任何一行前端代码**。

```python
# ./plugins/my_widget.py
from __future__ import annotations

from datetime import datetime
from typing import Any

from backend.app.core.interfaces import (
    BaseWidget,
    PluginContext,
    PluginMeta,
    WidgetPayload,
)


class ServerClockWidget(BaseWidget):
    meta = PluginMeta(
        name="server_clock",
        version="1.0.0",
        author="your-name",
        description="显示服务器当前时间与日期",
        kind="widget",
    )

    async def render(
        self, config: dict[str, Any], ctx: PluginContext
    ) -> WidgetPayload | None:
        now = datetime.now()
        return WidgetPayload(
            id="server_clock",
            title=str(config.get("title") or "服务器时间"),
            value=now.strftime("%H:%M"),
            unit=None,
            status="ok",
            subtitle=now.strftime("%Y-%m-%d"),
            icon="Calendar",
            href=None,
        )
```

可在 `config/config.yaml` 中配置开关或透传自定义参数：

```yaml
widgets:
  server_clock:
    enabled: true
    title: "网关本地时间"
```

---

## 4. 异步生命周期钩子 (`BaseHook` · EventBus)

当前内置分发以下核心事件（非阻塞异步执行，不影响主请求响应速度）：

- `on_node_offline`：核心节点从在线变为离线
- `on_node_recovered`：核心节点从离线恢复在线
- `on_auth_locked`：触发单 IP 防爆破锁定
- `on_backup_created`：配置备份完成

```python
# ./plugins/my_hook.py
from __future__ import annotations

import logging
from typing import Any

from backend.app.core.interfaces import BaseHook, PluginContext, PluginMeta

logger = logging.getLogger("fast_navigate.plugin.my_hook")


class MyAlertHook(BaseHook):
    meta = PluginMeta(
        name="my_alert_hook",
        version="1.0.0",
        author="your-name",
        description="监听节点状态与备份事件并记录审计日志",
        kind="hook",
    )

    async def handle(
        self,
        event_name: str,
        payload: dict[str, Any],
        config: dict[str, Any],
        ctx: PluginContext,
    ) -> None:
        if config.get("enabled") is False:
            return
        logger.info("[MyAlertHook] %s -> %s", event_name, payload)
```

---

## 调试与验证

1. 重启 FN 后，点击顶部栏 **「插件」** 按钮（或请求 `GET /api/plugins`），确认你的外部插件出现在对应分类中，且来源标记为 **`外部`**。
2. 如果外部插件存在语法错误或导入异常，FN 会安全跳过该文件并将具体错误信息展示在「插件与扩展」弹窗顶部，不会导致主服务崩溃。
