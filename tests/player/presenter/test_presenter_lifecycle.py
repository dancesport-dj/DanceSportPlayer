"""🖥 Closing the presenter screen lets it go.

Run:  py -m unittest tests.player.presenter.test_presenter_lifecycle -v

The window is a child of the main window, so a close only hid it: every
open built a new one beside the old, and a long title's 30 ms scroll timers
went on running in the hidden copies all evening.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_preslife_"))

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtWidgets import QApplication, QWidget

from tests.qt_test_support import reap_widget, stub_window_startup


class PresenterLifecycleTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        from PySide6.QtCore import QSettings

        QSettings.setDefaultFormat(QSettings.Format.IniFormat)
        QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                          tempfile.mkdtemp(prefix="dp_preslife_qs_"))
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()   # closeEvent blocks a plain close()
        self.addCleanup(reap_widget, self.win)

    def open(self):
        with mock.patch("player.presenter.presenter.PresenterWindow.show_on_screen"):
            self.win._toggle_presenter(True)
        return self.win.presenter

    def presenters(self):
        from player.presenter.presenter import PresenterWindow
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        return self.win.findChildren(PresenterWindow)

    # ===== Acceptance criteria =====

    def test_closing_and_reopening_leaves_one_window_not_a_pile(self):
        for _ in range(3):
            self.open()
            self.win._toggle_presenter(False)
        self.assertEqual(self.presenters(), [])
        self.open()
        self.addCleanup(self.win._toggle_presenter, False)
        self.assertEqual(len(self.presenters()), 1)

    def test_a_close_stops_the_scroll_of_a_long_title(self):
        from player.presenter.presenter import ScrollLabel
        pres = self.open()
        pres.show()
        labels = pres.findChildren(ScrollLabel)
        line = labels[0]
        line.resize(100, line.height())
        line.set_full_text("A title far too long for any screen " * 10)
        self.assertTrue(line.timer.isActive())
        pres.close()
        self.assertEqual([lbl for lbl in labels if lbl.timer.isActive()], [])

    def test_opening_it_leaves_the_main_windows_parts_without_native_windows(self):
        """Asking the new screen for its winId() gave every part of the main
        window (docks, status bar, floating cards) a native window of its own.
        A dock floated after that and closed again crashed Qt's offscreen
        plugin when the main window went: the random walks, 2026-12-23."""
        self.open()
        self.addCleanup(self.win._toggle_presenter, False)
        parts = self.win.findChildren(
            QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)
        self.assertEqual([type(w).__name__ for w in parts if not w.isWindow()
                          and w.testAttribute(Qt.WidgetAttribute.WA_NativeWindow)], [])
        self.assertIsNone(self.win.presenter.windowHandle().transientParent())


if __name__ == "__main__":
    unittest.main()
