import { ArrowUpRight } from "lucide-react";
import type { NetworkMode, ServiceItem } from "../types";
import { IconRenderer } from "./IconRenderer";

interface ServiceCardProps {
  service: ServiceItem;
  mode: NetworkMode;
  glass?: boolean;
}

function formatHost(url: string): string {
  if (!url) return "未配置地址";
  try {
    const parsed = new URL(url);
    return parsed.host;
  } catch {
    return url.replace(/^https?:\/\//, "").split("/")[0] || url;
  }
}

export function ServiceCard({ service, mode, glass = false }: ServiceCardProps) {
  const targetUrl = mode === "ext" ? service.ext_url : service.int_url;
  const hasUrl = Boolean(targetUrl);

  const surfaceClass = glass
    ? "border-white/55 dark:border-white/[0.12] bg-white/76 dark:bg-zinc-900/72 backdrop-blur-xl shadow-[0_4px_20px_-6px_rgba(15,23,42,0.12)] dark:shadow-none hover:bg-white/92 dark:hover:bg-zinc-900/88"
    : "border-slate-200/85 dark:border-white/[0.08] bg-white dark:bg-zinc-900/65 shadow-[0_1px_3px_rgba(15,23,42,0.04)] dark:shadow-none hover:bg-white dark:hover:bg-zinc-900/90";

  const cardContent = (
    <>
      <div className="flex items-start justify-between gap-2.5">
        <div className="flex items-center gap-3 min-w-0">
          <div className="fn-accent-badge flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition-transform duration-200 group-hover:scale-105">
            <IconRenderer name={service.icon} className="h-4 w-4" />
          </div>
          <div className="min-w-0">
            <h3 className="truncate text-sm font-semibold text-slate-900 dark:text-zinc-100 transition">
              {service.name}
            </h3>
            <p className="truncate font-mono text-[11px] text-slate-500 dark:text-zinc-400 mt-0.5">
              {formatHost(targetUrl)}
            </p>
          </div>
        </div>

        {hasUrl && (
          <ArrowUpRight
            className="h-4 w-4 shrink-0 mt-0.5 opacity-0 -translate-x-0.5 translate-y-0.5 group-hover:opacity-100 group-hover:translate-x-0 group-hover:translate-y-0 transition-all"
            style={{ color: "var(--fn-accent)" }}
          />
        )}
      </div>

      {service.desc && (
        <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-slate-600 dark:text-zinc-400 group-hover:text-slate-800 dark:group-hover:text-zinc-200 transition">
          {service.desc}
        </p>
      )}
    </>
  );

  const baseClass = `group relative flex flex-col justify-between rounded-xl border p-4 transition-all duration-200 ${surfaceClass}`;

  if (!hasUrl) {
    return (
      <div className={`${baseClass} opacity-60 cursor-not-allowed`}>
        {cardContent}
      </div>
    );
  }

  return (
    <a
      href={targetUrl}
      target="_blank"
      rel="noopener noreferrer"
      className={`${baseClass} fn-card-hover hover:-translate-y-0.5 focus:outline-none`}
    >
      {cardContent}
    </a>
  );
}
