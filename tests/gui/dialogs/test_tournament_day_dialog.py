"""📅 The day plan dialog: at least one row stays, ✖ can be undone, and OK
checks the round patterns.

Run:  py -m unittest tests.gui.dialogs.test_tournament_day_dialog -v

docs/manual-planner/04-tournament-day.md, "The day plan dialog": "✖ removes
one. At least one row stays." and "OK checks every round pattern first. An
invalid one is named, and its field gets the focus."
"""
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QPushButton

from gui.dialogs.tournament_day_dialog import TournamentDayDialog
from shared import ask
from tests.qt_test_support import reap_widget


class TournamentDayDialogTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        patcher = mock.patch.object(ask, "warn")
        self.warn = patcher.start()
        self.addCleanup(patcher.stop)
        self.dlg = TournamentDayDialog()
        self.addCleanup(reap_widget, self.dlg)
        self.dlg.show()

    def click(self, button):
        QTest.mouseClick(button, Qt.MouseButton.LeftButton)

    def add_row(self):
        self.click(next(b for b in self.dlg.findChildren(QPushButton)
                        if b.text() == "➕ Add competition"))

    def remove_button(self, index: int):
        row = self.dlg.rows[index][0]
        return next(b for b in row.findChildren(QPushButton) if b.text() == "✖")

    def type_pattern(self, index: int, text: str):
        edit = self.dlg.rows[index][4]
        edit.setText(text)
        return edit

    def press_ok(self):
        box = self.dlg.findChild(QDialogButtonBox)
        self.click(box.button(QDialogButtonBox.StandardButton.Ok))

    def patterns(self) -> list[str]:
        return [c["pattern"] for c in self.dlg.competitions()]

    # ===== Acceptance criteria =====

    def test_the_last_row_cannot_be_removed(self):
        self.click(self.remove_button(0))
        self.assertEqual(len(self.dlg.rows), 1)
        self.assertIs(self.dlg.rows[0][0].parent(), self.dlg)

    def test_an_invalid_pattern_is_named_and_ok_keeps_the_dialog(self):
        self.add_row()
        self.type_pattern(1, "abc")
        self.press_ok()
        self.warn.assert_called_once()
        title, text = self.warn.call_args.args[1:3]
        self.assertEqual(title, "Invalid rounds")
        self.assertIn("'abc'", text)
        self.assertNotEqual(self.dlg.result(), self.dlg.DialogCode.Accepted)

    def test_undo_brings_the_removed_row_back_in_its_place(self):
        self.add_row()
        self.add_row()
        self.type_pattern(0, "2-1")
        self.type_pattern(1, "3-1")
        self.type_pattern(2, "4-1")
        self.click(self.remove_button(1))
        self.click(self.dlg.undo_btn)
        self.assertEqual(self.patterns(), ["2-1", "3-1", "4-1"])
        self.assertTrue(self.dlg.rows[1][0].isVisible())

    def test_the_intro_is_short_and_the_deck_sharing_moves_to_its_tooltip(self):
        self.assertNotIn("\n", self.dlg.intro.text())
        self.assertIn("8", self.dlg.intro.toolTip())

    def test_the_invalid_field_gets_the_focus(self):
        self.add_row()
        bad = self.type_pattern(1, "abc")
        self.dlg.rows[0][4].setFocus()
        self.press_ok()
        self.assertIs(self.dlg.focusWidget(), bad)

    # ===== Core behavior =====

    def test_with_two_rows_the_clicked_one_goes(self):
        self.add_row()
        self.type_pattern(0, "2-1")
        self.type_pattern(1, "3-1")
        self.click(self.remove_button(0))
        self.assertEqual(self.patterns(), ["3-1"])

    def test_undo_walks_back_several_removals(self):
        self.add_row()
        self.add_row()
        self.type_pattern(0, "2-1")
        self.type_pattern(1, "3-1")
        self.type_pattern(2, "4-1")
        self.click(self.remove_button(2))
        self.click(self.remove_button(0))
        self.click(self.dlg.undo_btn)
        self.click(self.dlg.undo_btn)
        self.assertEqual(self.patterns(), ["2-1", "3-1", "4-1"])

    def test_undo_is_off_until_a_row_is_removed_and_after_the_last_undo(self):
        self.assertFalse(self.dlg.undo_btn.isEnabled())
        self.add_row()
        self.click(self.remove_button(1))
        self.assertTrue(self.dlg.undo_btn.isEnabled())
        self.click(self.dlg.undo_btn)
        self.assertFalse(self.dlg.undo_btn.isEnabled())

    def test_the_first_invalid_row_is_the_one_named(self):
        self.add_row()
        self.type_pattern(0, "x-1")
        self.type_pattern(1, "abc")
        self.press_ok()
        self.warn.assert_called_once()
        self.assertIn("'x-1'", self.warn.call_args.args[2])

    def test_valid_patterns_accept_and_come_back_trimmed(self):
        self.add_row()
        self.type_pattern(1, " 2-1 ")
        self.press_ok()
        self.warn.assert_not_called()
        self.assertEqual(self.dlg.result(), self.dlg.DialogCode.Accepted)
        self.assertEqual(self.patterns(), ["6-3-2-1", "2-1"])

    # ===== Coverage and null checks =====

    def test_an_empty_pattern_is_invalid_too(self):
        self.type_pattern(0, "")
        self.press_ok()
        self.warn.assert_called_once()


if __name__ == "__main__":
    unittest.main()
