import { useEffect, useState } from "react";
import { EyeOff, Image as ImageIcon } from "lucide-react";
import type { WallpaperResponse } from "../types";

interface WallpaperBackdropProps {
  enabled: boolean;
  wallpaper: WallpaperResponse | null;
  captionVisible: boolean;
  onHideCaption: () => void;
  onLoadedChange?: (loaded: boolean) => void;
}

export function WallpaperBackdrop({
  enabled,
  wallpaper,
  captionVisible,
  onHideCaption,
  onLoadedChange,
}: WallpaperBackdropProps) {
  const [loadedUrl, setLoadedUrl] = useState<string | null>(null);
  const targetUrl = enabled && wallpaper?.ok && wallpaper.url ? wallpaper.url : null;
  const isImageReady = Boolean(targetUrl && loadedUrl === targetUrl);

  useEffect(() => {
    if (!targetUrl) {
      onLoadedChange?.(false);
      return;
    }
    let cancelled = false;
    const img = new window.Image();
    img.onload = () => {
      if (!cancelled) {
        setLoadedUrl(targetUrl);
        onLoadedChange?.(true);
      }
    };
    img.onerror = () => {
      if (!cancelled) {
        setLoadedUrl(null);
        onLoadedChange?.(false);
      }
    };
    img.src = targetUrl;
    return () => {
      cancelled = true;
    };
  }, [targetUrl, onLoadedChange]);

  const captionText = wallpaper?.copyright || wallpaper?.title || "";

  return (
    <>
      {/* Base Soft Gradient Fallback */}
      <div
        aria-hidden="true"
        className="fixed inset-0 -z-20 fn-bg-fallback-light dark:fn-bg-fallback-dark transition-colors duration-300"
      />

      {/* Daily Wallpaper Layer */}
      {targetUrl && (
        <div
          aria-hidden="true"
          className={`fixed inset-0 -z-10 bg-cover bg-center bg-no-repeat transition-opacity duration-700 ${
            isImageReady ? "opacity-100" : "opacity-0"
          }`}
          style={{ backgroundImage: `url("${targetUrl}")` }}
        >
          {/* Adaptive Readability Scrim */}
          <div className="absolute inset-0 bg-slate-50/42 dark:bg-zinc-950/60 transition-colors duration-300" />
        </div>
      )}

      {/* Optional Wallpaper Copyright / Title Caption */}
      {isImageReady && captionVisible && captionText && (
        <div className="fixed bottom-3 right-3 z-20 hidden sm:flex items-center gap-2 max-w-md rounded-full border border-white/50 dark:border-white/15 bg-white/72 dark:bg-zinc-900/72 backdrop-blur-md px-3 py-1.5 text-[11px] text-slate-700 dark:text-zinc-300 shadow-sm">
          <ImageIcon className="h-3 w-3 shrink-0 opacity-70" />
          <span className="truncate" title={captionText}>
            {captionText}
          </span>
          <button
            type="button"
            onClick={onHideCaption}
            title="隐藏壁纸信息"
            aria-label="隐藏壁纸信息"
            className="ml-0.5 text-slate-500 hover:text-slate-900 dark:text-zinc-400 dark:hover:text-zinc-100 transition cursor-pointer"
          >
            <EyeOff className="h-3 w-3" />
          </button>
        </div>
      )}
    </>
  );
}
