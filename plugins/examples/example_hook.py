"""
fast_navigate (FN) 异步生命周期钩子示例（BaseHook）
================================================
使用方式：
1. 将本文件复制到外部插件目录（默认 ./plugins/）。
2. 重启 FN 后，当核心节点离线/恢复、登录触发防爆破锁定或配置备份完成时，
   EventBus 会以非阻塞异步方式自动调用本钩子的 handle() 方法。

支持的核心事件：
- on_node_offline    : 核心节点从在线变为离线
- on_node_recovered  : 核心节点从离线恢复在线
- on_auth_locked     : 触发 IP 防爆破锁定
- on_backup_created  : 配置备份完成
"""

from __future__ import annotations

import logging
from typing import Any

from backend.app.core.interfaces import BaseHook, PluginContext, PluginMeta

logger = logging.getLogger("fast_navigate.plugin.example_hook")


class ExampleAuditLogHook(BaseHook):
    meta = PluginMeta(
        name="example_audit_log",
        version="1.0.0",
        author="community",
        description="示例钩子插件：将核心生命周期事件格式化输出到标准日志",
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
        logger.info("[ExampleAuditHook] event=%s payload=%s", event_name, payload)
