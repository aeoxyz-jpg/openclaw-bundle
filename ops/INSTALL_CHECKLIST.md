# OpenClaw Bundle 装机 Checklist（活文档）

> 维护者上门装机用。从裸机到"能在 Telegram 对话用"。**每装一台更新一次**——哪步卡壳、
> 哪步能脚本化，记在最下面（PROJECT_PLAN §7）。装完跑 `python3.11 ops/doctor.py --cloud` 验收。
>
> 依赖极少：python 全标准库（**无 pip 安装**），只需系统级的 node / ollama / openclaw。

## 0. 系统依赖（一次性，brew 一把）
```bash
# Homebrew（若没有）：见 https://brew.sh
brew install node ollama        # node 给 OpenClaw + postmaster；ollama 给 LLM
ollama signin                   # cloud 模型（glm-5.2:cloud / gemini-3-flash-preview:cloud），无需 API key
ollama pull bge-m3              # 本地 embedding，给记忆语义搜索（避开 OpenAI key）
```
- [ ] `node -v`（≥20）、`python3 -V`（3.11）、`ollama --version` 都 OK
- [ ] `ollama signin` 完成
- [ ] `ollama pull bge-m3` 完成（记忆 embedding）

## 1. 装 OpenClaw + 起 Gateway（含开机自启）
```bash
npm install -g openclaw@latest
openclaw onboard --install-daemon   # 向导配 auth/gateway/渠道，并装后台服务（= D9 Gateway 保活）
openclaw --version                  # 验证
```
- [ ] onboard 走完（配了 auth + 至少一个渠道，如 Telegram）
- [ ] `--install-daemon` 成功（重启机器后 Gateway 仍在 —— 真机务必验，最易碎）

## 2. 拿 bundle + 一条命令装配
```bash
git clone https://github.com/aeoxyz-jpg/openclaw-bundle.git
cd openclaw-bundle

# 装对话 skill
for s in expense-tracker kanban reminder; do openclaw skills install ./core/$s --global; done

# 一条命令：建库（非 iCloud）+ 打印 config 块 + 写 soul 草稿
python3.11 ops/setup.py --db-dir ~ --persona default
```
- [ ] skills install 成功
- [ ] `setup.py` 跑通：三段式输出，~/ 下有 ledger.db/kanban.db/reminder.db，soul 草稿已写

## 3. 按 setup 打印做（人工，D7 把关）
- [ ] 把打印的**记账类 agent 权限块**粘进 `openclaw.json`（合并 agents.list / execApprovals）
      —— **写前核对 live OpenClaw 文档**（schema 随版本变；用 Claude Code 装见 `INSTALL_WITH_CLAUDE.md`）
- [ ] 把打印的 **agents.defaults**（context/memory，D11）合并进 `openclaw.json`
- [ ] 把 **soul 草稿**（persona + memory-guidance）贴进承载 agent 的 soul.md
- [ ] 选 persona：默认 `default`，要换 `--persona zhengyou`；要新人格
      `python3.11 core/persona/scripts/generate.py "<描述>"`
- [ ] 语音引擎：`brew install whisper-cpp` + 下 ggml-base 模型（STT）；`say` 系统自带（TTS 默认）；
      可选 `brew install piper-tts` + 中文模型（TTS 升级）
- [ ] 语音 config（**纯 openclaw.json，无 skill**）：merge 两块进 `openclaw.json`——
      STT `tools.media.audio`（直调 `whisper-cli -nt`，自动转写入站语音）+ TTS `messages.tts`（`say`，
      `auto:"always"` 自动朗读）。确切 schema 见 `INSTALL_WITH_CLAUDE.md` "语音配置"段；
      **写前核对 live 文档**（docs.openclaw.ai/nodes/audio、/tools/tts）

## 4.（可选）postmaster 邮件/日历
- [ ] 用户原生 **Mail.app / Calendar.app 已登录**账号
- [ ] 构建：`cd <PATH>/Email-Calendar-Manager && npm install && npm run build`
- [ ] 注册：`openclaw mcp add postmaster --command node --arg <PATH>/dist/index.js`
      （或 merge `core/postmaster/openclaw.postmaster.json5`）+ 配 agent 权限块
- [ ] **向用户说明软 ack**：发邮件/改日历前 agent 会复述，确认无误再执行（injection 风险残留）
- [ ] `doctor.py` 的 "postmaster" 变 OK

## 5. 验收
- [ ] `python3.11 ops/doctor.py --cloud` 全绿（接了 postmaster 则全部 OK）
- [ ] 每个装的 skill 在 Telegram 各跑一次真实操作

> 未来加 skill 时补：daily-brief、weather（§4 清单里还没实现的）。

## 装机记录（每台一段）
<!-- 日期 / 机器 / macOS 版本 / 踩的坑 / 这次手动做了啥、下次能脚本化的 -->
