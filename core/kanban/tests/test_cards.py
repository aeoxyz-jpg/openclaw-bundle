import os
import sys
import sqlite3
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb
import cards


class TestCards(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "kanban.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def _col(self, card_id):
        return self.con.execute("SELECT col FROM cards WHERE id=?", (card_id,)).fetchone()[0]

    # --- add ---
    def test_add_persists_and_returns_id(self):
        r = cards.add_card(self.con, "买牛奶")
        self.assertIsInstance(r["id"], int)
        self.assertEqual(self._col(r["id"]), "todo")  # default lane

    def test_add_explicit_col(self):
        r = cards.add_card(self.con, "读论文", col="backlog")
        self.assertEqual(self._col(r["id"]), "backlog")

    def test_add_invalid_col_raises(self):
        with self.assertRaises(ValueError):
            cards.add_card(self.con, "x", col="nope")

    # --- move ---
    def test_move_changes_col_and_sets_moved_at(self):
        cid = cards.add_card(self.con, "买牛奶")["id"]
        cards.move_card(self.con, cid, "done")
        col, moved = self.con.execute(
            "SELECT col, moved_at FROM cards WHERE id=?", (cid,)).fetchone()
        self.assertEqual(col, "done")
        self.assertTrue(moved)

    def test_move_invalid_col_raises(self):
        cid = cards.add_card(self.con, "x")["id"]
        with self.assertRaises(ValueError):
            cards.move_card(self.con, cid, "nope")

    def test_move_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            cards.move_card(self.con, 999, "done")

    # --- edit ---
    def test_edit_title_and_note(self):
        cid = cards.add_card(self.con, "买牛奶")["id"]
        cards.edit_card(self.con, cid, title="买燕麦奶", note="无糖")
        title, note = self.con.execute(
            "SELECT title, note FROM cards WHERE id=?", (cid,)).fetchone()
        self.assertEqual(title, "买燕麦奶")
        self.assertEqual(note, "无糖")

    def test_edit_nothing_raises(self):
        cid = cards.add_card(self.con, "x")["id"]
        with self.assertRaises(ValueError):
            cards.edit_card(self.con, cid)

    # --- delete ---
    def test_delete_soft_deletes(self):
        cid = cards.add_card(self.con, "x")["id"]
        cards.delete_card(self.con, cid)
        deleted = self.con.execute(
            "SELECT deleted_at FROM cards WHERE id=?", (cid,)).fetchone()[0]
        self.assertTrue(deleted)

    def test_delete_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            cards.delete_card(self.con, 999)

    # --- board ---
    def test_board_groups_by_col_excludes_deleted(self):
        cards.add_card(self.con, "a", col="todo")
        b = cards.add_card(self.con, "b", col="doing")["id"]
        gone = cards.add_card(self.con, "c", col="todo")["id"]
        cards.delete_card(self.con, gone)
        board = cards.board(self.con)
        self.assertEqual([c["title"] for c in board["todo"]], ["a"])
        self.assertEqual([c["title"] for c in board["doing"]], ["b"])
        self.assertEqual(board["backlog"], [])

    # --- find ---
    def test_find_by_title_keyword(self):
        cards.add_card(self.con, "买牛奶")
        cards.add_card(self.con, "买面包")
        hits = cards.find_cards(self.con, "牛奶")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["title"], "买牛奶")

    def test_find_excludes_deleted(self):
        cid = cards.add_card(self.con, "买牛奶")["id"]
        cards.delete_card(self.con, cid)
        self.assertEqual(cards.find_cards(self.con, "牛奶"), [])


if __name__ == "__main__":
    unittest.main()
