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

from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication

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
        labels = pres.findChildren(ScrollLabel)
        line = labels[0]
        line.resize(100, line.height())
        line.set_full_text("A title far too long for any screen " * 10)
        self.assertTrue(line.timer.isActive())
        pres.close()
        self.assertEqual([lbl for lbl in labels if lbl.timer.isActive()], [])


if __name__ == "__main__":
    unittest.main()
