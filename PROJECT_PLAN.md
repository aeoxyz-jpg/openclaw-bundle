# OpenClaw 个人助理 Bundle — 项目规划

> 一份 living document。记录已锁定的决策、各自的理由、实施路线和未决项。
> 决策都带理由，是为了将来回头能判断"这个前提还成立吗"——不成立了才好改。
> 分工：方向与拍板（你）／ brainstorm + spec（对话里产出）／ 实现（Claude Code）。

---

## 1. 定位

一个预配置好、**开盒即用的 OpenClaw 个人助理 bundle**，发给技术能力低、不写代码的
朋友与潜在 SMB 客户。初期由你**亲自上门安装并运维**——少数用户可控，运维即黏性，
且每次支持对话都是 AI+SMB 真实需求的一手采样。

它不是一个会算账/会算税的系统，是一组**可靠的记录器 + 日常助理功能**。重的、需要
严谨的计算（税务、报销）留给下游另外的工具。

**Scope 边界（重要，挡住功能蔓延）**：本 bundle 只做**常驻、轻量、对话式的记录与
日常助理**——挂在 Telegram/iMessage 上随时记一笔、提醒一下，适合高频、低复杂度、
要快的事。**重的多步骤工作流不归这里**：transaction coordination 这类跨系统、填表单、
操作真实软件界面的活，是 Claude Cowork / Codex computer use window 的主场，塞进消息
网关形态反而别扭。按工具适配任务分工——OpenClaw 当记录器与日常助理，重活有别的工具接。
bundle 保持窄，是特性不是缺陷。

---

## 2. 已锁定的核心决策（decision log）

