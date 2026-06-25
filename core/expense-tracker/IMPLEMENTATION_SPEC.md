# expense-tracker — IMPLEMENTATION_SPEC

> Build 契约。给实现方（Claude Code）。先读 `CONTEXT.md`（承重墙），再读这份动手。
> 本 Phase 只实现**文本路**；收据 vision / edit 只看 §7 的骨架接口，不实现。

## §0 Build order（不要一次铺全部脚本）

按这个顺序，每步可独立验证再进下一步：

1. **`schema.sql` 建库** — 写一条建库命令/脚本，跑通能建出两表。**建库脚本必须校验 db 路径不在 iCloud 同步区**（`~/Library/Mobile Documents/`、iCloud Drive 等），命中则拒绝建库并报错——iCloud 会损坏 sqlite（D6 硬约束），注释不够，要做成运行时 rail（分发对象是非技术用户，靠 rail 不靠提醒）。
2. **`log_entry.py`（expense 写入口）+ `prepare.py` 的 expense 换算/校验** — 先打通"能正确写一条 expense"。手喂一个 prepared dict，确认落库整数分正确、软删除/CHECK 生效。
3. **`normalize.py`（expense 抽取，接 Ollama）** — 自然语言 → §1 的 JSON。先只 expense。
4. **read-back / needs_review / needs_clarification 接线** — `prepare.py` 产出 status flags（§4），`SKILL.md` workflow 按 status 交互。
5. **`query.py` 最小查询** — §2.4。
6. **mileage 分支** — `prepare.py` / `log_entry.py` 复用，加 mileage 路由（§3 换算用 tenths）。

每个脚本单一职责、可独立 CLI 测试（脱离 OpenClaw 也能跑），便于文本路 dogfood。

## §1 normalize 输出 JSON 契约（模型唯一职责）

模型**只识别**，输出它读到的**原始值**，绝不输出存储整数、绝不做算术：

```json
{
  "kind": "expense",
  "value": 23.4,
  "category": "food",
  "note": "午饭",
  "occurred_at": "2026-06-22",
  "confidence": 0.85,
  "needs_clarification": false
}
```

- `kind`：`"expense"` | `"mileage"`。读不出 → `needs_clarification: true`。
- `value`：模型读到的原始数值（expense=美元金额，mileage=英里数），JSON number。读不出 → `needs_clarification: true`。
- `category`：自由文本，可 null。
- `note`：merchant / 描述，可 null。
- `occurred_at`：模型用 **now** 解析相对日期（"昨天"→ ISO date）；读不出 → null（脚本默认今天，见 §3）。**这是承重墙的有意豁免**——相对日期是语义识别（模型强项），交给模型；脚本侧只兜校验（非未来、可解析），不复算日期。除日期外，模型不做任何运算。
- `confidence`：0..1，模型对本次抽取的置信度。
- `needs_clarification`：模型读不出 `kind` 或 `value` 时 true。

## §2 脚本契约

四个脚本，职责互不重叠。所有金额/距离运算只在脚本里发生。

### §2.1 `normalize.py`
`normalize(raw_text, now_iso) -> dict(§1)`。唯一调模型（Ollama）的脚本。不写库、不换算。

### §2.2 `prepare.py`（纯确定性，不写库、不调模型）
`prepare(normalized: dict, now_iso) -> dict`。换算 + 校验 + 判定 status。输出：

```json
{
  "status": "ok",
  "kind": "expense",
  "row": {
    "amount_cents": 2340,
    "category": "food",
    "note": "午饭",
    "occurred_at": "2026-06-22",
    "source": "text",
    "confidence": 0.85,
    "needs_review": 0
  },
  "readback": null,
  "missing": [],
  "error": null
}
```

`status` 取值（判定规则见 §4）：
- `"ok"` — 校验通过，金额未超 read-back 阈值，直接写。
- `"needs_readback"` — 校验通过但需用户复述确认；`readback` 为复述文案。
- `"needs_clarification"` — 缺关键字段；`missing` 列字段名，不写。
- `"invalid"` — 校验失败；`error` 说明，不写。

**`source` 由 `prepare` 按调用入口确定性注入**（文本路=`"text"`，收据路=`"receipt"`，语音路=`"voice"`；后两者本 Phase 不产出）。**模型的 §1 JSON 永不含 `source`**——它是存储约束字段，不能让模型决定。同理 `confidence` 总由模型在 §1 给出并透传；schema 允许 NULL 仅为将来非模型来源（如人工导入）留口，本 Phase 不产出 NULL。

mileage 的 `row` 用 `distance_tenths` 替代 `amount_cents`、无 `receipt_path`，`source` ∈ {text, voice}。完整示例：

```json
{ "status": "needs_readback",
  "kind": "mileage",
  "row": { "distance_tenths": 234, "category": "business", "note": "去客户那",
           "occurred_at": "2026-06-22", "source": "text", "confidence": 0.9, "needs_review": 0 },
  "readback": "记一笔里程 23.4 英里，business，去客户那，2026-06-22，对吗？",
  "missing": [], "error": null }
```

（里程总是 `needs_readback`，见 §4。）

### §2.3 `log_entry.py`（**唯一写入口**，承重墙）
`log_entry(kind, row: dict) -> dict`。接受 `prepare` 产出且（如需）已被用户确认的 `row`，按 `kind` 路由到对应表写入，回填 `created_at`。返回 `{"id": 12, "receipt": "已记 $23.40 food（2026-06-22）"}`。这是全 skill 唯一允许写库的地方；reminder-ack / kanban 等后续 skill 复用此模式。

