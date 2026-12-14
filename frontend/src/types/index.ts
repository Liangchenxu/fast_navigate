export type ProbeStatus = "online" | "offline" | "disabled";

export type NetworkMode = "ext" | "int";

export type ThemeMode = "light" | "dark";

export type WidgetStatus = "ok" | "warn" | "error" | "neutral";

export type PluginKind = "probe" | "wallpaper" | "widget" | "hook";

export interface SiteInfo {
  title: string;
  short_name: string;
  subtitle: string;
  poll_interval: number;
  version: string;
}

export interface NodeStatus {
  name: string;
  probe?: string;
  status: ProbeStatus;
  latency_ms: number | null;
}

export interface ServiceItem {
  name: string;
  desc: string;
  icon: string;
  ext_url: string;
  int_url: string;
}

export interface ServiceGroup {
  name: string;
  services: ServiceItem[];
}

export interface StatusResponse {
  site: SiteInfo;
  schema_version?: number;
  using_example_config: boolean;
  config_error?: string | null;
  checked_at: number;
  nodes: NodeStatus[];
  groups: ServiceGroup[];
}

export interface WallpaperResponse {
  ok: boolean;
  url: string | null;
  title: string;
  copyright: string;
  provider: string;
  date: string;
  fallback: boolean;
}

export interface BackupRunResponse {
  ok: boolean;
  filename: string;
  created_at: string;
  reason: string;
  kept_count: number;
  included_env: boolean;
}

export interface WidgetPayload {
  id: string;
  title: string;
  value: string;
  unit?: string | null;
  status: WidgetStatus;
  subtitle?: string | null;
  icon: string;
  href?: string | null;
}

export interface WidgetsResponse {
  widgets: WidgetPayload[];
}

export interface PluginInfo {
  name: string;
  version: string;
  author: string;
  description: string;
  kind: PluginKind;
  source: "builtin" | "external";
  enabled: boolean;
}

export interface PluginsResponse {
  total: number;
  plugins_dir: string;
  load_errors: string[];
  categories: Record<PluginKind, PluginInfo[]>;
}
