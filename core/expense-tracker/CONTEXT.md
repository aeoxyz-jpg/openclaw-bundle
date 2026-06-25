# expense-tracker — CONTEXT

> 给无状态接手方的入口。读完这一份，你应该知道这是什么、跑在哪、不能碰什么红线、
> 去哪份文件找细节、以及当前该做到哪。

## 定位

`expense-tracker` 是 OpenClaw 个人助理 bundle 的**第一个垂直切片**（见仓库根
`PROJECT_PLAN.md` §5 Phase 1）。它是一个**纯流水账记录器**：把用户随口报的开销和里程
记下来、能查。

**它不做什么**：不算税、不算报销、不做任何严肃财务计算。重的计算留给下游工具。
这是 scope 边界，不是缺陷。

## 运行环境

- **runtime**：`python3.11` + 标准库 `sqlite3`，零第三方依赖。
- **形态**：OpenClaw file-based skill（`SKILL.md` 定义 agent 行为）。
- **抽取**：自然语言 → 结构化 JSON 走 Ollama（本地小模型做 trivial 抽取，见 `PROJECT_PLAN.md` D5）。
- **存储**：三层（`PROJECT_PLAN.md` D6）——
  - SQLite（system of record，**本地非 iCloud 路径**；iCloud 同步会损坏 db，硬约束）
  - `receipts/`（收据原图，Phase 2）
  - vault dump（human-facing markdown，单向，Phase 2+）

## 承重墙规则（最重要，先读这条）

**模型只抽取；所有算术、校验、写库走确定性脚本。** 模型连"元→分"的乘法都不碰——
它只识别数值/类别/日期，脚本负责换算、校验、写入。这是整个 bundle 可信度的承重墙，
跨所有记录类 skill 适用。任何让模型直接产出存储整数或直接写库的改动 = 拆承重墙，禁止。

**唯一有意豁免**：相对日期（"昨天"→ ISO date）由模型解析，属语义识别；脚本侧只兜
校验（非未来、可解析）。除日期外模型不做任何运算。见 `IMPLEMENTATION_SPEC.md` §1。

## 文件导航

- `CONTEXT.md`（本文件）— 入口、定位、承重墙、边界。
- `IMPLEMENTATION_SPEC.md` — 给实现方的 build 契约：JSON shapes、脚本契约、换算/校验
  规则、错误路径、状态机、**build order**。动手实现前读它。
- `SKILL.md` — agent 行为：HARD RULE、三个 workflow、权限。注意权限走 **gateway config**
  不在 frontmatter（见下）。
- `schema.sql` — SQLite 两表（expenses / mileage），整数分/tenths、软删除、CHECK。

## 工作边界（当前 Phase）

- **本 Phase 只做文本路**：normalize（抽取）+ log_entry（单写入口）+ 最小 query。
  按 `IMPLEMENTATION_SPEC` 的 build order 来，**不要一次铺全部脚本**。
- **只立骨架、不实现**：收据 vision（Workflow B）、edit（review 流）。spec 里定了它们的
  接口和承重墙约束，但本 Phase 不写实现。
- **明确不做**：里程自动化（OpenClaw 不是 telematics 源，里程靠手动报）。

## 权限（本轮已核实 OpenClaw 机制，2026.6）

OpenClaw 权限粒度是 **agent 级、不是 skill 级**；SKILL.md frontmatter **不承载权限**
（"Skills do not grant permissions"）。记账类 skill 的最小权限/网络隔离落在 **gateway
config**：承载本 skill 的 agent 用 `agents.list[].tools.deny`（deny 掉 `web_fetch`/
`web_search`/`browser`/`exec`）+ `sandbox` 隔离。详见 `PROJECT_PLAN.md` D7。
