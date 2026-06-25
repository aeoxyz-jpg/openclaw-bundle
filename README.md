# 🤖 OpenClaw 个人助理 Bundle

> 预配置、开盒即用的 [OpenClaw](https://openclaw.ai) 个人助理 —— 常驻、轻量、**对话式**的记录器 + 日常助理。
> 挂在 Telegram / iMessage 上，随手一句话记账、加任务、设提醒，它替你算、替你存、替你提醒。

<p>
<img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-blue.svg">
<img alt="Python" src="https://img.shields.io/badge/python-3.11-blue.svg">
<img alt="Platform" src="https://img.shields.io/badge/platform-macOS-lightgrey.svg">
<img alt="Dependencies" src="https://img.shields.io/badge/pip-none%20·%20stdlib%20only-success.svg">
<img alt="Tests" src="https://img.shields.io/badge/tests-139%20passing-success.svg">
</p>

---

## ✨ 这是什么

一套坐在 OpenClaw 之上的 **skill + 配置** bundle（不 fork、不碰 runtime），把一个消息网关变成你的私人助理。
维护者上门装机运维，非技术用户开口即用。

- 💬 **对话式** —— 发一句"午饭 23 块"就记账，"加个任务买牛奶"就进看板，"明天 3 点提醒我"就设提醒。
- 🔒 **可信** —— 模型只负责"听懂"，所有算术 / 校验 / 写库走确定性脚本（见下「承重墙」）。
- 🏠 **本地优先** —— 数据落本地 SQLite；语音用本地 whisper.cpp + macOS `say`；LLM 走 Ollama 订阅，免 API key。
- 🪶 **极轻** —— Python 全标准库，**零 pip 安装**；系统级只需 node / ollama / openclaw。

## 🧩 包含的 skill

| Skill | 做什么 |
|---|---|
| 🧾 **expense-tracker** | 记账（开销 + 里程），收据拍照识别，纯流水账 |
| 📋 **kanban** | 对话式看板（backlog / todo / doing / done） |
| ⏰ **reminder** | 提醒（一次性 / 每日循环 + ack，cron 推送） |
| 🎂 **occasions** | 节日 / 生日（确定性规则，无网络 / key） |
| ☀️ **morning-brief** | 每早聚合简报（节日 + 日历 + 天气 / 新闻，cron） |
| 🎭 **persona** | 薄人格层（静态人格卡 + 「诤友」预设 + 生成器，无状态） |
| 📬 **postmaster** *(可选)* | 邮件 / 日历，接原生 Mail.app / Calendar.app |
| 🎙️ **语音 I/O** | 本地 whisper.cpp STT + macOS `say` TTS —— 纯 openclaw.json 配置，无 skill |

## 🧱 架构承重墙

> **模型只抽取；所有算术、校验、写库走确定性脚本。**

这是整个 bundle 可信度的核心。LLM 把"午饭 23 块"解析成结构化字段，但**绝不**碰金额计算或 SQL——
那些由 `prepare.py` / `log_entry.py` 这类确定性脚本完成（`Decimal` 四舍五入、整数存储、CHECK 约束、
软删除、单一写入口）。模型错了顶多问你一句澄清，不会把账算错或污染库。

- **三层持久化** —— SQLite（系统记录，本地非 iCloud 路径）+ 收据原图文件夹 + 单向 vault markdown 导出。
- **权限隔离（D7）** —— 记账类 agent 断网、只许跑 bundle 脚本；外发类（邮件 / 日历）单独 agent + 软 ack 复述确认。
- **双层 LLM** —— 经 Ollama daemon：本地小模型做轻量抽取，Ollama Cloud（`glm-5.2` 文本 / `gemini-3-flash` 识图）做推理。

> 完整决策日志与架构见 **[`PROJECT_PLAN.md`](PROJECT_PLAN.md)**。

## 🚀 安装

维护者上门装机，两种路径：

**① 一条命令装配**
```bash
git clone https://github.com/aeoxyz-jpg/openclaw-bundle.git
cd openclaw-bundle
python3.11 ops/setup.py --db-dir ~ --persona default   # 建库 + 打印 config + soul 草稿
python3.11 ops/doctor.py --cloud                        # 一条命令体检验收
```
逐步清单见 **[`ops/INSTALL_CHECKLIST.md`](ops/INSTALL_CHECKLIST.md)**。

**② 让 Claude Code 自驱安装**
在客户机上开 Claude Code、把本仓库丢给它、让它读 **[`INSTALL_WITH_CLAUDE.md`](INSTALL_WITH_CLAUDE.md)**——
它会编排 `setup.py` / `doctor.py`、填交互缺口，并在写 `openclaw.json` 前核对官方文档。

## 📦 依赖

| 类别 | 需要 |
|---|---|
| 运行 | Python 3.11（**全标准库，无 pip**）· node · ollama · openclaw（brew + npm 一把装） |
| LLM | Ollama 订阅（`ollama signin`），cloud 模型免 API key |
| 语音 | `say` 系统自带；STT 装 `whisper-cpp`（brew）+ ggml 模型 |

## 🗂️ 仓库结构

```text
core/                    可分发 skill（各含 SKILL.md + scripts + schema + tests）
ops/                     setup.py / doctor.py + 装机 checklist + config 模板
personal-overlay/        维护者自用叠加层（core-only 分发时不装）
PROJECT_PLAN.md          决策日志与架构（living document）
INSTALL_WITH_CLAUDE.md   给 Claude Code 读的自驱安装 runbook
```

## 🔐 设计原则

- **Bundle，不 fork** —— 一切落在 skill + config 层，碰不到 OpenClaw runtime，升级 = 测配置。
- **Pin 锁版本** —— 不盲目升级；安全补丁手动重打包推送。
- **core / personal-overlay 两层** —— 通用可分发 vs 维护者个人配置，安装时一个开关切换。

## 📄 License

[Apache-2.0](LICENSE) · Copyright 2026 Nikko & Co LLC
