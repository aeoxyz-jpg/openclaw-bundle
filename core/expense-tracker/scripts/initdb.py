"""Create the expense-tracker sqlite db from schema.sql.

Load-bearing rail: refuse iCloud-synced paths — iCloud corrupts sqlite (D6).
"""
import os
import sqlite3
import sys

# iCloud markers seen in resolved paths under macOS.
ICLOUD_MARKERS = ("Mobile Documents", "com~apple~CloudDocs", "CloudDocs")

SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schema.sql")


def _is_icloud(path):
    real = os.path.realpath(os.path.expanduser(path))
    return any(marker in real for marker in ICLOUD_MARKERS)


def init_db(db_path):
    if _is_icloud(db_path):
        raise ValueError(
            f"refusing to create db in iCloud-synced path: {db_path} "
            "(iCloud corrupts sqlite — D6)"
        )
    with open(SCHEMA_PATH) as f:
        sql = f.read()
    con = sqlite3.connect(os.path.expanduser(db_path))
    try:
        con.executescript(sql)
    finally:
        con.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: initdb.py <db_path>")
    init_db(sys.argv[1])
    print(f"initialized {sys.argv[1]}")
