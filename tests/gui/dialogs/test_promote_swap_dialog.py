#!/usr/bin/env python3
"""↺ Swap with a title further up: the window that lists the candidates.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.dialogs.test_promote_swap_dialog -v

Marcel: "add in the context menu a swap with a title from above list ... if we
want to promote a song to a higher place up in the list. in best case show me
then in a dialog candidates to swap with". Each candidate has a ▶ to hear it
first; double-click, Enter or ⇅ Swap takes it.
"""

import os
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_promote_swap_"))

from PySide6.QtWidgets import QApplication, QDialog, QPushButton

from gui.dialogs.promote_swap_dialog import PromoteSwapDialog
from planner.models import MusicEntry
from tests.qt_test_support import reap_widget

_app = QApplication.instance() or QApplication([])


def _e(n: int) -> MusicEntry:
    return MusicEntry(path=Path(rf"C:\music\LW{n}.mp3"), title=f"LW {n}",
                      dance="LW", duration=150)


class PromoteSwapDialogTest(unittest.TestCase):

    def dialog(self, play_cb=None):
        self.played = []
        dlg = PromoteSwapDialog(_e(9), [(1, _e(1)), (7, _e(7))],
                                play_cb=play_cb or self.played.append)
        self.addCleanup(reap_widget, dlg)
        return dlg

    def play_button(self, dlg, row) -> QPushButton:
        return dlg.table.cellWidget(row, 0).findChild(QPushButton)

    # ===== Acceptance criteria =====

    def test_it_lists_each_candidate_with_its_place_top_first(self):
        dlg = self.dialog()
        rows = [(dlg.table.item(r, 1).text(), dlg.table.item(r, 2).text())
                for r in range(dlg.table.rowCount())]
        self.assertEqual(rows, [("1", "LW 1"), ("7", "LW 7")])

    def test_a_double_click_takes_the_candidate(self):
        dlg = self.dialog()
        dlg.table.cellDoubleClicked.emit(1, 2)
        self.assertEqual(dlg.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dlg.chosen, 1)

    def test_play_lets_the_candidate_be_heard_first(self):
        dlg = self.dialog()
        self.play_button(dlg, 1).click()
        self.assertEqual(self.played, [Path(r"C:\music\LW7.mp3")])
        self.assertEqual(self.play_button(dlg, 1).text(), "■")

    # ===== Core behavior =====

    def test_play_sits_in_the_middle_of_its_row(self):
        """Marcel: "the play buttons are not aligned in height in middle"."""
        dlg = self.dialog()
        dlg.table.setRowHeight(0, 40)
        dlg.show()
        _app.processEvents()
        button = self.play_button(dlg, 0)
        cell = dlg.table.visualRect(dlg.table.model().index(0, 0))
        top = button.mapTo(dlg.table.viewport(), button.rect().topLeft()).y()
        self.assertAlmostEqual(top - cell.top(), cell.bottom() - (top + button.height() - 1),
                               delta=1)

    def test_swap_takes_the_selected_row(self):
        dlg = self.dialog()
        dlg.table.selectRow(0)
        dlg.swap_btn.click()
        self.assertEqual(dlg.chosen, 0)

    def test_play_again_stops_it(self):
        dlg = self.dialog()
        self.play_button(dlg, 0).click()
        self.play_button(dlg, 0).click()
        self.assertEqual(self.played, [Path(r"C:\music\LW1.mp3"), None])
        self.assertEqual(self.play_button(dlg, 0).text(), "▶")

    def test_closing_stops_what_it_played(self):
        dlg = self.dialog()
        self.play_button(dlg, 0).click()
        dlg.reject()
        self.assertEqual(self.played[-1], None)

    def test_play_on_another_row_moves_the_stop_sign(self):
        dlg = self.dialog()
        self.play_button(dlg, 0).click()
        self.play_button(dlg, 1).click()
        self.assertEqual(self.play_button(dlg, 0).text(), "▶")
        self.assertEqual(self.play_button(dlg, 1).text(), "■")

    # ===== Coverage and null checks =====

    def test_cancel_chooses_nothing(self):
        dlg = self.dialog()
        dlg.reject()
        self.assertIsNone(dlg.chosen)

    def test_swap_without_a_selection_chooses_nothing(self):
        dlg = self.dialog()
        dlg.table.clearSelection()
        dlg.table.setCurrentCell(-1, -1)
        dlg.swap_btn.click()
        self.assertIsNone(dlg.chosen)


if __name__ == "__main__":
    unittest.main()
