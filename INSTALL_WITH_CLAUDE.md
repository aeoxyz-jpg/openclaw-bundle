# 用 Claude Code 装这个 bundle（给 Claude Code 读）

> 你是 Claude Code，正在客户的 Mac 上安装 OpenClaw 个人助理 bundle。维护者在场、批准你的
> 工具调用。确定性步骤交给 `ops/setup.py` 和 `ops/doctor.py`——**调它们，别自己重造**。你的活是
> 编排 + 填这两个脚本之间的交互/判断缺口 + 排障。

## 🔑 写任何 openclaw.json 前必读（最重要的护栏）

`openclaw.json` 的 schema **经常随版本变，格式稍差就让 Gateway 挂**。所以写任何 config 前：

1. 跑 `openclaw --version` 拿本机实际版本。
2. **实时拉官方文档**（docs.openclaw.ai 的 gateway/security、cli/policy、tools/skills），核对
   当前 `agents.list[].tools.deny` / `sandbox` / `execApprovals` / `mcp.servers` 的字段名与结构。
3. **不靠训练知识、不照搬模板逐字**——把 setup.py 打印的块与 live 文档对账；字段对不上**以文档
   为准**，并把差异回报维护者。
4. `ops/templates/*.json5` 头部注释记了它对照的版本；客户机版本与之不符时，以最新文档为准。

`doctor.py` 的 "config parses" 只验语法、不验 schema 正确，这道对账填那个缺口。

## 其他护栏

- **绝不**把密钥/token 回显进 transcript（用 env / 文件引用）。
- db 必须非 iCloud 路径——`setup.py` 已强制（`--db-dir` 别指到 iCloud）。
- **D7 安全块不得自动批准**：见 phase 5。
- `doctor` 持续红 → 停下问维护者，不反复盲试换方案。

## 安装阶段

1. **preflight**：跑 `python3.11 ops/setup.py`（它的 phase 1 会查依赖）或先 `python3.11 ops/doctor.py`。
   缺 node/ollama/openclaw → 引导 `brew install ...`、`ollama signin`、`ollama pull bge-m3`。
   语音引擎（本地，无 pip）：`say` 系统自带（TTS 默认）；STT 跑 `brew install whisper-cpp` +
   下 ggml-base 模型（记下模型绝对路径，配置要用）；Piper（可选 TTS 升级）`brew install piper-tts` +
   下中文模型。语音的接线全在 openclaw.json，见末尾"语音配置"段。
2. **OpenClaw + onboard**：`npm install -g openclaw@latest`，然后
   `openclaw onboard --install-daemon`——**交互式**，交还给维护者走向导，你等待，不替填。
3. **装 skill**：`for s in expense-tracker kanban reminder; do openclaw skills install ./core/$s --global; done`
4. **跑 setup.py**：`python3.11 ops/setup.py --db-dir ~ --persona default`（要邮件加
   `--with-postmaster --postmaster-dist <dist/index.js 绝对路径>`）。它建库 + 打印 config 块 + 写 soul 草稿。
5. **🔒 D7 安全 config 闸**：先按上面"写前必读"核对 live 文档；对 setup 打印的**每个** agent 权限块，
   **用 Edit 写 openclaw.json 之前**，先向维护者复述该块 deny 了什么 / 为何（记账 agent 断网、
   execApprovals 限定只跑 bundle python）**并说明已与 live 文档对账**，维护者点头才写。
6. **贴 soul 草稿**：把 setup 写的 `*-soul.draft.md` 内容贴进承载 agent 的 soul.md / system prompt。
7. **验收**：`python3.11 ops/doctor.py --cloud` 必须全绿（含 voice 项）；FAIL/WARN 逐项诊断修复，
   修不好就停下问维护者。
8. **冒烟**：让维护者在 Telegram 发"午饭 23 块" → 应记账落库；"加个任务买牛奶" → 应进看板。

## 语音配置（STT/TTS，纯 openclaw.json，无 skill）

语音 I/O **不需要任何 skill**——OpenClaw 原生支持：入站音频自动转写（STT）、回复自动朗读（TTS），
全靠 openclaw.json 配置。**先按上面"写任何 openclaw.json 前必读"核对 live 文档**（下面的 schema
是 2026-06 docs.openclaw.ai 的，可能已漂移，以你实时拉到的为准）：
- STT：docs.openclaw.ai/nodes/audio + /tools/media-overview（`tools.media.audio`）
- TTS：docs.openclaw.ai/tools/tts（`messages.tts`）

这两块不是 D7 安全块（不涉及权限隔离），不必走 phase 5 的逐块复述闸；但仍要核对 schema 再写。

### STT：入站音频 → 本地 whisper.cpp（自动转写）

OpenClaw 原生：配好后，入站语音消息自动转写——把 `Body` 换成 `[Audio]` 块并设 `{{Transcript}}`，
agent 直接读到文字，无需 skill 指令。用 `tools.media.audio.models[]` 的 `type:"cli"` 条目。

直接调 whisper.cpp 的 `whisper-cli`，不要 wrapper：用 `-nt`（无时间戳）让转写纯文本走 stdout，
OpenClaw 捕获 stdout 作 `{{Transcript}}`（whisper-cli 的进度/系统信息走 stderr，不污染）。
注意 whisper-cli 的参数与文档里的 openai-whisper 示例不同（`-m <模型> -f <文件>`，非 `--model`）。

merge 进 openclaw.json（把 `<ggml 模型绝对路径>` 换成实际路径，如 `~/.whisper/ggml-base.bin`）：
```json5
{
  tools: {
    media: {
      audio: {
        enabled: true,
        maxBytes: 20971520,
        models: [
          // 本地 whisper.cpp 直调；{{MediaPath}} = 入站音频路径，OpenClaw 填入。
          // -l auto 自动识别语言（已知中文可固定 "zh" 省 ~1s）；-nt 纯文本无时间戳。
          {
            type: "cli",
            command: "whisper-cli",
            args: ["-m", "<ggml 模型绝对路径>", "-f", "{{MediaPath}}", "-l", "auto", "-nt"],
            timeoutSeconds: 180,
          },
        ],
      },
    },
  },
}
```

### TTS：回复 → 本地 macOS `say`（自动朗读）

`messages.tts` + `auto:"always"`，provider `tts-local-cli` 指向系统自带的 `say`（零安装、本地）：
```json5
{
  messages: {
    tts: {
      auto: "always",
      provider: "tts-local-cli",
      providers: {
        "tts-local-cli": {
          command: "say",
          args: ["-o", "{{OutputPath}}", "{{Text}}"],
          outputFormat: "wav",
          timeoutMs: 120000,
        },
      },
    },
  },
}
```

要更好音质（Piper 升级）：装 `piper-tts` + 中文模型后，把 `command`/`args` 换成
`"piper"` / `["--text", "{{Text}}", "--output_file", "{{OutputPath}}"]`（可在 `agents.list[].tts`
里 per-agent 覆盖，deep-merge 全局）。

### 冒烟（语音）

维护者在 Telegram 发一条**语音**"午饭 23 块" → 应被本地 whisper 转写并记账；agent 回复应被 `say`
朗读回去。`doctor.py --cloud` 的 voice 项确认 say + whisper.cpp 就位。
