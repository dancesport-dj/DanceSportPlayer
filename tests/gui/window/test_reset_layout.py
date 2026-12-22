#!/usr/bin/env python3
"""↺ ⚙ Settings › Look › "Reset window layout": the dividers back on the
places the first start gave them.

Run:  py -m unittest tests.gui.window.test_reset_layout -v

The operator dragged the 📝/▶ panel narrow to give the playlists room and
wanted one button to get the first start's layout back, rather than
dragging every divider into place again (2026-12-21).
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_reset_layout_"))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

import dancesport_gui as gui
from gui.dialogs import settings_look
from gui.dialogs.settings_dialog import SettingsCallbacks, SettingsDialog
from gui.window.layout_store import DEFAULT_SPLITTER_SIZES, LAYOUT_KEY
from tests.qt_test_support import reap_widget


class ResetLayoutTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def open_window(self):
        with mock.patch.object(gui, "load_settings", lambda *a, **kw: {
                "app_mode": "both", "play_mode": "playing", LAYOUT_KEY: {}}):
            win = gui.MainWindow()
        win.loading_dlg.accept()
        self.addCleanup(reap_widget, win)
        win.resize(1500, 900)
        win.show()
        self.app.processEvents()
        return win

    def dialog(self, cb=None):
        dlg = SettingsDialog({}, callbacks=SettingsCallbacks(layout_reset_cb=cb))
        self.addCleanup(reap_widget, dlg)
        return dlg

    # ===== Acceptance criteria =====

    def test_the_player_panel_comes_back_at_its_first_width(self):
        win = self.open_window()
        first = win.main_splitter.sizes()[0]
        win.main_splitter.setSizes([700, 800])
        win._reset_layout()
        self.assertEqual(win.main_splitter.sizes()[0], first)

    def test_the_cartwall_comes_back_as_wide_as_the_player_panel(self):
        """The wall on the right mirrors the 📝/▶ panel on the left; a
        quarter of the window made it wider than the panel (2026-12-21)."""
        win = self.open_window()
        win.cart_btn.setChecked(True)
        self.app.processEvents()
        self.addCleanup(win.cart_btn.setChecked, False)
        win.resizeDocks([win.cart_dock], [600], Qt.Orientation.Horizontal)
        self.app.processEvents()
        win._reset_layout()
        self.app.processEvents()
        self.assertAlmostEqual(win.cart_dock.width(),
                               win.main_splitter.sizes()[0], delta=10)

    def test_the_button_on_the_look_tab_resets_after_a_yes(self):
        cb = mock.Mock()
        dlg = self.dialog(cb)
        with mock.patch.object(settings_look.ask, "confirm", return_value=True):
            dlg.layout_reset_btn.click()
        cb.assert_called_once_with()

    # ===== Core behavior =====

    def test_a_no_leaves_the_layout_alone(self):
        cb = mock.Mock()
        dlg = self.dialog(cb)
        with mock.patch.object(settings_look.ask, "confirm", return_value=False):
            dlg.layout_reset_btn.click()
        cb.assert_not_called()

    def test_the_reset_layout_is_what_gets_saved(self):
        win = self.open_window()
        win.main_splitter.setSizes([700, 800])
        win._reset_layout()
        saved = win._settings[LAYOUT_KEY]["splitters"]["main"]
        self.assertEqual(saved, win.main_splitter.sizes())

    def test_the_dragged_wishlist_widths_are_forgotten(self):
        win = self.open_window()
        win.wish_sizes = {2: [100, 900, 0, 0]}
        win._reset_layout()
        self.assertEqual(win.wish_sizes, {})

    def test_every_kept_divider_has_a_default(self):
        win = self.open_window()
        self.assertEqual(set(win.persist_splitters), set(DEFAULT_SPLITTER_SIZES))

    # ===== Edge cases =====

    def test_without_a_window_the_button_is_off(self):
        self.assertFalse(self.dialog().layout_reset_btn.isEnabled())


if __name__ == "__main__":
    unittest.main()
