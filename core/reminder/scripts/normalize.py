"""Model extraction for reminders: natural language -> intent JSON.

The only script that calls the model. Identifies only (text/kind/schedule/due);
prepare validates, store writes. Text model via Ollama Cloud.
"""
import json
import os
import sys
import urllib.request

DEFAULT_MODEL = os.environ.get("REMINDER_OLLAMA_MODEL", "glm-5.2:cloud")
DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

_FIELDS = ("text", "kind", "schedule", "due_at", "confidence")


def _build_prompt(raw_text, now_iso):
    return (
        "Extract a reminder from the user message as JSON.\n"
        f"Today is {now_iso}. Resolve relative dates (\"明天\", \"下周一\") to an ISO date.\n"
        "Fields:\n"
        "  text: what to be reminded of (short)\n"
        "  kind: 'recurring' (repeats, e.g. 每天/每周) or 'oneoff' (a single date)\n"
        "  schedule: 'daily' for recurring (only daily supported), else null\n"
        "  due_at: ISO date for oneoff, else null\n"
        "  confidence: 0..1\n"
        "  needs_clarification: true if text or kind can't be read\n"
        "Output ONLY the JSON object.\n"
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


def _parse_reminder(text):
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
    payload = {"model": model, "prompt": _build_prompt(raw_text, now_iso),
               "stream": False, "format": "json"}
    resp = _http_post(f"{host}/api/generate", payload)
    return _parse_reminder(resp.get("response", ""))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: normalize.py <raw_text> <now_iso>")
    print(json.dumps(normalize(sys.argv[1], sys.argv[2]), ensure_ascii=False))
