# persona — 薄人格层（无状态）

静态人格卡 + 诤友预设卡 + 生成器。**纯配置/prompt 层，不碰持久化、无情绪或关系状态**
（PROJECT_PLAN D10）。不搬 PersonaWeave 的 affective/状态机那套。

## 人格卡格式

markdown + YAML frontmatter：

```markdown
---
name: <短名字>
style: <一句话风格>
---
<人格定义正文：角色 / 语气 / 价值观 / 说话方式 / 边界>
```

frontmatter 是元数据；正文是注入承载 agent 的人格定义文本。

## 简洁约束（重要）

人格卡会注入承载 agent 的 system prompt（`agent.md` / `soul.md` / `rules.md` 等），**常驻
context window**。所以卡必须**简洁**：2-4 句角色/边界 + **1-2 个 few-shot 风格示例**传达语气，
而不是长篇形容词堆砌。few-shot（"用户：… → 你：…"）比一堆 bullet 更省 token、更传神。
生成器已按此约束生成；手写/编辑卡也照此。

## 预设卡（`cards/`）

- `default.md` — 温和可靠助理
- `zhengyou.md` — 诤友（直言、压力测试想法、不奉承）

## 生成器

```
python3.11 scripts/generate.py "<大白话描述>"
```

例：`generate.py "毒舌但靠谱的技术助理"` → 输出人格卡 markdown。把输出存成 `cards/<name>.md`。
走 Ollama Cloud（`glm-5.2:cloud`，env `PERSONA_OLLAMA_MODEL` 覆盖）。

## 注入 OpenClaw

把选定卡的**正文**作为承载 agent 的 instructions / persona（system prompt）。装机时选一张卡
注入 agent 配置即可。**无状态**：persona 层不写持久化、不需要 memory——换卡就是换一段静态文本。
