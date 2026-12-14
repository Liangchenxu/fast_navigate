"""Non-blocking asynchronous EventBus for lifecycle hooks."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

logger = logging.getLogger("fast_navigate.event_bus")

CORE_EVENTS = (
    "on_node_offline",
    "on_node_recovered",
    "on_auth_locked",
    "on_backup_created",
)

EventListener = Callable[[str, dict[str, Any]], Awaitable[None]]


class EventBus:
    """Dispatches lifecycle events asynchronously so hooks never block HTTP requests."""

    def __init__(self) -> None:
        self._listeners: list[EventListener] = []
        self._pending_tasks: set[asyncio.Task[Any]] = set()

    def subscribe(self, listener: EventListener) -> None:
        if listener not in self._listeners:
            self._listeners.append(listener)

    def clear(self) -> None:
        self._listeners.clear()

    async def dispatch(self, event_name: str, payload: dict[str, Any]) -> None:
        """Await all listeners concurrently (useful in tests or controlled contexts)."""
        enriched = {
            "event": event_name,
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **payload,
        }
        if not self._listeners:
            return

        async def _safe_call(fn: EventListener) -> None:
            try:
                await fn(event_name, enriched)
            except Exception as exc:
                logger.warning("Event listener error on '%s': %s", event_name, exc)

        await asyncio.gather(*(_safe_call(fn) for fn in list(self._listeners)))

    def emit(self, event_name: str, payload: dict[str, Any]) -> asyncio.Task[Any] | None:
        """Fire-and-forget non-blocking event emission on the active event loop."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return None
        task = loop.create_task(self.dispatch(event_name, payload))
        self._pending_tasks.add(task)
        task.add_done_callback(self._pending_tasks.discard)
        return task
