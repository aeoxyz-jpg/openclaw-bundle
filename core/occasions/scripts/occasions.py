"""occasions — holidays / birthdays from deterministic date rules (no network, no key).

Load-bearing wall: holiday dates are computed by rule (脚本算), never guessed by the
model. Floating holidays (父亲节 = 3rd Sunday of June, etc.) via nth_weekday. Birthdays
come from a user config file. Stateless — nothing persisted. Used standalone and by
morning-brief.
"""
import calendar
import json
import os
import sys
from datetime import date, timedelta

# (month, day, name)
HOLIDAYS_FIXED = [
    (1, 1, "元旦"),
    (2, 14, "情人节"),
    (7, 4, "美国独立日"),
    (10, 31, "万圣节"),
    (11, 11, "退伍军人节"),
    (12, 25, "圣诞节"),
]

# (month, weekday[Mon=0..Sun=6], nth[1-based; -1 = last], name)
HOLIDAYS_FLOATING = [
    (1, 0, 3, "马丁·路德·金日"),
    (5, 6, 2, "母亲节"),
    (5, 0, -1, "阵亡将士纪念日"),
    (6, 6, 3, "父亲节"),
    (9, 0, 1, "劳动节"),
    (10, 0, 2, "哥伦布日"),
    (11, 3, 4, "感恩节"),
]


def nth_weekday(year, month, weekday, nth):
    ndays = calendar.monthrange(year, month)[1]
    matches = [date(year, month, d) for d in range(1, ndays + 1)
               if date(year, month, d).weekday() == weekday]
    return matches[nth - 1] if nth > 0 else matches[nth]


def occasions_upcoming(today_iso, days, birthdays=None):
    """Occasions in [today, today+days) — list of {date, name, type}."""
    today = date.fromisoformat(today_iso[:10])
    birthdays = birthdays or []
    out = []
    for i in range(days):
        d = today + timedelta(days=i)
        for (m, dy, name) in HOLIDAYS_FIXED:
            if d.month == m and d.day == dy:
                out.append({"date": d.isoformat(), "name": name, "type": "holiday"})
        for (m, wd, nth, name) in HOLIDAYS_FLOATING:
            if d.month == m and nth_weekday(d.year, m, wd, nth) == d:
                out.append({"date": d.isoformat(), "name": name, "type": "holiday"})
        for b in birthdays:
            bm, bd = b["date"].split("-")
            if d.month == int(bm) and d.day == int(bd):
                out.append({"date": d.isoformat(), "name": f"{b['name']} 生日", "type": "birthday"})
    return out


def load_birthdays(path):
    if not path or not os.path.exists(os.path.expanduser(path)):
        return []
    return json.load(open(os.path.expanduser(path)))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: occasions.py <today_iso> <days> [birthdays.json]")
    bdays = load_birthdays(sys.argv[3]) if len(sys.argv) > 3 else []
    print(json.dumps(occasions_upcoming(sys.argv[1], int(sys.argv[2]), bdays),
                     ensure_ascii=False))
