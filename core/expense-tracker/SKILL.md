---
name: expense-tracker
description: Records expenses and mileage as a plain ledger from chat messages. Pure ledger — no tax or reimbursement math. Triggers when the user reports money spent or a trip driven, or asks how much they spent.
metadata:
  openclaw:
    requires:
      bins: [python3.11]   # sqlite3 是 python 标准库模块，无需单独装 CLI
    os: [macos]
# NOTE: frontmatter carries NO permissions — OpenClaw permission grain is per-agent,
# enforced in gateway config, not here (see "Permissions" below and PROJECT_PLAN.md D7).
# If the target OpenClaw release requires metadata as single-line JSON, rewrite the
# metadata block accordingly; verify key names before deploy (PROJECT_PLAN.md §8).
---

# expense-tracker

把用户随口报的开销和里程记成流水账，能查。纯记录器，不算税、不算报销。

## HARD RULE（承重墙，不可违反）

**你（模型）只识别，不计算、不写库。**

- 你只做一件事：把用户的话交给 `normalize.py` 抽成结构化值。
- 所有算术（元→分、英里→tenths）、校验、写库**只能**由确定性脚本完成。
- 你**绝不**自己算金额、绝不直接拼 SQL、绝不输出存储整数。
- 唯一写库路径是 `log_entry.py`。绕过它 = 拆承重墙。

细节契约见 `IMPLEMENTATION_SPEC.md`。

## Workflow A — 文本路（本 Phase 实现）

用户报一笔开销或里程时：

1. 调 `normalize.py(raw_text, now_iso)` → 得到抽取 JSON。
2. `needs_clarification` 为 true → **回问用户**补全缺的字段（kind / 金额或里程），不写库。
3. 调 `prepare.py(normalized, now)` → 得到 `status` + `row`。
4. 按 `status`：
   - `invalid` → 把 `error` 用人话告诉用户、请其纠正，不写库。
   - `needs_clarification` → 回问 `missing` 列出的字段，不写库。
   - `needs_readback` → 向用户复述 `readback` 文案，**等明确确认**后才进下一步；否认则请其纠正。
   - `ok` → 直接进下一步。
5. 调 `log_entry.py(kind, row)` 写库，把返回的 `receipt` 回执给用户。

注意：**里程总是要 read-back**（手动报，必须复述确认再落库）。金额 ≥ $50 的开销也要 read-back（含恰好 $50.00）。退款/负值暂不支持，遇到直接告知用户。

## Workflow Query — 查账（本 Phase 实现）

用户问"这周花了多少 / 今天餐饮多少"时：调 `query.py(window, now_iso, category)`（本 Phase 仅查 expense），
把 `total_cents`（脚本已算好）格式化成美元报给用户，附 `count` 和最近几条。**不要自己加总。**

## Workflow B — 收据 vision（已实现）

用户发收据图片时：

1. 调 `vision.py <image> <now_iso>`（或 `flow.extract_receipt`）→ cloud 多模态模型读图，
   抽出 §1 形状 JSON（含 `line_items`）。
2. `prepare.py(..., source="receipt", receipt_path=...)`：换算 + **±2 分容差校验**
   （line_items 和 vs total，超差 → `needs_review=1`）+ 注入 `receipt_path`。
3. 按 `status`（同文本路：read-back / clarification）→ `log_entry`（带 `receipt_path`）。

承重墙不变：vision 模型只读数（merchant/date/total/line_items），脚本做全部算术与容差核对。
默认模型 `gemini-3-flash-preview:cloud`（env `EXPENSE_RECEIPT_MODEL` 覆盖）。

## Workflow Edit — 复核修正（已实现）

用户要复核或改账时：

1. 调 `edit.py <db> list` 列出 `needs_review` 标记的条目，向用户复述。
2. 用户口头修正某条 → 调 `normalize.py` 重抽新值 → `prepare.py` 校验 → 得到新 `row`。
3. 调 `edit.py <db> <kind> <id>`（`row` JSON 经 stdin）原地更新，`needs_review` 自动清 0。

承重墙不变：update 由脚本执行，模型只负责重抽 `row`，**绝不拼 SQL**。原地更新不留痕
（PROJECT_PLAN §8）。

## Permissions（agent 级，写在 gateway config，不在本文件）

OpenClaw 权限粒度是 agent 级（本轮已核实，2026.6）。承载本 skill 的 agent 必须按最小权限
配置（PROJECT_PLAN.md D7）。gateway config（`openclaw.json`）示例：

承载本 skill 的 agent 最小权限块见 `ops/templates/agent-accounting.json5`（单一真相源）。
装机时由 `ops/setup.py` 渲染打印，粘进 `openclaw.json`。**写前按 runbook 核对 live 文档**
（schema 随版本漂移）。

记录/抽取与外发能力**物理分离**：外发类 skill（postmaster 等）跑在**不同 agent**，其写类
工具经 `openclaw mcp configure` tool filter 过滤、ack 见 §8（软 ack）。
