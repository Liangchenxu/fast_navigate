import { useEffect, useRef, useState } from "react";
import { Check, Image as ImageIcon, LayoutGrid, Palette, Sparkles } from "lucide-react";
import {
  ACCENT_PRESETS,
  type AppearanceState,
} from "../hooks/useAppearance";

interface AppearanceMenuProps {
  appearance: AppearanceState;
  glass?: boolean;
}

export function AppearanceMenu({ appearance, glass = false }: AppearanceMenuProps) {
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

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        title="外观设置"
        aria-label="外观设置"
        aria-expanded={open}
        className={`inline-flex h-8 items-center gap-1.5 rounded-lg border px-2.5 text-xs font-medium text-slate-700 dark:text-zinc-200 transition cursor-pointer ${btnSurface}`}
      >
        <Palette className="h-3.5 w-3.5" style={{ color: "var(--fn-accent)" }} />
        <span className="hidden md:inline">外观</span>
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-72 rounded-2xl border border-slate-200/90 dark:border-white/[0.12] bg-white/92 dark:bg-zinc-900/92 backdrop-blur-xl p-4 shadow-xl shadow-slate-900/10 dark:shadow-black/50 z-50 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-800 dark:text-zinc-100">
              <Sparkles className="h-3.5 w-3.5" style={{ color: "var(--fn-accent)" }} />
              <span>外观设置</span>
            </div>
            <span className="font-mono text-[10px] uppercase text-slate-400 dark:text-zinc-500">
              {appearance.accent}
            </span>
          </div>

          {/* Preset Accent Colors */}
          <div className="space-y-2">
            <p className="text-[11px] font-medium text-slate-500 dark:text-zinc-400">
              主题强调色
            </p>
            <div className="grid grid-cols-3 gap-1.5">
              {ACCENT_PRESETS.map((preset) => {
                const selected =
                  appearance.accent.toLowerCase() === preset.hex.toLowerCase();
                return (
                  <button
                    key={preset.id}
                    type="button"
                    onClick={() => appearance.setAccent(preset.hex)}
                    className={`flex items-center gap-1.5 rounded-lg border px-2 py-1.5 text-xs transition cursor-pointer ${
                      selected
                        ? "border-slate-400/70 dark:border-white/30 bg-slate-100/90 dark:bg-white/10 text-slate-900 dark:text-white font-medium"
                        : "border-slate-200/80 dark:border-white/[0.08] bg-slate-50/70 dark:bg-zinc-950/40 text-slate-600 dark:text-zinc-300 hover:bg-slate-100 dark:hover:bg-white/[0.06]"
                    }`}
                  >
                    <span
                      className="flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full shadow-xs"
                      style={{ backgroundColor: preset.hex }}
                    >
                      {selected && <Check className="h-2.5 w-2.5 text-white" />}
                    </span>
                    <span className="truncate">{preset.label}</span>
                  </button>
                );
              })}
            </div>

            {/* Custom Color Picker */}
            <label className="flex items-center justify-between rounded-lg border border-slate-200/80 dark:border-white/[0.08] bg-slate-50/70 dark:bg-zinc-950/40 px-2.5 py-1.5 text-xs text-slate-600 dark:text-zinc-300 cursor-pointer hover:bg-slate-100 dark:hover:bg-white/[0.06] transition">
              <span>自定义取色器</span>
              <span className="inline-flex items-center gap-2">
                <span className="font-mono text-[11px] text-slate-500 dark:text-zinc-400">
                  {appearance.accent}
                </span>
                <input
                  type="color"
                  value={appearance.accent}
                  onChange={(e) => appearance.setAccent(e.target.value)}
                  aria-label="自定义主题颜色"
                  className="h-5 w-7 cursor-pointer rounded border-0 bg-transparent p-0"
                />
              </span>
            </label>
          </div>

          <div className="border-t border-slate-200/80 dark:border-white/[0.08] pt-3 space-y-2.5">
            {/* Daily Wallpaper Switch */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ImageIcon className="h-3.5 w-3.5 text-slate-500 dark:text-zinc-400" />
                <div>
                  <p className="text-xs font-medium text-slate-700 dark:text-zinc-200">
                    每日一图壁纸
                  </p>
                  <p className="text-[10px] text-slate-400 dark:text-zinc-500">
                    开启后自动启用毛玻璃质感
                  </p>
                </div>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={appearance.wallpaperEnabled}
                onClick={() =>
                  appearance.setWallpaperEnabled(!appearance.wallpaperEnabled)
                }
                className="relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors cursor-pointer"
                style={{
                  backgroundColor: appearance.wallpaperEnabled
                    ? "var(--fn-accent)"
                    : "rgba(148, 163, 184, 0.45)",
                }}
              >
                <span
                  className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow-xs transition-transform ${
                    appearance.wallpaperEnabled ? "translate-x-4.5" : "translate-x-1"
                  }`}
                />
              </button>
            </div>

            {/* Wallpaper Caption Toggle */}
            {appearance.wallpaperEnabled && (
              <div className="flex items-center justify-between pl-5.5">
                <span className="text-[11px] text-slate-500 dark:text-zinc-400">
                  显示右下角壁纸版权信息
                </span>
                <button
                  type="button"
                  role="switch"
                  aria-checked={appearance.wallpaperCaptionVisible}
                  onClick={() =>
                    appearance.setWallpaperCaptionVisible(
                      !appearance.wallpaperCaptionVisible,
                    )
                  }
                  className="relative inline-flex h-4.5 w-8 shrink-0 items-center rounded-full transition-colors cursor-pointer"
                  style={{
                    backgroundColor: appearance.wallpaperCaptionVisible
                      ? "var(--fn-accent)"
                      : "rgba(148, 163, 184, 0.45)",
                  }}
                >
                  <span
                    className={`inline-block h-3 w-3 transform rounded-full bg-white shadow-xs transition-transform ${
                      appearance.wallpaperCaptionVisible
                        ? "translate-x-4"
                        : "translate-x-1"
                    }`}
                  />
                </button>
              </div>
            )}

            {/* Server-Driven UI Widgets Visibility Toggle */}
            <div className="flex items-center justify-between pt-1">
              <div className="flex items-center gap-2">
                <LayoutGrid className="h-3.5 w-3.5 text-slate-500 dark:text-zinc-400" />
                <div>
                  <p className="text-xs font-medium text-slate-700 dark:text-zinc-200">
                    仪表盘小组件
                  </p>
                  <p className="text-[10px] text-slate-400 dark:text-zinc-500">
                    显示或隐藏顶部插件微卡片
                  </p>
                </div>
              </div>
              <button
                type="button"
                role="switch"
                aria-checked={appearance.widgetsVisible}
                onClick={() =>
                  appearance.setWidgetsVisible(!appearance.widgetsVisible)
                }
                className="relative inline-flex h-5 w-9 shrink-0 items-center rounded-full transition-colors cursor-pointer"
                style={{
                  backgroundColor: appearance.widgetsVisible
                    ? "var(--fn-accent)"
                    : "rgba(148, 163, 184, 0.45)",
                }}
              >
                <span
                  className={`inline-block h-3.5 w-3.5 transform rounded-full bg-white shadow-xs transition-transform ${
                    appearance.widgetsVisible ? "translate-x-4.5" : "translate-x-1"
                  }`}
                />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
