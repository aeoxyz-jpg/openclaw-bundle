"""Deterministic prepare step: convert + validate + decide status.

Load-bearing wall: ALL arithmetic and validation happen here, never in the model.
Pure function — no db writes, no model calls. See IMPLEMENTATION_SPEC §2.2-§4.
"""
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

READBACK_THRESHOLD_CENTS = 5000   # $50.00
NEEDS_REVIEW_CONF = 0.6
RECEIPT_TOLERANCE_CENTS = 2       # Phase 2 placeholder


def _to_cents(value):
    return int((Decimal(str(value)) * 100).to_integral_value(rounding=ROUND_HALF_UP))


def _to_tenths(value):
    return int((Decimal(str(value)) * 10).to_integral_value(rounding=ROUND_HALF_UP))


def _join(*vals):
    """Join non-empty fields with a comma for read-back/receipt text."""
    return "，".join(str(v) for v in vals if v)


def _clarify(kind, missing):
    return {"status": "needs_clarification", "kind": kind, "row": None,
            "readback": None, "missing": missing, "error": None}


def _invalid(kind, error):
    return {"status": "invalid", "kind": kind, "row": None,
            "readback": None, "missing": [], "error": error}


def prepare(normalized, now_iso, source="text", receipt_path=None):
    kind = normalized.get("kind")
    value = normalized.get("value")

    # 1. clarification — model couldn't read kind/value, or they're missing
    missing = []
    if kind not in ("expense", "mileage"):
        missing.append("kind")
    if value is None:
        missing.append("value")
    if normalized.get("needs_clarification") or missing:
        return _clarify(kind, missing or ["kind", "value"])

    # 2. value validation — refunds/negatives out of scope this Phase
    try:
        v = Decimal(str(value))
    except (ArithmeticError, ValueError, TypeError):
        return _invalid(kind, "无法解析金额")
    if v <= 0:
        return _invalid(kind, "暂不支持退款记账（金额需大于 0）")

    # 3. date — null defaults to today; unparseable / future is invalid
    occurred = normalized.get("occurred_at") or now_iso[:10]
    try:
        d = date.fromisoformat(occurred)
    except ValueError:
        return _invalid(kind, f"无法解析日期: {occurred}")
    if d > date.fromisoformat(now_iso[:10]):
        return _invalid(kind, "日期不能在未来")

    # 4. convert + flags
    conf = normalized.get("confidence")
    needs_review = 1 if (conf is not None and conf < NEEDS_REVIEW_CONF) else 0
    row = {
        "category": normalized.get("category"),
        "note": normalized.get("note"),
        "occurred_at": d.isoformat(),
        "source": source,
        "confidence": conf,
        "needs_review": needs_review,
    }

    if kind == "expense":
        row["amount_cents"] = _to_cents(v)
        if source == "receipt":
            row["receipt_path"] = receipt_path
            # ±2c tolerance: line items should sum to the total (load-bearing wall —
            # the script reconciles the numbers the vision model read, not the model).
            items = normalized.get("line_items")
            if items and abs(sum(_to_cents(x) for x in items) - row["amount_cents"]) > RECEIPT_TOLERANCE_CENTS:
                row["needs_review"] = 1
        if row["amount_cents"] >= READBACK_THRESHOLD_CENTS:
            desc = _join(f"${row['amount_cents'] / 100:.2f}", row["category"],
                         row["note"], row["occurred_at"])
            readback = f"记一笔 {desc}，对吗？"
            return {"status": "needs_readback", "kind": kind, "row": row,
                    "readback": readback, "missing": [], "error": None}
        return {"status": "ok", "kind": kind, "row": row,
                "readback": None, "missing": [], "error": None}

    # mileage — always read-back (manually reported, must confirm before logging)
    row["distance_tenths"] = _to_tenths(v)
    miles = row["distance_tenths"] / 10
    desc = _join(f"{miles} 英里", row["category"], row["note"], row["occurred_at"])
    readback = f"记一笔里程 {desc}，对吗？"
    return {"status": "needs_readback", "kind": kind, "row": row,
            "readback": readback, "missing": [], "error": None}
