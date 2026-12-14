import type {
  BackupRunResponse,
  PluginsResponse,
  StatusResponse,
  WallpaperResponse,
  WidgetsResponse,
} from "../types";

export class ApiError extends Error {
  status: number;
  retryAfter?: number;
  remainingAttempts?: number;

  constructor(
    message: string,
    status: number,
    retryAfter?: number,
    remainingAttempts?: number,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.retryAfter = retryAfter;
    this.remainingAttempts = remainingAttempts;
  }
}

export async function login(password: string): Promise<void> {
  const res = await fetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
    body: JSON.stringify({ password }),
  });

  if (!res.ok) {
    let detail = "登录失败，请重试";
    let retryAfter: number | undefined;
    let remainingAttempts: number | undefined;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
      if (typeof body?.retry_after === "number") retryAfter = body.retry_after;
      if (typeof body?.remaining_attempts === "number") {
        remainingAttempts = body.remaining_attempts;
      }
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(detail, res.status, retryAfter, remainingAttempts);
  }
}

export async function logout(): Promise<void> {
  await fetch("/api/auth/logout", {
    method: "POST",
    credentials: "same-origin",
  });
}

export async function fetchStatus(): Promise<StatusResponse> {
  const res = await fetch("/api/status", {
    method: "GET",
    credentials: "same-origin",
    cache: "no-store",
  });

  if (!res.ok) {
    throw new ApiError("未登录或会话已过期", res.status);
  }
  return (await res.json()) as StatusResponse;
}

export async function measureGatewayPing(): Promise<number | null> {
  const start = performance.now();
  try {
    const res = await fetch(`/api/ping?t=${Date.now()}`, {
      method: "GET",
      cache: "no-store",
      credentials: "same-origin",
    });
    if (!res.ok) return null;
    await res.json();
    return Math.max(1, Math.round(performance.now() - start));
  } catch {
    return null;
  }
}

export async function fetchDailyWallpaper(): Promise<WallpaperResponse | null> {
  try {
    const res = await fetch("/api/wallpaper/daily", {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
    });
    if (!res.ok) return null;
    return (await res.json()) as WallpaperResponse;
  } catch {
    return null;
  }
}

export async function runBackup(): Promise<BackupRunResponse> {
  const res = await fetch("/api/backup/run", {
    method: "POST",
    credentials: "same-origin",
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(
      typeof body?.detail === "string" ? body.detail : "备份失败",
      res.status,
    );
  }
  return body as BackupRunResponse;
}

export function getBackupDownloadUrl(): string {
  return "/api/backup/download";
}

export async function fetchWidgets(): Promise<WidgetsResponse> {
  const res = await fetch("/api/widgets", {
    method: "GET",
    credentials: "same-origin",
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiError("获取小组件失败", res.status);
  }
  return (await res.json()) as WidgetsResponse;
}

export async function fetchPlugins(): Promise<PluginsResponse> {
  const res = await fetch("/api/plugins", {
    method: "GET",
    credentials: "same-origin",
    cache: "no-store",
  });
  if (!res.ok) {
    throw new ApiError("获取插件列表失败", res.status);
  }
  return (await res.json()) as PluginsResponse;
}
