# postmaster 接入装机说明

把邮件/日历助理（postmaster MCP server）接进 OpenClaw。

## 前提
- macOS 原生 **Mail.app / Calendar.app 已登录**用户账号（postmaster 读这些，不配 IMAP/密钥）。
- 已装 **Node.js**。
- postmaster（Email-Calendar-Manager）已构建：`npm run build` → 产出 `dist/index.js`。

## 步骤
1. 确认构建产物存在：
   ```
   ls <PATH>/Email-Calendar-Manager/dist/index.js
   ```
2. 把 `openclaw.postmaster.json5` 的 `mcp.servers.postmaster` 与 `agents.list[postmaster]`
   片段 **merge 进** 用户的 `~/.openclaw/openclaw.json`（填实际 `<PATH>`）。或用 CLI：
   ```
   openclaw mcp add postmaster --command node --arg <PATH>/Email-Calendar-Manager/dist/index.js
   ```
   （CLI 方式仍需手动加 `agents.list[postmaster]` 的最小权限块。）
3. 重启 OpenClaw Gateway。
4. 验证连通：
   ```
   openclaw mcp tools postmaster      # 应列出 send_message / search_messages / ... 等工具
   ```
   再让 agent 跑一次只读的 `doctor` 或 `list_accounts` 确认能读到账号。

## 安全（务必告知用户）
外发邮件 / 删邮件 / 写改删日历 靠 agent **复述确认**（软 ack，见 SKILL.md）。这是有意 trade-off：
OpenClaw 无硬 ack，injection 风险残留。装机时向用户说明：agent 发邮件/改日历前会复述，
请确认无误再让它执行。
