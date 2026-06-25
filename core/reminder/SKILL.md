---
name: reminder
description: Set / list / ack reminders (recurring daily or one-off dated) from chat. Pushes the day's due reminders each morning via cron. Reuses the load-bearing-wall pattern.
metadata:
  openclaw:
    requires:
      bins: [python3.11]
    os: [macos]
---

# reminder

设提醒（每天重复 / 一次性带日期）、列当天该做的、打卡完成。存独立 `reminder.db`（本地非 iCloud）。

## HARD RULE（承重墙）
模型只抽提醒意图（交给 `normalize.py`）；校验、算"当天该做"、写库只由确定性脚本做。
唯一写入口是 `store.py` 的 `add_reminder` / `ack` / `delete_reminder`。模型**绝不拼 SQL**。

## Workflow
- **设提醒**：`normalize.py <text> <now>` → `prepare.py` → `store.py <db> add`（row JSON 经 stdin）
  - "每天提醒我浇花" → recurring daily；"明天 3 点开会" → oneoff（只存日期）
  - `needs_clarification` / `invalid` → 回问用户，不写
- **列当天该做**："今天要做啥" → `query.py <db> due <today>`
- **打卡**："浇花 done" → 用 `query.py list`/`due` 定位 → `store.py <db> ack <id> <today>`
- **删**：`store.py <db> delete <id>`

## 每早主动推（cron）
每早 cron 触发，调 `query.py due <today>` 把当天该做的推给用户：
```
openclaw cron create "0 7 * * *" \
  "列出今天该做的提醒（reminder query due <today>），推给用户。" \
  --name reminders-due --tz "America/Los_Angeles" \
  --session isolated --announce --channel telegram --to "<你的 chat>"
```
（同样的 `reminders_due(today)` 也并进了 morning-brief。）

## 权限（gateway config）
reminder agent **要 exec** 跑 python 脚本，但**不需网络**：`tools.deny` 网络/gateway/cron +
`execApprovals` allowlist 限定只跑 bundle 的 python 脚本（见 `ops/templates/agent-accounting.json5`）。
