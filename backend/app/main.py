"""FastAPI application entry point for fast_navigate (FN) v2.0."""

from __future__ import annotations

import asyncio
import logging
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from . import __version__
from .auth import (
    SESSION_COOKIE_NAME,
    LoginRateLimiter,
    clear_session_cookie,
    get_client_ip,
    set_session_cookie,
    verify_password,
    verify_session_token,
)
from .backup import BackupManager
from .config_loader import ConfigLoader
from .core.event_bus import EventBus
from .core.interfaces import PluginContext, ProbeResult, WallpaperResult
from .core.plugin_manager import PluginManager
from .plugins.builtin.wallpaper_local import IMAGE_EXTENSIONS, resolve_local_wallpaper_dir
from .settings import Settings, settings as default_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger("fast_navigate.main")

PUBLIC_API_PATHS = {"/api/auth/login", "/api/ping", "/api/wallpaper/daily"}
PUBLIC_API_PREFIXES = ("/api/wallpaper/local/",)


class LoginRequest(BaseModel):
    password: str


def _resolve_static_file(static_dir: Path, relative_path: str) -> Path | None:
    if not static_dir.is_dir():
        return None
    candidate = (static_dir / relative_path.lstrip("/")).resolve()
    try:
        candidate.relative_to(static_dir.resolve())
    except ValueError:
        return None
    if candidate.is_file():
        return candidate
    return None


