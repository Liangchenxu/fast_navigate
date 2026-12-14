import { useEffect, useRef, useState } from "react";
import { Archive, Download, HardDriveDownload, Loader2 } from "lucide-react";
import { getBackupDownloadUrl } from "../api/client";

interface BackupMenuProps {
  backingUp: boolean;
  onRunBackup: () => Promise<void>;
  glass?: boolean;
}

export function BackupMenu({ backingUp, onRunBackup, glass = false }: BackupMenuProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleClickOutside);
    document.addEventListener("keydown", handleEsc);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      document.removeEventListener("keydown", handleEsc);
    };
  }, [open]);

  const btnSurface = glass
    ? "border-white/55 dark:border-white/[0.12] bg-white/70 dark:bg-zinc-900/65 backdrop-blur-md hover:bg-white/90 dark:hover:bg-zinc-900/90"
    : "border-slate-200/90 dark:border-white/[0.09] bg-white dark:bg-zinc-900/75 hover:border-slate-300 dark:hover:border-white/[0.18]";

  const handleBackupClick = async () => {
    await onRunBackup();
    setOpen(false);
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        title="配置备份与导出"
        aria-label="配置备份与导出"
        aria-expanded={open}
        className={`inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-medium text-slate-700 dark:text-zinc-200 transition cursor-pointer ${btnSurface}`}
      >
        {backingUp ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" style={{ color: "var(--fn-accent)" }} />
        ) : (
          <Archive className="h-3.5 w-3.5 text-slate-500 dark:text-zinc-400" />
        )}
        <span className="hidden md:inline">备份</span>
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-64 rounded-2xl border border-slate-200/90 dark:border-white/[0.12] bg-white/92 dark:bg-zinc-900/92 backdrop-blur-xl p-3 shadow-xl shadow-slate-900/10 dark:shadow-black/50 z-50 space-y-2">
          <div className="px-1.5 pt-0.5 pb-1">
            <p className="text-xs font-semibold text-slate-800 dark:text-zinc-100">
              配置备份
            </p>
            <p className="text-[10px] text-slate-500 dark:text-zinc-400 mt-0.5">
              生成归档至独立备份目录，便于 rsync 同步
            </p>
          </div>

          <button
            type="button"
            disabled={backingUp}
            onClick={() => void handleBackupClick()}
            className="fn-accent-btn w-full flex items-center justify-center gap-2 rounded-xl px-3 py-2 text-xs font-medium transition disabled:opacity-50 cursor-pointer"
          >
            {backingUp ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <HardDriveDownload className="h-3.5 w-3.5" />
            )}
            <span>{backingUp ? "正在备份..." : "立即备份到服务器"}</span>
          </button>

          <a
            href={getBackupDownloadUrl()}
            download="fast_navigate-config.yaml"
            onClick={() => setOpen(false)}
            className="w-full flex items-center justify-center gap-2 rounded-xl border border-slate-200/90 dark:border-white/[0.1] bg-slate-50/80 dark:bg-zinc-950/50 px-3 py-2 text-xs font-medium text-slate-700 dark:text-zinc-200 hover:bg-slate-100 dark:hover:bg-white/[0.08] transition"
          >
            <Download className="h-3.5 w-3.5" />
            <span>下载当前配置 (.yaml)</span>
          </a>

          <p className="px-1 text-[10px] text-slate-400 dark:text-zinc-500 leading-relaxed">
            安全提示：浏览器下载仅包含 config.yaml，绝不包含 .env 密码文件。
          </p>
        </div>
      )}
    </div>
  );
}
