"""🔀 The merge's dialogs: the other database's stats with a tick per part,
and the copy-dialog question for each value both databases hold differently.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_db_merge_dialog -v

Marcel 2026-12-01: "if we have two soruces of truth ask the user be file liek
a file copy dialog on windows would do", "also when merging a database that
its stats like sizem table and column counts".
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QTableWidget

from gui.dialogs import db_merge_dialog as dmd
from planner.music.db_merge import Conflict, DbStats, TableStats

app = QApplication.instance() or QApplication([])

STATS = DbStats(size=2_500_000,
                tables=[TableStats("features", 7, 1200), TableStats("odd", 2, None)],
                parts={"analysis": 1200, "pd_marks": 0, "kid_flags": 3,
                       "tag_edits": 5, "play_log": 40},
                analysis_titles=150)


def _kid(fp: str) -> Conflict:
    return Conflict("kid_flags", fp, f"{fp}.mp3", False, True)


def _tags(fp: str) -> Conflict:
    return Conflict("tag_edits", fp, f"{fp}.mp3", {"rating": 3}, {"rating": 5})


def _answers(*steps):
    """Stand in for ConflictDialog.exec: each step is (take, for_all), or
    None for Cancel. Returns the patch and the questions it saw."""
    seen = []
    steps = list(steps)

    def exec_(dlg):
        seen.append(dlg)
        step = steps.pop(0)
        if step is None:
            return QDialog.DialogCode.Rejected
        dlg.for_all.setChecked(step[1])
        (dlg.take_btn if step[0] else dlg.keep_btn).click()
        return QDialog.DialogCode.Accepted
    return mock.patch.object(dmd.ConflictDialog, "exec", exec_), seen


class MergeDbDialogTest(unittest.TestCase):

    def setUp(self):
        self.dlg = dmd.MergeDbDialog(None, "mac.db", STATS)
        self.addCleanup(self.dlg.deleteLater)

    # ===== Acceptance criteria =====
    def test_it_shows_size_tables_columns_and_rows(self):
        table = self.dlg.findChild(QTableWidget)
        self.assertEqual([[table.item(r, c).text() for c in range(3)] for r in range(2)],
                         [["features", "7", "1,200"], ["odd", "2", "?"]])
        self.assertIn("2.5 MB", self.dlg.findChildren(dmd.QLabel)[0].text())

    def test_every_part_the_database_offers_starts_ticked(self):
        self.assertEqual(self.dlg.chosen(), {"analysis", "kid_flags", "tag_edits", "play_log"})

    def test_each_count_says_what_it_counts(self):
        """Marcel 2026-12-01: "show both values with a label"."""
        texts = {part: chk.text() for part, chk in self.dlg.ticks.items()}
        self.assertTrue(texts["analysis"].endswith("(150 titles, 1,200 rows)"), texts["analysis"])
        self.assertTrue(texts["play_log"].endswith("(40 rows)"), texts["play_log"])

    # ===== Core behavior =====
    def test_a_part_without_rows_cannot_be_ticked(self):
        self.assertFalse(self.dlg.ticks["pd_marks"].isEnabled())

    def test_ok_needs_a_part(self):
        for chk in self.dlg.ticks.values():
            chk.setChecked(False)
        self.assertFalse(self.dlg.box.button(QDialogButtonBox.StandardButton.Ok).isEnabled())


class AskConflictsTest(unittest.TestCase):

    # ===== Acceptance criteria =====
    def test_each_conflict_is_asked_and_take_means_replace(self):
        patch, seen = _answers((True, False), (False, False))
        with patch:
            replace = dmd.ask_conflicts(None, [_kid("a"), _kid("b")])
        self.assertEqual(len(seen), 2)
        self.assertEqual(replace, {("kid_flags", "a")})

    def test_do_this_for_the_next_answers_the_rest_of_that_kind(self):
        patch, seen = _answers((True, True), (False, False))
        with patch:
            replace = dmd.ask_conflicts(None, [_kid("a"), _kid("b"), _tags("t"), _kid("c")])
        self.assertEqual(len(seen), 2)   # the kid flags once, the tag edits once
        self.assertEqual(replace, {("kid_flags", "a"), ("kid_flags", "b"), ("kid_flags", "c")})

    def test_cancel_stops_the_whole_merge(self):
        patch, _seen = _answers((True, False), None)
        with patch:
            self.assertIsNone(dmd.ask_conflicts(None, [_kid("a"), _kid("b")]))

    # ===== Core behavior =====
    def test_the_question_names_the_title_and_both_values(self):
        dlg = dmd.ConflictDialog(None, _tags("Rumba"), 2)
        self.addCleanup(dlg.deleteLater)
        texts = [lbl.text() for lbl in dlg.findChildren(dmd.QLabel)]
        self.assertIn("Rumba.mp3", texts[0])
        self.assertEqual(texts[1:3], ["This PC: ★ Rating: 3", "The other database: ★ Rating: 5"])
        self.assertIn("2", dlg.for_all.text())

    def test_markup_in_the_other_database_shows_as_text(self):
        """A title or tag from another PC is outside text: an <img src> in it
        must not be read as markup (security audit run-2 #3)."""
        from PySide6.QtCore import Qt
        dlg = dmd.ConflictDialog(None, Conflict("tag_edits", "fp", "<img src='//x/y'>",
                                                {"title": "a"}, {"title": "<b>b</b>"}), 0)
        self.addCleanup(dlg.deleteLater)
        for lbl in dlg.findChildren(dmd.QLabel)[:3]:
            self.assertEqual(lbl.textFormat(), Qt.TextFormat.PlainText, lbl.text())

    def test_the_tick_is_hidden_for_the_last_of_its_kind(self):
        dlg = dmd.ConflictDialog(None, _kid("a"), 0)
        self.addCleanup(dlg.deleteLater)
        self.assertTrue(dlg.for_all.isHidden())

    def test_pd_times_and_kid_flags_read_as_the_operator_knows_them(self):
        self.assertEqual(dmd.shown("pd_marks", [65, None, 130]), "1:05 · – · 2:10")
        self.assertEqual(dmd.shown("kid_flags", True), "🚫 Not for kids")

    # ===== Coverage and null checks =====
    def test_no_conflicts_ask_nothing(self):
        patch, seen = _answers()
        with patch:
            self.assertEqual(dmd.ask_conflicts(None, []), set())
        self.assertEqual(seen, [])


if __name__ == "__main__":
    unittest.main()