| # | 决策 | 理由（前提） |
|---|------|------|
| D1 | **形态 = bundle，不 fork** | OpenClaw 六月更新方向是 hardening 不是范式重构，bundle 坐在它之上、升级是"测配置"；fork 要持续 merge 高频 train（一月 5+ 个、含 BREAKING），会掉队并吃不到安全补丁。所有功能都落在 skill+config 层，碰不到 runtime——而碰 runtime 是 fork 唯一正当理由。**【2026.6 核实佐证】** 6 月确为 broad beta，主打 reliability + security boundaries + hardening，非范式重构；stable `v2026.6.1`（6/3）、beta 到 `v2026.6.5-beta.6`（6/9），印证高频 train，bundle 路线前提成立。 |
| D2 | **平台 = 仅 Mac** | Windows 原生支持有不确定性（官方有 Windows Hub，但没实测），先砍掉，单平台把首启体验打磨顺。Mac 这条验证完再考虑移植。**【2026.6 前提状态更新】** 6 月官方对 Windows 有实质 hardening（sandbox 阻止 USERPROFILE 凭证 bind；install/update/service path 加 command shims、rollback、LaunchAgent handoff 修复）。决策不变（仍先单平台打磨），但"Windows 没实测、不确定"这一前提正在松动，移植窗口比当初判断更近——Mac 验证完后重新评估。 |
| D3 | **分发 = 你上门装 + 运维** | 目标人群自助安装不现实。你在场 = 安装/首配/静默故障当场解决。直接后果：安装包、签名 notarization、面向小白的首启向导**初期都不需要**；真正的交付物是「一组 skill + 标准 config + 装机 checklist + 你自用的诊断脚本」。 |
| D4 | **版本 = pin 锁定，不盲目升级** | 高频 train + 偶发 BREAKING，自动升级会把用户搞崩。安全补丁靠**手动重打包推送**（出事件时），不靠自动更新。注意：锁版本防不了 injection，所以安全另立一道防线（见 D7）。 |
| D5 | **LLM = Ollama daemon 双层** | 一个统一接口同时管本地小模型（trivial 抽取、意图分类）和 Ollama Cloud（reasoning + vision）。用户用 Ollama 订阅 → **绕开 API key 那堵墙**（订阅心智 vs 按量计费），这是配置简化的最大胜利。云接受度你已实地验证。daemon 自带 launchd 自启。 |
| D6 | **持久化 = 三层** | SQLite（system of record，查询/聚合，本地**非 iCloud 同步**路径）+ 图片文件夹（receipt 原图）+ vault dump（human-facing markdown，单向）。iCloud 对 SQLite 部分同步会损坏 db——硬约束。 |
| D7 | **安全 = 最小工具权限写进默认** | Varonis/Imperva 六月证明 OpenClaw agent 可被普通输入操纵（一封纯文本邮件骗 agent 外发密钥）。记录/抽取与外发权限**物理分离**。这道防线独立于升级，分发场景下责任全在你（维护者），用户不会自己加固。**实现机制（已核实官方文档 2026.6）**：OpenClaw 权限粒度是 **agent 级、不是 skill 级**——SKILL.md frontmatter 不承载权限（"Skills do not grant permissions"），没有 per-skill 的 `network=false` flag。所以"物理分离"必须落在 gateway config：记账类 skill 与外发类 skill **跑在不同 agent**，各自配 `agents.list[].tools.deny`（记账 agent deny 掉 `web_fetch`/`web_search`/`browser`/`exec` 等）+ `agents.list[].sandbox.{mode,workspaceAccess}` 隔离；网络隔离靠 sandbox + tool deny，非 skill 声明。外发/写入的 ack 用官方 `execApprovals`（`allowAutoAllowSkills:false`）落地。exec 工具 2026.1 起默认关闭。**【2026.6 修正】file-based skill 需 exec**：OpenClaw skill 是"指令注入 system prompt"，agent 按指令用 `exec` 跑 python 脚本——故记账/看板/occasions/morning-brief 的承载 agent **必须 allow exec**（deny exec 会让 skill 运行时失败，这与早先 config 模板写的 deny exec 矛盾，已修正）。为不破 injection 防线，用 `execApprovals` allowlist 把 exec **限定到只跑 bundle 的 python 脚本**（裸 allow exec = 被操纵 agent 可跑任意命令）。**未来加固**：把确定性脚本重构成 MCP server（像 postmaster），agent 调工具、彻底 deny exec。 |
| D8 | **结构 = core / personal-overlay 两层** | `core/`（通用、可分发：记账、里程、看板、薄 persona 层）与 `personal-overlay/`（你的 vault 路径、诤友预设卡、个人 config、收费/高级项）。install 支持 core-only 或 core+overlay。自用 = 全装，分发 = core-only，切换是配置不是重构。空 repo 时立分层几乎零成本，功能揉进去后再拆会被权限默认/onboarding/个人数据缠死。 |
| D9 | **调度 = 两层** | launchd 保活 **OpenClaw Gateway** 进程（Ollama daemon 自管，不等于 Gateway 被管——这是你的活）；OpenClaw 内置 cron/heartbeat 跑业务定时任务。**【2026.6 核实，cron 与 heartbeat 分工明确，按任务选】**：**Cron** = Gateway 内置 scheduler，持久化、精确定时、可投递 chat/webhook，支持 isolated session（fresh）或 custom session（跨次保留 context）→ **早 brief 这类要准点的用 cron**；**Heartbeat** = 周期性 main-session turn（默认每 30 分钟），批量检查、带完整 session context、近似定时 → **定时扫邮件这类 batch + 完整 context 的用 heartbeat**。⚠️ 已知坑（issue #11572）：cron `wakeMode:"now"` 会被 heartbeat coalescing 延迟，准点任务需留意。 |
| D10 | **persona = 薄层、无状态，诤友是其中一张预设卡** | 很多用户期待个性化互动，所以保留 persona，但做薄且**无状态**——就是一段静态的人格/风格定义（写进 persona 配置），不做情绪或关系状态跟踪。人格卡 = 配置格式，诤友 = 一张预设卡，人格卡生成器帮用户产出这种静态配置。不搬 PersonaWeave 的 affective/状态机那套（那是另一个项目的 scope）；无状态 = persona 层不碰持久化、不需要 memory，纯配置/prompt 层，实现复杂度极低。 |
| D11 | **context/memory = 平台原生 + 主动 + bundle 配好默认** | 非技术用户不会 clear / 起新 session、也不会手动管记忆。OpenClaw 原生：auto-compaction（近 context 上限或 overflow 时自动总结、保留近期）+ 三层记忆（MEMORY.md 长期 / 每日 notes / DREAMS）+ compact 前自动 memory-flush——全默认开、**主动、不靠用户触发**。bundle 只需在 `agents.defaults` 配好（`ops/openclaw.bundle-defaults.json5`：compaction/flush 用 `ollama-cloud/glm-5.2:cloud`、memorySearch 用本地 `bge-m3` embedding 避开 OpenAI key），并把 `core/persona/memory-guidance.md` 注入 agent soul 引导记什么/分层/简洁。开箱即主动。注：D10 说 persona 层无状态，与此不冲突——记忆是 OpenClaw 平台层的能力（文件即真相），不是 persona 卡的状态。 |

