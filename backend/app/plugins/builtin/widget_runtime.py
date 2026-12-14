"""Built-in gateway_runtime widget (uptime, process RAM, loaded plugins — zero disk spin-up)."""

from __future__ import annotations

import os
import sys
import time
from typing import Any

from ...core.interfaces import BaseWidget, PluginContext, PluginMeta, WidgetPayload


def _get_process_memory_mb() -> float | None:
    """Cross-platform zero-dependency process RSS memory in MB."""
    try:
        if sys.platform == "win32":
            import ctypes
            from ctypes import wintypes

            class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
                _fields_ = [
                    ("cb", wintypes.DWORD),
                    ("PageFaultCount", wintypes.DWORD),
                    ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t),
                ]

            counters = PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            get_curr = ctypes.windll.kernel32.GetCurrentProcess
            get_curr.restype = wintypes.HANDLE
            get_mem = ctypes.windll.psapi.GetProcessMemoryInfo
            get_mem.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
            get_mem.restype = wintypes.BOOL
            handle = get_curr()
            if get_mem(handle, ctypes.byref(counters), counters.cb):
                return round(counters.WorkingSetSize / (1024 * 1024), 1)
            return None

        # Linux: read live VmRSS from /proc/self/status
        proc_status = "/proc/self/status"
        if os.path.isfile(proc_status):
            with open(proc_status, "r", encoding="utf-8") as fp:
                for line in fp:
                    if line.startswith("VmRSS:"):
                        kb = int(line.split()[1])
                        return round(kb / 1024.0, 1)

        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # macOS reports bytes, Linux reports KiB
        divisor = (1024 * 1024) if sys.platform == "darwin" else 1024
        return round(usage / divisor, 1)
    except Exception:
        return None


def _format_uptime(seconds: float) -> str:
    total = max(int(seconds), 0)
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if days > 0:
        return f"{days}d {hours}h"
    if hours > 0:
        return f"{hours}h {minutes}m"
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


class GatewayRuntimeWidget(BaseWidget):
    meta = PluginMeta(
        name="gateway_runtime",
        version="2.0.0",
        author="fast_navigate",
        description="展示 FN 网关运行时间、当前进程内存占用与已加载插件数量（零硬盘唤醒）",
        kind="widget",
    )

    async def render(
        self, config: dict[str, Any], ctx: PluginContext
    ) -> WidgetPayload | None:
        uptime_str = _format_uptime(time.time() - ctx.started_at)
        mem_mb = _get_process_memory_mb()
        plugin_count = ctx.plugin_manager.total_count() if ctx.plugin_manager else 0

        mem_text = f"内存 {mem_mb} MB" if mem_mb is not None else "内存未知"
        subtitle = f"{mem_text} · 已载入 {plugin_count} 个插件"

        return WidgetPayload(
            id="gateway_runtime",
            title=str(config.get("title") or "网关运行状态"),
            value=uptime_str,
            unit=None,
            status="ok",
            subtitle=subtitle,
            icon="Cpu",
            href=None,
        )
