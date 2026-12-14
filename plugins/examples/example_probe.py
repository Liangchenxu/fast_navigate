"""
fast_navigate (FN) 自定义探测插件示例（BaseProbe）
================================================
使用方式：
1. 将本文件复制到你的外部插件目录（默认 ./plugins/，Docker 挂载为 /app/plugins/）。
2. 重启 FN 服务，插件管理器将自动发现并注册本插件。
3. 在 config/config.yaml 的 nodes 中通过 `probe: "udp_dns_example"` 显式引用。

适用场景：扩展自定义协议探测（如 UDP、ICMP、MQTT、Minecraft 协议或带唤醒逻辑的节点探测）。
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from backend.app.core.interfaces import BaseProbe, PluginMeta, ProbeResult


class ExampleCustomProbe(BaseProbe):
    meta = PluginMeta(
        name="example_tcp_banner",
        version="1.0.0",
        author="community",
        description="示例自定义探测插件：演示如何继承 BaseProbe 实现协议级健康检查",
        kind="probe",
    )

    async def check(self, target: dict[str, Any], timeout: float) -> ProbeResult:
        host = str(target.get("host") or "").strip()
        port = target.get("port")
        if not host or not port:
            return ProbeResult(status="offline", latency_ms=None, detail="缺少 host 或 port")

        start = time.perf_counter()
        writer: asyncio.StreamWriter | None = None
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host, int(port)),
                timeout=timeout,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 1)
            return ProbeResult(status="online", latency_ms=elapsed_ms, detail="example ok")
        except Exception as exc:
            return ProbeResult(status="offline", latency_ms=None, detail=str(exc))
        finally:
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except Exception:
                    pass
