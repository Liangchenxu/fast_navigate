import { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  BellRing,
  Image as ImageIcon,
  LayoutGrid,
  Loader2,
  Puzzle,
  X,
} from "lucide-react";
import { fetchPlugins } from "../api/client";
import type { PluginKind, PluginsResponse } from "../types";

interface PluginsModalProps {
  open: boolean;
  onClose: () => void;
}

const CATEGORY_META: {
  key: PluginKind;
  label: string;
  desc: string;
  icon: typeof Activity;
}[] = [
  {
    key: "probe",
    label: "探测插件 (Probe)",
    desc: "核心节点连通性与延迟协议扩展",
    icon: Activity,
  },
  {
    key: "wallpaper",
    label: "壁纸源插件 (Wallpaper)",
    desc: "每日一图、自定义图床或本地目录轮换",
    icon: ImageIcon,
  },
  {
    key: "widget",
    label: "服务端小组件 (Widget · SDUI)",
    desc: "零前端代码自动渲染的遥测微卡片",
    icon: LayoutGrid,
  },
  {
    key: "hook",
    label: "生命周期钩子 (Hook · EventBus)",
    desc: "节点离线/恢复、锁定与备份异步事件订阅",
    icon: BellRing,
  },
];

export function PluginsModal({ open, onClose }: PluginsModalProps) {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<PluginsResponse | null>(null);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    void fetchPlugins()
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "加载插件列表失败");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => {
      cancelled = true;
      document.removeEventListener("keydown", onKey);
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/45 dark:bg-black/65 backdrop-blur-xs"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-label="插件与扩展"
        className="w-full max-w-2xl max-h-[82vh] flex flex-col rounded-2xl border border-slate-200/90 dark:border-white/[0.12] bg-white/95 dark:bg-zinc-900/95 backdrop-blur-xl shadow-2xl overflow-hidden"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-slate-200/80 dark:border-white/[0.08] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <div className="fn-accent-badge flex h-8 w-8 items-center justify-center rounded-lg border">
              <Puzzle className="h-4 w-4" />
            </div>
            <div>
              <h2 className="text-sm font-semibold text-slate-900 dark:text-zinc-100">
                插件与扩展生态
              </h2>
              <p className="text-[11px] text-slate-500 dark:text-zinc-400">
                {data
                  ? `已自动发现 ${data.total} 个插件（支持内置与外部挂载目录）`
                  : "FN v2.0 标准插件微框架"}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="关闭"
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-white/[0.08] dark:hover:text-zinc-100 transition cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-5">
          {loading && (
            <div className="flex items-center justify-center py-12 text-xs text-slate-500 dark:text-zinc-400 gap-2">
              <Loader2 className="h-4 w-4 animate-spin" style={{ color: "var(--fn-accent)" }} />
              <span>正在加载插件注册表...</span>
            </div>
          )}

          {error && (
            <div className="rounded-xl border border-rose-500/25 bg-rose-500/10 px-4 py-3 text-xs text-rose-600 dark:text-rose-300">
              {error}
            </div>
          )}

          {!loading && data && (
            <>
              {data.load_errors.length > 0 && (
                <div className="rounded-xl border border-amber-400/40 bg-amber-50/90 dark:bg-amber-950/40 px-3.5 py-2.5 text-xs text-amber-800 dark:text-amber-200 space-y-1">
                  <div className="flex items-center gap-1.5 font-medium">
                    <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                    <span>部分外部插件加载异常（已自动跳过，不影响核心运行）</span>
                  </div>
                  {data.load_errors.map((msg, i) => (
                    <p key={i} className="font-mono text-[11px] opacity-85">
                      {msg}
                    </p>
                  ))}
                </div>
              )}

              {CATEGORY_META.map((cat) => {
                const Icon = cat.icon;
                const list = data.categories[cat.key] || [];
                return (
                  <div key={cat.key} className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Icon className="h-3.5 w-3.5 text-slate-500 dark:text-zinc-400" />
                        <h3 className="text-xs font-semibold text-slate-800 dark:text-zinc-200">
                          {cat.label}
                        </h3>
                      </div>
                      <span className="text-[11px] text-slate-400 dark:text-zinc-500">
                        {cat.desc}
                      </span>
                    </div>

                    {list.length === 0 ? (
                      <p className="rounded-xl border border-dashed border-slate-200 dark:border-white/[0.08] px-3 py-2 text-xs text-slate-400 dark:text-zinc-500">
                        暂无该类别插件
                      </p>
                    ) : (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        {list.map((p) => (
                          <div
                            key={`${p.kind}-${p.name}`}
                            className="rounded-xl border border-slate-200/80 dark:border-white/[0.08] bg-slate-50/75 dark:bg-zinc-950/50 p-3 space-y-1.5"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <div className="flex items-center gap-1.5 min-w-0">
                                <span className="font-mono text-xs font-semibold text-slate-900 dark:text-zinc-100 truncate">
                                  {p.name}
                                </span>
                                <span className="font-mono text-[10px] text-slate-400 dark:text-zinc-500">
                                  v{p.version}
                                </span>
                              </div>
                              <div className="flex items-center gap-1.5 shrink-0">
                                <span
                                  className={`rounded-md px-1.5 py-0.5 text-[10px] font-medium ${
                                    p.source === "external"
                                      ? "bg-violet-500/15 text-violet-600 dark:text-violet-300"
                                      : "bg-slate-200/80 dark:bg-white/[0.08] text-slate-600 dark:text-zinc-300"
                                  }`}
                                >
                                  {p.source === "external" ? "外部" : "内置"}
                                </span>
                                <span
                                  className={`inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[10px] font-medium ${
                                    p.enabled
                                      ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-300"
                                      : "bg-slate-200/70 dark:bg-white/[0.06] text-slate-500 dark:text-zinc-400"
                                  }`}
                                >
                                  <span
                                    className={`h-1.5 w-1.5 rounded-full ${
                                      p.enabled ? "bg-emerald-500" : "bg-slate-400 dark:bg-zinc-500"
                                    }`}
                                  />
                                  {p.enabled ? "已启用" : "未启用"}
                                </span>
                              </div>
                            </div>
                            <p className="text-[11px] leading-relaxed text-slate-600 dark:text-zinc-400">
                              {p.description}
                            </p>
                            <p className="text-[10px] font-mono text-slate-400 dark:text-zinc-500">
                              Author: {p.author}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="border-t border-slate-200/80 dark:border-white/[0.08] bg-slate-50/70 dark:bg-zinc-950/50 px-5 py-3 flex items-center justify-between text-[11px] text-slate-500 dark:text-zinc-400">
          <span className="truncate font-mono">
            外部插件目录：{data?.plugins_dir || "./plugins"}
          </span>
          <span className="shrink-0 ml-3">放入 .py 文件重启即生效</span>
        </div>
      </div>
    </div>
  );
}
