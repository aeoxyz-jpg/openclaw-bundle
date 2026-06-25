# morning-brief 装机说明

每早把节日/生日 + 3 天日历 + 天气/AQI/花粉 + 新闻 + 本地交通拼成早报推送。聚合器，不持久化。

## 前提
- `occasions` skill 在 bundle 里（本地，无需额外装）
- `postmaster` 已接（日历来源；没接则 brief 跳过日历项）
- **Tavily API key**（app.tavily.com 注册，免费档起步）—— 天气/新闻/交通靠它
- Node v20+（跑 Tavily MCP 的 npx）

## 步骤
1. 注册 Tavily MCP（填 key）：
   ```
   openclaw mcp add tavily --command npx --arg -y --arg tavily-mcp@latest --env TAVILY_API_KEY=<你的key>
   ```
   或 merge `openclaw.morning-brief.json5` 的 `mcp.servers.tavily`（填 key）。
2. 配 briefer agent：merge config 的 `agents.list[briefer]` + `execApprovals`。
3. 设每早 cron：
   ```
   openclaw cron create "0 7 * * *" \
     "生成今早 brief：occasions 拿节日/生日、postmaster 拿 3 天日历、tavily 查天气/新闻/本地交通，组装推送。" \
     --name morning-brief --tz "America/Los_Angeles" \
     --session isolated --announce --channel telegram --to "<你的 chat>"
   ```
4. 验证：`openclaw cron list`；手动触发跑一次看早报。

## 提醒项（未完成）
"当天提醒" 需要 reminder skill（§4 reminder-ack，未实现）。补上后在 Workflow 开头加 reminder 查询。

## 成本（trade-off）
Tavily 按量付费（key 用户自备）。morning-brief 是 bundle 里**唯一脱离本地闭环**的 core skill
（D5 例外，见 PROJECT_PLAN §8）。交通只查新闻、不接地图，省掉地图 key。