---

## 3. 系统架构全貌

```
用户（Telegram / iMessage 等渠道）
        │
   OpenClaw Gateway  ──(launchd 保活)
        │
   Agent runtime  ──读── SKILL.md / config（你的 bundle）
        │
        ├─ 抽取/推理 ── Ollama daemon ──┬─ 本地小模型（trivial）
        │                               └─ Ollama Cloud（reasoning + vision）
        │
        └─ 调用 deterministic 脚本（记账等 skill）
                 │
        ┌────────┴─────────┐
   SQLite(record)   receipts/(图片)   ──dump──► vault(markdown, human view)
   本地非同步路径
```

核心不变量：**模型只抽取；所有算术、校验、写库走确定性脚本。** 这是整个 bundle
可信度的承重墙，跨所有记录类 skill 适用。

---

## 4. 功能清单与分层

### Core 默认（可分发）

**功能 skill：**
- **记账（开销 + 里程）** — 第一个切片，已出 spec。纯流水账，不算税/报销。
- **看板【已实现，`core/kanban/`】** — file-based skill，复用记账的 persist 模式（确定性单写、
  软删除、CHECK、intent 走 cloud）。固定 4 列 backlog/todo/doing/done，对话式增删改移查。打包即用。
- **reminder-ack【已实现，`core/reminder/`】** — 提醒 ledger（recurring daily + oneoff），
  唯一合法写入是 ack（浇花/吃药/遛狗）。复用记账 `log_entry` 的 deterministic 单写入口模式。
  `reminders_due(today)` 喂 morning-brief，也可每早 cron 单独推。
- **facts-keeper** — 让 agent 记住用户事实（客户偏好、家人名字等）。内核普适，但当前绑
  MemoryCore vault，**需先把存储从 vault 解耦到 bundle 自己的 SQLite/memory**——
  正好接上三层持久化架构。
- **shopping-list** — 购物清单 needed/purchased，拍照识物**复用记账的 vision 链路**。
- **mail + calendar（postmaster）** — 你自己写的项目，统一接 macOS 原生 Mail + Calendar
  （读 Mail.app 本地 Envelope Index、运行时检测多账号、日历事件 prepare/commit/update/delete）。
  **取代单独的 apple-cal**。关键优势：依赖用户在**原生 Mail.app/Calendar.app 已登录账号**，
  不在 skill 里配 IMAP——配置负担转移到用户本就熟悉的原生 app，对非技术用户友好得多
  （这也是 mail 从"不进"翻盘进 core 的原因）。承重墙：`send_message` 与日历写入**需 ack**——
  但 2026.6 核实 OpenClaw 无 per-tool 硬 ack，**落地为 SKILL 层软 ack**（agent 复述确认；
  有意 trade-off，injection 风险残留，见 §8 与 `core/postmaster/`）。形态是 **MCP server**
  （非 file-based skill），装机时作为单独一项起进程（见 §7）。**接入模板已出（`core/postmaster/`：
  config + SKILL + INSTALL）。**
- **occasions【已实现，`core/occasions/`】** — 节日/生日，确定性日期规则算（父亲节=6月第3周日等），
  无网络无 key。承重墙：日期脚本算。被 morning-brief 引用，也可独立问。
