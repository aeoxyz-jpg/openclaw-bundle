#!/usr/bin/env python3.11
"""OpenClaw Bundle doctor — one command to see what's alive on a user's machine.

For the maintainer (PROJECT_PLAN §7): have the user run `python3.11 ops/doctor.py`
and read the OK/FAIL/WARN lines remotely. Checks the runtime the bundle depends on:
binaries, Ollama daemon + cloud signin, OpenClaw gateway + config, postmaster build,
and that the bundle skill scripts compile.

  python3.11 ops/doctor.py            # fast local checks (no cloud calls)
  python3.11 ops/doctor.py --cloud    # also probe Ollama Cloud (uses a little quota)
"""
import json
import os
import py_compile
import shutil
import subprocess
import sys
import urllib.request
import setuplib

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
BUNDLE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPENCLAW_JSON = os.path.expanduser("~/.openclaw/openclaw.json")

OK, FAIL, WARN = "OK", "FAIL", "WARN"
results = []


def check(name, fn):
    try:
        status, detail = fn()
    except Exception as e:
        status, detail = FAIL, f"{type(e).__name__}: {e}"
    results.append((status, name, detail))


def _bin(name):
    def f():
        path = shutil.which(name)
        return (OK, path) if path else (FAIL, "not on PATH")
    return f


def _sqlite_cli():
    # python's sqlite3 module (stdlib) is what the skills use; the CLI is optional.
    path = shutil.which("sqlite3")
    return (OK, path) if path else (WARN, "optional — only for manual db inspection")


def _ollama_daemon():
    with urllib.request.urlopen(f"{OLLAMA_HOST}/api/version", timeout=5) as r:
        v = json.loads(r.read().decode()).get("version", "?")
    return OK, f"v{v} at {OLLAMA_HOST}"


def _ollama_signin():
    key = os.path.expanduser("~/.ollama/id_ed25519")
    if os.path.exists(key):
        return OK, "signed in (cloud models available)"
    return WARN, "no ~/.ollama/id_ed25519 — cloud models need `ollama signin`"


def _openclaw_bin():
    path = shutil.which("openclaw")
    return (OK, path) if path else (WARN, "openclaw not on PATH")


def _openclaw_config():
    if not os.path.exists(OPENCLAW_JSON):
        return WARN, "~/.openclaw/openclaw.json not found"
    json.load(open(OPENCLAW_JSON))
    return OK, "openclaw.json parses"


def _gateway_alive():
    out = subprocess.run(["pgrep", "-fl", "openclaw"], capture_output=True, text=True)
    if out.returncode == 0 and out.stdout.strip():
        return OK, "openclaw process running"
    return FAIL, "no openclaw process (gateway down?)"


def _compaction_config():
    # bundle recommends configuring active context-management + layered memory defaults.
    if not os.path.exists(OPENCLAW_JSON):
        return WARN, "no openclaw.json to read compaction config from"
    cfg = json.load(open(OPENCLAW_JSON))
    defaults = cfg.get("agents", {}).get("defaults", {})
    comp = defaults.get("compaction") or {}
    mem = defaults.get("memorySearch") or {}
    if comp.get("model") and mem.get("provider"):
        return OK, f"compaction={comp['model']}, memorySearch={mem.get('provider')}"
    if not comp.get("model"):
        return WARN, "no agents.defaults.compaction — merge ops/openclaw.bundle-defaults.json5"
    return WARN, "compaction set but memorySearch missing (may fall back to OpenAI embeddings)"


def _postmaster():
    if not os.path.exists(OPENCLAW_JSON):
        return WARN, "no openclaw.json to read postmaster path from"
    cfg = json.load(open(OPENCLAW_JSON))
    pm = cfg.get("mcp", {}).get("servers", {}).get("postmaster")
    if not pm:
        return WARN, "postmaster not registered in openclaw.json"
    args = pm.get("args", [])
    entry = args[0] if args else None
    if entry and os.path.exists(entry):
        return OK, f"build present: {entry}"
    return FAIL, f"postmaster entry missing: {entry}"


def _skills_compile():
    bad = []
    for skill in ("expense-tracker", "kanban"):
        sdir = os.path.join(BUNDLE, "core", skill, "scripts")
        if not os.path.isdir(sdir):
            bad.append(f"{skill}: no scripts/")
            continue
        for fn in os.listdir(sdir):
            if fn.endswith(".py"):
                try:
                    py_compile.compile(os.path.join(sdir, fn), doraise=True)
                except py_compile.PyCompileError as e:
                    bad.append(f"{skill}/{fn}")
    return (OK, "expense-tracker + kanban compile") if not bad else (FAIL, ", ".join(bad))


def _voice():
    # Local voice infra: macOS `say` (TTS default, must-have) + whisper.cpp STT.
    # Piper (opt-in TTS upgrade) only checked when PIPER_MODEL is set.
    say_s, say_d = setuplib.check_say()
    w_s, w_d = setuplib.check_whisper(os.environ.get("WHISPER_MODEL", "~/.whisper/ggml-base.bin"))
    parts, statuses = [f"say:{say_d}", f"whisper:{w_d}"], [say_s, w_s]
    piper_model = os.environ.get("PIPER_MODEL")
    if piper_model:
        p_s, p_d = setuplib.check_piper(piper_model)
        parts.append(f"piper:{p_d}")
        statuses.append(p_s)
    if say_s == FAIL:
        status = FAIL
    elif WARN in statuses:
        status = WARN
    else:
        status = OK
    return status, " | ".join(parts)


def _cloud_probe():
    payload = {"model": os.environ.get("EXPENSE_OLLAMA_MODEL", "glm-5.2:cloud"),
               "prompt": "reply with: ok", "stream": False}
    data = json.dumps(payload).encode()
    req = urllib.request.Request(f"{OLLAMA_HOST}/api/generate", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        resp = json.loads(r.read().decode())
    if "response" in resp:
        return OK, "cloud model reachable"
    return FAIL, f"unexpected response: {resp}"


def main():
    check("python3.11", _bin("python3.11"))
    check("node", _bin("node"))
    check("sqlite3", _sqlite_cli)
    check("ollama daemon", _ollama_daemon)
    check("ollama signin", _ollama_signin)
    check("openclaw cli", _openclaw_bin)
    check("openclaw config", _openclaw_config)
    check("gateway alive", _gateway_alive)
    check("postmaster", _postmaster)
    check("context/memory", _compaction_config)
    check("bundle skills", _skills_compile)
    check("voice", _voice)
    if "--cloud" in sys.argv:
        check("ollama cloud", _cloud_probe)

    print("OpenClaw Bundle Doctor\n")
    width = max(len(n) for _, n, _ in results)
    for status, name, detail in results:
        print(f"[{status:<4}] {name:<{width}}  {detail}")
    n_fail = sum(1 for s, _, _ in results if s == FAIL)
    n_warn = sum(1 for s, _, _ in results if s == WARN)
    n_ok = sum(1 for s, _, _ in results if s == OK)
    print(f"\nSummary: {n_ok} OK, {n_fail} FAIL, {n_warn} WARN")
    return 1 if n_fail else 0


if __name__ == "__main__":
    sys.exit(main())
