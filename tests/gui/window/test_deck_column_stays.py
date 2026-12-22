#!/usr/bin/env python3
"""The deck column beside the 📝/▶ panel never collapses to nothing.

Run:  py -m unittest tests.gui.window.test_deck_column_stays -v

The main splitter's children were collapsible. Once the deck column sat at
width 0 (dragged shut, or a window briefly narrower than both minimums) that
state was saved and came back on every start: the window showed the player
alone in the middle and no playlists at all (2026-12-17).
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_deck_column_"))

from PySide6.QtWidgets import QApplication

import dancesport_gui as gui
from gui.window.layout_store import LAYOUT_KEY
from tests.qt_test_support import reap_widget


class DeckColumnStaysTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    # The main divider as the operator's layout held it: decks at width 0.
    SAVED_MAIN = [1180, 0]

    def setUp(self):
        patcher = mock.patch.object(gui, "load_settings", lambda *a, **kw: {
            "app_mode": "both", "play_mode": "playing",
            LAYOUT_KEY: {"splitters": {"main": list(self.SAVED_MAIN)}}})
        patcher.start()
        self.addCleanup(patcher.stop)

    def open_window(self):
        win = gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        win.resize(1500, 900)
        win.show()
        self.app.processEvents()
        return win

    # ===== Acceptance criteria =====

    def test_a_saved_collapsed_deck_column_opens_with_its_decks(self):
        win = self.open_window()
        self.assertGreater(win.main_splitter.sizes()[1], 0)

    def test_it_opens_at_the_default_player_width_not_the_widest(self):
        win = self.open_window()
        self.assertEqual(win.main_splitter.sizes()[0], 295)

    # ===== Core behavior =====

    def test_the_deck_column_cannot_be_collapsed(self):
        win = self.open_window()
        win.main_splitter.setSizes([1500, 0])
        self.assertGreater(win.main_splitter.sizes()[1], 0)


class PlayerPanelStaysTest(DeckColumnStaysTest):
    """The 📝/▶ panel on the left no longer folds to nothing either: dragged
    shut, it stayed shut on every start and its divider was hard to find
    at the window's edge (2026-12-21)."""

    SAVED_MAIN = [0, 1180]

    # ===== Acceptance criteria =====

    def test_a_saved_collapsed_player_panel_opens_at_its_default_width(self):
        win = self.open_window()
        self.assertEqual(win.main_splitter.sizes()[0], 295)

    # ===== Core behavior =====

    def test_the_player_panel_cannot_be_collapsed(self):
        win = self.open_window()
        win.main_splitter.setSizes([0, 1500])
        self.assertGreater(win.main_splitter.sizes()[0], 0)


if __name__ == "__main__":
    unittest.main()
