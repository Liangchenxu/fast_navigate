import { useCallback, useEffect, useState } from "react";
import type { ThemeMode } from "../types";

export interface AccentPreset {
  id: string;
  label: string;
  hex: string;
}

export const ACCENT_PRESETS: AccentPreset[] = [
  { id: "blue", label: "科技蓝", hex: "#2563eb" },
  { id: "emerald", label: "翡翠绿", hex: "#059669" },
  { id: "violet", label: "紫罗兰", hex: "#7c3aed" },
  { id: "coral", label: "珊瑚橙", hex: "#ea580c" },
  { id: "amber", label: "琥珀黄", hex: "#d97706" },
  { id: "slate", label: "极简灰", hex: "#475569" },
];

const THEME_KEY = "fn_theme_mode";
const ACCENT_KEY = "fn_accent_color";
const WALLPAPER_KEY = "fn_wallpaper_enabled";
const CAPTION_KEY = "fn_wallpaper_caption";
const WIDGETS_KEY = "fn_widgets_visible";

const DEFAULT_THEME: ThemeMode = "light";
const DEFAULT_ACCENT = "#2563eb";

function parseHexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "").trim();
  const full =
    clean.length === 3
      ? clean
          .split("")
          .map((c) => c + c)
          .join("")
      : clean.padEnd(6, "0").slice(0, 6);
  const num = Number.parseInt(full, 16);
  if (Number.isNaN(num)) return [37, 99, 235];
  return [(num >> 16) & 255, (num >> 8) & 255, num & 255];
}

function getContrastForeground(r: number, g: number, b: number): string {
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance > 0.65 ? "#09090b" : "#ffffff";
}

function isValidHex(val: string | null): val is string {
  return Boolean(val && /^#[0-9a-fA-F]{6}$/.test(val));
}

function readStorage(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

function writeStorage(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // ignore storage errors
  }
}

export interface AppearanceState {
  theme: ThemeMode;
  setTheme: (mode: ThemeMode) => void;
  toggleTheme: () => void;
  accent: string;
  setAccent: (hex: string) => void;
  wallpaperEnabled: boolean;
  setWallpaperEnabled: (enabled: boolean) => void;
  wallpaperCaptionVisible: boolean;
  setWallpaperCaptionVisible: (visible: boolean) => void;
  widgetsVisible: boolean;
  setWidgetsVisible: (visible: boolean) => void;
}

export function useAppearance(): AppearanceState {
  const [theme, setThemeState] = useState<ThemeMode>(() => {
    const saved = readStorage(THEME_KEY);
    return saved === "dark" ? "dark" : DEFAULT_THEME;
  });

  const [accent, setAccentState] = useState<string>(() => {
    const saved = readStorage(ACCENT_KEY);
    return isValidHex(saved) ? saved : DEFAULT_ACCENT;
  });

  const [wallpaperEnabled, setWallpaperEnabledState] = useState<boolean>(() => {
    const saved = readStorage(WALLPAPER_KEY);
    if (saved === "false") return false;
    return true;
  });

  const [wallpaperCaptionVisible, setWallpaperCaptionVisibleState] = useState<boolean>(() => {
    const saved = readStorage(CAPTION_KEY);
    if (saved === "false") return false;
    return true;
  });

  const [widgetsVisible, setWidgetsVisibleState] = useState<boolean>(() => {
    const saved = readStorage(WIDGETS_KEY);
    if (saved === "false") return false;
    return true;
  });

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    writeStorage(THEME_KEY, theme);
  }, [theme]);

  useEffect(() => {
    const [r, g, b] = parseHexToRgb(accent);
    const fg = getContrastForeground(r, g, b);
    const root = document.documentElement;
    root.style.setProperty("--fn-accent", accent);
    root.style.setProperty("--fn-accent-rgb", `${r}, ${g}, ${b}`);
    root.style.setProperty("--fn-accent-fg", fg);
    writeStorage(ACCENT_KEY, accent);
  }, [accent]);

  const setTheme = useCallback((next: ThemeMode) => {
    setThemeState(next);
  }, []);

  const toggleTheme = useCallback(() => {
    setThemeState((prev) => (prev === "light" ? "dark" : "light"));
  }, []);

  const setAccent = useCallback((hex: string) => {
    if (isValidHex(hex)) {
      setAccentState(hex.toLowerCase());
    }
  }, []);

  const setWallpaperEnabled = useCallback((enabled: boolean) => {
    setWallpaperEnabledState(enabled);
    writeStorage(WALLPAPER_KEY, String(enabled));
  }, []);

  const setWallpaperCaptionVisible = useCallback((visible: boolean) => {
    setWallpaperCaptionVisibleState(visible);
    writeStorage(CAPTION_KEY, String(visible));
  }, []);

  const setWidgetsVisible = useCallback((visible: boolean) => {
    setWidgetsVisibleState(visible);
    writeStorage(WIDGETS_KEY, String(visible));
  }, []);

  return {
    theme,
    setTheme,
    toggleTheme,
    accent,
    setAccent,
    wallpaperEnabled,
    setWallpaperEnabled,
    wallpaperCaptionVisible,
    setWallpaperCaptionVisible,
    widgetsVisible,
    setWidgetsVisible,
  };
}