- **morning-brief【已实现，`core/morning-brief/`】** — 每早 cron 聚合：occasions + 日历（postmaster）
  + 天气/AQI/花粉、新闻、本地交通（**Tavily** search）。取代原 daily-brief（天气+花粉+AQI+通勤）并
  扩展。**用 Tavily（要 key、按量付费），脱离 D5 本地闭环——见 §8 trade-off。** 当天提醒待 reminder skill。
- **weather** — 天气 / AQI（已并入 morning-brief 的 Tavily 查询；独立 weather skill 暂不单做）。
- **薄 persona 层（无状态）【已实现，`core/persona/`】** — 静态人格卡（few-shot 风格、简洁，
  注入 agent.md/soul.md 省 context）+ 诤友/默认预设卡 + 对话式生成器（glm-5.2:cloud）。
  纯配置/prompt 层，不碰持久化（见 D10）。

**基础设施层**（支撑上面的功能，不是独立面向用户的功能）：
- **whisper-stt** — 本地音频转文字，支撑语音记账。具体引擎 = whisper.cpp + base 模型
  （brew binary、Metal 加速、不碰 pip）。**【2026-06-24 核实】STT/TTS 都是 OpenClaw 原生、
  纯 openclaw.json 配置，不需要 skill**：STT 走 `tools.media.audio`（CLI 条目指本地 whisper，
  自动转写入站音频），TTS 走 `messages.tts`（`tts-local-cli` → `say`）。装机配置见
  `INSTALL_WITH_CLAUDE.md` 语音段（早先"需语音 skill"的判断已纠正）。
- **TTS【2026-06-24 改：全本地，弃 edge-tts】** — 原选在线 edge-tts，但定下"语音都用
  本地方案"，故改为：**分发默认 = macOS `say`**（零安装、系统自带、近乎即时，音质机械
  但够用）；**Piper 作为本地升级项**（opt-in，brew + 下中文模型，神经音质）；
  CosyVoice2（高质、重部署）仍留 personal-overlay。弃用 edge-tts 的理由：它走微软在线
  端点，与"都本地"冲突；而 D2 仅 Mac 保证 `say` 必在，化解了原先"本地 TTS=重部署"的顾虑。
  装机/验收见 `docs/superpowers/specs/2026-06-24-setup-helper-design.md` 语音段。
- **context/memory（全局，非单 skill）【已配，D11】** — 主动 context 压缩 + 三层记忆 + 自动
  flush，OpenClaw 原生，bundle 在 `agents.defaults` 配好（`ops/openclaw.bundle-defaults.json5`
  + `core/persona/memory-guidance.md`）。给非技术用户兜住"不会 clear/起新 session"。

> 提醒：每个 core skill 在分发时都是**单台装机的个性化配置点**（daily-brief 发哪、
> apple-cal 用哪个日历、通勤路线…）。skill 越多，单台装机时间越长——这是控制 core
> 默认 skill 数量的现实理由，不是"能进的都该进"。这些配置由 §7 的装机 checklist 接住。

### 明确不进 bundle（记录理由，免得反复纠结）
- **vault 全家桶**（obsidian-ingest、cross-vault-search、kb-curator、deep-research、
  notebooklm-export）— 绑你的双 vault 结构，非技术用户无 vault 可绑，装上也跑不起来。
  这是你的 power-user rig，不是产品。
- **codex / coding-agent** — dev 工具，用户用不上；重工作流也是 scope 边界外（归 Cowork）。
- **iMessage** — 渠道接入，但用的人不多，用更通用的渠道即可。
- **habit-track / routine-tracker / ebook-market-research / text-structurer** —
  power-user / hobby / 你的个人用法。
- **profile-assertion** — 要写 profile 状态，与"persona 无状态、不碰持久化"有张力，不进。
- **deep-discussion（诤友）作为常驻 skill 不进** — 但诤友作为 persona **预设卡 opt-in** 保留。

### 高级 / 收费项
- **市场调研** — 依赖 Tavily/Scrapling MCP、要 API key、有成本归属问题（谁付账）。
  不是本地闭环，归收费高级项，定价需先想清 key 与成本怎么落。
- （持续监控 / 法规监控：候选中，付费意愿待客户验证后再决定是否写入。）

