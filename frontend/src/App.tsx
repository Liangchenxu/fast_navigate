import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, Info, SearchX, XCircle } from "lucide-react";
import {
  ApiError,
  fetchDailyWallpaper,
  fetchStatus,
  fetchWidgets,
  logout,
  measureGatewayPing,
  runBackup,
} from "./api/client";
import { Header } from "./components/Header";
import { LoginPage } from "./components/LoginPage";
import { PluginsModal } from "./components/PluginsModal";
import { ServiceCard } from "./components/ServiceCard";
import { WallpaperBackdrop } from "./components/WallpaperBackdrop";
import { WidgetBar } from "./components/WidgetBar";
import { useAppearance } from "./hooks/useAppearance";
import type {
  NetworkMode,
  StatusResponse,
  WallpaperResponse,
  WidgetPayload,
} from "./types";

const MODE_STORAGE_KEY = "fn_network_mode";

function loadSavedMode(): NetworkMode {
  try {
    const saved = window.localStorage.getItem(MODE_STORAGE_KEY);
    if (saved === "int" || saved === "ext") return saved;
  } catch {
    // ignore storage access errors
  }
  return "ext";
}

interface ToastState {
  type: "success" | "error";
  message: string;
}

export default function App() {
  const appearance = useAppearance();
  const [authState, setAuthState] = useState<"checking" | "authenticated" | "unauthenticated">(
    "checking",
  );
  const [data, setData] = useState<StatusResponse | null>(null);
  const [gatewayPingMs, setGatewayPingMs] = useState<number | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [mode, setMode] = useState<NetworkMode>(loadSavedMode);
  const [searchQuery, setSearchQuery] = useState("");
  const [isPageVisible, setIsPageVisible] = useState(
    () => typeof document === "undefined" || document.visibilityState === "visible",
  );

  const [wallpaper, setWallpaper] = useState<WallpaperResponse | null>(null);
  const [wallpaperLoaded, setWallpaperLoaded] = useState(false);

  const [backingUp, setBackingUp] = useState(false);
  const [toast, setToast] = useState<ToastState | null>(null);
  const [widgets, setWidgets] = useState<WidgetPayload[]>([]);
  const [pluginsOpen, setPluginsOpen] = useState(false);

  const searchInputRef = useRef<HTMLInputElement | null>(null);

  const wallpaperActive = appearance.wallpaperEnabled && wallpaperLoaded;

  const showToast = useCallback((type: "success" | "error", message: string) => {
    setToast({ type, message });
  }, []);

  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(null), 4200);
    return () => window.clearTimeout(id);
  }, [toast]);

  // Fetch daily wallpaper when enabled (public endpoint, works on both LoginPage and Dashboard)
  useEffect(() => {
    if (!appearance.wallpaperEnabled) {
      setWallpaperLoaded(false);
      return;
    }
    let cancelled = false;
    void fetchDailyWallpaper().then((res) => {
      if (!cancelled) {
        setWallpaper(res);
      }
    });
    return () => {
      cancelled = true;
    };
  }, [appearance.wallpaperEnabled]);

  const handleModeChange = useCallback((nextMode: NetworkMode) => {
    setMode(nextMode);
    try {
      window.localStorage.setItem(MODE_STORAGE_KEY, nextMode);
    } catch {
      // ignore
    }
  }, []);

  const refreshAll = useCallback(async () => {
    setRefreshing(true);
    try {
      const [statusRes, pingMs, widgetsRes] = await Promise.all([
        fetchStatus(),
        measureGatewayPing(),
        fetchWidgets().catch(() => ({ widgets: [] })),
      ]);
      setData(statusRes);
      setGatewayPingMs(pingMs);
      setWidgets(widgetsRes.widgets || []);
      setAuthState("authenticated");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setData(null);
        setWidgets([]);
        setAuthState("unauthenticated");
      }
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    if (data?.site.title) {
      document.title = `${data.site.title} (${data.site.short_name || "FN"})`;
    } else {
      document.title = "fast_navigate (FN)";
    }
  }, [data?.site.title, data?.site.short_name]);

  const pollInterval = data?.site.poll_interval ?? 0;

  useEffect(() => {
    const onVisibilityChange = () => {
      const visible = document.visibilityState === "visible";
      setIsPageVisible(visible);
      if (visible && authState === "authenticated" && pollInterval > 0) {
        void refreshAll();
      }
    };
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => document.removeEventListener("visibilitychange", onVisibilityChange);
  }, [authState, pollInterval, refreshAll]);

  useEffect(() => {
    if (authState !== "authenticated" || !isPageVisible || pollInterval <= 0) return;
    const intervalSec = Math.max(pollInterval, 5);
    const id = window.setInterval(() => {
      void refreshAll();
    }, intervalSec * 1000);
    return () => window.clearInterval(id);
  }, [authState, isPageVisible, pollInterval, refreshAll]);

  useEffect(() => {
    if (authState !== "authenticated") return;
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const isInputFocused =
        target?.tagName === "INPUT" ||
        target?.tagName === "TEXTAREA" ||
        target?.isContentEditable;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
        return;
      }

      if (e.key === "/" && !isInputFocused) {
        e.preventDefault();
        searchInputRef.current?.focus();
        return;
      }

      if (e.key === "Escape" && document.activeElement === searchInputRef.current) {
        if (searchQuery) {
          setSearchQuery("");
        } else {
          searchInputRef.current?.blur();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [authState, searchQuery]);

  const handleLogout = useCallback(async () => {
    try {
      await logout();
    } finally {
      setData(null);
      setSearchQuery("");
      setAuthState("unauthenticated");
    }
  }, []);

  const handleRunBackup = useCallback(async () => {
    setBackingUp(true);
    try {
      const res = await runBackup();
      showToast(
        "success",
        `配置已备份：${res.filename}（当前保留 ${res.kept_count} 份归档）`,
      );
      void fetchWidgets()
        .then((w) => setWidgets(w.widgets || []))
        .catch(() => {});
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setData(null);
        setAuthState("unauthenticated");
        return;
      }
      showToast("error", err instanceof Error ? err.message : "备份失败，请检查后端权限");
    } finally {
      setBackingUp(false);
    }
  }, [showToast]);

  const filteredGroups = useMemo(() => {
    if (!data) return [];
    const kw = searchQuery.trim().toLowerCase();

    return data.groups
      .map((grp) => {
        if (!kw) return grp;
        const groupMatch = grp.name.toLowerCase().includes(kw);
        const services = groupMatch
          ? grp.services
          : grp.services.filter(
              (svc) =>
                svc.name.toLowerCase().includes(kw) ||
                svc.desc.toLowerCase().includes(kw) ||
                svc.ext_url.toLowerCase().includes(kw) ||
                svc.int_url.toLowerCase().includes(kw),
            );
        return { ...grp, services };
      })
      .filter((grp) => grp.services.length > 0);
  }, [data, searchQuery]);

  const backdrop = (
    <WallpaperBackdrop
      enabled={appearance.wallpaperEnabled}
      wallpaper={wallpaper}
      captionVisible={appearance.wallpaperCaptionVisible}
      onHideCaption={() => appearance.setWallpaperCaptionVisible(false)}
      onLoadedChange={setWallpaperLoaded}
    />
  );

  if (authState === "checking") {
    return (
      <div className="relative min-h-screen flex items-center justify-center">
        {backdrop}
        <div className="flex items-center gap-3 rounded-full border border-white/50 dark:border-white/10 bg-white/75 dark:bg-zinc-900/75 backdrop-blur-md px-4 py-2 text-xs font-mono text-slate-600 dark:text-zinc-400 shadow-xs">
          <span
            className="h-2 w-2 rounded-full animate-pulse"
            style={{ backgroundColor: "var(--fn-accent)" }}
          />
          <span>正在连接 fast_navigate...</span>
        </div>
      </div>
    );
  }

  if (authState === "unauthenticated" || !data) {
    return (
      <>
        {backdrop}
        <LoginPage
          onSuccess={() => void refreshAll()}
          appearance={appearance}
          wallpaperActive={wallpaperActive}
        />
      </>
    );
  }

  return (
    <div className="relative min-h-screen flex flex-col text-slate-900 dark:text-zinc-100">
      {backdrop}

      <Header
        site={data.site}
        mode={mode}
        onModeChange={handleModeChange}
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        searchInputRef={searchInputRef}
        gatewayPingMs={gatewayPingMs}
        nodes={data.nodes}
        refreshing={refreshing}
        isPageVisible={isPageVisible}
        onRefresh={() => void refreshAll()}
        onLogout={() => void handleLogout()}
        appearance={appearance}
        wallpaperActive={wallpaperActive}
        backingUp={backingUp}
        onRunBackup={handleRunBackup}
        onOpenPlugins={() => setPluginsOpen(true)}
      />

      <PluginsModal open={pluginsOpen} onClose={() => setPluginsOpen(false)} />

      {/* Toast Feedback */}
      {toast && (
        <div className="fixed top-20 right-4 z-50 max-w-sm animate-fade-in">
          <div
            className={`flex items-center gap-2.5 rounded-xl border px-3.5 py-2.5 text-xs font-medium shadow-lg backdrop-blur-xl ${
              toast.type === "success"
                ? "border-emerald-500/30 bg-white/92 dark:bg-zinc-900/92 text-emerald-700 dark:text-emerald-300"
                : "border-rose-500/30 bg-white/92 dark:bg-zinc-900/92 text-rose-700 dark:text-rose-300"
            }`}
          >
            {toast.type === "success" ? (
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-500" />
            ) : (
              <XCircle className="h-4 w-4 shrink-0 text-rose-500" />
            )}
            <span>{toast.message}</span>
          </div>
        </div>
      )}

      <main className="flex-1 mx-auto w-full max-w-7xl px-4 sm:px-6 lg:px-8 py-7 space-y-7">
        {data.config_error && (
          <div
            className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-xs ${
              wallpaperActive
                ? "border-rose-400/50 bg-rose-50/90 dark:bg-rose-950/75 backdrop-blur-md text-rose-900 dark:text-rose-200"
                : "border-rose-300/80 dark:border-rose-500/30 bg-rose-50 dark:bg-rose-500/10 text-rose-900 dark:text-rose-200"
            }`}
          >
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-rose-500" />
            <div className="space-y-0.5">
              <p className="font-semibold">
                配置热重载失败（已自动保留上一次有效配置继续运行）
              </p>
              <p className="font-mono text-[11px] opacity-90">{data.config_error}</p>
            </div>
          </div>
        )}

        {appearance.widgetsVisible && widgets.length > 0 && (
          <WidgetBar widgets={widgets} glass={wallpaperActive} />
        )}

        {data.using_example_config && (
          <div
            className={`flex items-center gap-2.5 rounded-xl border px-4 py-2.5 text-xs ${
              wallpaperActive
                ? "border-amber-400/50 bg-amber-50/85 dark:bg-amber-950/70 backdrop-blur-md text-amber-900 dark:text-amber-200"
                : "border-amber-300/70 dark:border-amber-500/25 bg-amber-50 dark:bg-amber-500/10 text-amber-900 dark:text-amber-200"
            }`}
          >
            <Info className="h-4 w-4 shrink-0 text-amber-500" />
            <span>
              当前正在加载示例配置（<code className="font-mono font-semibold">config/config.example.yaml</code>）。
              请将其复制为 <code className="font-mono font-semibold">config/config.yaml</code> 并替换为你的私有节点配置，修改后自动热加载并触发备份。
            </span>
          </div>
        )}

        {filteredGroups.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-20 text-center">
            <div className="flex h-12 w-12 items-center justify-center rounded-2xl border border-slate-200/90 dark:border-white/[0.1] bg-white/80 dark:bg-zinc-900/75 backdrop-blur-md text-slate-400 dark:text-zinc-500 mb-3">
              <SearchX className="h-5 w-5" />
            </div>
            <p className="text-sm font-medium text-slate-700 dark:text-zinc-200">
              未找到匹配的服务
            </p>
            <p className="mt-1 text-xs text-slate-500 dark:text-zinc-400">
              尝试更换搜索关键词，或按 Esc 清空过滤条件
            </p>
          </div>
        ) : (
          filteredGroups.map((group) => (
            <section key={group.name} className="space-y-3.5">
              <div className="flex items-center gap-2">
                <span
                  className={`inline-flex items-center gap-2 rounded-lg px-2.5 py-1 text-xs font-semibold tracking-wide ${
                    wallpaperActive
                      ? "bg-white/72 dark:bg-zinc-900/70 backdrop-blur-md border border-white/50 dark:border-white/10 text-slate-800 dark:text-zinc-100 shadow-2xs"
                      : "text-slate-600 dark:text-zinc-300 px-0 py-0"
                  }`}
                >
                  <span>{group.name}</span>
                  <span className="fn-accent-badge rounded-md border px-1.5 py-0.5 font-mono text-[10px]">
                    {group.services.length}
                  </span>
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3.5">
                {group.services.map((service) => (
                  <ServiceCard
                    key={`${group.name}-${service.name}`}
                    service={service}
                    mode={mode}
                    glass={wallpaperActive}
                  />
                ))}
              </div>
            </section>
          ))
        )}
      </main>

      <footer
        className={`border-t py-5 transition-colors ${
          wallpaperActive
            ? "border-white/40 dark:border-white/[0.08] bg-white/60 dark:bg-zinc-950/60 backdrop-blur-md"
            : "border-slate-200/80 dark:border-white/[0.06]"
        }`}
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-500 dark:text-zinc-400">
          <div className="flex items-center gap-2 font-mono">
            <span className="text-slate-800 dark:text-zinc-200 font-medium">
              {data.site.title} ({data.site.short_name || "FN"})
            </span>
            <span className="text-slate-300 dark:text-zinc-700">·</span>
            <span>v{data.site.version}</span>
          </div>
          <div className="text-[11px] text-slate-500 dark:text-zinc-500">
            纯 TCP 握手探测 · 不唤醒休眠机械硬盘 · 当前模式：
            <span className="font-medium text-slate-700 dark:text-zinc-300">
              {mode === "ext" ? "外网穿透" : "局域网内网"}
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
