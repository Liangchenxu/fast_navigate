<div align="center">

# fast_navigate (FN)

**Lightweight Self-Hosted Homelab Navigation & Pluggable Telemetry Micro-Framework**  
面向 Homelab / 内网穿透（FRP）用户的轻量级自托管导航与插件遥测微框架

[![CI](https://img.shields.io/github/actions/workflow/status/Liangchenxu/fast_navigate/ci.yml?label=CI&style=flat-square)](./.github/workflows/ci.yml)
[![Docker Multi-Arch](https://img.shields.io/badge/Docker-amd64%20%7C%20arm64-2496ED?style=flat-square&logo=docker&logoColor=white)](./.github/workflows/docker-publish.yml)
[![Version](https://img.shields.io/badge/version-v2.0.0-2563eb?style=flat-square)](./backend/app/__init__.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-10b981?style=flat-square)](./LICENSE)

</div>

---

## 核心差异化特性

- **双跳按需遥测 & 防机械硬盘唤醒（Zero HDD Spin-up）**
  - **本地 ↔ 网关 RTT**：浏览器直测至部署服务器的响应延迟。
  - **网关 ↔ 核心节点**：仅对 `config.yaml` 中 `nodes` 定义的核心后台节点（建议优先填写 OMV / 软路由 Web 后台端口而非 SSH）发起**纯异步 TCP 三次握手（建连即断）**，绝不向 NAS 发送 HTTP 内容抓取或磁盘目录遍历请求。
  - **纯净导航卡片 + 默认按需探测（`poll_interval: 0`）**：移除单服务冗余探针，默认仅在打开页面与手动点击「刷新」时测一次，最大限度保护机械硬盘休眠与系统日志清洁。
- **FN v2.0 标准插件微框架（4 大扩展协议）**
  - **探测插件（`BaseProbe`）**：内置 `tcp`（默认）、`http_head`（可选），支持外部自定义协议探测。
  - **壁纸源插件（`BaseWallpaperProvider`）**：内置 `bing`（按自然日缓存）、`custom_url`（直链/JSON/Picsum）、`local_dir`（本地目录按日轮换）。
  - **服务端驱动小组件（`BaseWidget` · Server-Driven UI）**：后端编写几十行 Python 返回 `WidgetPayload`，前端自动渲染毛玻璃微卡片，**无需改动一行 React 代码**；内置 `gateway_runtime` 与 `backup_status` 两个零硬盘唤醒小组件。
  - **异步事件总线与钩子（`EventBus` & `BaseHook`）**：非阻塞分发 `on_node_offline`、`on_node_recovered`、`on_auth_locked`、`on_backup_created`，内置通用 `webhook` 插件，零代码接入 Bark、企微、飞书、Discord、Telegram、Ntfy。
  - **外部目录热发现**：将 `.py` 插件放入宿主机 `./plugins` 挂载目录重启即生效，无需修改核心代码或重编镜像。
- **Pydantic v2 强校验配置引擎 + 热重载容错防炸**
  - 支持 `schema_version: 2` 并平滑兼容 v1 旧版配置；YAML 改错缩进或字段越界时自动**保留上一次有效配置继续运行**，并在顶部展示温和的报错定位条。
- **清爽高颜值体验 & 安全优先**
  - 默认明亮清爽**浅色模式** + 一键浅色/深色切换 + 6 套预设配色与自由取色器 + 必应每日一图毛玻璃质感。
  - 强制登录密码墙（`HttpOnly` + `SameSite=Lax` HMAC Cookie、支持明文 / `sha256:` / `pbkdf2_sha256:`、单 IP 连续输错 5 次锁定 5 分钟）。
- **独立备份输出目录（无缝对接 `rsync`）**
  - 自动在 `BACKUP_DIR` 输出带时间戳的 `fn-backup-YYYYMMDD-HHMMSS.tar.gz` 与 `latest/config.yaml` 最新镜像目录，支持配置变更自动备份、旧包自动轮转清理与前端一键备份/下载（前端下载绝不暴露 `.env`）。

---

## 系统架构

```mermaid
flowchart TB
    Browser["浏览器 (PC / 移动端)<br/>React + TypeScript + Glassmorphism UI"]
    Browser -- "GET /api/ping (RTT)<br/>GET /api/wallpaper/daily" --> API
    Browser -- "HttpOnly Cookie<br/>/api/status · /api/widgets · /api/plugins" --> API

    subgraph Container["fast_navigate (FN) 单容器 (:3002)"]
        API["FastAPI 核心网关 & 密码墙"]
        CFG["Pydantic v2 配置引擎<br/>(mtime 热加载 + 错误回退)"]
        PM["PluginManager 自动发现引擎"]
        EB["异步 EventBus 事件总线"]
        BM["BackupManager 独立备份器"]

        API --> CFG
        API --> PM
        API --> EB
        API --> BM
    end

    CFG -. "只读挂载" .-> HostCfg["./config/config.yaml"]
    PM -. "外部插件挂载" .-> HostPlug["./plugins/*.py"]
    BM -. "独立目录输出" .-> HostBak["./backups/ (tar.gz + latest/)"]
    PM -- "BaseProbe (纯 TCP 握手)" --> Nodes["OMV 后台 / 软路由 / FRP 隧道"]
    EB -- "BaseHook (Webhook)" --> Notify["Bark / 飞书 / 企微 / Ntfy"]
```

---

## Docker 一键部署

### 1. 准备配置文件与环境变量

```bash
cp .env.example .env
cp config/config.example.yaml config/config.yaml
mkdir -p backups plugins
```

修改 `.env` 中的 `PANEL_PASSWORD` 与 `SECRET_KEY`：

```bash
# 生成 64 位随机 SECRET_KEY
python3 -c "import secrets; print(secrets.token_hex(32))"

# 可选：生成 SHA-256 密码哈希（避免 .env 存放明文密码）
python3 -c "import hashlib, getpass; print('sha256:' + hashlib.sha256(getpass.getpass().encode()).hexdigest())"
```

### 2. 启动容器

```bash
docker compose up -d --build
```

访问 `http://<你的服务器地址>:3002` 即可解锁进入面板。

> 通过 HTTPS 反向代理（Nginx / Caddy / Cloudflare）对外提供服务时，请在 `.env` 中设置 `COOKIE_SECURE=true` 与 `TRUST_PROXY=true`。

---

## 源码本地开发与测试

```bash
# 1. 构建前端
cd frontend
npm install
npm run build
cd ..

# 2. 安装 Python 依赖（含 pytest）
python -m venv .venv
# Windows: .\.venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements-dev.txt

# 3. 运行全量自动化测试
pytest -v

# 4. 启动本地服务预览
uvicorn backend.app.main:app --host 127.0.0.1 --port 3002
```

---

## `rsync` 备份最佳实践

FN 将备份目录与代码/运行目录彻底解耦，默认挂载 `./backups:/app/backups`：

```text
backups/
├── latest/
│   ├── config.yaml          # 始终保持最新，适合直接 rsync 增量同步
│   └── backup_meta.json
├── fn-backup-20261214-190000.tar.gz
└── fn-backup-20261214-191500.tar.gz
```

你可以在 `docker-compose.yml` 中将左侧 `./backups` 映射到宿主机统一备份目录（如 `/srv/backups/fast_navigate:/app/backups`），然后将其加入定时 `rsync` 白名单：

```bash
rsync -avz --delete /srv/backups/fast_navigate/latest/ backup-target:/backups/fn/
```

---

## 插件开发

想在 5 分钟内编写一个自定义探测协议、服务端小组件或告警钩子？请阅读完整开发手册：  
👉 **[插件开发指南 (docs/PLUGIN_DEVELOPMENT.md)](./docs/PLUGIN_DEVELOPMENT.md)**  
并参考 [plugins/examples/](./plugins/examples/) 中的可复制模板。

---

## Roadmap

- [x] **v1.0**：单容器密码墙、双链路纯 TCP 探测、内外网一键切换
- [x] **v1.1**：默认浅色毛玻璃 UI、自定义主题配色、必应每日一图、独立备份输出目录
- [x] **v2.0**：Pydantic v2 配置容错引擎、4 大标准插件协议（Probe / Wallpaper / SDUI Widget / EventBus Hook）、`pytest` 测试套件与多架构 CI/CD
- [ ] **v2.1**：插件市场清单导入（URL/Git 一键拉取社区插件）与多语言（中/英）切换
- [ ] **v2.2**：WebAuthn / Passkey 无密码快捷登录支持

---

## License

[MIT](./LICENSE)
