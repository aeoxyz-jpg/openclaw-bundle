"""Model extraction step: natural language -> §1 JSON.

The ONLY script that calls the model (Ollama). It identifies values only — no
arithmetic, no validation, no writes. Those belong to prepare/log_entry.
See IMPLEMENTATION_SPEC §1, §2.1.
"""
import json
import os
import sys
import urllib.request

# Ollama Cloud model, called via the local daemon with the :cloud tag (needs
# `ollama signin` — no API key). Picked over qwen3.5:cloud on a speed dogfood
# (glm-5.2 ~3x faster, equal extraction quality). Full-cloud avoids per-machine
# local-model deps (D5 simplification; §8 hardware floor). Override via env.
DEFAULT_MODEL = os.environ.get("EXPENSE_OLLAMA_MODEL", "glm-5.2:cloud")
DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

_FIELDS = ("kind", "value", "category", "note", "occurred_at", "confidence")


def _build_prompt(raw_text, now_iso):
    return (
        "Extract a single expense or mileage record from the user message as JSON.\n"
        f"Today is {now_iso}. Resolve relative dates (e.g. \"yesterday\") to an ISO date.\n"
        "Fields:\n"
        "  kind: 'expense' or 'mileage'\n"
        "  value: number — dollars for expense, miles for mileage (raw, do not convert)\n"
        "  category, note: strings or null\n"
        "  occurred_at: ISO date, or null if unknown\n"
        "  confidence: 0..1\n"
        "  needs_clarification: true if kind or value cannot be read\n"
        "Output ONLY the JSON object, nothing else.\n"
        f"User message: {raw_text}"
    )


def _extract_json(text):
    try:
        return json.loads(text)
    except (ValueError, TypeError):
        pass
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except ValueError:
            return None
    return None


def _parse_response(text):
    obj = _extract_json(text)
    if obj is None:
        return {f: None for f in _FIELDS} | {"needs_clarification": True}
    out = {f: obj.get(f) for f in _FIELDS}
    out["needs_clarification"] = bool(obj.get("needs_clarification", False))
    return out


def _http_post(url, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def normalize(raw_text, now_iso, model=DEFAULT_MODEL, host=DEFAULT_HOST):
    payload = {
        "model": model,
        "prompt": _build_prompt(raw_text, now_iso),
        "stream": False,
        "format": "json",
    }
    resp = _http_post(f"{host}/api/generate", payload)
    return _parse_response(resp.get("response", ""))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: normalize.py <raw_text> <now_iso>")
    print(json.dumps(normalize(sys.argv[1], sys.argv[2]), ensure_ascii=False))
