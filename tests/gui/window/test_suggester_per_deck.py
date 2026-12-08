#!/usr/bin/env python3
"""Each deck keeps the suggester it was generated with.

Run:  .venv/Scripts/python.exe -m pytest tests/gui/window/test_suggester_per_deck.py -n0

`suggester` was a window attribute while every other generation field
(playlist included) lives in the focused deck's context. A re-roll on deck A
after deck B was generated combined A's playlist with B's suggester, and the
next table.load handed that one suggester to both decks.
"""
import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_sugdeck_"))

from tests.qt_test_support import reap_widget, stub_window_startup


class SuggesterPerDeckTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_sugdeck_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)

    def _focus(self, table):
        self.win._on_table_focused(table)
        self.assertIs(self.win._deckset.table, table)

    # ===== Core behavior =====
    def test_deck_a_gets_its_own_suggester_back_after_deck_b_was_generated(self):
        a, b = self.win._deckset.tableA, self.win._deckset.tableB
        for_a, for_b = object(), object()
        self._focus(a)
        self.win.suggester = for_a
        self._focus(b)
        self.win.suggester = for_b
        self._focus(a)
        self.assertIs(self.win.suggester, for_a)

    def test_a_deck_never_generated_has_no_suggester(self):
        self._focus(self.win._deckset.tableA)
        self.win.suggester = object()
        self._focus(self.win._deckset.tableC)
        self.assertIsNone(self.win.suggester)


if __name__ == "__main__":
    unittest.main()
