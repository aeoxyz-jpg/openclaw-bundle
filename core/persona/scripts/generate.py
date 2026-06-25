"""Persona-card generator: plain-language description -> static persona card.

Thin, stateless (D10): the output is a static markdown card (frontmatter + body)
to inject as an agent's persona/system prompt. No persistence, no affect, no state.
Text model via Ollama Cloud. The card is config — there's no load-bearing wall here.
"""
import json
import os
import sys
import urllib.request

DEFAULT_MODEL = os.environ.get("PERSONA_OLLAMA_MODEL", "glm-5.2:cloud")
DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")


def _build_prompt(description):
    return (
        "Generate a STATIC persona card for a personal-assistant agent, in Chinese.\n"
        "The card is injected into the agent's system prompt (agent.md / soul.md / "
        "rules.md) and stays RESIDENT in the context window, so it MUST be concise.\n"
        "Output markdown with YAML frontmatter, exactly this shape:\n"
        "---\n"
        "name: <短名字>\n"
        "style: <一句话风格>\n"
        "---\n"
        "<2-4 句角色与边界定义>\n\n"
        "风格示例：\n"
        '- 用户："..." → 你："..."\n'
        '- 用户："..." → 你："..."\n\n'
        "Rules: static personality/style only — no memory, no emotional/relationship "
        "state, no tracking. Convey tone with 1-2 few-shot 风格示例, NOT long prose. "
        "Keep the whole card under ~12 lines. Output ONLY the card.\n"
        f"User description: {description}"
    )


def _normalize_card(text):
    t = text.strip()
    if t.startswith("```"):
        lines = t.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        t = "\n".join(lines).strip()
    return t


def _http_post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.loads(r.read().decode())


def generate(description, model=DEFAULT_MODEL, host=DEFAULT_HOST):
    payload = {"model": model, "prompt": _build_prompt(description), "stream": False}
    resp = _http_post(f"{host}/api/generate", payload)
    return _normalize_card(resp.get("response", ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit('usage: generate.py "<大白话描述>"   # 输出人格卡 markdown，存成 cards/<name>.md')
    print(generate(sys.argv[1]))
