"""Deterministic prepare for reminders: validate intent, decide status.

Load-bearing wall: the model only extracts intent; this script validates and shapes
the row. Pure function, no db writes, no model calls.
"""
from datetime import date


def _clarify(missing):
    return {"status": "needs_clarification", "row": None, "missing": missing, "error": None}


def _invalid(error):
    return {"status": "invalid", "row": None, "missing": [], "error": error}


def prepare(normalized, now_iso):
    text = (normalized.get("text") or "").strip()
    kind = normalized.get("kind")

    missing = []
    if not text:
        missing.append("text")
    if kind not in ("recurring", "oneoff"):
        missing.append("kind")
    if normalized.get("needs_clarification") or missing:
        return _clarify(missing or ["text", "kind"])

    if kind == "recurring":
        schedule = normalized.get("schedule") or "daily"
        if schedule != "daily":
            return _invalid(f"暂只支持 daily recurring，收到: {schedule}")
        row = {"text": text, "kind": "recurring", "schedule": "daily", "due_at": None}
        return {"status": "ok", "row": row, "missing": [], "error": None}

    # oneoff
    due = normalized.get("due_at")
    if not due:
        return _clarify(["due_at"])
    try:
        # model may hand back a datetime ("...T15:00:00") when the user said a time;
        # we store dates only, so keep the date part.
        d = date.fromisoformat(str(due)[:10])
    except (ValueError, TypeError):
        return _invalid(f"无法解析日期: {due}")
    if d < date.fromisoformat(now_iso[:10]):
        return _invalid("提醒日期不能在过去")
    row = {"text": text, "kind": "oneoff", "schedule": None, "due_at": d.isoformat()}
    return {"status": "ok", "row": row, "missing": [], "error": None}
