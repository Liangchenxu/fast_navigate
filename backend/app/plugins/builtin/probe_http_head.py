"""Built-in optional lightweight HTTP HEAD status code probe."""

from __future__ import annotations

import time
from typing import Any

import httpx

from ...core.interfaces import BaseProbe, PluginMeta, ProbeResult


class HttpHeadProbe(BaseProbe):
    meta = PluginMeta(
        name="http_head",
        version="2.0.0",
        author="fast_navigate",
        description="可选的轻量 HTTP HEAD 状态码探测（2xx/3xx/401/403 视为在线）",
        kind="probe",
    )

    async def check(self, target: dict[str, Any], timeout: float) -> ProbeResult:
        url = str(target.get("url") or "").strip()
        if not url:
            host = str(target.get("host") or "").strip()
            port = target.get("port")
            if not host:
                return ProbeResult(status="offline", latency_ms=None, detail="missing url/host")
            scheme = "https" if str(port) == "443" else "http"
            url = f"{scheme}://{host}:{port}" if port else f"{scheme}://{host}"

        start = time.perf_counter()
        try:
            async with httpx.AsyncClient(
                timeout=timeout,
                follow_redirects=False,
                verify=False,
            ) as client:
                resp = await client.head(url)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 1)
            if resp.status_code < 500:
                return ProbeResult(
                    status="online",
                    latency_ms=elapsed_ms,
                    detail=f"HTTP {resp.status_code}",
                )
            return ProbeResult(
                status="offline",
                latency_ms=elapsed_ms,
                detail=f"HTTP {resp.status_code}",
            )
        except Exception as exc:
            return ProbeResult(status="offline", latency_ms=None, detail=str(exc))
