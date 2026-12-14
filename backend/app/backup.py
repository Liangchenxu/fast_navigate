"""Built-in configuration backup manager for external rsync harvesting."""

from __future__ import annotations

import io
import json
import logging
import shutil
import tarfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import __version__
from .settings import Settings

logger = logging.getLogger("fast_navigate.backup")

ARCHIVE_PREFIX = "fn-backup-"
ARCHIVE_SUFFIX = ".tar.gz"


@dataclass(frozen=True)
class BackupResult:
    ok: bool
    filename: str
    archive_path: str
    latest_dir: str
    created_at: str
    reason: str
    kept_count: int
    included_env: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "filename": self.filename,
            "created_at": self.created_at,
            "reason": self.reason,
            "kept_count": self.kept_count,
            "included_env": self.included_env,
        }


class BackupManager:
    """
    Writes clean timestamped .tar.gz archives + a latest/ mirror directory under BACKUP_DIR.
    Automatically prunes old archives beyond BACKUP_KEEP_COUNT.
    """

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def get_active_config_file(self) -> Path | None:
        if self._settings.config_path.is_file():
            return self._settings.config_path
        if self._settings.example_config_path.is_file():
            return self._settings.example_config_path
        return None

    def get_stats(self) -> dict[str, Any]:
        """Return archive count and latest archive mtime for backup_status widget."""
        backup_dir = self._settings.backup_dir
        if not backup_dir.is_dir():
            return {"archive_count": 0, "latest_mtime": None, "latest_filename": None}
        archives = sorted(
            (
                p
                for p in backup_dir.iterdir()
                if p.is_file()
                and p.name.startswith(ARCHIVE_PREFIX)
                and p.name.endswith(ARCHIVE_SUFFIX)
            ),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if not archives:
            return {"archive_count": 0, "latest_mtime": None, "latest_filename": None}
        latest = archives[0]
        return {
            "archive_count": len(archives),
            "latest_mtime": latest.stat().st_mtime,
            "latest_filename": latest.name,
        }

    def _prune_old_archives(self, backup_dir: Path) -> int:
        archives = sorted(
            (
                p
                for p in backup_dir.iterdir()
                if p.is_file()
                and p.name.startswith(ARCHIVE_PREFIX)
                and p.name.endswith(ARCHIVE_SUFFIX)
            ),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        keep = max(self._settings.backup_keep_count, 1)
        for old_file in archives[keep:]:
            try:
                old_file.unlink()
            except OSError as exc:
                logger.warning("Failed to remove old backup %s: %s", old_file, exc)
        return min(len(archives), keep)

    def run_backup(self, reason: str = "manual") -> BackupResult:
        backup_dir = self._settings.backup_dir
        latest_dir = backup_dir / "latest"
        backup_dir.mkdir(parents=True, exist_ok=True)
        latest_dir.mkdir(parents=True, exist_ok=True)

        source_cfg = self.get_active_config_file()
        if source_cfg is None:
            raise FileNotFoundError("未找到可备份的 config.yaml 或示例配置文件")

        now = datetime.now()
        stamp = now.strftime("%Y%m%d-%H%M%S")
        filename = f"{ARCHIVE_PREFIX}{stamp}{ARCHIVE_SUFFIX}"
        archive_path = backup_dir / filename
        # Avoid filename collision if triggered twice within the same second
        counter = 1
        while archive_path.exists():
            filename = f"{ARCHIVE_PREFIX}{stamp}-{counter}{ARCHIVE_SUFFIX}"
            archive_path = backup_dir / filename
            counter += 1

        include_env = (
            self._settings.backup_include_env and self._settings.env_file_path.is_file()
        )

        meta = {
            "project": "fast_navigate (FN)",
            "version": __version__,
            "created_at": now.isoformat(timespec="seconds"),
            "reason": reason,
            "source_config": source_cfg.name,
            "included_env": include_env,
            "default_appearance": {
                "theme": "light",
                "accent": "#2563eb",
                "wallpaper_enabled": True,
            },
        }
        meta_bytes = json.dumps(meta, ensure_ascii=False, indent=2).encode("utf-8")

        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(source_cfg, arcname="config.yaml")
            meta_info = tarfile.TarInfo(name="backup_meta.json")
            meta_info.size = len(meta_bytes)
            meta_info.mtime = int(now.timestamp())
            tar.addfile(meta_info, io.BytesIO(meta_bytes))
            if include_env:
                tar.add(self._settings.env_file_path, arcname=".env")

        # Update latest/ mirror directory cleanly (always holds latest config.yaml)
        shutil.copy2(source_cfg, latest_dir / "config.yaml")
        (latest_dir / "backup_meta.json").write_bytes(meta_bytes)
        if include_env:
            shutil.copy2(self._settings.env_file_path, latest_dir / ".env")
        else:
            env_mirror = latest_dir / ".env"
            if env_mirror.exists():
                env_mirror.unlink(missing_ok=True)

        kept_count = self._prune_old_archives(backup_dir)
        logger.info(
            "Backup created: %s (reason=%s, kept=%d, include_env=%s)",
            archive_path,
            reason,
            kept_count,
            include_env,
        )

        return BackupResult(
            ok=True,
            filename=filename,
            archive_path=str(archive_path),
            latest_dir=str(latest_dir),
            created_at=now.isoformat(timespec="seconds"),
            reason=reason,
            kept_count=kept_count,
            included_env=include_env,
        )