### 可靠性梯度（决定每项怎么设计）
- 第一档（成熟可靠，低风险，后置）：提醒 / 日历 / 天气。
- 第二档（有坑，需补 rail）：开销记录 → **第一刀放这里**，它验证你的自建架构（最高不确定性）。
- 第三档（别指望自动化）：里程——靠**手动报**（文字/语音 → agent 重复 → 确认 → 落库）。
  自动里程需要 telematics 源，OpenClaw 是消息网关不是 telematics，做不到。

---

## 5. 实施路线图

> 优先级逻辑：**先打不确定性最高的（你的自建架构），把成熟低风险的后置。**
> 不要横向铺薄薄一层，一档一档端到端打通。

- **Phase 1 — 记账垂直切片【进行中】**
  spec 四件已出（见 §6）。下一步：Claude Code 实现**文本路**（normalize + log_entry +
  最小 query），按 IMPLEMENTATION_SPEC §0 的 build order，不要一次铺全部脚本。
- **Phase 2 — 文本路 dogfood + 补全**
  自己用一周，调 read-back 阈值与 needs_review 触发线。再加 edit（review 流）、
  收据 vision（Workflow B）。这一档打通 = 你全部自建架构（解析/算术 rail/三层持久化/
  read-back/review）被验证。
- **Phase 3 — 模式复用【看板已实现】**
  里程已并入记账同一 store；看板（`core/kanban/`）复用同一 persist 模式 + 承重墙（模型只抽
  意图、脚本做 CRUD），`glm-5.2:cloud` 意图抽取真测通过（中文口语"搞定了"→done 等）。
- **Phase 4 — 薄 persona 层（无状态）【已实现，`core/persona/`】**
  静态人格卡（markdown+frontmatter，few-shot 风格、简洁以省 context）+ 诤友/默认预设卡 +
  对话式生成器（`generate.py`，glm-5.2:cloud）。纯配置/prompt 层，无情绪或关系状态，不写
  持久化。如 D10 预期：几个配置文件 + 一个生成器，不是框架。
- **Phase 5 — 成熟功能接入**
  邮件/提醒/日历，配置为主 + 安全权限默认（D7）。
- **Phase 6 — 收口成标准 bundle**
  core/overlay 目录定型、标准 config 模板、装机 checklist、诊断脚本（见 §7）。
- **高级层（并行/按需）** — 市场调研，收费项，先定 key/成本/定价。

---

## 6. 当前状态

`expense-tracker/` 计划由四份自洽、自带上下文的文件构成（结构契约，内容从头写）：
- `CONTEXT.md` — 给无状态接手方的入口（项目定位、运行环境、承重墙规则、文件导航、工作边界）
- `IMPLEMENTATION_SPEC.md` — 给 Claude Code 的 build 契约（JSON shapes、脚本契约、错误路径、状态机、build order）
- `SKILL.md` — agent 行为（HARD RULE、三个 workflow、权限）
- `schema.sql` — SQLite 存储（整数分、共表、软删除、类型完整性 CHECK）

**状态【2026.6，Phase 1 文本路已实现】**：四份 spec 已从头重写并落在
`core/expense-tracker/`（吸收了 OpenClaw 机制核实：权限走 gateway config—D7、cron/heartbeat
分工—D9、postmaster 走 `mcp.servers`+tool filter—§8）。repo 已 `git init`、D8 的
core/overlay 目录已建。Phase 1 文本路**全程 TDD 实现完成**（45 测试全过）：
`scripts/` 下 initdb（含 iCloud 路径 rail）、normalize、prepare、log_entry、flow、query。
承重墙验证到位（模型只抽 value，脚本换算/校验/写库）。已用真实 **Ollama Cloud**
（`glm-5.2:cloud`，经本地 daemon `:cloud` tag）端到端 dogfood 通过，含中文输入与相对
日期解析。

**下一个动作（Phase 2 进行中）**：edit（review 流）与收据 vision（Workflow B）**已实现并
验证**——vision 用 cloud `gemini-3-flash-preview:cloud`，6 张真实多国收据 dogfood 通过，±2 分
容差正确捕获 sum≠total。承重墙在 vision 路的复用已被真实数据证明。剩：自己用一周 dogfood 调
read-back 阈值/needs_review 线/category 规范化；收据多币种问题见 §8。

