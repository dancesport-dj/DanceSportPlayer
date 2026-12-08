"""A damaged view setting must not stop the window opening (review item 43).

`compact` (and once `wish_state`) in gui_settings.json were read with a bare int(),
so a hand-edited "x" or a null raised ValueError out of MainWindow().

Run:  py -m unittest tests.gui.test_garbled_view_settings -v
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_garbled_"))

from tests.qt_test_support import reap_widget, stub_window_startup


class GarbledViewSettingsTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_garbled_qs_"))
        # A state dir of its own: the closing windows of earlier tests in this
        # process leave their layout.ini there, and its layout/wish_state wins
        # over the garbled setting this class checks.
        patcher = mock.patch.dict(os.environ, {
            "DANCEPLAYLIST_STATE_DIR": tempfile.mkdtemp(prefix="dp_garbled_state_")})
        patcher.start()
        cls.addClassCleanup(patcher.stop)
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls)

    def _win(self, **extra):
        self.gui.load_settings = lambda *a, **kw: dict({"app_mode": "both"}, **extra)
        win = self.gui.MainWindow()
        win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, win)
        return win

    def test_a_non_number_compact_state_falls_back_to_full(self):
        for value in ("x", [1], {"a": 1}):
            with self.subTest(value=value):
                self.assertEqual(self._win(compact=value).compact_state, 0)

    def test_a_non_number_library_column_list_is_ignored(self):
        # At the current columns_version the migration does not look at these
        # lists, so the window itself has to survive a garbled entry.
        from gui.dialogs import COLUMNS_VERSION
        for key in ("library_columns", "library_hidden_columns"):
            for value in (["x"], [None], [[1]]):
                with self.subTest(key=key, value=value):
                    win = self._win(columns_version=COLUMNS_VERSION, **{key: value})
                    self.assertIsNotNone(win.lib_browser)


if __name__ == "__main__":
    unittest.main()
