---
name: morning-brief
description: Every morning assembles and sends a brief — upcoming occasions, 3-day calendar, weather/AQI/pollen, news, local traffic. Aggregator over occasions (local) + postmaster (calendar) + Tavily (web).
metadata:
  openclaw:
    requires:
      bins: [python3.11, node]   # python for occasions; node for the Tavily MCP (npx)
    os: [macos]
---

# morning-brief

每早（cron 触发）组装一份早报推送给用户。**聚合器**：拉多个源拼成文本，不持久化（即时生成）。

## 数据源
| 项 | 来源 |
|---|---|
| 节日/生日（3 天内） | occasions（本地脚本，确定性）|
| 日历（今天起 3 天） | postmaster `list_calendar_events`（只读）|
| 天气 / AQI / 花粉 | Tavily search |
| 新闻 | Tavily search |
| 本地交通 / 路况 | Tavily search（交通新闻，**非地图路线**）|
| 当天提醒 | reminder（`query.py due <today>`，已实现）|

## Workflow（cron 每早触发）
1. 提醒：`python3.11 core/reminder/scripts/query.py <reminder.db> due <today>` → 当天该做的
2. occasions：`python3.11 core/occasions/scripts/occasions.py <today> 3 <birthdays.json>` → 节日/生日
3. 日历：postmaster `list_calendar_events`（今天起 3 天）
4. 天气：tavily-search "今天 <城市> 天气 空气质量 花粉"
5. 新闻：tavily-search "今天重要新闻"（或用户关注话题）
6. 交通：tavily-search "<城市> 今天 交通 路况"
7. 组装简洁文本早报（✅ 提醒 / 📅 日程 / 🎉 节日 / 🌤 天气 / 📰 新闻 / 🚗 交通），推送

承重墙：occasions 日期确定性算（脚本）；天气/新闻/交通是 Tavily 读取的文本，agent 组装；
无算术/写库/持久化。

## 权限（gateway config，见 `openclaw.morning-brief.json5`）
briefer agent 是**联网聚合器**：allow exec（跑 occasions.py，execApprovals allowlist 限定）+
allow Tavily/postmaster 读类工具；deny gateway/cron/web_fetch/browser。**与记账/看板的断网
agent 分离**（D7）。

## 安全 / 成本（trade-off，记 decision log）
Tavily **要 API key + 按量付费**，morning-brief 因此**脱离 D5 本地闭环**（§高级层本把 Tavily
归收费项）。这是接受 Tavily 时的有意取舍。交通只查新闻、不接地图，避免地图 key。