---

## 7. 运维与资产（项目的隐形价值）

- **诊断脚本（给你自己）【已出：`ops/doctor.py`】** — 远程让用户跑一条命令、立刻看出
  Gateway 活没活 / Ollama 连没连 / cloud 通不通 / skill 脚本编不编 / postmaster 接没接。
  本机实测 10 OK + cloud probe 通。`--cloud` 加测真实 cloud 调用。运维成本的直接杠杆。
- **装机 checklist（活文档）【已出初版：`ops/INSTALL_CHECKLIST.md`】** — 每装一台更新一次。它会自己暴露"哪些步骤能脚本化"。
  这是通向未来半自动分发的唯一现实路径——先手动跑够多次，让重复暴露可自动化的部分，
  而不是现在凭空设计 install script（过早优化，装机经验还没攒够）。
- **早期用户支持对话** — AI+SMB 真实痛点的一手数据，跟 transaction coordination
  那条线是同一件事的延续。每次支持当采样记下来。

---

## 8. 未决项 / 待验证（需要你继续拍或实测）

- **OpenClaw frontmatter schema【已核实 2026.6，结论：原假设错误，已修正】** — 核对官方
  文档（docs.openclaw.ai/tools/skills、/clawhub/skill-format、/gateway/security、/cli/policy
  及 GitHub openclaw/openclaw）确认：`SKILL.md` frontmatter **没有** `permissions`/
  `allowed-tools`/`tools`/`network` 这类 key。实际 frontmatter key：顶层 `name`/`description`/
  `version`/`homepage`/`user-invocable`/`hidden`/`command-dispatch`/`command-tool`/`metadata`；
  `metadata.openclaw.*` 下 `requires.{bins,anyBins,env,config,platforms}`/`primaryEnv`/
  `envVars`/`install`/`os`/`emoji`/`enabled`(或 `always`)/`skillKey`（`metadata.clawdbot` 为
  legacy 别名）。**权限不在 skill 层、在 gateway config 层**（见 D7 已更新的实现机制）：
  `tools.allow/deny`、`tools.profile`、`agents.list[].tools.allow/deny`、`tools.exec.{security,ask}`、
  `tools.elevated.enabled`、`agents.list[].sandbox.{mode,scope,workspaceAccess}`、`execApprovals.*`、
  `network.privateNetwork.allow`。**行动项**：§6 的 `SKILL.md` spec 里若写了 permissions
  frontmatter，需删除/改写，权限改为在 install 的 gateway config 模板里声明。
- **read-back 阈值 $50 / 收据容差 ±2 分 / needs_review 线 conf<0.6【2026.6 已定：用默认，不调】**
  — 决定按默认值固定，不做 dogfood 调参。值在 `prepare.py` 常量里，将来真实使用若暴露明显
  问题再议。
- **Ollama Cloud 订阅额度【已实测，结论：非问题】** — 三个月高强度使用样本显示，
  普通用户实际消耗几乎用不到给定 token 量的 10%。这是真实负载下的实际数据，不是
  标称上限。可以放心向用户承诺"够用"。
- **OpenClaw Gateway 的 launchd 保活** — 在**别人的真实机器上**测（不同 macOS 版本、
  电源策略）。这是最容易碎、最难远程 debug 的部分，你自己的开发机不会暴露它。
- **normalize 模型【2026.6 已定：`glm-5.2:cloud`】** — 经实测对比 qwen3.5:cloud 后选定
  （glm-5.2 约快 3 倍、抽取质量相当，都能正确解析"昨天"等相对日期）。走 Ollama Cloud
  本地 daemon 代理（`:cloud` tag，需 `ollama signin`，无 API key），分发场景免本地模型硬件
  依赖。env `EXPENSE_OLLAMA_MODEL` 可覆盖。
