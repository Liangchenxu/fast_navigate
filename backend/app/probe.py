"""Pure asynchronous TCP handshake prober (never sends HTTP/disk requests)."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class ProbeResult:
    status: str  # "online" | "offline" | "disabled"
    latency_ms: float | None = None


async def probe_tcp(
    host: str,
    port: int,
    timeout: float = 1.5,
    semaphore: asyncio.Semaphore | None = None,
) -> ProbeResult:
    """
    Establish a pure TCP connection and close it immediately without sending any bytes.
    This measures gateway <-> node/service reachability and RTT while avoiding
    application-level requests that could spin up sleeping NAS mechanical hard drives.
    """
    if semaphore is not None:
        async with semaphore:
            return await _do_probe_tcp(host, port, timeout)
    return await _do_probe_tcp(host, port, timeout)


async def _do_probe_tcp(host: str, port: int, timeout: float) -> ProbeResult:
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
