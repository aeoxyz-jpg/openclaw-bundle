"""Intent extraction for kanban (load-bearing wall: model extracts, scripts act).

Natural language -> {action, title, col, note, needs_clarification}. The model only
classifies intent and maps column names; cards.py does the actual CRUD. Text model
via Ollama Cloud (same as expense normalize). See SKILL.md.
"""
import json
import os
import sys
import urllib.request

DEFAULT_MODEL = os.environ.get("KANBAN_OLLAMA_MODEL", "glm-5.2:cloud")
DEFAULT_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")

_FIELDS = ("action", "title", "col", "note")


def _build_prompt(raw_text):
    return (
        "Extract the kanban command from the user message as JSON.\n"
        "actions: add (new card), move (change column), edit (change title/note), "
        "delete, show (display the board).\n"
        "columns: backlog, todo, doing, done. Map Chinese: 待办池/以后->backlog, "
        "待办->todo, 进行中/在做->doing, 完成/做完/搞定->done.\n"
        "Fields:\n"
        "  action: one of the actions above\n"
        "  title: the card title (for add) or a keyword to locate it (move/edit/delete)\n"
        "  col: for move, the destination column. For add, set it ONLY if the user "
        "explicitly names a column, otherwise null.\n"
        "  note: or null\n"
        "  needs_clarification: true if the action can't be determined\n"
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


def _parse_intent(text):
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


def normalize_intent(raw_text, model=DEFAULT_MODEL, host=DEFAULT_HOST):
    payload = {"model": model, "prompt": _build_prompt(raw_text),
               "stream": False, "format": "json"}
    resp = _http_post(f"{host}/api/generate", payload)
    return _parse_intent(resp.get("response", ""))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: intent.py <raw_text>")
    print(json.dumps(normalize_intent(sys.argv[1]), ensure_ascii=False))
