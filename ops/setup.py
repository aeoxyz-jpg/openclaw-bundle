#!/usr/bin/env python3.11
"""OpenClaw Bundle setup — one command to assemble a fresh install.

Mirrors doctor.py. Writes bundle-owned artifacts (sqlite dbs, a soul draft); for
OpenClaw-managed config it only RENDERS + PRINTS for the maintainer to paste
(D7 stays human-in-loop). Verify the result with `doctor.py`.

  python3.11 ops/setup.py --db-dir ~ --persona default [--with-postmaster]
  (Piper TTS upgrade is opt-in via the PIPER_MODEL env var, checked by doctor.py.)
"""
import argparse
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # ops/ on path
import doctor
import setuplib

BUNDLE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (skill dir, db filename, initdb script)
SKILLS = [
    ("expense-tracker", "ledger.db"),
    ("kanban", "kanban.db"),
    ("reminder", "reminder.db"),
]
PERSONA_DIR = os.path.join(BUNDLE, "core", "persona", "cards")
GUIDANCE = os.path.join(BUNDLE, "core", "persona", "memory-guidance.md")
ACCT_TEMPLATE = os.path.join(BUNDLE, "ops", "templates", "agent-accounting.json5")
POSTMASTER_TEMPLATE = os.path.join(BUNDLE, "core", "postmaster", "openclaw.postmaster.json5")
DEFAULTS = os.path.join(BUNDLE, "ops", "openclaw.bundle-defaults.json5")


def preflight():
    """Reuse doctor's read-only probes; FAIL on a missing hard dep."""
    checks = [
        ("python3.11", doctor._bin("python3.11")),
        ("node", doctor._bin("node")),
        ("ollama daemon", doctor._ollama_daemon),
        ("ollama signin", doctor._ollama_signin),
        ("voice: say", setuplib.check_say),
    ]
    bad = []
    for name, fn in checks:
        try:
            status, detail = fn()
        except Exception as e:
            status, detail = "FAIL", f"{type(e).__name__}: {e}"
        print(f"  [{status:<4}] {name}: {detail}")
        if status == "FAIL":
            bad.append(name)
    return bad


def init_dbs(db_dir, did):
    for skill, dbname in SKILLS:
        script = os.path.join(BUNDLE, "core", skill, "scripts", "initdb.py")
        db_path = os.path.join(os.path.expanduser(db_dir), dbname)
        r = subprocess.run([sys.executable, script, db_path],
                           capture_output=True, text=True)
        if r.returncode != 0:
            # initdb's iCloud rail (D6) and other errors propagate here.
            sys.exit(f"initdb failed for {skill}: {r.stderr.strip() or r.stdout.strip()}")
        did.append(f"created {db_path}")
        print(f"  [OK  ] {skill}: {db_path}")
    return [os.path.join(os.path.expanduser(db_dir), n) for _, n in SKILLS]


def render_config(with_postmaster, postmaster_dist, paste):
    with open(ACCT_TEMPLATE) as f:
        acct = setuplib.render_template(f.read(), {})  # no placeholders, passthrough
    paste.append(("记账类 agent 权限块 → openclaw.json（合并 agents.list / execApprovals）", acct))
    with open(DEFAULTS) as f:
        defaults = f.read()
    paste.append(("全局 defaults → openclaw.json 的 agents.defaults（合并）", defaults))
    if with_postmaster:
        with open(POSTMASTER_TEMPLATE) as f:
            pm = setuplib.render_template(f.read(), {"POSTMASTER_DIST": postmaster_dist})
        paste.append(("postmaster MCP + agent → openclaw.json（合并 mcp.servers / agents.list）", pm))


def write_soul(persona, out_dir, did, paste):
    persona_path = os.path.join(PERSONA_DIR, f"{persona}.md")
    draft = setuplib.build_soul_draft(persona_path, GUIDANCE)
    host = os.uname().nodename.split(".")[0]
    out = os.path.join(os.path.expanduser(out_dir), f"{host}-soul.draft.md")
    with open(out, "w") as f:
        f.write(draft)
    did.append(f"wrote soul draft {out}")
    paste.append((f"soul 草稿 {out} → 贴进承载 agent 的 soul.md / system prompt", None))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db-dir", default="~")
    ap.add_argument("--persona", default="default")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--with-postmaster", action="store_true")
    ap.add_argument("--postmaster-dist", default="{{POSTMASTER_DIST}}",
                    help="absolute path to dist/index.js (required with --with-postmaster)")
    ap.add_argument("--skip-preflight", action="store_true")
    args = ap.parse_args()

    if args.with_postmaster and args.postmaster_dist == "{{POSTMASTER_DIST}}":
        sys.exit("--postmaster-dist required when --with-postmaster is set")

    did, paste = [], []
    manual = [
        "openclaw onboard --install-daemon（交互式：auth + 渠道，无法自动）",
        "把上面打印的 config 块粘进 ~/.openclaw/openclaw.json（写前按 runbook 核对 live 文档）",
        "粘贴后跑：python3.11 ops/doctor.py --cloud 验收",
    ]

    print("OpenClaw Bundle Setup\n")
    if not args.skip_preflight:
        print("Phase 1 — preflight")
        bad = preflight()
        if bad:
            sys.exit(f"\n缺少硬依赖: {', '.join(bad)} —— 先装好再跑 setup。")

    print("\nPhase 2 — initdb")
    init_dbs(args.db_dir, did)

    print("Phase 3 — render config（只打印，不写 openclaw.json）")
    render_config(args.with_postmaster, args.postmaster_dist, paste)

    print("Phase 4 — soul draft")
    write_soul(args.persona, args.out_dir, did, paste)

    print("\n" + "=" * 60)
    print("✅ 已替你做：")
    for d in did:
        print(f"   - {d}")
    print("\n📋 请粘贴（OpenClaw 管理的配置，setup 不替你写）：")
    for label, body in paste:
        print(f"\n   ── {label} ──")
        if body:
            for line in body.splitlines():
                print(f"   {line}")
    print("\n⏭️ 仍需手动：")
    for m in manual:
        print(f"   - {m}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
