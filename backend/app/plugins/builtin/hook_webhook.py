"""Built-in Webhook lifecycle hook (Bark / WeCom / Feishu / Discord / Telegram / Ntfy)."""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from ...core.interfaces import BaseHook, PluginContext, PluginMeta

logger = logging.getLogger("fast_navigate.hook.webhook")


def _render_template(obj: Any, values: dict[str, Any]) -> Any:
    """Recursively substitute {key} placeholders in strings inside dict/list templates."""
    if isinstance(obj, str):
        rendered = obj
        for k, v in values.items():
            rendered = rendered.replace(f"{{{k}}}", str(v))
        return rendered
    if isinstance(obj, dict):
        return {k: _render_template(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_render_template(item, values) for item in obj]
    return obj


class WebhookHook(BaseHook):
    meta = PluginMeta(
        name="webhook",
        version="2.0.0",
        author="fast_navigate",
        description="通用 Webhook 推送钩子，零代码接入 Bark、企微、飞书、Discord、Telegram 或 Ntfy",
        kind="hook",
    )

    async def handle(
        self,
        event_name: str,
        payload: dict[str, Any],
        config: dict[str, Any],
        ctx: PluginContext,
    ) -> None:
        if not config.get("enabled", False):
            return

        subscribed = config.get("events")
        if isinstance(subscribed, list) and subscribed and event_name not in subscribed:
            return

        url = str(config.get("url") or "").strip()
        if not url:
            return

        timeout = float(config.get("timeout", 5.0))
        headers = dict(config.get("headers") or {})
        headers.setdefault("Content-Type", "application/json")
        headers.setdefault("User-Agent", "fast_navigate-webhook/2.0")

        template = config.get("payload_template")
        if template is not None:
            if isinstance(template, str):
                try:
                    body = json.loads(_render_template(template, payload))
                except json.JSONDecodeError:
                    body = {"text": _render_template(template, payload)}
            else:
                body = _render_template(template, payload)
        else:
            body = payload

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(url, json=body, headers=headers)
                if resp.status_code >= 400:
                    logger.warning(
                        "Webhook returned HTTP %d for event '%s'",
                        resp.status_code,
                        event_name,
                    )
        except Exception as exc:
            logger.warning("Webhook delivery failed for event '%s': %s", event_name, exc)
