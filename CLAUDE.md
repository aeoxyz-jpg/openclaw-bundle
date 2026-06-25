# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

A **planning-stage** repository for **OpenClaw 个人助理 Bundle** — a pre-configured,
ready-to-run OpenClaw personal-assistant bundle distributed to non-technical users
(friends / SMB clients), installed and operated hands-on by the maintainer.

Right now the only artifact is `PROJECT_PLAN.md` — a living document holding locked
decisions (with their rationale), architecture, feature scope, and the roadmap. **There
is no code yet.** No build/test/lint tooling exists; do not invent commands. `PROJECT_PLAN.md`
is the source of truth — read it before any work, and when a premise changes, update the
decision log there rather than silently diverging.

## Architecture invariants (the load-bearing walls)

These cut across every record-type skill in the bundle. Violating them defeats the whole
point of the project.

- **Model extracts only.** All arithmetic, validation, and DB writes go through
  deterministic scripts — never the LLM. This is the bundle's trust承重墙 (`PROJECT_PLAN.md` §3).
- **Single deterministic write entry point** (`log_entry` pattern). Reuse it across skills
  (expense, reminder-ack, kanban) — adding a new record skill means reusing this wall,
  not building a parallel one.
- **Permission separation (D7).** Record/extraction capability is physically separated
  from outbound capability. **Verified against OpenClaw docs (2026.6): permission grain is
  per-agent, NOT per-skill.** SKILL.md frontmatter carries no permissions ("Skills do not
  grant permissions"); there is no per-skill `network=false` flag. So the separation lives
  in the gateway config: run accounting-type skills and outbound skills on **different agents**,
  each with `agents.list[].tools.deny` (accounting agent denies `web_fetch`/`web_search`/
  `browser`/`exec`) plus `agents.list[].sandbox.{mode,workspaceAccess}` isolation. Network
  isolation comes from sandbox + tool deny, not skill declaration. Any outbound
  (`send_message`) or calendar write **must pass through ack** — for the postmaster MCP
  server, filter its write tools via `openclaw mcp configure` tool filters and enforce ack
  on the **OpenClaw side** via `execApprovals` (`allowAutoAllowSkills: false`), never
  delegated to the generic server itself. (See `PROJECT_PLAN.md` D7 / §8.)
- **Three-layer persistence (D6).** SQLite (system of record, **local non-iCloud path**
  — iCloud sync corrupts the db, hard constraint) + image folder (receipt originals) +
  one-way vault dump (human-facing markdown).

## Structural decisions that shape where code goes

- **Bundle, not fork (D1).** Everything lives in the skill + config layer; never touch
  OpenClaw runtime. Touching runtime is the only valid reason to fork — so don't.
- **Two layers (D8):** `core/` (generic, distributable) vs `personal-overlay/`
  (maintainer's vault paths, personal config, paid/advanced items). Install supports
  core-only or core+overlay — this is a config switch, not a refactor.
- **LLM via Ollama daemon (D5):** unified interface over local small models (trivial
  extraction / intent) + Ollama Cloud (reasoning + vision). Subscription model, no API key.
- **Pinned versions (D4):** no blind upgrades; security patches via manual re-packaging.
- **Persona is thin and stateless (D10):** static persona-card config + prompt only —
  no affect, no relationship state, no persistence.

## Current state & next action

Per `PROJECT_PLAN.md` §6: `expense-tracker/` is specced (CONTEXT.md, IMPLEMENTATION_SPEC.md,
SKILL.md, schema.sql) but **not yet created in this repo**. The next action is Phase 1 —
implement the expense-tracker **text path** (normalize + `log_entry` + minimal query),
following the build order in IMPLEMENTATION_SPEC §0. Do **not** scaffold all scripts at once.

Roadmap priority logic (§5): build the highest-uncertainty piece first (the self-built
expense architecture), defer mature low-risk features (reminders / calendar / weather).
Build one slice end-to-end; don't spread a thin horizontal layer.

## OpenClaw mechanics (verified against docs, 2026.6)

- **SKILL.md frontmatter keys** (no permissions here): top-level `name`, `description`,
  `version`, `homepage`, `user-invocable`, `hidden`, `command-dispatch`, `command-tool`,
  `metadata`; under `metadata.openclaw.*`: `requires.{bins,anyBins,env,config,platforms}`,
  `primaryEnv`, `envVars`, `install`, `os`, `emoji`, `enabled`/`always`, `skillKey`
  (`metadata.clawdbot` is a legacy alias). Permissions live in gateway config, not here
  (see D7 above).
- **Scheduling (D9)** is two mechanisms — pick by task: **cron** (Gateway scheduler,
  persistent, precise timing, isolated or context-preserving sessions) for punctual jobs
  like the morning brief; **heartbeat** (periodic main-session turn, ~30 min default, full
  context, approximate timing) for batched context-heavy jobs like the mail sweep. Known
  gotcha: cron `wakeMode:"now"` can be delayed by heartbeat coalescing (issue #11572).
- **MCP servers** register via `mcp.servers` config + `openclaw mcp add` / `openclaw mcp
  configure` (the latter sets tool filters). This is how postmaster gets wired in.
