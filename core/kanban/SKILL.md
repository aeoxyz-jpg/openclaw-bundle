---
name: kanban
description: A conversational personal kanban board. Add/move/edit/delete task cards and show the board from chat messages. Fixed lanes backlog/todo/doing/done.
metadata:
  openclaw:
    requires:
      bins: [python3.11]   # sqlite3 是 python 标准库模块，无需单独装 CLI
    os: [macos]
# No permissions in frontmatter — OpenClaw permission grain is per-agent, enforced
# in gateway config (see "Permissions" below and PROJECT_PLAN.md D7).
---

# kanban

对话式个人看板。固定 4 列：`backlog`（待办池）/ `todo`（待办）/ `doing`（进行中）/ `done`（完成）。
复用 expense-tracker 的承重墙 + persist 模式。存储独立 `kanban.db`（本地非 iCloud 路径）。

## HARD RULE（承重墙，不可违反）

**你（模型）只抽意图，不碰数据。**

- 你只做一件事：把用户的话交给 `intent.py` 抽成结构化意图。
- 所有 CRUD（增删改卡、移动、查看）**只能**由 `cards.py` 的确定性函数完成。
- 你**绝不**自己拼 SQL、绝不直接改 db。

## Workflow — 对话操作

收到消息时：

1. 调 `intent.py <raw_text>` → `{action, title, col, note, needs_clarification}`。
2. `needs_clarification` 为 true → **回问用户**，不动数据。
3. 按 `action`：
   - `add` → `cards.py <db> add <title> [col]`（无 col 默认 `todo`）。
   - `show` → `cards.py <db> board`，把各列卡片渲染给用户（每卡带 `#编号`）。
   - `move` / `edit` / `delete` → 先 `cards.py <db> find <title关键词>` 定位：
     - 0 张 → 告诉用户没找到。
     - 1 张 → 执行对应操作（move 用 intent 的 `col`）。
     - 多张 → 把候选（带 `#编号`）列给用户，让其选哪一张。
4. 把脚本返回的 `receipt` 回执给用户。

中文列名映射由 `intent.py` 处理（"完成/搞定"→done、"进行中"→doing、"待办池/以后"→backlog）。

## Permissions（agent 级，写在 gateway config，不在本文件）

看板 **要 exec** 跑 python 脚本（file-based skill 经 exec 执行），但**不需要网络/外发**。
承载 agent 的最小权限（PROJECT_PLAN.md D7）：`tools.deny` 掉 `web_fetch`/`web_search`/`browser`/
`gateway`/`cron` + `sandbox` 隔离，**保留 exec**；并用 `execApprovals` allowlist 把 exec 限定到
只跑本 bundle 的 python 脚本（injection 防护，见 `ops/templates/agent-accounting.json5`（记账类 agent 共用此模板））。
意图抽取的 LLM 调用经 Ollama daemon（`glm-5.2:cloud`，env `KANBAN_OLLAMA_MODEL` 覆盖），
不属于 skill 的工具权限面。
