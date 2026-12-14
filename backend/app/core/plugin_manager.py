"""Plugin auto-discovery and registry for builtin and external plugins."""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from .interfaces import (
    BaseHook,
    BaseProbe,
    BaseWallpaperProvider,
    BaseWidget,
    PluginKind,
    PluginMeta,
)

logger = logging.getLogger("fast_navigate.plugins")

PluginSource = Literal["builtin", "external"]


@dataclass
class RegisteredPlugin:
    meta: PluginMeta
    instance: Any
    source: PluginSource
    module_name: str


class PluginManager:
    """Discovers and manages Probe, Wallpaper, Widget, and Hook plugins."""

    def __init__(self, external_dir: Path | None = None) -> None:
        self._external_dir = external_dir
        self._probes: dict[str, RegisteredPlugin] = {}
        self._wallpapers: dict[str, RegisteredPlugin] = {}
        self._widgets: dict[str, RegisteredPlugin] = {}
        self._hooks: dict[str, RegisteredPlugin] = {}
        self._load_errors: list[str] = []

    @property
    def load_errors(self) -> list[str]:
        return list(self._load_errors)

    def _bucket(self, kind: PluginKind) -> dict[str, RegisteredPlugin]:
        if kind == "probe":
            return self._probes
        if kind == "wallpaper":
            return self._wallpapers
        if kind == "widget":
            return self._widgets
        if kind == "hook":
            return self._hooks
        raise ValueError(f"Unsupported plugin kind: {kind}")

    def register(self, instance: Any, source: PluginSource, module_name: str) -> None:
        meta = getattr(instance, "meta", None)
        if not isinstance(meta, PluginMeta):
            raise TypeError(f"Plugin {instance!r} missing valid PluginMeta")
        bucket = self._bucket(meta.kind)
        bucket[meta.name] = RegisteredPlugin(
            meta=meta,
            instance=instance,
            source=source,
            module_name=module_name,
        )
        logger.info(
            "Registered %s plugin '%s' v%s (%s)",
            meta.kind,
            meta.name,
            meta.version,
            source,
        )

    def _register_from_module(self, module: Any, source: PluginSource, module_name: str) -> None:
        base_types = (BaseProbe, BaseWallpaperProvider, BaseWidget, BaseHook)
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if obj in base_types or inspect.isabstract(obj):
                continue
            if not issubclass(obj, base_types):
                continue
            if obj.__module__ != module.__name__:
                continue
            if not isinstance(getattr(obj, "meta", None), PluginMeta):
                continue
            try:
                instance = obj()
                self.register(instance, source=source, module_name=module_name)
            except Exception as exc:
                msg = f"Failed to instantiate plugin {obj.__name__} from {module_name}: {exc}"
                logger.error(msg)
                self._load_errors.append(msg)

    def discover_builtin(self) -> None:
        builtin_dir = Path(__file__).resolve().parents[1] / "plugins" / "builtin"
        if not builtin_dir.is_dir():
            return
        for py_file in sorted(builtin_dir.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            mod_name = f"backend.app.plugins.builtin.{py_file.stem}"
            try:
                module = importlib.import_module(mod_name)
                self._register_from_module(module, source="builtin", module_name=mod_name)
            except Exception as exc:
                msg = f"Failed to load builtin plugin module {mod_name}: {exc}"
                logger.error(msg)
                self._load_errors.append(msg)

    def discover_external(self, external_dir: Path | None = None) -> None:
        target_dir = external_dir or self._external_dir
        if target_dir is None or not target_dir.is_dir():
            return
        for py_file in sorted(target_dir.glob("*.py")):
            if py_file.name.startswith("_"):
                continue
            mod_name = f"fn_ext_plugin_{py_file.stem}"
            try:
                spec = importlib.util.spec_from_file_location(mod_name, py_file)
                if spec is None or spec.loader is None:
                    continue
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self._register_from_module(module, source="external", module_name=py_file.name)
            except Exception as exc:
                msg = f"Failed to load external plugin {py_file.name}: {exc}"
                logger.error(msg)
                self._load_errors.append(msg)

    def discover_all(self) -> None:
        self._probes.clear()
        self._wallpapers.clear()
        self._widgets.clear()
        self._hooks.clear()
        self._load_errors.clear()
        self.discover_builtin()
        self.discover_external()

    def get_probe(self, name: str) -> BaseProbe | None:
        reg = self._probes.get(name)
        return reg.instance if reg else None

    def get_wallpaper(self, name: str) -> BaseWallpaperProvider | None:
        reg = self._wallpapers.get(name)
        return reg.instance if reg else None

    def list_widgets(self) -> list[RegisteredPlugin]:
        return list(self._widgets.values())

    def list_hooks(self) -> list[RegisteredPlugin]:
        return list(self._hooks.values())

    def total_count(self) -> int:
        return (
            len(self._probes)
            + len(self._wallpapers)
            + len(self._widgets)
            + len(self._hooks)
        )

    def describe_all(
        self,
        active_wallpaper: str = "bing",
        active_probes: set[str] | None = None,
        widget_configs: dict[str, dict[str, Any]] | None = None,
        hook_configs: dict[str, dict[str, Any]] | None = None,
    ) -> dict[str, list[dict[str, Any]]]:
        active_probes = active_probes or {"tcp"}
        widget_configs = widget_configs or {}
        hook_configs = hook_configs or {}

        def _serialize(
            items: dict[str, RegisteredPlugin],
            enabled_fn: Any,
        ) -> list[dict[str, Any]]:
            return [
                {
                    "name": reg.meta.name,
                    "version": reg.meta.version,
                    "author": reg.meta.author,
                    "description": reg.meta.description,
                    "kind": reg.meta.kind,
                    "source": reg.source,
                    "enabled": bool(enabled_fn(reg)),
                }
                for reg in items.values()
            ]

        return {
            "probe": _serialize(self._probes, lambda r: r.meta.name in active_probes),
            "wallpaper": _serialize(
                self._wallpapers,
                lambda r: r.meta.name == active_wallpaper,
            ),
            "widget": _serialize(
                self._widgets,
                lambda r: bool(
                    widget_configs.get(r.meta.name, {}).get(
                        "enabled",
                        r.source == "external" or r.meta.name in {"gateway_runtime", "backup_status"},
                    )
                ),
            ),
            "hook": _serialize(
                self._hooks,
                lambda r: bool(
                    hook_configs.get(r.meta.name, {}).get(
                        "enabled",
                        r.source == "external",
                    )
                ),
            ),
        }
