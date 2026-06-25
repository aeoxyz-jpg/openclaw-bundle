# OpenClaw 个人助理 Bundle

预配置、开盒即用的 OpenClaw 个人助理 bundle —— 常驻、轻量、**对话式**的记录器 + 日常助理，
挂在 Telegram/iMessage 上随手记一笔、提醒一下。维护者上门安装运维（D3）。

## 包含的 skill（`core/`）
- **expense-tracker** — 记账（开销 + 里程），纯流水账，不算税/报销
- **kanban** — 对话式看板（backlog / todo / doing / done）
- **reminder** — 提醒（一次性 / 每日循环 + ack，cron 推送）
- **occasions** — 节日 / 生日（确定性规则，无网络 / key）
- **morning-brief** — 每早聚合简报（occasions + 日历 + 天气 / 新闻，cron）
- **persona** — 薄人格层（静态人格卡 + 诤友预设 + 生成器，**无状态**）
- **postmaster**（可选）— 邮件/日历，接原生 Mail.app / Calendar.app

语音 I/O（本地 whisper.cpp STT + macOS `say` TTS）是纯 openclaw.json 配置、无 skill，
见 `INSTALL_WITH_CLAUDE.md` 语音段。

## 架构承重墙
**模型只抽取；所有算术、校验、写库走确定性脚本。** LLM 走 Ollama Cloud
（文本 `glm-5.2:cloud`、收据 vision `gemini-3-flash-preview:cloud`）。详见 `PROJECT_PLAN.md`。

## 安装
见 **`ops/INSTALL_CHECKLIST.md`**（从裸机到 Telegram 对话）；核心装配一条命令
`python3.11 ops/setup.py`（建库 + 打印 config + soul 草稿）。也可让 Claude Code 自驱安装，
见 **`INSTALL_WITH_CLAUDE.md`**。装完跑：
```bash
python3.11 ops/doctor.py --cloud   # 一条命令体检
```

## 依赖
python skill **全标准库，无 pip 安装**。系统级只需 `node` / `ollama` / `openclaw`（brew + npm 一把）。

## 仓库结构
- `core/` — 可分发 skill
- `ops/` — 装配 + 诊断脚本（`setup.py` / `doctor.py`）+ 装机 checklist + config 模板
- `personal-overlay/` — 维护者自用叠加层（core-only 分发时不装，见 D8）
- `PROJECT_PLAN.md` — 决策日志与架构（living document）
