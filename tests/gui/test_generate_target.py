#!/usr/bin/env python3
"""⚡ Generate says which deck it fills (critique 2026-12-11, issue 1).

Run:  py -m unittest tests.gui.test_generate_target -v

Generate replaces the focused deck, and with four decks on screen the only
sign of that was the blue header. The line above the button names the deck,
and follows focus and renames.
"""

import os
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_gentarget_"))

from tests.qt_test_support import reap_widget, stub_window_startup


class GenerateTargetTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        cls.settings_dir = tempfile.mkdtemp(prefix="dp_gentarget_qs_")
        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat,
                          QSettings.Scope.UserScope, cls.settings_dir)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)
        self.a, self.b = self.win._deckset.tableA, self.win._deckset.tableB

    def _target_text(self):
        return self.win.cfg.target_lbl.text()

    # ===== Acceptance criteria =====
    def test_the_line_names_the_focused_deck(self):
        self.win.set_active_table(self.b)
        self.win.set_deck_name(self.b, "Senioren II · A · Standard")
        self.assertIn("Senioren II · A · Standard", self._target_text())
        self.assertIn(self.win.deck(self.b).letter, self._target_text())

    def test_focus_moves_the_line(self):
        self.win.set_active_table(self.b)
        self.win.set_deck_name(self.b, "Senioren II · A · Standard")
        self.win.set_deck_name(self.a, "Hauptgruppe · S · Latin")
        self.win.set_active_table(self.a)
        self.assertIn("Hauptgruppe · S · Latin", self._target_text())
        self.assertNotIn("Senioren", self._target_text())

    # ===== Core behavior =====
    def test_renaming_another_deck_leaves_the_line(self):
        self.win.set_active_table(self.a)
        self.win.set_deck_name(self.a, "Hauptgruppe · S · Latin")
        self.win.set_deck_name(self.b, "Senioren II · A · Standard")
        self.assertIn("Hauptgruppe · S · Latin", self._target_text())

    def test_a_focused_wishlist_does_not_move_it(self):
        self.win.set_active_table(self.a)
        self.win.set_deck_name(self.a, "Hauptgruppe · S · Latin")
        self.win.set_active_table(self.win._deckset.wishlists[0])
        self.assertIn("Hauptgruppe · S · Latin", self._target_text())


if __name__ == "__main__":
    unittest.main()
