import type { RefObject } from "react";
import {
  Activity,
  Globe,
  LogOut,
  Moon,
  Puzzle,
  RefreshCw,
  Search,
  Server,
  Sun,
  Wifi,
  X,
} from "lucide-react";
import type { AppearanceState } from "../hooks/useAppearance";
import type { NetworkMode, NodeStatus, SiteInfo } from "../types";
import { AppearanceMenu } from "./AppearanceMenu";
import { BackupMenu } from "./BackupMenu";

interface HeaderProps {
  site: SiteInfo;
  mode: NetworkMode;
  onModeChange: (mode: NetworkMode) => void;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  searchInputRef: RefObject<HTMLInputElement | null>;
  gatewayPingMs: number | null;
  nodes: NodeStatus[];
  refreshing: boolean;
  isPageVisible: boolean;
  onRefresh: () => void;
  onLogout: () => void;
  appearance: AppearanceState;
  wallpaperActive: boolean;
  backingUp: boolean;
  onRunBackup: () => Promise<void>;
  onOpenPlugins: () => void;
}

function getPingColor(ms: number | null): string {
  if (ms === null) return "text-slate-400 dark:text-zinc-500";
  if (ms <= 80) return "text-emerald-600 dark:text-emerald-400";
  if (ms <= 200) return "text-amber-600 dark:text-amber-400";
  return "text-rose-600 dark:text-rose-400";
}

function getPingDotColor(ms: number | null): string {
  if (ms === null) return "bg-slate-400 dark:bg-zinc-600";
  if (ms <= 80) return "bg-emerald-500 dark:bg-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.5)]";
  if (ms <= 200) return "bg-amber-500 dark:bg-amber-400 shadow-[0_0_8px_rgba(245,158,11,0.5)]";
  return "bg-rose-500 dark:bg-rose-400 shadow-[0_0_8px_rgba(244,63,94,0.5)]";
}

