"""Deterministic kanban operations (load-bearing wall).

The model only extracts intent (see normalize_intent); these functions do all the
CRUD/validation/writes — the model never builds SQL. Soft delete, fixed 4 lanes.
"""
import json
import sqlite3
import sys
from datetime import datetime

COLS = ("backlog", "todo", "doing", "done")


def _now(now_iso):
    return now_iso or datetime.now().isoformat(timespec="seconds")


def add_card(con, title, col="todo", note=None, now_iso=None):
    if col not in COLS:
        raise ValueError(f"unknown col: {col}")
    cur = con.execute(
        "INSERT INTO cards(title, col, note, created_at) VALUES (?, ?, ?, ?)",
        (title, col, note, _now(now_iso)))
    con.commit()
    return {"id": cur.lastrowid, "receipt": f"已加卡 #{cur.lastrowid}「{title}」→ {col}"}


def move_card(con, card_id, col, now_iso=None):
    if col not in COLS:
        raise ValueError(f"unknown col: {col}")
    cur = con.execute(
        "UPDATE cards SET col=?, moved_at=? WHERE id=? AND deleted_at IS NULL",
        (col, _now(now_iso), card_id))
    con.commit()
    if cur.rowcount == 0:
        raise ValueError(f"no active card id={card_id}")
    return {"id": card_id, "receipt": f"已移动 #{card_id} → {col}"}


def edit_card(con, card_id, title=None, note=None):
    sets, params = [], []
    if title is not None:
        sets.append("title=?")
        params.append(title)
    if note is not None:
        sets.append("note=?")
        params.append(note)
    if not sets:
        raise ValueError("nothing to edit")
    params.append(card_id)
    cur = con.execute(
        f"UPDATE cards SET {', '.join(sets)} WHERE id=? AND deleted_at IS NULL", params)
    con.commit()
    if cur.rowcount == 0:
        raise ValueError(f"no active card id={card_id}")
    return {"id": card_id, "receipt": f"已更新 #{card_id}"}


def delete_card(con, card_id, now_iso=None):
    cur = con.execute(
        "UPDATE cards SET deleted_at=? WHERE id=? AND deleted_at IS NULL",
        (_now(now_iso), card_id))
    con.commit()
    if cur.rowcount == 0:
        raise ValueError(f"no active card id={card_id}")
    return {"id": card_id, "receipt": f"已删除 #{card_id}"}


def board(con):
    out = {c: [] for c in COLS}
    for r in con.execute(
            "SELECT id, title, col, note, created_at FROM cards "
            "WHERE deleted_at IS NULL ORDER BY created_at, id"):
        out[r[2]].append({"id": r[0], "title": r[1], "note": r[3], "created_at": r[4]})
    return out


def find_cards(con, query):
    rows = con.execute(
        "SELECT id, title, col FROM cards WHERE deleted_at IS NULL AND title LIKE ? "
        "ORDER BY created_at, id", (f"%{query}%",))
    return [{"id": r[0], "title": r[1], "col": r[2]} for r in rows]


if __name__ == "__main__":
    # usage: cards.py <db> board | find <q> | add <title> [col] | move <id> <col>
    #        | edit <id> <title> | delete <id>
    if len(sys.argv) < 3:
        sys.exit("usage: cards.py <db_path> <board|find|add|move|edit|delete> ...")
    con = sqlite3.connect(sys.argv[1])
    op = sys.argv[2]
    a = sys.argv[3:]
    try:
        if op == "board":
            out = board(con)
        elif op == "find":
            out = find_cards(con, a[0])
        elif op == "add":
            out = add_card(con, a[0], a[1] if len(a) > 1 else "todo")
        elif op == "move":
            out = move_card(con, int(a[0]), a[1])
        elif op == "edit":
            out = edit_card(con, int(a[0]), title=a[1])
        elif op == "delete":
            out = delete_card(con, int(a[0]))
        else:
            sys.exit(f"unknown op: {op}")
        print(json.dumps(out, ensure_ascii=False))
    finally:
        con.close()