- **收据 vision 模型【2026.6 已定：`gemini-3-flash-preview:cloud`】** — 经 6 张真实收据 dogfood
  选定（快 ~3.5s、纯 JSON、date-only、OCR 准，优于 qwen3.5:cloud/minimax-m3:cloud）。cloud 多
  模态，经本地 daemon 传图（base64）。env `EXPENSE_RECEIPT_MODEL` 覆盖。注：cloud vision 确实
  可用（早先"cloud 不支持图像"的判断来自第三方博客，已被官方 `?c=cloud&c=vision` 推翻）。
- **收据多币种【2026.6 已定：USD 写死，不做多币种】** — dogfood 暴露真实收据含 CHF/RM 等外币
  会被当美元记，但决定维持 USD 写死（D6），不加币种支持。目标场景为单一货币（USD），外币收据
  超出 scope。
- **本地小模型的硬件底线** — 当前 normalize 走 cloud（见上），本地小模型暂非必需。若将来
  为省额度/离线把 trivial 抽取移回本地（D5 本意），再定"低于此配置就全走 cloud"的 fallback，
  别让本地模型变成硬依赖把用户老机器拖死。
- **category 不规范化导致聚合分裂** — dogfood 已暴露：模型给的 category 大小写/中英不稳
  （Food vs food、午饭 vs 咖啡），自由文本无词表，`GROUP BY category` 会分裂。Phase 2 dogfood
  后决定是否加轻量规范化（小写化/受控词表/别名映射）。
- **市场调研的 key/成本归属与定价** — 收费高级项的商业设计。
- **postmaster 接入 OpenClaw** — 参数化/不硬编码个人配置**已具备**（它本就是面向分发的
  开源项目）。剩下的是接入适配：你已做的是 Claude Code 侧的安装，OpenClaw 消费 MCP server
  的注册机制/配置位置不同，需另做（实施细节，交给 Claude Code）。**【2026.6 核实，机制已确定】**
  OpenClaw 注册 MCP server：config 的 `mcp.servers` 段 + CLI `openclaw mcp add`（stdio:
  `--command/--arg/--env/--cwd`；HTTP: `--url/--transport/--auth oauth`）+ `openclaw mcp configure`
  （可设 **tool filters**、enablement、timeouts、OAuth）+ Control UI `/mcp` 页。这直接接住下面
  的 ack 约束：注册 postmaster 时可用 `configure`/`toolFilter` 过滤工具。**但 ack 落地需更正
  【2026.6 再核实】**：OpenClaw **无 per-MCP-tool 硬 ack**（tool policy 仅 allow/deny；
  `execApprovals` 只管 exec；`codex.defaultToolsApprovalMode` 偏 Codex 场景）。**Phase 5 决定用
  SKILL 层软 ack**（agent 复述确认）——有意 trade-off：injection 风险残留，软约束防不住被操纵的
  agent 跳过复述；硬防需 postmaster 侧 elicitation 或写/外发类不接。接入模板（config + SKILL +
  INSTALL）已出于 `core/postmaster/`，postmaster 启动 = `node …/Email-Calendar-Manager/dist/index.js`
  （stdio，无需 env 密钥，读原生 Mail/Calendar）。**设计层硬约束**：
  postmaster 的 `send_message` 与日历写入的 ack **不能依赖 postmaster 自身**（它作为通用
  server 不知道你的 ack 约定），必须在 **OpenClaw 侧的权限/工具声明里强制**——D7 的最小权限
  默认要显式覆盖 postmaster 的 write 类工具。否则一个通用 server 在 bundle 里可能默认带着
  无 ack 外发能力，正是 Varonis injection 的入口。
- **morning-brief 用 Tavily 的 trade-off【2026.6 已定】** — morning-brief 的天气/新闻/交通走 Tavily
  search（要 API key、按量付费），是 bundle 里**唯一脱离 D5 本地闭环**的 core skill。用户拍板接受
  （类比软 ack 的有意取舍）。交通只查新闻、不接地图，省地图 key。成本：key 用户自备，按量计费。
- **当天提醒【已实现，关闭】** — reminder skill（`core/reminder/`）已实现，`reminders_due(today)`
  已接入 morning-brief 的提醒项，也可每早 cron 单独推。
- **编辑留痕（当前默认不留痕）** — 纯流水账够用；若将来要 audit trail 再加 entry_edits 日志。
