#!/usr/bin/env python3
"""◂ The 📝/▶ panel on the left folds away like a wishlist, and comes back.

Run:  py -m unittest tests.gui.window.test_left_fold -v

The operator wanted the whole Planning/Playing block (Playing alone in the
player build) out of the way for more playlist room, with the button "not in
the way, maybe on the bottom right" (2026-12-21). It sits at the left end of
the bar under the playlists: beside the panel's bottom corner, and still on
screen to bring the panel back once it is gone.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_left_fold_"))

from PySide6.QtWidgets import QApplication

import dancesport_gui as gui
from gui.window.layout_store import LAYOUT_KEY
from tests.qt_test_support import reap_widget


class LeftFoldTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def open_window(self, layout=None, app_mode="both"):
        settings = {"app_mode": app_mode, "play_mode": "playing",
                    LAYOUT_KEY: layout or {}}
        with mock.patch.object(gui, "load_settings", lambda *a, **kw: settings):
            win = gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        win.resize(1500, 900)
        win.show()
        self.app.processEvents()
        return win

    # ===== Acceptance criteria =====

    def test_the_button_folds_the_panel_away_and_the_decks_take_its_room(self):
        win = self.open_window()
        decks = win.main_splitter.sizes()[1]
        win.left_fold.click()
        self.app.processEvents()
        self.assertFalse(win.left_box.isVisible())
        self.assertGreater(win.main_splitter.sizes()[1], decks)

    def test_a_second_click_brings_it_back_at_its_width(self):
        win = self.open_window()
        win.main_splitter.setSizes([400, 1100])
        width = win.main_splitter.sizes()[0]
        win.left_fold.click()
        win.left_fold.click()
        self.app.processEvents()
        self.assertTrue(win.left_box.isVisible())
        self.assertEqual(win.main_splitter.sizes()[0], width)

    def test_the_button_sits_left_in_the_bar_under_the_playlists(self):
        win = self.open_window()
        bar = win.undo_btn.parentWidget()
        self.assertIs(win.left_fold.parentWidget(), bar)
        lay = bar.layout()
        self.assertLess(lay.indexOf(win.left_fold), lay.indexOf(win.undo_btn))

    def test_the_button_lines_up_with_the_left_edge_of_the_panes_above(self):
        """Marcel (2026-12-22): "align it in line with the library edge,
        currently it has a little gap"."""
        win = self.open_window()
        x_of = lambda w: w.mapTo(win, w.rect().topLeft()).x()   # noqa: E731
        self.assertEqual(x_of(win.left_fold), x_of(win.grid.right_split))

    # ===== Core behavior =====

    def test_a_folded_panel_stays_folded_on_the_next_start(self):
        win = self.open_window()
        win.main_splitter.setSizes([400, 1100])
        width = win.main_splitter.sizes()[0]
        win.left_fold.click()
        win._save_layout()
        layout = win._settings[LAYOUT_KEY]
        self.assertTrue(layout["left_folded"])
        again = self.open_window(layout)
        self.assertFalse(again.left_box.isVisible())
        again.left_fold.click()
        self.app.processEvents()
        self.assertEqual(again.main_splitter.sizes()[0], width)

    def test_the_arrow_points_the_way_the_panel_goes(self):
        win = self.open_window()
        self.assertEqual(win.left_fold.text(), "◂")
        win.left_fold.click()
        self.assertEqual(win.left_fold.text(), "▸")

    def test_the_tooltip_says_what_a_click_does(self):
        win = self.open_window()
        self.assertIn("Fold", win.left_fold.toolTip())
        win.left_fold.click()
        self.assertIn("Show", win.left_fold.toolTip())

    def test_the_layout_reset_brings_the_panel_back(self):
        win = self.open_window()
        win.left_fold.click()
        win._reset_layout()
        self.app.processEvents()
        self.assertTrue(win.left_box.isVisible())
        self.assertFalse(win.left_fold.folded)

    def test_the_player_build_folds_its_playing_panel_the_same_way(self):
        win = self.open_window(app_mode="player")
        win.left_fold.click()
        self.app.processEvents()
        self.assertFalse(win.left_box.isVisible())
        win.left_fold.click()
        self.app.processEvents()
        self.assertTrue(win.left_box.isVisible())

    def test_switching_planning_and_playing_keeps_it_folded(self):
        win = self.open_window()
        win.left_fold.click()
        win._set_play_mode(False)
        win._set_play_mode(True)
        self.app.processEvents()
        self.assertFalse(win.left_box.isVisible())


if __name__ == "__main__":
    unittest.main()
