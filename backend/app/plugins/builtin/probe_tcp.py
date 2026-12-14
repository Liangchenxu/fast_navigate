"""Built-in pure async TCP handshake probe (never wakes sleeping HDDs)."""

from __future__ import annotations

import asyncio
import time
from typing import Any

from ...core.interfaces import BaseProbe, PluginMeta, ProbeResult


class TcpHandshakeProbe(BaseProbe):
    meta = PluginMeta(
        name="tcp",
        version="2.0.0",
        author="fast_navigate",
        description="纯异步 TCP 三次握手探测，建连即断，不发应用层请求，不唤醒休眠机械硬盘",
        kind="probe",
    )

    async def check(self, target: dict[str, Any], timeout: float) -> ProbeResult:
        host = str(target.get("host") or "").strip()
        raw_port = target.get("port")
        try:
            port = int(raw_port)
        except (TypeError, ValueError):
            return ProbeResult(status="offline", latency_ms=None, detail="invalid port")

        if not host or not (1 <= port <= 65535):
            return ProbeResult(status="offline", latency_ms=None, detail="invalid host/port")

        start = time.perf_counter()
        writer: asyncio.StreamWriter | None = None
        try:
            _, writer = await asyncio.wait_for(
                asyncio.open_connection(host=host, port=port),
                timeout=timeout,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 1)
            return ProbeResult(status="online", latency_ms=elapsed_ms)
        except (asyncio.TimeoutError, OSError, ValueError):
            return ProbeResult(status="offline", latency_ms=None)
        finally:
            if writer is not None:
                try:
                    writer.close()
                    await asyncio.wait_for(writer.wait_closed(), timeout=0.2)
                except Exception:
                    pass
