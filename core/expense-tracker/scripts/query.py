"""Read-only aggregation over expenses (Phase 1: expense only).

Aggregation (SUM/COUNT) is computed in SQL — the model never sums. Calendar-aligned
windows: today / this week (Mon) / this month. See IMPLEMENTATION_SPEC §2.4.
"""
import json
import sqlite3
import sys
from datetime import date, timedelta

RECENT_LIMIT = 5


def _window_start(window, today):
    if window == "today":
        return today
    if window == "week":
        return today - timedelta(days=today.weekday())
    if window == "month":
        return today.replace(day=1)
    raise ValueError(f"unknown window: {window}")


def query(con, window, now_iso, category=None):
    today = date.fromisoformat(now_iso[:10])
    start = _window_start(window, today).isoformat()
    end = today.isoformat()

    where = "WHERE deleted_at IS NULL AND occurred_at >= ? AND occurred_at <= ?"
    params = [start, end]
    if category is not None:
        where += " AND category = ?"
        params.append(category)

    total, count = con.execute(
        f"SELECT COALESCE(SUM(amount_cents), 0), COUNT(*) FROM expenses {where}",
        params).fetchone()
    recent = [
        {"id": r[0], "amount_cents": r[1], "category": r[2], "note": r[3], "occurred_at": r[4]}
        for r in con.execute(
            f"SELECT id, amount_cents, category, note, occurred_at FROM expenses {where} "
            f"ORDER BY occurred_at DESC, id DESC LIMIT {RECENT_LIMIT}", params)
    ]
    return {"window": window, "kind": "expense", "category": category,
            "total_cents": total, "count": count, "recent": recent}


if __name__ == "__main__":
    if len(sys.argv) < 4:
        sys.exit("usage: query.py <db_path> <window> <now_iso> [category]")
    db_path, window, now_iso = sys.argv[1], sys.argv[2], sys.argv[3]
    category = sys.argv[4] if len(sys.argv) > 4 else None
    con = sqlite3.connect(db_path)
    try:
        print(json.dumps(query(con, window, now_iso, category), ensure_ascii=False))
    finally:
        con.close()
