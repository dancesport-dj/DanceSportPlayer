#!/usr/bin/env python3
"""The 🚦 Check and ❔ menus are built per click and freed after it.

Run:  py -m unittest tests.gui.test_menus_freed -v

Review 2026-11-29: each click built a new QMenu with the window as its
parent and never deleted it, so the window collected one per click for the
whole evening.
"""
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("DANCEPLAYLIST_STATE_DIR",
                      tempfile.mkdtemp(prefix="dp_menus_freed_"))

import shiboken6
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QApplication, QMenu

from tests.qt_test_support import reap_widget, stub_window_startup


class MenusFreedTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.gui = stub_window_startup(cls, {"app_mode": "both"})

    def setUp(self):
        self.win = self.gui.MainWindow()
        self.win.loading_dlg.accept()
        self.addCleanup(reap_widget, self.win)

    # ===== Core behavior =====
    def test_a_menu_shown_from_a_button_is_freed_once_it_closes(self):
        shown = []

        class _Shown(QMenu):
            def exec(self, *args):      # no modal loop: shown and closed at once
                shown.append(self)

        for show in (self.win._show_check_menu, self.win._show_help_menu):
            shown.clear()
            with mock.patch("gui.window.main_menus.QMenu", _Shown):
                show()
            [menu] = shown
            # Only this menu's queued delete runs: the other tests' stay queued.
            QCoreApplication.sendPostedEvents(menu, QEvent.Type.DeferredDelete)
            self.assertFalse(shiboken6.isValid(menu), show.__name__)


if __name__ == "__main__":
    unittest.main()
