"""Read-only reminder queries. reminders_due computes what's owed on a date
deterministically (not the model). Used by morning-brief and "今天要做啥".
"""
import json
import sqlite3
import sys


def reminders_due(con, date_iso):
    """Active reminders owed on date_iso and not yet acked that day."""
    out = []
    # one-off: due exactly on this date
    for r in con.execute(
            "SELECT id, text, kind FROM reminders "
            "WHERE deleted_at IS NULL AND kind='oneoff' AND due_at=? "
            "AND id NOT IN (SELECT reminder_id FROM acks WHERE ack_date=?) ORDER BY id",
            (date_iso, date_iso)):
        out.append({"id": r[0], "text": r[1], "kind": r[2]})
    # recurring daily: owed every day until acked that day
    for r in con.execute(
            "SELECT id, text, kind FROM reminders "
            "WHERE deleted_at IS NULL AND kind='recurring' AND schedule='daily' "
            "AND id NOT IN (SELECT reminder_id FROM acks WHERE ack_date=?) ORDER BY id",
            (date_iso,)):
        out.append({"id": r[0], "text": r[1], "kind": r[2]})
    return out


def list_reminders(con):
    return [{"id": r[0], "text": r[1], "kind": r[2], "schedule": r[3], "due_at": r[4]}
            for r in con.execute(
                "SELECT id, text, kind, schedule, due_at FROM reminders "
                "WHERE deleted_at IS NULL ORDER BY id")]


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: query.py <db_path> <due <date>|list>")
    con = sqlite3.connect(sys.argv[1])
    try:
        if sys.argv[2] == "due":
            out = reminders_due(con, sys.argv[3])
        elif sys.argv[2] == "list":
            out = list_reminders(con)
        else:
            sys.exit(f"unknown op: {sys.argv[2]}")
        print(json.dumps(out, ensure_ascii=False))
    finally:
        con.close()
