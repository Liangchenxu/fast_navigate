import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowRight,
  Eye,
  EyeOff,
  Lock,
  Moon,
  ShieldAlert,
  Sun,
} from "lucide-react";
import { ApiError, login } from "../api/client";
import type { AppearanceState } from "../hooks/useAppearance";
import { AppearanceMenu } from "./AppearanceMenu";

interface LoginPageProps {
  onSuccess: () => void;
  appearance: AppearanceState;
  wallpaperActive: boolean;
}

export function LoginPage({
  onSuccess,
  appearance,
  wallpaperActive,
}: LoginPageProps) {
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lockSeconds, setLockSeconds] = useState(0);

  useEffect(() => {
    if (lockSeconds <= 0) return;
    const timer = window.setInterval(() => {
      setLockSeconds((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [lockSeconds]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!password.trim() || submitting || lockSeconds > 0) return;

    setSubmitting(true);
    setError(null);
    try {
      await login(password);
      setPassword("");
      onSuccess();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
        if (err.status === 429 && err.retryAfter) {
          setLockSeconds(err.retryAfter);
        }
      } else {
        setError("无法连接到服务端，请稍后重试");
      }
    } finally {
      setSubmitting(false);
    }
  };

  const cardSurface = wallpaperActive
    ? "border-white/60 dark:border-white/[0.14] bg-white/78 dark:bg-zinc-900/72 backdrop-blur-xl shadow-[0_24px_70px_-20px_rgba(15,23,42,0.28)] dark:shadow-[0_24px_80px_-24px_rgba(0,0,0,0.85)]"
    : "border-slate-200/90 dark:border-white/[0.09] bg-white/95 dark:bg-zinc-900/80 backdrop-blur-md shadow-[0_20px_60px_-20px_rgba(15,23,42,0.14)] dark:shadow-[0_24px_80px_-24px_rgba(0,0,0,0.85)]";

  const topBtnSurface = wallpaperActive
    ? "border-white/55 dark:border-white/[0.12] bg-white/70 dark:bg-zinc-900/65 backdrop-blur-md hover:bg-white/90 dark:hover:bg-zinc-900/90"
    : "border-slate-200/90 dark:border-white/[0.09] bg-white dark:bg-zinc-900/80 hover:border-slate-300 dark:hover:border-white/[0.18]";

  return (
    <div className="relative min-h-screen flex flex-col items-center justify-center px-4 py-12">
      {/* Top-Right Theme & Appearance Controls */}
      <div className="fixed top-4 right-4 z-30 flex items-center gap-2">
        <AppearanceMenu appearance={appearance} glass={wallpaperActive} />
        <button
          type="button"
          onClick={appearance.toggleTheme}
          title={appearance.theme === "light" ? "切换至深色模式" : "切换至浅色模式"}
          aria-label={appearance.theme === "light" ? "切换至深色模式" : "切换至浅色模式"}
          className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border text-slate-700 dark:text-zinc-200 transition cursor-pointer ${topBtnSurface}`}
        >
          {appearance.theme === "light" ? (
            <Moon className="h-3.5 w-3.5" />
          ) : (
            <Sun className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      <div className="w-full max-w-sm">
        <div className={`rounded-2xl border p-7 transition-all duration-300 ${cardSurface}`}>
          <div className="flex items-center gap-3 mb-6">
            <div
              className="relative flex h-10 w-10 items-center justify-center rounded-xl font-mono text-sm font-bold tracking-tight shadow-sm"
              style={{
                backgroundColor: "var(--fn-accent)",
                color: "var(--fn-accent-fg)",
              }}
            >
              FN
              <span className="absolute -top-0.5 -right-0.5 h-2.5 w-2.5 rounded-full border-2 border-white dark:border-zinc-900 bg-emerald-400" />
            </div>
            <div>
              <h1 className="text-base font-semibold tracking-tight text-slate-900 dark:text-zinc-100">
                fast_navigate
              </h1>
              <p className="text-xs text-slate-500 dark:text-zinc-400">
                私有节点导航面板 · 请验证访问权限
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="fn-password"
                className="block text-xs font-medium text-slate-600 dark:text-zinc-300 mb-2"
              >
                访问密码
              </label>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400 dark:text-zinc-500" />
                <input
                  id="fn-password"
                  type={showPassword ? "text" : "password"}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="输入面板访问密码"
                  autoFocus
                  autoComplete="current-password"
                  disabled={submitting || lockSeconds > 0}
                  className="fn-accent-focus w-full rounded-xl border border-slate-200/90 dark:border-white/[0.12] bg-white/85 dark:bg-zinc-950/75 pl-10 pr-10 py-2.5 text-sm text-slate-900 dark:text-zinc-100 placeholder:text-slate-400 dark:placeholder:text-zinc-500 transition disabled:opacity-50"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  tabIndex={-1}
                  aria-label={showPassword ? "隐藏密码" : "显示密码"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 dark:text-zinc-500 dark:hover:text-zinc-300 transition cursor-pointer"
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-xl border border-rose-500/25 bg-rose-500/10 px-3 py-2.5 text-xs text-rose-600 dark:text-rose-300">
                <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5 text-rose-500 dark:text-rose-400" />
                <span>
                  {lockSeconds > 0
                    ? `尝试次数过多，已暂时锁定（剩余 ${lockSeconds} 秒）`
                    : error}
                </span>
              </div>
            )}

            <button
              type="submit"
              disabled={!password.trim() || submitting || lockSeconds > 0}
              className="fn-accent-btn group w-full flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium shadow-sm active:scale-[0.99] transition disabled:opacity-45 disabled:cursor-not-allowed cursor-pointer"
            >
              <span>
                {submitting
                  ? "验证中..."
                  : lockSeconds > 0
                    ? `已锁定 (${lockSeconds}s)`
                    : "解锁面板"}
              </span>
              {!submitting && lockSeconds === 0 && (
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
              )}
            </button>
          </form>
        </div>

        <p
          className={`mt-5 text-center text-[11px] font-mono ${
            wallpaperActive
              ? "text-slate-700 dark:text-zinc-300 drop-shadow-xs"
              : "text-slate-500 dark:text-zinc-500"
          }`}
        >
          fast_navigate (FN) · Protected by HttpOnly Session
        </p>
      </div>
    </div>
  );
}
