"""Edit/review flow: list flagged entries and apply deterministic corrections.

Load-bearing wall holds: the model re-extracts a correction via normalize/prepare,
but the UPDATE itself is deterministic here — the model never builds SQL. Edits are
in-place (no audit trail yet, PROJECT_PLAN §8) and clear needs_review (human-checked).
See IMPLEMENTATION_SPEC §7, SKILL.md Workflow Edit.
"""
import json
import sqlite3
import sys


def list_review(con):
    """Active entries flagged needs_review=1, both kinds, for the agent to read back."""
    out = []
    for r in con.execute(
            "SELECT id, amount_cents, category, note, occurred_at, confidence "
            "FROM expenses WHERE needs_review = 1 AND deleted_at IS NULL "
            "ORDER BY occurred_at DESC, id DESC"):
        out.append({"kind": "expense", "id": r[0], "amount_cents": r[1],
                    "category": r[2], "note": r[3], "occurred_at": r[4], "confidence": r[5]})
    for r in con.execute(
            "SELECT id, distance_tenths, category, note, occurred_at, confidence "
            "FROM mileage WHERE needs_review = 1 AND deleted_at IS NULL "
            "ORDER BY occurred_at DESC, id DESC"):
        out.append({"kind": "mileage", "id": r[0], "distance_tenths": r[1],
                    "category": r[2], "note": r[3], "occurred_at": r[4], "confidence": r[5]})
    return out


def edit_entry(con, kind, entry_id, row):
    """In-place update of content fields; clears needs_review. Raises if no active row."""
    if kind == "expense":
        cur = con.execute(
            "UPDATE expenses SET amount_cents=?, category=?, note=?, occurred_at=?, needs_review=0 "
            "WHERE id=? AND deleted_at IS NULL",
            (row["amount_cents"], row.get("category"), row.get("note"),
             row.get("occurred_at"), entry_id))
        con.commit()
        if cur.rowcount == 0:
            raise ValueError(f"no active expense id={entry_id}")
        return {"id": entry_id, "receipt": f"已更新 #{entry_id}: ${row['amount_cents'] / 100:.2f}"}

    if kind == "mileage":
        cur = con.execute(
            "UPDATE mileage SET distance_tenths=?, category=?, note=?, occurred_at=?, needs_review=0 "
            "WHERE id=? AND deleted_at IS NULL",
            (row["distance_tenths"], row.get("category"), row.get("note"),
             row.get("occurred_at"), entry_id))
        con.commit()
        if cur.rowcount == 0:
            raise ValueError(f"no active mileage id={entry_id}")
        miles = row["distance_tenths"] / 10
        return {"id": entry_id, "receipt": f"已更新 #{entry_id}: {miles} 英里"}

    raise ValueError(f"unsupported kind: {kind}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: edit.py <db_path> list | edit.py <db_path> <kind> <id>  (row JSON on stdin)")
    db_path = sys.argv[1]
    con = sqlite3.connect(db_path)
    try:
        if sys.argv[2] == "list":
            print(json.dumps(list_review(con), ensure_ascii=False))
        else:
            kind, entry_id = sys.argv[2], int(sys.argv[3])
            row = json.load(sys.stdin)
            print(json.dumps(edit_entry(con, kind, entry_id, row), ensure_ascii=False))
    finally:
        con.close()
