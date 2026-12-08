#!/usr/bin/env python3
"""The session autosave owns the wishlist view.

Run:  .venv/Scripts/python.exe -m pytest tests/gui/window/test_wish_view_owner.py -n0

The ⭐ view had three owners: gui_settings.json (read at start, rewritten
by every _set_wish_state), layout.ini and the autosave, the last one read
winning. Every undo, redo and restore went through _set_wish_state and so
rewrote gui_settings.json. The deck view already kept itself in the
autosave only; the wishlist view now does the same.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_wishowner_"))

from tests.qt_test_support import reap_widget, stub_window_startup


class WishViewOwnerTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_wishowner_qs_"))
        # A state dir of its own, so no earlier window's layout.ini is read.
        patcher = mock.patch.dict(os.environ, {
            "DANCEPLAYLIST_STATE_DIR": tempfile.mkdtemp(prefix="dp_wishowner_state_")})
        patcher.start()
        cls.addClassCleanup(patcher.stop)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def _win(self, **settings):
        self.gui.load_settings = lambda *a, **kw: dict({"app_mode": "both"}, **settings)
        win = self.gui.MainWindow()
        win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, win)
        return win

    # ===== Core behavior =====
    def test_a_restore_leaves_the_settings_file_alone(self):
        win = self._win()
        win._settings.pop("wish_state", None)
        win._restore_env({"wish_state": 3})
        self.assertEqual(win.wish_state, 3)
        self.assertNotIn("wish_state", win._settings)

    def test_stepping_the_star_button_keeps_the_view_in_the_autosave(self):
        win = self._win()
        with mock.patch.object(win, "_autosave_playlist") as autosave:
            win._cycle_wish_view()
        self.assertEqual(autosave.call_count, 1)

    def test_a_wishlist_view_in_the_settings_file_is_not_read(self):
        # No layout.ini of an earlier window here: it holds a view of its own.
        patcher = mock.patch.dict(os.environ, {
            "DANCEPLAYLIST_STATE_DIR": tempfile.mkdtemp(prefix="dp_wishowner_fresh_")})
        patcher.start()
        self.addCleanup(patcher.stop)
        self.assertEqual(self._win(wish_state=3, wish_grid=True).wish_state, 1)


if __name__ == "__main__":
    unittest.main()
