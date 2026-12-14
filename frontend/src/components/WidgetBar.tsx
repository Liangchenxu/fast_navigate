import { ArrowUpRight } from "lucide-react";
import type { WidgetPayload, WidgetStatus } from "../types";
import { IconRenderer } from "./IconRenderer";

interface WidgetBarProps {
  widgets: WidgetPayload[];
  glass?: boolean;
}

const STATUS_DOT: Record<WidgetStatus, string> = {
  ok: "bg-emerald-500 dark:bg-emerald-400 shadow-[0_0_8px_rgba(16,185,129,0.55)]",
  warn: "bg-amber-500 dark:bg-amber-400 shadow-[0_0_8px_rgba(245,158,11,0.5)]",
  error: "bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.55)]",
  neutral: "bg-slate-400 dark:bg-zinc-500",
};

export function WidgetBar({ widgets, glass = false }: WidgetBarProps) {
  if (widgets.length === 0) return null;

  const cardSurface = glass
    ? "border-white/55 dark:border-white/[0.12] bg-white/74 dark:bg-zinc-900/70 backdrop-blur-xl shadow-[0_4px_20px_-8px_rgba(15,23,42,0.12)] dark:shadow-none"
    : "border-slate-200/85 dark:border-white/[0.08] bg-white dark:bg-zinc-900/65 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:shadow-none";

  return (
    <section aria-label="插件小组件" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
      {widgets.map((w) => {
        const inner = (
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5 text-[11px] font-medium text-slate-500 dark:text-zinc-400">
                <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${STATUS_DOT[w.status] || STATUS_DOT.neutral}`} />
                <span className="truncate">{w.title}</span>
              </div>
              <div className="mt-1.5 flex items-baseline gap-1 font-mono tabular-nums">
                <span className="text-lg font-semibold tracking-tight text-slate-900 dark:text-zinc-100 truncate">
                  {w.value}
                </span>
                {w.unit && (
                  <span className="text-xs text-slate-500 dark:text-zinc-400 shrink-0">
                    {w.unit}
                  </span>
                )}
              </div>
              {w.subtitle && (
                <p className="mt-1 truncate text-[11px] text-slate-500 dark:text-zinc-400">
                  {w.subtitle}
                </p>
              )}
            </div>

            <div className="flex flex-col items-end justify-between gap-2 shrink-0">
              <div className="fn-accent-badge flex h-8 w-8 items-center justify-center rounded-lg border">
                <IconRenderer name={w.icon} className="h-3.5 w-3.5" />
              </div>
              {w.href && (
                <ArrowUpRight
                  className="h-3.5 w-3.5 opacity-60 group-hover:opacity-100 transition"
                  style={{ color: "var(--fn-accent)" }}
                />
              )}
            </div>
          </div>
        );

        const baseClass = `group rounded-xl border px-3.5 py-3 transition-all duration-200 ${cardSurface}`;

        if (w.href) {
          return (
            <a
              key={w.id}
              href={w.href}
              target="_blank"
              rel="noopener noreferrer"
              className={`${baseClass} fn-card-hover hover:-translate-y-0.5`}
            >
              {inner}
            </a>
          );
        }

        return (
          <div key={w.id} className={baseClass}>
            {inner}
          </div>
        );
      })}
    </section>
  );
}