### §2.4 `query.py`（纯读）
`query(window, now_iso, category=None) -> dict`。`window` ∈ `today|week|month`。只统计 `deleted_at IS NULL`。**本 Phase 只查 expense**（mileage 查询留后续；那时返回字段改为 `total_tenths`/`distance_tenths`）。返回：

```json
{ "window": "week", "kind": "expense", "category": null,
  "total_cents": 18750, "count": 7,
  "recent": [ {"id": 12, "amount_cents": 2340, "category": "food", "note": "午饭", "occurred_at": "2026-06-22"} ] }
```

聚合（SUM/COUNT）在 SQL 里算，不让模型算。

## §3 换算 + 校验规则

**换算（用 `Decimal` + `ROUND_HALF_UP`，不碰 float，避免漂移）：**
- expense：`amount_cents = int((Decimal(str(value)) * 100).to_integral_value(rounding=ROUND_HALF_UP))`。
- mileage：`distance_tenths = int((Decimal(str(value)) * 10).to_integral_value(rounding=ROUND_HALF_UP))`。
- **不要写 `int(Decimal*100)`**：`int()` 向零截断会丢分；必须显式 `ROUND_HALF_UP`（0.5 进位）。

**校验：**
- `value` 必须 > 0，否则 `invalid`。**负值/退款/红冲不在本 Phase scope**：value ≤ 0 直接拒绝并告知"暂不支持退款记账"，**不进重试回环**（见 §6）。
- `kind` ∈ {expense, mileage}，否则 `needs_clarification`（缺 kind）。
- `occurred_at`：null → 默认 `now` 的日期（不算缺失）；解析失败或**在未来** → `invalid`；久远不拦（纯流水账）。
- `value`/`kind` 缺 → `needs_clarification`。

## §4 阈值与 status 判定（默认值，dogfood 后调）

常量（集中定义，便于调）：
- `READBACK_THRESHOLD_CENTS = 5000`（$50）
- `NEEDS_REVIEW_CONF = 0.6`
- `RECEIPT_TOLERANCE_CENTS = 2`（±2 分，Phase 2 收据用，本 Phase 仅占位）

判定顺序：
1. `needs_clarification`（模型置位 或 缺 kind/value）→ status `needs_clarification`，不写。
2. 校验失败 → status `invalid`，不写。
3. `confidence < NEEDS_REVIEW_CONF` 且字段齐 → `needs_review = 1`（**不阻断写入**，仅标记待 edit review）。
4. read-back：
   - expense `amount_cents >= READBACK_THRESHOLD_CENTS` → `needs_readback`（边界含 $50.00：恰好 $50 也确认）。
   - **mileage 总是 `needs_readback`**（PROJECT_PLAN §4 第三档：手动报 → agent 重复 → 确认 → 落库）。
   - expense `amount_cents < READBACK_THRESHOLD_CENTS` → `ok`。

## §5 错误路径

- `normalize` 调 Ollama 失败 → 告知用户稍后重试，**不写**（不静默吞）。
- `prepare` → `invalid` / `needs_clarification` → agent 回问用户，**不写**。
- `log_entry` 写库失败（db 锁等）→ 向用户报错，**不静默吞**、不重复写。

## §6 状态机（文本路）

```
RECEIVED
  └─ normalize
       ├─ needs_clarification ──► ASK_USER ──(回复)──► normalize（重试）
       └─ ok ──► prepare
                  ├─ invalid ───────────► ASK_USER（纠正）──► normalize
                  ├─ needs_clarification ► ASK_USER ──► normalize
                  ├─ needs_readback ─────► READBACK
                  │        ├─(用户确认)──► log_entry ──► DONE（回执）
                  │        └─(用户否认)──► ASK_USER（纠正）──► normalize
                  └─ ok ─────────────────► log_entry ──► DONE（简短回执）
```

read-back 确认是 **agent 侧交互**（`SKILL.md`）；写库始终经 `log_entry`。

**`needs_review` 是正交标记，不是状态机分支**：低置信条目仍按 `ok`/`needs_readback` 正常落库，只是 `row.needs_review=1` 一起写入，供将来 edit review 捞出。`invalid`（含 value≤0 退款）/`needs_clarification` 的重试回环没有硬上限，由 agent 用自然语言判断何时放弃（如用户连续给不出关键字段），不强制实现退避逻辑。

## §7 骨架接口（本 Phase 不实现，定接口 + 承重墙约束）

- **收据 vision（Workflow B）【已实现，`scripts/vision.py`】**：`read_receipt(image, now)`
  经 cloud 多模态模型（默认 `gemini-3-flash-preview:cloud`，传 base64 图）读图，输出 §1 JSON
  + `line_items`；`flow.extract_receipt` 串 read_receipt→prepare(`source="receipt"`)。`prepare`
  做 ±2 分容差（line_items 和 vs total，超差置 `needs_review`）并注入 `receipt_path`。下游
  prepare/log_entry 契约不变——承重墙复用已被真实收据 dogfood 验证（6 张多国收据，容差正确
  捕获了 sum≠total 的一张）。
- **edit（review 流）【已实现，`scripts/edit.py`】**：`list_review(con)` 列出
  `needs_review=1` 的 active 行（两 kind）；`edit_entry(con, kind, id, row)` 原地 update
  内容字段并清 `needs_review`，无 active 行则 raise。修正值仍走 normalize→prepare 重抽
  （模型只重抽 row，update 由脚本执行，不拼 SQL）。原地更新不留痕（PROJECT_PLAN §8；
  schema 的 `deleted_at` 已为将来 audit trail 留好软删能力）。
