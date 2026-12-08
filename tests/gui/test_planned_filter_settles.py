"""🆕 A burst of deck edits rebuilds the Unplanned filter once, after it settles.

Run:  .venv/Scripts/python.exe -m unittest tests.gui.test_planned_filter_settles -v

With 🆕 Unplanned on, every grid edit walked the whole library (and the
global index) for the planned set before the autosave debounce (REVIEW
2026-12-07): a 40-track drop ran that walk 40 times on the GUI thread.
"""
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_planned_settles_"))

from PySide6.QtWidgets import QApplication

from gui.library_browser import LibraryBrowser
from gui.window.main_persist import PersistenceMixin
from tests.qt_test_support import reap_widget

app = QApplication.instance() or QApplication([])


class PlannedFilterSettlesTest(unittest.TestCase):

    def browser(self, unplanned=True):
        b = LibraryBrowser()
        self.addCleanup(reap_widget, b)
        b.unplanned_chk.blockSignals(True)
        b.unplanned_chk.setChecked(unplanned)
        b.unplanned_chk.blockSignals(False)
        asked = []
        b.unplannedToggled.connect(asked.append)
        return b, asked

    # ===== Acceptance criteria =====

    def test_five_edits_ask_for_the_planned_set_once_after_they_settle(self):
        b, asked = self.browser()
        for _ in range(5):
            b.planned_set_changed()
        self.assertEqual(asked, [])
        b.planned_timer.timeout.emit()   # the debounce, without waiting for it
        self.assertEqual(asked, [True])

    def test_an_edit_does_not_walk_the_library_at_once(self):
        win = SimpleNamespace(
            _update_wish_counts=lambda: None,
            _sync_loudness_available=lambda: None,
            _refresh_library_planned_filter=mock.Mock(),
            lib_browser=mock.Mock(),
            restoring=True)
        PersistenceMixin._snapshot_session(win)
        win._refresh_library_planned_filter.assert_not_called()
        win.lib_browser.planned_set_changed.assert_called_once_with()

    # ===== Core behavior =====

    def test_with_the_filter_off_nothing_is_asked(self):
        b, asked = self.browser(unplanned=False)
        b.planned_set_changed()
        b.planned_timer.timeout.emit()
        self.assertEqual(asked, [])

    # ===== Coverage and null checks =====

    def test_a_window_without_a_library_pane_snapshots_all_the_same(self):
        win = SimpleNamespace(
            _update_wish_counts=lambda: None,
            _sync_loudness_available=lambda: None,
            lib_browser=None,
            restoring=True)
        self.assertEqual(PersistenceMixin._snapshot_session(win), (None, False))


if __name__ == "__main__":
    unittest.main()