def create_app(custom_settings: Settings | None = None) -> FastAPI:
    """Application factory enabling clean isolated instances for production and pytest."""
    cfg_settings = custom_settings or default_settings
    started_at = time.time()

    application = FastAPI(
        title="fast_navigate (FN)",
        version=__version__,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    backup_manager = BackupManager(cfg_settings)
    plugin_manager = PluginManager(external_dir=cfg_settings.plugins_dir)
    plugin_manager.discover_all()
    event_bus = EventBus()

    plugin_ctx = PluginContext(
        started_at=started_at,
        settings=cfg_settings,
        backup_manager=backup_manager,
        plugin_manager=plugin_manager,
    )

    node_last_status: dict[str, str] = {}

    def _handle_config_change(_path: Path) -> None:
        if cfg_settings.backup_auto_on_change:
            res = backup_manager.run_backup(reason="config_changed")
            event_bus.emit("on_backup_created", res.to_dict())

    config_loader = ConfigLoader(
        cfg_settings.config_path,
        cfg_settings.example_config_path,
        on_primary_change=_handle_config_change,
    )
    rate_limiter = LoginRateLimiter(
        max_attempts=cfg_settings.max_login_attempts,
        lockout_seconds=cfg_settings.lockout_seconds,
    )

    async def _dispatch_to_hooks(event_name: str, payload: dict[str, Any]) -> None:
        cfg = config_loader.get_config()
        hooks = plugin_manager.list_hooks()
        if not hooks:
            return

        async def _invoke(reg: Any) -> None:
            hook_cfg = cfg.hooks.get(reg.meta.name, {})
            # External hooks default enabled unless explicitly disabled; built-in webhook defaults disabled
            default_enabled = reg.source == "external"
            if not hook_cfg.get("enabled", default_enabled):
                return
            await reg.instance.handle(event_name, payload, hook_cfg, plugin_ctx)

        await asyncio.gather(*(_invoke(reg) for reg in hooks), return_exceptions=True)

    event_bus.subscribe(_dispatch_to_hooks)

    # Expose runtime services on app.state for inspection & testing
    application.state.settings = cfg_settings
    application.state.config_loader = config_loader
    application.state.plugin_manager = plugin_manager
    application.state.event_bus = event_bus
    application.state.backup_manager = backup_manager
    application.state.rate_limiter = rate_limiter
    application.state.plugin_ctx = plugin_ctx

    @application.middleware("http")
    async def api_auth_wall(request: Request, call_next: Any) -> Response:
        path = request.url.path
        is_public = path in PUBLIC_API_PATHS or path.startswith(PUBLIC_API_PREFIXES)
        if path.startswith("/api/") and not is_public:
            token = request.cookies.get(SESSION_COOKIE_NAME)
            if not verify_session_token(token, cfg_settings.secret_key):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "未登录或会话已过期"},
                    headers={"Cache-Control": "no-store"},
                )
        response: Response = await call_next(request)
        if path.startswith("/api/") and not path.startswith(PUBLIC_API_PREFIXES):
            response.headers["Cache-Control"] = "no-store"
        return response

    @application.get("/api/ping")
    async def api_ping() -> dict[str, Any]:
        return {"ok": True, "ts": int(time.time() * 1000)}

    @application.get("/api/wallpaper/daily")
    async def api_wallpaper_daily() -> dict[str, Any]:
        cfg = config_loader.get_config()
        provider_name = cfg.wallpaper.provider or "bing"
        provider = plugin_manager.get_wallpaper(provider_name) or plugin_manager.get_wallpaper("bing")
        if provider is None:
            return WallpaperResult(ok=False, url=None, provider=provider_name, fallback=True).to_dict()
        result = await provider.fetch(cfg.wallpaper.model_dump())
        return result.to_dict()

    @application.get("/api/wallpaper/local/{filename}")
    async def api_wallpaper_local(filename: str) -> Response:
        if "/" in filename or "\\" in filename or ".." in filename:
            return JSONResponse(status_code=400, content={"detail": "非法文件名"})
        cfg = config_loader.get_config()
        target_dir = resolve_local_wallpaper_dir(cfg.wallpaper.local_dir)
        if not target_dir.is_dir():
            return JSONResponse(status_code=404, content={"detail": "本地壁纸目录不存在"})
        candidate = (target_dir / filename).resolve()
        try:
            candidate.relative_to(target_dir.resolve())
        except ValueError:
            return JSONResponse(status_code=400, content={"detail": "非法路径"})
        if not candidate.is_file() or candidate.suffix.lower() not in IMAGE_EXTENSIONS:
            return JSONResponse(status_code=404, content={"detail": "壁纸文件不存在"})
        return FileResponse(candidate, headers={"Cache-Control": "public, max-age=3600"})

    @application.post("/api/auth/login")
    async def api_login(payload: LoginRequest, request: Request) -> JSONResponse:
        client_ip = get_client_ip(request, cfg_settings.trust_proxy)

        retry_after = rate_limiter.check_locked(client_ip)
        if retry_after > 0:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": f"密码连续错误次数过多，请 {retry_after} 秒后再试",
                    "retry_after": retry_after,
                },
                headers={"Retry-After": str(retry_after)},
            )

        if not cfg_settings.panel_password:
            return JSONResponse(
                status_code=503,
                content={"detail": "服务端尚未配置 PANEL_PASSWORD，请检查 .env 文件"},
            )

        if not verify_password(payload.password, cfg_settings.panel_password):
            remaining, locked_for = rate_limiter.record_failure(client_ip)
            if locked_for > 0:
                event_bus.emit(
                    "on_auth_locked",
                    {
                        "ip": client_ip,
                        "lockout_seconds": locked_for,
                        "max_attempts": cfg_settings.max_login_attempts,
                    },
                )
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": f"密码错误已达上限，已锁定 {locked_for} 秒",
                        "retry_after": locked_for,
                    },
                    headers={"Retry-After": str(locked_for)},
                )
            return JSONResponse(
                status_code=401,
                content={
                    "detail": f"密码错误，还可尝试 {remaining} 次",
                    "remaining_attempts": remaining,
                },
            )

        rate_limiter.reset(client_ip)
        res = JSONResponse(status_code=200, content={"ok": True})
        set_session_cookie(res, cfg_settings)
        return res

    @application.post("/api/auth/logout")
    async def api_logout() -> JSONResponse:
        res = JSONResponse(status_code=200, content={"ok": True})
        clear_session_cookie(res, cfg_settings)
        return res

    @application.post("/api/backup/run")
    async def api_backup_run() -> JSONResponse:
        try:
            result = await asyncio.to_thread(backup_manager.run_backup, "manual")
            event_bus.emit("on_backup_created", result.to_dict())
            return JSONResponse(status_code=200, content=result.to_dict())
        except Exception as exc:
            return JSONResponse(
                status_code=500,
                content={"ok": False, "detail": f"备份失败：{exc}"},
            )

    @application.get("/api/backup/download")
    async def api_backup_download() -> Response:
        cfg_file = backup_manager.get_active_config_file()
        if cfg_file is None:
            return JSONResponse(status_code=404, content={"detail": "未找到可下载的配置文件"})
        return FileResponse(
            path=cfg_file,
            media_type="application/x-yaml",
            filename="fast_navigate-config.yaml",
        )

    @application.get("/api/widgets")
    async def api_widgets() -> dict[str, Any]:
        """Server-Driven UI endpoint returning payloads from all enabled BaseWidget plugins."""
        cfg = config_loader.get_config()
        registered = plugin_manager.list_widgets()

        async def _render_one(reg: Any) -> dict[str, Any] | None:
            w_cfg = cfg.widgets.get(reg.meta.name, {})
            default_enabled = reg.source == "external" or reg.meta.name in {
                "gateway_runtime",
                "backup_status",
            }
            if not w_cfg.get("enabled", default_enabled):
                return None
            try:
                payload = await reg.instance.render(w_cfg, plugin_ctx)
                return payload.to_dict() if payload is not None else None
            except Exception as exc:
                logger.warning("Widget '%s' render error: %s", reg.meta.name, exc)
                return None

        rendered = await asyncio.gather(*(_render_one(reg) for reg in registered))
        return {"widgets": [item for item in rendered if item is not None]}

    @application.get("/api/plugins")
    async def api_plugins() -> dict[str, Any]:
        """Return categorized metadata for all discovered builtin and external plugins."""
        cfg = config_loader.get_config()
        active_probes = {
            (node.probe or "tcp").strip().lower()
            for node in cfg.nodes
            if node.check_enabled
        } or {"tcp"}

        grouped = plugin_manager.describe_all(
            active_wallpaper=cfg.wallpaper.provider or "bing",
            active_probes=active_probes,
            widget_configs=cfg.widgets,
            hook_configs=cfg.hooks,
        )
        return {
            "total": plugin_manager.total_count(),
            "plugins_dir": str(cfg_settings.plugins_dir),
            "load_errors": plugin_manager.load_errors,
            "categories": grouped,
        }

    @application.get("/api/status")
    async def api_status() -> dict[str, Any]:
        """
        Returns site settings, core node on-demand latency probes, and pure navigation service cards.
        Also emits on_node_offline / on_node_recovered transitions to EventBus.
        """
        cfg = config_loader.get_config()
        timeout = cfg.site.probe_timeout
        semaphore = asyncio.Semaphore(16)

        async def _probe_node(node: Any) -> ProbeResult:
            if not node.check_enabled:
                return ProbeResult(status="disabled", latency_ms=None)
            probe_name = (node.probe or "tcp").strip().lower()
            probe_impl = plugin_manager.get_probe(probe_name) or plugin_manager.get_probe("tcp")
            if probe_impl is None:
                return ProbeResult(status="offline", latency_ms=None, detail="probe unavailable")
            async with semaphore:
                return await probe_impl.check(node.model_dump(), timeout=timeout)

        node_results = (
            await asyncio.gather(*(_probe_node(n) for n in cfg.nodes))
            if cfg.nodes
            else []
        )

        nodes_payload = []
        for node, res in zip(cfg.nodes, node_results):
            prev = node_last_status.get(node.name)
            if res.status in {"online", "offline"}:
                if prev == "online" and res.status == "offline":
                    event_bus.emit(
                        "on_node_offline",
                        {
                            "node": node.name,
                            "probe": node.probe,
                            "host": node.host,
                            "port": node.port,
                        },
                    )
                elif prev == "offline" and res.status == "online":
                    event_bus.emit(
                        "on_node_recovered",
                        {
                            "node": node.name,
                            "probe": node.probe,
                            "latency_ms": res.latency_ms,
                        },
                    )
                node_last_status[node.name] = res.status

            nodes_payload.append(
                {
                    "name": node.name,
                    "probe": node.probe,
                    "status": res.status,
                    "latency_ms": res.latency_ms,
                }
            )

        groups_payload = [
            {
                "name": grp.name,
                "services": [
                    {
                        "name": svc.name,
                        "desc": svc.desc,
                        "icon": svc.icon,
                        "ext_url": svc.ext_url,
                        "int_url": svc.int_url,
                    }
                    for svc in grp.services
                ],
            }
            for grp in cfg.groups
        ]

        return {
            "site": {
                "title": cfg.site.title,
                "short_name": cfg.site.short_name,
                "subtitle": cfg.site.subtitle,
                "poll_interval": cfg.site.poll_interval,
                "version": __version__,
            },
            "schema_version": cfg.schema_version,
            "using_example_config": cfg.using_example,
            "config_error": config_loader.last_error,
            "checked_at": int(time.time() * 1000),
            "nodes": nodes_payload,
            "groups": groups_payload,
        }

    @application.get("/{full_path:path}")
    async def serve_spa(full_path: str) -> Response:
        if full_path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})

        static_dir = cfg_settings.static_dir
        if full_path:
            asset = _resolve_static_file(static_dir, full_path)
            if asset is not None:
                return FileResponse(asset)

        index_file = static_dir / "index.html"
        if index_file.is_file():
            return FileResponse(index_file, headers={"Cache-Control": "no-cache"})

        return JSONResponse(
            status_code=503,
            content={"detail": "前端尚未构建。请先在 frontend 目录执行 npm install && npm run build。"},
        )

    return application


app = create_app()
