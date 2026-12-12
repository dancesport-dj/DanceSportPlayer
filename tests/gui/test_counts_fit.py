#!/usr/bin/env python3
"""📋 The planning panel's library counts fold when the column is too short.

Run:  .venv/Scripts/python.exe -m pytest tests/gui/test_counts_fit.py -n 0

Marcel, 2026-12-12: "keep statistic collaped even if not in compact mode if
heigh not enough in planning to show it without scrolling". The counts table
is pinned under ⚡ Generate (dc481c4d), so open it takes its rows from the
scrolling setup fields above.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_counts_fit_"))

from PySide6.QtWidgets import QApplication, QScrollArea, QVBoxLayout, QWidget

from gui.config_panel import ConfigPanel
from tests.qt_test_support import reap_widget

DETAILS = "\n".join(["— Indexes (analyzed / total) —"]
                    + [f"Index {i}: Favorites {i}/9 · Repository 9/9" for i in range(8)])


class CountsFitTest(unittest.TestCase):
    """The panel in a scroll area, its buttons pinned under it: the window's shape."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def column(self):
        col = QWidget()
        self.addCleanup(reap_widget, col)
        lay = QVBoxLayout(col)
        self.panel = ConfigPanel()
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.panel)
        lay.addWidget(self.scroll, 1)
        lay.addWidget(self.panel.actions_box)
        self.panel.actions_box.show()
        self.panel.watch_room(self.scroll.viewport())
        self.panel.set_library_status("Library: 9 files", details=DETAILS)
        col.show()
        return col

    def at(self, col, height):
        col.resize(320, height)
        for _ in range(4):
            self.app.processEvents()

    def scrolls(self) -> bool:
        return self.scroll.verticalScrollBar().maximum() > 0

    # ===== Acceptance criteria =====

    def test_a_short_column_keeps_the_counts_folded(self):
        col = self.column()
        self.at(col, 1500)
        self.assertTrue(self.panel.details_btn.isChecked())
        self.assertFalse(self.scrolls())
        self.at(col, 900)
        self.assertFalse(self.panel.details_btn.isChecked())

    def test_room_again_opens_them_again(self):
        col = self.column()
        self.at(col, 900)
        self.at(col, 1500)
        self.assertTrue(self.panel.details_btn.isChecked())
        self.assertFalse(self.scrolls())

    # ===== Core behavior =====

    def test_the_operators_own_choice_stays(self):
        col = self.column()
        self.at(col, 900)
        self.panel.details_btn.click()   # open it anyway
        self.at(col, 880)
        self.assertTrue(self.panel.details_btn.isChecked())

    def test_compact_keeps_them_folded_with_room(self):
        with mock.patch("gui.screen_mode.compact", return_value=True):
            col = self.column()
            self.at(col, 1500)
        self.assertFalse(self.panel.details_btn.isChecked())


if __name__ == "__main__":
    unittest.main()
