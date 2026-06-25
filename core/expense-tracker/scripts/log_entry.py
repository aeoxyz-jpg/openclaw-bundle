"""The single deterministic write entry point (load-bearing wall).

Every record-type skill in the bundle reuses this pattern: the model never
writes; all writes go through here. Accepts a prepared+confirmed row and routes
by kind. See IMPLEMENTATION_SPEC §2.3.
"""
import json
import sqlite3
import sys
from datetime import datetime


def log_entry(con, kind, row, now_iso=None):
    created_at = now_iso or datetime.now().isoformat(timespec="seconds")

    if kind == "expense":
        cur = con.execute(
            "INSERT INTO expenses"
            "(amount_cents, category, note, occurred_at, created_at, source, "
            " confidence, needs_review, receipt_path) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (row["amount_cents"], row.get("category"), row.get("note"),
             row.get("occurred_at"), created_at, row["source"],
             row.get("confidence"), row["needs_review"], row.get("receipt_path")),
        )
        con.commit()
        cents = row["amount_cents"]
        receipt = f"已记 ${cents / 100:.2f} {row.get('category') or ''}（{row.get('occurred_at')}）".strip()
        return {"id": cur.lastrowid, "receipt": receipt}

    if kind == "mileage":
        cur = con.execute(
            "INSERT INTO mileage"
            "(distance_tenths, category, note, occurred_at, created_at, source, "
            " confidence, needs_review) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (row["distance_tenths"], row.get("category"), row.get("note"),
             row.get("occurred_at"), created_at, row["source"],
             row.get("confidence"), row["needs_review"]),
        )
        con.commit()
        miles = row["distance_tenths"] / 10
        receipt = f"已记里程 {miles} 英里 {row.get('category') or ''}（{row.get('occurred_at')}）".strip()
        return {"id": cur.lastrowid, "receipt": receipt}

    raise ValueError(f"unsupported kind: {kind}")


if __name__ == "__main__":
    # usage: log_entry.py <db_path> <kind>  (row JSON on stdin)
    if len(sys.argv) != 3:
        sys.exit("usage: log_entry.py <db_path> <kind>  (row JSON on stdin)")
    db_path, kind = sys.argv[1], sys.argv[2]
    row = json.load(sys.stdin)
    con = sqlite3.connect(db_path)
    try:
        print(json.dumps(log_entry(con, kind, row), ensure_ascii=False))
    finally:
        con.close()
