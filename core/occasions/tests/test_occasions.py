import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import occasions


class TestNthWeekday(unittest.TestCase):
    def test_fathers_day_2026(self):
        # 父亲节 = 6 月第 3 个周日 -> 2026-06-21
        self.assertEqual(occasions.nth_weekday(2026, 6, 6, 3), date(2026, 6, 21))

    def test_mothers_day_2026(self):
        # 母亲节 = 5 月第 2 个周日 -> 2026-05-10
        self.assertEqual(occasions.nth_weekday(2026, 5, 6, 2), date(2026, 5, 10))

    def test_thanksgiving_2026(self):
        # 感恩节 = 11 月第 4 个周四 -> 2026-11-26
        self.assertEqual(occasions.nth_weekday(2026, 11, 3, 4), date(2026, 11, 26))

    def test_last_monday_may_2026(self):
        # 阵亡将士纪念日 = 5 月最后一个周一 -> 2026-05-25
        self.assertEqual(occasions.nth_weekday(2026, 5, 0, -1), date(2026, 5, 25))


class TestUpcoming(unittest.TestCase):
    def test_includes_fixed_holiday(self):
        out = occasions.occasions_upcoming("2026-12-24", 3)
        names = [o["name"] for o in out]
        self.assertIn("圣诞节", names)

    def test_includes_floating_holiday(self):
        out = occasions.occasions_upcoming("2026-06-20", 3)  # 6-20,21,22
        names = [o["name"] for o in out]
        self.assertIn("父亲节", names)

    def test_includes_birthday(self):
        out = occasions.occasions_upcoming(
            "2026-06-20", 3, birthdays=[{"date": "06-22", "name": "妈妈"}])
        hits = [o for o in out if o["type"] == "birthday"]
        self.assertEqual(len(hits), 1)
        self.assertIn("妈妈", hits[0]["name"])

    def test_excludes_outside_window(self):
        out = occasions.occasions_upcoming("2026-06-01", 3)  # 6-01,02,03
        names = [o["name"] for o in out]
        self.assertNotIn("父亲节", names)  # 6-21 不在窗口内


if __name__ == "__main__":
    unittest.main()