export function Header({
  site,
  mode,
  onModeChange,
  searchQuery,
  onSearchChange,
  searchInputRef,
  gatewayPingMs,
  nodes,
  refreshing,
  isPageVisible,
  onRefresh,
  onLogout,
  appearance,
  wallpaperActive,
  backingUp,
  onRunBackup,
  onOpenPlugins,
}: HeaderProps) {
  const headerSurface = wallpaperActive
    ? "border-white/45 dark:border-white/[0.1] bg-white/74 dark:bg-zinc-950/68 backdrop-blur-xl shadow-xs"
    : "border-slate-200/80 dark:border-white/[0.07] bg-white/88 dark:bg-zinc-950/85 backdrop-blur-xl";

  const controlSurface = wallpaperActive
    ? "border-white/55 dark:border-white/[0.12] bg-white/70 dark:bg-zinc-900/65 backdrop-blur-md"
    : "border-slate-200/90 dark:border-white/[0.09] bg-white dark:bg-zinc-900/75";

  const pillSurface = wallpaperActive
    ? "border-white/50 dark:border-white/[0.1] bg-white/65 dark:bg-zinc-900/65 backdrop-blur-md"
    : "border-slate-200/80 dark:border-white/[0.08] bg-slate-100/80 dark:bg-zinc-900/75";

  return (
    <header className={`sticky top-0 z-30 border-b transition-colors duration-300 ${headerSurface}`}>
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Top Row: Brand, Search, Mode Switch, Theme/Appearance/Backup/Actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 py-3.5">
          {/* Brand */}
          <div className="flex items-center gap-3 min-w-0">
            <div
              className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl font-mono text-xs font-bold tracking-tight shadow-xs transition-colors"
              style={{
                backgroundColor: "var(--fn-accent)",
                color: "var(--fn-accent-fg)",
              }}
            >
              {site.short_name || "FN"}
              <span className="absolute -top-0.5 -right-0.5 h-2.5 w-2.5 rounded-full border-2 border-white dark:border-zinc-950 bg-emerald-400" />
            </div>
            <div className="min-w-0">
              <h1 className="truncate text-sm sm:text-base font-semibold tracking-tight text-slate-900 dark:text-zinc-100">
                {site.title}
              </h1>
              {site.subtitle && (
                <p className="hidden sm:block truncate text-xs text-slate-500 dark:text-zinc-400">
                  {site.subtitle}
                </p>
              )}
            </div>
          </div>

          {/* Right Controls */}
          <div className="flex flex-1 sm:flex-initial flex-wrap items-center justify-end gap-2">
            {/* Search Input */}
            <div className="relative flex-1 min-w-[140px] sm:flex-initial sm:w-52 md:w-60">
              <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400 dark:text-zinc-500" />
              <input
                ref={searchInputRef}
                type="text"
                value={searchQuery}
                onChange={(e) => onSearchChange(e.target.value)}
                placeholder="搜索服务..."
                aria-label="搜索服务"
                className={`fn-accent-focus w-full rounded-lg border pl-8 pr-10 py-1.5 text-xs sm:text-sm text-slate-900 dark:text-zinc-100 placeholder:text-slate-400 dark:placeholder:text-zinc-500 transition ${controlSurface}`}
              />
              {searchQuery ? (
                <button
                  type="button"
                  onClick={() => onSearchChange("")}
                  aria-label="清空搜索"
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:text-zinc-500 dark:hover:text-zinc-200 transition cursor-pointer"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              ) : (
                <kbd className="pointer-events-none hidden sm:inline-flex items-center rounded border border-slate-200/90 dark:border-white/[0.1] bg-slate-100/90 dark:bg-zinc-950/90 px-1.5 py-0.5 font-mono text-[10px] text-slate-400 dark:text-zinc-500 absolute right-2 top-1/2 -translate-y-1/2">
                  /
                </kbd>
              )}
            </div>

            {/* External / Internal Mode Toggle */}
            <div
              role="group"
              aria-label="网络模式切换"
              className={`inline-flex shrink-0 items-center rounded-lg border p-0.5 ${controlSurface}`}
            >
              <button
                type="button"
                onClick={() => onModeChange("ext")}
                className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition cursor-pointer ${
                  mode === "ext"
                    ? "fn-accent-btn shadow-xs"
                    : "text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-zinc-100"
                }`}
              >
                <Globe className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">外网</span>
              </button>
              <button
                type="button"
                onClick={() => onModeChange("int")}
                className={`inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition cursor-pointer ${
                  mode === "int"
                    ? "fn-accent-btn shadow-xs"
                    : "text-slate-600 dark:text-zinc-400 hover:text-slate-900 dark:hover:text-zinc-100"
                }`}
              >
                <Wifi className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">内网</span>
              </button>
            </div>

            {/* Appearance Popover */}
            <AppearanceMenu appearance={appearance} glass={wallpaperActive} />

            {/* Plugins Modal Trigger */}
            <button
              type="button"
              onClick={onOpenPlugins}
              title="查看已加载插件与扩展"
              aria-label="插件与扩展"
              className={`inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-medium text-slate-700 dark:text-zinc-200 transition cursor-pointer ${controlSurface}`}
            >
              <Puzzle className="h-3.5 w-3.5 text-slate-500 dark:text-zinc-400" />
              <span className="hidden md:inline">插件</span>
            </button>

            {/* Backup Popover */}
            <BackupMenu
              backingUp={backingUp}
              onRunBackup={onRunBackup}
              glass={wallpaperActive}
            />

            {/* Light / Dark Mode Toggle */}
            <button
              type="button"
              onClick={appearance.toggleTheme}
              title={appearance.theme === "light" ? "切换至深色模式" : "切换至浅色模式"}
              aria-label={appearance.theme === "light" ? "切换至深色模式" : "切换至浅色模式"}
              className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border text-slate-600 dark:text-zinc-300 hover:text-slate-900 dark:hover:text-white transition cursor-pointer ${controlSurface}`}
            >
              {appearance.theme === "light" ? (
                <Moon className="h-3.5 w-3.5" />
              ) : (
                <Sun className="h-3.5 w-3.5" />
              )}
            </button>

            {/* Refresh Button */}
            <button
              type="button"
              onClick={onRefresh}
              disabled={refreshing}
              title="立即刷新状态"
              aria-label="刷新状态"
              className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border text-slate-600 dark:text-zinc-300 hover:text-slate-900 dark:hover:text-white transition disabled:opacity-50 cursor-pointer ${controlSurface}`}
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${refreshing ? "animate-spin" : ""}`}
                style={refreshing ? { color: "var(--fn-accent)" } : undefined}
              />
            </button>

            {/* Logout Button */}
            <button
              type="button"
              onClick={onLogout}
              title="退出登录"
              aria-label="退出登录"
              className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border text-slate-600 dark:text-zinc-300 hover:border-rose-400/50 hover:bg-rose-500/10 hover:text-rose-600 dark:hover:text-rose-300 transition cursor-pointer ${controlSurface}`}
            >
              <LogOut className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>

        {/* Dual Latency Telemetry Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/70 dark:border-white/[0.06] py-2.5 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            {/* Local <-> Gateway RTT */}
            <div className={`inline-flex items-center gap-2 rounded-full border px-2.5 py-1 ${pillSurface}`}>
              <Activity className="h-3 w-3 text-slate-400 dark:text-zinc-400" />
              <span className="text-slate-600 dark:text-zinc-300">本地 ↔ 网关</span>
              <span className="inline-flex items-center gap-1.5 font-mono font-medium tabular-nums">
                <span className={`h-1.5 w-1.5 rounded-full ${getPingDotColor(gatewayPingMs)}`} />
                <span className={getPingColor(gatewayPingMs)}>
                  {gatewayPingMs !== null ? `${gatewayPingMs} ms` : "—"}
                </span>
              </span>
            </div>

            {/* Gateway <-> Home Nodes TCP */}
            {nodes.map((node) => {
              const isOnline = node.status === "online";
              const isDisabled = node.status === "disabled";
              return (
                <div
                  key={node.name}
                  className={`inline-flex items-center gap-2 rounded-full border px-2.5 py-1 ${pillSurface}`}
                >
                  <Server className="h-3 w-3 text-slate-400 dark:text-zinc-400" />
                  <span className="text-slate-600 dark:text-zinc-300">
                    网关 ↔ {node.name}
                  </span>
                  <span className="inline-flex items-center gap-1.5 font-mono font-medium tabular-nums">
                    <span
                      className={`h-1.5 w-1.5 rounded-full ${
                        isOnline
                          ? "bg-emerald-500 dark:bg-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.55)]"
                          : isDisabled
                            ? "bg-slate-400 dark:bg-zinc-600"
                            : "bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.5)]"
                      }`}
                    />
                    <span
                      className={
                        isOnline
                          ? "text-emerald-600 dark:text-emerald-400"
                          : isDisabled
                            ? "text-slate-400 dark:text-zinc-500"
                            : "text-rose-600 dark:text-rose-400"
                      }
                    >
                      {isOnline && node.latency_ms !== null
                        ? `${node.latency_ms} ms`
                        : isDisabled
                          ? "未探测"
                          : "离线"}
                    </span>
                  </span>
                </div>
              );
            })}
          </div>

          <div className="flex items-center gap-2 text-[11px] font-mono text-slate-500 dark:text-zinc-400 tabular-nums">
            <span className="hidden sm:inline">
              {site.poll_interval > 0
                ? isPageVisible
                  ? `${site.poll_interval}s 自动轮询`
                  : "后台已暂停"
                : "按需刷新"}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
