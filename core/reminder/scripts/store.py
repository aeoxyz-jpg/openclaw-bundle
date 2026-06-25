"""Deterministic write entry points for reminders (load-bearing wall).

The model never writes; add_reminder/ack/delete_reminder are the only writes, and
the model never builds SQL. ack is the core legal write (§4). Soft delete.
"""
import json
import sqlite3
import sys
from datetime import datetime


def _now(now_iso):
    return now_iso or datetime.now().isoformat(timespec="seconds")


def add_reminder(con, row, now_iso=None):
    cur = con.execute(
        "INSERT INTO reminders(text, kind, schedule, due_at, created_at) VALUES (?, ?, ?, ?, ?)",
        (row["text"], row["kind"], row.get("schedule"), row.get("due_at"), _now(now_iso)))
    con.commit()
    return {"id": cur.lastrowid, "receipt": f"已设提醒 #{cur.lastrowid}：{row['text']}"}


def ack(con, reminder_id, ack_date, now_iso=None):
    r = con.execute(
        "SELECT text FROM reminders WHERE id=? AND deleted_at IS NULL", (reminder_id,)).fetchone()
    if not r:
        raise ValueError(f"no active reminder id={reminder_id}")
    con.execute(
        "INSERT INTO acks(reminder_id, ack_date, created_at) VALUES (?, ?, ?)",
        (reminder_id, ack_date, _now(now_iso)))
    con.commit()
    return {"id": reminder_id, "receipt": f"已打卡 #{reminder_id}（{ack_date}）：{r[0]}"}


def delete_reminder(con, reminder_id, now_iso=None):
    cur = con.execute(
        "UPDATE reminders SET deleted_at=? WHERE id=? AND deleted_at IS NULL",
        (_now(now_iso), reminder_id))
    con.commit()
    if cur.rowcount == 0:
        raise ValueError(f"no active reminder id={reminder_id}")
    return {"id": reminder_id, "receipt": f"已删除提醒 #{reminder_id}"}


if __name__ == "__main__":
    # usage: store.py <db> add  (row JSON on stdin) | ack <id> <date> | delete <id>
    if len(sys.argv) < 3:
        sys.exit("usage: store.py <db_path> <add|ack|delete> ...")
    con = sqlite3.connect(sys.argv[1])
    op, a = sys.argv[2], sys.argv[3:]
    try:
        if op == "add":
            out = add_reminder(con, json.load(sys.stdin))
        elif op == "ack":
            out = ack(con, int(a[0]), a[1])
        elif op == "delete":
            out = delete_reminder(con, int(a[0]))
        else:
            sys.exit(f"unknown op: {op}")
        print(json.dumps(out, ensure_ascii=False))
    finally:
        con.close()
